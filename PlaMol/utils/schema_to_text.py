"""
Schema to Text Conversion Utilities

This module provides utility functions to convert Pydantic schema objects
into human-readable text format for display and logging purposes.
"""

from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..Agents.Structural_Analyzer.structural_analyzer_schemas import StructProfile
    from ..Agents.Normalizer.normalizer_schemas import MoleculeRef, Task
    from ..Agents.Questioner.questioner_schemas import KnowledgePack, KnowledgeGap, Question
    from ..Agents.Scientist.scientist_schemas import ScientistReport, FactorImpact
    from ..Agents.Chief_Scientist.chief_scientist_schemas import ConsensusAnalysis, Feedback
    from ..Agents.PropertyExpert.property_expert_schemas import ExpertAnalysis
    from ..schemas import FinalAnswer, ReasoningPoint, AnalysisIteration


# =============================================================================
# STRUCT PROFILE CONVERSION
# =============================================================================

def struct_profile_to_text(struct_profile: "StructProfile") -> str:
    """
    Convert StructProfile to human-readable text format.
    
    Args:
        struct_profile: StructProfile object to convert
        
    Returns:
        Formatted text representation of the structural profile
        
    Example:
        >>> from PlaMol.Structural_Analyzer.structural_analyzer import analyze
        >>> profile = analyze("CCO")
        >>> text = struct_profile_to_text(profile)
        >>> print(text)
    """
    text = "STRUCTURAL PROFILE\n"
    text += "=" * 80 + "\n\n"
    text += f"Input SMILES: {struct_profile.input_smiles}\n\n"
    
    # Warnings Section
    if struct_profile.warnings:
        text += "WARNINGS:\n"
        text += "-" * 80 + "\n"
        for i, warning in enumerate(struct_profile.warnings, 1):
            text += f"{i}. {warning}\n"
        text += "\n"
    
    # Molecular Descriptors Section
    if struct_profile.descriptors:
        text += "MOLECULAR DESCRIPTORS:\n"
        text += "-" * 80 + "\n"
        desc = struct_profile.descriptors
        
        # Atom counts
        text += "Atom Counts:\n"
        text += f"  Total Atom Count: {desc.total_atom_count}\n"
        text += f"  Heavy Atom Count: {desc.heavy_atom_count}\n"
        text += f"  Heteroatom Count: {desc.heteroatom_count}\n"
        text += f"  Formal Charge: {desc.formal_charge}\n\n"
        
        # Aromaticity
        text += "Aromaticity:\n"
        text += f"  Aromatic Atom Count: {desc.aromatic_atom_count}\n"
        text += f"  Aromatic Bond Count: {desc.aromatic_bond_count}\n\n"
        
        # Element composition
        text += "Element Composition:\n"
        if desc.element_composition:
            for element, count in sorted(desc.element_composition.items()):
                text += f"  {element}: {count}\n"
        else:
            text += "  N/A\n"
        text += "\n"
        
        # Physical-chemical properties
        text += "Physical-Chemical Properties:\n"
        text += f"  Exact Molecular Weight: {desc.exact_molecular_weight if desc.exact_molecular_weight is not None else 'N/A'}\n"
        text += f"  Topological Polar Surface Area: {desc.topological_polar_surface_area if desc.topological_polar_surface_area is not None else 'N/A'}\n"
        text += f"  Rotatable Bond Count: {desc.rotatable_bond_count if desc.rotatable_bond_count is not None else 'N/A'}\n\n"
        
        # Drug-likeness descriptors
        text += "Drug-Likeness Descriptors:\n"
        text += f"  Hydrogen Bond Donors: {desc.hydrogen_bond_donors if desc.hydrogen_bond_donors is not None else 'N/A'}\n"
        text += f"  Hydrogen Bond Acceptors: {desc.hydrogen_bond_acceptors if desc.hydrogen_bond_acceptors is not None else 'N/A'}\n"
        text += f"  LogP (Lipophilicity): {desc.logp_lipophilicity if desc.logp_lipophilicity is not None else 'N/A'}\n"
        text += f"  Molar Refractivity: {desc.molar_refractivity if desc.molar_refractivity is not None else 'N/A'}\n"
        text += f"  SP3 Carbon Fraction: {desc.sp3_carbon_fraction if desc.sp3_carbon_fraction is not None else 'N/A'}\n"
        text += f"  Drug Likeness Score (QED): {desc.drug_likeness_score if desc.drug_likeness_score is not None else 'N/A'}\n\n"
    
    # Ring Statistics Section
    if struct_profile.ring_stats:
        text += "RING STATISTICS:\n"
        text += "-" * 80 + "\n"
        ring = struct_profile.ring_stats
        text += f"  Ring Count: {ring.ring_count}\n"
        text += f"  Max Ring Size: {ring.max_ring_size}\n"
        text += f"  Atom Ring Sizes: {ring.atom_ring_sizes}\n"
        text += f"  Spiro Atoms: {ring.num_spiro_atoms}\n"
        text += f"  Bridgehead Atoms: {ring.num_bridgehead_atoms}\n\n"
    
    # Fragments Section
    if struct_profile.fragments:
        text += "FRAGMENTS:\n"
        text += "-" * 80 + "\n"
        frag = struct_profile.fragments
        text += f"  Fragment Count: {frag.fragment_count}\n"
        text += f"  Largest Fragment SMILES: {frag.largest_fragment_smiles}\n"
        
        if frag.all_fragment_smiles:
            text += f"\n  All Fragment SMILES:\n"
            for i, frag_smiles in enumerate(frag.all_fragment_smiles, 1):
                text += f"    {i}. {frag_smiles}\n"
        
        if frag.brics_fragments:
            text += f"\n  BRICS Fragments ({len(frag.brics_fragments)} total):\n"
            for i, brics_frag in enumerate(frag.brics_fragments, 1):
                text += f"    {i}. {brics_frag}\n"
        
        if frag.murcko_scaffold_smiles:
            text += f"\n  Murcko Scaffold SMILES: {frag.murcko_scaffold_smiles}\n"
        
        text += "\n"
    
    # Functional Groups Section
    if struct_profile.functional_groups:
        text += "FUNCTIONAL GROUPS:\n"
        text += "-" * 80 + "\n"
        fg = struct_profile.functional_groups
        
        # RDKit fragment flags
        if fg.rdkit_flags:
            rdkit_count = sum(1 for count in fg.rdkit_flags.values() if count > 0)
            text += f"  RDKit Fragment Flags ({rdkit_count} groups detected):\n"
            for flag, count in sorted(fg.rdkit_flags.items()):
                if count > 0:
                    text += f"    {flag}: {count}\n"
            text += "\n"
        
        # SMARTS catalog matches
        if fg.smarts_catalog:
            smarts_count = sum(1 for data in fg.smarts_catalog.values() if (hasattr(data, 'count') and data.count > 0) or (isinstance(data, dict) and data.get('count', 0) > 0))
            text += f"  SMARTS Catalog Matches ({smarts_count} groups detected):\n"
            for group, data in sorted(fg.smarts_catalog.items()):
                if hasattr(data, 'count'):
                    # SMARTSGroupResult object
                    if data.count > 0:
                        text += f"    {group}: {data.count}\n"
                        if hasattr(data, 'smarts') and data.smarts:
                            text += f"      SMARTS: {data.smarts}\n"
                        if hasattr(data, 'atom_indices') and data.atom_indices:
                            text += f"      Atom Indices: {data.atom_indices}\n"
                elif isinstance(data, dict):
                    # Dictionary format
                    count = data.get('count', 0)
                    if count > 0:
                        smarts = data.get('smarts', 'N/A')
                        atom_indices = data.get('atom_indices')
                        text += f"    {group}: {count}\n"
                        text += f"      SMARTS: {smarts}\n"
                        if atom_indices:
                            text += f"      Atom Indices: {atom_indices}\n"
            text += "\n"
    
    text += "=" * 80 + "\n"
    return text


