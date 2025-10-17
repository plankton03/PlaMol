"""
SMARTS Catalog Matching Module

This module provides comprehensive SMARTS pattern matching for functional groups:
- Rich catalog of functional group SMARTS patterns
- Matches returned with counts and atom positions
- Customizable catalog support
- Priority-based overlap resolution
- RDKit uniquify support to avoid duplicate matches

Notes:
    - SMARTS definitions are practical, not exhaustive IUPAC-perfect detectors
    - Patterns can be tuned per data; keep them specific to reduce false positives
"""

from __future__ import annotations
from typing import Dict, List, Optional, Any
from rdkit import Chem
from .structural_analyzer_schemas import FunctionalGroups


# =============================================================================
# DEFAULT SMARTS CATALOG
# =============================================================================
# Keep keys stable; they are API-visible identifiers used by your agents.

DEFAULT_SMARTS: Dict[str, str] = {
    

    # Heteroaromatic
    "furan":           "o1cccc1",

    # Carbonyl family
    "aldehyde":        "[CX3H1](=O)[#6]",               # R-CHO (sp2 C=O with H)
    "ketone":          "[#6][CX3](=O)[#6]",             # R-CO-R'
    "carboxylic_acid": "C(=O)[OX2H1]",                  # R-COOH (explicit OH)
    "ester":           "[#6][CX3](=O)[OX2H0][#6]",                     # R-COOR'
    "acid_chloride":   "C(=O)Cl",
    "anhydride":       "C(=O)OC(=O)",

    # Amide / Urea / Carbamate
    "amide":           "C(=O)N",                         # generic
    "carbamate":       "O-C(=O)-N",                        # -O-C(=O)-N-
    "urea":            "N-C(=O)-N",                      # urea-like core

    # Nitrogen functional groups
    "aniline": "c[NH2]",                  # aromatic primary amine
    "primary_amine":  "[NX3;H2][#6;!a]",
    "secondary_amine":"[NX3;H1]([#6;!a])[#6;!a]",
    "tertiary_amine": "[NX3]([#6;!a])([#6;!a])[#6;!a]",        # R3-N

    # Nitro / Nitroso / N-oxide
    "nitro":           "[N+](=O)[O-]",
    "nitroso":         "N=O",
    "n_oxide":         "[n+](=O)[O-]",                    # pyridine N-oxide (simplified)
    "oxime":   "C=N[OX1H0]",  # coarse oxime core (adjust as needed)
    "imine":   "[NX2]=[CX3;H2,H1,#6]",  # coarse

    # Alcohols / Phenols / Ethers
    "alcohol":         "[#6;!a][OX2H]",                     # aliphatic ROH (primary/secondary)
    "tertiary_alcohol":"[C;X4]([#6])([#6])([#6])[OX2H]", # tertiary C bearing OH
    "phenol":          "c[OX2H]",
    "ether":           "[OD2;$(O-[#6;!$([CX3](=O))])]-[#6;!$([CX3](=O))]",                 # R-O-R'
    "epoxide":         "C1OC1",                           # 3-membered cyclic ether (coarse)

    # Sulfur groups
    "thiol":           "[#16X2H]",                        # R-SH (coarse)
    "thioether":       "[#16X2]([#6])[#6]",               # R-S-R'
    "disulfide":       "[#16X2]-[#16X2]",                 # R-S-S-R'
    "sulfone":         "S(=O)(=O)[#6]",
    "sulfoxide":       "[#16X3](=O)[#6]",                 # R-S(=O)-R'
    "sulfonamide":     "S(=O)(=O)N",
    "sulfonic_acid": "S(=O)(=O)[OX2H1]",
    "sulfonyl_chloride": "S(=O)(=O)Cl",


    # N=C=O / N=C=S
    "isocyanate":    "N=C=O",
    "isothiocyanate":"N=C=S",

    # Azo / diazo (coarse, non-ring)
    "azo":   "[NX2]=[NX2]",
    "diazo": "[N]#[N]",

    # Nitrile / cyano
    "nitrile": "[CX2]#[NX1]",

    # Phosphorus groups (common biochem)
    "phosphate":       "P(=O)(O)(O)O",                    # phosphate monoester (coarse)
    "phosphonate":     "P(=O)(O)O[#6]",                   # phosphonate ester-ish (coarse)

    # Halides (organohalides, coarse)
    "alkyl_halide":    "[#6][F,Cl,Br,I]",
    "aryl_halide":     "c[F,Cl,Br,I]",

    # Unsaturations and small motifs
    "alkene":          "C=C",
    "alkyne":          "C#C",
    "allene":          "C=C=C",

    # Aromatic heterocycles (simple fingerprints)
    "pyridine_like_N": "n1cccc1",                         # basic ring N (very simplified)
    "imidazole":       "n1c[nH]c1",                       # coarse
    "indole":          "c1ccc2[nH]ccc2c1",                # coarse

    # Carbonates / acetals (common protecting motifs)
    "carbonate":       "[OX2H0][CX3](=O)[OX2H0]",                       # very coarse, may over-match
    "acetal":          "O-C(-O)-[CX4]",                   # coarse pattern for acetals/ketals

    # Small motifs / side chains
    "methoxy": "[OX2H0][CH3]",         # –O–CH3 (includes methyl esters' single-bond O; pruning will handle)
    "ethoxy":  "[OX2][CH2][CH3]",
    "t_butyl": "C(C)(C)C",           # very coarse tert‑butyl group
    "cyclopropyl": "C1CC1",
    "trifluoromethyl": "C(F)(F)F",
}


