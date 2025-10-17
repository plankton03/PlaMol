"""
Normalizer Agent Schemas

This module defines Pydantic models for the Normalizer agent's data structures.
These schemas ensure type safety and data validation for molecule references
and task definitions.

Classes:
    MoleculeRef: Complete molecular reference with identifiers
    Task: Task definition for downstream processing
"""

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field


# =============================================================================
# MOLECULE REFERENCE
# =============================================================================

class MoleculeRef(BaseModel):
    """
    Complete molecular reference with multiple identifiers.
    
    This class stores various molecular identifiers obtained from different
    sources (user input, RDKit, PubChem) to provide comprehensive molecule
    information for downstream processing.
    
    Attributes:
        smiles: Original SMILES string from input or conversion
        common_name: Common/trivial name of the molecule
        canonical_smiles: RDKit-generated canonical SMILES representation
        inchi_key: InChI Key identifier (27-character hash)
        iupac_name: IUPAC systematic name from PubChem
        molecular_formula: Molecular formula (e.g., "C2H6O")
    
    Example:
        >>> mol_ref = MoleculeRef(
        ...     smiles="CCO",
        ...     common_name="ethanol",
        ...     canonical_smiles="CCO",
        ...     inchi_key="LFQSCWFLJHTTHZ-UHFFFAOYSA-N",
        ...     iupac_name="ethanol",
        ...     molecular_formula="C2H6O"
        ... )
    """
    
    smiles: str = Field(
        ..., 
        description="SMILES representation of the molecule"
    )
    
    common_name: str = Field(
        default="", 
        description="Common/trivial name of the molecule"
    )
    
    canonical_smiles: str = Field(
        ..., 
        description="RDKit canonical SMILES representation"
    )
    
    inchi_key: Optional[str] = Field(
        default=None, 
        description="InChI Key identifier (27-character hash)"
    )
    
    iupac_name: Optional[str] = Field(
        default=None, 
        description="IUPAC systematic name from PubChem"
    )
    
    molecular_formula: Optional[str] = Field(
        default=None, 
        description="Molecular formula (e.g., 'C2H6O')"
    )


# =============================================================================
# TASK DEFINITION
# =============================================================================

class Task(BaseModel):
    """
    Task definition for downstream molecular property analysis.
    
    This class encapsulates the user's query or request about a molecule,
    formulated as a clear, actionable task query for the analysis pipeline.
    
    Attributes:
        task_query: Clear, specific question or statement about the molecule
    
    Example:
        >>> task = Task(
        ...     task_query="What is the solubility of this molecule in water?"
        ... )
    """
    
    task_query: str = Field(
        ..., 
        description="Clear, specific task query to be performed on the molecule"
    )
