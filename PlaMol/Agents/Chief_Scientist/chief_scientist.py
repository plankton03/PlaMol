"""
Chief Scientist Agent Implementation

This module contains the chief scientist agent that analyzes multiple scientist reports,
provides feedback to each scientist, and reaches consensus through iterative analysis.
"""

import json
from typing import Dict, Any, Optional, List
from langchain.schema import HumanMessage, SystemMessage
from langgraph.types import StreamWriter

from PlaMol.Agents.Scientist.scientist_schemas import ScientistReport
from PlaMol.utils.schema_to_text import print_consensus_analysis, print_feedback, print_final_answer

from .chief_scientist_schemas import ConsensusAnalysis, Feedback
from .chief_scientist_prompts import (
    CHIEF_SCIENTIST_REVIEW_SYSTEM_PROMPT,
    create_review_prompt,
    CHIEF_SCIENTIST_FINAL_ANSWER_REPHRASE_SYSTEM_PROMPT,
    create_final_answer_rephrase_prompt
)
from ...schemas import GraphState, AnalysisPhase, AnalysisIteration, FinalAnswer, ReasoningPoint
from ...config import get_agent_config
from ...wrappers.groq_wrapper import GroqWrapper
from ...wrappers.metis_wrapper import MetisWrapper
from ...utils.logger import PlaMolLogger, get_logger
from langchain.schema import SystemMessage
from ...Agents.Questioner.questioner_schemas import KnowledgePack
from ...Agents.Structural_Analyzer.structural_analyzer_schemas import StructProfile
from ...Agents.PropertyExpert.property_expert_schemas import ExpertAnalysis
from ...utils.schema_to_text import print_final_answer


