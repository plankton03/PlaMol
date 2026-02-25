# Property Expert Agent

The Property Expert agent selects and runs GNN-based prediction tools (e.g. BBBP, HIV, LogD, solubility, toxicity) based on the task and molecule. It uses UniMol and related models where applicable and writes structured expert analysis into the graph state.

## Role

- Interpret the `task` and molecular context to choose the most relevant prediction tool(s).
- Run the selected GNN-based tool (e.g. via UniMol) and capture the result.
- Produce a structured `ExpertAnalysis` (selected tool, reasoning, confidence, result) for use by the Questioner and Scientist agents.

## Inputs (from GraphState)

- `task` – The user’s question or task (e.g. property of interest).
- `molecule_ref` – Normalized molecule (e.g. SMILES) for running the model.
- `struct_profile` – Structural profile when needed for tool selection or context.

## Outputs (updates to GraphState)

- `expert_analysis` – Selected tool, tool reasoning, LLM confidence (if used), and the prediction result.

## Key files

| File | Purpose |
|------|--------|
| `property_expert.py` | Main agent; tool selection and execution, LangGraph node. |
| `property_expert_schemas.py` | Pydantic models: `ToolSelection`, `ExpertAnalysis`. |
| `property_expert_prompts.py` | System prompt and `create_tool_selection_prompt`. |
| `parser.py` | `PropertyExpertParser` – parses property expert LLM output. |
| `example_usage.py` | Example `analyze_molecule(...)` and script to run the Property Expert. |

## Position in the pipeline

The Property Expert runs after the Structural Analyzer and before the Questioner. Its output is used by the Questioner and Scientists as evidence. For a system view including Property Expert and UniMol, see [Architecture](../../../docs/ARCHITECTURE.md).
