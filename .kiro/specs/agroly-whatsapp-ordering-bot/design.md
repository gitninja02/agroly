# Design Document

## Overview

The Agroly WhatsApp Ordering Bot is a FastAPI-based microservice that integrates WhatsApp Business API, LangGraph for conversation orchestration, OpenAI's ChatGPT for natural language processing, PostgreSQL for data persistence, and Chatwoot for conversation history management. The system uses a containerized architecture with Docker Compose for easy deployment and scaling.

The bot enables customers to order vegetables through natural WhatsApp conversations, handling the complete order lifecycle from product browsing to order confirmation. User authentication is automatic based on WhatsApp phone numbers, and all conversations are logged to Chatwoot for support and analytics.

## Architecture

### High-Level Architecture

```
┌─────────────────┐
│  WhatsApp User  │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│           WhatsApp Business API (Cloud)                 │
└────────────────────┬────────────────────────────────────┘
                     │ Webhook
                     ▼
┌─────────────────────────────────────────────────────────┐
│                  FastAPI Application                    │
│  ┌──────────────────────────────────────────────────┐  │
│  │         Webhook Handler (POST /webhook)          │  │
│  └────────────────────┬─────────────────────────────┘  │
│                       │                                 │
│                       ▼                                 │
│  ┌──────────────────────────────────────────────────┐  │
│  │          LangGraph Agent Orchestrator            │  │
│  │  ┌────────────────────────────────────────────┐  │  │
│  │  │  State Graph (Conversation Flow)           │  │  │
│  │  │  - greeting                                │  │  │
│  │  │  - product_browsing                        │  │  │
│  │  │  - order_building                          │  │  │
│  │  │  - order_review                            │  │  │
│  │  │  - order_confirmation                      │  │  │
│  │  │  - order_history                           │  │  │
│  │  └────────────────────────────────────────────┘  │  │
│  │                                                    │  │
│  │  ┌────────────────────────────────────────────┐  │  │
│  │  │  Tools (Database Operations)               │  │  │
│  │  │  - get_products                            │  │  │
│  │  │  - add_to_order                            │  │  │
│  │  │  - remove_from_order                       │  │  │
│  │  │  - update_order_quantity                   │  │  │
│  │  │  - get_current_order                       │  │  │
│  │  │  - confirm_order                           │  │  │
│  │  │  - get_order_history                       │  │  │
│  │  │  - update_user_profile                     │  │  │
│  │  └────────────────────────────────────────────┘  │  │
│  └──────────────┬───────────────────┬───────────────┘  │
│                 │                   │                   │
│                 ▼                   ▼                   │
│  ┌──────────────────────┐  ┌──────────────────────┐   │
│  │  ChatGPT Integration │  │  Database Service    │   │
│  │  (OpenAI API)        │  │  (SQLAlchemy ORM)    │   │
│  └──────────────────────┘  └──────────┬───────────┘   │
│                                        │               │
│                             ┌──────────▼───────────┐   │
│                             │  Chatwoot Service    │   │
│                             │  (API Integration)   │   │
│                             └──────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                              │           │
                              ▼           ▼
                    ┌──────────────┐  ┌──────────────┐
                    │  PostgreSQL  │  │   Chatwoot   │
                    │   Database   │  │   Platform   │
                    └──────────────┘  └──────────────┘
```

### Technology Stack

- **FastAPI**: Web framework for webhook handling and API endpoints
- **LangGraph**: State machine framework for conversation orchestration
- **OpenAI ChatGPT**: Language model (gpt-4 or gpt-3.5-turbo)
- **PostgreSQL**: Relational database for data persistence
- **SQLAlchemy**: ORM for database operations
- **Docker & Docker Compose**: Containerization and orchestration
- **Pydantic**: Data validation and settings management
- **httpx**: Async HTTP client for WhatsApp and Chatwoot APIs
- **Alembic**: Database migrations

## Components and Interfaces

### 1. Webhook Handler

