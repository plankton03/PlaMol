"""
Workflow Integration Example with PropertyExpert Agent

This script demonstrates how to integrate the PropertyExpert agent into
a complete PlaMol workflow.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from PlaMol.schemas import GraphState, AnalysisPhase, AnalysisIteration
from PlaMol.Agents.Normalizer.normalizer import NormalizerAgent
from PlaMol.Agents.PropertyExpert import PropertyExpertAgent
from PlaMol.Agents.Structural_Analyzer.structural_analyzer import StructuralAnalyzerAgent
from PlaMol.Agents.Questioner.questioner import QuestionerAgent
from PlaMol.Agents.Scientist.scientist import ScientistAgent
from PlaMol.Agents.Chief_Scientist.chief_scientist import ChiefScientistAgent


def run_simple_workflow(query: str):
    """
    Run a simple workflow: Normalizer → PropertyExpert → StructuralAnalyzer
    
    Args:
        query: User query about a molecule
    """
    print("\n" + "="*80)
    print("SIMPLE WORKFLOW: Normalizer → PropertyExpert → StructuralAnalyzer")
    print("="*80)
    print(f"Query: {query}\n")
    
    # Initialize state
    state = {
        "raw_input": query,
        "messages": []
    }
    
    # Step 1: Normalize the input
    print("🔹 Step 1: Normalizing input...")
    normalizer = NormalizerAgent()
    state = normalizer(state)
    
    molecule_ref = state.get("molecule_ref")
    task = state.get("task")
    print(f"  ✓ Molecule: {molecule_ref.common_name}")
    print(f"  ✓ SMILES: {molecule_ref.smiles}")
    print(f"  ✓ Task: {task.task_query}\n")
    
    # Step 2: Run PropertyExpert
    print("🔹 Step 2: Running PropertyExpert for GNN analysis...")
    property_expert = PropertyExpertAgent()
    state = property_expert(state)
    
    expert_analysis = state.get("expert_analysis")
    print(f"  ✓ Selected Tool: {expert_analysis.selected_tool}")
    print(f"  ✓ Confidence: {expert_analysis.confidence}")
    print(f"  ✓ Reasoning: {expert_analysis.tool_reasoning}")
    print(f"  ✓ Result Preview: {str(expert_analysis.prediction_result.get('explanation', 'N/A'))[:150]}...\n")
    
    # Step 3: Structural Analysis
    print("🔹 Step 3: Running StructuralAnalyzer...")
    structural_analyzer = StructuralAnalyzerAgent()
    state = structural_analyzer(state)
    
    struct_profile = state.get("struct_profile")
    print(f"  ✓ Molecular Formula: {struct_profile.descriptors.molecular_formula}")
    print(f"  ✓ Molecular Weight: {struct_profile.descriptors.molecular_weight:.2f}")
    print(f"  ✓ Total Rings: {struct_profile.ring_stats.total_rings}\n")
    
    print("="*80)
    print("WORKFLOW COMPLETE")
    print("="*80)
    
    return state


def run_full_workflow(query: str):
    """
    Run a full workflow including knowledge gathering and scientist analysis.
    
    Args:
        query: User query about a molecule
    """
    print("\n" + "="*80)
    print("FULL WORKFLOW: All Agents Including PropertyExpert")
    print("="*80)
    print(f"Query: {query}\n")
    
    # Initialize state
    state = {
        "raw_input": query,
        "messages": [],
        "analysis_phase": AnalysisPhase(
            current_iteration=0,
            status="incomplete",
            iterations={
                0: AnalysisIteration(
                    consensus_analysis=None,
                    feedback=[],
                    scientist_reports=[]
                )
            }
        )
    }
    
    # Step 1: Normalize
    print("🔹 Step 1: Normalizing input...")
    normalizer = NormalizerAgent()
    state = normalizer(state)
    print(f"  ✓ Molecule: {state['molecule_ref'].common_name}\n")
    
    # Step 2: PropertyExpert (NEW!)
    print("🔹 Step 2: PropertyExpert - GNN Tool Selection...")
    property_expert = PropertyExpertAgent()
    state = property_expert(state)
    expert_analysis = state.get("expert_analysis")
    print(f"  ✓ Tool: {expert_analysis.selected_tool}")
    print(f"  ✓ Confidence: {expert_analysis.confidence}\n")
    
    # Step 3: Structural Analysis
    print("🔹 Step 3: Structural Analysis...")
    structural_analyzer = StructuralAnalyzerAgent()
    state = structural_analyzer(state)
    print(f"  ✓ Completed\n")
    
    # Step 4: Knowledge Gathering
    print("🔹 Step 4: Knowledge Gathering (Questioner)...")
    questioner = QuestionerAgent()
    state = questioner(state)
    knowledge_package = state.get("knowledge_package")
    print(f"  ✓ Questions generated: {len(knowledge_package.knowledge_pack)}\n")
    
    # Step 5: Scientist Analysis (multi-scientist)
    print("🔹 Step 5: Scientist Analysis...")
    scientist_1 = ScientistAgent(scientist_id="scientist_1")
    scientist_2 = ScientistAgent(scientist_id="scientist_2")
    
    state = scientist_1(state)
    state = scientist_2(state)
    print(f"  ✓ Scientists completed analysis\n")
    
    # Step 6: Chief Scientist Consensus
    print("🔹 Step 6: Chief Scientist Consensus...")
    chief_scientist = ChiefScientistAgent()
    state = chief_scientist(state)
    
    final_answer = state.get("final_answer")
    if final_answer:
        print(f"  ✓ Final Answer: {final_answer.short_answer}\n")
    
    print("="*80)
    print("FULL WORKFLOW COMPLETE")
    print("="*80)
    
    # Print summary
    print("\n📊 WORKFLOW SUMMARY:")
    print(f"  • Molecule: {state['molecule_ref'].common_name}")
    print(f"  • GNN Tool Used: {expert_analysis.selected_tool}")
    print(f"  • GNN Confidence: {expert_analysis.confidence}")
    print(f"  • Knowledge Items: {len(knowledge_package.knowledge_pack)}")
    print(f"  • Scientist Reports: {len(state['analysis_phase'].iterations[0].scientist_reports)}")
    if final_answer:
        print(f"  • Final Answer: {final_answer.short_answer}")
        print(f"  • Reasoning Points: {len(final_answer.reasoning)}")
        print(f"  • Cautions: {len(final_answer.caution)}")
    
    return state


def demonstrate_tool_selection():
    """
    Demonstrate PropertyExpert's ability to select different tools based on queries.
    """
    print("\n" + "="*80)
    print("TOOL SELECTION DEMONSTRATION")
    print("="*80 + "\n")
    
    test_queries = [
        ("Can aspirin cross the blood-brain barrier?", "bbbp_predictor"),
        ("Is caffeine toxic?", "toxicity_predictor"),
        ("What is the solubility of ethanol?", "solubility_predictor"),
        ("What functional groups does aspirin have?", "functional_groups"),
        ("Can this molecule inhibit HIV?", "hiv_inhibitor_predictor"),
    ]
    
    for query, expected_tool in test_queries:
        print(f"Query: {query}")
        
        # Run just normalizer and property expert
        state = {"raw_input": query, "messages": []}
        
        normalizer = NormalizerAgent()
        state = normalizer(state)
        
        property_expert = PropertyExpertAgent()
        state = property_expert(state)
        
        expert_analysis = state.get("expert_analysis")
        selected = expert_analysis.selected_tool
        confidence = expert_analysis.confidence
        
        match = "✓" if selected == expected_tool else "✗"
        print(f"  {match} Selected: {selected} (expected: {expected_tool})")
        print(f"    Confidence: {confidence}")
        print(f"    Reasoning: {expert_analysis.tool_reasoning[:100]}...")
        print()
    
    print("="*80)


if __name__ == "__main__":
    print("\n" + "="*80)
    print("PROPERTY EXPERT WORKFLOW INTEGRATION EXAMPLES")
    print("="*80)
    
    # Example 1: Simple workflow with PropertyExpert
    try:
        print("\n\n📍 EXAMPLE 1: Simple Workflow")
        run_simple_workflow("Can aspirin cross the blood-brain barrier?")
    except Exception as e:
        print(f"❌ Example 1 failed: {e}")
    
    # Example 2: Tool selection demonstration
    try:
        print("\n\n📍 EXAMPLE 2: Tool Selection")
        demonstrate_tool_selection()
    except Exception as e:
        print(f"❌ Example 2 failed: {e}")
    
    # Example 3: Full workflow (commented out as it's time-consuming)
    # try:
    #     print("\n\n📍 EXAMPLE 3: Full Workflow")
    #     run_full_workflow("Is aspirin toxic to humans?")
    # except Exception as e:
    #     print(f"❌ Example 3 failed: {e}")
    
    print("\n\n" + "="*80)
    print("ALL EXAMPLES COMPLETE")
    print("="*80 + "\n")

