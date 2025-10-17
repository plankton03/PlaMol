"""
Scientist Agent Implementation

This module contains the scientist agent that performs scientific reasoning
and decision-making based on structural analysis and gathered knowledge.
"""

import json
from typing import Dict, Any, Optional, List
from langchain.schema import HumanMessage, SystemMessage
from langgraph.types import StreamWriter

from PlaMol.Agents.PropertyExpert.property_expert_schemas import ExpertAnalysis
from PlaMol.utils.schema_to_text import print_scientist_report

from .scientist_schemas import ScientistReport, FactorImpact
from ...schemas import GraphState, StructProfile
from ..Chief_Scientist.chief_scientist_schemas import Feedback
from ..Questioner.questioner_schemas import KnowledgePack
from .scientist_prompt import (
    SCIENTIST_SYSTEM_PROMPT,
    REVIEW_FIXER_SYSTEM_PROMPT,
    create_scientist_prompt,
    create_review_fixing_prompt
)
from ...config import get_agent_config
from ...wrappers.groq_wrapper import GroqWrapper
from ...wrappers.metis_wrapper import MetisWrapper
from ...utils.logger import PlaMolLogger, get_logger
from ...utils.schema_to_text import print_scientist_report
class ScientistAgent:
    """
    Scientist agent that performs scientific reasoning and decision-making.
    
    This agent analyzes molecular structures, gathered knowledge, and evidence
    to make informed decisions about molecular properties and characteristics.
    """
    
    def __init__(self, scientist_id: str = "scientist_1", stream: bool = False, streaming_handler: Optional[Any] = None, logger: Optional[PlaMolLogger] = None, scope: Optional[str] = None):
        """
        Initialize the scientist agent with LLM and parser.
        
        Args:
            scientist_id: Unique identifier for this scientist
            stream: Whether to enable streaming for LLM responses
            streaming_handler: Optional custom streaming handler
            logger: Optional PlaMolLogger instance
            scope: Optional scope for logging
        """
        # Set hierarchical scope for consistent logging
        self.scientist_id = scientist_id
        self.scope = scope + f".scientist.{scientist_id}" if scope is not None else f"scientist.{scientist_id}"
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        
        self.logger.info(f"Initializing ScientistAgent with ID: {scientist_id}", scope=self.scope)
        
        # Get agent configuration from config system
        self.config = get_agent_config("scientist")
        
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
        from .parser import ScientistParser
        self.parser = ScientistParser()
        
        self.logger.info(f"ScientistAgent {scientist_id} initialized successfully", scope=self.scope)

    def _get_latest_feedback(self, analysis_phase, scientist_id: str) -> tuple[Optional[Feedback], bool]:
        """
        Extract the latest feedback for a specific scientist from the analysis phase.
        
        Args:
            analysis_phase: The analysis phase object containing iterations
            scientist_id: The ID of the scientist to get feedback for
            
        Returns:
            Tuple of (latest_feedback, is_reviewer_feedback)
        """
        if not analysis_phase or not getattr(analysis_phase, 'iterations', None):
            return None, False
        
        current_it_id = getattr(analysis_phase, 'current_iteration', 0)
        if current_it_id == 0:
            return None, False
        
        latest_it_entry = analysis_phase.iterations.get(current_it_id - 1)
        feedback_list = getattr(latest_it_entry, 'feedback', []) if latest_it_entry else []
        
        for fb in feedback_list:
            if fb.scientist_id == scientist_id:
                return fb, True
        
        return None, False

    def _get_latest_scientist_report(self, analysis_phase, scientist_id: str) -> Optional[ScientistReport]:
        """
        Extract the latest scientist report for a specific scientist from the analysis phase.
        
        Args:
            analysis_phase: The analysis phase object containing iterations
            scientist_id: The ID of the scientist to get the report for
            
        Returns:
            The latest ScientistReport or None
        """
        if not analysis_phase or not getattr(analysis_phase, 'iterations', None):
            return None
        
        current_it_id = getattr(analysis_phase, 'current_iteration', 0)
        if current_it_id == 0:
            return None
        
        latest_it_entry = analysis_phase.iterations.get(current_it_id - 1)
        scientist_reports = getattr(latest_it_entry, 'scientist_reports', []) if latest_it_entry else []
        
        for report in scientist_reports:
            if report.scientist_id == scientist_id:
                return report
        
        return None

    def __call__(self, state: GraphState, writer: Optional[StreamWriter] = None) -> GraphState:
        """
        Perform scientific analysis and make a decision.
        """
        self.logger.info(f"Scientist {self.scientist_id} starting analysis", scope=self.scope)
        
        # Extract required data from state using new GraphState structure
        task = state.get("task")
        molecule_ref = state.get("molecule_ref")
        structural_analysis = state.get("struct_profile")
        knowledge_package = state.get("knowledge_package")
        prediction_model_results = state.get("expert_analysis")
        messages = list(state.get("messages", []))
        
        # Extract query and molecule info from new schema
        task = task.task_query if task else ""
        molecule_name = molecule_ref.common_name if molecule_ref else ""
        molecule_smiles = molecule_ref.smiles if molecule_ref else ""
        molecule_iupac = molecule_ref.iupac_name if molecule_ref else ""
        
        self.logger.debug(f"Analyzing {molecule_name} for query: {task}", scope="scientist")
        
        # Pull latest feedback from new analysis_phase structure if present
        analysis_phase = state.get("analysis_phase")
        latest_feedback, is_reviewer_feedback = self._get_latest_feedback(analysis_phase, self.scientist_id)
        latest_scientist_report = self._get_latest_scientist_report(analysis_phase, self.scientist_id)
        
        # Perform scientific analysis
        scientist_report = self.analyze(
            task=task,
            molecule_iupac=molecule_iupac,
            molecule_name=molecule_name,
            molecule_smiles=molecule_smiles,
            structural_analysis=structural_analysis,
            knowledge_package=knowledge_package,
            prediction_model_results=prediction_model_results,
            messages=messages,
            previous_scientist_report=latest_scientist_report,
            is_reviewer_feedback=is_reviewer_feedback,
            reviewer_feedback=latest_feedback
        )
        
        # Update messages for tracing
        messages.append(SystemMessage(content=f"[{self.scientist_id}] completed analysis for {molecule_name}"))
        
        # Append scientist report into analysis_phase iterations[current_iteration]
        phase = state.get("analysis_phase")
        if phase and getattr(phase, 'iterations', None):
            current_it = getattr(phase, 'current_iteration', 0)
            entry = phase.iterations.get(current_it)
            if entry:
                entry.scientist_reports = list(getattr(entry, 'scientist_reports', [])) + [scientist_report]
                self.logger.debug(f"Current iteration: {current_it}", scope=self.scope)
        
        print_scientist_report(scientist_report)

        return {
            **state,
            "messages": messages,
        }
    
    def analyze(
        self,
        task: str,
        molecule_iupac: str,
        molecule_name: str,
        molecule_smiles: str,
        structural_analysis: 'StructProfile',
        knowledge_package: 'KnowledgePack',
        prediction_model_results: 'ExpertAnalysis',
        messages: List[Dict[str, Any]] = None,
        previous_scientist_report: Optional[ScientistReport] = None,
        is_reviewer_feedback: bool = False,
        reviewer_feedback: Optional['Feedback'] = None
    ) -> ScientistReport:
        """
        Perform scientific analysis and make a decision.
        
        Args:
            query: The original research question
            molecule_name: Name of the molecule
            molecule_smiles: SMILES structure of the molecule
            structural_analysis: Structural analysis results
            knowledge_package: Gathered knowledge package
            prediction_model_results: Prediction model results
            messages: List of conversation messages
            previous_scientist_report: Previous scientist report (for chief scientist feedback)
            is_reviewer_feedback: Whether this is responding to chief scientist feedback
            
        Returns:
            ScientistReport with decision and reasoning
        """
        try:
            if is_reviewer_feedback:
                self.logger.info("Scientist Agent is fixing issues based on reviewer feedback", scope=self.scope)
            else:
                self.logger.info("Scientist Agent is analyzing the data", scope=self.scope)
            
            # Create the appropriate prompt based on whether this is reviewer feedback
            if is_reviewer_feedback and previous_scientist_report:
                prompt = create_review_fixing_prompt(
                    task=task,
                    molecule_iupac=molecule_iupac,
                    molecule_name=molecule_name,
                    molecule_smiles=molecule_smiles,
                    structural_analysis=structural_analysis,
                    knowledge_package=knowledge_package,
                    previous_scientist_report=previous_scientist_report,
                    review_feedback=reviewer_feedback,
                    prediction_model_results=prediction_model_results
                )
                system_prompt = REVIEW_FIXER_SYSTEM_PROMPT
            else:
                prompt = create_scientist_prompt(
                    task=task,
                    molecule_iupac=molecule_iupac,
                    molecule_name=molecule_name,
                    molecule_smiles=molecule_smiles,
                    structural_analysis=structural_analysis,
                    knowledge_package=knowledge_package,
                    prediction_model_results=prediction_model_results
                )
                system_prompt = SCIENTIST_SYSTEM_PROMPT
            
            # Prepare messages for the LLM
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=prompt)
            ]
            
            # Get response from LLM with proper scope for tracing
            response_text = self.llm.invoke(messages, _scope=self.scope)
            
            # Clean response to extract only JSON
            cleaned_response = self.parser.clean_json_response(response_text)
            
            # Parse the response
            try:
                response_data = json.loads(cleaned_response)
                scientist_report = self.parser.parse_response(response_data, self.scientist_id)
                self.logger.info("Scientist Agent completed analysis", scope=self.scope)
                print_scientist_report(scientist_report)
                return scientist_report
            except json.JSONDecodeError as e:
                self.logger.error(f"Scientist parsing failed: {e}", scope=self.scope)
                return self.parser.create_fallback_response(task, molecule_name, self.scientist_id)
            
        except Exception as e:
            self.logger.error(f"Scientist analysis error: {e}", scope=self.scope)
            return self.parser.create_fallback_response(task, molecule_name, self.scientist_id)
    
    
    
    