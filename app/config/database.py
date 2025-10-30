"""
Database configuration and session management for async SQLAlchemy.
"""
from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import AsyncAdaptedQueuePool

from app.logger import get_logger

logging = get_logger()

# Create declarative base for models
Base = declarative_base()

# Global engine and session factory
_engine: AsyncEngine | None = None
_async_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine(database_url: str, echo: bool = False) -> AsyncEngine:
    """
    Create and configure async SQLAlchemy engine with connection pooling.

    Args:
        database_url: PostgreSQL connection URL (must use asyncpg driver)
        echo: Whether to log SQL statements

    Returns:
        Configured AsyncEngine instance
    """
    global _engine

    if _engine is None:
        _engine = create_async_engine(
            database_url,
            echo=echo,
            pool_pre_ping=True,  # Verify connections before using
            pool_size=10,  # Number of connections to maintain
            max_overflow=20,  # Additional connections when pool is full
            pool_recycle=3600,  # Recycle connections after 1 hour
            poolclass=AsyncAdaptedQueuePool,
        )
        logging.info("Database engine created successfully")

    return _engine


def get_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """
    Create session factory for database operations.

    Args:
        engine: AsyncEngine instance

    Returns:
        Session factory for creating database sessions
    """
    global _async_session_factory

    if _async_session_factory is None:
        _async_session_factory = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,  # Don't expire objects after commit
            autocommit=False,
            autoflush=False,
        )
        logging.info("Session factory created successfully")

    return _async_session_factory


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for getting database sessions in FastAPI endpoints.

    Yields:
        AsyncSession instance

    Example:
        @app.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db_session)):
            result = await db.execute(select(User))
            return result.scalars().all()
    """
    if _async_session_factory is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")

    async with _async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db(database_url: str, echo: bool = False) -> None:
    """
    Initialize database engine and session factory.

    Args:
        database_url: PostgreSQL connection URL
        echo: Whether to log SQL statements
    """
    engine = get_engine(database_url, echo)
    get_session_factory(engine)
    logging.info("Database initialized successfully")


async def close_db() -> None:
    """
    Close database engine and cleanup resources.
    Should be called on application shutdown.
    """
    global _engine, _async_session_factory

    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _async_session_factory = None
        logging.info("Database connection closed")


async def check_db_connection() -> bool:
    """
    Check if database connection is healthy.

    Returns:
        True if connection is healthy, False otherwise
    """
    try:
        if _engine is None:
            return False

        async with _engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logging.error(f"Database connection check failed: {e}")
        return False