**Responsibility**: Receive and validate incoming WhatsApp messages, trigger agent processing, send responses back to WhatsApp

**Endpoints**:
- `POST /webhook` - Receives WhatsApp message webhooks
- `GET /webhook` - Webhook verification for WhatsApp setup
- `GET /health` - Health check endpoint

**Interface**:
```python
class WhatsAppMessage(BaseModel):
    from_number: str
    message_id: str
    timestamp: int
    text: Optional[str]
    message_type: str  # text, image, etc.

class WhatsAppWebhook(BaseModel):
    entry: List[Dict]
    object: str

async def handle_webhook(webhook: WhatsAppWebhook) -> Dict:
    """Process incoming WhatsApp webhook"""
    pass

async def send_whatsapp_message(to_number: str, message: str) -> bool:
    """Send message via WhatsApp Business API"""
    pass
```

### 2. LangGraph Agent

**Responsibility**: Orchestrate conversation flow, manage state, execute tools, generate responses using ChatGPT

**State Definition**:
```python
class ConversationState(TypedDict):
    user_id: int
    phone_number: str
    messages: List[Dict[str, str]]
    current_node: str
    current_order: Optional[Dict]
    user_profile: Optional[Dict]
    context: Dict[str, Any]
```

**Graph Nodes**:
- `greeting`: Welcome new users, explain bot capabilities
- `product_browsing`: Show available products and prices
- `order_building`: Add/remove items, update quantities
- `order_review`: Display order summary, calculate total
- `order_confirmation`: Collect delivery details, confirm order
- `order_history`: Show past orders, enable reordering

**Conditional Edges**:
- Intent-based routing using ChatGPT function calling
- State-based transitions (e.g., order_building → order_review when user says "done")
- Error handling fallbacks

**Interface**:
```python
class AgentOrchestrator:
    def __init__(self, llm, tools, checkpointer):
        self.graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        """Build LangGraph state machine"""
        pass

    async def process_message(
        self,
        user_id: int,
        phone_number: str,
        message: str
    ) -> str:
        """Process user message and return bot response"""
        pass
```

### 3. Database Service

**Responsibility**: Handle all database operations using SQLAlchemy ORM

**Models**:

```python
class User(Base):
    __tablename__ = "users"

    id: int (PK)
    phone_number: str (unique, indexed)
    name: Optional[str]
    delivery_address: Optional[str]
    created_at: datetime
    updated_at: datetime

class Product(Base):
    __tablename__ = "products"

    id: int (PK)
    name: str
    price_per_kg: Decimal
    available: bool
    description: Optional[str]
    created_at: datetime
    updated_at: datetime

class Order(Base):
    __tablename__ = "orders"

    id: int (PK)
    user_id: int (FK)
    order_number: str (unique)
    status: str  # pending, confirmed, delivered, cancelled
    total_amount: Decimal
    delivery_address: str
    delivery_date: date
    payment_method: str  # pay_on_delivery
    created_at: datetime
    updated_at: datetime

class OrderItem(Base):
    __tablename__ = "order_items"

    id: int (PK)
    order_id: int (FK)
    product_id: int (FK)
    quantity: Decimal
    price_per_kg: Decimal
    subtotal: Decimal

class ConversationHistory(Base):
    __tablename__ = "conversation_history"

    id: int (PK)
    user_id: int (FK)
    message: str
    role: str  # user, assistant, system
    timestamp: datetime
    metadata: JSON

class ConversationCheckpoint(Base):
    __tablename__ = "conversation_checkpoints"

    id: int (PK)
    user_id: int (FK)
    thread_id: str
    checkpoint_data: JSON
    created_at: datetime
```

**Interface**:
```python
class DatabaseService:
    async def get_or_create_user(self, phone_number: str) -> User:
        pass

    async def get_products(self, available_only: bool = True) -> List[Product]:
        pass

    async def create_order(self, user_id: int, items: List[Dict]) -> Order:
        pass

    async def get_user_orders(self, user_id: int) -> List[Order]:
        pass

    async def save_conversation_message(
        self, user_id: int, message: str, role: str
    ) -> None:
        pass
```

