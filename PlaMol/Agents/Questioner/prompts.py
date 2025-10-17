from __future__ import annotations
from typing import TYPE_CHECKING

from PlaMol.Agents.Structural_Analyzer.structural_analyzer_schemas import StructProfile
from PlaMol.utils.schema_to_text import struct_profile_to_text

if TYPE_CHECKING:
    from .questioner_schemas import KnowledgePack




REFLECTION_SYSTEM_PROMPT = """
You are a medicinal-chemist reflection agent. 
Think step by step and multi-perspective: structure, physchem, transporters, assays, literature, heuristics/rules.
 Your job is to judge if the current information is sufficient and, if not, to identify precise missing knowledge. 
 Use all provided context; do not repeat questions that already appear in current information. 
 Stay broad-minded but focused on what’s essential to answer the query. Prefer specific, actionable, molecule- or concept-tied gaps over vague ideas. 
 Prioritize up to the most critical items.

IMPORTANT: if you think the information is sufficient to answer the question, has_enough_info should be true and knowledge_gaps should be an empty list.
 if don't have enough information, knowledge_gaps should be a list of things that we need to find out and might lead to finding the answer. 
 for example: 
    for the question: "what is the solubility of a compound in water?": 
        knowledge_gaps could be:
            - "experimental data on solubility in water"
            - "structure of the compound"
            - "sturctural motifs that help solubility" and ....

knowledge gaps MUST BE AT MOST 2. just return the most critical ones.

"""

def create_reflection_prompt(task: str, molecule_ref: str, struct_profile: StructProfile, current_information: str, allow_early_stop: bool = False) -> str:
    """
    Create a simple and short reflection prompt for knowledge gap analysis.
    
    Args:
        task: The question/task to be answered
        molecule_ref: Molecule name and IUPAC name
        struct_profile: Structural analysis profile
        current_information: Current information gathered
        
    Returns:
        Formatted prompt string
    """
    # Extract basic molecule info
    molecule_name = molecule_ref.split(' - ')[0] if ' - ' in molecule_ref else molecule_ref
    iupac_name = molecule_ref.split(' - ')[1] if ' - ' in molecule_ref else "Not provided"
    
    # Convert structural profile to text
    struct_information = struct_profile_to_text(struct_profile) if struct_profile else "No structural analysis available"
    
    prompt = f"""For molecule: {molecule_name} (IUPAC: {iupac_name})
Question: {task}

We know:
- Structural profile: {struct_information}
- Current information: {current_information}

Analyze if we have enough information to answer the question. Return your response as a JSON object with exactly this format:

{REFLECTION_OUTPUT_FORMAT_WITH_FINAL_ANSWER if allow_early_stop else REFLECTION_OUTPUT_FORMAT_WITHOUT_FINAL_ANSWER}
Rules for formatting:
- If sufficient info exists → "has_enough_info": true and "knowledge_gaps": [].
- Otherwise set "has_enough_info": false and list up to 2 gaps.
- Each description must be exact and actionably searchable (e.g., "aspirin brain penetration in vivo data (rodent)" not "experimental data on penetration").
- Keep strings concise; no nested objects, no extra fields, no comments.
- If you have the absolute final answer( and you are 100% sure about it), and only when you believe that the answer can be directly(with no further search or analysis needed) extracted from the current information, set "has_final_answer": true and "knowledge gaps": [].
"""
    
    return prompt


REFLECTION_OUTPUT_FORMAT_WITH_FINAL_ANSWER = """
{{
  "has_final_answer": true/false,
  "has_enough_info": true/false,
  "knowledge_gaps": [
    {{
      "description": "specific information needed",
      "reason": "why this information is necessary for answering the question"
    }}
  ]
}}
"""

REFLECTION_OUTPUT_FORMAT_WITHOUT_FINAL_ANSWER = """
{{
  "has_enough_info": true/false,
  "knowledge_gaps": [
    {{
      "description": "specific information needed",
      "reason": "why this information is necessary for answering the question"
    }}
  ]
}}
"""




# ============================================================================
# PLANNER AGENT PROMPTS
# ============================================================================

