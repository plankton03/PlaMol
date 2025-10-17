"""
Side Effect Predictor Tool

Simple tool for predicting side effects using the Uni-Mol model.
"""

from typing import Dict, Any, Optional

from PlaMol.config import get_global_config, SideEffectPredictorToolConfig
from PlaMol.utils.logger import get_logger

try:
    from PlaMol.models.ChemMCP.src.chemmcp.tools.side_effect_predictor import SideEffectPredictor as _SideEffectPredictorBase
    CHEMMCP_AVAILABLE = True
except ImportError:
    CHEMMCP_AVAILABLE = False
    _SideEffectPredictorBase = None


class SideEffectPredictorTool:
    """Side Effect Predictor Tool."""
    
    def __init__(self, scope: Optional[str] = None):
        """
        Initialize the Side Effect Predictor Tool.
        
        Args:
            scope: Optional parent scope for hierarchical logging
        """
        self.scope = scope + ".side_effect_predictor" if scope else "side_effect_predictor"
        self.logger = get_logger()
        self.logger.info("Initializing SideEffectPredictorTool", scope=self.scope)
        
        if not CHEMMCP_AVAILABLE:
            self.logger.error("ChemMCP not available", scope=self.scope)
            raise ImportError("ChemMCP models not available")
        
        try:
            config = get_global_config()
            self.config = config.side_effect_predictor or SideEffectPredictorToolConfig()
        except:
            self.config = SideEffectPredictorToolConfig()
        
        self._predictor = None
        if not self.config.lazy_init:
            self._init_predictor()
        
        self.logger.info("SideEffectPredictorTool initialized", scope=self.scope)
    
    def _init_predictor(self) -> None:
        """Initialize the predictor model."""
        if self._predictor is not None:
            return
        
        self.logger.info("Loading side effect model...", scope=self.scope)
        self._predictor = _SideEffectPredictorBase(init=True, interface='text')
        self.logger.info("Model loaded", scope=self.scope)
    
    def predict(self, smiles: str) -> Dict[str, Any]:
        """
        Predict side effects.
        
        Args:
            smiles: SMILES representation
            
        Returns:
            Dictionary with explanation
        """
        self.logger.info(f"Predicting side effects for: {smiles}", scope=self.scope)
        
        if self._predictor is None:
            self._init_predictor()
        
        explanation = self._predictor._run_base(smiles)
        
        self.logger.info("Prediction complete", scope=self.scope)
        
        return {
            'smiles': smiles,
            'explanation': explanation
        }


def predict_side_effect(smiles: str, scope: Optional[str] = None) -> Dict[str, Any]:
    """Convenience function for side effect prediction."""
    tool = SideEffectPredictorTool(scope=scope)
    return tool.predict(smiles)


if __name__ == "__main__":
    tool = SideEffectPredictorTool()
    result = tool.predict("CC1=CC(C)=C(NC(=O)CN(CC(=O)O)CC(=O)O)C(C)=C1Br")
    print(result['explanation'])