# =============================================================================
# MOLECULE REFERENCE CONVERSION
# =============================================================================

def molecule_ref_to_text(molecule_ref: "MoleculeRef") -> str:
    """
    Convert MoleculeRef to human-readable text format.
    
    Args:
        molecule_ref: MoleculeRef object to convert
        
    Returns:
        Formatted text representation of the molecule reference
        
    Example:
        >>> from PlaMol.Normalizer.normalizer import NormalizerAgent
        >>> normalizer = NormalizerAgent()
        >>> mol_ref = normalizer.extract_molecule_ref("CCO")
        >>> text = molecule_ref_to_text(mol_ref)
        >>> print(text)
    """
    text = "MOLECULE REFERENCE\n"
    text += "=" * 80 + "\n\n"
    
    # Core identifiers
    text += "Core Identifiers:\n"
    text += "-" * 80 + "\n"
    text += f"  SMILES: {molecule_ref.smiles}\n"
    text += f"  Canonical SMILES: {molecule_ref.canonical_smiles}\n"
    text += f"  Common Name: {molecule_ref.common_name or 'N/A'}\n\n"
    
    # Additional identifiers
    text += "Additional Identifiers:\n"
    text += "-" * 80 + "\n"
    text += f"  InChI Key: {molecule_ref.inchi_key or 'N/A'}\n"
    text += f"  IUPAC Name: {molecule_ref.iupac_name or 'N/A'}\n"
    text += f"  Molecular Formula: {molecule_ref.molecular_formula or 'N/A'}\n\n"
    
    text += "=" * 80 + "\n"
    return text


