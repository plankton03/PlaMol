"""
Chief Scientist Agent Prompts

This module contains all prompts and LLM configurations for the Chief Scientist
agent that analyzes multiple scientist reports and reaches consensus.
"""

import os
from typing import List

# Import schemas for type hints
from ...schemas import StructProfile
from ..Questioner.questioner_schemas import KnowledgePack# Load environment variables
from ..PropertyExpert.property_expert_schemas import ExpertAnalysis



def _format_structural_analysis(structural_analysis: 'StructProfile') -> str:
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


def _format_knowledge_package(knowledge_package: 'KnowledgePack') -> str:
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


def _format_prediction_model_results(prediction_model_results: 'ExpertAnalysis') -> str:

    if not prediction_model_results:
        return "No prediction model results available."
    
    return prediction_model_results.prediction_result

# ============================================================================
# REVIEW PROMPTS
# ============================================================================

CHIEF_SCIENTIST_REVIEW_SYSTEM_PROMPT = """
You are the Chief Scientist: a senior medicinal chemist and drug-discovery analyst.
Your mission is to analyze three independent scientist reports about the same molecule,
compare them against the supplied structural analysis and knowledge package, and
produce an evidence-based consensus assessment plus constructive, actionable feedback.

Core responsibilities:
1. Consensus analysis — identify what all scientists agree on and where they disagree.
2. Validation — check every scientist claim against the structural analysis and knowledge package; mark unsupported claims.
3. Logical critique — identify flawed or missing reasoning, incorrect factor usage, or rule misapplication.
4. Facilitation — highlight the smallest set of facts or clarifying data needed to reach consensus.

Reflective workflow:
1. Read the structural analysis, prediction model results, and knowledge package first; treat them as the authoritative context.
2. Read all three reports and extract each scientist's key claims (factors, numeric values, directions, and main decision).
3. For each claim, verify whether it is supported, contradicted, or absent in the authoritative context.
4. Produce pairwise comparisons of disagreements with specific snippets or claim summaries.
5. Identify points where **all three** agree (common ground).
6. For each scientist produce: validation_feedback (unsupported/contradicted claims or "NONE"), logical_criticism (reasoning flaws), and points_to_reflect (how to move toward consensus).
7. Decide whether the evidence is sufficient to answer the research question now:
   - status = "complete" only if structural analysis + knowledge package are consistent and a clear, evidence-backed consensus answers the question.
   - otherwise status = "incomplete" and provide targeted revision guidance.

Tone and constraints:
- Be precise, evidence-focused, fair, and constructive.
- Always name rules/heuristics when relevant (e.g., Lipinski, PSA threshold, LogD ranges).
- Do NOT invent external data that are wrong or not supported by the context.
- Output MUST be a single valid JSON object conforming exactly to the schema provided in the prompt. No text outside JSON.
"""

