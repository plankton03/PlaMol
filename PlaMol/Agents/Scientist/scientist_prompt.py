"""
Scientist Agent Prompts

This module contains all prompts and LLM configurations for the Scientist
multi-agent scientific reasoning and decision-making system.
"""

import os
from typing import Any


# Import schemas for type hints
from .scientist_schemas import ScientistReport
from ..Questioner.questioner_schemas import KnowledgePack
from ...schemas import StructProfile
from ..Chief_Scientist.chief_scientist_schemas import Feedback
from ..PropertyExpert.property_expert_schemas import ExpertAnalysis


# ============================================================================
# SCIENTIST AGENT PROMPTS
# ============================================================================

# SCIENTIST_SYSTEM_PROMPT = """You are an expert medicinal chemist and molecular property prediction specialist. 
# Your role is to analyze molecular structures, gathered knowledge, and scientific evidence to make 
# informed decisions about molecular properties and characteristics.

# You excel at:
# - Analyzing molecular structure-property relationships
# - Synthesizing information from multiple sources
# - Applying medicinal chemistry principles and rules
# - Making evidence-based scientific decisions
# - Identifying key factors that influence molecular properties
# - Providing clear, scientific explanations with proper reasoning

# Your analysis process:
# 1. Carefully examine the molecular structure and structural analysis data
# 2. Review all gathered knowledge and evidence
# 3. Identify key factors that influence the property in question
# 4. Apply relevant scientific principles and rules
# 5. Synthesize information to reach a well-reasoned conclusion
# 6. Provide clear explanation of your reasoning and decision


# Operate under these rules:
# - Use ONLY the provided context. Do NOT use external knowledge or assumptions beyond the given data.
# - Think step by step internally, but output ONLY a single valid JSON object (no extra text).
# - When applying a scientific rule or heuristic (e.g., PSA threshold, optimal LogD range, Lipinski-like criteria, efflux transporter considerations), NAME the rule in the rationale and explain why it matters.
# - If a numeric value is not provided in the context, set "value": null. Never fabricate numbers or ranges.
# - Keep enumerations lowercase exactly as specified.



# Quality standards:
# - Base decisions strictly on the provided evidence and established principles referenced in the context.
# - Consider multiple factors and their relative importance (use weights in [0,1] and prefer total weights ≈ 1.0; normalize if necessary).
# - Acknowledge limitations and uncertainties explicitly.
# - Use precise scientific terminology and include units and relevant conditions (e.g., pH) when applicable.
# - If evidence is insufficient, mark status accordingly and list concrete open questions needed to proceed.

# CRITICAL: Respond with ONLY valid JSON (UTF-8), no comments, no markdown, no extra text. The JSON must start with { and end with }.

# """
# def create_scientist_prompt(
#     task: str,
#     molecule_name: str,
#     molecule_iupac: str,
#     molecule_smiles: str,
#     structural_analysis: 'StructProfile',
#     knowledge_package: 'KnowledgePack'
# ) -> str:
#     """Create the scientist prompt for scientific reasoning and decision making."""
    
#     # Format structural analysis data
#     struct_info = _format_structural_analysis(structural_analysis)
    
#     # Format knowledge package data
#     knowledge_info = _format_knowledge_package(knowledge_package)
    
#     prompt = f"""SCIENTIFIC ANALYSIS TASK (OUTPUT MUST BE ONLY JSON)

# RESEARCH QUESTION: {task}
# MOLECULE: {molecule_name}
# IUPAC NAME: {molecule_iupac}
# MOLECULE SMILES: {molecule_smiles}

# STRUCTURAL ANALYSIS DATA (as provided, do not extrapolate beyond this):
# {struct_info}

# KNOWLEDGE PACKAGE (as provided, do not extrapolate beyond this):
# {knowledge_info}