# =============================================================================
# TASK CONVERSION
# =============================================================================

def task_to_text(task: "Task") -> str:
    """
    Convert Task to human-readable text format.
    
    Args:
        task: Task object to convert
        
    Returns:
        Formatted text representation of the task
        
    Example:
        >>> from PlaMol.Normalizer.normalizer_schemas import Task
        >>> task = Task(task_query="What is the solubility of ethanol in water?")
        >>> text = task_to_text(task)
        >>> print(text)
    """
    text = "TASK DEFINITION\n"
    text += "=" * 80 + "\n\n"
    text += f"Task Query:\n"
    text += "-" * 80 + "\n"
    text += f"{task.task_query}\n\n"
    text += "=" * 80 + "\n"
    return text


# =============================================================================
# KNOWLEDGE PACK CONVERSION
# =============================================================================

def knowledge_gap_to_text(knowledge_gap: "KnowledgeGap") -> str:
    """
    Convert KnowledgeGap to human-readable text format.
    
    Args:
        knowledge_gap: KnowledgeGap object to convert
        
    Returns:
        Formatted text representation of the knowledge gap
        
    Example:
        >>> from PlaMol.Questioner.questioner_schemas import KnowledgeGap
        >>> gap = KnowledgeGap(description="solubility data", reason="needed for answer")
        >>> text = knowledge_gap_to_text(gap)
        >>> print(text)
    """
    text = f"Description: {knowledge_gap.description}\n"
    text += f"Reason: {knowledge_gap.reason}\n"
    text += f"Resolved: {knowledge_gap.resolved}\n"
    
    if knowledge_gap.questions:
        text += f"\nQuestions ({len(knowledge_gap.questions)}):\n"
        for i, question in enumerate(knowledge_gap.questions, 1):
            text += f"\n  Question {i}:\n"
            text += f"    Q: {question.question}\n"
            text += f"    Reasoning: {question.reasoning}\n"
            text += f"    Status: {question.status}\n"
            text += f"    Answer: {question.answer}\n"
            if question.sources:
                text += f"    Sources ({len(question.sources)}):\n"
                for j, source in enumerate(question.sources[:3], 1):  # Show first 3 sources
                    text += f"      {j}. {source}\n"
                if len(question.sources) > 3:
                    text += f"      ... and {len(question.sources) - 3} more\n"
    else:
        text += "\nQuestions: None generated yet\n"
    
    return text