### 4. Chatwoot Integration Service

**Responsibility**: Sync conversations to Chatwoot for human agent support and analytics

**Interface**:
```python
class ChatwootService:
    def __init__(self, api_url: str, api_key: str, inbox_id: int):
        self.api_url = api_url
        self.api_key = api_key
        self.inbox_id = inbox_id

    async def create_or_update_contact(
        self, phone_number: str, name: Optional[str] = None
    ) -> int:
        """Create or update Chatwoot contact, return contact_id"""
        pass

    async def create_conversation(
        self, contact_id: int, phone_number: str
    ) -> int:
        """Create conversation in Chatwoot, return conversation_id"""
        pass

    async def send_message(
        self, conversation_id: int, message: str, message_type: str = "incoming"
    ) -> None:
        """Log message to Chatwoot (incoming=user, outgoing=bot)"""
        pass

    async def add_conversation_label(
        self, conversation_id: int, label: str
    ) -> None:
        """Tag conversation with labels like 'bot', 'order_placed'"""
        pass
```

### 5. LangGraph Tools

**Responsibility**: Provide callable functions for the agent to interact with the database

```python
@tool
async def get_products() -> str:
    """Get list of available vegetables with prices"""
    pass

@tool
async def add_to_order(
    user_id: int, product_name: str, quantity: float
) -> str:
    """Add item to current order"""
    pass

@tool
async def remove_from_order(user_id: int, product_name: str) -> str:
    """Remove item from current order"""
    pass

@tool
async def update_order_quantity(
    user_id: int, product_name: str, quantity: float
) -> str:
    """Update quantity for an item in current order"""
    pass

@tool
async def get_current_order(user_id: int) -> str:
    """Get current order summary with total"""
    pass

@tool
async def confirm_order(
    user_id: int, delivery_address: str
) -> str:
    """Confirm order and save to database"""
    pass

@tool
async def get_order_history(user_id: int) -> str:
    """Get user's past orders"""
    pass

@tool
async def update_user_profile(
    user_id: int, name: Optional[str] = None, address: Optional[str] = None
) -> str:
    """Update user profile information"""
    pass
```

## Data Models

### Order Flow State Machine

```
pending_order (in-memory) → confirmed_order (DB) → delivered_order (DB)
                                    ↓
                              cancelled_order (DB)
```

### Conversation State Persistence

LangGraph checkpoints are stored in PostgreSQL to enable conversation resumption:
- Thread ID: `whatsapp_{phone_number}`
- Checkpoint data includes current node, order state, context
- Checkpoints saved after each agent turn

## Error Handling

### Database Connection Errors

```python
try:
    result = await db_service.get_products()
except DatabaseConnectionError:
    return "I'm having trouble connecting to our system right now. Please try again in a few moments."
```

### OpenAI API Errors

```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
async def call_chatgpt(messages):
    return await openai_client.chat.completions.create(...)
```

### WhatsApp API Errors

```python
try:
    await send_whatsapp_message(phone_number, response)
except WhatsAppAPIError as e:
    logger.error(f"Failed to send WhatsApp message: {e}")
    # Store message for retry queue
    await db_service.save_failed_message(phone_number, response)
```

### Unrecognized Product Names

```python
# In add_to_order tool
products = await db_service.get_products()
if product_name not in [p.name for p in products]:
    similar = find_similar_products(product_name, products)
    return f"I couldn't find '{product_name}'. Did you mean: {', '.join(similar)}?"
```

### Malformed Webhook Data

```python
@app.post("/webhook")
async def webhook_handler(request: Request):
    try:
        data = await request.json()
        webhook = WhatsAppWebhook(**data)
    except ValidationError as e:
        logger.error(f"Invalid webhook data: {e}")
        return {"status": "ok"}  # Return 200 to prevent retries
```

## Testing Strategy

### Unit Tests

