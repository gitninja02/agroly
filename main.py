"""
Main FastAPI application for the Agroly WhatsApp Ordering Bot.

This module initializes the FastAPI application, sets up database connections,
and defines webhook endpoints for receiving WhatsApp messages.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.agent import AgentOrchestrator
from app.config import get_settings
from app.config.database import close_db, get_db_session, init_db
from app.debounce_during_processing import cleanup_coalescing_service, queue_or_coalesce
from app.schemas.chatwoot import ChatwootWebhookPayload, MessageType
from app.services.chatwoot_service import ChatwootService

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global service instances
chatwoot_service: ChatwootService = None
agent_orchestrator: AgentOrchestrator = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    This handles startup and shutdown events for the FastAPI application,
    including database initialization and service cleanup.
    """
    # Startup
    logger.info("Starting Agroly WhatsApp Ordering Bot...")

    try:
        settings = get_settings()
        logger.info(f"Environment: {settings.app.env}")
        logger.info(f"Log level: {settings.app.log_level}")

        # Set log level from settings
        logging.getLogger().setLevel(settings.app.log_level)

        # Initialize database
        logger.info("Initializing database...")
        await init_db(settings.database.url, echo=(settings.app.log_level == "DEBUG"))
        logger.info("Database initialized successfully")

        # Run migrations
        # TEMPORARILY DISABLED - Run migrations manually with: python app/scripts/init_db.py
        # logger.info("Running database migrations...")
        # from app.scripts.init_db import run_migrations_async
        # await run_migrations_async()
        # logger.info("Database migrations completed")
        logger.info("Skipping automatic migrations (run manually if needed)")

        # Initialize global services
        global chatwoot_service, agent_orchestrator

        chatwoot_service = ChatwootService()
        logger.info("Chatwoot service initialized")

        logger.info("Services initialized - agent orchestrator will be created per request")

        logger.info("All services initialized successfully")
        logger.info("Application startup complete")

        yield

    except Exception as e:
        logger.error(f"Failed to initialize application: {e}", exc_info=True)
        raise

    # Shutdown
    logger.info("Shutting down application...")

    try:
        # Close coalescing service
        await cleanup_coalescing_service()
        logger.info("Message coalescing service cleaned up")

        # Close Chatwoot service
        if chatwoot_service:
            await chatwoot_service.close()
            logger.info("Chatwoot service closed")

        # Close database
        await close_db()
        logger.info("Database closed")

        logger.info("Application shutdown complete")

    except Exception as e:
        logger.error(f"Error during shutdown: {e}", exc_info=True)


# Create FastAPI application
app = FastAPI(
    title="Agroly WhatsApp Ordering Bot",
    description="AI-powered vegetable ordering bot for WhatsApp",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Configure specific origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Agroly WhatsApp Ordering Bot",
        "status": "running",
        "version": "1.0.0",
    }


