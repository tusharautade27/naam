"""Comprehensive reproducible evaluation across all mentor requirements."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from app.agents.adversary.red_team import run_red_team_suite
from app.agents.auditor.fairness import evaluate_fairness
from app.agents.auditor.risk_control import evaluate_risk_control
from app.agents.retriever.encoder import CrossScriptEncoder
from app.agents.retriever.index import evaluate_retriever
from app.datasets.name_atlas import compute_dataset_statistics, export_name_atlas, load_split
from app.evaluation.evaluator import evaluate_all
from app.matching.baselines import evaluate_all_baselines
from app.matching.explanation_engine import explain_name_match
from app.matching.multilingual_matcher import match_names_multilingual

REPO_ROOT = Path(__file__).resolve().parents[3]
REPORT_JSON_PATH = REPO_ROOT / "data" / "reports" / "full_evaluation_report.json"


def evaluate_explanation_quality(sample_limit: int = 50) -> dict[str, Any]:
    """Audit explanation completeness, consistency, and no-auto-decision compliance."""
    test_records = load_split("test")[:sample_limit]
    complete = 0
    manual_review_enforced = 0
    consistent_scores = 0

    for rec in test_records:
        exp = explain_name_match(rec["name1"], rec["name2"])
        has_fields = all(
            k in exp
            for k in (
                "common_parts",
                "missing_parts",
                "additional_parts",
                "spelling_differences",
                "transliteration_matches",
                "part_alignment",
                "explanation",
                "review_guidance",
            )
        )
        if has_fields and bool(exp["explanation"]) and bool(exp["review_guidance"]):
            complete += 1
        if exp["recommendation"] == "manual_review" and "risk_level" not in exp:
            manual_review_enforced += 1
        if 0 <= exp["similarity_score"] <= 100:
            consistent_scores += 1

    n = len(test_records)
    return {
        "samples_audited": n,
        "schema_completeness_rate": round(complete / n, 4) if n else 0.0,
        "manual_review_compliance_rate": round(manual_review_enforced / n, 4) if n else 0.0,
        "score_consistency_rate": round(consistent_scores / n, 4) if n else 0.0,
        "human_adjudicator_agreement": (
            "Not applicable — no external human-annotated adjudicator ground truth "
            "exists in this prototype; synthetic assumed labels only."
        ),
    }


def measure_screening_latency(sample_limit: int = 100) -> dict[str, Any]:
    """Measure P50/P95/mean single-pair multilingual screening latency on CPU."""
    test_records = load_split("test")[:sample_limit]
    latencies_ms: list[float] = []
    for rec in test_records:
        t0 = time.perf_counter()
        match_names_multilingual(rec["name1"], rec["name2"])
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

    return {
        "samples_measured": len(latencies_ms),
        "mean_latency_ms": round(float(np.mean(latencies_ms)), 3) if latencies_ms else 0.0,
        "p50_latency_ms": round(float(np.percentile(latencies_ms, 50)), 3) if latencies_ms else 0.0,
        "p95_latency_ms": round(float(np.percentile(latencies_ms, 95)), 3) if latencies_ms else 0.0,
        "cost_per_1000_checks_usd": 0.0,
        "cost_note": (
            "Local CPU execution with zero paid external API calls ($0.00/1,000 checks)."
        ),
    }


def run_comprehensive_evaluation(
    save_report: bool = True,
    run_retraining_cycle: bool = False,
) -> dict[str, Any]:
    """Run all evaluation modules and optionally persist JSON artifact."""
    dataset_stats = export_name_atlas()
    legacy_eval = evaluate_all()
    for rep in legacy_eval.values():
        rep.pop("results", None)

    baselines = evaluate_all_baselines(split="test")
    untrained_retriever = evaluate_retriever(
        split="test", encoder=CrossScriptEncoder(projection=None)
    )
    trained_retriever = evaluate_retriever(split="test", encoder=CrossScriptEncoder.load())
    adversary = run_red_team_suite(
        max_entities=15, run_retraining_cycle=run_retraining_cycle
    )
    risk_control = evaluate_risk_control(target_risk_alpha=0.15, delta=0.05)
    fairness = evaluate_fairness(split="test")
    explanation_quality = evaluate_explanation_quality(sample_limit=50)
    latency = measure_screening_latency(sample_limit=100)

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "governance_notice": (
            "All benchmark, baseline, retrieval, risk-control, and fairness numbers "
            "are computed on synthetic Name Atlas data with assumed labels. They are "
            "NOT real-world accuracy or production compliance certification."
        ),
        "dataset_statistics": dataset_stats,
        "legacy_evaluation": legacy_eval,
        "baselines_test": baselines,
        "retriever_untrained_test": untrained_retriever,
        "retriever_trained_test": trained_retriever,
        "adversary_red_team": adversary,
        "risk_control": risk_control,
        "fairness_audit": fairness,
        "explanation_quality": explanation_quality,
        "performance": latency,
    }

    if save_report:
        REPORT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
        with REPORT_JSON_PATH.open("w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)

    return report


def load_or_compute_comprehensive_evaluation() -> dict[str, Any]:
    """Load persisted evaluation report if present, else compute it on demand."""
    if REPORT_JSON_PATH.exists():
        with REPORT_JSON_PATH.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    return run_comprehensive_evaluation(save_report=True, run_retraining_cycle=True)
