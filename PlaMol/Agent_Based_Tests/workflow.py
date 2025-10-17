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

from PlaMol.Agents.PropertyExpert import PropertyExpertAgent
from PlaMol.utils import get_logger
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


# =============================================================================
# WORKFLOW SETUP
# =============================================================================

def create_workflow():
    """Create complete PlaMol workflow: Normalizer -> Structural -> Questioner -> Scientists -> Chief Scientist"""
    workflow = StateGraph(GraphState)
    
    logger = get_logger("workflow-oxaflumazine")
    # Initialize agents
    normalizer = NormalizerAgent(logger=logger, scope="workflow")
    structural_analyzer = StructuralAnalyzer(logger=logger, scope="workflow")
    questioner = QuestionerAgent(logger=logger, scope="workflow")
    scientist_node = ScientistNode(scientist_ids=["scientist_1", "scientist_2", "scientist_3"], logger=logger, scope="workflow")
    chief_scientist = ChiefScientistAgent(logger=logger, scope="workflow")
    property_expert = PropertyExpertAgent(logger=logger, scope="workflow")
    
    # Add nodes
    workflow.add_node("normalizer", normalizer)
    workflow.add_node("property_expert", property_expert)
    workflow.add_node("structural_analyzer", structural_analyzer)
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

    def _continue_debate(state: GraphState) -> bool:
        phase = state.get("analysis_phase")
        if phase and phase.status == "complete":
            return False
        return True

    
    workflow.add_conditional_edges(
        "chief_scientist",
        lambda s: "scientist_node" if _continue_debate(s) else END,
        {"scientist_node": "scientist_node", END: END},
    )    
    return workflow.compile()


# =============================================================================
# MAIN FUNCTION
# =============================================================================

def main():
    """Run the complete workflow with aspirin blood-brain barrier query"""
    print("="*80)
    print("PLAMOL COMPLETE WORKFLOW TEST")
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
        # "raw_input": "can CC(C)(C)NC(=O)[C@@H]1CN(CCN1C[C@@H](O)C[C@@H](Cc2ccccc2)C(=O)N[C@@H]3[C@H](O)Cc4ccccc34)Cc5cccnc5 permeate the blood-brain barrier?",
        # "raw_input": "does aspirin permeate the blood-brain barrier?",
        # "raw_input": "what is the molecular formula of aspirin?",
        "raw_input": "can oxaflumazine permeate the blood-brain barrier?",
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


if __name__ == "__main__":
    main()

