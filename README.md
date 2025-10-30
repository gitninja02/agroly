# Agroly WhatsApp Ordering Bot

An AI-powered conversational bot that enables customers to order fresh vegetables through WhatsApp. Built with FastAPI, LangGraph, ChatGPT, and PostgreSQL.

## Features

- 🤖 Natural language ordering through WhatsApp
- 🥬 Product catalog browsing with real-time pricing
- 🛒 Order management (add, remove, modify items)
- 📦 Order history and reordering
- 💬 Conversation history in Chatwoot
- 🔄 Persistent conversation state
- 🐳 Fully containerized with Docker

## Project Structure

```
agroly-whatsapp-ordering-bot/
├── app/
│   ├── __init__.py
│   ├── agent.py                # LangGraph agent orchestrator
│   ├── config/                 # Configuration management
│   ├── models/                 # Database models
│   │   ├── models.py           # SQLAlchemy models
│   │   └── whatsapp_models.py  # WhatsApp webhook models
│   ├── services/               # Business logic services
│   │   ├── db_service.py       # Database operations
│   │   ├── whatsapp_service.py # WhatsApp API integration
│   │   └── chatwoot_service.py # Chatwoot integration
│   ├── tools/                  # LangGraph tools
│   └── scripts/                # Utility scripts
├── alembic/                    # Database migrations
├── main.py                     # FastAPI application entry point
├── docker-compose.yml          # Docker orchestration
├── Dockerfile                  # Application container
├── requirements.txt            # Python dependencies
├── .env.example               # Environment variables template
└── README.md                  # This file
```

## Prerequisites

Before you begin, ensure you have the following:

