# Normalizer Agent

The Normalizer agent converts raw user input into a structured molecule reference and a clear task. It validates and enriches molecular identifiers (e.g. SMILES, names) and produces the initial structured state consumed by downstream agents.

## Role

- Parse the user’s free-text query to identify the molecule and the question/task.
- Resolve and validate molecular identity (SMILES, IUPAC, common names) and optionally enrich via PubChem.
- Output a normalized `MoleculeRef` and a structured `Task` for the rest of the pipeline.

## Inputs (from GraphState)

- `raw_input` – The user’s original prompt or question.
- `messages` – Conversation history (if used by the agent).

## Outputs (updates to GraphState)

- `molecule_ref` – Structured molecule identity: SMILES, common name, IUPAC name, molecular formula, InChI keys, etc.
- `task` – Structured task (e.g. “Does this compound have property X?”) that downstream agents use.

## Key files

| File | Purpose |
|------|--------|
| `normalizer.py` | Main agent; implements the normalizer node (LLM + validation + enrichment). |
| `normalizer_schemas.py` | Pydantic models: `MoleculeRef`, `Task`. |
| `normalizer_prompts.py` | Prompts used to extract molecule and task from raw input. |
| `parser.py` | `NormalizerParser` – parses LLM output into `MoleculeRef` and `Task`. |
| `pubchem_client.py` | `PubChemClient` – PubChem API (IUPAC, synonyms, name→SMILES). |
| `validator.py` | `MoleculeValidator` – SMILES validation and enrichment (canonical SMILES, InChI, etc.). |

## Position in the pipeline

The Normalizer is the entry point of the workflow: it runs first and feeds the Structural Analyzer and all subsequent agents.
