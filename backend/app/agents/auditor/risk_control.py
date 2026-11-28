"""Auditor — Statistical Conformal Risk Control for False-Negative Risk.

Implements finite-sample risk control on a held-out calibration split (Name
Atlas ``val``) and evaluates the selected threshold on the disjoint ``test``
split. Reports exact Clopper-Pearson binomial upper confidence bounds and
Hoeffding bounds at confidence level ``1 - delta = 0.95``.

Important: Results on synthetic Name Atlas data are explicitly labeled
preliminary/experimental — NEVER certified real-world guarantees.
"""

from __future__ import annotations

import math
from typing import Any

from scipy.stats import beta as beta_dist

from app.datasets.name_atlas import load_split
from app.matching.multilingual_matcher import match_names_multilingual


def clopper_pearson_ucb(k: int, n: int, delta: float = 0.05) -> float:
    """Exact one-sided Clopper-Pearson upper confidence bound for k/n at level 1-delta."""
    if n <= 0:
        return 1.0
    if k >= n:
        return 1.0
    # Upper 1 - delta bound is the (1 - delta) quantile of Beta(k + 1, n - k)
    return float(beta_dist.ppf(1.0 - delta, k + 1, n - k))


def hoeffding_ucb(k: int, n: int, delta: float = 0.05) -> float:
    """Hoeffding one-sided upper confidence bound for bounded [0,1] miss indicator."""
    if n <= 0:
        return 1.0
    mean = k / n
    rad = math.sqrt(math.log(1.0 / delta) / (2.0 * n))
    return float(min(1.0, mean + rad))


def evaluate_risk_control(
    target_risk_alpha: float = 0.15,
    delta: float = 0.05,
) -> dict[str, Any]:
    """Run Conformal Risk Control threshold selection on ``val`` and audit on ``test``."""
    cal_records = load_split("val")
    test_records = load_split("test")

    def _score_split(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        scored = []
        for rec in records:
            res = match_names_multilingual(rec["name1"], rec["name2"])
            scored.append({
                "label": rec["label"],
                "score": res["similarity_score"],
                "verdict": res["verdict"],
            })
        return scored

    cal_scored = _score_split(cal_records)
    test_scored = _score_split(test_records)

    cal_pos = [r for r in cal_scored if r["label"] == "match"]
    cal_neg = [r for r in cal_scored if r["label"] == "non_match"]
    test_pos = [r for r in test_scored if r["label"] == "match"]
    test_neg = [r for r in test_scored if r["label"] == "non_match"]

    # Candidate alert thresholds (pairs scoring >= tau trigger match/review alert;
    # pairs scoring < tau are missed matches if label == 'match').
    candidate_thresholds = [90, 85, 80, 75, 70, 65, 62, 58, 55, 50, 45, 40]
    sweep: list[dict[str, Any]] = []

    selected_tau: int | None = None
    for tau in candidate_thresholds:
        cal_fn = sum(1 for r in cal_pos if r["score"] < tau)
        cal_fnr = cal_fn / len(cal_pos) if cal_pos else 1.0
        # Conformal Risk Control finite-sample correction: (cal_fn + 1) / (n_cal + 1)
        crc_risk = (cal_fn + 1) / (len(cal_pos) + 1) if cal_pos else 1.0
        cal_ucb = clopper_pearson_ucb(cal_fn, len(cal_pos), delta=delta)

        test_fn = sum(1 for r in test_pos if r["score"] < tau)
        test_fp = sum(1 for r in test_neg if r["score"] >= tau)
        test_fnr = test_fn / len(test_pos) if test_pos else 1.0
        test_fpr = test_fp / len(test_neg) if test_neg else 0.0
        test_ucb = clopper_pearson_ucb(test_fn, len(test_pos), delta=delta)
        review_vol = sum(1 for r in test_scored if tau <= r["score"] < 82)
        alert_vol = sum(1 for r in test_scored if r["score"] >= tau)

        sweep.append({
            "threshold": tau,
            "cal_fn": cal_fn,
            "cal_fnr": round(cal_fnr, 4),
            "cal_crc_risk": round(crc_risk, 4),
            "cal_cp_ucb": round(cal_ucb, 4),
            "test_fn": test_fn,
            "test_fnr": round(test_fnr, 4),
            "test_cp_ucb": round(test_ucb, 4),
            "test_fp": test_fp,
            "test_fpr": round(test_fpr, 4),
            "manual_review_volume": review_vol,
            "total_alerts": alert_vol,
            "manual_review_rate": round(review_vol / len(test_scored), 4) if test_scored else 0.0,
        })

        # Select highest threshold whose 1-delta Clopper-Pearson UCB <= target_risk_alpha
        if selected_tau is None and cal_ucb <= target_risk_alpha:
            selected_tau = tau

    # Fallback if target risk is stricter than the lowest threshold achieves
    target_achievable = selected_tau is not None
    if selected_tau is None:
        selected_row = sweep[-1]
        selected_tau = selected_row["threshold"]
    else:
        selected_row = next(r for r in sweep if r["threshold"] == selected_tau)

    test_fn_sel = selected_row["test_fn"]
    n_test_pos = len(test_pos)

    return {
        "certification_status": "preliminary_experimental_not_certified",
        "risk_definition": (
            "False-Negative Rate (FNR) on assumed-positive pairs: fraction of positive "
            "matches scoring below alert threshold tau."
        ),
        "method": "Conformal Risk Control (finite-sample calibration) + Clopper-Pearson UCB",
        "confidence_level": round(1.0 - delta, 4),
        "delta": delta,
        "target_risk_alpha": target_risk_alpha,
        "target_achievable_on_calibration": target_achievable,
        "selected_threshold": selected_tau,
        "calibration_sample_size": len(cal_pos),
        "calibration_total_pairs": len(cal_scored),
        "test_positive_sample_size": n_test_pos,
        "test_negative_sample_size": len(test_neg),
        "test_total_pairs": len(test_scored),
        "observed_miss_rate_test": selected_row["test_fnr"],
        "clopper_pearson_ucb_test": round(
            clopper_pearson_ucb(test_fn_sel, n_test_pos, delta=delta), 4
        ),
        "hoeffding_ucb_test": round(
            hoeffding_ucb(test_fn_sel, n_test_pos, delta=delta), 4
        ),
        "observed_false_alert_rate_test": selected_row["test_fpr"],
        "manual_review_volume_test": selected_row["manual_review_volume"],
        "threshold_sweep": sweep,
        "assumptions": [
            "Calibration and test splits are partitioned by entity_id with zero entity overlap.",
            "Exchangeability is assumed within the synthetic Name Atlas distribution.",
            "Labels are synthetic_assumed rather than verified real-world sanctions ground truth.",
        ],
        "limitations": [
            "Preliminary experimental risk control on synthetic data; NOT a certified production guarantee.",
            "Real-world screening traffic may exhibit domain shift across scripts, typos, and aliases.",
            f"Minimum achievable FNR at tau=40 on test is {sweep[-1]['test_fnr']:.4f}; "
            "remaining misses come from unmapped cross-script non-Latin pairs.",
        ],
    }
