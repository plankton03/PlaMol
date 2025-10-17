"""
Descriptor Computation Module

This module provides functions to compute various molecular descriptors including:
- Basic composition (atoms, heavy, hetero, charge)
- Aromaticity summary
- Element histogram
- Physical-chemical properties (formula, exact mass, TPSA, rotatable bonds)
- Drug-likeness descriptors (HBD, HBA, LogP, QED, etc.)
"""

from __future__ import annotations
from collections import Counter
from typing import Dict

from rdkit import Chem
from rdkit.Chem import rdMolDescriptors, Crippen, QED


# =============================================================================
# CONSTANTS
# =============================================================================

HYDROGEN_ATOMIC_NUM = 1
CARBON_ATOMIC_NUM = 6


# =============================================================================
# DESCRIPTOR COMPUTATION
# =============================================================================

def compute_descriptors(mol: Chem.Mol) -> Dict:
    """
    Compute comprehensive molecular descriptors.
    
    Side-effect free; assumes molecule is sanitized.
    
    Args:
        mol: RDKit molecule object (should be sanitized)
        
    Returns:
        Dictionary with descriptor values matching DescriptorInfo schema
        
    Raises:
        ValueError: if molecule is None
    """
    if mol is None:
        raise ValueError("Molecule cannot be None")

    # Molecule with hydrogens for accurate counting
    mol_with_h = Chem.AddHs(mol)
    atom_count = mol_with_h.GetNumAtoms()

    # Basic composition
    heavy_atom_count = sum(
        1 for a in mol.GetAtoms() 
        if a.GetAtomicNum() > HYDROGEN_ATOMIC_NUM
    )
    hetero_atom_count = sum(
        1 for a in mol.GetAtoms() 
        if a.GetAtomicNum() not in (HYDROGEN_ATOMIC_NUM, CARBON_ATOMIC_NUM)
    )
    formal_charge = Chem.GetFormalCharge(mol)

    # Aromaticity
    aromatic_atom_count = sum(1 for a in mol.GetAtoms() if a.GetIsAromatic())
    aromatic_bond_count = sum(1 for b in mol.GetBonds() if b.GetIsAromatic())

    # Element composition histogram
    element_counts = Counter(a.GetSymbol() for a in mol_with_h.GetAtoms())

    # Physical-chemical properties
    molecular_formula = rdMolDescriptors.CalcMolFormula(mol)
    exact_mass = rdMolDescriptors.CalcExactMolWt(mol)
    tpsa = rdMolDescriptors.CalcTPSA(mol)
    rotatable_bonds = rdMolDescriptors.CalcNumRotatableBonds(mol, strict=False)

    # Drug-likeness descriptors (with error handling)
    try:
        hbd = int(rdMolDescriptors.CalcNumHBD(mol))
        hba = int(rdMolDescriptors.CalcNumHBA(mol))
        slogp = float(Crippen.MolLogP(mol))
        molar_refractivity = float(Crippen.MolMR(mol))
        fraction_csp3 = float(rdMolDescriptors.CalcFractionCSP3(mol))
        qed_val = float(QED.qed(mol))
    except Exception:
        hbd = hba = slogp = molar_refractivity = fraction_csp3 = qed_val = None

    return {
        "total_atom_count": int(atom_count),
        "heavy_atom_count": int(heavy_atom_count),
        "heteroatom_count": int(hetero_atom_count),
        "formal_charge": int(formal_charge),
        "aromatic_atom_count": int(aromatic_atom_count),
        "aromatic_bond_count": int(aromatic_bond_count),
        "element_composition": dict(element_counts),
        "molecular_formula": molecular_formula,
        "exact_molecular_weight": float(exact_mass),
        "topological_polar_surface_area": float(tpsa),
        "rotatable_bond_count": int(rotatable_bonds),
        "hydrogen_bond_donors": hbd,
        "hydrogen_bond_acceptors": hba,
        "logp_lipophilicity": slogp,
        "molar_refractivity": molar_refractivity,
        "sp3_carbon_fraction": fraction_csp3,
        "drug_likeness_score": qed_val,
    }
