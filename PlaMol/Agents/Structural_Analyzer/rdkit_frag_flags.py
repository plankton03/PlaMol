"""
RDKit built-in fragment flags computation module.

This module provides functions to compute RDKit's built-in fragment flags (Chem.Fragments):
- Dynamically discovers and applies all fr_* counters
- Returns counts only (RDKit does not expose match positions for these)
- Handles all available fragment types automatically

Usage:
    from rdkit import Chem
    from .rdkit_frag_flags import compute_rdkit_fragment_flags

    mol = Chem.MolFromSmiles("CC(=O)OC1=CC=CC=C1C(=O)O")
    flags = compute_rdkit_fragment_flags(mol)
"""

from __future__ import annotations
from typing import Dict, Callable
from rdkit import Chem
from rdkit.Chem import Fragments


def _iter_fragment_functions():
    """
    Yield (name, callable) for every Chem.Fragments function starting with 'fr_'.
    
    Returns:
        Generator of (function_name, function_callable) tuples
    """
    for name in dir(Fragments):
        if not name.startswith("fr_"):
            continue
        fn = getattr(Fragments, name, None)
        if callable(fn):
            yield name, fn


def _convert_fragment_name_to_llm_friendly(name: str, fn) -> str:
    """
    Convert RDKit fragment function names to LLM-friendly descriptions using function docstrings.
    
    Args:
        name: RDKit function name (e.g., 'fr_benzene', 'fr_amide')
        fn: RDKit function object to extract docstring from
        
    Returns:
        LLM-friendly description based on function documentation
    """
    # Try to get the function's docstring
    if hasattr(fn, '__doc__') and fn.__doc__:
        docstring = fn.__doc__.strip()
        # Extract the first line or meaningful description
        first_line = docstring.split('\n')[0].strip()
        if first_line and not first_line.startswith('fr_'):
            # Clean up the description for use as a key
            clean_desc = first_line.lower().replace(' ', '_').replace('(', '').replace(')', '')
            # Remove common prefixes and make it more readable
            clean_desc = clean_desc.replace('number_of_', '').replace('count_of_', '').replace('num_', '')
            # Add "number_of_" prefix for better LLM understanding
            return f"number_of_{clean_desc}"
    
    # Fallback: remove 'fr_' prefix and convert to readable format
    clean_name = name[3:] if name.startswith('fr_') else name
    return f"number_of_{clean_name.replace('_', '_')}"


def compute_rdkit_fragment_flags(mol: Chem.Mol) -> Dict[str, int]:
    """
    Apply all RDKit Chem.Fragments fr_* functions to a molecule.
    
    Args:
        mol: RDKit molecule object (should be sanitized)
        
    Returns:
        Dictionary mapping LLM-friendly fragment descriptions to their counts
        
    Raises:
        ValueError: if molecule is None or invalid
    """
    if mol is None:
        raise ValueError("Molecule cannot be None")
    
    results: Dict[str, int] = {}

    for name, fn in _iter_fragment_functions():
        try:
            # Each function returns an int-like count
            count = int(fn(mol))
            # Convert to LLM-friendly key name using function docstring
            llm_friendly_name = _convert_fragment_name_to_llm_friendly(name, fn)
            results[llm_friendly_name] = count
        except Exception:
            # Be robust to any obscure edge cases
            llm_friendly_name = _convert_fragment_name_to_llm_friendly(name, fn)
            results[llm_friendly_name] = 0

    return results