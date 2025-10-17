"""
Molecule Validator Module

This module provides validation and enrichment for molecular data.
It handles SMILES validation using RDKit and enrichment with additional
molecular identifiers.

Key Features:
    - Validate SMILES strings using RDKit
    - Generate canonical SMILES and InChI keys
    - Enrich molecules with IUPAC names and formulas
    - Handle common name fallbacks

Author: PlaMol Team
"""

from typing import Optional
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
from .normalizer_schemas import MoleculeRef
from .pubchem_client import PubChemClient
from ...utils.logger import get_logger


class MoleculeValidator:
    """
    Validator for molecular data and SMILES enrichment.
    
    Handles SMILES validation using RDKit and enrichment with additional
    molecular identifiers.
    """
    
    def __init__(self, pubchem_client: PubChemClient):
        """
        Initialize the validator.
        
        Args:
            pubchem_client: PubChem client for fetching additional data
        """
        self.pubchem_client = pubchem_client
        self.logger = get_logger("normalizer")
    
    def validate_and_enrich_smiles(
        self, 
        smiles: str, 
        common_name: str
    ) -> Optional[MoleculeRef]:
        """
        Validate SMILES and enrich with additional molecular identifiers.
        
        Args:
            smiles: SMILES string to validate
            common_name: Common name of the molecule
            
        Returns:
            Enriched MoleculeRef or None if validation fails
        """
        # Validate SMILES with RDKit
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            print(f"❌ Invalid SMILES: {smiles}")
            return None
        
        # Generate enriched identifiers
        canonical_smiles = Chem.MolToSmiles(mol, canonical=True)
        inchi_key = Chem.MolToInchiKey(mol)
        iupac_name = self.pubchem_client.get_iupac_name(inchi_key)
        molecular_formula = rdMolDescriptors.CalcMolFormula(mol)
        
        # If no common name, try to get trivial name from PubChem synonyms
        if common_name == "":
            trivial_name = self.pubchem_client.get_trivial_name(inchi_key)
            common_name = trivial_name if trivial_name else (iupac_name or "")
        
        return MoleculeRef(
            smiles=smiles,
            common_name=common_name,
            canonical_smiles=canonical_smiles,
            inchi_key=inchi_key,
            iupac_name=iupac_name,
            molecular_formula=molecular_formula
        )

