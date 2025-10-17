"""
Toxicity Predictor Tool

Simple tool for predicting toxicity using the Uni-Mol model.
"""

from typing import Dict, Any, Optional

from PlaMol.config import get_global_config, ToxicityPredictorToolConfig
from PlaMol.utils.logger import get_logger

try:
    from PlaMol.models.ChemMCP.src.chemmcp.tools.toxicity_predictor import ToxicityPredictor as _ToxicityPredictorBase
    CHEMMCP_AVAILABLE = True
except ImportError:
    CHEMMCP_AVAILABLE = False
    _ToxicityPredictorBase = None


class ToxicityPredictorTool:
    """Toxicity Predictor Tool."""
    
    def __init__(self, scope: Optional[str] = None):
        """
        Initialize the Toxicity Predictor Tool.
        
        Args:
            scope: Optional parent scope for hierarchical logging
        """
        self.scope = scope + ".toxicity_predictor" if scope else "toxicity_predictor"
        self.logger = get_logger()
        self.logger.info("Initializing ToxicityPredictorTool", scope=self.scope)
        
        if not CHEMMCP_AVAILABLE:
            self.logger.error("ChemMCP not available", scope=self.scope)
            raise ImportError("ChemMCP models not available")
        
        try:
            config = get_global_config()
            self.config = config.toxicity_predictor or ToxicityPredictorToolConfig()
        except:
            self.config = ToxicityPredictorToolConfig()
        
        self._predictor = None
        if not self.config.lazy_init:
            self._init_predictor()
        
        self.logger.info("ToxicityPredictorTool initialized", scope=self.scope)
    
    def _init_predictor(self) -> None:
        """Initialize the predictor model."""
        if self._predictor is not None:
            return
        
        self.logger.info("Loading toxicity model...", scope=self.scope)
        self._predictor = _ToxicityPredictorBase(init=True, interface='code')
        self.logger.info("Model loaded", scope=self.scope)
    
    def predict(self, smiles: str) -> Dict[str, Any]:
        """
        Predict toxicity.
        
        Args:
            smiles: SMILES representation
            
        Returns:
            Dictionary with explanation
        """
        self.logger.info(f"Predicting toxicity for: {smiles}", scope=self.scope)
        
        if self._predictor is None:
            self._init_predictor()
        
        explanation = self._predictor._run_base(smiles)
        
        self.logger.info("Prediction complete", scope=self.scope)
        
        return {
            'smiles': smiles,
            'explanation': explanation
        }


def predict_toxicity(smiles: str, scope: Optional[str] = None) -> Dict[str, Any]:
    """Convenience function for toxicity prediction."""
    tool = ToxicityPredictorTool(scope=scope)
    return tool.predict(smiles)


if __name__ == "__main__":
    tool = ToxicityPredictorTool()
    result = tool.predict("COC[C@@H](NC(C)=O)C(=O)NCC1=CC=CC=C1")
    print(result['explanation'])

