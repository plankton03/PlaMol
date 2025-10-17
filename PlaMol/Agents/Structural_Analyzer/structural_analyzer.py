"""
Structural Analyzer Module

Comprehensive molecular structural analysis agent that can work standalone
or integrate with LangGraph workflows.

Features:
    - Molecular descriptor computation
    - Ring system analysis
    - Fragment and scaffold analysis
    - Functional group identification
    - LangGraph integration
"""

from __future__ import annotations
from typing import Dict, Any, Optional

from rdkit import Chem
from langgraph.types import StreamWriter
from langchain_core.messages import SystemMessage

from .structural_analyzer_schemas import (
    StructuralAnalyzerRequest,
    StructProfile,
    StructuralAnalyzerOptions,
    DescriptorInfo,
    RingStats,
    FragmentInfo,
    FunctionalGroups,
)
from ...schemas import GraphState
from ...config import get_agent_config
from ...utils.logger import PlaMolLogger, get_logger
from .rdkit_utils import mol_from_smiles
from .descriptors import compute_descriptors
from .ring import compute_ring_stats
from .fragments import compute_fragment_info
from .rdkit_frag_flags import compute_rdkit_fragment_flags
from .smarts_catalog import (
    compute_smarts_catalog_matches,
    disjointify_smarts_matches,
    SMARTS_PRIORITY_ORDER,
    filter_functional_groups_for_node
)
from ...utils.schema_to_text import print_struct_profile


# =============================================================================
# STRUCTURAL ANALYZER
# =============================================================================