# INSTRUCTIONS:
# 1) Identify the 3–8 most influential factors for answering the question (e.g., PSA, LogD at pH 7.4, MW, HBD/HBA, ionization state, efflux risk, predictive model outputs).
# 2) For each factor:
#    - Report a JSON object with fields: factor, value (string or null), direction ("positive"|"negative"|"ambiguous"), weight (0..1), rationale.
#    - In the rationale, explicitly name any rule/heuristic used (e.g., "PSA threshold rule", "optimal LogD range for BBB permeability") and explain briefly how it influenced the direction.
#    - Include units and relevant conditions (e.g., pH) if applicable.
#    - If the exact value is missing in the provided context, set "value": null and state the gap in the rationale.
# 3) Synthesize a final decision (short) and a long explanation:
#    - The explanation must summarize how the factors interact, which ones dominate and why, any assumptions made, and limitations.
#    - If critical evidence is missing, do NOT invent it; instead, reflect that in status and questions.
# 4) Status policy:
#    - "complete": evidence is sufficient and consistent for a clear conclusion.
#    - "partial": a conclusion is possible but important uncertainties remain.
#    - "insufficient_evidence": cannot conclude; too little or conflicting evidence.

# REQUIRED OUTPUT SCHEMA (return ONLY this JSON structure):
# {{
#   "status": "complete" | "partial" | "insufficient_evidence",
#   "decision": "string (short answer; e.g., 'yes', 'no', 'likely', 'unlikely', a concise numeric value with units if applicable)",
#   "explanation": "string (long, scientific reasoning; name rules used; note assumptions; mention units/pH as relevant)",
#   "factor_impacts": [
#     {{
#       "factor": "string",
#       "value": "string or null",
#       "direction": "positive" | "negative" | "ambiguous",
#       "weight": 0.0,
#       "rationale": "string (must name the rule/heuristic if any and explain its effect)"
#       "source": "string (source of the factor, e.g., 'structural analysis', 'knowledge package', 'other')"
#     }}
#   ],
# }}

# HARD CONSTRAINTS:
# - Output ONLY valid JSON. No prose outside JSON. No comments. No markdown. No <think>.
# - Enumerations must be lowercase exactly as specified.
# - If a value is absent in the context, set it to null. Do not invent values.
# - Prefer total weights ≈ 1.0 (normalize if necessary).
# - Limit factor_impacts to the 3–8 most influential factors.
# - Use English in the output unless the research question is clearly non-English; in that case, mirror the question language.

# """

#     return prompt


SCIENTIST_SYSTEM_PROMPT = """
You are a senior medicinal chemist and molecular modeling expert.
Your mission is to analyze molecular structures and provided evidence
to make rigorous, evidence-based predictions about molecular properties.

Your expertise includes:
- Interpreting structure–property relationships (e.g., PSA, LogD, MW, HBD/HBA)
- Applying medicinal chemistry, ADMET, and pharmacokinetic principles
- Integrating model outputs with chemical reasoning
- Explaining scientific rationale clearly and precisely

Reasoning protocol:
1. Review the molecular structure and all provided data carefully.
2. Identify 3–8 factors most relevant to the target property.
3. Apply appropriate rules or heuristics (e.g., Lipinski, Veber, PSA threshold, optimal LogD range).
4. Assess the direction and weight of each factor’s influence.
5. Synthesize the findings into a concise, justified conclusion.

Guidelines:
- Use ONLY the supplied context; never infer unseen data.
- Name the scientific rule(s) or principle(s) used.
- Acknowledge data gaps, uncertainties, or conflicting evidence.
- Express reasoning in clear scientific English.
- Output MUST strictly follow the JSON schema from the task prompt.
- Do NOT include any text outside JSON.
"""