def knowledge_pack_to_text(knowledge_pack: "KnowledgePack") -> str:
    """
    Convert KnowledgePack to human-readable text format.
    
    Args:
        knowledge_pack: KnowledgePack object to convert
        
    Returns:
        Formatted text representation of the knowledge pack
        
    Example:
        >>> from PlaMol.Questioner.questioner_schemas import KnowledgePack
        >>> pack = KnowledgePack(has_enough_info=False)
        >>> text = knowledge_pack_to_text(pack)
        >>> print(text)
    """
    text = "KNOWLEDGE PACK\n"
    text += "=" * 80 + "\n\n"
    
    # Completeness status
    text += "Completeness Analysis:\n"
    text += "-" * 80 + "\n"
    text += f"Has enough information: {knowledge_pack.has_enough_info}\n\n"
    
    # Knowledge gaps
    if knowledge_pack.knowledge_gaps:
        text += f"Knowledge Gaps ({len(knowledge_pack.knowledge_gaps)}):\n"
        text += "-" * 80 + "\n"
        for i, gap in enumerate(knowledge_pack.knowledge_gaps, 1):
            text += f"\n{i}. KNOWLEDGE GAP:\n"
            text += "-" * 40 + "\n"
            text += knowledge_gap_to_text(gap)
            text += "\n"
    else:
        text += "Knowledge Gaps: None identified\n"
        text += "-" * 80 + "\n"
        text += "All necessary information is available.\n\n"
    
    text += "=" * 80 + "\n"
    return text


# =============================================================================
# SCIENTIST REPORT CONVERSION
# =============================================================================

def factor_impact_to_text(factor_impact: "FactorImpact") -> str:
    """
    Convert FactorImpact to human-readable text format.
    
    Args:
        factor_impact: FactorImpact object to convert
        
    Returns:
        Formatted text representation of the factor impact
        
    Example:
        >>> from PlaMol.Scientist.scientist_schemas import FactorImpact
        >>> factor = FactorImpact(factor="PSA", value="92", direction="positive", weight=0.8, rationale="PSA < 100", source="structural analysis")
        >>> text = factor_impact_to_text(factor)
        >>> print(text)
    """
    text = f"Factor: {factor_impact.factor}\n"
    text += f"Value: {factor_impact.value if factor_impact.value is not None else 'Not available'}\n"
    text += f"Direction: {factor_impact.direction}\n"
    text += f"Weight: {factor_impact.weight}\n"
    text += f"Rationale: {factor_impact.rationale}\n"
    text += f"Source: {factor_impact.source}\n"
    
    return text


def scientist_report_to_text(scientist_report: "ScientistReport") -> str:
    """
    Convert ScientistReport to human-readable text format.
    
    Args:
        scientist_report: ScientistReport object to convert
        
    Returns:
        Formatted text representation of the scientist report
        
    Example:
        >>> from PlaMol.Scientist.scientist_schemas import ScientistReport
        >>> report = ScientistReport(scientist_id="scientist_1", status="complete", decision="likely", explanation="...", factor_impacts=[])
        >>> text = scientist_report_to_text(report)
        >>> print(text)
    """
    text = "SCIENTIST REPORT\n"
    text += "=" * 80 + "\n\n"
    
    # Scientist ID
    text += f"Scientist ID: {scientist_report.scientist_id}\n\n"
    
    # Status and Decision
    text += "Analysis Status:\n"
    text += "-" * 80 + "\n"
    text += f"Status: {scientist_report.status}\n"
    text += f"Decision: {scientist_report.decision}\n\n"
    
    # Explanation
    text += "Explanation:\n"
    text += "-" * 80 + "\n"
    text += f"{scientist_report.explanation}\n\n"
    
    # Factor Impacts
    if scientist_report.factor_impacts:
        text += f"Factor Impacts ({len(scientist_report.factor_impacts)}):\n"
        text += "-" * 80 + "\n"
        for i, factor in enumerate(scientist_report.factor_impacts, 1):
            text += f"\n{i}. FACTOR IMPACT:\n"
            text += "-" * 40 + "\n"
            text += factor_impact_to_text(factor)
    else:
        text += "Factor Impacts: None identified\n"
        text += "-" * 80 + "\n"
    
    text += "\n" + "=" * 80 + "\n"
    return text


