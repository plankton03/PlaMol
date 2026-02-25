# Chief Scientist Agent

The Chief Scientist agent reviews reports from the individual scientist agents, provides structured feedback, drives consensus, and produces the final answer. It also decides whether to continue the scientist loop (another round of reports) or end the analysis.

## Role

- Consume scientist reports from the current iteration in `analysis_phase`.
- Analyze agreement and disagreements across scientists (consensus analysis).
- Generate feedback for each scientist (validation, logical criticism, points to reflect).
- Produce a final answer (short answer, reasoning, cautions) when the phase is complete.
- Set `analysis_phase.status` to `"complete"` or keep it `"incomplete"` to trigger another scientist round.

## Inputs (from GraphState)

- `analysis_phase` – Current iteration, scientist reports, and prior feedback.
- `knowledge_package` – Gathered knowledge and task context.
- Scientist reports and any prior consensus/feedback in state.

## Outputs (updates to GraphState)

- `analysis_phase` – Updated with consensus analysis, feedback list, and (when done) `status: "complete"`.
- `final_answer` – Filled when the chief scientist concludes (short answer, reasoning points, cautions).

## Key files

| File | Purpose |
|------|--------|
| `chief_scientist.py` | Main agent; LangGraph node that runs review and consensus logic. |
| `chief_scientist_schemas.py` | Pydantic models: `ConsensusAnalysis`, `Feedback`, and related types. |
| `chief_scientist_prompts.py` | Review and final-answer rephrase prompts; formatters for struct/knowledge/expert output. |
| `parser.py` | `ChiefScientistParser` – parses LLM output into structured consensus and feedback. |

## Position in the pipeline

The Chief Scientist sits at the end of the scientist loop: it receives control either directly from the Questioner (when `has_final_answer` is true) or after the Scientist node. It then either ends the workflow or routes back to the Scientist node.

![Scientist loop (Chief Scientist and Scientists)](../../../docs/assets/scientist-loop.png)
