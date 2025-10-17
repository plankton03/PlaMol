"""
Chief Scientist Agent Schema Definitions

This module contains all Pydantic models and TypedDict definitions for the Chief Scientist
agent that corrects scientists and reaches consensus through iterative analysis.
"""

from __future__ import annotations
from typing import List, Optional, Dict, TYPE_CHECKING
from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from ..Scientist.scientist_schemas import ScientistReport


# ============================================================================
# CHIEF SCIENTIST SCHEMAS
# ============================================================================

class ConsensusAnalysis(BaseModel):
    """Chief scientist's analysis of disagreements and agreements"""
    disagreements: Dict[str, str] = Field(..., description="Pairwise disagreements between scientists")
    all_agree_on: List[str] = Field(..., description="Points where all scientists agree")


class Feedback(BaseModel):
    """Feedback given to a specific scientist"""
    scientist_id: str = Field(..., description="ID of the scientist receiving feedback")
    validation_feedback: str = Field(..., description="Feedback on data usage and validation")
    logical_criticism: str = Field(..., description="Critique of the scientist's logical reasoning")
    points_to_reflect: str = Field(..., description="Specific points for the scientist to consider")


