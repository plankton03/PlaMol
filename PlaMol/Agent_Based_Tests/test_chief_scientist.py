#!/usr/bin/env python3
"""
Test for the Chief Scientist agent with graph workflow.
Tests the complete workflow: normalizer -> structural analyzer -> questioner -> scientist -> chief scientist
"""

import os
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END

# Load environment variables
load_dotenv()

# Import agents
from PlaMol.Agents.Normalizer.normalizer import normalizer_node
from PlaMol.Agents.Structural_Analyzer.structural_analyzer import StructuralAnalyzer
from PlaMol.Agents.Questioner.questioner import QuestionerAgent
from PlaMol.Agents.Scientist.scientist_node import ScientistNode
from PlaMol.Agents.Chief_Scientist.chief_scientist import ChiefScientistAgent
from PlaMol.schemas import GraphState
from PlaMol.utils.logger import llm_logger


def create_chief_scientist_graph():
    """Create a graph with Chief Scientist workflow: normalizer -> structural analyzer -> questioner -> scientist -> chief scientist."""
    
    # Initialize agents
    structural_analyzer = StructuralAnalyzer()
    questioner = QuestionerAgent()
    scientist_node = ScientistNode()  # This runs multiple scientists
    chief_scientist = ChiefScientistAgent()
    
    # Create the graph
    workflow = StateGraph(GraphState)
    
    # Add nodes
    workflow.add_node("normalizer", normalizer_node)
    workflow.add_node("structural_analyzer", structural_analyzer)
    workflow.add_node("questioner", questioner)
    workflow.add_node("scientist", scientist_node)
    workflow.add_node("chief_scientist", chief_scientist)
    
    # Add edges - sequential flow
    workflow.add_edge("normalizer", "structural_analyzer")
    workflow.add_edge("structural_analyzer", "questioner")
    workflow.add_edge("questioner", "scientist")
    workflow.add_edge("scientist", "chief_scientist")
    workflow.add_edge("chief_scientist", END)
    
    # Set entry point
    workflow.set_entry_point("normalizer")
    
    return workflow.compile()


