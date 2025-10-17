"""
RDKit utilities module for molecular processing.

This module provides utility functions for RDKit molecular operations including:
- Safe SMILES loading with strict validation
- Canonical identifier generation
- Fragment analysis helpers
- Small convenience utilities

All functions are side-effect free and raise ValueError on invalid input.
"""

from __future__ import annotations
from typing import List, Optional
from rdkit import Chem

# InChI/Key is optional (RDKit may be built without InChI support)
try:
    from rdkit.Chem import inchi as rdInchi
    _HAS_INCHI = True
except ImportError:
    _HAS_INCHI = False


# =============================================================================
# LOADING & CANONICALIZATION
# =============================================================================

def mol_from_smiles(smiles: str, sanitize: bool = True) -> Chem.Mol:
    """
    Create an RDKit Mol from SMILES string.
    
    Args:
        smiles: SMILES string representation of the molecule
        sanitize: Whether to perform RDKit sanitization
        
    Returns:
        RDKit molecule object
        
    Raises:
        ValueError: for empty/invalid SMILES or sanitization failures
    """
    if not isinstance(smiles, str) or not smiles.strip():
        raise ValueError("SMILES must be a non-empty string.")
    
    mol = Chem.MolFromSmiles(smiles, sanitize=sanitize)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles}")
    
    if sanitize:
        Chem.SanitizeMol(mol)  # ensure consistent state; raises on issues
    
    return mol


def inchi_key(mol: Chem.Mol) -> Optional[str]:
    """
    Generate InChI Key for a molecule.
    
    Args:
        mol: RDKit molecule object
        
    Returns:
        InChI Key string or None if InChI support not available
    """
    if not _HAS_INCHI:
        return None
    
    try:
        return rdInchi.MolToInchiKey(mol)
    except Exception:
        return None


# =============================================================================
# FRAGMENT UTILITIES
# =============================================================================

def mol_fragments(mol: Chem.Mol) -> List[Chem.Mol]:
    """
    Get molecule fragments as sanitized RDKit Mol objects.
    
    Args:
        mol: RDKit molecule object
        
    Returns:
        List of fragment molecules. If single-component, returns [mol].
    """
    frags = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)
    frags = list(frags)
    return frags if frags else [mol]


def largest_fragment(mol: Chem.Mol) -> Chem.Mol:
    """
    Get the fragment with the largest atom count.
    
    Args:
        mol: RDKit molecule object
        
    Returns:
        The largest fragment molecule
    """
    frags = mol_fragments(mol)
    frags.sort(key=lambda m: m.GetNumAtoms(), reverse=True)
    return frags[0]


# =============================================================================
# CONVERSION UTILITIES
# =============================================================================

def smiles_list_from_mols(mols: List[Chem.Mol]) -> List[str]:
    """
    Convert list of molecules to canonical SMILES strings.
    
    Args:
        mols: List of RDKit molecule objects
        
    Returns:
        List of canonical SMILES strings
    """
    return [Chem.MolToSmiles(m, canonical=True) for m in mols]
