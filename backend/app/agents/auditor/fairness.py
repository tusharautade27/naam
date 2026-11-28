"""Fairness Auditor — Group disparity evaluation without inferring identity.

Governance rules enforced by design:
1. Never infer ethnicity, nationality, or religion from names.
2. Never pass ``origin_group`` metadata as a matching feature.
3. Use documented ``origin_group`` metadata ONLY for fairness auditing.
4. Emit explicit insufficient-data warnings when group counts are small.
5. Compare before-mitigation (naive unweighted string matching) vs
   after-mitigation (NAAM group-agnostic part alignment + homoglyph folding).
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

from rapidfuzz.fuzz import ratio

from app.datasets.name_atlas import load_split
from app.matching.multilingual_matcher import match_names_multilingual
from app.matching.name_matcher import normalize_name

MIN_RECOMMENDED_GROUP_SIZE = 30
MIN_RECOMMENDED_NEGATIVES = 20


def _wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score 95% confidence interval for a binomial proportion."""
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def _evaluate_group_metrics(
    records: list[dict[str, Any]],
    mode: str,
) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in records:
        grouped[rec["origin_group"]].append(rec)

    group_reports: dict[str, Any] = {}
    fprs: list[float] = []
    fnrs: list[float] = []

    for group_name, rows in sorted(grouped.items()):
        tp = tn = fp = fn = manual_rev = 0
        for rec in rows:
            # IMPORTANT: Never pass rec['origin_group'] to any matcher!
            n1, n2 = rec["name1"], rec["name2"]
            if mode == "before_mitigation":
                # Pre-mitigation legacy baseline: whole-string normalized ratio at permissive alert threshold
                score = round(ratio(normalize_name(n1), normalize_name(n2)))
                pred_positive = score >= 52
                is_manual = 52 <= score < 82
            else:
                # After mitigation: group-agnostic 6-script part alignment + homoglyph folding
                res = match_names_multilingual(n1, n2)
                pred_positive = res["verdict"] != "no_match"
                is_manual = res["verdict"] == "manual_review"

            if is_manual:
                manual_rev += 1
            if rec["label"] == "match":
                if pred_positive:
                    tp += 1
                else:
                    fn += 1
            else:
                if pred_positive:
                    fp += 1
                else:
                    tn += 1

        pos_n = tp + fn
        neg_n = tn + fp
        total_n = len(rows)
        fpr = fp / neg_n if neg_n else 0.0
        fnr = fn / pos_n if pos_n else 0.0
        fprs.append(fpr)
        fnrs.append(fnr)

        warnings: list[str] = []
        if total_n < MIN_RECOMMENDED_GROUP_SIZE:
            warnings.append(
                f"Small total sample size ({total_n} < {MIN_RECOMMENDED_GROUP_SIZE})."
            )
        if neg_n < MIN_RECOMMENDED_NEGATIVES:
            warnings.append(
                f"Small negative sample size ({neg_n} < {MIN_RECOMMENDED_NEGATIVES}); "
                "FPR estimate has wide uncertainty."
            )

        group_reports[group_name] = {
            "sample_size": total_n,
            "positive_count": pos_n,
            "negative_count": neg_n,
            "false_positives": fp,
            "false_negatives": fn,
            "manual_review_count": manual_rev,
            "fpr": round(fpr, 4),
            "fpr_wilson_95_ci": list(_wilson_ci(fp, neg_n)),
            "fnr": round(fnr, 4),
            "fnr_wilson_95_ci": list(_wilson_ci(fn, pos_n)),
            "manual_review_rate": round(manual_rev / total_n, 4) if total_n else 0.0,
            "insufficient_data_warning": bool(warnings),
            "warnings": warnings,
        }

    fpr_gap = round(max(fprs) - min(fprs), 4) if fprs else 0.0
    fnr_gap = round(max(fnrs) - min(fnrs), 4) if fnrs else 0.0

    return {
        "groups": group_reports,
        "max_fpr": round(max(fprs), 4) if fprs else 0.0,
        "min_fpr": round(min(fprs), 4) if fprs else 0.0,
        "fpr_gap": fpr_gap,
        "fnr_gap": fnr_gap,
    }


def evaluate_fairness(split: str = "test") -> dict[str, Any]:
    """Run Fairness Auditor comparing before- and after-mitigation on ``split``."""
    records = load_split(split)
    before = _evaluate_group_metrics(records, mode="before_mitigation")
    after = _evaluate_group_metrics(records, mode="after_mitigation")

    return {
        "split": split,
        "total_pairs": len(records),
        "origin_metadata_used_in_matching": False,
        "ethnicity_or_religion_inferred": False,
        "mitigation_description": (
            "Group-agnostic six-script transliteration, length-normalized part alignment, "
            "and homoglyph folding (no group-specific thresholds or origin features used)."
        ),
        "before_mitigation": before,
        "after_mitigation": after,
        "fpr_gap_change": round(after["fpr_gap"] - before["fpr_gap"], 4),
        "fnr_gap_change": round(after["fnr_gap"] - before["fnr_gap"], 4),
        "limitations": [
            "Audit uses documented synthetic Name Atlas origin_group tags, not real-world demographic labels.",
            "Per-group negative sample sizes (~30) yield wide Wilson confidence intervals.",
            "Fairness parity on synthetic transliterations does not guarantee parity on real sanctions traffic.",
        ],
    }
