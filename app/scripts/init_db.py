"""
Database initialization script to run migrations on startup.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from alembic import command  # type: ignore[attr-defined]
from alembic.config import Config

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables from .env file
load_dotenv(project_root / ".env")

from app.logger import get_logger

logging = get_logger()


def run_migrations():
    """Run Alembic migrations to upgrade database to latest version."""
    try:
        # Get the alembic.ini path
        alembic_ini_path = project_root / "alembic.ini"
        logging.info(f"Looking for alembic.ini at: {alembic_ini_path}")

        if not alembic_ini_path.exists():
            logging.error(f"alembic.ini not found at {alembic_ini_path}")
            sys.exit(1)

        # Create Alembic config
        logging.info("Creating Alembic config...")
        alembic_cfg = Config(str(alembic_ini_path))

        # Set the database URL from environment
        database_url = os.getenv("DATABASE_URL")
        if database_url:
            # Convert asyncpg URL to psycopg2 for Alembic
            sync_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
            # Mask password in log
            safe_url = sync_url.split("@")[1] if "@" in sync_url else sync_url
            logging.info(f"Using DATABASE_URL from environment: ...@{safe_url}")
            alembic_cfg.set_main_option("sqlalchemy.url", sync_url)
        else:
            logging.warning("No DATABASE_URL found in environment")

        # Run migrations
        logging.info("Starting database migrations (this may take a moment)...")
        logging.info("Checking current database revision...")

        try:
            # First check current revision
            from sqlalchemy import create_engine

            from alembic.runtime.migration import MigrationContext
            from alembic.script import ScriptDirectory

            engine = create_engine(sync_url)
            with engine.connect() as conn:
                context = MigrationContext.configure(conn)
                current_rev = context.get_current_revision()
                logging.info(f"Current database revision: {current_rev or 'None (empty database)'}")

            script = ScriptDirectory.from_config(alembic_cfg)
            head_rev = script.get_current_head()
            logging.info(f"Target revision (head): {head_rev}")

            if current_rev == head_rev:
                logging.info("Database is already up to date!")
                return

        except Exception as e:
            logging.warning(f"Could not check current revision: {e}")

        logging.info("Applying migrations...")
        command.upgrade(alembic_cfg, "head")
        logging.info("✓ Database migrations completed successfully")

    except Exception as e:
        logging.error(f"✗ Failed to run migrations: {e}", exc_info=True)
        sys.exit(1)


async def run_migrations_async():
    """Run Alembic migrations asynchronously to upgrade database to latest version."""
    import asyncio

    from alembic import command
    from alembic.config import Config

    try:
        # Get the alembic.ini path
        alembic_ini_path = project_root / "alembic.ini"

        if not alembic_ini_path.exists():
            logging.error(f"alembic.ini not found at {alembic_ini_path}")
            raise FileNotFoundError(f"alembic.ini not found at {alembic_ini_path}")

        # Create Alembic config
        alembic_cfg = Config(str(alembic_ini_path))

        # Set the database URL from environment
        database_url = os.getenv("DATABASE_URL")
        if database_url:
            # Convert asyncpg URL to psycopg2 for Alembic
            sync_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
            alembic_cfg.set_main_option("sqlalchemy.url", sync_url)
            logging.info("Using DATABASE_URL from environment (converted to sync driver)")

        # Run migrations asynchronously by running the sync command in a thread
        logging.info("Running database migrations...")
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, command.upgrade, alembic_cfg, "head")
        logging.info("Database migrations completed successfully")

    except Exception as e:
        logging.error(f"Failed to run migrations: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    run_migrations()
