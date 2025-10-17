"""
Scientist module for PlaMol.

This module contains the scientist agent and scientist node implementations
for molecular property prediction and analysis.
"""

from .scientist_schemas import ScientistReport, FactorImpact

__all__ = [
    "ScientistReport",
    "FactorImpact"
]
