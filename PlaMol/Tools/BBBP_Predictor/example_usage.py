"""
Example Usage of BbbpPredictorTool

Simple examples for the BBBP Predictor Tool.
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from PlaMol.Tools.BBBP_Predictor.bbbp_predictor import BbbpPredictorTool, predict_bbbp
from PlaMol.global_config import initialize_global_config


def basic_example():
    """Basic usage example."""
    print("=" * 60)
    print("BASIC USAGE EXAMPLE")
    print("=" * 60)
    
    initialize_global_config()
    
    # Initialize tool
    tool = BbbpPredictorTool()
    
    # Test with aspirin
    smiles = "CC(=O)OC1=CC=CC=C1C(=O)O"
    result = tool.predict(smiles)
    
    print(f"\nSMILES: {result['smiles']}")
    print(f"\nExplanation:")
    print(result['explanation'])
    print("=" * 60)


def batch_example():
    """Test multiple molecules."""
    print("=" * 60)
    print("BATCH EXAMPLE")
    print("=" * 60)
    
    initialize_global_config()
    
    tool = BbbpPredictorTool()
    
    molecules = {
        "Aspirin": "CC(=O)OC1=CC=CC=C1C(=O)O",
        "Caffeine": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
        "Ibuprofen": "CC(C)CC1=CC=C(C=C1)C(C)C(=O)O"
    }
    
    print()
    for name, smiles in molecules.items():
        result = tool.predict(smiles)
        print(f"\n{name}:")
        print(f"  {result['explanation']}")


def convenience_function_example():
    """Using convenience function."""
    print("=" * 60)
    print("CONVENIENCE FUNCTION")
    print("=" * 60)
    
    initialize_global_config()
    
    result = predict_bbbp("CC(=O)OC1=CC=CC=C1C(=O)O")
    print(f"\nExplanation: {result['explanation']}")


if __name__ == "__main__":
    basic_example()
    # batch_example()
    # convenience_function_example()
    
    print("\n" + "=" * 60)
    print("Examples completed!")
    print("=" * 60)
