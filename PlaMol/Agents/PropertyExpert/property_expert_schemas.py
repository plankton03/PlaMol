"""
Property Expert Schemas

This module defines the schemas for the PropertyExpert agent, which selects
and invokes the appropriate GNN-based prediction tool.
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field


class ToolSelection(BaseModel):
    """Schema for tool selection by the PropertyExpert."""
    
    selected_tool: Literal[
        "bbbp_predictor",
        "hiv_inhibitor_predictor", 
        "logd_predictor",
        "functional_groups",
        "side_effect_predictor",
        "solubility_predictor",
        "toxicity_predictor"
    ] = Field(
        ..., 
        description="The tool selected to analyze the molecular property"
    )
    
    reasoning: str = Field(
        ...,
        description="Explanation of why this tool was selected based on the task and query"
    )
    
    confidence: Literal["high", "medium", "low"] = Field(
        ...,
        description="Confidence level in this tool selection"
    )


class ExpertAnalysis(BaseModel):
    """Schema for the complete expert analysis result."""
    
    selected_tool: str = Field(
        ...,
        description="Name of the tool that was used"
    )
    
    tool_reasoning: str = Field(
        ...,
        description="Why this tool was selected"
    )
    
    confidence: str = Field(
        ...,
        description="Confidence in the tool selection"
    )
    
    prediction_result: dict = Field(
        ...,
        description="Raw prediction result from the selected tool"
    )
    
    smiles: str = Field(
        ...,
        description="SMILES string that was analyzed"
    )
    
    molecule_name: str = Field(
        ...,
        description="Name of the molecule analyzed"
    )

