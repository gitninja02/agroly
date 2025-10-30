# Implementation Plan

- [x] 1. Set up project structure and Docker environment
  - Create project directory structure with folders for app, models, services, tools, and config
  - Create Dockerfile for FastAPI application with Python 3.11
  - Create docker-compose.yml with PostgreSQL and FastAPI services
  - Create .env.example file with all required environment variables
  - Create requirements.txt with FastAPI, LangGraph, OpenAI, SQLAlchemy, httpx, and other dependencies
  - _Requirements: 9.1, 9.2, 9.3, 9.4_

- [x] 2. Implement database models and migrations
  - [x] 2.1 Create SQLAlchemy base configuration and database connection
    - Write database.py with async SQLAlchemy engine and session management
    - Configure connection pooling and async support
    - _Requirements: 1.4, 3.5, 8.1_

  - [x] 2.2 Create database models for User, Product, Order, OrderItem, ConversationHistory, and ConversationCheckpoint
    - Write models.py with all SQLAlchemy ORM models
    - Add relationships between models (User→Order, Order→OrderItem, etc.)
    - Add indexes on phone_number, order_number, and user_id fields
    - _Requirements: 1.1, 1.2, 1.4, 2.3, 3.5, 4.1, 5.3, 6.3, 7.1, 8.5_

  - [x] 2.3 Set up Alembic for database migrations
    - Initialize Alembic configuration
    - Create initial migration with all tables
    - Write init_db.py script to run migrations on startup
    - _Requirements: 9.3_

  - [x] 2.4 Create database service layer with CRUD operations
    - Write db_service.py with DatabaseService class
    - Implement get_or_create_user, get_products, create_order, get_user_orders methods
    - Implement save_conversation_message and checkpoint management methods
    - Add error handling for database connection failures
    - _Requirements: 1.1, 1.2, 1.4, 2.3, 3.5, 5.3, 6.3, 7.1, 8.1, 8.5_

- [x] 3. Implement configuration and environment management
  - Create config.py using Pydantic Settings for environment variable validation
  - Define settings classes for OpenAI, WhatsApp, Database, and Chatwoot configurations
  - Add validation for required environment variables
  - _Requirements: 9.2, 9.5_

- [x] 4. Implement Chatwoot integration service
  - [x] 4.1 Create Chatwoot service class with API client
    - Write chatwoot_service.py with ChatwootService class
    - Implement async HTTP client using httpx
    - Add authentication headers with API key
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5_

  - [x] 4.2 Implement Chatwoot contact and conversation management
    - Implement create_or_update_contact method
    - Implement create_conversation method
    - Implement send_message method for logging user and bot messages
    - Implement add_conversation_label method for tagging
    - _Requirements: 11.1, 11.2, 11.3, 11.4_

- [x] 5. Implement LangGraph tools for database operations
  - Create tools.py with LangGraph @tool decorated functions
  - Implement get_products tool to fetch available vegetables
  - Implement add_to_order tool with product validation
  - Implement remove_from_order tool
  - Implement update_order_quantity tool
  - Implement get_current_order tool with total calculation
  - Implement confirm_order tool to save order to database
  - Implement get_order_history tool
  - Implement update_user_profile tool
  - Add error handling for unrecognized products with similarity suggestions
  - _Requirements: 2.1, 2.2, 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 5.1, 5.2, 5.3, 6.1, 6.2, 6.3, 7.1, 7.2, 7.4, 8.3, 10.2_

