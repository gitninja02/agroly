"""Configuration management using Pydantic Settings.

This module provides centralized configuration management for the Agroly WhatsApp
Ordering Bot using Pydantic Settings. All configuration is loaded from environment
variables with validation.

Usage:
    from app.config import get_settings

    settings = get_settings()

    # Access OpenAI settings
    openai_key = settings.openai.api_key

    # Access WhatsApp settings
    whatsapp_token = settings.whatsapp.access_token

    # Access Database settings
    db_url = settings.database.url

    # Access Chatwoot settings
    chatwoot_key = settings.chatwoot.api_key

    # Access App settings
    env = settings.app.env
    log_level = settings.app.log_level

Environment Variables:
    OpenAI:
        - OPENAI_API_KEY: OpenAI API key (required)

    WhatsApp:
        - WHATSAPP_API_URL: WhatsApp API base URL (default: https://graph.facebook.com/v18.0)
        - WHATSAPP_PHONE_NUMBER_ID: WhatsApp phone number ID (required)
        - WHATSAPP_ACCESS_TOKEN: WhatsApp access token (required)
        - WHATSAPP_VERIFY_TOKEN: Webhook verification token (required)

    Database:
        - DATABASE_URL: PostgreSQL connection URL (required)

    Chatwoot:
        - CHATWOOT_API_URL: Chatwoot API base URL (default: https://app.chatwoot.com)
        - CHATWOOT_API_KEY: Chatwoot API key (required)
        - CHATWOOT_INBOX_ID: Chatwoot inbox ID (required)
        - CHATWOOT_ACCOUNT_ID: Chatwoot account ID (required)

    Redis:
        - REDIS_URL: Redis connection URL (default: redis://localhost:6379/0)

    Application:
        - APP_ENV: Application environment (default: development)
        - LOG_LEVEL: Logging level (default: INFO)
"""


from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class OpenAISettings(BaseSettings):
    """OpenAI API configuration."""

    api_key: str = Field(..., description="OpenAI API key")

    model_config = SettingsConfigDict(
        env_prefix="OPENAI_",
        case_sensitive=False,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        """Validate that API key is not empty or placeholder."""
        if not v or v.startswith("sk-your-") or v == "sk-...":
            raise ValueError("OPENAI_API_KEY must be set to a valid OpenAI API key")
        return v


class WhatsAppSettings(BaseSettings):
    """WhatsApp Business API configuration."""

    api_url: str = Field(
        default="https://graph.facebook.com/v18.0",
        description="WhatsApp API base URL",
    )
    phone_number_id: str = Field(..., description="WhatsApp phone number ID")
    access_token: str = Field(..., description="WhatsApp access token")
    verify_token: str = Field(..., description="Webhook verification token")

    model_config = SettingsConfigDict(
        env_prefix="WHATSAPP_",
        case_sensitive=False,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("phone_number_id", "access_token", "verify_token")
    @classmethod
    def validate_not_placeholder(cls, v: str, info) -> str:
        """Validate that values are not placeholders."""
        field_name = info.field_name
        if not v or v.startswith("your-"):
            raise ValueError(f"WHATSAPP_{field_name.upper()} must be set to a valid value")
        return v


class DatabaseSettings(BaseSettings):
    """Database configuration."""

    url: str = Field(..., description="Database connection URL")

    model_config = SettingsConfigDict(
        env_prefix="DATABASE_",
        case_sensitive=False,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate database URL format."""
        if not v:
            raise ValueError("DATABASE_URL must be set")
        if not v.startswith(("postgresql://", "postgresql+asyncpg://")):
            raise ValueError("DATABASE_URL must be a PostgreSQL connection string")
        return v


class ChatwootSettings(BaseSettings):
    """Chatwoot API configuration."""

    api_url: str = Field(
        default="https://app.chatwoot.com",
        description="Chatwoot API base URL",
    )
    api_key: str = Field(..., description="Chatwoot API key")
    inbox_id: str = Field(..., description="Chatwoot inbox ID")
    account_id: str = Field(..., description="Chatwoot account ID")

    model_config = SettingsConfigDict(
        env_prefix="CHATWOOT_",
        case_sensitive=False,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("api_key", "inbox_id", "account_id")
    @classmethod
    def validate_not_placeholder(cls, v: str, info) -> str:
        """Validate that values are not placeholders."""
        field_name = info.field_name
        if not v or v.startswith("your-"):
            raise ValueError(f"CHATWOOT_{field_name.upper()} must be set to a valid value")
        return v


class RedisSettings(BaseSettings):
    """Redis configuration."""

    url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL",
    )

    model_config = SettingsConfigDict(
        env_prefix="REDIS_",
        case_sensitive=False,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate Redis URL format."""
        if not v:
            raise ValueError("REDIS_URL must be set")
        if not v.startswith(("redis://", "rediss://")):
            raise ValueError("REDIS_URL must be a valid Redis connection string")
        return v


class AppSettings(BaseSettings):
    """Application configuration."""

    env: str = Field(default="development", description="Application environment")
    log_level: str = Field(default="INFO", description="Logging level")

    model_config = SettingsConfigDict(
        env_prefix="APP_",
        case_sensitive=False,
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("env")
    @classmethod
    def validate_env(cls, v: str) -> str:
        """Validate environment value."""
        allowed_envs = ["development", "staging", "production"]
        if v.lower() not in allowed_envs:
            raise ValueError(f"APP_ENV must be one of: {', '.join(allowed_envs)}")
        return v.lower()

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        allowed_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in allowed_levels:
            raise ValueError(f"LOG_LEVEL must be one of: {', '.join(allowed_levels)}")
        return v.upper()


class Settings(BaseSettings):
    """Main settings class that aggregates all configuration."""

    openai: OpenAISettings = Field(default_factory=OpenAISettings)
    whatsapp: WhatsAppSettings = Field(default_factory=WhatsAppSettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    chatwoot: ChatwootSettings = Field(default_factory=ChatwootSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    app: AppSettings = Field(default_factory=AppSettings)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


# Global settings instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get or create the global settings instance.

    Returns:
        Settings: The application settings instance.
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reload_settings() -> Settings:
    """Reload settings from environment variables.

    Useful for testing or when environment variables change.

    Returns:
        Settings: The newly loaded settings instance.
    """
    global _settings
    _settings = Settings()
    return _settings
