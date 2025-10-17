"""
Fragment Analysis Module

This module provides functions to analyze molecular fragments and scaffolds including:
- Connectivity-based fragment analysis
- Largest fragment identification
- BRICS decomposition for retrosynthetic analysis
- Bemis-Murcko scaffold extraction
- Optional detailed fragment enumeration
"""

from __future__ import annotations
from typing import Dict, List, Optional

from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold
from rdkit.Chem import BRICS

from .rdkit_utils import mol_fragments, largest_fragment, smiles_list_from_mols


# =============================================================================
# CONSTANTS
# =============================================================================

EMPTY_SMILES = ""


# =============================================================================
# FRAGMENT ANALYSIS
# =============================================================================


def compute_fragment_info(
    mol: Chem.Mol,
    return_all_fragment_smiles: bool = False,
) -> Dict:
    """
    Compute fragment analysis information for a molecule.

    Args:
        mol: RDKit molecule object (should be sanitized)
        return_all_fragment_smiles: include canonical SMILES for every fragment

    Returns:
        Dictionary with fragment analysis results matching FragmentInfo schema

    Raises:
        ValueError: if molecule is None or invalid
    """
    if mol is None:
        raise ValueError("Molecule cannot be None")
    
    # Connectivity fragments
    try:
        frags: List[Chem.Mol] = mol_fragments(mol)
        fragment_count = len(frags)
        largest = largest_fragment(mol)
        largest_smiles = Chem.MolToSmiles(largest, canonical=True)
        if not largest_smiles:
            raise ValueError("Failed to generate SMILES for largest fragment")
    except Exception as e:
        raise ValueError(f"Failed to compute basic fragments: {str(e)}")

    # Optional: all fragment SMILES
    all_fragment_smiles: Optional[List[str]] = None
    if return_all_fragment_smiles:
        try:
            # Canonicalize and sort for determinism
            all_fragment_smiles = sorted(smiles_list_from_mols(frags))
        except Exception:
            all_fragment_smiles = None

    # BRICS decomposition (returns a set of SMILES fragments)
    try:
        brics_set = BRICS.BRICSDecompose(mol)
        brics_fragments = sorted(brics_set) if brics_set else []
    except Exception:
        brics_fragments = []

    # Bemis-Murcko scaffold
    try:
        scaffold = MurckoScaffold.GetScaffoldForMol(mol)
        murcko_scaffold_smiles = (
            Chem.MolToSmiles(scaffold, canonical=True) if scaffold is not None else None
        )
        # RDKit may return an empty scaffold for some edge cases
        if murcko_scaffold_smiles == EMPTY_SMILES:
            murcko_scaffold_smiles = None
    except Exception:
        murcko_scaffold_smiles = None

    # Return fragment analysis results
    return {
        "fragment_count": int(fragment_count),
        "largest_fragment_smiles": largest_smiles,
        "all_fragment_smiles": all_fragment_smiles,
        "brics_fragments": brics_fragments,
        "murcko_scaffold_smiles": murcko_scaffold_smiles,
    }
