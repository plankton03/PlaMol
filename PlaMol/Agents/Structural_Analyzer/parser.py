"""
Structural Analyzer Parser Implementation

This module contains parsing and validation logic for the Structural Analyzer,
including data validation, result formatting, and error handling.
"""

from typing import Dict, Any, List, Optional, Union
from rdkit import Chem

from .structural_analyzer_schemas import (
    StructuralAnalyzerRequest,
    StructuralAnalyzerOptions,
    StructProfile,
    DescriptorInfo,
    RingStats,
    FragmentInfo,
    FunctionalGroups
)


class StructuralAnalyzerParser:
    """
    Parser for Structural Analyzer data processing and validation.
    
    Handles validation of SMILES strings, analysis options, and result formatting.
    """
    
    def __init__(self):
        """Initialize the parser."""
        pass
    
    def validate_smiles(self, smiles: str) -> bool:
        """
        Validate SMILES string.
        
        Args:
            smiles: SMILES string to validate
            
        Returns:
            True if valid, False otherwise
        """
        if not smiles or not isinstance(smiles, str):
            return False
        
        try:
            mol = Chem.MolFromSmiles(smiles.strip())
            return mol is not None
        except Exception:
            return False
    
    def clean_smiles(self, smiles: str) -> str:
        """
        Clean and standardize SMILES string.
        
        Args:
            smiles: Raw SMILES string
            
        Returns:
            Cleaned SMILES string
        """
        if not smiles:
            return ""
        
        # Strip whitespace
        cleaned = smiles.strip()
        
        # Remove any non-SMILES characters that might cause issues
        # Keep only valid SMILES characters: letters, numbers, and specific symbols
        import re
        cleaned = re.sub(r'[^A-Za-z0-9@+\-\\/()\[\]=#%.]', '', cleaned)
        
        return cleaned
    
    def validate_options(self, options: StructuralAnalyzerOptions) -> bool:
        """
        Validate structural analyzer options.
        
        Args:
            options: Options to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Check that all boolean fields are actually booleans
            boolean_fields = [
                'descriptors', 'ring_stats', 'fragments', 'brics', 'murcko',
                'rdkit_fragment_flags', 'smarts_catalog', 'smarts_return_atom_indices',
                'return_all_fragment_smiles', 'return_zero_rdkit_flags'
            ]
            
            for field in boolean_fields:
                if not isinstance(getattr(options, field), bool):
                    return False
            
            return True
        except Exception:
            return False
    
    def create_default_options(self, config: Dict[str, Any]) -> StructuralAnalyzerOptions:
        """
        Create default options from configuration.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            StructuralAnalyzerOptions object
        """
        return StructuralAnalyzerOptions(
            descriptors=config.get('descriptors', True),
            ring_stats=config.get('ring_stats', True),
            fragments=config.get('fragments', True),
            brics=config.get('brics', True),
            murcko=config.get('murcko', True),
            rdkit_fragment_flags=config.get('rdkit_fragment_flags', True),
            smarts_catalog=config.get('smarts_catalog', True),
            smarts_return_atom_indices=config.get('smarts_return_atom_indices', True),
            return_all_fragment_smiles=config.get('return_all_fragment_smiles', False),
            return_zero_rdkit_flags=config.get('return_zero_rdkit_flags', False)
        )
    
    def validate_request(self, request: StructuralAnalyzerRequest) -> bool:
        """
        Validate structural analyzer request.
        
        Args:
            request: Request to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Validate SMILES
            if not self.validate_smiles(request.smiles):
                return False
            
            # Validate options
            if not self.validate_options(request.options):
                return False
            
            return True
        except Exception:
            return False
    
    def format_analysis_summary(self, profile: StructProfile) -> str:
        """
        Format structural analysis results for display.
        
        Args:
            profile: Structural profile to format
            
        Returns:
            Formatted summary string
        """
        summary = "STRUCTURAL ANALYSIS SUMMARY\n"
        summary += "=" * 50 + "\n"
        
        # Basic info
        if profile.descriptors:
            summary += f"Total Atoms: {profile.descriptors.total_atom_count}\n"
            if profile.descriptors.exact_molecular_weight:
                summary += f"Molecular Weight: {profile.descriptors.exact_molecular_weight:.2f}\n"
            summary += f"SMILES: {profile.input_smiles}\n"
        
        # Ring statistics
        if profile.ring_stats:
            summary += f"Ring Count: {profile.ring_stats.ring_count}\n"
            summary += f"Max Ring Size: {profile.ring_stats.max_ring_size}\n"
        
        # Fragment info
        if profile.fragments:
            summary += f"Fragment Count: {profile.fragments.fragment_count}\n"
            summary += f"Largest Fragment: {profile.fragments.largest_fragment_smiles}\n"
        
        # Functional groups
        if profile.functional_groups:
            rdkit_count = len(profile.functional_groups.rdkit_flags)
            smarts_count = len(profile.functional_groups.smarts_catalog)
            summary += f"RDKit Flags: {rdkit_count}, SMARTS Groups: {smarts_count}\n"
        
        summary += "=" * 50 + "\n"
        return summary
    
    def extract_key_metrics(self, profile: StructProfile) -> Dict[str, Any]:
        """
        Extract key metrics from structural profile.
        
        Args:
            profile: Structural profile
            
        Returns:
            Dictionary of key metrics
        """
        metrics = {
            'smiles': profile.input_smiles,
            'total_atoms': None,
            'molecular_weight': None,
            'ring_count': None,
            'fragment_count': None,
            'functional_group_count': None
        }
        
        try:
            if profile.descriptors:
                metrics['total_atoms'] = profile.descriptors.total_atom_count
                metrics['molecular_weight'] = profile.descriptors.exact_molecular_weight
            
            if profile.ring_stats:
                metrics['ring_count'] = profile.ring_stats.ring_count
            
            if profile.fragments:
                metrics['fragment_count'] = profile.fragments.fragment_count
            
            if profile.functional_groups:
                rdkit_count = len(profile.functional_groups.rdkit_flags)
                smarts_count = len(profile.functional_groups.smarts_catalog)
                metrics['functional_group_count'] = rdkit_count + smarts_count
        
        except Exception as e:
            # Note: This is a utility function, logging should be handled by the calling agent
            pass  # Caller should handle logging
        
        return metrics
    
    def validate_profile(self, profile: StructProfile) -> bool:
        """
        Validate structural profile completeness.
        
        Args:
            profile: Profile to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Check that SMILES is present
            if not profile.input_smiles:
                return False
            
            # Check that at least one analysis component is present
            has_content = (
                profile.descriptors is not None or
                profile.ring_stats is not None or
                profile.fragments is not None or
                profile.functional_groups is not None
            )
            
            return has_content
        except Exception:
            return False
    
    def create_error_profile(self, smiles: str, error_message: str) -> StructProfile:
        """
        Create error profile for failed analysis.
        
        Args:
            smiles: SMILES string that failed
            error_message: Error message
            
        Returns:
            Error profile with minimal information
        """
        return StructProfile(
            input_smiles=smiles,
            descriptors=None,
            ring_stats=None,
            fragments=None,
            functional_groups=None,
            warnings=[error_message]
        )
    
    def merge_profiles(self, profiles: List[StructProfile]) -> StructProfile:
        """
        Merge multiple structural profiles (useful for batch processing).
        
        Args:
            profiles: List of profiles to merge
            
        Returns:
            Merged profile
        """
        if not profiles:
            return self.create_error_profile("", "No profiles to merge")
        
        # For now, return the first profile
        # In a more complex implementation, this could merge results
        return profiles[0]
    
    def filter_results_by_options(self, profile: StructProfile, options: StructuralAnalyzerOptions) -> StructProfile:
        """
        Filter profile results based on options.
        
        Args:
            profile: Profile to filter
            options: Options to apply
            
        Returns:
            Filtered profile
        """
        filtered_profile = StructProfile(
            input_smiles=profile.input_smiles,
            descriptors=profile.descriptors if options.descriptors else None,
            ring_stats=profile.ring_stats if options.ring_stats else None,
            fragments=profile.fragments if options.fragments else None,
            functional_groups=profile.functional_groups if options.smarts_catalog else None,
            warnings=profile.warnings
        )
        
        return filtered_profile