- Test individual tools (get_products, add_to_order, etc.)
- Test database service methods
- Test Chatwoot service API calls (mocked)
- Test webhook data validation

### Integration Tests

- Test LangGraph agent with mocked LLM responses
- Test end-to-end order flow with test database
- Test WhatsApp webhook processing
- Test conversation state persistence and resumption

### Manual Testing

- Test actual WhatsApp conversations in sandbox environment
- Verify Chatwoot conversation sync
- Test error scenarios (network failures, invalid inputs)
- Verify Docker Compose deployment

### Test Data

```python
# Seed database with test products
test_products = [
    {"name": "Potatoes", "price_per_kg": 20.00, "available": True},
    {"name": "Onions", "price_per_kg": 18.00, "available": True},
    {"name": "Hybrid Tomatoes", "price_per_kg": 22.00, "available": True},
    {"name": "Indian Cucumbers", "price_per_kg": 31.00, "available": True},
]
```

## Configuration and Environment

### Environment Variables

```bash
# OpenAI
OPENAI_API_KEY=sk-...

# WhatsApp Business API
WHATSAPP_API_URL=https://graph.facebook.com/v18.0
WHATSAPP_PHONE_NUMBER_ID=...
WHATSAPP_ACCESS_TOKEN=...
WHATSAPP_VERIFY_TOKEN=...

# Database
DATABASE_URL=postgresql://agroly:password@db:5432/agroly

# Chatwoot
CHATWOOT_API_URL=https://app.chatwoot.com
CHATWOOT_API_KEY=...
CHATWOOT_INBOX_ID=...
CHATWOOT_ACCOUNT_ID=...

# Application
APP_ENV=development
LOG_LEVEL=INFO
```

### Docker Compose Structure

```yaml
version: '3.8'

services:
  db:
    image: postgres:15
    environment:
      POSTGRES_DB: agroly
      POSTGRES_USER: agroly
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  app:
    build: .
    depends_on:
      - db
    environment:
      - DATABASE_URL=postgresql://agroly:password@db:5432/agroly
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - WHATSAPP_ACCESS_TOKEN=${WHATSAPP_ACCESS_TOKEN}
      # ... other env vars
    ports:
      - "8000:8000"
    volumes:
      - ./app:/app
    command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload

volumes:
  postgres_data:
```

## Security Considerations

1. **Webhook Verification**: Validate WhatsApp webhook signatures using WHATSAPP_VERIFY_TOKEN
2. **Environment Variables**: Never commit secrets to version control
3. **Database**: Use parameterized queries via SQLAlchemy to prevent SQL injection
4. **API Keys**: Rotate OpenAI and WhatsApp API keys regularly
5. **HTTPS**: Deploy behind reverse proxy with SSL/TLS in production
6. **Rate Limiting**: Implement rate limiting on webhook endpoint to prevent abuse

## Deployment

### Local Development

```bash
# Clone repository
git clone <repo-url>
cd agroly-bot

# Create .env file with credentials
cp .env.example .env

# Start services
docker-compose up -d

# Run migrations
docker-compose exec app alembic upgrade head

# Seed products
docker-compose exec app python scripts/seed_products.py
```

### Production Deployment

- Deploy on cloud platform (AWS, GCP, Azure)
- Use managed PostgreSQL (RDS, Cloud SQL)
- Set up ngrok or public domain for WhatsApp webhooks
- Configure WhatsApp Business API webhook URL
- Set up monitoring and logging (CloudWatch, Datadog)
- Configure backup strategy for PostgreSQL

## Future Enhancements

1. **Payment Integration**: Add online payment options (Razorpay, Stripe)
2. **Image Support**: Allow users to send images of vegetables for identification
3. **Multilingual Support**: Support Hindi and other regional languages
4. **Order Tracking**: Real-time delivery tracking updates
5. **Recommendations**: AI-powered product recommendations based on order history
6. **Group Orders**: Enable community-based group ordering features
7. **Admin Dashboard**: Web interface for managing products, orders, and analytics
