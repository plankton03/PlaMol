# Structural Analyzer Agent

The Structural Analyzer agent computes a detailed structural profile of the molecule using RDKit: descriptors, ring statistics, fragments (e.g. BRICS, Murcko scaffold), and functional groups. Its output feeds the Property Expert, Questioner, and Scientist agents.

## Role

- Take the normalized molecule (e.g. SMILES from `molecule_ref`) and optionally the `task` for context.
- Compute molecular descriptors (e.g. atom counts, molecular weight, LogP, TPSA, H-bond donors/acceptors, rotatable bonds).
- Compute ring statistics (count, max size, spiro/bridgehead info).
- Compute fragment information (connectivity, BRICS fragments, Murcko scaffold SMILES).
- Identify functional groups (e.g. via RDKit flags and SMARTS catalog).
- Emit warnings when relevant (e.g. invalid or ambiguous structure).
- Write a single **StructProfile** into the graph state.

## Inputs (from GraphState)

- `molecule_ref` – Normalized molecule; typically `molecule_ref.smiles` or equivalent is used as input to RDKit.
- `task` – Optional; can guide which structural aspects to emphasize.

## Outputs (updates to GraphState)

- `struct_profile` – Full structural profile: descriptors, ring_stats, fragments, functional_groups, warnings, and related fields defined in `structural_analyzer_schemas`.

## Key files

| File | Purpose |
|------|--------|
| `structural_analyzer.py` | Main agent; LangGraph node that orchestrates descriptor, ring, fragment, and functional-group computation. |
| `structural_analyzer_schemas.py` | Pydantic: options, request type, `DescriptorInfo`, `RingStats`, `FragmentInfo`, `StructProfile`, etc. |
| `descriptors.py` | `compute_descriptors(mol)` – composition, TPSA, LogP, QED, etc. |
| `ring.py` | `compute_ring_stats(mol)` – ring counts/sizes, spiro/bridgehead. |
| `fragments.py` | `compute_fragment_info(mol)` – connectivity, BRICS, Murcko scaffold. |
| `rdkit_utils.py` | Helpers: `mol_from_smiles`, `inchi_key`, `mol_fragments`, `largest_fragment`, `smiles_list_from_mols`. |
| `rdkit_frag_flags.py` | `compute_rdkit_fragment_flags(mol)` – RDKit fragment flags for LLM. |
| `smarts_catalog.py` | SMARTS catalog matching and functional-group filtering for the node. |
| `parser.py` | `StructuralAnalyzerParser` – parses structural analyzer LLM output when used. |

## Position in the pipeline

The Structural Analyzer runs immediately after the Normalizer. Its output is used by the Property Expert, Questioner, and Scientist agents. RDKit and the analyzer’s role in the system are shown in the high-level diagram in [Architecture](../../../docs/ARCHITECTURE.md).
