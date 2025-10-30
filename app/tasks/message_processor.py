"""
Celery task to process Chatwoot messages in the background.
"""
import asyncio
from typing import Any

from app.agent import AgentOrchestrator
from app.celery_app import celery_app
from app.config import get_settings
from app.logger import get_logger
from app.services.chatwoot_service import ChatwootService
from app.services.db_service import DatabaseConnectionError, DatabaseService

logging = get_logger()


@celery_app.task(
    name="process_chatwoot_message",
    bind=True,
    soft_time_limit=300,  # 5 minutes soft limit
    time_limit=360,  # 6 minutes hard limit
    max_retries=3,
    default_retry_delay=60,
)
def process_chatwoot_message(self, payload: dict[str, Any]) -> dict[str, str]:
    """Run Chatwoot message processing inside a Celery task."""
    logging.info(f"Starting Celery task with payload: {payload}")
    try:
        result = asyncio.run(_handle_message(payload))
        logging.info(f"Task completed successfully: {result}")
        return result
    except Exception as e:
        logging.error(f"Celery task error: {e}", exc_info=True)
        raise self.retry(exc=e, countdown=60)


async def _handle_message(payload: dict[str, Any]) -> dict[str, str]:
    """Asynchronously handle message processing."""
    try:
        conversation_id = payload.get("conversation_id")
        phone_number = payload.get("phone_number")
        message_content = payload.get("message_content")
        sender_name = payload.get("sender_name")

        logging.info(f"Processing message from {phone_number}: {message_content[:50]}")
        logging.info(f"Conversation ID: {conversation_id}, Sender: {sender_name}")

        settings = get_settings()

        # Create a fresh database engine for this task to avoid event loop issues
        logging.info("Creating fresh database connection for this task...")
        from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

        engine = create_async_engine(
            settings.database.url,
            echo=False,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            pool_recycle=3600,
        )

        session_factory = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )

        logging.info("Database connection created successfully")

        logging.info("Creating Chatwoot service...")
        chatwoot = ChatwootService(
            api_url=settings.chatwoot.api_url,
            api_key=settings.chatwoot.api_key,
            inbox_id=settings.chatwoot.inbox_id,
            account_id=settings.chatwoot.account_id,
        )

        logging.info("Getting database session...")
        async with session_factory() as session:
            try:
                db = DatabaseService(session)

                # Get or create user
                logging.info(f"Getting or creating user for phone: {phone_number}")
                try:
                    user = await db.get_or_create_user(phone_number)
                    logging.info(f"User retrieved/created: ID={user.id}, Name={user.name}")
                except DatabaseConnectionError as e:
                    logging.error(f"Database error: {e}")
                    return {"status": "error", "message": "Database connection error"}

                user_profile = {
                    "name": user.name or sender_name,
                    "delivery_address": user.delivery_address,
                }
                logging.info(f"User profile: {user_profile}")

                # Generate bot response
                logging.info("Generating bot response...")
                try:
                    agent = AgentOrchestrator(db)
                    bot_response = await agent.process_message(
                        user_id=user.id,
                        phone_number=phone_number,
                        message=message_content,
                        user_profile=user_profile,
                        conversation_id=conversation_id,
                        chatwoot_service=chatwoot,
                    )
                    logging.info(f"Bot response generated: {bot_response[:100]}...")
                except Exception as e:
                    logging.error(f"Agent error: {e}", exc_info=True)
                    bot_response = "I'm having trouble processing your request right now. Please try again soon."
                    logging.info("Using fallback response due to agent error")

                # Send message via Chatwoot
                logging.info(f"Sending response to Chatwoot conversation {conversation_id}...")
                try:
                    await chatwoot.send_message(
                        conversation_id, bot_response, message_type="outgoing"
                    )
                    logging.info("Message sent successfully, adding bot label...")
                    await chatwoot.add_conversation_label(conversation_id, "bot")
                    logging.info(f"Response sent to {phone_number} and labeled successfully")
                except Exception as e:
                    logging.error(f"Chatwoot send error: {e}", exc_info=True)
                    logging.warning("Continuing without Chatwoot integration due to auth issues")
                    # Don't fail the entire task due to Chatwoot issues

                logging.info("Closing Chatwoot connection...")
                await chatwoot.close()

                # Commit the session
                await session.commit()

            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

        # Close the engine
        await engine.dispose()
        logging.info("Database engine disposed")

        return {"status": "success", "message": "Message processed successfully"}

    except Exception as e:
        logging.error(f"Unexpected error: {e}", exc_info=True)
        return {"status": "error", "message": str(e)}
