"""
Property Expert Parser

This module contains parsing logic for PropertyExpert agent responses.
"""

import re
import json
from typing import Dict, Any
from .property_expert_schemas import ToolSelection, ExpertAnalysis


class PropertyExpertParser:
    """Parser for PropertyExpert agent responses."""
    
    def clean_json_response(self, response: str) -> str:
        """
        Clean and extract JSON from LLM response.
        
        Args:
            response: Raw response from LLM
            
        Returns:
            Cleaned JSON string
        """
        # Remove markdown code blocks
        response = re.sub(r'```json\s*', '', response)
        response = re.sub(r'```\s*', '', response)
        
        # Try to find JSON object
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            return json_match.group(0)
        
        return response.strip()
    
    def parse_tool_selection(self, response_data: Dict[str, Any]) -> ToolSelection:
        """
        Parse tool selection response into ToolSelection schema.
        
        Args:
            response_data: Parsed JSON response
            
        Returns:
            ToolSelection object
        """
        return ToolSelection(
            selected_tool=response_data.get("selected_tool", "functional_groups"),
            reasoning=response_data.get("reasoning", "No reasoning provided"),
            confidence=response_data.get("confidence", "low")
        )
    
    def create_expert_analysis(
        self,
        tool_selection: ToolSelection,
        prediction_result: Dict[str, Any],
        smiles: str,
        molecule_name: str
    ) -> ExpertAnalysis:
        """
        Create complete expert analysis from tool selection and prediction.
        
        Args:
            tool_selection: The selected tool and reasoning
            prediction_result: Result from the prediction tool
            smiles: SMILES string
            molecule_name: Name of the molecule
            
        Returns:
            ExpertAnalysis object
        """
        return ExpertAnalysis(
            selected_tool=tool_selection.selected_tool,
            tool_reasoning=tool_selection.reasoning,
            confidence=tool_selection.confidence,
            prediction_result=prediction_result,
            smiles=smiles,
            molecule_name=molecule_name
        )
    
    def create_fallback_selection(self) -> ToolSelection:
        """
        Create fallback tool selection when parsing fails.
        
        Returns:
            Fallback ToolSelection
        """
        return ToolSelection(
            selected_tool="functional_groups",
            reasoning="Failed to parse tool selection, defaulting to functional groups analysis",
            confidence="low"
        )

