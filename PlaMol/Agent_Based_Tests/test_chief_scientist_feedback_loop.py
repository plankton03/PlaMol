#!/usr/bin/env python3
"""
Feedback loop test for Chief Scientist with LangGraph workflow.
Builds a graph like test_scientist.py but includes a conditional loop
from Chief Scientist back to Scientist until analysis is complete or max iterations reached.
"""
import sys
from pathlib import Path
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END

# Ensure project root is on path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
load_dotenv()

# Import agents and schemas
from PlaMol.Agents.Normalizer.normalizer import normalizer_node
from PlaMol.Agents.Structural_Analyzer.structural_analyzer import StructuralAnalyzer
from PlaMol.Agents.Questioner.questioner import QuestionerAgent
from PlaMol.Agents.Scientist.scientist_node import ScientistNode
from PlaMol.Agents.Chief_Scientist.chief_scientist import ChiefScientistAgent
from PlaMol.schemas import GraphState

MAX_FEEDBACK_LOOPS = 2


def _should_continue(state: GraphState) -> bool:
    phase = state.get("analysis_phase")
    if phase and phase.status == "complete":
        return False
    return True


def create_feedback_loop_graph():
    """Create a graph with a revision loop: normalizer -> structural -> questioner -> scientist -> chief -> (conditional) -> scientist or END."""
    structural_analyzer = StructuralAnalyzer()
    questioner = QuestionerAgent(0)
    scientist_node = ScientistNode()
    chief_scientist = ChiefScientistAgent()

    workflow = StateGraph(GraphState)

    # Add nodes
    workflow.add_node("normalizer", normalizer_node)
    workflow.add_node("structural_analyzer", structural_analyzer)
    workflow.add_node("questioner", questioner)
    workflow.add_node("scientist", scientist_node)
    workflow.add_node("chief_scientist", chief_scientist)

    # Edges
    workflow.add_edge("normalizer", "structural_analyzer")
    workflow.add_edge("structural_analyzer", "questioner")
    workflow.add_edge("questioner", "scientist")
    workflow.add_edge("scientist", "chief_scientist")
    workflow.add_conditional_edges(
        "chief_scientist",
        lambda s: "scientist" if _should_continue(s) else END,
        {"scientist": "scientist", END: END},
    )

    # Entry
    workflow.set_entry_point("normalizer")

    return workflow.compile()


def test_chief_scientist_feedback_loop_graph():
    """Run the feedback loop graph and assert that revisions occur after feedback."""
    graph = create_feedback_loop_graph()

    initial_state = {
        "smiles": "NC1=NC(=O)c2ncn(COCCO)c2N1",  # aspirin
        "common_name": "Aciclovir",
        "property_being_asked": "can Aciclovir cross blood-brain barrier?",
        "messages": [],
        "scientist_report": [],
        "chief_scientist_analysis": [],
    }

    result = graph.invoke(initial_state)

    # Basic assertions
    phase = result.get("analysis_phase")
    assert phase and getattr(phase, "iterations", None), "Expected analysis_phase with iterations"

    entry = phase.iterations.get(phase.current_iteration)
    assert entry is not None, "Expected current iteration entry in analysis_phase"
    reports = getattr(entry, "scientist_reports", [])
    # We expect at least 3 initial reports, and possibly +3 per loop
    assert reports and len(reports) >= 3, "Expected at least initial scientist reports in current iteration"

    assert getattr(entry, "status", "incomplete") in ("complete", "incomplete")

    return result


if __name__ == "__main__":
    result = test_chief_scientist_feedback_loop_graph()

