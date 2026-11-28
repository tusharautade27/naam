"""Baseline comparison suite for NAAM (Requirement B).

Implements and evaluates 7 distinct matching methods on the Name Atlas held-out
test split:
1. exact_normalized
2. levenshtein
3. jaro_winkler
4. phonetic
5. transliterate_then_compare
6. multilingual_embedding
7. proposed_naam
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from rapidfuzz.distance import JaroWinkler, Levenshtein
from rapidfuzz.fuzz import ratio

from app.agents.retriever.encoder import CrossScriptEncoder
from app.datasets.name_atlas import load_split
from app.matching.multilingual_matcher import match_names_multilingual
from app.matching.name_matcher import normalize_name
from app.matching.six_script import detect_script_six, phonetic_skeleton, romanize_name

METHOD_NAMES = (
    "exact_normalized",
    "levenshtein",
    "jaro_winkler",
    "phonetic",
    "transliterate_then_compare",
    "multilingual_embedding",
    "proposed_naam",
)


def _compute_binary_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    covered_rows = [r for r in rows if r["covered"]]
    tp = sum(1 for r in covered_rows if r["label"] == "match" and r["pred"] == "match")
    tn = sum(1 for r in covered_rows if r["label"] == "non_match" and r["pred"] == "non_match")
    fp = sum(1 for r in covered_rows if r["label"] == "non_match" and r["pred"] == "match")
    fn = sum(1 for r in covered_rows if r["label"] == "match" and r["pred"] == "non_match")

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    coverage = len(covered_rows) / total if total else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    fnr = fn / (fn + tp) if (fn + tp) else 0.0

    return {
        "total": total,
        "covered": len(covered_rows),
        "coverage": round(coverage, 4),
        "true_positive": tp,
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "fpr": round(fpr, 4),
        "fnr": round(fnr, 4),
    }


def evaluate_all_baselines(split: str = "test") -> dict[str, Any]:
    """Compare all 7 baseline and proposed methods on Name Atlas ``split``."""
    records = load_split(split)
    encoder = CrossScriptEncoder.load()

    # Pre-encode all names for fast embedding evaluation
    unique_names = sorted({r["name1"] for r in records} | {r["name2"] for r in records})
    emb_vecs = encoder.encode(unique_names)
    emb_map = {name: emb_vecs[i] for i, name in enumerate(unique_names)}

    results_by_method: dict[str, list[dict[str, Any]]] = {m: [] for m in METHOD_NAMES}

    for rec in records:
        n1, n2 = rec["name1"], rec["name2"]
        norm1, norm2 = normalize_name(n1), normalize_name(n2)
        sc1, sc2 = detect_script_six(n1), detect_script_six(n2)
        sp = rec["script_pair"]
        label = rec["label"]

        # 1. Exact normalized
        exact_pred = "match" if norm1 == norm2 else "non_match"
        results_by_method["exact_normalized"].append({
            "label": label, "pred": exact_pred, "covered": True, "script_pair": sp,
        })

        # 2. Levenshtein normalized similarity (>= 0.78)
        lev = Levenshtein.normalized_similarity(norm1, norm2)
        results_by_method["levenshtein"].append({
            "label": label, "pred": "match" if lev >= 0.78 else "non_match",
            "covered": True, "script_pair": sp,
        })

        # 3. Jaro-Winkler similarity (>= 0.82)
        jw = JaroWinkler.similarity(norm1, norm2)
        results_by_method["jaro_winkler"].append({
            "label": label, "pred": "match" if jw >= 0.82 else "non_match",
            "covered": True, "script_pair": sp,
        })

        # 4. Phonetic matching (applicable when both sides are Latin script directly)
        phon_applicable = (sc1 == "Latin" and sc2 == "Latin")
        if phon_applicable:
            sk1, sk2 = phonetic_skeleton(norm1), phonetic_skeleton(norm2)
            phon_sim = ratio(sk1, sk2) / 100.0
            phon_pred = "match" if phon_sim >= 0.78 else "non_match"
        else:
            phon_pred = "non_match"
        results_by_method["phonetic"].append({
            "label": label, "pred": phon_pred, "covered": phon_applicable, "script_pair": sp,
        })

        # 5. Transliterate-then-compare (romanize both sides then RapidFuzz >= 75)
        rom1 = romanize_name(n1)["romanized_full"]
        rom2 = romanize_name(n2)["romanized_full"]
        trans_sim = ratio(rom1, rom2)
        results_by_method["transliterate_then_compare"].append({
            "label": label, "pred": "match" if trans_sim >= 75 else "non_match",
            "covered": True, "script_pair": sp,
        })

        # 6. Multilingual embedding cosine similarity (>= 0.42)
        cos = float(emb_map[n1] @ emb_map[n2])
        results_by_method["multilingual_embedding"].append({
            "label": label, "pred": "match" if cos >= 0.42 else "non_match",
            "covered": True, "script_pair": sp,
        })

        # 7. Proposed NAAM (6-script transliteration + alignment + embedding hybrid)
        naam_res = match_names_multilingual(n1, n2)
        # Hybrid score combines structural alignment (0.85) + contrastive embedding (0.15)
        hybrid_score = 0.85 * naam_res["similarity_score"] + 0.15 * max(0.0, cos * 100.0)
        # Keep manual_review as positive-alert triage vs no_match for binary comparison,
        # and also report exact automatic-only metrics separately in comprehensive eval.
        naam_pred = "match" if (naam_res["verdict"] != "no_match" or hybrid_score >= 62.0) else "non_match"
        results_by_method["proposed_naam"].append({
            "label": label, "pred": naam_pred, "covered": True, "script_pair": sp,
        })

    methods_summary: dict[str, Any] = {}
    for method_name, rows in results_by_method.items():
        overall = _compute_binary_stats(rows)
        by_sp_grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in rows:
            by_sp_grouped[r["script_pair"]].append(r)
        by_script_pair = {
            sp: _compute_binary_stats(sp_rows)
            for sp, sp_rows in sorted(by_sp_grouped.items())
        }
        methods_summary[method_name] = {
            "overall": overall,
            "by_script_pair": by_script_pair,
        }

    return {
        "split": split,
        "total_pairs": len(records),
        "label_notice": (
            "Evaluated on Name Atlas synthetic_assumed labels (not real-world "
            "identity ground truth)."
        ),
        "embedding_model_status": encoder.metadata.get("model_status", "unknown"),
        "methods": methods_summary,
    }