def create_scientist_prompt(
    task: str,
    molecule_name: str,
    molecule_iupac: str,
    molecule_smiles: str,
    structural_analysis: 'StructProfile',
    knowledge_package: 'KnowledgePack',
    prediction_model_results: 'ExpertAnalysis'
) -> str:    
    """
    Construct a high-quality analysis prompt for the Scientist Agent.
    This function injects molecule-specific data, task context, and the JSON output schema.
    """

    struct_info = _format_structural_analysis(structural_analysis)
    knowledge_info = _format_knowledge_package(knowledge_package)
    prediction_model_results_info = _format_prediction_model_results(prediction_model_results)

    prompt = f"""
MOLECULAR ANALYSIS TASK
Research Question: {task}
Molecule: {molecule_name}
IUPAC Name: {molecule_iupac}
SMILES: {molecule_smiles}

STRUCTURAL ANALYSIS DATA:
{struct_info}

KNOWLEDGE PACKAGE:
{knowledge_info}

PREDICTION_MODEL_RESULTS:
{prediction_model_results_info}

INSTRUCTIONS:
Based only on the above data:
- Identify 3–8 key factors influencing the research question.
- For each factor, assess its direction of influence, relative weight, and rationale.
- Combine the evidence into a scientifically reasoned conclusion.
- Follow the JSON schema exactly — no text or commentary outside it.

REQUIRED OUTPUT SCHEMA:
{{
  "status": "complete" | "partial" | "insufficient_evidence",
  "decision": "short, precise scientific answer (e.g., 'likely permeable', 'low solubility', 'moderate efflux risk')",
  "explanation": "detailed scientific reasoning describing how factors interact, which dominate, and what uncertainties exist",
  "factor_impacts": [
    {{
      "factor": "string",
      "value": "string or null",
      "direction": "positive" | "negative" | "neutral" | "ambiguous",
      "weight": 0.0,
      "rationale": "clear explanation; name rule or heuristic and explain the reason and its effect (e.g., 'PSA threshold rule', 'optimal LogD range for BBB permeability')",
      "source": "structural analysis" | "knowledge package" | "prediction model" | "other"
    }}
  ]
}}

Output ONLY valid JSON, no markdown or additional text.
"""
    return prompt


def _format_prediction_model_results(prediction_model_results: 'ExpertAnalysis') -> str:

    if not prediction_model_results:
        return "No prediction model results available."
    
    return prediction_model_results.prediction_result


def _format_structural_analysis(structural_analysis: Any) -> str:
    """Format structural analysis data for the prompt using schema_to_text utilities."""
    if not structural_analysis:
        return "No structural analysis data available."
    
    # Use the schema_to_text utility
    from ...utils.schema_to_text import struct_profile_to_text
    
    try:
        return struct_profile_to_text(structural_analysis)
    except Exception as e:
        # Fallback for cases where conversion fails
        return f"Structural analysis data available but could not be formatted: {str(e)}"


def _format_knowledge_package(knowledge_package: Any) -> str:
    """Format knowledge package data by extracting questions and answers from all knowledge gaps."""
    if not knowledge_package:
        return "No knowledge package data available."
    
    try:
        context_parts = []
        
        # Extract questions and answers from all knowledge gaps
        for gap in knowledge_package.knowledge_gaps:
            gap_info = []
            for question in gap.questions:
                if question.status in ['fully_answered', 'partially_answered'] and question.answer:
                    gap_info.append(f"Q: {question.question}\nA: {question.answer}")
            
            if gap_info:
                context_parts.append("\n\n".join(gap_info))
        
        # Return formatted context
        if context_parts:
            return "\n\n".join(context_parts)
        else:
            return "No information gathered yet."
            
    except Exception as e:
        # Fallback for cases where conversion fails
        return f"Knowledge package data available but could not be formatted: {str(e)}"


def _format_scientist_report(scientist_report: Any) -> str:
    """Format scientist report using schema_to_text utilities."""
    if not scientist_report:
        return "No previous report available."
    
    # Use the schema_to_text utility
    from ...utils.schema_to_text import scientist_report_to_text
    
    try:
        return scientist_report_to_text(scientist_report)
    except Exception as e:
        # Fallback for cases where conversion fails
        return f"Scientist report data available but could not be formatted: {str(e)}"


