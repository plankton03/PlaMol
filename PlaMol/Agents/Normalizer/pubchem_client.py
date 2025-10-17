"""
PubChem Client Module

This module provides a client for interacting with the PubChem API.
It handles all external API calls for molecule information retrieval.

Key Features:
    - Fetch IUPAC names from PubChem
    - Fetch trivial/common names from synonyms
    - Convert molecule names to SMILES

Author: PlaMol Team
"""

from typing import Optional
import requests
from ...utils.logger import get_logger


class PubChemClient:
    """
    Client for interacting with PubChem API.
    
    Handles all external API calls to PubChem for molecule information retrieval.
    """
    
    def __init__(self, timeout: int = 10):
        """
        Initialize the PubChem client.
        
        Args:
            timeout: Request timeout in seconds
        """
        self.timeout = timeout
        self.logger = get_logger("normalizer")
    
    def get_trivial_name(self, inchikey: str) -> Optional[str]:
        """
        Fetch trivial/common name from PubChem synonyms using InChI Key.
        
        Gets the first synonym from PubChem, which is typically the most
        common or trivial name for the molecule.
        
        Args:
            inchikey: InChI Key identifier
            
        Returns:
            First synonym (trivial name) or None if not found
        """
        url = (
            f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/"
            f"inchikey/{inchikey}/synonyms/TXT"
        )
        
        try:
            response = requests.get(url, timeout=self.timeout)
            if response.status_code == 200 and response.text.strip():
                # Get first synonym as the trivial/common name
                lines = response.text.splitlines()
                if lines:
                    first_synonym = lines[0].strip()
                    if first_synonym:
                        print(f"Found trivial name: {first_synonym}")
                        return first_synonym
            return None
            
        except Exception as e:
            print(f"⚠️ Error fetching trivial name: {e}")
            return None
    
    def get_iupac_name(self, inchikey: str) -> Optional[str]:
        """
        Fetch IUPAC name from PubChem using InChI Key.
        
        Args:
            inchikey: InChI Key identifier
            
        Returns:
            IUPAC name or None if not found
        """
        url = (
            f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/"
            f"inchikey/{inchikey}/property/IUPACName/TXT"
        )
        
        try:
            response = requests.get(url, timeout=self.timeout)
            if response.status_code == 200:
                return response.text.strip()
            return None
            
        except Exception as e:
            print(f"⚠️ Error fetching IUPAC name: {e}")
            return None
    
    def name_to_smiles(self, common_name: str) -> Optional[str]:
        """
        Convert common molecule name to SMILES using PubChem.
        
        Args:
            common_name: Common name of the molecule
            
        Returns:
            Canonical SMILES string or None if not found
        """
        url = (
            f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/"
            f"name/{common_name}/property/CanonicalSMILES/TXT"
        )
        
        try:
            response = requests.get(url, timeout=self.timeout)
            if response.status_code == 200:
                return response.text.strip()
            return None
            
        except Exception as e:
            print(f"⚠️ Error fetching SMILES: {e}")
            return None

