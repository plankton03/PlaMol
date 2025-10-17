"""
Functional Groups Identification Tool

Simple tool for identifying functional groups in molecules using RDKit SMARTS patterns.
"""

from typing import Dict, Any, Optional

from PlaMol.config import get_global_config, FunctionalGroupsToolConfig
from PlaMol.utils.logger import get_logger

try:
    from PlaMol.models.ChemMCP.src.chemmcp.tools.functional_groups import FunctionalGroups as _FunctionalGroupsBase
    CHEMMCP_AVAILABLE = True
except ImportError:
    CHEMMCP_AVAILABLE = False
    _FunctionalGroupsBase = None


class FunctionalGroupsTool:
    """Functional Groups Identification Tool."""
    
    def __init__(self, scope: Optional[str] = None):
        """
        Initialize the Functional Groups Tool.
        
        Args:
            scope: Optional parent scope for hierarchical logging
        """
        self.scope = scope + ".functional_groups" if scope else "functional_groups"
        self.logger = get_logger()
        self.logger.info("Initializing FunctionalGroupsTool", scope=self.scope)
        
        if not CHEMMCP_AVAILABLE:
            self.logger.error("ChemMCP not available", scope=self.scope)
            raise ImportError("ChemMCP models not available")
        
        try:
            config = get_global_config()
            self.config = config.functional_groups or FunctionalGroupsToolConfig()
        except:
            self.config = FunctionalGroupsToolConfig()
        
        # Functional groups don't need model loading - uses RDKit
        self._tool = _FunctionalGroupsBase(init=False)
        
        self.logger.info("FunctionalGroupsTool initialized", scope=self.scope)
    
    def identify(self, smiles: str) -> Dict[str, Any]:
        """
        Identify functional groups in a molecule.
        
        Args:
            smiles: SMILES representation
            
        Returns:
            Dictionary with explanation
        """
        self.logger.info(f"Identifying functional groups for: {smiles}", scope=self.scope)
        
        explanation = self._tool._run_base(smiles)
        
        self.logger.info("Identification complete", scope=self.scope)
        
        return {
            'smiles': smiles,
            'explanation': explanation
        }


def identify_functional_groups(smiles: str, scope: Optional[str] = None) -> Dict[str, Any]:
    """Convenience function for functional group identification."""
    tool = FunctionalGroupsTool(scope=scope)
    return tool.identify(smiles)


if __name__ == "__main__":
    tool = FunctionalGroupsTool()
    result = tool.identify("CCO")
    print(result['explanation'])

