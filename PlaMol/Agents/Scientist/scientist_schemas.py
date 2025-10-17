from typing import List, Optional, Literal, Union
from pydantic import BaseModel, Field

Direction = Literal["positive", "negative", "ambiguous"]

class FactorImpact(BaseModel):
    factor: str
    value: Optional[Union[str, float]] = None        # e.g., "PSA=92 Å²" or 92.0
    direction: Direction               # positive, negative, ambiguous
    weight: float = Field(ge=0, le=1)  # relative importance of the factor
    rationale: str                     # explanation of how and why this factor influenced the decision
    source: str                         # source of the factor 

class ScientistReport(BaseModel):
    scientist_id: str                  # unique identifier for the scientist agent
    status: Literal["complete", "partial", "insufficient_evidence"]
    decision: str                      # short answer (final decision)
    explanation: str                   # long reasoning including rules, assumptions, and synthesis
    factor_impacts: List[FactorImpact] # list of considered factors and their effects
   