# Scientist Agent

The Scientist agents produce structured reports (decision, explanation, factor impacts) from the structural profile, knowledge pack, and expert analysis. Multiple scientists (Scientist 1, 2, 3) run to provide diverse perspectives; the **ScientistNode** aggregates their reports for the Chief Scientist.

## Role

- Each **ScientistAgent** reasons over structure, knowledge, and evidence to produce a **ScientistReport** (decision, explanation, factor_impacts).
- The **ScientistNode** runs one or more scientist instances (e.g. scientist_1, scientist_2, scientist_3 in multi-agent mode) and writes their reports into the current iteration of `analysis_phase`.
- Reports and optional feedback from the Chief Scientist drive the next iteration when the loop continues.

## Inputs (from GraphState)

- `struct_profile` – Molecular descriptors, rings, fragments, functional groups.
- `knowledge_package` – Gathered knowledge, gaps, and resolved questions.
- `expert_analysis` – Property Expert output (tool, result).
- `task` – The original task/question.
- `analysis_phase` – Current iteration and any feedback from the Chief Scientist (when in a loop).

## Outputs (updates to GraphState)

- `analysis_phase` – Updated with the current iteration’s scientist reports (and any new iteration container). The Chief Scientist then adds consensus and feedback.

## Key files

| File | Purpose |
|------|--------|
| `scientist.py` | `ScientistAgent` – single scientist: reasoning and report generation. |
| `scientist_node.py` | `ScientistNode` – runs multiple ScientistAgent instances and aggregates reports. |
| `scientist_schemas.py` | Pydantic: `FactorImpact`, `ScientistReport`. |
| `scientist_prompt.py` | Scientist and review-fixing prompts; formatters for inputs and reports. |
| `parser.py` | `ScientistParser` – parses scientist LLM output into reports. |

## Position in the pipeline

Scientists run after the Questioner when more analysis is needed (i.e. when `has_final_answer` is false). The Scientist node always feeds into the Chief Scientist, which may then loop back to the Scientist node.

![Scientist loop (Scientists and Chief Scientist)](../../../docs/assets/scientist-loop.png)