- [x] 6. Implement LangGraph agent with state graph
  - [x] 6.1 Define conversation state schema
    - Create agent.py with ConversationState TypedDict
    - Define state fields: user_id, phone_number, messages, current_node, current_order, user_profile, context
    - _Requirements: 8.5, 10.1, 10.4_

  - [x] 6.2 Create state graph nodes for conversation flow
    - Implement greeting_node to welcome users and explain capabilities
    - Implement product_browsing_node to show available products
    - Implement order_building_node to handle adding/removing items
    - Implement order_review_node to display order summary
    - Implement order_confirmation_node to collect delivery details and confirm
    - Implement order_history_node to show past orders
    - _Requirements: 2.1, 2.2, 3.1, 3.3, 3.4, 4.1, 4.2, 4.3, 5.1, 5.2, 6.1, 6.2, 6.4, 7.1, 7.2, 7.3, 10.1_

  - [x] 6.3 Define conditional edges for conversation routing
    - Implement intent classification using ChatGPT function calling
    - Add conditional edges based on user intent (browse, order, review, history)
    - Add state-based transitions (order_building → order_review when done)
    - Add error handling fallback edges
    - _Requirements: 10.5_

  - [x] 6.4 Integrate ChatGPT as the language model
    - Configure OpenAI client with API key from settings
    - Set up ChatGPT model (gpt-4 or gpt-3.5-turbo) for agent
    - Add retry logic with exponential backoff for API failures
    - _Requirements: 8.2, 10.3_

  - [x] 6.5 Implement PostgreSQL checkpointer for state persistence
    - Create custom LangGraph checkpointer using PostgreSQL
    - Store checkpoints in conversation_checkpoints table
    - Use thread_id format: whatsapp_{phone_number}
    - _Requirements: 8.5, 10.4_

  - [x] 6.6 Create AgentOrchestrator class to manage agent execution
    - Write AgentOrchestrator with process_message method
    - Build state graph with nodes, edges, and tools
    - Compile graph with checkpointer
    - Handle agent invocation and response extraction
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5_

- [x] 7. Implement WhatsApp webhook handler
  - [x] 7.1 Create Pydantic models for WhatsApp webhook data
    - Write whatsapp_models.py with WhatsAppMessage and WhatsAppWebhook schemas
    - Add validation for required fields
    - Handle malformed webhook data gracefully
    - _Requirements: 8.4_

  - [x] 7.2 Implement WhatsApp message sending function
    - Write whatsapp_service.py with send_whatsapp_message function
    - Use httpx to call WhatsApp Business API
    - Add authentication with access token
    - Handle API errors and implement retry queue for failed messages
    - _Requirements: 8.3_

  - [x] 7.3 Create FastAPI webhook endpoint
    - Write main.py with FastAPI app initialization
    - Implement POST /webhook endpoint to receive messages
    - Implement GET /webhook endpoint for webhook verification
    - Extract phone number and message text from webhook payload
    - Call user authentication to get or create user
    - Invoke AgentOrchestrator to process message
    - Send bot response back via WhatsApp API
    - Log conversation to Chatwoot (user message and bot response)
    - Add error handling for all steps
    - _Requirements: 1.1, 1.2, 8.4, 11.1, 11.2_

  - [x] 7.4 Add health check endpoint
    - Implement GET /health endpoint
    - Return status and database connection check
    - _Requirements: 9.4_

- [x] 8. Create database seed script for products
  - Write scripts/seed_products.py to populate initial product catalog
  - Add Potatoes (₹20/kg), Onions (₹18/kg), Hybrid Tomatoes (₹22/kg), Indian Cucumbers (₹31/kg)
  - Make script idempotent (check if products exist before inserting)
  - _Requirements: 2.2, 2.4_

- [x] 9. Create README with setup instructions
  - Write README.md with project overview
  - Add prerequisites (Docker, Docker Compose, WhatsApp Business API account, Chatwoot account)
  - Add step-by-step setup instructions for local development
  - Document environment variables and how to obtain API keys
  - Add instructions for WhatsApp webhook configuration
  - Add instructions for Chatwoot setup and inbox configuration
  - Include example .env file
  - _Requirements: 9.5_

- [x] 10. Wire everything together in main application
  - Initialize database connection on startup
  - Run Alembic migrations automatically
  - Initialize DatabaseService, ChatwootService, and AgentOrchestrator as singletons
  - Add startup event to verify all services are configured
  - Add shutdown event to close database connections
  - Configure CORS if needed for future admin dashboard
  - _Requirements: 9.1, 9.2, 9.3, 9.4_