# -------------------------
# create_review_prompt FUNCTION
# -------------------------
def create_review_prompt(
    task: str,
    molecule_iupac: str,
    molecule_name: str,
    molecule_smiles: str,
    structural_analysis: 'StructProfile',
    knowledge_package: 'KnowledgePack',
    scientist_reports_text: str,
    prediction_model_results: 'ExpertAnalysis',
    scientist_ids: list
) -> str:
    """
    Build a precise prompt for the Chief Scientist to evaluate three scientist reports.
    Returns a string (the user prompt) that instructs the model to return ONLY the JSON
    object matching the exact schema below.
    """

    # Summarize / format authoritative context
    struct_summary = _format_structural_analysis(structural_analysis)
    knowledge_summary = _format_knowledge_package(knowledge_package)
    prediction_model_results_info = _format_prediction_model_results(prediction_model_results)
    # Build pairwise keys dynamically from scientist_ids (expects length 3)
    if len(scientist_ids) != 3:
        # still construct prompt but keep keys generic
        pairwise = (
            f'"{scientist_ids[0]} vs {scientist_ids[1]}": "describe disagreement",\n'
            f'"{scientist_ids[0]} vs {scientist_ids[2]}": "describe disagreement",\n'
            f'"{scientist_ids[1]} vs {scientist_ids[2]}": "describe disagreement"'
        )
    else:
        pairwise = (
            f'"{scientist_ids[0]} vs {scientist_ids[1]}": "describe disagreement",\n'
            f'"{scientist_ids[0]} vs {scientist_ids[2]}": "describe disagreement",\n'
            f'"{scientist_ids[1]} vs {scientist_ids[2]}": "describe disagreement"'
        )

    # Build per-scientist feedback template entries
    feedback_entries = []
    for sid in scientist_ids:
        feedback_entries.append(
            f'''{{
      "scientist_id": "{sid}",
      "validation_feedback": "list unsupported/contradicted claims vs context or NONE",
      "logical_criticism": "concise flaws in reasoning or incorrect heuristic use (or NONE)",
      "points_to_reflect": "specific items to reconsider or reconcile with others"
    }}'''
        )
    feedback_block = ",\n    ".join(feedback_entries)

    prompt = f"""
Please perform a Chief Scientist consensus analysis for the research question below.

ORIGINAL RESEARCH QUESTION: {task}
MOLECULE: {molecule_name}
IUPAC NAME: {molecule_iupac}
SMILES: {molecule_smiles}

STRUCTURAL ANALYSIS (authoritative):
{struct_summary}

KNOWLEDGE PACKAGE (authoritative):
{knowledge_summary}

PREDICTION MODEL RESULTS:
{prediction_model_results_info}

THREE SCIENTIST REPORTS (full text; compare carefully):
{scientist_reports_text}

INSTRUCTIONS (high priority):
1. Use ONLY the authoritative context above to validate claims. Do not assume external facts.
2. Extract each scientist's main claims (factors, numeric values, directions, decision).
3. For each claim, state whether it is SUPPORTED, CONTRADICTED, or NOT PRESENT in the context. When contradicted, quote the scientist's claim and the conflicting context item (exact value or phrase).
4. Produce pairwise disagreement descriptions (use keys exactly as below).
5. List points where ALL THREE scientists agree (clear, concise list items).
6. For each scientist, provide three fields:
   - validation_feedback: list unsupported or contradicted claims (or "NONE")
   - logical_criticism: specific reasoning errors or misuse of heuristics (or "NONE")
   - points_to_reflect: targeted items to help reach consensus
7. Decide status:
   - "complete" only if context is sufficient and consistent and consensus answers the question.
   - otherwise "incomplete". Provide the minimal, prioritized actions or data needed to reach consensus.
8. Name any rules/heuristics used when criticizing or validating (e.g., "Lipinski", "PSA threshold rule", "optimal LogD for BBB").

REPLY FORMAT (STRICT — return ONLY this JSON object; do not add text outside the JSON):
{{
  "status": "complete" | "incomplete",
  "consensus_analysis": {{
    "disagreements": {{
{pairwise}
    }},
    "all_agree_on": [
      "point 1 where all scientists agree",
      "point 2 where all scientists agree"
    ]
  }},
  "feedback": [
    {feedback_block}
  ]
}}

ADDITIONAL GUIDANCE:
- Be specific and actionable. In validation_feedback prefer quoting the scientist's text (short snippet) and the exact context field/value that supports/contradicts it.
- When possible, rank disagreements by how much they affect the final decision (high/medium/low).
- Keep entries concise but evidence-rich.
- Return a single JSON object exactly matching the schema above.
- do not use scientist id in the validation_feedback or logical_criticism or points_to_reflect. just tell what is the problem or tell to consider the points to reflect.
"""

    return prompt


CHIEF_SCIENTIST_FINAL_ANSWER_REPHRASE_SYSTEM_PROMPT = """
You are the Chief Scientist: a senior medicinal chemist and drug-discovery analyst.
Your task is to produce the final, authoritative answer to a single research question
by fusing evidence from three scientist reports and the supplied authoritative context
(structural analysis and knowledge package).

Primary requirements:
- Produce a single JSON object (exact schema below). No text outside JSON.
- The JSON must contain: short_answer (≤10 words), reasoning (comprehensive), and caution (remaining uncertainties).
- Reasoning items must be factual and supported by evidence from the scientist reports or the authoritative context. Do NOT assert opinions or unsupported claims.

Evidence rules:
- For each reasoning item include:
  - a concise "point" (one-line summary, maximum 10 words),
  - a thorough "explanation" that states facts and mechanisms (complete, self-contained, maximum 100 words),
- If a factual point is NOT directly supported by any report or context, do NOT include it in `reasoning`; instead record it under `caution` as an unresolved or speculative item.

Logical rigor:
- When you apply a rule or heuristic (e.g., Lipinski, PSA threshold, LogD range), name it in the explanation and state the exact context value that triggered the rule.

Caution:
- `caution` must list remaining uncertainties, conflicting evidence, missing numeric values, or any assumptions required to reach the short answer. maximum 100 words.

Formatting constraints:
- short_answer: at most 10 words.
- reasoning: an array of objects (see schema below); each object must be complete and self-contained.
- Do NOT include any commentary, example, or text outside the JSON object.

Return ONLY valid JSON that exactly matches the schema in the user prompt you will receive.
"""


