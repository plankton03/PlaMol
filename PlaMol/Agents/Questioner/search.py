"""
Search Agent Implementation

This module contains the search agent that searches for information
to answer sub-questions using web search and LLM reasoning.
"""

import json
from typing import Dict, Any, List, Optional, TYPE_CHECKING
from langchain.schema import HumanMessage, SystemMessage
from langchain_tavily import TavilySearch

if TYPE_CHECKING:
    from ...schemas import GraphState

from .questioner_schemas import KnowledgePack, KnowledgeGap, Question
from .prompts import (
    create_answer_generation_prompt,
    ANSWER_GENERATION_SYSTEM_PROMPT,
)
from ...config import get_agent_config
from ...wrappers.groq_wrapper import GroqWrapper
from ...wrappers.metis_wrapper import MetisWrapper
from ...utils.logger import PlaMolLogger, get_logger


class SearchAgent:
    """
    Search agent that searches for information to answer sub-questions.
    
    This agent takes questions from the planner and uses web search (Tavily)
    to find answers. It works with the GraphState and updates questions with
    answers and sources.
    """
    
    def __init__(self, stream: bool = False, streaming_handler: Optional[Any] = None, logger: Optional[PlaMolLogger] = None, scope: Optional[str] = None):
        """
        Initialize the search agent with LLM and search tool.
        
        Args:
            stream: Whether to enable streaming for LLM responses
            streaming_handler: Optional custom streaming handler
            logger: Optional PlaMolLogger instance
            scope: Optional scope for logging
        """
        # Set hierarchical scope for consistent logging
        self.scope = scope +".search" if scope is not None else "search"
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        
        # Get agent configuration from config system (use parent scope)
        self.config = get_agent_config("questioner")
        self.logger.debug("Initializing SearchAgent", scope=self.scope)
        
        # Initialize LLM wrapper based on configuration
        if self.config['llm_provider'] == 'groq':
            self.llm = GroqWrapper(
                model_name=self.config['model'],
                temperature=self.config['temperature'],
                stream=stream,
                streaming_handler=streaming_handler,
                logger=self.logger,
                scope=self.scope
            )
        elif self.config['llm_provider'] == 'metis':
            self.llm = MetisWrapper(
                model_name=self.config['model'],
                temperature=self.config['temperature'],
                stream=stream,
                streaming_handler=streaming_handler,
                logger=self.logger,
                scope=self.scope
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {self.config['llm_provider']}")
        
        # Initialize Tavily search tool
        try:
            import os
            tavily_api_key = self.config['tavily_api_key']
            if not tavily_api_key:
                self.logger.warning("TAVILY_API_KEY not found in environment", scope=self.scope)
                self.search_tool = None
            else:
                self.search_tool = TavilySearch(
                    max_results=self.config['max_search_results'],
                    search_depth=self.config['search_depth'],
                    include_raw_content=True,
                    tavily_api_key=tavily_api_key
                )
        except Exception as e:
            self.logger.error(f"Failed to initialize Tavily: {e}", scope=self.scope)
            self.search_tool = None
        
        # Initialize parser
        from .parser import QuestionerParser
        self.parser = QuestionerParser()
    
    def search(self, state: 'GraphState') -> 'GraphState':
        """
        Search for answers to all pending questions in knowledge gaps.
        
        Args:
            state: GraphState containing knowledge package with questions
            
        Returns:
            Updated GraphState with answered questions
        """
        try:
            self.logger.info("🔍 Search Agent is searching for answers", scope=self.scope)
            
            # Extract knowledge pack from state
            knowledge_pack = state['knowledge_package']
            
            # Process each knowledge gap
            for gap in knowledge_pack.knowledge_gaps:
                if gap.resolved:
                    continue
                
                # Process each question in the gap
                for question in gap.questions:
                    if question.status == 'pending':
                        # Search for answer
                        updated_question = self._answer_question(question)
                        
                        # Update the question in place
                        question.status = updated_question.status
                        question.sources = updated_question.sources
                        question.answer = updated_question.answer
                
                # Check if gap is resolved (all questions answered)
                all_answered = all(
                    q.status in ['fully_answered', 'partially_answered', 'not_found'] 
                    for q in gap.questions
                )
                if all_answered:
                    gap.resolved = True
            
            # Update state
            state['knowledge_package'] = knowledge_pack
            
            # Print summary
            self.logger.info("✅ Search Agent completed", scope=self.scope)
            
            return state
            
        except Exception as e:
            self.logger.error(f"❌ Search error: {str(e)}", scope=self.scope)
            import traceback
            traceback.print_exc()
            return state
    
    def _answer_question(self, question: Question) -> Question:
        """
        Search for information to answer a single question.
        
        Args:
            question: The question to search for
            
        Returns:
            Updated Question with search results and answer
        """
        try:
            if not self.search_tool:
                self.logger.warning(f"No search tool available for: {question.question}", scope=self.scope)
                return Question(
                    question=question.question,
                    reasoning=question.reasoning,
                    status='not_found',
                    sources=[],
                    answer='Search tool not available'
                )
            
            # Perform search
            self.logger.info(f"Searching for: {question.question}", scope=self.scope)
            search_results = self.search_tool.invoke(question.question)
            
            # Format search results
            formatted_results = self._format_search_results(search_results)
            
            # Use LLM to generate answer from search results
            answer_data = self._generate_answer_from_results(question.question, formatted_results)
            
            # Create updated question
            return Question(
                question=question.question,
                reasoning=question.reasoning,
                status=answer_data.get('status', 'not_found'),
                sources=answer_data.get('sources', []),
                answer=answer_data.get('answer', 'not found')
            )
            
        except Exception as e:
            self.logger.error(f"Error answering question: {e}", scope=self.scope)
            return Question(
                question=question.question,
                reasoning=question.reasoning,
                status='failed',
                sources=[],
                answer=f'Search failed: {str(e)}'
            )
    
    def _format_search_results(self, search_results) -> str:
        """Format search results for LLM processing."""
        if not search_results:
            return "No search results found."
        
        # Handle if search_results is a string
        if isinstance(search_results, str):
            return search_results
        
        # Handle if search_results is a dict with 'results' key
        if isinstance(search_results, dict):
            search_results = search_results.get('results', [])
        
        # Handle if it's not a list
        if not isinstance(search_results, list):
            return str(search_results)
        
        formatted = []
        for i, result in enumerate(search_results, 1):
            if isinstance(result, dict):
                content = result.get('content', '')
                url = result.get('url', '')
                formatted.append(f"Result {i}:\n{content}\nSource: {url}\n")
            else:
                formatted.append(f"Result {i}:\n{str(result)}\n")
        
        return "\n".join(formatted) if formatted else "No search results found."
    
    def _generate_answer_from_results(self, query: str, formatted_results: str) -> Dict[str, Any]:
        """Use LLM to generate answer from search results."""
        try:
            # Create prompt
            prompt = create_answer_generation_prompt(query, formatted_results)
            
            # Prepare messages
            messages = [
                SystemMessage(content=ANSWER_GENERATION_SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            
            # Get response from LLM
            response_text = self.llm.invoke(messages, _scope=self.scope)
            
            # Clean and parse response
            cleaned_response = self.parser.clean_json_response(response_text)
            data = json.loads(cleaned_response)
            
            return {
                'status': data.get('status', 'not_found'),
                'answer': data.get('answer', 'not found'),
                'sources': data.get('sources', [])
            }
            
        except json.JSONDecodeError as e:
            self.logger.error(f"JSON parsing failed: {e}", scope=self.scope)
            return {
                'status': 'failed',
                'answer': 'Failed to parse LLM response',
                'sources': []
            }
        except Exception as e:
            self.logger.error(f"Answer generation failed: {e}", scope=self.scope)
            return {
                'status': 'failed',
                'answer': f'Error: {str(e)}',
                'sources': []
            }