# =============================================================================
# PRIORITY ORDER FOR OVERLAP RESOLUTION
# =============================================================================

SMARTS_PRIORITY_ORDER = [
    # Specific carbonyl derivatives first
    "anhydride", "acid_chloride", "carbonate", "carbamate", "urea", "amide", "ester", "carboxylic_acid",
    # Oxygen groups
    "phenol", "alcohol", "ether",
    # Amines
    "aniline", "tertiary_amine", "secondary_amine", "primary_amine",
    # Nitro etc.
    "nitro", "nitroso", "oxime", "imine", "azo", "diazo", "isocyanate", "isothiocyanate",
    # Sulfur family
    "sulfonamide", "sulfone", "sulfoxide", "thioether", "thiol", "sulfonic_acid", "sulfonyl_chloride",
    # Halides
    "aryl_halide", "alkyl_halide",
    # Unsaturations
    "allene", "alkyne", "alkene",
    # Side chains / small motifs last
    "trifluoromethyl", "t_butyl", "cyclopropyl", "methoxy", "ethoxy",
    # Heteroaromatic
    "furan",
]


# =============================================================================
# MATCHING API
# =============================================================================

def compute_smarts_catalog_matches(
    mol: Chem.Mol,
    return_atom_indices: bool = True,
    catalog: Optional[Dict[str, str]] = None,
    uniquify: bool = True,
) -> Dict[str, dict]:
    """
    Match a catalog of SMARTS patterns on a molecule.

    Args:
        mol: RDKit molecule object (should be sanitized)
        return_atom_indices: include positions for each unique match
        catalog: mapping name -> SMARTS (defaults to DEFAULT_SMARTS)
        uniquify: pass to RDKit GetSubstructMatches(uniquify=...)

    Returns:
        Dictionary compatible with schemas.SMARTSGroupResult:
        {
          "<key>": {
             "smarts": "<SMARTS>",
             "count": <int>,
             "atom_indices": [[i, j, ...], ...]   # present iff return_atom_indices=True
          },
          ...
        }
        
    Raises:
        ValueError: if molecule is None or invalid
    """
    if mol is None:
        raise ValueError("Molecule cannot be None")
    
    cat = dict(DEFAULT_SMARTS)
    if catalog:
        # Extend/override by user-provided entries
        cat.update(catalog)

    out: Dict[str, dict] = {}
    for key, smarts in cat.items():
        try:
            patt = Chem.MolFromSmarts(smarts)
            if patt is None:
                # Skip invalid SMARTS silently
                continue

            # RDKit returns a tuple of tuples (atom indices)
            matches = mol.GetSubstructMatches(patt, uniquify=uniquify)
            count = len(matches)

            rec: dict = {"smarts": smarts, "count": int(count)}
            if return_atom_indices and count > 0:
                rec["atom_indices"] = [list(t) for t in matches]

            out[key] = rec
        except Exception:
            # Skip patterns that cause errors
            continue

    return out


