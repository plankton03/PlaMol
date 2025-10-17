"""
BBBP (Blood-Brain Barrier Penetration) Predictor Tool

Simple tool for predicting whether a molecule can cross the blood-brain barrier
using the Uni-Mol model.

Refactored to use PlaMol conventions:
- Configuration system integration
- Proper logging with scopes
- Structured output
"""

from typing import Dict, Any, Optional

# PlaMol imports
from PlaMol.config import get_bbbp_predictor_config, BbbpPredictorToolConfig
from PlaMol.utils.logger import get_logger

# ChemMCP imports
try:
    from PlaMol.models.ChemMCP.src.chemmcp.tools.bbbp_predictor import BbbpPredictor as _BbbpPredictorBase
    CHEMMCP_AVAILABLE = True
except ImportError:
    CHEMMCP_AVAILABLE = False
    _BbbpPredictorBase = None


class BbbpPredictorTool:
    """
    BBBP Predictor Tool for blood-brain barrier penetration prediction.
    
    Uses the Uni-Mol model to predict BBB penetration from SMILES.
    """
    
    def __init__(self, scope: Optional[str] = None):
        """
        Initialize the BBBP Predictor Tool.
        
        Args:
            scope: Optional parent scope for hierarchical logging
        """
        # Set scope for logging
        self.scope = scope + ".bbbp_predictor" if scope else "bbbp_predictor"
        
        # Initialize logger
        self.logger = get_logger()
        self.logger.info("Initializing BbbpPredictorTool", scope=self.scope)
        
        # Check if ChemMCP is available
        if not CHEMMCP_AVAILABLE:
            self.logger.error(
                "ChemMCP not available. Cannot initialize BBBP predictor.",
                scope=self.scope
            )
            raise ImportError("ChemMCP models not available")
        
        # Get configuration
        try:
            self.config = get_bbbp_predictor_config()
        except Exception as e:
            self.logger.warning(
                f"Failed to load config, using defaults: {e}",
                scope=self.scope
            )
            self.config = BbbpPredictorToolConfig()
        
        # Initialize predictor (lazy loading)
        self._predictor = None
        if not self.config.lazy_init:
            self._init_predictor()
        
        self.logger.info("BbbpPredictorTool initialized", scope=self.scope)
    
    def _init_predictor(self) -> None:
        """Initialize the underlying BBBP predictor model."""
        if self._predictor is not None:
            return
        
        self.logger.info("Loading BBBP model...", scope=self.scope)
        
        try:
            self._predictor = _BbbpPredictorBase(init=True, interface='code')
            self.logger.info("BBBP model loaded", scope=self.scope)
        except Exception as e:
            self.logger.error(f"Failed to load model: {e}", scope=self.scope)
            raise
    
    def predict(self, smiles: str) -> Dict[str, Any]:
        """
        Predict blood-brain barrier penetration.
        
        Args:
            smiles: SMILES representation of the molecule
            
        Returns:
            Dictionary with raw explanation from model
        """
        self.logger.info(f"Predicting BBBP for: {smiles}", scope=self.scope)
        
        try:
            # Initialize predictor if needed
            if self._predictor is None:
                self._init_predictor()
            
            # Get raw explanation from model
            explanation = self._predictor._run_base(smiles)
            
            # Return structured output with raw explanation
            result = {
                'smiles': smiles,
                'explanation': explanation
            }
            
            self.logger.info("Prediction complete", scope=self.scope)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Prediction error: {e}", scope=self.scope)
            raise


# =============================================================================
# CONVENIENCE FUNCTION
# =============================================================================

def predict_bbbp(smiles: str, scope: Optional[str] = None) -> Dict[str, Any]:
    """
    Predict BBBP for a molecule.
    
    Args:
        smiles: SMILES representation
        scope: Optional parent scope
        
    Returns:
        Prediction dictionary
    """
    tool = BbbpPredictorTool(scope=scope)
    return tool.predict(smiles)


# =============================================================================
# MAIN EXECUTION
# =============================================================================

if __name__ == "__main__":
    print("🧪 BBBP Predictor Test")
    print("=" * 60)
    
    tool = BbbpPredictorTool()
    
    # Test aspirin
    result = tool.predict("CC(=O)OC1=CC=CC=C1C(=O)O")
    
    print(f"SMILES: {result['smiles']}")
    print(f"\nExplanation:")
    print(result['explanation'])
    print("=" * 60)
