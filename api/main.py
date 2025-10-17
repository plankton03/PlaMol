"""
PlaMol API v2 - FastAPI Backend

Simplified architecture with Redis pub/sub streaming and clean async handling.
"""

import os
import uuid
import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse

from models import (
    AnalyzeRequest,
    AnalyzeResponse,
    SessionResponse,
    SessionListItem
)
from database import (
    init_db,
    close_db,
    create_session,
    get_session,
    update_session,
    list_sessions,
    parse_result
)
from events import (
    init_redis,
    close_redis,
    EventSubscriber,
    publish_event
)
from workflow import run_workflow


# =============================================================================
# APP INITIALIZATION
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown."""
    # Startup
    print("=" * 80)
    print("🚀 Starting PlaMol API v2")
    print("=" * 80)
    
    # Initialize database
    await init_db()
    
    # Initialize Redis (with fallback)
    await init_redis()
    
    print("=" * 80)
    print("✅ API Server Ready")
    print("=" * 80)
    
    yield
    
    # Shutdown
    print("\n🛑 Shutting down PlaMol API v2")
    await close_redis()
    await close_db()


app = FastAPI(
    title="PlaMol API v2",
    description="Multi-agent molecular analysis system with SSE streaming",
    version="2.0.0",
    lifespan=lifespan
)

# Configure CORS from environment or defaults
cors_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# BACKGROUND TASK
# =============================================================================

async def run_analysis_task(session_id: str, prompt: str, agent_mode: str):
    """Background task that runs the PlaMol workflow."""
    try:
        # Update status to running
        await update_session(session_id, {"status": "running"})
        
        # Run workflow with timeout
        result = await asyncio.wait_for(
            run_workflow(session_id, prompt, agent_mode),
            timeout=900.0  # 5 minute timeout,
        )
        
        # Update session with results
        await update_session(session_id, {
            "status": "completed",
            "completed_at": datetime.utcnow(),
            "result": result
        })
        
        # Send completion event
        await publish_event(session_id, "complete", {
            "session_id": session_id
        })
        
    except asyncio.TimeoutError:
        await update_session(session_id, {
            "status": "failed",
            "completed_at": datetime.utcnow(),
            "error_message": "Analysis timed out after 5 minutes"
        })
        await publish_event(session_id, "error", {
            "message": "Analysis timed out"
        })
        
    except Exception as e:
        await update_session(session_id, {
            "status": "failed",
            "completed_at": datetime.utcnow(),
            "error_message": str(e)
        })
        await publish_event(session_id, "error", {
            "message": str(e)
        })


# =============================================================================
# ENDPOINTS
# =============================================================================

@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "PlaMol API v2",
        "version": "2.0.0",
        "status": "running",
        "endpoints": {
            "analyze": "POST /api/v1/analyze",
            "stream": "GET /api/v1/stream/{session_id}",
            "session": "GET /api/v1/session/{session_id}",
            "sessions": "GET /api/v1/sessions"
        }
    }


@app.post("/api/v1/analyze", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest, background_tasks: BackgroundTasks):
    """
    Start a new molecular analysis.
    
    Returns session_id immediately and runs workflow in background.
    Client should connect to /api/v1/stream/{session_id} for real-time updates.
    """
    session_id = str(uuid.uuid4())
    
    try:
        # Create session in database
        await create_session(
            session_id=session_id,
            prompt=request.prompt,
            agent_mode=request.agent_mode
        )
        
        # Start workflow in background
        background_tasks.add_task(
            run_analysis_task,
            session_id,
            request.prompt,
            request.agent_mode
        )
        
        return AnalyzeResponse(
            session_id=session_id,
            status="pending",
            message=f"Analysis started. Connect to /api/v1/stream/{session_id} for updates."
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/stream/{session_id}")
async def stream_events(session_id: str):
    """
    SSE endpoint for streaming analysis events in real-time.
    
    Events: agent_thinking, properties, knowledge, answer, complete, error
    """
    # Check session exists
    session = await get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    async def event_generator():
        """Generate SSE events."""
        try:
            # Send connection event
            yield {
                "event": "connected",
                "data": json.dumps({
                    "session_id": session_id,
                    "timestamp": datetime.utcnow().isoformat()
                })
            }
            
            # Subscribe to events
            subscriber = EventSubscriber(session_id)
            async for event in subscriber.subscribe():
                yield {
                    "event": event.get("event", "message"),
                    "data": json.dumps(event.get("data", {}))
                }
                
        except Exception as e:
            yield {
                "event": "error",
                "data": json.dumps({
                    "message": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                })
            }
    
    return EventSourceResponse(event_generator())


@app.get("/api/v1/session/{session_id}", response_model=SessionResponse)
async def get_session_details(session_id: str):
    """
    Get complete session data including final results.
    
    Works even if client missed the streaming events.
    """
    session = await get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SessionResponse(
        id=session.id,
        prompt=session.prompt,
        agent_mode=session.agent_mode,
        status=session.status,
        created_at=session.created_at,
        completed_at=session.completed_at,
        result=parse_result(session),
        error_message=session.error_message
    )


@app.get("/api/v1/sessions", response_model=List[SessionListItem])
async def get_sessions(limit: int = 50):
    """
    Get list of all sessions (most recent first).
    
    Args:
        limit: Maximum sessions to return (max 100)
    """
    if limit > 100:
        limit = 100
    
    sessions = await list_sessions(limit=limit)
    
    return [
        SessionListItem(
            id=session.id,
            prompt=session.prompt,
            agent_mode=session.agent_mode,
            status=session.status,
            created_at=session.created_at,
            completed_at=session.completed_at
        )
        for session in sessions
    ]


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Test database
        sessions = await list_sessions(limit=1)
        db_status = "healthy"
    except Exception:
        db_status = "unhealthy"
    
    # Check Redis status (already set during init)
    from events import use_redis
    redis_status = "connected" if use_redis else "fallback"
    
    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "database": db_status,
        "redis": redis_status
    }


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "=" * 80)
    print("Starting PlaMol API v2")
    print("=" * 80)
    print("API Documentation: http://localhost:8000/docs")
    print("=" * 80 + "\n")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

