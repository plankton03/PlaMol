"""
Simple example demonstrating PropertyExpert agent usage

This script shows how to use the PropertyExpert agent to automatically
select and run GNN prediction tools.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from PlaMol.Agents.PropertyExpert import PropertyExpertAgent
from PlaMol.Agents.Normalizer.normalizer_schemas import MoleculeRef, Task


def analyze_molecule(query: str, molecule_name: str, smiles: str):
    """
    Analyze a molecule using PropertyExpert.
    
    Args:
        query: The property question to answer
        molecule_name: Common name of the molecule
        smiles: SMILES representation
    """
    print(f"\n{'='*80}")
    print(f"Query: {query}")
    print(f"Molecule: {molecule_name} ({smiles})")
    print(f"{'='*80}\n")
    
    # Create state
    state = {
        "task": Task(
            task_query=query,
            task_type="property_prediction"
        ),
        "molecule_ref": MoleculeRef(
            common_name=molecule_name,
            iupac_name=molecule_name,  # Simplified for example
            smiles=smiles,
            pubchem_cid=0  # Not needed for this example
        ),
        "messages": []
    }
    
    # Initialize agent (reuse across calls for efficiency)
    agent = PropertyExpertAgent()
    
    # Run analysis
    result = agent(state)
    
    # Display results
    expert_analysis = result.get("expert_analysis")
    if expert_analysis:
        print(f"🔧 Tool Selected: {expert_analysis.selected_tool}")
        print(f"💡 Reasoning: {expert_analysis.tool_reasoning}")
        print(f"📊 Confidence: {expert_analysis.confidence}")
        print(f"\n📋 Analysis Result:")
        print("-" * 80)
        print(expert_analysis.prediction_result.get('explanation', 'No explanation available'))
        print("-" * 80)
    else:
        print("❌ Analysis failed")


if __name__ == "__main__":
    print("\n" + "="*80)
    print("PropertyExpert Agent - Example Usage")
    print("="*80)
    
    # Example 1: Blood-brain barrier penetration
    analyze_molecule(
        query="Can this molecule cross the blood-brain barrier?",
        molecule_name="Aspirin",
        smiles="CC(=O)OC1=CC=CC=C1C(=O)O"
    )
    
    # Example 2: Toxicity
    analyze_molecule(
        query="Is this molecule toxic?",
        molecule_name="Caffeine",
        smiles="CN1C=NC2=C1C(=O)N(C(=O)N2C)C"
    )
    
    # Example 3: Solubility
    analyze_molecule(
        query="What is the aqueous solubility of this molecule?",
        molecule_name="Ethanol",
        smiles="CCO"
    )
    
    # Example 4: HIV inhibition
    analyze_molecule(
        query="Can this molecule inhibit HIV?",
        molecule_name="Ritonavir",
        smiles="CC(C)C1=NC(=CS1)CN(C)C(=O)NC(C(C)C)C(=O)NC(CC2=CC=CC=C2)CC(C(CC3=CC=CC=C3)NC(=O)OCC4=CN=CS4)O"
    )
    
    print("\n" + "="*80)
    print("Examples Complete!")
    print("="*80 + "\n")

