"""
Scientist Agent Test

Simple test workflow that processes a molecule through:
1. Normalizer Agent - extracts molecule reference and task
2. Structural Analyzer Agent - analyzes molecular structure
3. Questioner Agent - gathers relevant knowledge
4. Scientist Agent - analyzes and provides expert assessment

This test demonstrates the complete scientist agent in the PlaMol pipeline.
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
from PlaMol.Agents.Questioner.questioner import QuestionerAgent
from PlaMol.Agents.Scientist.scientist import ScientistAgent
from PlaMol.schemas import GraphState, AnalysisPhase, AnalysisIteration
from PlaMol.utils.schema_to_text import (
    print_molecule_ref,
    print_struct_profile,
    print_knowledge_pack,
    print_task,
    print_scientist_report
)
from PlaMol.config import initialize_global_config
from PlaMol.Agents.Scientist.scientist_node import ScientistNode



# =============================================================================
# WORKFLOW SETUP
# =============================================================================

def create_workflow():
    """Create PlaMol workflow: Normalizer -> Structural Analyzer -> Questioner -> Scientist"""
    workflow = StateGraph(GraphState)
    
    # Initialize agents
    normalizer = NormalizerAgent()
    structural_analyzer = StructuralAnalyzer()
    questioner = QuestionerAgent()
    scientist = ScientistNode()
    
    # Add nodes
    workflow.add_node("normalizer", normalizer)
    workflow.add_node("structural_analyzer", structural_analyzer)
    workflow.add_node("questioner", questioner)
    workflow.add_node("scientist", scientist)
    
    # Define flow
    workflow.set_entry_point("normalizer")
    workflow.add_edge("normalizer", "structural_analyzer")
    workflow.add_edge("structural_analyzer", "questioner")
    workflow.add_edge("questioner", "scientist")
    workflow.add_edge("scientist", END)
    
    return workflow.compile()


# =============================================================================
# MAIN FUNCTION
# =============================================================================

def main():
    """Run the workflow with aspirin blood-brain barrier query"""
    print("="*80)
    print("PLAMOL SCIENTIST AGENT TEST")
    print("="*80)
    
    # Initialize global configuration
    try:
        initialize_global_config()
        print("✅ Global configuration initialized")
    except Exception as e:
        print(f"❌ Failed to initialize configuration: {e}")
        print("Make sure environment variables are set (PLAMOL_LLM_GROQ_API_KEY, TAVILY_API_KEY, etc.)")
        return
    
    # Create workflow
    workflow = create_workflow()
    
    # Initialize analysis phase for storing scientist reports
    analysis_phase = AnalysisPhase(
        current_iteration=0,
        status="incomplete",
        iterations={
            0: AnalysisIteration()  # All fields have defaults now
        }
    )
    
    # Test query about aspirin crossing blood-brain barrier
    initial_state = {
        "raw_input": "can aspirin cross the blood-brain barrier?",
        "messages": [],
        "analysis_phase": analysis_phase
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
        print_task(result["task"])
        
        print("\nSTRUCTURAL PROFILE:")
        print("-" * 40)
        print_struct_profile(result["struct_profile"])
        
        print("\nKNOWLEDGE PACK:")
        print("-" * 40)
        print_knowledge_pack(result["knowledge_package"])
        
        
        
    except Exception as e:
        print(f"❌ Workflow failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
