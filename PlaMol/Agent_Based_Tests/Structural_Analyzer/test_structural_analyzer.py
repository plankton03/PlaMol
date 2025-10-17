"""
Structural Analyzer Test

Simple test workflow that processes a molecule through:
1. Normalizer Agent - extracts molecule reference
2. Structural Analyzer Agent - analyzes molecular structure

This test demonstrates the basic PlaMol pipeline.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv()

from langgraph.graph import StateGraph, END
from PlaMol.Agents.Normalizer.normalizer import NormalizerAgent
from PlaMol.Agents.Structural_Analyzer.structural_analyzer import StructuralAnalyzer
from PlaMol.schemas import GraphState
from PlaMol.utils.schema_to_text import (
    print_molecule_ref,
    print_struct_profile
)
from PlaMol.config import initialize_global_config


# =============================================================================
# WORKFLOW SETUP
# =============================================================================

def create_workflow():
    """Create PlaMol workflow: Normalizer -> Structural Analyzer"""
    workflow = StateGraph(GraphState)
    
    # Initialize agents
    normalizer = NormalizerAgent()
    structural_analyzer = StructuralAnalyzer()
    
    # Add nodes
    workflow.add_node("normalizer", normalizer)
    workflow.add_node("structural_analyzer", structural_analyzer)
    
    # Define flow
    workflow.set_entry_point("normalizer")
    workflow.add_edge("normalizer", "structural_analyzer")
    workflow.add_edge("structural_analyzer", END)
    
    return workflow.compile()


# =============================================================================
# MAIN FUNCTION
# =============================================================================

def main():
    """Run the workflow with aspirin blood-brain barrier query"""
    print("="*80)
    print("PLAMOL STRUCTURAL ANALYZER TEST")
    print("="*80)
    
    # Initialize global configuration
    try:
        initialize_global_config()
        print("✅ Global configuration initialized")
    except Exception as e:
        print(f"❌ Failed to initialize configuration: {e}")
        print("Make sure environment variables are set (PLAMOL_LLM_GROQ_API_KEY, etc.)")
        return
    
    # Create workflow
    workflow = create_workflow()
    
    # Test query about aspirin and blood-brain barrier
    initial_state = {
        "raw_input": "what is the solubility of CC(C)CC1=CC=C(C=C1)C(C)C(=O)O in water?",
        "messages": []
    }
    
    print(f"\nQuery: {initial_state['raw_input']}")
    print("\nRunning workflow...")
    
    try:
        result = workflow.invoke(initial_state)
        
        print("\n✅ Workflow completed successfully!")
        
        print("\nMOLECULE REFERENCE:")
        print("-" * 40)
        print_molecule_ref(result["molecule_ref"])
        
        print("\nTASK:")
        print("-" * 40)
        print(f"Task Query: {result['task'].task_query}")
        
        print("\nSTRUCTURAL PROFILE:")
        print("-" * 40)
        print_struct_profile(result["struct_profile"])
        
    except Exception as e:
        print(f"❌ Workflow failed with error: {e}")


if __name__ == "__main__":
    main()