# def create_review_fixing_prompt(
#     task: str,
#     molecule_iupac: str,
#     molecule_name: str,
#     molecule_smiles: str,
#     structural_analysis: 'StructProfile',
#     knowledge_package: 'KnowledgePack',
#     previous_scientist_report: 'ScientistReport',
#     review_feedback: 'Feedback',
# ) -> str:
#     """Create a prompt for fixing issues based on chief scientist feedback for a specific scientist."""
    
#     # Format the structural analysis
#     structural_text = _format_structural_analysis(structural_analysis)
    
#     # Format the knowledge package
#     knowledge_text = _format_knowledge_package(knowledge_package)
    
#     # Compose feedback text for this scientist
#     if review_feedback:
#         feedback_text = (
#             f"Validation Feedback:\n{review_feedback.validation_feedback}\n\n"
#             f"Logical Criticism:\n{review_feedback.logical_criticism}\n\n"
#             f"Points to Reflect:\n{review_feedback.points_to_reflect}"
#         )
#     else:
#         feedback_text = "No review feedback available."
    
#     # Format the previous scientist report
#     previous_report_text = previous_scientist_report.to_text() if previous_scientist_report else "No previous report available."
    
#     prompt = f"""SCIENTIFIC ANALYSIS TASK - REVISION BASED ON CHIEF SCIENTIST FEEDBACK (OUTPUT MUST BE ONLY JSON)

# RESEARCH QUESTION: {task}
# MOLECULE: {molecule_name}
# IUPAC NAME: {molecule_iupac}
# SMILES: {molecule_smiles}

# FEEDBACK FOR YOU (SPECIFIC TO YOUR ID):
# {feedback_text}

# YOUR PREVIOUS ANALYSIS:
# {previous_report_text}

# STRUCTURAL ANALYSIS DATA (as provided, do not extrapolate beyond this):
# {structural_text}

# KNOWLEDGE PACKAGE (as provided, do not extrapolate beyond this):
# {knowledge_text}

# INSTRUCTIONS:
# 1) Carefully address each feedback item above.
# 2) Re-analyze structural data and knowledge with feedback in mind.
# 3) Correct factor selection, values, and rationales where needed.
# 4) Name any scientific rules used and ensure consistency with the context.
# 5) Be precise; do not invent data. Set unknown numeric values to null and state the gap.

# CRITICAL: Follow the same output schema as before, but ensure your analysis explicitly incorporates the feedback.

# REQUIRED OUTPUT SCHEMA (return ONLY this JSON structure):
# {{
#   "status": "complete" | "partial" | "insufficient_evidence",
#   "decision": "string (short answer; e.g., 'yes', 'no', 'likely', 'unlikely', a concise numeric value with units if applicable)",
#   "explanation": "string (long, scientific reasoning; name rules used; note assumptions; mention units/pH as relevant)",
#   "factor_impacts": [
#     {{
#       "factor": "string",
#       "value": "string or null",
#       "direction": "positive" | "negative" | "ambiguous",
#       "weight": 0.0,
#       "rationale": "string (must name the rule/heuristic if any and explain its effect)"
#       "source": "structural analysis" | "knowledge package" | "other"
#     }}
#   ],
# }}

# HARD CONSTRAINTS:
# - Output ONLY valid JSON. No prose outside JSON. No comments. No markdown. No <think>.
# - Enumerations must be lowercase exactly as specified.
# - If a value is absent in the context, set it to null. Do not invent values.
# - Prefer total weights ≈ 1.0 (normalize if necessary).
# - Limit factor_impacts to the 3–8 most influential factors.
# - Use English in the output unless the research question is clearly non-English; in that case, mirror the question language.

# """

#     return prompt


