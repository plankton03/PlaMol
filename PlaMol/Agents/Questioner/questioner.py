"""
Questioner Node for LangGraph

This module provides a single node that orchestrates the complete questioner workflow:
1. Receives input from normalizer (molecule_ref, task)
2. Runs reflection agent to identify knowledge gaps
3. Runs planner agent to generate sub-questions
4. Runs search agent to gather answers
5. Returns updated graph state with knowledge package
"""

from typing import Optional, Any
from langgraph.types import StreamWriter
from langchain.schema import SystemMessage

from PlaMol.Tools.Lit_Search.literature_search import LitSearchTool

from ...schemas import GraphState
from ...config import get_agent_config
from ...utils.logger import PlaMolLogger, get_logger
from .reflection import ReflectionAgent
from .planner import PlannerAgent
from .search import SearchAgent
from .questioner_schemas import KnowledgeGap, KnowledgePack, Question
from ...utils.schema_to_text import print_knowledge_pack


class QuestionerAgent:
    """
    LangGraph agent for orchestrating complete knowledge gathering.

    This agent performs reflection, planning, search, and context building
    to assemble a comprehensive KnowledgePack for a given molecule and task.
    """

    def __init__(self, max_attempts: int = None, stream: bool = False, streaming_handler: Optional[Any] = None, logger: Optional[PlaMolLogger] = None, scope: Optional[str] = None):
        """
        Initialize the Questioner agent with its sub-agents.
        
        Args:
            max_attempts: Maximum number of attempts for knowledge gathering
            stream: Whether to enable streaming for LLM responses
            streaming_handler: Optional custom streaming handler
            logger: Optional PlaMolLogger instance
        """
        # Set scope for consistent logging
        self.scope = scope +".questioner" if scope is not None else "questioner"
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        
        # Get agent configuration from config system
        self.config = get_agent_config("questioner")
        self.logger.info("Initializing QuestionerAgent", scope=self.scope)
        
        # Use config max_iterations if not provided
        if max_attempts is None:
            max_attempts = self.config.get("max_attempts", 3)
        self.max_attempts = max_attempts
        
        # Initialize sub-agents with streaming support
        self.reflection_agent = ReflectionAgent(stream=stream, streaming_handler=streaming_handler, logger=self.logger, scope=self.scope)
        self.planner_agent = PlannerAgent(stream=stream, streaming_handler=streaming_handler, logger=self.logger, scope=self.scope)
        self.search_agent = SearchAgent(stream=stream, streaming_handler=streaming_handler, logger=self.logger, scope=self.scope)
        
        self.streaming_handler = streaming_handler
        self.stream = stream

        self.logger.info(f"QuestionerAgent initialized with max_attempts={max_attempts}", scope=self.scope)

    def __call__(self, state: GraphState, writer: Optional[StreamWriter] = None) -> GraphState:
        """
        Execute the knowledge gathering workflow.

        Args:
            state: Graph state containing molecule_ref, task, and struct_profile
            writer: Optional stream writer for real-time updates

        Returns:
            Updated graph state with knowledge_package
        """
        molecule_ref = state.get("molecule_ref")
        task = state.get("task")

        if not molecule_ref or not task:
            self.logger.warning("Missing molecule_ref or task in state, returning unchanged", scope=self.scope)
            return state
        
        self.logger.info(f"Starting knowledge gathering for {molecule_ref.common_name}: {task.task_query}", scope=self.scope)

        if not molecule_ref.common_name or not molecule_ref.iupac_name:
            self.logger.error("Missing common name or iupac name in molecule_ref, returning unchanged", scope=self.scope)
            raise ValueError("Missing common name or iupac name in molecule_ref, returning unchanged")

        # Initialize knowledge pack if it doesn't exist
        if "knowledge_package" not in state or state["knowledge_package"] is None:
            state["knowledge_package"] = KnowledgePack(
                current_information="",
                has_enough_info=False,
                has_final_answer=False,
                knowledge_gaps=[]
            )
            self.logger.debug("Created new knowledge pack", scope=self.scope)
        else:
            self.logger.debug("Using existing knowledge pack", scope=self.scope)

        self.logger.debug("Building basic information", scope=self.scope)
        state = self._build_basic_info(state)
        self.logger.debug("Basic information built", scope=self.scope)
        
        # Iterative knowledge gathering loop
        for attempt in range(1, self.max_attempts + 1):   
            self.logger.info(f"Questioner attempt {attempt}/{self.max_attempts}", scope=self.scope)

            # Step 1: Reflection - Identify knowledge gaps
            self.logger.debug("Running reflection agent", scope=self.scope)
            state = self.reflection_agent.reflect(state)

            # Check if we have enough information
            knowledge_pack = state["knowledge_package"]
            if knowledge_pack.has_enough_info:
                self.logger.info("=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*=*")
                self.logger.info("✅ Sufficient information gathered, stopping iterations", scope=self.scope)
                break

            # Check if there are knowledge gaps to address
            if not knowledge_pack.knowledge_gaps:
                self.logger.warning("No knowledge gaps identified but not enough info", scope=self.scope)
                break

            # Step 2: Planning - Generate sub-questions
            unresolved_gaps = [gap for gap in knowledge_pack.knowledge_gaps if not gap.resolved]
            if unresolved_gaps:
                self.logger.debug(f"Running planner agent for {len(unresolved_gaps)} unresolved gaps", scope=self.scope)
                state = self.planner_agent.plan(state)
            else:
                self.logger.info("✅ All knowledge gaps resolved")
                knowledge_pack.has_enough_info = True
                break
                

            # Step 3: Search - Gather answers for questions
            # Count pending questions
            pending_count = sum(
                len([q for q in gap.questions if q.status == 'pending']) 
                for gap in knowledge_pack.knowledge_gaps
            )
            
            if pending_count > 0:
                self.logger.debug(f"Running search agent for {pending_count} pending questions", scope=self.scope)
                state = self.search_agent.search(state)
            else:
                self.logger.error("❌ No pending questions to search, stopping iterations", scope=self.scope)
                raise ValueError("No pending questions to search, stopping iterations")

        

        # Final logging
        knowledge_pack = state["knowledge_package"]
        resolved_count = sum(1 for gap in knowledge_pack.knowledge_gaps if gap.resolved)
        total_questions = sum(len(gap.questions) for gap in knowledge_pack.knowledge_gaps)
        
        self.logger.info(
            f"Knowledge gathering completed: {resolved_count}/{len(knowledge_pack.knowledge_gaps)} gaps resolved, "
            f"{total_questions} questions generated",
            scope=self.scope
        )

        # Update messages for tracing
        msgs = list(state.get("messages", []))
        msgs.append(SystemMessage(content=f"[questioner] completed knowledge gathering for {molecule_ref.common_name}"))

        print_knowledge_pack(knowledge_pack)

        return {
            **state,
            "messages": msgs,
            "knowledge_package": knowledge_pack,
        }

    def _build_basic_info(self, state: GraphState) -> GraphState:
        """
        Build basic information for the questioner agent.
        """
        lit_tool = LitSearchTool(scope=self.scope, streaming_handler=self.streaming_handler, stream=self.stream, logger=self.logger)
        if state["molecule_ref"].iupac_name is not None:
            molecule_ref = state["molecule_ref"].common_name + "( iupac:" + state["molecule_ref"].iupac_name + ")"
        else:
            molecule_ref = state["molecule_ref"].common_name
        task = state["task"].task_query
        lit_results = lit_tool.search_and_answer( molecule_ref + " : " + task)

        self.logger.debug(f"Basic information built: {molecule_ref} : {task}", scope=self.scope)

        try:
            state["knowledge_package"].knowledge_gaps.append(KnowledgeGap(
                description="literature search on -> " + molecule_ref + " : " + task,
                reason="to directly answer the question: " + task,
                questions=[Question(question=lit_results['query'], reasoning="", status=lit_results['status'], sources=lit_results['sources'], answer=lit_results['answer'])],
                resolved=True,
            ))
        except Exception as e:
            self.logger.error(f"Error building basic information: {e}", scope=self.scope)
            return state

        return state

# =============================================================================
# LANGGRAPH NODE FUNCTION
# =============================================================================

def questioner_node(state: GraphState, writer: Optional[StreamWriter] = None) -> GraphState:
    """
    LangGraph node function for the questioner agent.
    
    Args:
        state: Graph state containing molecule_ref, task, and struct_profile
        writer: Optional stream writer for logging
        
    Returns:
        Updated graph state with knowledge_package
    """
    scope = "questioner"
    logger = get_logger(scope)
    logger.debug("Starting questioner node processing", scope=scope)
    
    agent = QuestionerAgent()
    result = agent(state, writer)
    
    logger.debug("Questioner node processing completed", scope=scope)
    return result