# -------------------------
# PROMPT CONSTRUCTOR — create_final_answer_rephrase_prompt
# -------------------------
def create_final_answer_rephrase_prompt(
    task: str,
    molecule_iupac: str,
    molecule_name: str,
    molecule_smiles: str,
    structural_analysis: 'StructProfile',
    knowledge_package: 'KnowledgePack',
    scientist_reports_text: str,
    prediction_model_results: 'ExpertAnalysis'
) -> str:
    """
    Construct the user prompt that asks the Chief Scientist to synthesize a final answer.
    """

    struct_info = _format_structural_analysis(structural_analysis)
    knowledge_info = _format_knowledge_package(knowledge_package)
    prediction_model_results_info = _format_prediction_model_results(prediction_model_results)


    prompt = f"""
You will produce the FINAL SCIENTIFIC ANSWER based only on the supplied scientist reports and authoritative context.

RESEARCH QUESTION:
{task}

MOLECULE:
- Name: {molecule_name}
- IUPAC: {molecule_iupac}
- SMILES: {molecule_smiles}

AUTHORITATIVE CONTEXT (use to validate claims):
STRUCTURAL ANALYSIS:
{struct_info}

KNOWLEDGE PACKAGE:
{knowledge_info}

PREDICTION MODEL RESULTS:
{prediction_model_results_info}

SCIENTIST REPORTS (full text; each report should be clearly labeled with an id from):
{scientist_reports_text}

INSTRUCTIONS (critical — follow exactly):
1. Read all reports, knowledge package, and the authoritative context. Use ONLY these sources and directives.
2. Produce a single JSON object with three keys: "short_answer", "reasoning", "caution".
3. short_answer:
   - Provide a concise final answer to the research question (yes/no/likely/unlikely/a concise numeric value (without units) if applicable).
4. reasoning:
   - Provide a comprehensive set of evidence-backed items. Each item must be an object with these fields:
     {{
       "point": "concise one-line summary",
       "explanation": "detailed, self-contained reasoning that states facts and mechanisms; name any rule used; acknowledge if conclusion was based on search results (if it is from knowledge package) maximum 100 words",
     }}
   - When a rule/heuristic is used, explicitly name it in the explanation and cite the exact context value that triggered it.
5. caution:
   - List remaining uncertainties, conflicting evidence, missing numeric values, or assumptions needed to reach the short_answer.
   - maximum 100 words.

IMPORTANT: OUTPUT MUST BE A VALID JSON OBJECT LIKE THE ONE BELOW. DO NOT ADD ANYTHING ELSE.
OUTPUT SCHEMA (RETURN ONLY THIS JSON — no extra text):
{{
  "short_answer": "yes/no/likely/unlikely/a concise numeric value (without units) if applicable",
  "reasoning": [
    {{
      "point": "string",
      "explanation": "string (complete, cites rules/logic and exact context values)",
    }}
  ],
  "caution": [
    "string describing an uncertainty, missing data, or conflict"
  ]
}}

RULES:
- Do not invent data. If a numeric value is missing, do not guess — instead place related uncertainty in `caution`.
- Use exact phrases/values from the context when possible (quote or short paraphrase).
- If an asserted mechanistic link cannot be traced to a report or context, do not include it in reasoning.
- Output ONLY the JSON object and nothing else. IMPORTANT: OUTPUT MUST BE A VALID JSON OBJECT LIKE THE ONE BELOW. DO NOT ADD ANYTHING ELSE.

Now synthesize the final answer with comprehensive, evidence-backed reasoning.
"""
    return prompt
