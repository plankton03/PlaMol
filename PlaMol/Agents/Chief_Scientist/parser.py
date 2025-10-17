"""
Chief Scientist Parser Implementation

This module contains all parsing logic for the Chief Scientist agent,
including response cleaning, JSON parsing, and data validation.
"""

import json
import re
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

from .chief_scientist_schemas import ConsensusAnalysis, Feedback


class ChiefScientistParser:
    """
    Parser for Chief Scientist agent responses.
    
    Handles cleaning, parsing, and validation of LLM responses for
    consensus analysis and feedback generation.
    """
    
    def __init__(self):
        """Initialize the parser."""
        pass
    
    def get_format_instructions(self) -> str:
        """
        Get format instructions for Pydantic output parsing.
        
        Returns:
            Format instructions string
        """
        return """
Please provide your response in the following JSON format:

{
    "consensus_analysis": {
        "disagreements": {
            "scientist_1": ["specific disagreement point 1", "specific disagreement point 2"],
            "scientist_2": ["specific disagreement point 1", "specific disagreement point 2"]
        },
        "all_agree_on": ["point 1", "point 2", "point 3"]
    },
    "feedback": [
        {
            "scientist_id": "scientist_1",
            "feedback_type": "disagreement",
            "message": "Specific feedback message",
            "priority": "high"
        },
        {
            "scientist_id": "scientist_2", 
            "feedback_type": "agreement",
            "message": "Specific feedback message",
            "priority": "medium"
        }
    ]
}
"""
    
    def clean_json_response(self, response: str) -> str:
        """
        Clean and extract JSON from LLM response.
        
        Args:
            response: Raw LLM response
            
        Returns:
            Cleaned JSON string
        """
        if not response:
            return "{}"
        
        # Remove any text before the first {
        start_idx = response.find('{')
        if start_idx == -1:
            return "{}"
        
        # Remove any text after the last }
        end_idx = response.rfind('}')
        if end_idx == -1:
            return "{}"
        
        # Extract JSON portion
        json_str = response[start_idx:end_idx + 1]
        
        # Clean up common issues:
        # 1. First, handle escaped characters that should remain escaped
        #    (preserve \\n, \\t, etc. as they are)
        
        # 2. Fix unescaped newlines inside JSON strings
        #    This is a common LLM error where they insert actual newlines
        #    Strategy: Replace literal newlines with spaces (safer than escaping)
        json_str = json_str.replace('\n', ' ').replace('\r', ' ')
        
        # 3. Collapse multiple spaces into single space
        import re
        json_str = re.sub(r'\s+', ' ', json_str)
        
        # 4. Fix escaped quotes that were double-escaped incorrectly
        #    Keep this simple - json.loads handles most escaping
        
        return json_str.strip()
    
    def parse_consensus_response(self, response_data: Dict[str, Any]) -> ConsensusAnalysis:
        """
        Parse consensus analysis from response data.
        
        Args:
            response_data: Parsed JSON response data
            
        Returns:
            ConsensusAnalysis object
        """
        try:
            consensus_data = response_data.get('consensus_analysis', {})
            
            disagreements = consensus_data.get('disagreements', {})
            all_agree_on = consensus_data.get('all_agree_on', [])
            
            return ConsensusAnalysis(
                disagreements=disagreements,
                all_agree_on=all_agree_on
            )
        except Exception as e:
            # Note: This is a utility function, logging should be handled by the calling agent
            pass  # Caller should handle logging
            return ConsensusAnalysis(disagreements={}, all_agree_on=[])
    
    def parse_feedback_response(self, response_data: Dict[str, Any]) -> List[Feedback]:
        """
        Parse feedback list from response data.
        
        Args:
            response_data: Parsed JSON response data
            
        Returns:
            List of Feedback objects
        """
        try:
            feedback_list = response_data.get('feedback', [])
            feedback_objects = []
            
            for feedback_data in feedback_list:
                feedback = Feedback(
                    scientist_id=feedback_data.get('scientist_id', ''),
                    feedback_type=feedback_data.get('feedback_type', 'general'),
                    message=feedback_data.get('message', ''),
                    priority=feedback_data.get('priority', 'medium')
                )
                feedback_objects.append(feedback)
            
            return feedback_objects
        except Exception as e:
            # Note: This is a utility function, logging should be handled by the calling agent
            pass  # Caller should handle logging
            return []
    
    def create_fallback_response(self, scientist_reports: List[Any]) -> Dict[str, Any]:
        """
        Create a fallback response when parsing fails.
        
        Args:
            scientist_reports: List of scientist reports
            
        Returns:
            Fallback response data
        """
        # Create basic consensus analysis
        disagreements = {}
        all_agree_on = []
        
        # Extract scientist IDs
        scientist_ids = [report.scientist_id for report in scientist_reports if hasattr(report, 'scientist_id')]
        
        # Create basic disagreements for each scientist
        for scientist_id in scientist_ids:
            disagreements[scientist_id] = ["Unable to analyze report due to parsing error"]
        
        # Create basic feedback for each scientist
        feedback = []
        for scientist_id in scientist_ids:
            feedback.append({
                "scientist_id": scientist_id,
                "feedback_type": "error",
                "message": "Unable to process your report due to technical issues. Please resubmit.",
                "priority": "high"
            })
        
        return {
            "consensus_analysis": {
                "disagreements": disagreements,
                "all_agree_on": all_agree_on
            },
            "feedback": feedback
        }
    
    def validate_consensus_analysis(self, consensus: ConsensusAnalysis) -> bool:
        """
        Validate consensus analysis data.
        
        Args:
            consensus: ConsensusAnalysis object to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Check if disagreements is a dict
            if not isinstance(consensus.disagreements, dict):
                return False
            
            # Check if all_agree_on is a list
            if not isinstance(consensus.all_agree_on, list):
                return False
            
            # Check if disagreement values are lists
            for scientist_id, disagreements in consensus.disagreements.items():
                if not isinstance(disagreements, list):
                    return False
            
            return True
        except Exception:
            return False
    
    def validate_feedback(self, feedback: List[Feedback]) -> bool:
        """
        Validate feedback list.
        
        Args:
            feedback: List of Feedback objects to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            for fb in feedback:
                # Check required fields
                if not hasattr(fb, 'scientist_id') or not fb.scientist_id:
                    return False
                if not hasattr(fb, 'feedback_type') or not fb.feedback_type:
                    return False
                if not hasattr(fb, 'message') or not fb.message:
                    return False
                if not hasattr(fb, 'priority') or not fb.priority:
                    return False
                
                # Check valid feedback types
                valid_types = ['disagreement', 'agreement', 'clarification', 'error', 'general']
                if fb.feedback_type not in valid_types:
                    return False
                
                # Check valid priorities
                valid_priorities = ['low', 'medium', 'high', 'critical']
                if fb.priority not in valid_priorities:
                    return False
            
            return True
        except Exception:
            return False
    
    def format_consensus_summary(self, consensus: ConsensusAnalysis) -> str:
        """
        Format consensus analysis for display.
        
        Args:
            consensus: ConsensusAnalysis object
            
        Returns:
            Formatted summary string
        """
        summary = "CONSENSUS ANALYSIS SUMMARY\n"
        summary += "=" * 50 + "\n"
        
        # Agreements
        if consensus.all_agree_on:
            summary += f"All scientists agree on: {', '.join(consensus.all_agree_on)}\n"
        else:
            summary += "No points of agreement identified.\n"
        
        # Disagreements
        if consensus.disagreements:
            summary += "\nDisagreements:\n"
            for scientist_id, disagreements in consensus.disagreements.items():
                summary += f"  {scientist_id}: {', '.join(disagreements)}\n"
        else:
            summary += "\nNo disagreements identified.\n"
        
        return summary
    
    def format_feedback_summary(self, feedback: List[Feedback]) -> str:
        """
        Format feedback list for display.
        
        Args:
            feedback: List of Feedback objects
            
        Returns:
            Formatted summary string
        """
        if not feedback:
            return "No feedback generated."
        
        summary = "FEEDBACK SUMMARY\n"
        summary += "=" * 50 + "\n"
        
        for fb in feedback:
            summary += f"Scientist: {fb.scientist_id}\n"
            summary += f"Type: {fb.feedback_type.upper()}\n"
            summary += f"Priority: {fb.priority.upper()}\n"
            summary += f"Message: {fb.message}\n"
            summary += "-" * 30 + "\n"
        
        return summary
