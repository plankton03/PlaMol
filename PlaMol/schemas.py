"""
PlaMol Schema Definitions

This module contains all Pydantic models and TypedDict definitions for the PlaMol
multi-agent molecular property prediction system.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, TypedDict, Annotated, Literal
from pydantic import BaseModel, Field
from langgraph.graph.message import add_messages

from .Agents.Questioner.questioner_schemas import KnowledgePack
from .Agents.Scientist.scientist_schemas import ScientistReport
from .Agents.Chief_Scientist.chief_scientist_schemas import ConsensusAnalysis, Feedback


# ============================================================================
# CORE SCHEMAS
# ============================================================================


class ReasoningPoint(BaseModel):
    """A single reasoning point with explanation."""
    point: str = Field(..., description="Brief point summary")
    explanation: str = Field(..., description="Complete explanation citing rules/logic and exact context values")


class FinalAnswer(BaseModel):
    """Final answer object for the complete analysis."""
    short_answer: str = Field(..., description="Final short answer at most 10 words")
    reasoning: List[ReasoningPoint] = Field(..., description="Reasoning points behind the short answer")
    caution: List[str] = Field(..., description="List of uncertainties, missing data, or conflicts")


# ============================================================================
# CHIEF SCIENTIST SCHEMAS
# =========================================================================
class AnalysisIteration(BaseModel):
    """One consensus iteration entry (value inside iterations dict)."""
    consensus_analysis: Optional['ConsensusAnalysis'] = Field(None, description="Chief scientist's consensus analysis")
    feedback: List['Feedback'] = Field(default_factory=list, description="Feedback given to each scientist")
    scientist_reports: List[ScientistReport] = Field(default_factory=list, description="Scientist reports for this iteration")


class AnalysisPhase(BaseModel):
    """Container for all consensus iterations and counters."""
    current_iteration: int = Field(..., description="Current iteration number")
    status: Literal["complete", "incomplete"] = Field(..., description="Status for this iteration")

    iterations: Dict[int, AnalysisIteration] = Field(default_factory=dict, description="iteration_id -> iteration data")


# ============================================================================
# GRAPH STATE
# =========================================================================

from .Agents.Normalizer.normalizer_schemas import MoleculeRef, Task
from .Agents.Structural_Analyzer.structural_analyzer_schemas import StructProfile
from .Agents.PropertyExpert.property_expert_schemas import ExpertAnalysis

class GraphState(TypedDict):
    """Main graph state for the multi-agent system."""
    # Input fields
    raw_input: str
    
    # Communication
    messages: Annotated[List[Dict[str, Any]], add_messages]
    
    # Output fields
    molecule_ref: MoleculeRef
    task: Task
    struct_profile: StructProfile
    knowledge_package: KnowledgePack  # KnowledgePackage from Questioner agent
    expert_analysis: ExpertAnalysis  # GNN-based property prediction from PropertyExpert agent

    analysis_phase: AnalysisPhase  # Chief scientist's consensus analysis container

    final_answer: FinalAnswer
    