"""
LogD Predictor Tool

Simple tool for predicting octanol/water distribution coefficient (LogD at pH 7.4)
using the Uni-Mol model.
"""

from typing import Dict, Any, Optional


import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from PlaMol.config import get_global_config, LogdPredictorToolConfig
from PlaMol.utils.logger import get_logger



try:
    from PlaMol.models.ChemMCP.src.chemmcp.tools.logd_predictor import LogDPredictor as _LogdPredictorBase
    CHEMMCP_AVAILABLE = True
except ImportError:
    CHEMMCP_AVAILABLE = False
    _LogdPredictorBase = None


class LogdPredictorTool:
    """LogD Predictor Tool."""
    
    def __init__(self, scope: Optional[str] = None):
        """
        Initialize the LogD Predictor Tool.
        
        Args:
            scope: Optional parent scope for hierarchical logging
        """
        self.scope = scope + ".logd_predictor" if scope else "logd_predictor"
        self.logger = get_logger()
        self.logger.info("Initializing LogdPredictorTool", scope=self.scope)
        
        if not CHEMMCP_AVAILABLE:
            self.logger.error("ChemMCP not available", scope=self.scope)
            raise ImportError("ChemMCP models not available")
        
        try:
            config = get_global_config()
            self.config = config.logd_predictor or LogdPredictorToolConfig()
        except:
            self.config = LogdPredictorToolConfig()
        
        self._predictor = None
        if not self.config.lazy_init:
            self._init_predictor()
        
        self.logger.info("LogdPredictorTool initialized", scope=self.scope)
    
    def _init_predictor(self) -> None:
        """Initialize the predictor model."""
        if self._predictor is not None:
            return
        
        self.logger.info("Loading LogD model...", scope=self.scope)
        self._predictor = _LogdPredictorBase(init=True, interface='code')
        self.logger.info("Model loaded", scope=self.scope)
    
    def predict(self, smiles: str) -> Dict[str, Any]:
        """
        Predict LogD at pH 7.4.
        
        Args:
            smiles: SMILES representation
            
        Returns:
            Dictionary with explanation
        """
        self.logger.info(f"Predicting LogD for: {smiles}", scope=self.scope)
        
        if self._predictor is None:
            self._init_predictor()
        
        explanation = self._predictor._run_base(smiles)
        
        self.logger.info("Prediction complete", scope=self.scope)
        
        return {
            'smiles': smiles,
            'explanation': explanation
        }


def predict_logd(smiles: str, scope: Optional[str] = None) -> Dict[str, Any]:
    """Convenience function for LogD prediction."""
    tool = LogdPredictorTool(scope=scope)
    return tool.predict(smiles)


if __name__ == "__main__":
    tool = LogdPredictorTool()
    result = tool.predict("CC12CC3CC(C)(C1)CC(N)(C3)C2")
    print(result['explanation'])

