"""
Normalizer Agent Prompts

This module contains all prompt templates used by the Normalizer agent for
molecule extraction and task formulation. Prompts are versioned to enable
easy A/B testing and iteration.

Prompt Structure:
    Each prompt set contains:
    - system: System message defining the agent's role
    - user: User message template with placeholders for dynamic content

Usage:
    prompts = NORMALIZER_PROMPTS["extract_molecule_ref_v1"]
    system_prompt = prompts["system"]
    user_prompt = prompts["user"].format(raw_input="...")
"""

# =============================================================================
# PROMPT TEMPLATES
# =============================================================================

NORMALIZER_PROMPTS = {

    # -------------------------------------------------------------------------
    # Molecule Reference Extraction (v1)
    # -------------------------------------------------------------------------
    "extract_molecule_ref_v1": {
        "system": (
            "You are a molecule identifier that extracts SMILES or common names from input."
        ),
        "user": """I want to know what kind of molecule descriptor is given in the input:

Input: {raw_input}

Instructions:
1. If the input contains a SMILES string (chemical notation like 'CCO', 'c1ccccc1', 'CC(=O)OC1=CC=CC=C1C(=O)O'), 
   set exists_smiles to true and return ONLY the SMILES string.
2. If the input contains a common molecule name (like 'aspirin', 'water', 'ethanol', 'caffeine'), 
   set exists_smiles to false and return ONLY the molecule name.

Example:
- Input: "CCO what is the solubility?" → exists_smiles: true, smiles: "CCO", common_name: ""


CRITICAL: Return your response in JSON format:
{{
    "exists_smiles": true/false,
    "smiles": "the SMILES string if exists_smiles is true, otherwise empty string",
    "common_name": "the common name if exists_smiles is false, otherwise empty string"
}}"""
    },




    # -------------------------------------------------------------------------
    # Task Extraction (v1)
    # -------------------------------------------------------------------------
    "extract_task_v1": {
        "system": (
            "You are a task formulation expert that creates clear task queries."
        ),
        "user": """Given a raw input, create a clear and specific and scitask query.


Raw input: {raw_input}

Instructions:
- Exclude the molecule identifier (SMILES or common name) from the question (specially remove smiles from the question).
- just rephrase the question and do not add any additional text to the question.

Examples:
- "What is the solubility of this molecule in water?"
- "Calculate the pKa value of this compound"

Return your response in JSON format:
{{
    "task_query": "your well-formed task query here"
}}"""
    },
}
