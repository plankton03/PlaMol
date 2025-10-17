"""
PlaMol Workflow Integration for API v2

Wraps PlaMol multi-agent workflow with event publishing and timeout handling.
"""

import sys
import asyncio
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from PlaMol.Agents.PropertyExpert.property_expert import PropertyExpertAgent
from PlaMol.config import initialize_global_config
from PlaMol.schemas import GraphState
from PlaMol.utils.logger import get_logger
from events import EventPublisher

logger = get_logger("workflow")


# =============================================================================
# STREAMING HANDLER
# =============================================================================

class APIStreamingHandler:
    """Streaming handler that publishes events via EventPublisher."""
    
    def __init__(self, session_id: str, agent: str):
        self.session_id = session_id
        self.agent = agent
        self.publisher = EventPublisher(session_id)
        self.token_buffer = []
    
    async def on_start(self, model: str, messages: list):
        """Called when LLM starts generating."""
        await self.publisher.publish("agent_thinking", {
            "agent": self.agent,
            "message": f"[{self.agent}] Starting with {model}..."
        })
    
    async def on_token(self, token: str):
        """Called for each new token."""
        # Buffer tokens to reduce event frequency
        self.token_buffer.append(token)
        if len(self.token_buffer) >= 10:
            await self._flush_tokens()
    
    async def on_end(self, response: str):
        """Called when generation completes."""
        await self._flush_tokens()
        await self.publisher.publish("agent_thinking", {
            "agent": self.agent,
            "message": f"[{self.agent}] Completed"
        })
    
    async def on_error(self, error: Exception):
        """Called on error."""
        await self.publisher.publish("error", {
            "agent": self.agent,
            "message": str(error)
        })
    
    async def _flush_tokens(self):
        """Flush token buffer and publish as text chunk."""
        if self.token_buffer:
            text = "".join(self.token_buffer)
            await self.publisher.publish("llm_token", {
                "agent": self.agent,
                "text": text
            })
            self.token_buffer = []


# =============================================================================
# WORKFLOW EXECUTION
# =============================================================================

