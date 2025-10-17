"""
Pydantic Models for PlaMol API v2

Simplified data models with consistent snake_case naming.
"""

from typing import Optional, Literal, Any, Dict
from pydantic import BaseModel, Field
from datetime import datetime


# =============================================================================
# REQUEST MODELS
# =============================================================================

class AnalyzeRequest(BaseModel):
    """Request to start a new analysis."""
    prompt: str = Field(..., description="User's molecular analysis query")
    agent_mode: Literal["single-agent", "multi-agent"] = Field(
        default="multi-agent",
        description="Analysis mode"
    )


# =============================================================================
# RESPONSE MODELS
# =============================================================================

class AnalyzeResponse(BaseModel):
    """Response from analyze endpoint."""
    session_id: str
    status: str
    message: str


class SessionResponse(BaseModel):
    """Complete session data."""
    id: str
    prompt: str
    agent_mode: str
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


class SessionListItem(BaseModel):
    """Session list item for history."""
    id: str
    prompt: str
    agent_mode: str
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None


# =============================================================================
# EVENT MODELS (for SSE streaming)
# =============================================================================

class EventBase(BaseModel):
    """Base event structure."""
    event: str
    timestamp: str
    data: Dict[str, Any]