# =============================================================================
# CHIEF SCIENTIST CONSENSUS CONVERSION
# =============================================================================

def consensus_analysis_to_text(consensus_analysis: "ConsensusAnalysis") -> str:
    """
    Convert ConsensusAnalysis to human-readable text format.
    
    Args:
        consensus_analysis: ConsensusAnalysis object to convert
        
    Returns:
        Formatted text representation of the consensus analysis
        
    Example:
        >>> from PlaMol.Agents.Chief_Scientist.chief_scientist_schemas import ConsensusAnalysis
        >>> consensus = ConsensusAnalysis(disagreements={"s1_vs_s2": "..."}, all_agree_on=["..."])
        >>> text = consensus_analysis_to_text(consensus)
        >>> print(text)
    """
    text = "CONSENSUS ANALYSIS\n"
    text += "=" * 80 + "\n\n"
    
    # Agreements
    if consensus_analysis.all_agree_on:
        text += f"Points of Agreement ({len(consensus_analysis.all_agree_on)}):\n"
        text += "-" * 80 + "\n"
        for i, agreement in enumerate(consensus_analysis.all_agree_on, 1):
            text += f"{i}. {agreement}\n"
        text += "\n"
    else:
        text += "Points of Agreement: None identified\n"
        text += "-" * 80 + "\n\n"
    
    # Disagreements
    if consensus_analysis.disagreements:
        text += f"Disagreements ({len(consensus_analysis.disagreements)}):\n"
        text += "-" * 80 + "\n"
        for key, disagreement in consensus_analysis.disagreements.items():
            text += f"\n{key}:\n"
            text += f"  {disagreement}\n"
        text += "\n"
    else:
        text += "Disagreements: None identified\n"
        text += "-" * 80 + "\n\n"
    
    text += "=" * 80 + "\n"
    return text


def feedback_to_text(feedback: "Feedback") -> str:
    """
    Convert Feedback to human-readable text format.
    
    Args:
        feedback: Feedback object to convert
        
    Returns:
        Formatted text representation of the feedback
        
    Example:
        >>> from PlaMol.Agents.Chief_Scientist.chief_scientist_schemas import Feedback
        >>> fb = Feedback(scientist_id="scientist_1", validation_feedback="...", logical_criticism="...", points_to_reflect="...")
        >>> text = feedback_to_text(fb)
        >>> print(text)
    """
    text = f"FEEDBACK FOR: {feedback.scientist_id}\n"
    text += "-" * 80 + "\n\n"
    
    text += "Validation Feedback:\n"
    text += f"{feedback.validation_feedback}\n\n"
    
    text += "Logical Criticism:\n"
    text += f"{feedback.logical_criticism}\n\n"
    
    text += "Points to Reflect:\n"
    text += f"{feedback.points_to_reflect}\n"
    
    return text


