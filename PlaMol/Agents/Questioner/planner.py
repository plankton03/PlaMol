"""
Planner Agent Implementation

This module contains the planner agent that generates specific sub-questions
to fill knowledge gaps identified by the reflection agent.
"""

import json
from typing import Dict, Any, Optional, TYPE_CHECKING
from langchain.schema import HumanMessage, SystemMessage

if TYPE_CHECKING:
    from ...schemas import GraphState

from .questioner_schemas import KnowledgePack, KnowledgeGap, Question
from .prompts import PLANNER_SYSTEM_PROMPT, create_planner_prompt
from ...config import get_agent_config
from ...wrappers.groq_wrapper import GroqWrapper
from ...wrappers.metis_wrapper import MetisWrapper
from ...utils.logger import PlaMolLogger, get_logger


class PlannerAgent:
    """
    Planner agent that generates specific sub-questions to fill knowledge gaps.
    
    This agent receives a KnowledgePack with knowledge gaps and generates
    specific, searchable sub-questions that can be used to gather information.
    """
    
    def __init__(self, stream: bool = False, streaming_handler: Optional[Any] = None, logger: Optional[PlaMolLogger] = None, scope: Optional[str] = None):
        """
        Initialize the planner agent with LLM and parser.
        
        Args:
            stream: Whether to enable streaming for LLM responses
            streaming_handler: Optional custom streaming handler
            logger: Optional PlaMolLogger instance
            scope: Optional scope for logging
        """
        # Set hierarchical scope for consistent logging
        self.scope = scope +".planner" if scope is not None else "planner"
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        
        # Get agent configuration from config system (use parent scope)
        self.config = get_agent_config("questioner")
        self.logger.debug("Initializing PlannerAgent", scope=self.scope)
        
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
    
    def plan(self, state: 'GraphState') -> 'GraphState':
        """
        Generate sub-questions for the given knowledge gaps.
        
        Args:
            state: GraphState containing knowledge package with knowledge gaps
            
        Returns:
            Updated GraphState with questions populated in knowledge gaps
        """
        try:
            self.logger.info("🧠 Planner Agent is planning the knowledge pack", scope=self.scope)
            
            # Extract information from state
            molecule_ref = state['molecule_ref']
            knowledge_pack = state['knowledge_package']
            
            # Filter unresolved knowledge gaps
            unresolved_knowledge_gaps = [gap for gap in knowledge_pack.knowledge_gaps if not gap.resolved]
            num_resolved_gaps = len(knowledge_pack.knowledge_gaps) - len(unresolved_knowledge_gaps)
            
            if not unresolved_knowledge_gaps:
                self.logger.info("✅ No unresolved knowledge gaps to plan for", scope=self.scope)
                return state
            
            # Create the prompt
            prompt = create_planner_prompt(
                molecule_name=molecule_ref.common_name or "Unknown",
                iupac_name=molecule_ref.iupac_name or "Unknown",
                knowledge_gaps=unresolved_knowledge_gaps
            )
            
            # Prepare messages for the LLM
            messages = [
                SystemMessage(content=PLANNER_SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            
            # Get response from LLM
            response_text = self.llm.invoke(messages, _scope=self.scope)
            
            # Clean response to extract only JSON
            cleaned_response = self.parser.clean_json_response(response_text)
            
            # Parse the response
            try:
                response_data = json.loads(cleaned_response)
                
                # Update knowledge gaps with questions
                new_knowledge_gaps_data = response_data.get('knowledge_gaps', [])
                for i, gap_data in enumerate(new_knowledge_gaps_data):
                    # Bounds checking and error handling for gap indexing
                    gap_index = i + num_resolved_gaps
                    if gap_index < 0 or gap_index >= len(knowledge_pack.knowledge_gaps):
                        self.logger.error(f"Planner: Computed gap index {gap_index} out of range for knowledge_gaps (len={len(knowledge_pack.knowledge_gaps)})", scope=self.scope)
                        continue
                    gap = knowledge_pack.knowledge_gaps[gap_index]
                    questions_data = gap_data.get('questions', [])
                    
                    # Clear existing questions and add new ones
                    gap.questions = []
                    for question_data in questions_data:
                        question = Question(
                            question=question_data.get('question', ''),
                            reasoning=question_data.get('reasoning', ''),
                            status=question_data.get('status', 'pending'),
                            sources=question_data.get('sources', []),
                            answer=question_data.get('answer', '')
                        )
                        gap.questions.append(question)
                    self.logger.info(f"Planned {len(gap.questions)} questions for gap: {gap.description}", scope=self.scope)
                
                # Update state
                state['knowledge_package'] = knowledge_pack                
                return state
                
            except json.JSONDecodeError as e:
                self.logger.error(f"❌ JSON parsing failed: {e}", scope=self.scope)
                return state
            
        except Exception as e:
            self.logger.error(f"❌ Planner error: {str(e)}", scope=self.scope)
            import traceback
            traceback.print_exc()
            return state