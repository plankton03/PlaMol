"""
Test script for PropertyExpert agent

This script demonstrates how to use the PropertyExpert agent to select
and invoke GNN-based prediction tools.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from PlaMol.Agents.PropertyExpert import PropertyExpertAgent
from PlaMol.schemas import GraphState
from PlaMol.Agents.Normalizer.normalizer_schemas import MoleculeRef, Task


def test_bbbp_selection():
    """Test BBBP predictor selection."""
    print("=" * 80)
    print("TEST 1: Blood-Brain Barrier Penetration Query")
    print("=" * 80)
    
    # Create mock state
    state = {
        "raw_input": "Can aspirin cross the blood-brain barrier?",
        "task": Task(
            task_query="Can this molecule cross the blood-brain barrier?",
            task_type="property_prediction"
        ),
        "molecule_ref": MoleculeRef(
            common_name="Aspirin",
            iupac_name="2-acetoxybenzoic acid",
            smiles="CC(=O)OC1=CC=CC=C1C(=O)O",
            pubchem_cid=2244
        ),
        "messages": []
    }
    
    # Initialize agent
    agent = PropertyExpertAgent()
    
    # Run agent
    result = agent(state)
    
    # Print results
    expert_analysis = result.get("expert_analysis")
    if expert_analysis:
        print(f"\n✓ Selected Tool: {expert_analysis.selected_tool}")
        print(f"✓ Confidence: {expert_analysis.confidence}")
        print(f"✓ Reasoning: {expert_analysis.tool_reasoning}")
        print(f"\nPrediction Result:")
        print(expert_analysis.prediction_result.get('explanation', 'No explanation'))
    
    print("\n")


def test_toxicity_selection():
    """Test toxicity predictor selection."""
    print("=" * 80)
    print("TEST 2: Toxicity Query")
    print("=" * 80)
    
    state = {
        "raw_input": "Is caffeine toxic?",
        "task": Task(
            task_query="Is this molecule toxic to humans?",
            task_type="property_prediction"
        ),
        "molecule_ref": MoleculeRef(
            common_name="Caffeine",
            iupac_name="1,3,7-trimethylpurine-2,6-dione",
            smiles="CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
            pubchem_cid=2519
        ),
        "messages": []
    }
    
    agent = PropertyExpertAgent()
    result = agent(state)
    
    expert_analysis = result.get("expert_analysis")
    if expert_analysis:
        print(f"\n✓ Selected Tool: {expert_analysis.selected_tool}")
        print(f"✓ Confidence: {expert_analysis.confidence}")
        print(f"✓ Reasoning: {expert_analysis.tool_reasoning}")
        print(f"\nPrediction Result:")
        print(expert_analysis.prediction_result.get('explanation', 'No explanation'))
    
    print("\n")


def test_solubility_selection():
    """Test solubility predictor selection."""
    print("=" * 80)
    print("TEST 3: Solubility Query")
    print("=" * 80)
    
    state = {
        "raw_input": "How soluble is ethanol in water?",
        "task": Task(
            task_query="What is the aqueous solubility of this molecule?",
            task_type="property_prediction"
        ),
        "molecule_ref": MoleculeRef(
            common_name="Ethanol",
            iupac_name="ethanol",
            smiles="CCO",
            pubchem_cid=702
        ),
        "messages": []
    }
    
    agent = PropertyExpertAgent()
    result = agent(state)
    
    expert_analysis = result.get("expert_analysis")
    if expert_analysis:
        print(f"\n✓ Selected Tool: {expert_analysis.selected_tool}")
        print(f"✓ Confidence: {expert_analysis.confidence}")
        print(f"✓ Reasoning: {expert_analysis.tool_reasoning}")
        print(f"\nPrediction Result:")
        print(expert_analysis.prediction_result.get('explanation', 'No explanation'))
    
    print("\n")


def test_functional_groups_selection():
    """Test functional groups identification."""
    print("=" * 80)
    print("TEST 4: Functional Groups Query")
    print("=" * 80)
    
    state = {
        "raw_input": "What functional groups does aspirin have?",
        "task": Task(
            task_query="Identify the functional groups in this molecule",
            task_type="structural_analysis"
        ),
        "molecule_ref": MoleculeRef(
            common_name="Aspirin",
            iupac_name="2-acetoxybenzoic acid",
            smiles="CC(=O)OC1=CC=CC=C1C(=O)O",
            pubchem_cid=2244
        ),
        "messages": []
    }
    
    agent = PropertyExpertAgent()
    result = agent(state)
    
    expert_analysis = result.get("expert_analysis")
    if expert_analysis:
        print(f"\n✓ Selected Tool: {expert_analysis.selected_tool}")
        print(f"✓ Confidence: {expert_analysis.confidence}")
        print(f"✓ Reasoning: {expert_analysis.tool_reasoning}")
        print(f"\nPrediction Result:")
        print(expert_analysis.prediction_result.get('explanation', 'No explanation'))
    
    print("\n")


if __name__ == "__main__":
    print("\n" + "="*80)
    print("PROPERTY EXPERT AGENT TEST SUITE")
    print("="*80 + "\n")
    
    # Run tests
    try:
        test_bbbp_selection()
    except Exception as e:
        print(f"❌ Test 1 failed: {e}\n")
    
    try:
        test_toxicity_selection()
    except Exception as e:
        print(f"❌ Test 2 failed: {e}\n")
    
    try:
        test_solubility_selection()
    except Exception as e:
        print(f"❌ Test 3 failed: {e}\n")
    
    try:
        test_functional_groups_selection()
    except Exception as e:
        print(f"❌ Test 4 failed: {e}\n")
    
    print("="*80)
    print("TEST SUITE COMPLETE")
    print("="*80)

