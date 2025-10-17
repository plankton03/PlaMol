from __future__ import annotations
from typing import Optional, List, Dict
from pydantic import BaseModel, Field

# ============================================================================
# STRUCTURAL ANALYZER SCHEMAS
# ============================================================================

class StructuralAnalyzerOptions(BaseModel):
    """Configuration options for structural analysis."""
    # Core analysis sections
    descriptors: bool
    ring_stats: bool
    fragments: bool
    brics: bool
    murcko: bool    
    rdkit_fragment_flags: bool
    smarts_catalog: bool

    # Output control options
    smarts_return_atom_indices: bool
    return_all_fragment_smiles: bool
    return_zero_rdkit_flags: bool


class StructuralAnalyzerRequest(BaseModel):
    """Request for structural analysis of a single molecule."""
    smiles: str = Field(..., description="Input SMILES for one molecule.")
    options: StructuralAnalyzerOptions = Field(default_factory=StructuralAnalyzerOptions)


# ============================================================================
# STRUCTURAL ANALYSIS RESULTS
# ============================================================================

class DescriptorInfo(BaseModel):
    """Basic molecular descriptors and composition statistics."""
    
    # Atom counts
    total_atom_count: int
    heavy_atom_count: int
    heteroatom_count: int
    formal_charge: int
    
    # Aromaticity
    aromatic_atom_count: int
    aromatic_bond_count: int
    
    # Element composition
    element_composition: Dict[str, int] = Field(
        default_factory=dict,
        description="Element symbol -> count (e.g., {'C': 9, 'H': 8, 'O': 4})"
    )
    
    # Physical-chemical properties
    exact_molecular_weight: Optional[float] = None
    topological_polar_surface_area: Optional[float] = None
    rotatable_bond_count: Optional[int] = None
    
    # Drug-likeness descriptors
    hydrogen_bond_donors: Optional[int] = None
    hydrogen_bond_acceptors: Optional[int] = None
    logp_lipophilicity: Optional[float] = None
    molar_refractivity: Optional[float] = None
    sp3_carbon_fraction: Optional[float] = None
    drug_likeness_score: Optional[float] = None


class RingStats(BaseModel):
    """Ring system characteristics and statistics."""
    ring_count: int
    max_ring_size: int
    atom_ring_sizes: List[int] = Field(
        default_factory=list,
        description="Sizes (number of atoms) for each ring in the SSSR perceived by RDKit"
    )
    num_spiro_atoms: int
    num_bridgehead_atoms: int


class FragmentInfo(BaseModel):
    """Fragment analysis including BRICS and Murcko scaffolds."""
    fragment_count: int
    largest_fragment_smiles: str
    all_fragment_smiles: Optional[List[str]] = None
    
    # Scaffold information
    brics_fragments: List[str] = Field(default_factory=list)
    murcko_scaffold_smiles: Optional[str] = None


class SMARTSGroupResult(BaseModel):
    """Result for a single SMARTS-defined functional group."""
    smarts: str
    count: int
    atom_indices: Optional[List[List[int]]] = None


class FunctionalGroups(BaseModel):
    """Functional group analysis results."""
    rdkit_flags: Dict[str, int] = Field(
        default_factory=dict,
        description="RDKit Chem.Fragments flags: fr_* -> count"
    )
    smarts_catalog: Dict[str, SMARTSGroupResult] = Field(
        default_factory=dict,
        description="Catalog key -> result (count and optional atom indices)"
    )


class StructProfile(BaseModel):
    """Complete structural analysis output."""
    input_smiles: str
    descriptors: Optional[DescriptorInfo] = None
    ring_stats: Optional[RingStats] = None
    fragments: Optional[FragmentInfo] = None
    functional_groups: Optional[FunctionalGroups] = None
    warnings: List[str] = Field(default_factory=list)
    