class StructuralAnalyzer:
    """
    Comprehensive molecular structural analysis agent.
    
    Coordinates all structural analysis computations and integrates with
    LangGraph for multi-agent workflows. Can be used standalone or as a graph node.
    
    Usage:
        # Standalone usage
        >>> analyzer = StructuralAnalyzer()
        >>> profile = analyzer.analyze("CCO")
        
        # LangGraph node usage
        >>> workflow.add_node("structural_analyzer", analyzer)
    """

    def __init__(self, stream: bool = False, streaming_handler: Optional[Any] = None, logger: Optional[PlaMolLogger] = None, scope: Optional[str] = None):
        """
        Initialize the structural analyzer with config.
        
        Args:
            stream: Ignored - StructuralAnalyzer doesn't use LLM (kept for API consistency)
            streaming_handler: Ignored - StructuralAnalyzer doesn't use LLM (kept for API consistency)
            logger: Optional PlaMolLogger instance
            scope: Optional scope for logging
        """
        # Set hierarchical scope for consistent logging
        self.scope = scope +".structural_analyzer" if scope is not None else "structural_analyzer"
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        
        # Get agent configuration from config system
        self.config = get_agent_config("structural_analyzer")
        self.logger.info("Initializing StructuralAnalyzer", scope=self.scope)
        
        # Initialize parser
        from .parser import StructuralAnalyzerParser
        self.parser = StructuralAnalyzerParser()
        
        # Create default options from config using parser
        self.default_options = self.parser.create_default_options(self.config)
        
        self.logger.info("StructuralAnalyzer initialized successfully", scope=self.scope)

    # =========================================================================
    # LANGGRAPH INTEGRATION
    # =========================================================================

    def __call__(
        self, 
        state: GraphState, 
        writer: Optional[StreamWriter] = None
    ) -> GraphState:
        """
        Execute structural analysis as a LangGraph node.
        
        Args:
            state: Current graph state containing molecule_ref
            writer: Optional stream writer for real-time updates
            
        Returns:
            Updated graph state with structural analysis results
        """
        molecule_ref = state.get("molecule_ref")
        if not molecule_ref or not molecule_ref.smiles:
            self.logger.warning("No molecule reference or SMILES found in state", scope=self.scope)
            return state
        
        smiles = molecule_ref.smiles
        messages = list(state.get("messages", []))
        
        self.logger.info(f"Starting structural analysis for {molecule_ref.common_name} ({smiles})", scope=self.scope)
        
        try:
            # Run analysis with config options
            struct_profile = self.analyze(smiles, options=self.default_options)
            
            self.logger.info(f"Structural analysis completed for {molecule_ref.common_name}", scope=self.scope)
            
            # Success message
            messages.append(SystemMessage(
                content=f"[{self.scope}] Analyzed SMILES: {smiles}"
            ))

            print_struct_profile(struct_profile)
            
            return {
                **state,
                "messages": messages,
                "struct_profile": struct_profile,
            }
            
        except Exception as e:
            self.logger.error(f"Failed to analyze {smiles}: {str(e)}", scope=self.scope)
            # Error message
            messages.append(SystemMessage(
                content=f"[{self.scope}] Error analyzing {smiles}: {str(e)}"
            ))
            
            return {**state, "messages": messages}

    # =========================================================================
    # PUBLIC API
    # =========================================================================

    def analyze(
        self,
        smiles: str,
        options: Optional[StructuralAnalyzerOptions] = None
    ) -> StructProfile:
        """
        Analyze a molecule from SMILES string.
        
        Convenience method for standalone usage.
        
        Args:
            smiles: SMILES string to analyze
            options: Analysis options (uses defaults if None)
            
        Returns:
            Complete structural profile
            
        Raises:
            ValueError: on invalid SMILES
            
        Example:
            >>> analyzer = StructuralAnalyzer()
            >>> profile = analyzer.analyze("CCO")
            >>> print(profile.descriptors.total_atom_count)  # Example usage
        """
        try:
            req = StructuralAnalyzerRequest(
                smiles=smiles,
                options=(options or self.default_options)
            )
            return self._compute_all(req)
        except Exception as e:
            # Return error profile using parser
            return self.parser.create_error_profile(smiles, str(e))

    # =========================================================================
    # CORE ANALYSIS ENGINE
    # =========================================================================

    def _compute_all(self, req: StructuralAnalyzerRequest) -> StructProfile:
        """
        Compute all requested structural analysis sections.
        
        Args:
            req: Structural analyzer request with SMILES and options
            
        Returns:
            Complete structural profile with all analysis results
            
        Raises:
            ValueError: on invalid SMILES or sanitization failures
        """
        # Validate request using parser
        if not self.parser.validate_request(req):
            raise ValueError("Invalid structural analyzer request")
        
        # Clean and validate SMILES using parser
        cleaned_smiles = self.parser.clean_smiles(req.smiles)
        if not self.parser.validate_smiles(cleaned_smiles):
            raise ValueError(f"Invalid SMILES string: {req.smiles}")
        
        mol = mol_from_smiles(cleaned_smiles, sanitize=True)
        result = StructProfile(input_smiles=req.smiles, warnings=[])

        # Compute each analysis section
        self._compute_descriptors(mol, req.options, result)
        self._compute_ring_stats(mol, req.options, result)
        self._compute_fragments(mol, req.options, result)
        self._compute_functional_groups(mol, req.options, result)

        return result

    def _compute_descriptors(
        self, 
        mol: Chem.Mol, 
        options: StructuralAnalyzerOptions, 
        result: StructProfile
    ) -> None:
        """Compute molecular descriptors."""
        if not options.descriptors:
            return
        
        try:
            d = compute_descriptors(mol)
            result.descriptors = DescriptorInfo(**d)
        except Exception as e:
            result.warnings.append(f"Failed to compute descriptors: {str(e)}")

    def _compute_ring_stats(
        self, 
        mol: Chem.Mol, 
        options: StructuralAnalyzerOptions, 
        result: StructProfile
    ) -> None:
        """Compute ring system statistics."""
        if not options.ring_stats:
            return
        
        try:
            r = compute_ring_stats(mol)
            result.ring_stats = RingStats(**r)
        except Exception as e:
            result.warnings.append(f"Failed to compute ring statistics: {str(e)}")

    def _compute_fragments(
        self, 
        mol: Chem.Mol, 
        options: StructuralAnalyzerOptions, 
        result: StructProfile
    ) -> None:
        """Compute fragment analysis (BRICS, Murcko scaffolds)."""
        if not (options.fragments or options.brics or options.murcko):
            return
        
        try:
            f = compute_fragment_info(
                mol,
                return_all_fragment_smiles=options.return_all_fragment_smiles,
            )
            result.fragments = FragmentInfo(**f)
        except Exception as e:
            result.warnings.append(f"Failed to compute fragment analysis: {str(e)}")

    def _compute_functional_groups(
        self, 
        mol: Chem.Mol, 
        options: StructuralAnalyzerOptions, 
        result: StructProfile
    ) -> None:
        """Compute functional groups (RDKit flags + SMARTS catalog)."""
        if not (options.rdkit_fragment_flags or options.smarts_catalog):
            return
        
        try:
            flags = {}
            smarts = {}

            # RDKit fragment flags
            if options.rdkit_fragment_flags:
                flags = compute_rdkit_fragment_flags(mol)
                if not options.return_zero_rdkit_flags:
                    flags = {k: v for k, v in flags.items() if v > 0}

            # SMARTS catalog matches
            if options.smarts_catalog:
                smarts_raw = compute_smarts_catalog_matches(
                    mol=mol,
                    return_atom_indices=True,
                )
                
                # Apply priority-based overlap resolution
                smarts = disjointify_smarts_matches(smarts_raw, SMARTS_PRIORITY_ORDER)

                # Remove atom indices if not requested
                if not options.smarts_return_atom_indices:
                    for rec in smarts.values():
                        rec.pop("atom_indices", None)

            result.functional_groups = FunctionalGroups(
                rdkit_flags=flags,
                smarts_catalog=smarts,
            )
        except Exception as e:
            result.warnings.append(f"Failed to compute functional groups: {str(e)}")
