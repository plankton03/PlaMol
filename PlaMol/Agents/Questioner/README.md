# Questioner Agent

The Questioner agent orchestrates knowledge gathering: it identifies gaps, plans sub-questions, runs search (and optional RAG), and builds the **KnowledgePack** used by the Scientist agents and the Chief Scientist.

## Role

- **Reflection**: Determine what is already known and what is missing to answer the task.
- **Planning**: Turn knowledge gaps into concrete sub-questions.
- **Search**: Answer sub-questions using TavilySearch and optionally RAG (e.g. literature search).
- **Output**: Assemble and update the **KnowledgePack** (`has_final_answer`, `knowledge_gaps`, questions with status/sources/answers).

## Inputs (from GraphState)

- `molecule_ref` – Normalized molecule identity.
- `task` – Structured task/question.
- `struct_profile` – Structural analysis (descriptors, rings, fragments, etc.).
- `expert_analysis` – Property Expert output (tool choice, result).

## Outputs (updates to GraphState)

- `knowledge_package` – KnowledgePack with has_final_answer, has_enough_info, knowledge_gaps (description, questions, status, sources, answers), and related metadata.

## Sub-agents and tools

The Questioner coordinates three sub-agents and uses external search tools:

![Questioner agents and tools](../../../docs/assets/questioner-agents.png)

| Component | Purpose |
|-----------|--------|
| **ReflectionAgent** | Identifies knowledge gaps from current info. |
| **PlannerAgent** | Converts gaps into concrete sub-questions. |
| **SearchAgent** | Answers sub-questions via Tavily search (and optional RAG). |
| **RAG / LiteratureSearch** | Literature or document retrieval (e.g. LitSearchTool). |
| **TavilySearch** | Web search used by SearchAgent. |

## Key files

| File | Purpose |
|------|--------|
| `questioner.py` | Main orchestrator; single LangGraph node that runs reflection → planner → search and builds KnowledgePack. |
| `questioner_schemas.py` | Pydantic: `KnowledgeGap`, `Question`, `KnowledgePack`. |
| `prompts.py` | Reflection, planner, and answer-generation prompts. |
| `reflection.py` | `ReflectionAgent` – gap identification. |
| `planner.py` | `PlannerAgent` – sub-question generation. |
| `search.py` | `SearchAgent` – Tavily + LLM to answer questions. |
| `parser.py` | `QuestionerParser` – parses questioner-related LLM output. |

## Position in the pipeline

The Questioner runs after the Property Expert. Based on `knowledge_package.has_final_answer`, the workflow then goes either to the Chief Scientist or to the Scientist node.
