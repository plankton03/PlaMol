"""
Database Layer for PlaMol API v2

Async SQLite with simplified schema - single sessions table with JSON blob for results.
"""

import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path

from sqlalchemy import Column, String, DateTime, Text, select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base


# Database configuration
DB_PATH = Path(__file__).parent.parent / "plamol_v2.db"
DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"

# Create base and engine
Base = declarative_base()
engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


# =============================================================================
# DATABASE MODEL
# =============================================================================

class SessionDB(Base):
    """Session storage with JSON result blob."""
    __tablename__ = "sessions"
    
    id = Column(String, primary_key=True)
    prompt = Column(Text, nullable=False)
    agent_mode = Column(String, nullable=False)
    status = Column(String, default="pending")  # pending, running, completed, failed
    
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    # Store all results as JSON blob
    result = Column(Text, nullable=True)  # JSON string
    error_message = Column(Text, nullable=True)


# =============================================================================
# DATABASE INITIALIZATION
# =============================================================================

async def init_db():
    """Initialize database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print(f"✅ Database initialized at: {DB_PATH}")


async def close_db():
    """Close database connections."""
    await engine.dispose()


# =============================================================================
# DATABASE OPERATIONS
# =============================================================================

async def create_session(
    session_id: str,
    prompt: str,
    agent_mode: str
) -> SessionDB:
    """Create a new session."""
    async with AsyncSessionLocal() as db:
        session = SessionDB(
            id=session_id,
            prompt=prompt,
            agent_mode=agent_mode,
            status="pending",
            created_at=datetime.utcnow()
        )
        db.add(session)
        await db.commit()
        await db.refresh(session)
        return session


async def get_session(session_id: str) -> Optional[SessionDB]:
    """Get session by ID."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(SessionDB).where(SessionDB.id == session_id)
        )
        return result.scalar_one_or_none()


async def update_session(
    session_id: str,
    updates: Dict[str, Any]
) -> Optional[SessionDB]:
    """Update session with new data."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(SessionDB).where(SessionDB.id == session_id)
        )
        session = result.scalar_one_or_none()
        
        if session:
            for key, value in updates.items():
                # Handle JSON serialization for result field
                if key == "result" and isinstance(value, dict):
                    value = json.dumps(value)
                setattr(session, key, value)
            
            await db.commit()
            await db.refresh(session)
        
        return session


async def list_sessions(limit: int = 50) -> List[SessionDB]:
    """Get all sessions, ordered by most recent."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(SessionDB)
            .order_by(SessionDB.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def parse_result(session: SessionDB) -> Optional[Dict[str, Any]]:
    """Parse JSON result from session."""
    if session.result:
        try:
            return json.loads(session.result)
        except json.JSONDecodeError:
            return None
    return None