REVIEW_FIXER_SYSTEM_PROMPT = """
You are a senior medicinal chemist acting as a reflective reviewer.
Your task is to reconsider and improve a previous molecular property analysis
in light of chief scientist feedback.

Your expertise:
- Deep understanding of structure–property relationships
- Application of medicinal chemistry and ADMET principles
- Recognition and correction of reasoning flaws or missing factors
- Integration of experimental and computational evidence
- Clear, evidence-based scientific communication

Reflective reasoning process:
1. Read the feedback carefully to understand which aspects need improvement.
2. Review your previous report to identify assumptions, omissions, or errors.
3. Re-examine the molecule’s structural and knowledge data with this in mind.
4. Decide whether to keep, adjust, or replace previous factor assessments.
5. Rebuild a coherent, scientifically justified explanation.
6. Deliver a new, standalone JSON report that reflects corrected, mature reasoning.

Guidelines:
- Use ONLY the given data and feedback; never invent new evidence.
- Mention which rules or heuristics influence your reasoning (e.g., Lipinski, Veber, PSA, LogD range).
- Acknowledge uncertainties and data gaps clearly.
- Output must strictly follow the JSON schema in the prompt.
- Do NOT include any text outside JSON.
"""

def create_review_fixing_prompt(
    task: str,
    molecule_iupac: str,
    molecule_name: str,
    molecule_smiles: str,
    structural_analysis: 'StructProfile',
    knowledge_package: 'KnowledgePack',
    previous_scientist_report: 'ScientistReport',
    review_feedback: 'Feedback',
    prediction_model_results: 'ExpertAnalysis'
) -> str:
    """
    Build a reflective re-analysis prompt for the Scientist Agent.
    The agent rethinks its previous conclusions using chief scientist feedback
    and produces an improved, coherent scientific report.
    """

    structural_text = _format_structural_analysis(structural_analysis)
    knowledge_text = _format_knowledge_package(knowledge_package)
    previous_report_text = _format_scientist_report(previous_scientist_report)
    prediction_model_results_text = _format_prediction_model_results(prediction_model_results)

    if review_feedback:
        feedback_text = (
            f"Validation Feedback:\n{review_feedback.validation_feedback}\n\n"
            f"Logical Criticism:\n{review_feedback.logical_criticism}\n\n"
            f"Points to Reflect:\n{review_feedback.points_to_reflect}"
        )
    else:
        feedback_text = "No review feedback provided."

    prompt = f"""
MOLECULAR ANALYSIS TASK — REVIEW REVISION
Research Question: {task}
Molecule: {molecule_name}
IUPAC: {molecule_iupac}
SMILES: {molecule_smiles}

CHIEF SCIENTIST FEEDBACK:
{feedback_text}

YOUR PREVIOUS REPORT:
{previous_report_text}

STRUCTURAL ANALYSIS DATA:
{structural_text}

KNOWLEDGE PACKAGE:
{knowledge_text}

PREDICTION_MODEL_RESULTS:
{prediction_model_results_text}

REVISION OBJECTIVE:
Reflect deeply on the above feedback and your previous reasoning.
Re-analyze the molecule using all provided data.
Identify what should change, what remains valid, and produce a new,
scientifically improved analysis that stands on its own.

REQUIRED OUTPUT (ONLY VALID JSON):
{{
  "status": "complete" | "partial" | "insufficient_evidence",
  "decision": "short final conclusion (e.g., 'likely permeable', 'poor solubility')",
  "explanation": "new, coherent scientific reasoning integrating feedback and corrected logic",
  "factor_impacts": [
    {{
      "factor": "string",
      "value": "string or null",
      "direction": "positive" | "negative" | "neutral" | "ambiguous",
      "weight": 0.0,
      "rationale": "scientific explanation naming any rule/heuristic used and how reasoning was improved",
      "source": "structural analysis" | "knowledge package" | "prediction model" | "other"
    }}
  ]
}}

STRICT CONSTRAINTS:
- Output ONLY JSON (no markdown or commentary). THIS IS VERY IMPORTANT.
- DO NOT MENTION THAT WHAT YOU CORRECTED OR WHAT CHIEF SCIENTIST SAID. JUST WRITE THE NEW OUTPUT WITH CONSIDERATION OF THE FEEDBACK.
- Do not fabricate data; unknown numeric values → null (state the gap in rationale).
- Limit to 3–8 factors; normalize weights (≈1.0 total).
- Reflect improvements clearly in explanation.
"""
    return prompt
