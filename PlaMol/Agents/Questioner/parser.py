"""
Questioner Parser Module

This module contains parsing and data processing methods for the questioner agents.
It handles LLM response parsing, JSON cleaning, and response processing for
reflection, planning, and search operations.

Key Features:
    - Parse and clean LLM responses
    - Process reflection analysis results
    - Process planning results
    - Handle search query generation and answer processing
    - Format instructions for structured output

Author: PlaMol Team
"""

import json
import re
from typing import Dict, Any, Optional
from langchain_core.output_parsers import PydanticOutputParser
from .questioner_schemas import KnowledgePack, KnowledgeGap, Question


class QuestionerParser:
    """
    Parser for questioner agent data processing and response parsing.
    
    This class handles all parsing, cleaning, and processing operations
    for the reflection, planning, and search agents.
    """
    
    def __init__(self):
        """Initialize the parser."""
        # Initialize Pydantic output parsers
        self.reflection_parser = PydanticOutputParser(pydantic_object=KnowledgePack)
        self.planner_parser = PydanticOutputParser(pydantic_object=KnowledgePack)
    
    # =========================================================================
    # FORMAT INSTRUCTIONS
    # =========================================================================
    
    def get_format_instructions(self) -> str:
        """
        Get format instructions for structured output.
        
        Returns:
            Format instructions string for Pydantic output parser
        """
        return self.reflection_parser.get_format_instructions()
    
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
    # REFLECTION PARSING
    # =========================================================================
    
    # Note: Reflection parsing is now handled directly in the ReflectionAgent
    # to work with GraphState and updated schemas
    
    # =========================================================================
    # PLANNER PARSING
    # =========================================================================
    
    def parse_planner_response(self, response_data: Dict[str, Any], knowledge_pack: KnowledgePack) -> KnowledgePack:
        """
        Parse planner response and update knowledge pack.
        
        Args:
            response_data: Parsed JSON response from planner LLM
            knowledge_pack: Current knowledge pack to update
            
        Returns:
            Updated KnowledgePack with questions
        """
        # Process questions for each knowledge gap
        knowledge_gaps = response_data.get("knowledge_gaps", [])
        if knowledge_gaps:
            for i, gap_data in enumerate(knowledge_gaps):
                if i < len(knowledge_pack.knowledge_gaps):
                    gap = knowledge_pack.knowledge_gaps[i]
                    questions_data = gap_data.get("questions", [])
                    
                    # Clear existing questions and add new ones
                    gap.questions = []
                    for question_data in questions_data:
                        question = Question(
                            question=question_data.get("question", ""),
                            status=question_data.get("status", "pending"),
                            reasoning=question_data.get("reasoning", ""),
                            knowledge_gap=gap.description,
                            search_queries=question_data.get("search_queries", []),
                            sources=question_data.get("sources", []),
                            answer_found=question_data.get("answer_found", False),
                            answer=question_data.get("answer", "")
                        )
                        gap.questions.append(question)
        
        return knowledge_pack
    
    # =========================================================================
    # SEARCH PARSING
    # =========================================================================
    
    def parse_search_query_response(self, response_text: str) -> str:
        """
        Parse search query generation response.
        
        Args:
            response_text: Raw response text from LLM
            
        Returns:
            Extracted search query string
        """
        try:
            # Try to parse as JSON first
            cleaned_response = self.clean_json_response(response_text)
            response_data = json.loads(cleaned_response)
            return response_data.get("search_query", response_text.strip())
        except json.JSONDecodeError:
            # If not JSON, return cleaned text
            return self.clean_json_response(response_text).strip()
    
    def parse_answer_response(self, response_text: str) -> str:
        """
        Parse answer generation response.
        
        Args:
            response_text: Raw response text from LLM
            
        Returns:
            Extracted answer string
        """
        try:
            # Try to parse as JSON first
            cleaned_response = self.clean_json_response(response_text)
            response_data = json.loads(cleaned_response)
            return response_data.get("answer", response_text.strip())
        except json.JSONDecodeError:
            # If not JSON, return cleaned text
            return self.clean_json_response(response_text).strip()
    
    # =========================================================================
    # UTILITY METHODS
    # =========================================================================
    
    def extract_search_results(self, search_results: list) -> str:
        """
        Extract and format search results for LLM processing.
        
        Args:
            search_results: List of search results from Tavily
            
        Returns:
            Formatted string of search results
        """
        if not search_results:
            return "No search results found."
        
        formatted_results = []
        for i, result in enumerate(search_results, 1):
            title = result.get("title", "No title")
            content = result.get("content", "No content")
            url = result.get("url", "No URL")
            
            formatted_results.append(
                f"Result {i}:\n"
                f"Title: {title}\n"
                f"Content: {content}\n"
                f"URL: {url}\n"
            )
        
        return "\n".join(formatted_results)
    
    def validate_knowledge_pack(self, knowledge_pack: KnowledgePack) -> bool:
        """
        Validate that a knowledge pack has required fields.
        
        Args:
            knowledge_pack: KnowledgePack to validate
            
        Returns:
            True if valid, False otherwise
        """
        if not knowledge_pack.current_information:
            return False
        return True
