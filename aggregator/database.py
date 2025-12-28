import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import text

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@db:5432/log_db")

# Async engine
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_size=10,
    max_overflow=20,
    isolation_level="READ_COMMITTED"  # EXPLICIT isolation level!
)

# Async session maker
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()

# Database initialization
async def init_db():
    """Create tables with deduplication constraint"""
    async with engine.begin() as conn:
        # Drop and recreate (untuk development)
        await conn.execute(text("DROP TABLE IF EXISTS events CASCADE"))
        await conn.execute(text("DROP TABLE IF EXISTS stats CASCADE"))
        
        # Events table dengan UNIQUE constraint
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS events (
                id SERIAL PRIMARY KEY,
                topic VARCHAR(255) NOT NULL,
                event_id VARCHAR(255) NOT NULL,
                source VARCHAR(255) NOT NULL,
                payload JSONB NOT NULL,
                timestamp TIMESTAMPTZ NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                CONSTRAINT unique_topic_event UNIQUE (topic, event_id)
            )
        """))
        
        # Stats table untuk tracking
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS stats (
                id SERIAL PRIMARY KEY,
                total_received BIGINT DEFAULT 0,
                unique_inserted BIGINT DEFAULT 0,
                duplicates_rejected BIGINT DEFAULT 0
            )
        """))
        
        # Insert initial stats
        await conn.execute(text("""
            INSERT INTO stats (total_received, unique_inserted, duplicates_rejected)
            VALUES (0, 0, 0)
        """))
        
    print("✅ Database initialized with async SQLAlchemy")

async def get_db():
    """Dependency untuk FastAPI"""
    async with async_session() as session:
        yield session
