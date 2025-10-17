"""
HIV Inhibitor Predictor Tool

Simple tool for predicting HIV inhibition using the Uni-Mol model.
"""

from typing import Dict, Any, Optional

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))


from PlaMol.config import get_global_config, HivInhibitorPredictorToolConfig
from PlaMol.utils.logger import get_logger

try:
    from PlaMol.models.ChemMCP.src.chemmcp.tools.hiv_inhibitor_predictor import HivInhibitorPredictor as _HivPredictorBase
    CHEMMCP_AVAILABLE = True
except ImportError:
    CHEMMCP_AVAILABLE = False
    _HivPredictorBase = None


class HivInhibitorPredictorTool:
    """HIV Inhibitor Predictor Tool."""
    
    def __init__(self, scope: Optional[str] = None):
        """
        Initialize the HIV Inhibitor Predictor Tool.
        
        Args:
            scope: Optional parent scope for hierarchical logging
        """
        self.scope = scope + ".hiv_inhibitor_predictor" if scope else "hiv_inhibitor_predictor"
        self.logger = get_logger()
        self.logger.info("Initializing HivInhibitorPredictorTool", scope=self.scope)
        
        if not CHEMMCP_AVAILABLE:
            self.logger.error("ChemMCP not available", scope=self.scope)
            raise ImportError("ChemMCP models not available")
        
        try:
            config = get_global_config()
            self.config = config.hiv_inhibitor_predictor or HivInhibitorPredictorToolConfig()
        except:
            self.config = HivInhibitorPredictorToolConfig()
        
        self._predictor = None
        if not self.config.lazy_init:
            self._init_predictor()
        
        self.logger.info("HivInhibitorPredictorTool initialized", scope=self.scope)
    
    def _init_predictor(self) -> None:
        """Initialize the predictor model."""
        if self._predictor is not None:
            return
        
        self.logger.info("Loading HIV inhibitor model...", scope=self.scope)
        self._predictor = _HivPredictorBase(init=True, interface='code')
        self.logger.info("Model loaded", scope=self.scope)
    
    def predict(self, smiles: str) -> Dict[str, Any]:
        """
        Predict HIV inhibition.
        
        Args:
            smiles: SMILES representation
            
        Returns:
            Dictionary with explanation
        """
        self.logger.info(f"Predicting HIV inhibition for: {smiles}", scope=self.scope)
        
        if self._predictor is None:
            self._init_predictor()
        
        explanation = self._predictor._run_base(smiles)
        
        self.logger.info("Prediction complete", scope=self.scope)
        
        return {
            'smiles': smiles,
            'explanation': explanation
        }


def predict_hiv_inhibitor(smiles: str, scope: Optional[str] = None) -> Dict[str, Any]:
    """Convenience function for HIV inhibition prediction."""
    tool = HivInhibitorPredictorTool(scope=scope)
    return tool.predict(smiles)


if __name__ == "__main__":
    tool = HivInhibitorPredictorTool()
    result = tool.predict("CCN1CC2(COC)CCC(=O)C34C5CC6C(OC)CC(O)(C5C6O)C(C(OC)C23)C14")
    print(result['explanation'])

