"""
Reflection Agent Implementation

This module contains the reflection agent that analyzes current information
and identifies knowledge gaps needed to answer molecular property queries.
"""

import json
from typing import Dict, Any, Optional, TYPE_CHECKING
from langchain.schema import HumanMessage, SystemMessage

if TYPE_CHECKING:
    from ...schemas import GraphState

from .questioner_schemas import KnowledgePack, KnowledgeGap
from .prompts import create_reflection_prompt, REFLECTION_SYSTEM_PROMPT
from ...config import get_agent_config
from ...wrappers.groq_wrapper import GroqWrapper
from ...wrappers.metis_wrapper import MetisWrapper
from ...utils.logger import PlaMolLogger, get_logger



class ReflectionAgent:
    """
    Reflection agent that analyzes information completeness and identifies knowledge gaps.
    
    This agent receives a query, molecule name, and current information, then determines
    if we have enough information to answer the query or what gaps need to be filled.
    """
    
    def __init__(self, stream: bool = False, streaming_handler: Optional[Any] = None, logger: Optional[PlaMolLogger] = None, scope: Optional[str] = None):
        """
        Initialize the reflection agent with LLM and parser.
        
        Args:
            stream: Whether to enable streaming for LLM responses
            streaming_handler: Optional custom streaming handler
            logger: Optional PlaMolLogger instance
            scope: Optional scope for logging
        """
        # Set hierarchical scope for consistent logging
        self.scope = scope +".reflection" if scope is not None else "reflection"
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        
        # Get agent configuration from config system (use parent scope)
        self.config = get_agent_config("questioner")
        self.logger.debug("Initializing ReflectionAgent", scope=self.scope)
        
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
        
        # Initialize parser
        from .parser import QuestionerParser
        self.parser = QuestionerParser()
    
    def reflect(self, state: 'GraphState') -> 'GraphState':
        """
        Perform reflection analysis on the given graph state.
        
        Args:
            state: GraphState containing all necessary information
            
        Returns:
            Updated GraphState with reflection results in knowledge_package
        """
        try:
            print("\n\n🔍 Reflection Agent is reflecting on the knowledge pack")
            
            # Extract information from state
            task = state['task']
            molecule_ref = state['molecule_ref']
            struct_profile = state['struct_profile']
            current_information = self._build_context(state)
            knowledge_pack = state['knowledge_package']
            
            self.logger.info(f"Current information: {current_information}", scope=self.scope)
            # Create the prompt
            prompt = create_reflection_prompt(
                task=task.task_query,
                molecule_ref=f"{molecule_ref.common_name} - {molecule_ref.iupac_name}",
                struct_profile=struct_profile,
                current_information=current_information
            )
            
            # Prepare messages for the LLM
            messages = [
                SystemMessage(content=REFLECTION_SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            
            # Get response from LLM
            response_text = self.llm.invoke(messages, _scope=self.scope)
            
            # Clean response to extract only JSON
            cleaned_response = self.parser.clean_json_response(response_text)
            
            # Parse the response
            try:
                response_data = json.loads(cleaned_response)
                
                # Create or update knowledge pack
                knowledge_pack.has_enough_info = response_data.get('has_enough_info', False)
                knowledge_pack.has_final_answer = response_data.get('has_final_answer', False)
                self.logger.info(f"Has final answer: {knowledge_pack.has_final_answer}", scope=self.scope)
                # Parse knowledge gaps
                knowledge_gaps_data = response_data.get('knowledge_gaps', [])
                for i, gap_data in enumerate(knowledge_gaps_data):
                    gap = KnowledgeGap(
                        description=gap_data.get('description', ''),
                        reason=gap_data.get('reason', ''),
                        questions=[],  # Will be populated by planner
                        resolved=False
                    )
                    knowledge_pack.knowledge_gaps.append(gap)
                
                # Update state
                state['knowledge_package'] = knowledge_pack
                self.logger.info("\n\n💡 Reflection Agent Found these knowledge gaps: ", scope=self.scope)
                for i, gap in enumerate(knowledge_pack.knowledge_gaps, 1):
                    self.logger.info(f"Knowledge Gap {i}. \nDescription: {gap.description}, \nReason: {gap.reason}", scope=self.scope)
                self.logger.info("--------------------------------------------------------------------------", scope=self.scope)
                
                return state
                
            except json.JSONDecodeError as e:
                self.logger.error(f"❌ JSON parsing failed: {e}", scope=self.scope)
                self.logger.error(f"Raw response: {response_text}", scope=self.scope)
                return self._create_fallback_response(state, f"Parsing error: {str(e)}")
            
        except Exception as e:
            # If any error occurs, create a fallback response
            return self._create_fallback_response(state, f"Reflection error: {str(e)}")

    def _build_context(self, state: 'GraphState') -> str:
        """
        Build context from answered questions and update current_information.
        
        Args:
            state: Current graph state
            
        Returns:
            Updated graph state with built context
        """
        knowledge_pack = state["knowledge_package"]
        
        context_parts = []
        
        # Add information from answered questions
        for gap in knowledge_pack.knowledge_gaps:
            gap_info = []
            for question in gap.questions:
                if question.status in ['fully_answered', 'partially_answered'] and question.answer:
                    gap_info.append(f"Q: {question.question}\nA: {question.answer}")
            
            if gap_info:
                context_parts.append(f"\n\n".join(gap_info))
        current_information = ""
        
        # Update current_information
        if context_parts:
            current_information =  "\n".join(context_parts)
        else:
            current_information = ""
        
        return current_information
    
    def _create_fallback_response(self, state: 'GraphState', error_msg: str) -> 'GraphState':
        """
        Create a fallback response when reflection fails.
        
        Args:
            state: Original graph state
            error_msg: Error message for debugging
            
        Returns:
            Updated GraphState with fallback knowledge pack
        """
        knowledge_pack = state['knowledge_package']
        
        knowledge_pack = KnowledgePack(
            has_enough_info=False,
            knowledge_gaps=[KnowledgeGap(
                description=f"Reflection failed: {error_msg}",
                reason="System error prevented proper analysis",
                questions=[],
                resolved=False
            )]
        )
        
        state['knowledge_package'] = knowledge_pack
        return state