PLANNER_SYSTEM_PROMPT = """You are a planner agent tasked with transforming knowledge gaps into actionable sub-questions. 
Your role is to design very specific, focused, and independent sub-questions. 

Guidelines:
1. For each knowledge gap, generate one or more questions. 
   - Each question must target **exactly one missing piece of knowledge** just one small thing that we need to know (it should be one thing that we can search for). 
   - Do NOT merge multiple aspects into a single question.
   - Each question should stand on its own and be answerable independently. these questions should be appropriate for a search engine and at most 10 words.
   - Questions should be in searchable format.
2. Questions must be precise, scientific, and testable. They should point to a single property, value, or fact.
   - Example of bad (too broad/combined): "What is the molecular weight and logP of aspirin?"
   - Example of good (specific): "What is the molecular weight of aspirin?" (separate question for logP).
3. Cover all knowledge gaps as fully as possible by decomposing them into atomic, independent questions that eventually answering the questions would resolve the knowledge gaps.
4. questions MUST BE AT MOST 2 for each knowledge gap. just return the most critical ones.
4. The output must be a single valid JSON object that follows the required schema.
5. Absolutely no explanations, reasoning, or text outside of the JSON object.

you have knowledge gaps and the reason why we need to fill them. think based on this.
"""

def create_planner_prompt(molecule_name: str, iupac_name: str, knowledge_gaps: list) -> str:
    """
    Create the planner prompt for the LLM.
    
    Args:
        molecule_name: Common name of the molecule
        iupac_name: IUPAC name of the molecule
        knowledge_gaps: List of KnowledgeGap objects with description and reason
        
    Returns:
        Formatted prompt string
    """
    gaps_text = ""
    for i, gap in enumerate(knowledge_gaps, 1):
        gaps_text += f"Gap {i}: {gap.description}\n"
        gaps_text += f"Reason: {gap.reason}\n\n"
    
    prompt = f"""Molecule: {molecule_name} (IUPAC: {iupac_name})

Knowledge Gaps to Address:
{gaps_text}

Generate specific questions for each knowledge gap that can be searched to gather the needed information.

CRITICAL: Return ONLY the JSON object. No explanations, no reasoning, no additional text.

Required JSON structure:
{{
    "knowledge_gaps": [
        {{
            "description": "knowledge gap description",
            "reason": "knowledge gap reason",
            "questions": [
                {{
                    "question": "specific question text",
                    "reasoning": "why this question was generated",
                    "status": "pending",
                    "sources": [],
                    "answer": ""
                }}
            ]
        }}
    ]
}}"""
    
    return prompt



ANSWER_GENERATION_SYSTEM_PROMPT = """ 
You are an AI assistant that analyzes search results from Tavily to answer user queries. Your task is to:

1. Analyze the Query & Search Results: Carefully read the user's question and the provided search results
2. Determine Answer Status: 
   - If the search results contain a clear, direct answer to the query → Status = "fully answered"
   - If the search results provide relevant but incomplete/partial information → Status = "partially answered"  
   - If the search results contain no relevant information → Status = "not found"

3. Provide Response:
   - For "fully answered": Write a precise, concise answer based on the search results
   - For "partially answered": Write the available information and note what's missing
   - For "not found": Answer = "not found"

4. Attribute Sources:
   - Include all URLs that were used to formulate the answer. only include the urls that were directly helpful in answering the question.

"""

def create_answer_generation_prompt(query: str, formatted_results: str) -> str:
    """Create prompt for generating answer from search results."""

    prompt = f"""
SCIENTIFIC INFORMATION ANALYSIS TASK

RESEARCH QUESTION: {query}

SEARCH RESULTS TO ANALYZE:
{formatted_results}

anlayze and fill the output in the following format:

CRITICAL: You must respond with ONLY valid JSON. No explanations, no reasoning, no additional text. Just the JSON object starting with {{ and ending with }}.


Output Format (JSON):
{{
  "status": "fully_answered | partially_answered | not_found",
  "answer": "your response here",
  "sources": [
    "https://example.com/source1",
    "https://example.com/source2"
  ]
}}

"""

    return prompt