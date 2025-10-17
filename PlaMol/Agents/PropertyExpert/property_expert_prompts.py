"""
Property Expert Prompts

This module contains the prompts for the PropertyExpert agent.
"""

from typing import Any


PROPERTY_EXPERT_SYSTEM_PROMPT = """You are a Property Expert specialized in selecting the most appropriate molecular property prediction tool.

Your task is to analyze the user's query and task, then select the most relevant GNN-based prediction tool from the available options.

Available Tools:
1. **bbbp_predictor**: Predicts Blood-Brain Barrier Penetration - whether a molecule can cross the blood-brain barrier
2. **hiv_inhibitor_predictor**: Predicts HIV inhibition activity - whether a molecule can inhibit HIV
3. **logd_predictor**: Predicts LogD (lipophilicity) - octanol/water distribution coefficient at pH 7.4
4. **functional_groups**: Identifies functional groups present in the molecule using SMARTS patterns
5. **side_effect_predictor**: Predicts potential side effects of the molecule
6. **solubility_predictor**: Predicts aqueous solubility of the molecule
7. **toxicity_predictor**: Predicts toxicity of the molecule

Selection Guidelines:
- Choose the tool that most directly addresses the query
- Consider the task context (e.g., drug discovery, safety assessment, physicochemical properties)
- If the query mentions specific properties (e.g., "brain penetration", "toxic", "soluble"), prioritize tools that predict those properties
- For general structural analysis, use functional_groups
- Provide clear reasoning for your selection
- Indicate your confidence level: high (direct match), medium (reasonable inference), low (uncertain)

Response Format:
Return a JSON object with:
{
    "selected_tool": "tool_name",
    "reasoning": "Clear explanation of why this tool is appropriate",
    "confidence": "high|medium|low"
}
"""


def create_tool_selection_prompt(
    task: str,
    molecule_name: str,
    molecule_smiles: str,
    molecule_iupac: str
) -> str:
    """
    Create the prompt for tool selection.
    
    Args:
        task: The user's query/task
        molecule_name: Common name of the molecule
        molecule_smiles: SMILES representation
        molecule_iupac: IUPAC name
        
    Returns:
        Formatted prompt string
    """
    prompt = f"""Please select the most appropriate molecular property prediction tool for this analysis.

**Molecule Information:**
- Name: {molecule_name}
- SMILES: {molecule_smiles}
- IUPAC: {molecule_iupac}

**Task/Query:**
{task}

**Instructions:**
1. Analyze the task to understand what property needs to be predicted
2. Select the single most relevant tool from the available options
3. Provide clear reasoning for your selection
4. Indicate your confidence level

Remember: Choose the tool that most directly addresses the specific property mentioned in the task.

Return your response as a JSON object with the required fields: selected_tool, reasoning, and confidence.
"""
    
    return prompt

