"""
Solubility Predictor Tool

Simple tool for predicting solubility using the Uni-Mol model.
"""

from typing import Dict, Any, Optional

from PlaMol.config import get_global_config, SolubilityPredictorToolConfig
from PlaMol.utils.logger import get_logger

try:
    from PlaMol.models.ChemMCP.src.chemmcp.tools.solubility_predictor import SolubilityPredictor as _SolubilityPredictorBase
    CHEMMCP_AVAILABLE = True
except ImportError:
    CHEMMCP_AVAILABLE = False
    _SolubilityPredictorBase = None


class SolubilityPredictorTool:
    """Solubility Predictor Tool."""
    
    def __init__(self, scope: Optional[str] = None):
        """
        Initialize the Solubility Predictor Tool.
        
        Args:
            scope: Optional parent scope for hierarchical logging
        """
        self.scope = scope + ".solubility_predictor" if scope else "solubility_predictor"
        self.logger = get_logger()
        self.logger.info("Initializing SolubilityPredictorTool", scope=self.scope)
        
        if not CHEMMCP_AVAILABLE:
            self.logger.error("ChemMCP not available", scope=self.scope)
            raise ImportError("ChemMCP models not available")
        
        try:
            config = get_global_config()
            self.config = config.solubility_predictor or SolubilityPredictorToolConfig()
        except:
            self.config = SolubilityPredictorToolConfig()
        
        self._predictor = None
        if not self.config.lazy_init:
            self._init_predictor()
        
        self.logger.info("SolubilityPredictorTool initialized", scope=self.scope)
    
    def _init_predictor(self) -> None:
        """Initialize the predictor model."""
        if self._predictor is not None:
            return
        
        self.logger.info("Loading solubility model...", scope=self.scope)
        self._predictor = _SolubilityPredictorBase(init=True, interface='code')
        self.logger.info("Model loaded", scope=self.scope)
    
    def predict(self, smiles: str) -> Dict[str, Any]:
        """
        Predict solubility.
        
        Args:
            smiles: SMILES representation
            
        Returns:
            Dictionary with explanation
        """
        self.logger.info(f"Predicting solubility for: {smiles}", scope=self.scope)
        
        if self._predictor is None:
            self._init_predictor()
        
        explanation = self._predictor._run_base(smiles)
        
        self.logger.info("Prediction complete", scope=self.scope)
        
        return {
            'smiles': smiles,
            'explanation': explanation
        }


def predict_solubility(smiles: str, scope: Optional[str] = None) -> Dict[str, Any]:
    """Convenience function for solubility prediction."""
    tool = SolubilityPredictorTool(scope=scope)
    return tool.predict(smiles)


if __name__ == "__main__":
    tool = SolubilityPredictorTool()
    result = tool.predict("CC(C)Cl")
    print(result['explanation'])

