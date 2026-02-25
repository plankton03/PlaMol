# PlaMol High-Level Architecture

This document gives a single high-level view of the PlaMol system: shared state, agent pipeline, and how components interact.

## Central state: GraphState

All agents read from and write to a shared **GraphState** (see [PlaMol/schemas.py](../PlaMol/schemas.py)). It holds:

| Field | Description |
|-------|-------------|
| `raw_input` | User's original query |
| `messages` | Conversation / message history (LangGraph reducer) |
| `molecule_ref` | Normalized molecule identity (SMILES, names, formula, InChI keys) |
| `task` | Structured task/question (e.g. "Does this compound have property X?") |
| `struct_profile` | Structural analysis (descriptors, rings, fragments, functional groups) |
| `knowledge_package` | Gathered knowledge, gaps, and whether a final answer is ready |
| `expert_analysis` | GNN-based property prediction (tool choice, reasoning, result) |
| `analysis_phase` | Consensus iterations, scientist reports, feedback, status |
| `final_answer` | Short answer, reasoning points, and cautions |

The diagram below summarizes how these pieces fit together:

![GraphState structure](assets/graph-state.png)

## Pipeline overview

The workflow is implemented as a LangGraph in [api/workflow.py](../api/workflow.py).

1. **Linear chain**: Normalizer → Structural Analyzer → Property Expert → Questioner.
2. **After Questioner**: If `knowledge_package.has_final_answer` is true, the graph goes to **Chief Scientist**; otherwise to **Scientist node** (multiple scientist agents).
3. **Scientist node** always feeds into **Chief Scientist**.
4. **Chief Scientist** either ends the run (`analysis_phase.status == "complete"`) or sends control back to **Scientist node** for another round (feedback loop).

```mermaid
flowchart LR
    entry((Start))
    entry --> normalizer
    normalizer --> structural_analyzer
    structural_analyzer --> property_expert
    property_expert --> questioner
    questioner --> condQ{has_final_answer?}
    condQ -->|yes| chief_scientist
    condQ -->|no| scientist_node
    scientist_node --> chief_scientist
    chief_scientist --> condC{status complete?}
    condC -->|no| scientist_node
    condC -->|yes| endNode((End))
```

## System view (agents, LLMs, tools)

Each agent is backed by an LLM (e.g. gpt-5-mini) and some agents use specialized tools. The high-level diagram shows GraphState at the center, agents, and their tools:

![High-level architecture](assets/architecture-high-level.png)

- **Property Expert**: Uses GNN-based tools (e.g. UniMol) for property prediction.
- **Structural Analyzer**: Uses RDKit for descriptors, rings, fragments, and functional groups.
- **Normalizer**: Parses and enriches input (e.g. PubChem) into `molecule_ref` and `task`.
- **Questioner**: Orchestrates reflection, planning, and search to build the knowledge pack.
- **Scientists (1–3)**: Produce reports and factor impacts; Chief Scientist reviews and drives consensus.

## Scientist loop

Multiple scientist agents (Scientist 1, 2, 3) work in parallel or sequence; the Chief Scientist reviews their reports, gives feedback, and decides whether to continue or finalize the answer:

![Scientist loop](assets/scientist-loop.png)

- **Scientist 1, 2, 3**: Each produces a structured report (decision, explanation, factor impacts) from structure, knowledge, and expert analysis.
- **Chief Scientist**: Synthesizes reports, identifies disagreements, provides feedback, and either requests another iteration or sets the final answer and marks the analysis phase complete.

## Questioner sub-system

The Questioner agent coordinates three sub-agents and uses search tools to fill knowledge gaps:

![Questioner agents and tools](assets/questioner-agents.png)

- **ReflectionAgent**: Identifies what is known and what is missing to answer the task.
- **PlannerAgent**: Turns knowledge gaps into concrete sub-questions.
- **SearchAgent**: Answers sub-questions using search (and optional RAG).
- **Tools**: RAG (e.g. literature search) and TavilySearch are used to retrieve and ground answers.

Together they produce and update the **KnowledgePack** (`has_final_answer`, `knowledge_gaps`, resolved questions, etc.).

## References

- [api/SUMMARY.md](../api/SUMMARY.md) – API implementation summary and workflow steps.
- [PlaMol/STREAMING_WORKFLOW_INTEGRATION.md](../PlaMol/STREAMING_WORKFLOW_INTEGRATION.md) – How streaming is integrated into the workflow.
