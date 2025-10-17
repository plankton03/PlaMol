"""
Scientist Parser Module

This module contains parsing and data processing methods for the scientist agent.
It handles LLM response parsing, JSON cleaning, and response processing for
scientific analysis and decision-making operations.

Key Features:
    - Parse and clean LLM responses
    - Process scientist analysis results
    - Handle factor impact parsing
    - Format scientific reports
    - Create fallback responses

Author: PlaMol Team
"""

import json
import re
from typing import Dict, Any, Optional
from langchain_core.output_parsers import PydanticOutputParser
from .scientist_schemas import ScientistReport, FactorImpact


class ScientistParser:
    """
    Parser for scientist agent data processing and response parsing.
    
    This class handles all parsing, cleaning, and processing operations
    for the scientist agent's scientific analysis and decision-making.
    """
    
    def __init__(self):
        """Initialize the parser."""
        # Initialize Pydantic output parser
        self.scientist_parser = PydanticOutputParser(pydantic_object=ScientistReport)
    
    # =========================================================================
    # FORMAT INSTRUCTIONS
    # =========================================================================
    
    def get_format_instructions(self) -> str:
        """
        Get format instructions for structured output.
        
        Returns:
            Format instructions string for Pydantic output parser
        """
        return self.scientist_parser.get_format_instructions()
    
    # =========================================================================
    # JSON CLEANING
    # =========================================================================
    
    def clean_json_response(self, response_text: str) -> str:
        """
        Clean LLM response to extract only JSON content.
        
        Removes:
        - <think> tags and their content
        - Text before first { and after last }
        - Markdown code blocks
        
        Args:
            response_text: Raw response text from LLM
            
        Returns:
            Cleaned JSON string
        """
        # Remove <think> tags
        response_text = re.sub(r'<think>.*?</think>', '', response_text, flags=re.DOTALL)
        
        # Extract JSON from markdown code blocks
        if "```json" in response_text:
            json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
            if json_match:
                return json_match.group(1).strip()
        elif "```" in response_text:
            json_match = re.search(r'```\s*(.*?)\s*```', response_text, re.DOTALL)
            if json_match:
                return json_match.group(1).strip()
        
        # Extract content between first { and last }
        json_start = response_text.find('{')
        if json_start != -1:
            response_text = response_text[json_start:]
        
        json_end = response_text.rfind('}')
        if json_end != -1:
            response_text = response_text[:json_end + 1]
        
        return response_text.strip()
    
    # =========================================================================
    # RESPONSE PARSING
    # =========================================================================
    
    def parse_response(self, response_data: Dict[str, Any], scientist_id: str = "scientist_1") -> ScientistReport:
        """
        Parse and validate the LLM response.
        
        Args:
            response_data: Parsed JSON response from LLM
            scientist_id: ID of the scientist performing the analysis
            
        Returns:
            Validated ScientistReport
        """
        try:
            # Extract basic fields
            status = response_data.get("status", "insufficient_evidence")
            decision = response_data.get("decision", "Unable to determine")
            explanation = response_data.get("explanation", "Insufficient data for analysis")
            
            # Parse factor impacts
            factor_impacts = []
            factors_data = response_data.get("factor_impacts", [])
            
            for factor_data in factors_data:
                if isinstance(factor_data, dict):
                    factor_impact = FactorImpact(
                        factor=factor_data.get("factor", ""),
                        value=factor_data.get("value"),
                        direction=factor_data.get("direction", "ambiguous"),
                        weight=float(factor_data.get("weight", 0.5)),
                        rationale=factor_data.get("rationale", ""),
                        source=factor_data.get("source", "other")
                    )
                    factor_impacts.append(factor_impact)
            
            return ScientistReport(
                scientist_id=scientist_id,
                status=status,
                decision=decision,
                explanation=explanation,
                factor_impacts=factor_impacts
            )
            
        except Exception as e:
            # Note: This is a utility function, logging should be handled by the calling agent
            pass  # Caller should handle logging
            return self.create_fallback_response("Unknown query", "Unknown molecule", scientist_id)
    
    # =========================================================================
    # FALLBACK RESPONSES
    # =========================================================================
    
    def create_fallback_response(self, task: str, molecule_name: str, scientist_id: str = "scientist_1") -> ScientistReport:
        """
        Create a fallback response when analysis fails.
        
        Args:
            query: Original query
            molecule_name: Name of the molecule
            scientist_id: ID of the scientist
            
        Returns:
            Fallback ScientistReport
        """
        return ScientistReport(
            scientist_id=scientist_id,
            status="insufficient_evidence",
            decision="Unable to provide a definitive answer due to analysis error",
            explanation=f"Analysis failed for {molecule_name}. The system encountered an error while processing the data and could not complete the scientific evaluation.",
            factor_impacts=[
                FactorImpact(
                    factor="System Error",
                    value=None,
                    direction="ambiguous",
                    weight=1.0,
                    rationale="Technical error prevented proper analysis",
                    source="other"
                )
            ]
        )
    
    # =========================================================================
    # UTILITY METHODS
    # =========================================================================
    
    def validate_scientist_report(self, report: ScientistReport) -> bool:
        """
        Validate that a scientist report has required fields.
        
        Args:
            report: ScientistReport to validate
            
        Returns:
            True if valid, False otherwise
        """
        if not report.scientist_id:
            return False
        if not report.status:
            return False
        if not report.decision:
            return False
        if not report.explanation:
            return False
        return True
    
    def format_factor_impact(self, factor_impact: FactorImpact) -> str:
        """
        Format a factor impact for display.
        
        Args:
            factor_impact: FactorImpact to format
            
        Returns:
            Formatted string representation
        """
        direction_emoji = {
            "positive": "📈",
            "negative": "📉",
            "ambiguous": "❓"
        }
        
        emoji = direction_emoji.get(factor_impact.direction, "❓")
        weight_percent = int(factor_impact.weight * 100)
        
        return f"{emoji} {factor_impact.factor} (Weight: {weight_percent}%)\n   Value: {factor_impact.value}\n   Direction: {factor_impact.direction}\n   Rationale: {factor_impact.rationale}"