def analysis_iteration_to_text(analysis_iteration: "AnalysisIteration", iteration_num: int = None) -> str:
    """
    Convert AnalysisIteration to human-readable text format.
    
    Args:
        analysis_iteration: AnalysisIteration object to convert
        iteration_num: Optional iteration number to display
        
    Returns:
        Formatted text representation of the analysis iteration
        
    Example:
        >>> from PlaMol.schemas import AnalysisIteration
        >>> iteration = AnalysisIteration(consensus_analysis=None, feedback=[], scientist_reports=[])
        >>> text = analysis_iteration_to_text(iteration, iteration_num=1)
        >>> print(text)
    """
    header = "ANALYSIS ITERATION"
    if iteration_num is not None:
        header += f" #{iteration_num}"
    
    text = header + "\n"
    text += "=" * 80 + "\n\n"
    
    # Consensus Analysis
    if analysis_iteration.consensus_analysis:
        text += consensus_analysis_to_text(analysis_iteration.consensus_analysis)
        text += "\n"
    else:
        text += "Consensus Analysis: Not yet completed\n"
        text += "-" * 80 + "\n\n"
    
    # Scientist Reports
    if analysis_iteration.scientist_reports:
        text += f"Scientist Reports ({len(analysis_iteration.scientist_reports)}):\n"
        text += "=" * 80 + "\n\n"
        for i, report in enumerate(analysis_iteration.scientist_reports, 1):
            text += f"--- Report {i} ---\n\n"
            text += scientist_report_to_text(report)
            text += "\n"
    else:
        text += "Scientist Reports: None submitted yet\n"
        text += "-" * 80 + "\n\n"
    
    # Feedback
    if analysis_iteration.feedback:
        text += f"Feedback to Scientists ({len(analysis_iteration.feedback)}):\n"
        text += "=" * 80 + "\n\n"
        for i, fb in enumerate(analysis_iteration.feedback, 1):
            text += f"--- Feedback {i} ---\n\n"
            text += feedback_to_text(fb)
            text += "\n"
    else:
        text += "Feedback: None given yet\n"
        text += "-" * 80 + "\n\n"
    
    text += "=" * 80 + "\n"
    return text


# =============================================================================
# EXPERT ANALYSIS CONVERSION
# =============================================================================

def expert_analysis_to_text(expert_analysis: "ExpertAnalysis") -> str:
    """
    Convert ExpertAnalysis to human-readable text format.
    
    Args:
        expert_analysis: ExpertAnalysis object to convert
        
    Returns:
        Formatted text representation of the expert analysis
        
    Example:
        >>> from PlaMol.Agents.PropertyExpert.property_expert_schemas import ExpertAnalysis
        >>> analysis = ExpertAnalysis(selected_tool="toxicity_predictor", tool_reasoning="...", confidence="high", prediction_result={}, smiles="CCO", molecule_name="ethanol")
        >>> text = expert_analysis_to_text(analysis)
        >>> print(text)
    """
    text = "EXPERT ANALYSIS\n"
    text += "=" * 80 + "\n\n"
    
    # Basic Information
    text += "Analysis Overview:\n"
    text += "-" * 80 + "\n"
    text += f"Molecule: {expert_analysis.molecule_name}\n"
    text += f"SMILES: {expert_analysis.smiles}\n"
    text += f"Selected Tool: {expert_analysis.selected_tool}\n"
    text += f"Confidence: {expert_analysis.confidence}\n\n"
    
    # Tool Selection Reasoning
    text += "Tool Selection Reasoning:\n"
    text += "-" * 80 + "\n"
    text += f"{expert_analysis.tool_reasoning}\n\n"
    
    # Prediction Result
    text += "Prediction Result:\n"
    text += "-" * 80 + "\n"
    if expert_analysis.prediction_result:
        # Format the prediction result dictionary
        for key, value in expert_analysis.prediction_result.items():
            if isinstance(value, (list, dict)):
                # For complex values, show them as JSON-like format
                text += f"{key}: {value}\n"
            else:
                text += f"{key}: {value}\n"
    else:
        text += "No prediction result available\n"
    
    text += "\n" + "=" * 80 + "\n"
    return text


# =============================================================================
# FINAL ANSWER CONVERSION
# =============================================================================

def reasoning_point_to_text(reasoning_point: "ReasoningPoint") -> str:
    """
    Convert ReasoningPoint to human-readable text format.
    
    Args:
        reasoning_point: ReasoningPoint object to convert
        
    Returns:
        Formatted text representation of the reasoning point
    """
    text = f"Point: {reasoning_point.point}\n"
    text += f"Explanation: {reasoning_point.explanation}\n"
    return text


