"""
Complete PlaMol Workflow Test

Simple test workflow that processes a molecule through the complete pipeline:
1. Normalizer Agent - extracts molecule reference and task
2. Structural Analyzer Agent - analyzes molecular structure
3. Questioner Agent - complete knowledge gathering (reflection → planner → search)
4. Scientist Node - multiple scientists analyze the data
5. Chief Scientist Agent - reaches consensus and generates final answer

This test demonstrates the complete PlaMol workflow.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from PlaMol.utils import logger
from dotenv import load_dotenv
load_dotenv()

from langgraph.graph import StateGraph, END
from PlaMol.Agents.Normalizer.normalizer import NormalizerAgent
from PlaMol.Agents.Structural_Analyzer.structural_analyzer import StructuralAnalyzer
from PlaMol.Agents.Questioner.questioner import QuestionerAgent
from PlaMol.Agents.Scientist.scientist_node import ScientistNode
from PlaMol.Agents.Chief_Scientist.chief_scientist import ChiefScientistAgent
from PlaMol.schemas import GraphState
from PlaMol.utils.schema_to_text import (
    print_molecule_ref,
    print_scientist_report,
    print_struct_profile,
    print_knowledge_pack,
    print_task,
    print_final_answer
)
from PlaMol.config import initialize_global_config
from PlaMol.wrappers.streaming_handler import (
    ConsoleStreamingHandler,
    LoggingStreamingHandler,
    CompositeStreamingHandler,
    CallbackStreamingHandler
)
import datetime
import json
import uuid
from pathlib import Path


# =============================================================================
# JSON STREAMING HANDLER SETUP
# =============================================================================

def create_json_streaming_handler(output_file: str = None):
    """
    Create a streaming handler that writes all LLM events to JSON file.
    
    Creates an API-ready JSON structure with all streaming events, tokens,
    and metadata for easy consumption by APIs and other systems.
    
    Args:
        output_file: Path to output file. If None, creates timestamped file in logs/
    
    Returns:
        CallbackStreamingHandler configured to write JSON to file
    """
    # Create logs directory if it doesn't exist
    logs_dir = Path(__file__).parent.parent / ".logs" / "streaming"
    logs_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate filename with timestamp if not provided
    if output_file is None:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = logs_dir / f"streaming_output_{timestamp}.json"
    else:
        output_file = Path(output_file)
    
    # Initialize JSON structure
    json_data = {
        "workflow_id": str(uuid.uuid4()),
        "workflow_start": datetime.datetime.now().isoformat(),
        "workflow_end": None,
        "total_generations": 0,
        "total_tokens": 0,
        "generations": []
    }
    
    # Track current generation
    current_generation = {}
    
    def on_start(model: str, messages: list):
        """Start a new generation entry."""
        nonlocal current_generation
        
        current_generation = {
            "id": str(uuid.uuid4()),
            "model": model,
            "start_time": datetime.datetime.now().isoformat(),
            "end_time": None,
            "duration": None,
            "messages": [
                {
                    "role": msg.get("role", "unknown"),
                    "content": msg.get("content", "")[:200] + "..." if len(msg.get("content", "")) > 200 else msg.get("content", "")
                }
                for msg in messages
            ],
            "tokens": [],
            "response": "",
            "token_count": 0,
            "character_count": 0,
            "status": "in_progress",
            "error": None
        }
        
        # Write intermediate JSON (so we can see progress)
        _write_json()
    
    def on_token(token: str):
        """Add token to current generation."""
        if current_generation:
            current_generation["tokens"].append(token)
            current_generation["response"] += token
            current_generation["token_count"] += 1
            current_generation["character_count"] = len(current_generation["response"])
            
            # Write after every 10 tokens for progress monitoring
            if current_generation["token_count"] % 10 == 0:
                _write_json()
    
    def on_end(response: str):
        """Complete the current generation."""
        if current_generation:
            end_time = datetime.datetime.now()
            current_generation["end_time"] = end_time.isoformat()
            current_generation["status"] = "completed"
            current_generation["response"] = response
            current_generation["character_count"] = len(response)
            
            # Calculate duration
            start_time = datetime.datetime.fromisoformat(current_generation["start_time"])
            duration = (end_time - start_time).total_seconds()
            current_generation["duration"] = duration
            
            # Add to generations list
            json_data["generations"].append(current_generation.copy())
            json_data["total_generations"] += 1
            json_data["total_tokens"] += current_generation["token_count"]
            
            # Write final JSON
            _write_json()
    
    def on_error(error: Exception):
        """Record error in current generation."""
        if current_generation:
            current_generation["status"] = "error"
            current_generation["error"] = {
                "type": type(error).__name__,
                "message": str(error)
            }
            current_generation["end_time"] = datetime.datetime.now().isoformat()
            
            # Add to generations list even if error
            json_data["generations"].append(current_generation.copy())
            json_data["total_generations"] += 1
            
            # Write JSON with error
            _write_json()
    
    def _write_json():
        """Write the current JSON structure to file."""
        # Create a copy for writing (include in-progress generation if exists)
        output_data = json_data.copy()
        
        # If there's a current generation in progress, add it temporarily for monitoring
        if current_generation and current_generation not in json_data["generations"]:
            output_data["generations"] = json_data["generations"] + [current_generation]
        
        # Write to file
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    def cleanup():
        """Finalize JSON and close."""
        json_data["workflow_end"] = datetime.datetime.now().isoformat()
        
        # Calculate total duration
        if json_data["workflow_start"] and json_data["workflow_end"]:
            start = datetime.datetime.fromisoformat(json_data["workflow_start"])
            end = datetime.datetime.fromisoformat(json_data["workflow_end"])
            json_data["workflow_duration"] = (end - start).total_seconds()
        
        # Final write
        _write_json()
    
    # Create handler
    handler = CallbackStreamingHandler(
        on_start=on_start,
        on_token=on_token,
        on_end=on_end,
        on_error=on_error
    )
    
    # Store cleanup function and file info on handler for later access
    handler._output_file = output_file
    handler._cleanup = cleanup
    handler._json_data = json_data  # For external access if needed
    
    return handler


# =============================================================================
# WORKFLOW SETUP
# =============================================================================

def create_workflow(streaming_handler=None, use_streaming=True):
    """
    Create complete PlaMol workflow with streaming support.
    
    Args:
        streaming_handler: Optional custom streaming handler. If None and use_streaming=True,
                          uses CompositeStreamingHandler (console + logging)
        use_streaming: Whether to enable streaming (default: True)
    
    Returns:
        Compiled workflow graph
    """
    workflow = StateGraph(GraphState)
    
    # Set up streaming handler
    if use_streaming and streaming_handler is None:
        # Default: Console output with agent prefixes + logging
        streaming_handler = CompositeStreamingHandler([
            ConsoleStreamingHandler(prefix="🔵 ", suffix="", flush=True),
            LoggingStreamingHandler(scope="workflow")
        ])
    
    # Initialize agents with streaming
    normalizer = NormalizerAgent(
        stream=use_streaming,
        streaming_handler=streaming_handler
    )
    structural_analyzer = StructuralAnalyzer(
        stream=use_streaming,
        streaming_handler=streaming_handler
    )
    questioner = QuestionerAgent(
        stream=use_streaming,
        streaming_handler=streaming_handler
    )
    scientist_node = ScientistNode(
        scientist_ids=["scientist_1", "scientist_2", "scientist_3"],
        stream=use_streaming,
        streaming_handler=streaming_handler
    )
    chief_scientist = ChiefScientistAgent(
        stream=use_streaming,
        streaming_handler=streaming_handler
    )
    
    # Add nodes
    workflow.add_node("normalizer", normalizer)
    workflow.add_node("structural_analyzer", structural_analyzer)
    workflow.add_node("questioner", questioner)
    workflow.add_node("scientist_node", scientist_node)
    workflow.add_node("chief_scientist", chief_scientist)
    
    # Define flow
    workflow.set_entry_point("normalizer")
    workflow.add_edge("normalizer", "structural_analyzer")
    workflow.add_edge("structural_analyzer", "questioner")
    workflow.add_edge("questioner", "scientist_node")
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
    return workflow.compile()


# =============================================================================
# MAIN FUNCTION
# =============================================================================

def main():
    """Run the complete workflow with JSON streaming"""
    print("="*80)
    print("PLAMOL COMPLETE WORKFLOW TEST WITH JSON STREAMING")
    print("="*80)
    print("\n📡 Streaming enabled - LLM responses written to JSON in real-time!")
    print("🔵 Blue indicators show streaming tokens in console")
    print("📋 API-ready JSON output with all streaming events")
    print("="*80 + "\n")
    
    # Initialize global configuration
    try:
        initialize_global_config()
        print("✅ Global configuration initialized")
    except Exception as e:
        print(f"❌ Failed to initialize configuration: {e}")
        print("Make sure environment variables are set (PLAMOL_LLM_GROQ_API_KEY, TAVILY_API_KEY, etc.)")
        return
    
    # Create JSON streaming handler
    json_handler = create_json_streaming_handler()
    print(f"📋 JSON output file: {json_handler._output_file}")
    print(f"   (Writing structured JSON in real-time)\n")
    
    # Create composite handler: JSON + console + logging
    composite_handler = CompositeStreamingHandler([
        json_handler,  # Write to JSON
        ConsoleStreamingHandler(prefix="🔵 ", suffix="", flush=True),  # Show in console
        LoggingStreamingHandler(scope="workflow")  # Log via PlaMol system
    ])
    
    # Create workflow with composite streaming handler
    workflow = create_workflow(streaming_handler=composite_handler, use_streaming=True)
    
    # Test query about aspirin crossing blood-brain barrier
    initial_state = {
        "raw_input": "can CC(C)(C)NC(=O)[C@@H]1CN(CCN1C[C@@H](O)C[C@@H](Cc2ccccc2)C(=O)N[C@@H]3[C@H](O)Cc4ccccc34)Cc5cccnc5 permeate the blood-brain barrier?",
        "messages": []
    }
    
    print(f"\nQuery: {initial_state['raw_input']}")
    print("\nRunning complete workflow...")
    print("-" * 80)
    
    try:
        result = workflow.invoke(initial_state)
        
        print("\n" + "="*80)
        print("✅ WORKFLOW COMPLETED SUCCESSFULLY!")
        print("="*80)
        
        print("\n" + "="*80)
        print("WORKFLOW RESULTS")
        print("="*80)
        
        print("\nMOLECULE REFERENCE:")
        print("-" * 40)
        print_molecule_ref(result["molecule_ref"])
        
        print("\nTASK:")
        print("-" * 40)
        print_task(result["task"])
        
        print("\nSTRUCTURAL PROFILE:")
        print("-" * 40)
        print_struct_profile(result["struct_profile"])
        
        print("\nKNOWLEDGE PACK:")
        print("-" * 40)
        print_knowledge_pack(result["knowledge_package"])

        print("\nMESSAGES:")
        print("-" * 40)
        print(result["messages"])

        
    except Exception as e:
        print(f"\n❌ Workflow failed with error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Finalize JSON handler
        if hasattr(json_handler, '_cleanup'):
            json_handler._cleanup()
            print("\n" + "="*80)
            print("📋 JSON STREAMING OUTPUT SAVED")
            print("="*80)
            print(f"File: {json_handler._output_file}")
            print(f"Size: {json_handler._output_file.stat().st_size} bytes")
            print(f"Total Generations: {json_handler._json_data.get('total_generations', 0)}")
            print(f"Total Tokens: {json_handler._json_data.get('total_tokens', 0)}")
            print("="*80)
            print("\n💡 JSON file can be consumed by APIs or processed by other tools")


if __name__ == "__main__":
    main()