async def run_workflow(session_id: str, prompt: str, agent_mode: str) -> Dict[str, Any]:
    """
    Run PlaMol workflow with event publishing.
    
    Args:
        session_id: Session identifier
        prompt: User's query
        agent_mode: 'single-agent' or 'multi-agent'
    
    Returns:
        Dictionary with all results
    """
    publisher = EventPublisher(session_id)
    result_data = {
        "thinking_steps": [],
        "properties": None,
        "knowledge": [],
        "scientist_answers": [],
        "final_answer": ""
    }
    
    try:
        # Initialize PlaMol config
        await asyncio.to_thread(initialize_global_config)
        
        # Import workflow components (in thread to avoid blocking)
        await publisher.publish("agent_thinking", {
            "agent": "system",
            "message": "Initializing molecular analysis framework..."
        })
        
        # Import in function to avoid top-level import issues
        from langgraph.graph import StateGraph, END
        from PlaMol.Agents.Normalizer.normalizer import NormalizerAgent
        from PlaMol.Agents.Structural_Analyzer.structural_analyzer import StructuralAnalyzer
        from PlaMol.Agents.Questioner.questioner import QuestionerAgent
        from PlaMol.Agents.Scientist.scientist_node import ScientistNode
        from PlaMol.Agents.Chief_Scientist.chief_scientist import ChiefScientistAgent
        
        # Create workflow
        workflow = StateGraph(GraphState)
        
        # Capture the main event loop before entering thread pool
        main_loop = asyncio.get_event_loop()
        
        # Create streaming handler that works across threads
        def create_handler(agent_name: str):
            """Create a streaming handler that bridges thread pool to main event loop."""
            handler = APIStreamingHandler(session_id, agent_name)
            
            # Import here to avoid issues
            from PlaMol.wrappers.streaming_handler import CallbackStreamingHandler
            
            # Use run_coroutine_threadsafe to schedule coroutines in main loop
            def sync_on_start(model: str, messages: list):
                asyncio.run_coroutine_threadsafe(
                    handler.on_start(model, messages),
                    main_loop
                )
            
            def sync_on_token(token: str):
                asyncio.run_coroutine_threadsafe(
                    handler.on_token(token),
                    main_loop
                )
            
            def sync_on_end(response: str):
                asyncio.run_coroutine_threadsafe(
                    handler.on_end(response),
                    main_loop
                )
            
            def sync_on_error(error: Exception):
                asyncio.run_coroutine_threadsafe(
                    handler.on_error(error),
                    main_loop
                )
            
            return CallbackStreamingHandler(
                on_start=sync_on_start,
                on_token=sync_on_token,
                on_end=sync_on_end,
                on_error=sync_on_error
            )
        
        # Initialize agents
        await publisher.publish("agent_thinking", {
            "agent": "system",
            "message": "Setting up analysis agents..."
        })
        
        # Create agents with streaming handlers that work across threads
        normalizer = NormalizerAgent(stream=True, streaming_handler=create_handler("normalizer"))
        structural_analyzer = StructuralAnalyzer(stream=False, streaming_handler=None)  # Keep this one without streaming
        questioner = QuestionerAgent(stream=True, streaming_handler=create_handler("questioner"))
        
        scientist_ids = ["scientist_1", "scientist_2", "scientist_3"] if agent_mode == "multi-agent" else ["scientist_1"]
        scientist_node = ScientistNode(
            scientist_ids=scientist_ids,
            stream=True,
            streaming_handler=create_handler("scientist")
        )
        chief_scientist = ChiefScientistAgent(stream=True, streaming_handler=create_handler("chief_scientist"))
        property_expert = PropertyExpertAgent(stream=True, streaming_handler=create_handler("property_expert"))
        # Add nodes
        workflow.add_node("normalizer", normalizer)
        workflow.add_node("structural_analyzer", structural_analyzer)
        workflow.add_node("property_expert", property_expert)

        workflow.add_node("questioner", questioner)
        workflow.add_node("scientist_node", scientist_node)
        workflow.add_node("chief_scientist", chief_scientist)
        # Define flow
        workflow.set_entry_point("normalizer")
        workflow.add_edge("normalizer", "structural_analyzer")
        workflow.add_edge("structural_analyzer", "property_expert")
        workflow.add_edge("property_expert", "questioner")        
        
        def _found_final_answer(state: GraphState) -> bool:
            knowledge_package = state.get("knowledge_package")
            if knowledge_package and knowledge_package.has_final_answer:
              return True
            return False
    
        workflow.add_conditional_edges(
            "questioner",
            lambda s: "chief_scientist" if _found_final_answer(s) else "scientist_node",
            {"chief_scientist": "chief_scientist", "scientist_node": "scientist_node"},
        )
        workflow.add_edge("scientist_node", "chief_scientist")
        
        def _should_continue(state: GraphState) -> bool:
            phase = state.get("analysis_phase")
            if phase and phase.status == "complete":
                return False
            return True
        
        workflow.add_conditional_edges(
            "chief_scientist",
            lambda s: "scientist_node" if _should_continue(s) else END,
            {"scientist_node": "scientist_node", END: END},
        )
        
        compiled_workflow = workflow.compile()
        
        # Run workflow with timeout
        await publisher.publish("agent_thinking", {
            "agent": "system",
            "message": "Executing analysis workflow..."
        })
        
        initial_state = {
            "raw_input": prompt,
            "messages": []
        }
        
        # Run in thread pool to avoid blocking
        result = await asyncio.to_thread(compiled_workflow.invoke, initial_state)
        
        # Extract results
        molecule_ref = result.get("molecule_ref")
        struct_profile = result.get("struct_profile")
        knowledge_package = result.get("knowledge_package")
        final_answer_obj = result.get("final_answer")
        
        # Publish molecular properties
        if struct_profile and molecule_ref:
            descriptors = struct_profile.descriptors if hasattr(struct_profile, 'descriptors') else None
            if descriptors:
                properties = {
                    "smiles": getattr(molecule_ref, "smiles", ""),
                    "iupac": getattr(molecule_ref, "iupac_name", ""),
                    "molecular_formula": getattr(molecule_ref, "molecular_formula", ""),
                    "molecular_weight": getattr(descriptors, "molar_mass", 0),
                    "log_p": getattr(descriptors, "logp", 0),
                    "tpsa": getattr(descriptors, "tpsa", 0),
                    "h_bond_donors": getattr(descriptors, "num_h_donors", 0),
                    "h_bond_acceptors": getattr(descriptors, "num_h_acceptors", 0),
                    "rotatable_bonds": getattr(descriptors, "num_rotatable_bonds", 0),
                    "aromatic_rings": getattr(descriptors, "num_aromatic_rings", 0)
                }
                result_data["properties"] = properties
                await publisher.publish("properties", properties)
        
        # Publish knowledge sources
        if knowledge_package and hasattr(knowledge_package, 'knowledge_gaps'):
            for gap in knowledge_package.knowledge_gaps:
                if hasattr(gap, 'questions'):
                    for question in gap.questions:
                        if hasattr(question, 'answer') and question.answer:
                            knowledge_item = {
                                "query": getattr(question, "question", ""),
                                "result": question.answer,
                                "source": question.sources[0] if hasattr(question, 'sources') and question.sources else "Unknown"
                            }
                            result_data["knowledge"].append(knowledge_item)
                            await publisher.publish("knowledge", knowledge_item)
        
        # Extract final answer
        if final_answer_obj:
            if hasattr(final_answer_obj, 'answer'):
                result_data["final_answer"] = final_answer_obj.answer
            else:
                result_data["final_answer"] = str(final_answer_obj)
        
        await publisher.publish("answer", {
            "content": result_data["final_answer"]
        })
        
        return result_data
        
    except Exception as e:
        logger.error(f"Workflow error: {e}", scope="workflow")
        await publisher.publish("error", {
            "agent": "system",
            "message": str(e)
        })
        raise

