# Configuration Module

This module provides centralized configuration management using Pydantic Settings with environment variable validation.

## Features

- **Type-safe configuration**: All settings are validated using Pydantic
- **Environment variable loading**: Automatically loads from `.env` file
- **Validation**: Ensures required variables are set and have valid values
- **Organized structure**: Settings grouped by service (OpenAI, WhatsApp, Database, Chatwoot, App)
- **Singleton pattern**: Single global settings instance

## Usage

### Basic Usage

```python
from app.config import get_settings

# Get settings instance
settings = get_settings()

# Access configuration
openai_key = settings.openai.api_key
whatsapp_token = settings.whatsapp.access_token
db_url = settings.database.url
```

### In FastAPI Application

```python
from fastapi import FastAPI, Depends
from app.config import get_settings, Settings

app = FastAPI()

@app.get("/")
async def root(settings: Settings = Depends(get_settings)):
    return {"env": settings.app.env}
```

### In Services

```python
from app.config import get_settings

class DatabaseService:
    def __init__(self):
        settings = get_settings()
        self.db_url = settings.database.url
```

## Configuration Groups

### OpenAI Settings
- `api_key`: OpenAI API key (required)

### WhatsApp Settings
- `api_url`: WhatsApp API base URL (default: https://graph.facebook.com/v18.0)
- `phone_number_id`: WhatsApp phone number ID (required)
- `access_token`: WhatsApp access token (required)
- `verify_token`: Webhook verification token (required)

### Database Settings
- `url`: PostgreSQL connection URL (required)

### Chatwoot Settings
- `api_url`: Chatwoot API base URL (default: https://app.chatwoot.com)
- `api_key`: Chatwoot API key (required)
- `inbox_id`: Chatwoot inbox ID (required)
- `account_id`: Chatwoot account ID (required)

### App Settings
- `env`: Application environment (default: development)
- `log_level`: Logging level (default: INFO)

## Environment Variables

All configuration is loaded from environment variables. Create a `.env` file in the project root:

```bash
# OpenAI
OPENAI_API_KEY=sk-your-key-here

# WhatsApp
WHATSAPP_PHONE_NUMBER_ID=123456789
WHATSAPP_ACCESS_TOKEN=your-token
WHATSAPP_VERIFY_TOKEN=your-verify-token

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/agroly

# Chatwoot
CHATWOOT_API_KEY=your-chatwoot-key
CHATWOOT_INBOX_ID=123
CHATWOOT_ACCOUNT_ID=456

# Application
APP_ENV=development
LOG_LEVEL=INFO
```

## Validation

The configuration module validates:
- Required fields are present
- API keys are not placeholder values
- Database URL is a valid PostgreSQL connection string
- Environment is one of: development, staging, production
- Log level is one of: DEBUG, INFO, WARNING, ERROR, CRITICAL

If validation fails, a `ValidationError` will be raised with details about the issue.

## Testing

For testing, you can reload settings with different environment variables:

```python
import os
from app.config import reload_settings

# Set test environment variables
os.environ["OPENAI_API_KEY"] = "sk-test-key"
os.environ["DATABASE_URL"] = "postgresql+asyncpg://test:test@localhost:5432/test"

# Reload settings
settings = reload_settings()
```
