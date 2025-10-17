"""
Search Agent Test

Simple test workflow that processes a molecule through:
1. Normalizer Agent - extracts molecule reference and task
2. Structural Analyzer Agent - analyzes molecular structure
3. Reflection Agent - analyzes knowledge gaps
4. Planner Agent - generates sub-questions for knowledge gaps
5. Search Agent - searches for answers to sub-questions

This test demonstrates the search agent in the PlaMol pipeline.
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
from PlaMol.Agents.Questioner.reflection import ReflectionAgent
from PlaMol.Agents.Questioner.planner import PlannerAgent
from PlaMol.Agents.Questioner.search import SearchAgent
from PlaMol.schemas import GraphState
from PlaMol.utils.schema_to_text import (
    print_molecule_ref,
    print_struct_profile,
    print_knowledge_pack,
    print_task
)
from PlaMol.config import initialize_global_config


# =============================================================================
# WORKFLOW SETUP
# =============================================================================

def create_workflow():
    """Create PlaMol workflow: Normalizer -> Structural Analyzer -> Reflection -> Planner -> Search"""
    workflow = StateGraph(GraphState)
    
    # Initialize agents
    normalizer = NormalizerAgent()
    structural_analyzer = StructuralAnalyzer()
    reflection_agent = ReflectionAgent().reflect
    planner_agent = PlannerAgent().plan
    search_agent = SearchAgent().search
    
    # Add nodes
    workflow.add_node("normalizer", normalizer)
    workflow.add_node("structural_analyzer", structural_analyzer)
    workflow.add_node("reflection", reflection_agent)
    workflow.add_node("planner", planner_agent)
    workflow.add_node("search", search_agent)
    
    # Define flow
    workflow.set_entry_point("normalizer")
    workflow.add_edge("normalizer", "structural_analyzer")
    workflow.add_edge("structural_analyzer", "reflection")
    workflow.add_edge("reflection", "planner")
    workflow.add_edge("planner", "search")
    workflow.add_edge("search", END)
    
    return workflow.compile()


# =============================================================================
# MAIN FUNCTION
# =============================================================================

def main():
    """Run the workflow with aspirin blood-brain barrier query"""
    print("="*80)
    print("PLAMOL SEARCH AGENT TEST")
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
    
    # Test query about aspirin crossing blood-brain barrier
    initial_state = {
        "raw_input": "can aspirin cross the blood-brain barrier?",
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
        print_task(result["task"])
        
        print("\nSTRUCTURAL PROFILE:")
        print("-" * 40)
        print_struct_profile(result["struct_profile"])
        
        print("\nKNOWLEDGE PACK (with search results):")
        print("-" * 40)
        print_knowledge_pack(result["knowledge_package"])
        
    except Exception as e:
        print(f"❌ Workflow failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