- **Docker** (version 20.10 or higher) and **Docker Compose** (version 2.0 or higher)
  - [Install Docker Desktop](https://www.docker.com/products/docker-desktop/) (includes Docker Compose)
- **WhatsApp Business API Account**
  - Sign up at [Meta for Developers](https://developers.facebook.com/)
  - Create a WhatsApp Business App
- **OpenAI API Key**
  - Sign up at [OpenAI Platform](https://platform.openai.com/)
  - Requires a paid account with API credits
- **Chatwoot Account** (optional, for conversation history and human agent handoff)
  - Sign up at [Chatwoot Cloud](https://www.chatwoot.com/) or self-host
- **ngrok** (for local development)
  - [Download ngrok](https://ngrok.com/download) for webhook testing

## Setup Instructions

### 1. Clone the Repository

```bash
git clone <repository-url>
cd agroly-whatsapp-ordering-bot
```

### 2. Obtain API Keys and Credentials

#### 2.1 OpenAI API Key

1. Go to [OpenAI Platform](https://platform.openai.com/)
2. Sign in or create an account
3. Navigate to **API Keys** section
4. Click **Create new secret key**
5. Copy the key (starts with `sk-`) - you won't be able to see it again
6. Add credits to your account if needed

#### 2.2 WhatsApp Business API Credentials

1. Go to [Meta for Developers](https://developers.facebook.com/)
2. Create a new app or select an existing one
3. Add **WhatsApp** product to your app
4. Navigate to **WhatsApp → Getting Started**
5. Note your **Phone Number ID** (found under "Send and receive messages")
6. Generate a **Temporary Access Token** (for testing) or create a **Permanent Token**:
   - For permanent token: Go to **System Users** → Create system user → Generate token with `whatsapp_business_messaging` permission
7. Create a **Verify Token** - this can be any random string you choose (e.g., `my_secure_verify_token_123`)

#### 2.3 Chatwoot Credentials (Optional)

1. Sign up at [Chatwoot Cloud](https://app.chatwoot.com/) or use your self-hosted instance
2. Create a new **Inbox**:
   - Go to **Settings → Inboxes → Add Inbox**
   - Select **API** as the channel type
   - Name it "WhatsApp Bot" or similar
   - Note the **Inbox ID** from the URL (e.g., `https://app.chatwoot.com/app/accounts/123/settings/inboxes/456` - inbox ID is `456`)
3. Get your **Account ID**:
   - Found in the URL: `https://app.chatwoot.com/app/accounts/123/...` - account ID is `123`
4. Generate an **API Key**:
   - Go to **Profile Settings → Access Token**
   - Click **Create new token**
   - Copy the generated token

### 3. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and fill in your credentials:

```bash
# Database Configuration (use default for local development)
DATABASE_URL=postgresql+asyncpg://agroly:agroly_password@db:5432/agroly

# OpenAI Configuration
OPENAI_API_KEY=sk-your-actual-openai-api-key-here

# WhatsApp Business API Configuration
WHATSAPP_API_URL=https://graph.facebook.com/v18.0
WHATSAPP_PHONE_NUMBER_ID=your-actual-phone-number-id
WHATSAPP_ACCESS_TOKEN=your-actual-whatsapp-access-token
WHATSAPP_VERIFY_TOKEN=your-chosen-verify-token

# Chatwoot Configuration (optional)
CHATWOOT_API_URL=https://app.chatwoot.com
CHATWOOT_API_KEY=your-actual-chatwoot-api-key
CHATWOOT_INBOX_ID=your-actual-inbox-id
CHATWOOT_ACCOUNT_ID=your-actual-account-id

# Application Configuration
APP_ENV=development
LOG_LEVEL=INFO
```

**Important Notes:**
- For `DATABASE_URL`, change `localhost` to `db` when running in Docker
- Keep your `.env` file secure and never commit it to version control
- The `.env.example` file is already configured with the correct format

### 4. Start the Application

Build and start all services:

```bash
docker-compose up -d
```

This will:
- Start PostgreSQL database on port 5432
- Build and start the FastAPI application on port 8000
- Run database migrations automatically
- Create necessary database tables

Check that services are running:

```bash
docker-compose ps
```

View application logs:

```bash
docker-compose logs -f app
```

### 5. Seed the Product Catalog

Populate the database with initial products:

```bash
docker-compose exec app python -m app.scripts.seed_products
```

This adds the following products:
- Potatoes (₹20/kg)
- Onions (₹18/kg)
- Hybrid Tomatoes (₹22/kg)
- Indian Cucumbers (₹31/kg)

### 6. Configure WhatsApp Webhook

#### 6.1 Expose Local Server (Development)

For local development, use ngrok to create a public URL:

```bash
ngrok http 8000
```

Copy the HTTPS forwarding URL (e.g., `https://abc123.ngrok.io`)

#### 6.2 Set Up Webhook in Meta Dashboard

1. Go to your WhatsApp app in [Meta for Developers](https://developers.facebook.com/)
2. Navigate to **WhatsApp → Configuration**
3. In the **Webhook** section, click **Edit**
4. Enter your webhook details:
   - **Callback URL**: `https://your-domain.com/webhook` (or your ngrok URL)
   - **Verify Token**: The same token you set in `WHATSAPP_VERIFY_TOKEN`
5. Click **Verify and Save**
6. Subscribe to webhook fields:
   - Check **messages** checkbox
   - Click **Subscribe**

#### 6.3 Test the Webhook

1. Send a test message to your WhatsApp Business number
2. Check application logs: `docker-compose logs -f app`
3. You should see the webhook being received and processed

### 7. Configure Chatwoot Integration (Optional)

If you want conversation history and human agent support:

1. Ensure you've added Chatwoot credentials to `.env`
2. Restart the application:
   ```bash
   docker-compose restart app
   ```
3. Send a test message via WhatsApp
4. Check your Chatwoot inbox - you should see the conversation appear
5. Messages will be tagged with labels like `bot`, `order_placed`, `order_confirmed`

**Chatwoot Setup Tips:**
- Create custom labels in Chatwoot for better organization
- Set up automation rules to assign conversations to agents
- Configure business hours for automatic responses
- Enable notifications for new conversations

## Development

### View Logs

```bash
docker-compose logs -f app
```

### Access Database

```bash
docker-compose exec db psql -U agroly -d agroly
```

### Run Migrations

```bash
docker-compose exec app alembic upgrade head
```

### Stop Services

```bash
docker-compose down
```

### Rebuild After Code Changes

```bash
docker-compose up -d --build
```

## API Endpoints

- `POST /webhook` - WhatsApp message webhook
- `GET /webhook` - Webhook verification
- `GET /health` - Health check endpoint

## Environment Variables Reference

| Variable | Description | Required | Example/Default |
|----------|-------------|----------|-----------------|
| `DATABASE_URL` | PostgreSQL connection string with asyncpg driver | Yes | `postgresql+asyncpg://agroly:password@db:5432/agroly` |
| `OPENAI_API_KEY` | OpenAI API key for ChatGPT (starts with sk-) | Yes | `sk-proj-abc123...` |
| `WHATSAPP_API_URL` | WhatsApp Graph API base URL | Yes | `https://graph.facebook.com/v18.0` |
| `WHATSAPP_PHONE_NUMBER_ID` | Phone number ID from WhatsApp Business dashboard | Yes | `123456789012345` |
| `WHATSAPP_ACCESS_TOKEN` | WhatsApp API access token (temporary or permanent) | Yes | `EAABsbCS...` |
| `WHATSAPP_VERIFY_TOKEN` | Custom token for webhook verification (you create this) | Yes | `my_secure_token_123` |
| `CHATWOOT_API_URL` | Chatwoot instance URL | No | `https://app.chatwoot.com` |
| `CHATWOOT_API_KEY` | Chatwoot API access token | No | `abc123def456...` |
| `CHATWOOT_INBOX_ID` | Inbox ID from Chatwoot inbox settings | No | `456` |
| `CHATWOOT_ACCOUNT_ID` | Account ID from Chatwoot URL | No | `123` |
| `APP_ENV` | Application environment | No | `development` or `production` |
| `LOG_LEVEL` | Logging verbosity level | No | `INFO`, `DEBUG`, or `ERROR` |

### How to Obtain Each Variable

**DATABASE_URL**
- For Docker: Use `postgresql+asyncpg://agroly:agroly_password@db:5432/agroly`
- For local PostgreSQL: Change `db` to `localhost`
- Format: `postgresql+asyncpg://username:password@host:port/database`

**OPENAI_API_KEY**
- Obtain from: https://platform.openai.com/api-keys
- Click "Create new secret key"
- Starts with `sk-`

**WHATSAPP_PHONE_NUMBER_ID**
- Found in: Meta for Developers → Your App → WhatsApp → Getting Started
- Located under "Send and receive messages" section
- It's a numeric ID (not your actual phone number)

**WHATSAPP_ACCESS_TOKEN**
- Temporary token: Meta for Developers → Your App → WhatsApp → Getting Started
- Permanent token: Meta for Developers → System Users → Generate token with `whatsapp_business_messaging` permission
- Starts with `EAA`

**WHATSAPP_VERIFY_TOKEN**
- Create your own secure random string
- Must match the token you enter in Meta webhook configuration
- Example: `my_secure_verify_token_2024`

**CHATWOOT_API_KEY**
- Found in: Chatwoot → Profile Settings → Access Token
- Click "Create new token"

**CHATWOOT_INBOX_ID**
- Found in: Chatwoot → Settings → Inboxes → Select your inbox
- Look at the URL: `.../inboxes/456` (456 is the inbox ID)

**CHATWOOT_ACCOUNT_ID**
- Found in: Any Chatwoot URL
- Look at: `.../accounts/123/...` (123 is the account ID)

## Usage

Once everything is set up, customers can interact with the bot via WhatsApp:

### Example Conversation Flow

```
Customer: Hi
Bot: Hello! Welcome to Agroly. I can help you order fresh vegetables.
     What would you like to do today?
     - Browse available products
     - Place an order
     - View order history

Customer: Show me what's available
Bot: Here are our fresh vegetables:
     🥔 Potatoes - ₹20/kg
     🧅 Onions - ₹18/kg
     🍅 Hybrid Tomatoes - ₹22/kg
     🥒 Indian Cucumbers - ₹31/kg

     What would you like to order?

Customer: I need 2kg potatoes and 1kg tomatoes
Bot: Great! I've added to your order:
     - Potatoes: 2kg @ ₹20/kg = ₹40
     - Hybrid Tomatoes: 1kg @ ₹22/kg = ₹22

     Total: ₹62

     Would you like to add anything else or confirm your order?

Customer: Confirm
Bot: Perfect! Please provide your delivery address.

Customer: 123 Main Street, Bangalore
Bot: Order confirmed! 🎉

     Order #ORD-20241030-001
     Items: Potatoes (2kg), Hybrid Tomatoes (1kg)
     Total: ₹62
     Delivery: Saturday
     Payment: Pay on delivery

     Your order will be delivered on Saturday. Thank you!
```

## Troubleshooting

### Database Connection Issues

```bash
# Check if database is running
docker-compose ps

# Restart database
docker-compose restart db

# Check database logs
docker-compose logs db

# Access database directly
docker-compose exec db psql -U agroly -d agroly
```

### Webhook Not Receiving Messages

**Symptoms**: Messages sent to WhatsApp don't trigger bot responses

**Solutions**:
1. Verify webhook URL is accessible from internet (use ngrok for local dev)
2. Check WhatsApp webhook configuration in Meta dashboard
3. Verify `WHATSAPP_VERIFY_TOKEN` in `.env` matches Meta configuration
4. Check application logs: `docker-compose logs -f app`
5. Test webhook endpoint manually:
   ```bash
   curl http://localhost:8000/health
   ```
6. Ensure webhook is subscribed to `messages` field in Meta dashboard

### OpenAI API Errors

**Symptoms**: Bot doesn't respond or shows error messages

**Solutions**:
- Verify your API key is valid and starts with `sk-`
- Check your OpenAI account has sufficient credits
- Review rate limits on your account (upgrade if needed)
- Check logs for specific error messages:
  ```bash
  docker-compose logs -f app | grep -i "openai"
  ```

### Chatwoot Not Receiving Messages

**Symptoms**: Conversations don't appear in Chatwoot

**Solutions**:
1. Verify all Chatwoot environment variables are set correctly
2. Check Chatwoot API key has proper permissions
3. Verify inbox ID and account ID are correct
4. Check application logs for Chatwoot-related errors
5. Test Chatwoot API manually:
   ```bash
   curl -H "api_access_token: YOUR_TOKEN" \
        https://app.chatwoot.com/api/v1/accounts/YOUR_ACCOUNT_ID/inboxes
   ```

### Application Won't Start

**Symptoms**: `docker-compose up` fails

**Solutions**:
1. Check Docker is running: `docker ps`
2. Verify `.env` file exists and has all required variables
3. Check for port conflicts (8000, 5432):
   ```bash
   lsof -i :8000
   lsof -i :5432
   ```
4. Remove old containers and rebuild:
   ```bash
   docker-compose down -v
   docker-compose up -d --build
   ```
5. Check logs for specific errors:
   ```bash
   docker-compose logs app
   ```

### Database Migration Errors

**Symptoms**: Tables not created or migration fails

**Solutions**:
```bash
# Run migrations manually
docker-compose exec app alembic upgrade head

# Check migration status
docker-compose exec app alembic current

# Reset database (WARNING: deletes all data)
docker-compose down -v
docker-compose up -d
```

### Product Catalog Empty

**Symptoms**: Bot says no products available

**Solutions**:
```bash
# Seed products
docker-compose exec app python -m app.scripts.seed_products

# Verify products in database
docker-compose exec db psql -U agroly -d agroly -c "SELECT * FROM products;"
```

## Production Deployment

### Deployment Checklist

- [ ] Use managed PostgreSQL (AWS RDS, Google Cloud SQL, etc.)
- [ ] Set up proper domain with SSL/TLS certificate
- [ ] Use permanent WhatsApp access token (not temporary)
- [ ] Configure webhook URL with production domain
- [ ] Set `APP_ENV=production` in environment variables
- [ ] Set `LOG_LEVEL=ERROR` to reduce log verbosity
- [ ] Enable database backups
- [ ] Set up monitoring and alerting (CloudWatch, Datadog, etc.)
- [ ] Configure rate limiting on webhook endpoint
- [ ] Rotate API keys regularly
- [ ] Set up CI/CD pipeline for automated deployments
- [ ] Configure auto-scaling if needed

### Recommended Platforms

- **AWS**: ECS/Fargate + RDS PostgreSQL
- **Google Cloud**: Cloud Run + Cloud SQL
- **Azure**: Container Instances + Azure Database for PostgreSQL
- **DigitalOcean**: App Platform + Managed PostgreSQL
- **Heroku**: Container Registry + Heroku Postgres

### Environment-Specific Configuration

```bash
# Production .env example
DATABASE_URL=postgresql+asyncpg://user:pass@prod-db.example.com:5432/agroly
OPENAI_API_KEY=sk-prod-key...
WHATSAPP_API_URL=https://graph.facebook.com/v18.0
WHATSAPP_PHONE_NUMBER_ID=prod-phone-id
WHATSAPP_ACCESS_TOKEN=prod-permanent-token
WHATSAPP_VERIFY_TOKEN=prod-secure-token
CHATWOOT_API_URL=https://chatwoot.yourcompany.com
APP_ENV=production
LOG_LEVEL=ERROR
```

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -am 'Add new feature'`
4. Push to the branch: `git push origin feature/your-feature`
5. Submit a pull request

## Support

For issues and questions:
- Check the [Troubleshooting](#troubleshooting) section
- Review application logs: `docker-compose logs -f app`
- Open an issue on GitHub

## License

MIT