def final_answer_to_text(final_answer: "FinalAnswer") -> str:
    """
    Convert FinalAnswer to human-readable text format.
    
    Args:
        final_answer: FinalAnswer object to convert
        
    Returns:
        Formatted text representation of the final answer
        
    Example:
        >>> from PlaMol.schemas import FinalAnswer, ReasoningPoint
        >>> answer = FinalAnswer(short_answer="Likely permeable", reasoning=[...], caution=[...])
        >>> text = final_answer_to_text(answer)
        >>> print(text)
    """
    text = "FINAL ANSWER\n"
    text += "=" * 80 + "\n\n"
    
    # Short Answer
    text += "Short Answer:\n"
    text += "-" * 80 + "\n"
    text += f"{final_answer.short_answer}\n\n"
    
    # Reasoning
    if final_answer.reasoning:
        text += f"Reasoning ({len(final_answer.reasoning)} points):\n"
        text += "-" * 80 + "\n"
        for i, point in enumerate(final_answer.reasoning, 1):
            text += f"\n{i}. {point.point}\n"
            text += f"   {point.explanation}\n"
    else:
        text += "Reasoning: No reasoning provided\n"
        text += "-" * 80 + "\n"
    
    text += "\n"
    
    # Caution
    if final_answer.caution:
        text += f"Caution ({len(final_answer.caution)} items):\n"
        text += "-" * 80 + "\n"
        for i, caution_item in enumerate(final_answer.caution, 1):
            text += f"{i}. {caution_item}\n"
    else:
        text += "Caution: None identified\n"
        text += "-" * 80 + "\n"
    
    text += "\n" + "=" * 80 + "\n"
    return text


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def print_struct_profile(struct_profile: "StructProfile") -> None:
    """
    Print StructProfile in human-readable format.
    
    Args:
        struct_profile: StructProfile object to print
        
    Example:
        >>> from PlaMol.Structural_Analyzer.structural_analyzer import analyze
        >>> profile = analyze("CCO")
        >>> print_struct_profile(profile)
    """
    print(struct_profile_to_text(struct_profile))


def print_molecule_ref(molecule_ref: "MoleculeRef") -> None:
    """
    Print MoleculeRef in human-readable format.
    
    Args:
        molecule_ref: MoleculeRef object to print
        
    Example:
        >>> from PlaMol.Normalizer.normalizer import NormalizerAgent
        >>> normalizer = NormalizerAgent()
        >>> mol_ref = normalizer.extract_molecule_ref("CCO")
        >>> print_molecule_ref(mol_ref)
    """
    print(molecule_ref_to_text(molecule_ref))


def print_task(task: "Task") -> None:
    """
    Print Task in human-readable format.
    
    Args:
        task: Task object to print
        
    Example:
        >>> from PlaMol.Normalizer.normalizer_schemas import Task
        >>> task = Task(task_query="What is the solubility of ethanol in water?")
        >>> print_task(task)
    """
    print(task_to_text(task))


def print_knowledge_gap(knowledge_gap: "KnowledgeGap") -> None:
    """
    Print KnowledgeGap in human-readable format.
    
    Args:
        knowledge_gap: KnowledgeGap object to print
        
    Example:
        >>> from PlaMol.Questioner.questioner_schemas import KnowledgeGap
        >>> gap = KnowledgeGap(description="solubility data", reason="needed for answer")
        >>> print_knowledge_gap(gap)
    """
    print(knowledge_gap_to_text(knowledge_gap))


def print_knowledge_pack(knowledge_pack: "KnowledgePack") -> None:
    """
    Print KnowledgePack in human-readable format.
    
    Args:
        knowledge_pack: KnowledgePack object to print
        
    Example:
        >>> from PlaMol.Questioner.questioner_schemas import KnowledgePack
        >>> pack = KnowledgePack(has_enough_info=False)
        >>> print_knowledge_pack(pack)
    """
    print(knowledge_pack_to_text(knowledge_pack))


def print_factor_impact(factor_impact: "FactorImpact") -> None:
    """
    Print FactorImpact in human-readable format.
    
    Args:
        factor_impact: FactorImpact object to print
        
    Example:
        >>> from PlaMol.Scientist.scientist_schemas import FactorImpact
        >>> factor = FactorImpact(factor="PSA", value="92", direction="positive", weight=0.8, rationale="PSA < 100", source="structural analysis")
        >>> print_factor_impact(factor)
    """
    print(factor_impact_to_text(factor_impact))


