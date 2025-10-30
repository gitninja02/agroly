"""
Celery application configuration for background task processing.
"""
from pathlib import Path

from celery import Celery
from celery.signals import setup_logging
from dotenv import load_dotenv

from app.config import get_settings
from app.logger import get_logger

# Load environment variables from .env file
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

# Get settings
settings = get_settings()

# Create Celery app
celery_app = Celery(
    "agroly_bot",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes max
    task_soft_time_limit=240,  # 4 minutes soft limit
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    # Logging configuration
    worker_log_format="[%(asctime)s: %(levelname)s/%(processName)s] %(name)s: %(message)s",
    worker_task_log_format="[%(asctime)s: %(levelname)s/%(processName)s][%(task_name)s(%(task_id)s)] %(name)s: %(message)s",
)


@setup_logging.connect
def config_loggers(*args, **kwargs):
    """Configure logging for Celery workers."""
    from logging.config import dictConfig

    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "[%(asctime)s: %(levelname)s/%(processName)s] %(name)s: %(message)s",
                },
                "task": {
                    "format": "[%(asctime)s: %(levelname)s/%(processName)s][%(task_name)s(%(task_id)s)] %(name)s: %(message)s",
                },
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                    "level": settings.app.log_level,
                },
            },
            "root": {
                "level": settings.app.log_level,
                "handlers": ["console"],
            },
            "loggers": {
                "celery": {
                    "level": settings.app.log_level,
                    "handlers": ["console"],
                    "propagate": False,
                },
                "app": {
                    "level": settings.app.log_level,
                    "handlers": ["console"],
                    "propagate": False,
                },
            },
        }
    )


# Auto-discover tasks
celery_app.autodiscover_tasks(["app.tasks"])

# Set up logging
logging = get_logger()
logging.info("Celery app initialized")
