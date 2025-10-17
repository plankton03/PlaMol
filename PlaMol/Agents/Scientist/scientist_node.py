"""
Scientist Node Implementation

This module contains the scientist node that runs multiple scientist agents with different IDs
to provide diverse perspectives on the same molecular analysis.
"""

from typing import Dict, Any, Optional, List
from langgraph.types import StreamWriter
from langchain.schema import SystemMessage

from ...schemas import GraphState, AnalysisPhase, AnalysisIteration
from ...config import get_agent_config
from ...utils.logger import PlaMolLogger, get_logger
from .scientist import ScientistAgent
from ..Chief_Scientist.chief_scientist_schemas import ConsensusAnalysis


class ScientistNode:
    """
    Scientist node that runs multiple scientist agents with different IDs
    to provide diverse perspectives on the same molecular analysis.
    """
    
    def __init__(self, scientist_ids: List[str] = None, stream: bool = False, streaming_handler: Optional[Any] = None, logger: Optional[PlaMolLogger] = None, scope: Optional[str] = None):
        """
        Initialize the scientist node with multiple scientist agents.
        
        Args:
            scientist_ids: List of scientist IDs. If None, uses configuration defaults.
            stream: Whether to enable streaming for LLM responses
            streaming_handler: Optional custom streaming handler
            logger: Optional PlaMolLogger instance
            scope: Optional scope for logging
        """
        # Set hierarchical scope for consistent logging
        self.scope = scope +".scientist.node" if scope is not None else "scientist.node"
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        
        # Get agent configuration from config system
        self.config = get_agent_config("scientist")
        self.logger.info("Initializing ScientistNode", scope=self.scope)
        
        # Use provided scientist_ids or get from configuration
        if scientist_ids is None:
            scientist_ids = self.config.get('scientist_ids', ["scientist_1", "scientist_2", "scientist_3"])
        
        # Validate scientist count against configuration limits
        min_scientists = self.config.get('min_scientists', 1)
        max_scientists = self.config.get('max_scientists', 5)
        
        if len(scientist_ids) < min_scientists:
            self.logger.warning(f"Only {len(scientist_ids)} scientists provided, minimum is {min_scientists}", scope=self.scope)
        elif len(scientist_ids) > max_scientists:
            self.logger.warning(f"{len(scientist_ids)} scientists provided, maximum is {max_scientists}, truncating...", scope=self.scope)
            scientist_ids = scientist_ids[:max_scientists]
        
        # Initialize scientist agents with streaming
        self.scientist_agents = {
            scientist_id: ScientistAgent(
                scientist_id=scientist_id,
                stream=stream,
                streaming_handler=streaming_handler,
                logger=self.logger,
                scope=self.scope
            ) 
            for scientist_id in scientist_ids
        }
        self.scientist_ids = scientist_ids
        
        self.logger.info(f"ScientistNode initialized with {len(self.scientist_agents)} scientists: {scientist_ids}", scope=self.scope)
    
    def __call__(self, state: GraphState, writer: Optional[StreamWriter] = None) -> GraphState:
        """
        Run all scientist agents and collect their reports.
        
        Args:
            state: Current graph state
            writer: Optional stream writer for real-time updates
            
        Returns:
            Updated graph state with all scientist reports
        """
        self.logger.info(f"Running {len(self.scientist_agents)} scientist agents", scope=self.scope)
        
        # Ensure analysis_phase is initialized
        phase = state.get("analysis_phase")
        if not phase:
            self.logger.debug("Initializing analysis_phase", scope=self.scope)
            phase = AnalysisPhase(
                current_iteration=0, 
                status="incomplete", 
                iterations={}
            )
            state["analysis_phase"] = phase
        
        # Ensure current iteration entry exists
        current_iter = phase.current_iteration
        if current_iter not in phase.iterations:
            self.logger.debug(f"Creating entry for iteration {current_iter}", scope=self.scope)
            phase.iterations[current_iter] = AnalysisIteration(
                consensus_analysis=ConsensusAnalysis(disagreements={}, all_agree_on=[]),
                feedback=[],
                scientist_reports=[]
            )
        
        # Run each scientist agent
        for scientist_id in self.scientist_ids:
            agent = self.scientist_agents[scientist_id]
            self.logger.debug(f"Running {scientist_id}...", scope=self.scope)
            
            # Each scientist agent updates the state's analysis_phase with their report
            state = agent(state, writer)
        
        # Log completion
        iteration_entry = phase.iterations.get(current_iter)
        report_count = len(iteration_entry.scientist_reports) if iteration_entry else 0
        self.logger.info(f"Collected {report_count} scientist reports for iteration {current_iter}", scope=self.scope)
        
        # Update messages for tracing
        messages = list(state.get("messages", []))
        messages.append(SystemMessage(
            content=f"[scientist_node] completed analysis with {len(self.scientist_agents)} scientists"
        ))
        
        return {
            **state,
            "messages": messages,
        }