def test_chief_scientist_workflow():
    """Test the complete Chief Scientist workflow with a sample molecule."""
    
    print("🧬 Testing Chief Scientist Workflow")
    print("=" * 50)
    
    # Create the workflow
    workflow = create_chief_scientist_graph()
    
    # Test input
    test_input = {
        "smiles": "CC(C)CC1=CC=C(C=C1)C(C)C(=O)O",  # Ibuprofen
        "common_name": "Ibuprofen",
        "property_being_asked": "Is this molecule likely to be orally bioavailable?",
        "messages": [],
    }
    
    print(f"🔬 Testing with: {test_input['common_name']} ({test_input['smiles']})")
    print(f"❓ Question: {test_input['property_being_asked']}")
    print()
    
    try:
        # Run the workflow
        result = workflow.invoke(test_input)
        
        print("\n" + "="*80)
        print("🎯 CHIEF SCIENTIST WORKFLOW RESULTS")
        print("="*80)
        
        # Display key results
        if "chief_scientist_analysis" in result and result["chief_scientist_analysis"]:
            print(f"\n📊 Chief Scientist Analysis Phases: {len(result['chief_scientist_analysis'])}")
            
            for i, phase in enumerate(result["chief_scientist_analysis"]):
                print(f"\n🔄 Analysis Phase {phase.iteration_id}:")
                print(f"   📋 Agreements: {len(phase.consensus_analysis.all_agree_on)} points")
                print(f"   ❌ Disagreements: {len(phase.consensus_analysis.disagreements)} pairs")
                print(f"   💬 Feedback given to: {len(phase.feedback)} scientists")
                
                # Show some agreements
                if phase.consensus_analysis.all_agree_on:
                    print(f"   ✅ All agree on:")
                    for point in phase.consensus_analysis.all_agree_on[:3]:  # Show first 3
                        print(f"      • {point}")
                
                # Show some disagreements
                if phase.consensus_analysis.disagreements:
                    print(f"   ❌ Disagreements:")
                    for pair, desc in list(phase.consensus_analysis.disagreements.items())[:2]:  # Show first 2
                        print(f"      • {pair}: {desc}")
        
        # Display scientist reports
        if "scientist_report" in result and result["scientist_report"]:
            print(f"\n🔬 Scientist Reports: {len(result['scientist_report'])}")
            for i, report in enumerate(result["scientist_report"]):
                print(f"   Scientist {i+1}: {report.decision}")
        
        # Display structural analysis
        if "struct_profile" in result and result["struct_profile"]:
            struct = result["struct_profile"]
            if hasattr(struct, 'descriptors') and struct.descriptors:
                print(f"\n🧪 Structural Analysis:")
                print(f"   Molecular Weight: {struct.descriptors.exact_molecular_weight}")
                print(f"   LogP: {struct.descriptors.logp_lipophilicity}")
                print(f"   TPSA: {struct.descriptors.topological_polar_surface_area}")
        
        print("\n✅ Chief Scientist workflow completed successfully!")
        return result
        
    except Exception as e:
        print(f"❌ Error in Chief Scientist workflow: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_chief_scientist_direct():
    """Test Chief Scientist directly with mock data."""
    
    print("\n🧪 Testing Chief Scientist Direct Analysis")
    print("=" * 50)
    
    # Create mock scientist reports
    from PlaMol.Agents.Scientist.scientist_schemas import ScientistReport, FactorImpact
    
    # Mock scientist reports with different perspectives
    scientist_1 = ScientistReport(
        scientist_id="scientist_1",
        status="complete",
        decision="High oral bioavailability",
        explanation="The molecule has good LogP and appropriate molecular weight for oral absorption.",
        factor_impacts=[
            FactorImpact(
                factor="LogP",
                value="8.5",
                direction="positive",
                weight=0.4,
                rationale="Good lipophilicity for membrane permeability"
            ),
            FactorImpact(
                factor="Molecular Weight",
                value="206",
                direction="positive", 
                weight=0.3,
                rationale="Within optimal range for oral drugs"
            )
        ]
    )
    
    scientist_2 = ScientistReport(
        scientist_id="scientist_2",
        status="complete",
        decision="Moderate oral bioavailability",
        explanation="While LogP is good, the TPSA might be too high for optimal absorption.",
        factor_impacts=[
            FactorImpact(
                factor="LogP",
                value="3.5",
                direction="positive",
                weight=0.3,
                rationale="Good for permeability"
            ),
            FactorImpact(
                factor="TPSA",
                value="37.3",
                direction="negative",
                weight=0.4,
                rationale="Higher than optimal for oral absorption"
            )
        ]
    )
    
    scientist_3 = ScientistReport(
        scientist_id="scientist_3",
        status="complete",
        decision="Low oral bioavailability",
        explanation="The molecule lacks sufficient hydrogen bond donors and has poor drug-like properties.",
        factor_impacts=[
            FactorImpact(
                factor="HBD",
                value="1",
                direction="negative",
                weight=0.5,
                rationale="Too few hydrogen bond donors"
            ),
            FactorImpact(
                factor="Drug Likeness",
                value="0.3",
                direction="negative",
                weight=0.4,
                rationale="Poor drug likeness score"
            )
        ]
    )
    
    # Create Chief Scientist
    chief_scientist = ChiefScientistAgent()
    
    # Mock structural analysis
    from PlaMol.schemas import StructProfile, DescriptorInfo
    mock_descriptors = DescriptorInfo(
        canonical_smiles="CC(C)CC1=CC=C(C=C1)C(C)C(=O)O",
        total_atom_count=21,
        heavy_atom_count=13,
        heteroatom_count=2,
        formal_charge=0,
        aromatic_atom_count=6,
        aromatic_bond_count=6,
        element_composition={"C": 13, "H": 18, "O": 2},
        exact_molecular_weight=206.28,
        logp_lipophilicity=3.5,
        topological_polar_surface_area=37.3,
        hydrogen_bond_donors=1,
        hydrogen_bond_acceptors=2
    )
    
    mock_struct = StructProfile(
        input_smiles="CC(C)CC1=CC=C(C=C1)C(C)C(=O)O",
        descriptors=mock_descriptors
    )
    
    # Mock knowledge package
    from PlaMol.Agents.Questioner.questioner_schemas import KnowledgePack
    mock_knowledge = KnowledgePack(
        molecule_name="Ibuprofen",
        molecule_smiles="CC(C)CC1=CC=C(C=C1)C(C)C(=O)O",
        original_query="Is this molecule likely to be orally bioavailable?",
        current_information="Ibuprofen is a well-known NSAID with established oral bioavailability.",
        has_enough_info=True,
        knowledge_gaps=[],
        sub_questions=[]
    )
    
    # Test consensus analysis
    try:
        analysis_phase = chief_scientist.analyze_consensus(
            query="Is this molecule likely to be orally bioavailable?",
            molecule_name="Ibuprofen",
            molecule_smiles="CC(C)CC1=CC=C(C=C1)C(C)C(=O)O",
            structural_analysis=mock_struct,
            knowledge_package=mock_knowledge,
            scientist_reports=[scientist_1, scientist_2, scientist_3],
            iteration_id=1
        )
        
        print("✅ Direct Chief Scientist analysis completed!")
        print(f"   📊 Iteration: {analysis_phase.iteration_id}")
        print(f"   🤝 Agreements: {len(analysis_phase.consensus_analysis.all_agree_on)}")
        print(f"   ⚔️ Disagreements: {len(analysis_phase.consensus_analysis.disagreements)}")
        print(f"   💬 Feedback: {len(analysis_phase.feedback)} scientists")
        
        return analysis_phase
        
    except Exception as e:
        print(f"❌ Error in direct Chief Scientist analysis: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    print("🧬 Chief Scientist Agent Test Suite")
    print("=" * 60)
    
    # Test Direct analysis with mock data
    print("\n🧪 Testing Chief Scientist Direct Analysis")
    direct_result = test_chief_scientist_direct()
    
    print("\n" + "="*60)
    print("🎯 Test Complete!")
    print("="*60)