def print_scientist_report(scientist_report: "ScientistReport") -> None:
    """
    Print ScientistReport in human-readable format.
    
    Args:
        scientist_report: ScientistReport object to print
        
    Example:
        >>> from PlaMol.Scientist.scientist_schemas import ScientistReport
        >>> report = ScientistReport(scientist_id="scientist_1", status="complete", decision="likely", explanation="...", factor_impacts=[])
        >>> print_scientist_report(report)
    """
    print(scientist_report_to_text(scientist_report))


def print_reasoning_point(reasoning_point: "ReasoningPoint") -> None:
    """
    Print ReasoningPoint in human-readable format.
    
    Args:
        reasoning_point: ReasoningPoint object to print
        
    Example:
        >>> from PlaMol.schemas import ReasoningPoint
        >>> point = ReasoningPoint(point="Low PSA", explanation="PSA < 90 threshold...")
        >>> print_reasoning_point(point)
    """
    print(reasoning_point_to_text(reasoning_point))


def print_final_answer(final_answer: "FinalAnswer") -> None:
    """
    Print FinalAnswer in human-readable format.
    
    Args:
        final_answer: FinalAnswer object to print
        
    Example:
        >>> from PlaMol.schemas import FinalAnswer
        >>> answer = FinalAnswer(short_answer="Likely permeable", reasoning=[...], caution=[...])
        >>> print_final_answer(answer)
    """
    print(final_answer_to_text(final_answer))


def print_consensus_analysis(consensus_analysis: "ConsensusAnalysis") -> None:
    """
    Print ConsensusAnalysis in human-readable format.
    
    Args:
        consensus_analysis: ConsensusAnalysis object to print
        
    Example:
        >>> from PlaMol.Agents.Chief_Scientist.chief_scientist_schemas import ConsensusAnalysis
        >>> consensus = ConsensusAnalysis(disagreements={"s1_vs_s2": "..."}, all_agree_on=["..."])
        >>> print_consensus_analysis(consensus)
    """
    print(consensus_analysis_to_text(consensus_analysis))


def print_feedback(feedback: "Feedback") -> None:
    """
    Print Feedback in human-readable format.
    
    Args:
        feedback: Feedback object to print
        
    Example:
        >>> from PlaMol.Agents.Chief_Scientist.chief_scientist_schemas import Feedback
        >>> fb = Feedback(scientist_id="scientist_1", validation_feedback="...", logical_criticism="...", points_to_reflect="...")
        >>> print_feedback(fb)
    """
    print(feedback_to_text(feedback))


def print_analysis_iteration(analysis_iteration: "AnalysisIteration", iteration_num: int = None) -> None:
    """
    Print AnalysisIteration in human-readable format.
    
    Args:
        analysis_iteration: AnalysisIteration object to print
        iteration_num: Optional iteration number to display
        
    Example:
        >>> from PlaMol.schemas import AnalysisIteration
        >>> iteration = AnalysisIteration(consensus_analysis=None, feedback=[], scientist_reports=[])
        >>> print_analysis_iteration(iteration, iteration_num=1)
    """
    print(analysis_iteration_to_text(analysis_iteration, iteration_num))


def print_expert_analysis(expert_analysis: "ExpertAnalysis") -> None:
    """
    Print ExpertAnalysis in human-readable format.
    
    Args:
        expert_analysis: ExpertAnalysis object to print
        
    Example:
        >>> from PlaMol.Agents.PropertyExpert.property_expert_schemas import ExpertAnalysis
        >>> analysis = ExpertAnalysis(selected_tool="toxicity_predictor", tool_reasoning="...", confidence="high", prediction_result={}, smiles="CCO", molecule_name="ethanol")
        >>> print_expert_analysis(analysis)
    """
    print(expert_analysis_to_text(expert_analysis))
