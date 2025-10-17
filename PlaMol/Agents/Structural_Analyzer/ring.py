"""
Ring Analysis Module

This module provides functions to analyze ring systems in molecules including:
- Total ring count (SSSR as perceived by RDKit)
- Maximum ring size
- Per-ring sizes
- Spiro and bridgehead atom counts
"""

from __future__ import annotations
from typing import Dict, List

from rdkit import Chem
from rdkit.Chem import rdMolDescriptors


# =============================================================================
# RING ANALYSIS
# =============================================================================


def compute_ring_stats(mol: Chem.Mol) -> Dict:
    """
    Compute ring system statistics for a molecule.
    
    Args:
        mol: RDKit molecule object (should be sanitized)
        
    Returns:
        Dictionary with ring statistics matching RingStats schema:
        {
            "ring_count": int,
            "max_ring_size": int,
            "atom_ring_sizes": List[int],
            "num_spiro_atoms": int,
            "num_bridgehead_atoms": int,
        }
        
    Raises:
        ValueError: if molecule is None or invalid
    """
    if mol is None:
        raise ValueError("Molecule cannot be None")
    
    try:
        ri = mol.GetRingInfo()
        atom_rings: List[tuple[int, ...]] = ri.AtomRings()  # SSSR rings as tuples of atom indices

        ring_count = len(atom_rings)
        atom_ring_sizes = [len(r) for r in atom_rings]
        max_ring_size = max(atom_ring_sizes) if atom_ring_sizes else 0

        num_spiro = int(rdMolDescriptors.CalcNumSpiroAtoms(mol))
        num_bridge = int(rdMolDescriptors.CalcNumBridgeheadAtoms(mol))

        return {
            "ring_count": ring_count,
            "max_ring_size": max_ring_size,
            "atom_ring_sizes": atom_ring_sizes,
            "num_spiro_atoms": num_spiro,
            "num_bridgehead_atoms": num_bridge,
        }
    except Exception as e:
        raise ValueError(f"Failed to compute ring statistics: {str(e)}")
