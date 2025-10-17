"""
Test script for Normalizer Agent
"""

import sys
import os
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import requests
sys.path.append("/home/pamuk/Projects/PlaMol_basic")


from ...Agents.Normalizer.normalizer import NormalizerAgent
from ...schemas import GraphState

from ...utils.schema_to_text import print_molecule_ref, print_task
from ...config import initialize_global_config


def test_normalizer_with_smiles():
    """Test normalizer with SMILES input"""
    print("\n" + "="*80)
    print("TEST 1: Normalizer with SMILES input")
    print("="*80)
    
    normalizer = NormalizerAgent()
    
    state = {
        "raw_input": "CCO What is the solubility?",
        "messages": []
    }
    
    result = normalizer(state)

    return result
    

def test_normalizer_with_common_name():
    """Test normalizer with common name input"""
    print("\n" + "="*80)
    print("TEST 2: Normalizer with common name input")
    print("="*80)
    
    normalizer = NormalizerAgent()
    
    state = {
        "raw_input": "molecule ibuprofen can penetrate the BBB?",
        "messages": []
    }
    
    result = normalizer(state)

    return result
    

if __name__ == "__main__":
    initialize_global_config()

    result = test_normalizer_with_smiles()
    print_molecule_ref(result["molecule_ref"])
    print_task(result["task"])

    result = test_normalizer_with_common_name()
    print_molecule_ref(result["molecule_ref"])
    print_task(result["task"])

    