# =============================================================================
# OVERLAP PRUNING (PRIORITY-BASED)
# =============================================================================

def disjointify_smarts_matches(matches_dict: Dict[str, dict], priority: list[str]) -> Dict[str, dict]:
    """
    Make SMARTS group matches disjoint according to a priority list.
    
    Args:
        matches_dict: Dictionary of SMARTS match results
        priority: List of group names in priority order (highest first)
        
    Returns:
        Dictionary with disjoint matches (no overlapping atoms)
        
    Notes:
        - Higher-priority groups keep their matches first
        - Lower-priority matches that overlap with claimed atoms are removed
        - Groups with count=0 are dropped in the returned dict
        - If atom_indices are missing, returns matches_dict unchanged
    """
    # Quick sanity: if any group lacks indices, we can't prune safely
    if any(
        ("atom_indices" not in rec) and rec.get("count", 0) > 0
        for rec in matches_dict.values()
    ):
        return matches_dict

    # Shallow copy so we don't mutate the caller's dict
    out: Dict[str, dict] = {k: dict(v) for k, v in matches_dict.items()}

    # Keep a global set of atoms that are already "claimed" by higher-priority matches
    claimed: set[int] = set()

    # Ensure all priority keys exist (so iteration is stable)
    for k in priority:
        out.setdefault(k, {"smarts": "", "count": 0, "atom_indices": []})

    # Walk in priority order
    for i, key in enumerate(priority):
        rec = out.get(key)
        if not rec or rec.get("count", 0) == 0:
            continue

        # Keep only this group's matches that don't collide with claimed atoms
        kept_this: list[list[int]] = []
        for t in rec.get("atom_indices", []):
            if any(a in claimed for a in t):
                continue
            kept_this.append(t)
            claimed.update(t)  # reserve atoms for higher priority group

        # Update this group's indices/count
        rec["atom_indices"] = kept_this
        rec["count"] = len(kept_this)

        # Prune all lower-priority groups against the updated claimed set
        for lower in priority[i + 1:]:
            r2 = out.get(lower)
            if not r2 or r2.get("count", 0) == 0:
                continue
            kept_lower = [t for t in r2.get("atom_indices", []) if not any(a in claimed for a in t)]
            r2["atom_indices"] = kept_lower
            r2["count"] = len(kept_lower)

    # Drop zero-count groups for a clean result
    return {k: v for k, v in out.items() if v.get("count", 0) > 0}


def filter_functional_groups_for_node(
    fg: "FunctionalGroups",
    *,
    keep_positions: bool = True,
) -> Dict[str, Any]:
    """
    Filter functional groups to keep only non-zero counts for graph nodes.
    
    Args:
        fg: Functional groups to filter
        keep_positions: Whether to keep atom positions in results
        
    Returns:
        Filtered functional groups dictionary
    """
    
    out: Dict[str, Any] = {}

    # RDKit fragment flags (already filtered based on return_zero_rdkit_flags option)
    if fg.rdkit_flags:
        out["rdkit_flags"] = {k: int(v) for k, v in fg.rdkit_flags.items()}

    # SMARTS catalog (non-zero only)
    if fg.smarts_catalog:
        smarts_nz: Dict[str, Any] = {}
        for name, rec in fg.smarts_catalog.items():
            cnt = int(rec.count)
            if cnt <= 0:
                continue
            entry = {"count": cnt}
            if keep_positions and hasattr(rec, 'atom_indices') and rec.atom_indices is not None:
                entry["atom_indices"] = rec.atom_indices
            smarts_nz[name] = entry
        if smarts_nz:
            out["smarts"] = smarts_nz

    return out