class ChiefScientistAgent:
    """
    Chief Scientist agent that analyzes multiple scientist reports and reaches consensus.
    
    This agent analyzes all scientist reports to identify disagreements and agreements,
    provides structured feedback to each scientist, and facilitates consensus building.
    """
    

    def __init__(self, stream: bool = False, streaming_handler: Optional[Any] = None, logger: Optional[PlaMolLogger] = None, scope: Optional[str] = None):
        """
        Initialize the chief scientist agent with LLM and parser.
        
        Args:
            stream: Whether to enable streaming for LLM responses
            streaming_handler: Optional custom streaming handler
            logger: Optional PlaMolLogger instance
            scope: Optional scope for logging
        """
        # Set hierarchical scope for consistent logging
        self.scope = scope +".chief_scientist" if scope is not None else "chief_scientist"
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        
        # Get agent configuration from config system
        self.config = get_agent_config("chief_scientist")
        self.logger.info("Initializing ChiefScientistAgent", scope=self.scope)
        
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
        self.max_iterations = self.config['max_feedback_iterations']
        
        # Initialize parser
        from .parser import ChiefScientistParser
        self.parser = ChiefScientistParser()
        
        self.logger.info("ChiefScientistAgent initialized successfully", scope=self.scope)




    def __call__(self, state: GraphState, writer: Optional[StreamWriter] = None) -> GraphState:
        """
        Analyze all scientist reports and create consensus analysis.
        
        Args:
            state: Current graph state containing scientist_report list
            writer: Optional stream writer for real-time updates
            
        Returns:
            Updated graph state with chief scientist analysis
        """


        # Extract required data from state using new GraphState structure
        task_obj = state.get("task")
        molecule_ref = state.get("molecule_ref")
        structural_analysis = state.get("struct_profile")
        knowledge_package = state.get("knowledge_package")
        prediction_model_results = state.get("expert_analysis")
        # Extract values from structured objects
        task = task_obj.task_query if task_obj else ""
        molecule_name = molecule_ref.common_name if molecule_ref else ""
        molecule_iupac = molecule_ref.iupac_name if molecule_ref else ""
        molecule_smiles = molecule_ref.smiles if molecule_ref else ""


        # Read scientist reports from current analysis iteration
        scientist_reports = []
        current_iteration_id = 0


        phase = state.get("analysis_phase")
        if phase and getattr(phase, 'iterations', None):
            current_iteration_id = getattr(phase, 'current_iteration', 0)
            self.logger.debug(f"Current iteration id: {current_iteration_id}", scope=self.scope)
            # Look for reports in the current iteration, or if empty, check iteration 1
            entry = phase.iterations.get(current_iteration_id)
            scientist_reports = list(getattr(entry, 'scientist_reports', []) or [])
        

        if knowledge_package.has_final_answer and self.config['allow_early_stop']:
            if not phase:
                phase = AnalysisPhase(
                    current_iteration=0,
                    status="complete"
                )
            else:
                phase.status = "complete"
            self.logger.info("Chief Scientist has a final answer", scope=self.scope)
            


        if not scientist_reports or len(scientist_reports) < 2:
            self.logger.warning(f"Need at least 2 scientist reports, found {len(scientist_reports)}", scope=self.scope)
        
        self.logger.info("Chief Scientist is running", scope=self.scope)
        self.logger.debug(f"Current iteration id: {current_iteration_id}", scope=self.scope)
        self.logger.debug(f"Max iterations: {self.max_iterations}", scope=self.scope)
        self.logger.debug(f"Phase status: {phase.status}", scope=self.scope)

            # Update messages for tracing
        messages = list(state.get("messages", []))
        if current_iteration_id >= self.max_iterations:
            phase.status = "complete"

       
        if phase.status == "incomplete":
            self._process_incomplete_phase(
                phase=phase,
                current_iteration_id=current_iteration_id,
                task=task,
                molecule_iupac=molecule_iupac,
                molecule_name=molecule_name,
                molecule_smiles=molecule_smiles,
                structural_analysis=structural_analysis,
                knowledge_package=knowledge_package,
                scientist_reports=scientist_reports,
                messages=messages,
                prediction_model_results=prediction_model_results
            )
        


        if phase.status == "complete":
            final_answer = self._process_complete_phase(
                task=task,
                molecule_iupac=molecule_iupac,
                molecule_name=molecule_name,
                molecule_smiles=molecule_smiles,
                structural_analysis=structural_analysis,
                knowledge_package=knowledge_package,
                scientist_reports=scientist_reports,
                messages=messages,
                prediction_model_results=prediction_model_results
            )
            
            print_final_answer(final_answer)

            return {
                **state,
                "analysis_phase": phase,
                "messages": messages,
                "final_answer": final_answer
            }

        return {
            **state,
            "analysis_phase": phase,
            "messages": messages
        }
    
    def _process_incomplete_phase(
        self,
        phase: AnalysisPhase,
        current_iteration_id: int,
        task: str,
        molecule_iupac: str,
        molecule_name: str,
        molecule_smiles: str,
        structural_analysis: Any,
        knowledge_package: Any,
        scientist_reports: List[Any],
        messages: List[Any],
        prediction_model_results: Any
    ) -> None:
        """
        Process incomplete analysis phase by performing consensus analysis.
        
        Args:
            phase: Current analysis phase
            current_iteration_id: Current iteration ID
            task: Research task query
            molecule_iupac: IUPAC name of the molecule
            molecule_name: Common name of the molecule
            molecule_smiles: SMILES structure
            structural_analysis: Structural analysis results
            knowledge_package: Knowledge package
            scientist_reports: List of scientist reports
            messages: List of system messages (modified in place)
        """
        # Perform consensus analysis
        iteration_result, is_confident = self.review_analysis(
            task=task,
            molecule_iupac=molecule_iupac,
            molecule_name=molecule_name,
            molecule_smiles=molecule_smiles,
            structural_analysis=structural_analysis,
            knowledge_package=knowledge_package,
            scientist_reports=scientist_reports,
            prediction_model_results=prediction_model_results
        )

        self.logger.info("reviewed analysis successfully.", scope=self.scope)
        self.logger.debug(f"Review analysis result: {iteration_result}", scope=self.scope)

        messages.append(SystemMessage(content=f"[chief_scientist] completed consensus analysis for {molecule_name}"))
        print_consensus_analysis(iteration_result.consensus_analysis)
        for feedback in iteration_result.feedback:
            print_feedback(feedback)
        print("status: ", is_confident)
        # Update iteration
        self._update_iteration(
            phase=phase,
            current_iteration_id=current_iteration_id,
            iteration_result=iteration_result,
            is_confident=is_confident
        )

        print_consensus_analysis(iteration_result.consensus_analysis)
        for feedback in iteration_result.feedback:
            print_feedback(feedback)
        print("status: ", is_confident)

    def _process_complete_phase(
        self,
        task: str,
        molecule_iupac: str,
        molecule_name: str,
        molecule_smiles: str,
        structural_analysis: Any,
        knowledge_package: Any,
        scientist_reports: List[Any],
        messages: List[Any],
        prediction_model_results: Any
    ) -> FinalAnswer:
        """
        Process complete analysis phase by generating final answer.
        
        Args:
            task: Research task query
            molecule_iupac: IUPAC name of the molecule
            molecule_name: Common name of the molecule
            molecule_smiles: SMILES structure
            structural_analysis: Structural analysis results
            knowledge_package: Knowledge package
            scientist_reports: List of scientist reports
            messages: List of system messages (modified in place)
            
        Returns:
            Generated final answer
        """
        self.logger.info("Chief scientist analysis is complete ;starting final answer generation", scope=self.scope)
        
        # Generate final answer
        final_answer = self.rephrase(
            task=task,
            molecule_iupac=molecule_iupac,
            molecule_name=molecule_name,
            molecule_smiles=molecule_smiles,
            scientist_reports=scientist_reports,
            struct_profile=structural_analysis,
            knowledge_package=knowledge_package,
            prediction_model_results=prediction_model_results
        )
        
        print_final_answer(final_answer)
        # Add message for final answer generation
        messages.append(SystemMessage(content=f"[chief_scientist] generated final answer for {molecule_name}"))
        
        return final_answer

    def _update_iteration(
        self,
        phase: AnalysisPhase,
        current_iteration_id: int,
        iteration_result: AnalysisIteration,
        is_confident: str
    ) -> None:
        """
        Update iteration in the analysis phase.
        
        Args:
            phase: Analysis phase to update (modified in place)
            current_iteration_id: Current iteration ID
            iteration_result: Result of the iteration analysis
            is_confident: Confidence status ("complete" or "incomplete")
        """
        # Insert/replace current iteration entry
        phase.iterations[current_iteration_id] = iteration_result

        if is_confident == "complete":
            phase.status = "complete"
        else:
            phase.current_iteration = current_iteration_id + 1


    
    def review_analysis(
        self,
        task: str,
        molecule_iupac: str,
        molecule_name: str,
        molecule_smiles: str,
        structural_analysis: Dict[str, Any],
        knowledge_package: Dict[str, Any],
        scientist_reports: List[Any],
        prediction_model_results: Any
    ) -> tuple[AnalysisIteration, str]:
        """
        Analyze multiple scientist reports and create consensus analysis.
        
        Args:
            query: Original research question
            molecule_name: Name of the molecule
            molecule_smiles: SMILES structure of the molecule
            structural_analysis: Structural analysis results
            knowledge_package: Gathered knowledge package
            scientist_reports: List of all scientist reports
            
        Returns:
            AnalysisPhase with consensus analysis and feedback for each scientist
        """


        try:
            self.logger.info(f"Analyzing {len(scientist_reports)} scientist reports", scope=self.scope)
            
            # Convert all scientist reports to text using schema_to_text
            from ...utils.schema_to_text import scientist_report_to_text
            
            scientist_reports_text = []
            scientist_ids = []
            for i, report in enumerate(scientist_reports):
                try:
                    report_text = scientist_report_to_text(report)
                    scientist_id = report.scientist_id if hasattr(report, 'scientist_id') else f"scientist_{i+1}"
                    scientist_reports_text.append(f"Report from {scientist_id}:\n{report_text}\n")
                    scientist_ids.append(scientist_id)
                except Exception as e:
                    self.logger.warning(f"Failed to format scientist report {i+1}: {e}", scope=self.scope)
                    scientist_reports_text.append(f"Report {i+1}: Could not format\n")
                    scientist_ids.append(f"scientist_{i+1}")
            
            all_reports_text = "\n".join(scientist_reports_text)

            # Create the prompt
            prompt = create_review_prompt(
                task=task,
                molecule_iupac=molecule_iupac,
                molecule_name=molecule_name,
                molecule_smiles=molecule_smiles,
                structural_analysis=structural_analysis,
                knowledge_package=knowledge_package,
                scientist_reports_text=all_reports_text,
                scientist_ids=scientist_ids,
                prediction_model_results=prediction_model_results
            )

            # Prepare messages for the LLM
            messages = [
                SystemMessage(content=CHIEF_SCIENTIST_REVIEW_SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            

            # Get response from LLM
            response_text = self.llm.invoke(messages, _scope=self.scope)
            
            # Clean response to extract only JSON
            cleaned_response = self.parser.clean_json_response(response_text)
            
            # Parse the response
            try:
                response_data = json.loads(cleaned_response)
                iteration_result = self._parse_consensus_response(response_data, scientist_reports)
                self.logger.info("Chief Scientist completed consensus analysis", scope=self.scope)
                print_consensus_analysis(iteration_result.consensus_analysis)
                for feedback in iteration_result.feedback:
                    print_feedback(feedback)
                print("status: ", response_data.get("status"))
                return iteration_result, response_data.get("status", "incomplete")
            except json.JSONDecodeError as e:
                self.logger.error(f"Chief Scientist parsing failed: {e}", scope=self.scope)
                self.logger.error(f"Cleaned response preview: {cleaned_response[:500]}...", scope=self.scope)
                self.logger.debug(f"Full raw response: {response_text}", scope=self.scope)
                return self._create_fallback_consensus(scientist_reports), "incomplete"
            
        except Exception as e:
            self.logger.error(f"Chief Scientist analysis error: {e}", scope=self.scope)
            return self._create_fallback_consensus(scientist_reports), "incomplete"
    
    
    def _parse_consensus_response(self, response_data: Dict[str, Any], scientist_reports: List[Any]) -> AnalysisIteration:
        """
        Parse and validate the LLM consensus response.
        
        Args:
            response_data: Parsed JSON response from LLM
            scientist_reports: List of scientist reports
            
        Returns:
            Validated AnalysisIteration
        """
        try:
            # Extract status and consensus analysis
            consensus_data = response_data.get("consensus_analysis", {})
            disagreements = consensus_data.get("disagreements", {})
            all_agree_on = consensus_data.get("all_agree_on", [])
            
            # Extract feedback for each scientist
            feedback_list = response_data.get("feedback", [])
            feedback_objects = []
            
            for i, feedback_data in enumerate(feedback_list):
                scientist_id = feedback_data.get("scientist_id", f"scientist_{i+1}")
                validation_feedback = feedback_data.get("validation_feedback", "No validation issues identified")
                logical_criticism = feedback_data.get("logical_criticism", "No logical issues identified")
                points_to_reflect = feedback_data.get("points_to_reflect", "No specific points to reflect on")
                
                feedback_objects.append(Feedback(
                    scientist_id=scientist_id,
                    validation_feedback=validation_feedback,
                    logical_criticism=logical_criticism,
                    points_to_reflect=points_to_reflect
                ))
            
            # Create consensus analysis
            consensus_analysis = ConsensusAnalysis(
                disagreements=disagreements if isinstance(disagreements, dict) else {},
                all_agree_on=all_agree_on if isinstance(all_agree_on, list) else []
            )
            
            return AnalysisIteration(
                consensus_analysis=consensus_analysis,
                feedback=feedback_objects,
                scientist_reports=scientist_reports,
            )  
            
        except Exception as e:
            self.logger.error(f"Consensus response parsing error: {e}", scope=self.scope)
            return self._create_fallback_consensus(scientist_reports)
    
    def _create_fallback_consensus(self, scientist_reports: List[Any]) -> AnalysisIteration:
        """
        Create a fallback consensus analysis when analysis fails.
        
        Args:
            scientist_reports: List of scientist reports
            
        Returns:
            Fallback AnalysisIteration
        """
        # Create basic feedback for each scientist
        feedback_objects = []
        for i, report in enumerate(scientist_reports):
            scientist_id = getattr(report, 'scientist_id', f"scientist_{i+1}")
            feedback_objects.append(Feedback(
                scientist_id=scientist_id,
                validation_feedback="Analysis failed due to system error - unable to validate data usage",
                logical_criticism="Analysis failed due to system error - unable to assess logical reasoning",
                points_to_reflect="System error occurred during consensus analysis - please retry"
            ))
        
        # Create basic consensus analysis
        consensus_analysis = ConsensusAnalysis(
            disagreements={"system_error": "Consensus analysis failed due to system error"},
            all_agree_on=["System encountered an error during analysis"]
        )
        
        return AnalysisIteration(
            consensus_analysis=consensus_analysis,
            feedback=feedback_objects,
            scientist_reports=scientist_reports
        )
    
    def _print_consensus_analysis(self, iteration_result: AnalysisIteration, molecule_name: str) -> None:
        """
        Log a comprehensive consensus analysis with proper structured logging.
        
        Args:
            iteration_result: The analysis iteration result to log
            molecule_name: Name of the molecule being analyzed
        """
        self.logger.info(f"CHIEF SCIENTIST CONSENSUS ANALYSIS: {molecule_name.upper()}", scope=self.scope)
        
        # Consensus analysis
        consensus = iteration_result.consensus_analysis
        
        # Points of agreement
        if consensus.all_agree_on:
            self.logger.info(f"ALL SCIENTISTS AGREE ON {len(consensus.all_agree_on)} POINTS", scope=self.scope)
            for i, point in enumerate(consensus.all_agree_on, 1):
                self.logger.debug(f"Agreement {i}: {point}", scope=self.scope)
        else:
            self.logger.warning("NO POINTS OF AGREEMENT IDENTIFIED", scope=self.scope)
        
        # Disagreements
        if consensus.disagreements:
            self.logger.warning(f"DISAGREEMENTS FOUND: {len(consensus.disagreements)}", scope=self.scope)
            for pair, description in consensus.disagreements.items():
                self.logger.debug(f"Disagreement: {pair} - {description}", scope=self.scope)
        else:
            self.logger.info("NO DISAGREEMENTS IDENTIFIED", scope=self.scope)
        
        # Feedback for each scientist
        self.logger.info(f"FEEDBACK FOR {len(iteration_result.feedback)} SCIENTISTS", scope=self.scope)
        for feedback in iteration_result.feedback:
            feedback_info = {
                "scientist_id": feedback.scientist_id,
                "validation_feedback": feedback.validation_feedback,
                "logical_criticism": feedback.logical_criticism,
                "points_to_reflect": feedback.points_to_reflect
            }
            self.logger.debug(f"Feedback for {feedback.scientist_id}: {feedback_info}", scope=self.scope)
    
    def rephrase(
        self,
        task: str,
        molecule_iupac: str,
        molecule_name: str,
        molecule_smiles: str,
        scientist_reports: List[Any],
        struct_profile: 'StructProfile',
        knowledge_package: 'KnowledgePack',
        prediction_model_results: 'ExpertAnalysis'
    ) -> FinalAnswer:
        """
        Generate final answer from scientist reports.
        
        Args:
            query: Original research question
            molecule_name: Name of the molecule
            molecule_smiles: SMILES structure of the molecule
            scientist_reports: List of all scientist reports
            
        Returns:
            FinalAnswer with short answer, reasoning, and caution
        """
        try:
            self.logger.info(f"Generating final answer from {len(scientist_reports)} scientist reports", scope=self.scope)
            
            # Convert all scientist reports to text using schema_to_text
            from ...utils.schema_to_text import scientist_report_to_text
            
            scientist_reports_text = []
            for i, report in enumerate(scientist_reports):
                try:
                    report_text = scientist_report_to_text(report)
                    scientist_reports_text.append(f"Report from {report.scientist_id}:\n{report_text}\n")
                except Exception as e:
                    self.logger.warning(f"Failed to format scientist report {i+1}: {e}", scope=self.scope)
                    scientist_reports_text.append(f"Report {i+1}: Could not format\n")
            
            all_reports_text = "\n".join(scientist_reports_text)
            
            # Create the prompt for final answer generation
            prompt = create_final_answer_rephrase_prompt(
                task=task,
                molecule_iupac=molecule_iupac,
                molecule_name=molecule_name,
                molecule_smiles=molecule_smiles,
                structural_analysis=struct_profile,
                knowledge_package=knowledge_package,
                scientist_reports_text=all_reports_text,
                prediction_model_results=prediction_model_results
            )
            
            # Prepare messages for the LLM
            messages = [
                SystemMessage(content=CHIEF_SCIENTIST_FINAL_ANSWER_REPHRASE_SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            
            # Get response from LLM
            response_text = self.llm.invoke(messages, _scope=self.scope)
            
            # Clean response to extract only JSON
            cleaned_response = self.parser.clean_json_response(response_text)
            
            
            # Parse the response
            try:
                response_data = json.loads(cleaned_response)
                
                # Parse reasoning points
                reasoning_data = response_data.get("reasoning", [])
                reasoning_points = []
                
                for point_data in reasoning_data:
                    if isinstance(point_data, dict):
                        reasoning_points.append(ReasoningPoint(
                            point=point_data.get("point", ""),
                            explanation=point_data.get("explanation", "")
                        ))
                    else:
                        # Fallback for string format
                        reasoning_points.append(ReasoningPoint(
                            point="Legacy format",
                            explanation=str(point_data)
                        ))
                
                # Parse caution list
                caution_data = response_data.get("caution", [])
                if isinstance(caution_data, list):
                    caution_list = caution_data
                elif isinstance(caution_data, str):
                    # Fallback for string format
                    caution_list = [caution_data]
                else:
                    caution_list = []
                
                final_answer = FinalAnswer(
                    short_answer=response_data.get("short_answer", "Unknown"),
                    reasoning=reasoning_points,
                    caution=caution_list
                )
                
                self.logger.info("Chief Scientist completed final answer generation", scope=self.scope)
                self.logger.info(f"FINAL ANSWER: {final_answer.short_answer}", scope=self.scope)
                self.logger.info(f"REASONING POINTS: {len(final_answer.reasoning)}", scope=self.scope)
                self.logger.info(f"CAUTIONS: {len(final_answer.caution)}", scope=self.scope)
                
                return final_answer
                
            except json.JSONDecodeError as e:
                self.logger.error(f"Chief Scientist final answer parsing failed: {e}", scope=self.scope)
                self.logger.error(f"Cleaned response preview: {cleaned_response[:500]}...", scope=self.scope)
                self.logger.debug(f"Full raw response: {response_text}", scope=self.scope)
                return self._create_fallback_final_answer()
            
        except Exception as e:
            self.logger.error(f"Chief Scientist final answer generation error: {e}", scope=self.scope)
            return self._create_fallback_final_answer()
    
    def _create_fallback_final_answer(self) -> FinalAnswer:
        """Create a fallback final answer when generation fails."""
        return FinalAnswer(
            short_answer="Unable to determine",
            reasoning=[ReasoningPoint(
                point="System error",
                explanation="System error prevented proper analysis of scientist reports"
            )],
            caution=["Technical failure occurred during final answer generation"]
        )
    
    def _wrap_text(self, text: str, width: int = 70) -> list:
        """
        Wrap text to specified width for better readability.
        
        Args:
            text: Text to wrap
            width: Maximum line width
            
        Returns:
            List of wrapped lines
        """
        if not text:
            return []
        
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + 1 <= width:
                current_line.append(word)
                current_length += len(word) + 1
            else:
                if current_line:
                    lines.append(" ".join(current_line))
                current_line = [word]
                current_length = len(word)
        
        if current_line:
            lines.append(" ".join(current_line))
        
        return lines
