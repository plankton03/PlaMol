"""
Questioner Agent Schema Definitions

This module contains all Pydantic models and TypedDict definitions for the Questioner
multi-agent knowledge gathering system.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ============================================================================
# QUESTIONER AGENT SCHEMAS
# ============================================================================


class KnowledgeGap(BaseModel):
    """A specific piece of information we need."""
    description: str
    reason: str
    questions: List[Question] = Field(default_factory=list, description="Sub-questions for this knowledge gap")
    resolved: bool = Field(default=False, description="Whether the knowledge gap has been resolved")

class Question(BaseModel):
    """Individual sub-question in the knowledge gathering process."""
    question: str = Field(..., description="The actual sub-question text")
    reasoning: str = Field(..., description="Explanation of why this question was generated")
    status: str = Field(..., description="Answer status: pending, fully_answered, partially_answered, not_found, in_progress, failed")
    sources: List[str] = Field(..., description="List of URLs that were useful.")
    answer: str = Field(..., description="Short answer string or 'not found'.")

class KnowledgePack(BaseModel):
    """Complete knowledge package from the questioner system."""
    has_final_answer: bool = Field(..., description="Whether we have a final answer to the query")
    has_enough_info: bool = Field(..., description="Whether we have enough information to answer the query")
    knowledge_gaps: List[KnowledgeGap] = Field(default_factory=list, description="Original knowledge gaps identified")