@app.post("/webhook/chatwoot")
async def chatwoot_webhook_handler(request: Request):
    """
    Chatwoot webhook endpoint for receiving messages.

    This endpoint receives incoming messages from Chatwoot (which come from WhatsApp),
    processes them through the AI agent, and sends responses back via Chatwoot API.

    The endpoint handles:
    1. Webhook payload validation
    2. Filtering for incoming messages only (ignore outgoing/bot messages)
    3. User authentication (get or create user)
    4. Message processing through the agent
    5. Sending bot response via Chatwoot API

    Args:
        request: FastAPI request object containing Chatwoot webhook payload

    Returns:
        JSON response with status
    """
    try:
        # Parse request body
        body = await request.json()
        logger.info("Received Chatwoot webhook request")
        logger.info(f"Full webhook payload: {body}")
        logger.debug(f"Chatwoot webhook payload: {body}")

        # Validate webhook payload
        try:
            webhook = ChatwootWebhookPayload(**body)
        except ValidationError as e:
            logger.error(f"Invalid Chatwoot webhook payload: {e}")
            return JSONResponse(
                status_code=200,
                content={"status": "error", "message": "Invalid payload"},
            )

        is_incoming = (
            webhook.message_type == MessageType.INCOMING  # int: 0
            or webhook.message_type == "incoming"  # string: "incoming"
            or (isinstance(webhook.message_type, int) and webhook.message_type == 0)
        )

        # Process incoming messages OR private messages (which can be from agents/users)
        # Private messages should be processed regardless of message_type
        if not is_incoming and not webhook.private:
            logger.info(f"Ignoring non-incoming message type: {webhook.message_type}, private: {webhook.private}")
            return JSONResponse(
                status_code=200,
                content={"status": "ok", "message": "Not an incoming message"},
            )

        conversation_id = webhook.conversation.id
        message_content = webhook.content

        # For private messages, the sender is the agent/user, not the contact
        # Get the actual contact's phone number from conversation.meta.sender
        if webhook.private and webhook.conversation.meta and webhook.conversation.meta.sender:
            phone_number = webhook.conversation.meta.sender.phone_number
            sender_name = webhook.conversation.meta.sender.name
        else:
            phone_number = webhook.sender.phone_number
            sender_name = webhook.sender.name
        
        if not phone_number:
            phone_number = webhook.sender.identifier or webhook.source_id

        if not phone_number:
            logger.warning(f"No phone number found in webhook. Sender: {webhook.sender}, source_id: {webhook.source_id}")
            return JSONResponse(
                status_code=200,
                content={"status": "error", "message": "No phone number found"},
            )

        if not message_content:
            logger.warning("Message has no content")
            return JSONResponse(
                status_code=200,
                content={"status": "ok", "message": "No message content"},
            )

        logger.info(f"Processing message from {phone_number} with coalescing...")

        task_payload = {
            "conversation_id": conversation_id,
            "phone_number": phone_number,
            "message_content": message_content,
            "sender_name": sender_name,
        }

        try:
            # Use the coalescing mechanism instead of direct Celery task dispatch
            result = await queue_or_coalesce(phone_number, task_payload)

            logger.info(f"Message coalescing result: {result}")

            # Create a descriptive message based on status
            status_messages = {
                "processing_started": "Message processing started",
                "buffered": "Message buffered for coalescing",
                "fallback_queued": "Message queued for processing",
            }
            message = status_messages.get(result["status"], "Message received")

            return JSONResponse(
                status_code=202,  # Accepted
                content={
                    "status": result["status"],
                    "message": message,
                    "phone_number": phone_number,
                    # Include task_id if available (for fallback cases)
                    **({"task_id": result["task_id"]} if "task_id" in result else {}),
                },
            )
        except Exception as e:
            logger.error(f"Error in message coalescing: {e}", exc_info=True)
            return JSONResponse(
                status_code=200,
                content={"status": "error", "message": "Failed to process message"},
            )

    except Exception as e:
        logger.error(f"Unexpected error in Chatwoot webhook handler: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": "Internal server error"},
        )


@app.get("/health")
async def health_check():
    """
    Health check endpoint.

    This endpoint checks the health of the application and its dependencies,
    including database connectivity.

    Returns:
        JSON response with health status
    """
    health_status = {
        "status": "healthy",
        "service": "agroly-whatsapp-bot",
        "version": "1.0.0",
        "checks": {},
    }

    # Check database connection
    try:
        async for session in get_db_session():
            # Try to execute a simple query
            from sqlalchemy import text

            await session.execute(text("SELECT 1"))
            health_status["checks"]["database"] = "healthy"
            break
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        health_status["checks"]["database"] = f"unhealthy: {str(e)}"
        health_status["status"] = "unhealthy"

    # Check Chatwoot service
    if chatwoot_service:
        health_status["checks"]["chatwoot"] = "initialized"
    else:
        health_status["checks"]["chatwoot"] = "not_initialized"
        health_status["status"] = "degraded"

    # Check Celery/Redis connection
    try:
        from app.celery_app import celery_app

        # Try to ping Redis
        result = celery_app.control.inspect().ping()
        if result:
            health_status["checks"]["celery"] = "healthy"
        else:
            health_status["checks"]["celery"] = "no_workers"
            health_status["status"] = "degraded"
    except Exception as e:
        logger.error(f"Celery health check failed: {e}")
        health_status["checks"]["celery"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"

    # Return appropriate status code
    status_code = 200 if health_status["status"] == "healthy" else 503

    return JSONResponse(status_code=status_code, content=health_status)


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=3000,
        reload=settings.app.env == "development",
        log_level=settings.app.log_level.lower(),
    )
