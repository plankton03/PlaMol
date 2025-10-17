"""
Normalizer Parser Module

This module contains parsing and formatting utilities for the normalizer agent.
It handles ONLY JSON parsing and response formatting - no business logic.

Key Features:
    - Parse and clean LLM responses (JSON extraction)
    - Format molecule information for display
    - Parse task extraction responses

Author: PlaMol Team
"""

import json
import re
from .normalizer_schemas import MoleculeRef, Task


class NormalizerParser:
    """
    Parser for normalizer agent - handles ONLY parsing and formatting.
    
    This class is responsible for:
    - Cleaning and parsing JSON responses from LLM
    - Formatting data for display
    
    It does NOT handle:
    - Business logic
    - External API calls
    - Data validation or enrichment
    """
    
    def __init__(self):
        """Initialize the parser."""
        pass
    
    def format_molecule_info(self, molecule_ref: MoleculeRef) -> str:
        """
        Format molecule reference into readable string for LLM prompt.
        
        Args:
            molecule_ref: Molecule reference to format
            
        Returns:
            Formatted string with molecule information
        """
        return (
            f"Molecule Information:\n"
            f"- Common Name: {molecule_ref.common_name}\n"
            f"- IUPAC Name: {molecule_ref.iupac_name or 'N/A'}\n"
            f"- SMILES: {molecule_ref.smiles}\n"
            f"- InChI Key: {molecule_ref.inchi_key or 'N/A'}\n"
            f"- Molecular Formula: {molecule_ref.molecular_formula or 'N/A'}"
        )
    
    # =========================================================================
    # TASK PROCESSING
    # =========================================================================
    
    def process_task_response(self, response_text: str, raw_input: str) -> Task:
        """
        Process LLM response for task extraction.
        
        Args:
            response_text: Raw response text from LLM
            raw_input: Original raw input string
            
        Returns:
            Task object with extracted task query
        """
        cleaned_response = self.clean_json_response(response_text)
        
        try:
            response_data = json.loads(cleaned_response)
            task_query = response_data.get("task_query", raw_input)
            return Task(task_query=task_query)
            
        except json.JSONDecodeError as e:
            print(f"❌ Task extraction parsing failed: {e}")
            return Task(task_query=raw_input)
    
    # =========================================================================
    # UTILITY METHODS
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
