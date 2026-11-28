"""CLI script to run full Name Atlas, Retriever, Adversary, Risk, and Fairness evaluation."""

import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.agents.retriever.trainer import train_contrastive_retriever
from app.evaluation.comprehensive import run_comprehensive_evaluation

if __name__ == "__main__":
    train_contrastive_retriever()
    report = run_comprehensive_evaluation(save_report=True, run_retraining_cycle=True)
    summary = {
        "total_pairs": report["dataset_statistics"]["total_pairs"],
        "baselines_f1": {
            m: v["overall"]["f1"]
            for m, v in report["baselines_test"]["methods"].items()
        },
        "retriever_trained": {
            k: report["retriever_trained_test"][k]
            for k in ("recall_at_1", "recall_at_5", "recall_at_10", "mrr", "p95_latency_ms")
        },
        "adversary": {
            "before_asr": report["adversary_red_team"]["overall_before_asr"],
            "after_asr": report["adversary_red_team"]["overall_after_asr"],
            "retraining": report["adversary_red_team"]["retraining_cycle"],
        },
        "risk_control": {
            "selected_threshold": report["risk_control"]["selected_threshold"],
            "observed_miss_rate_test": report["risk_control"]["observed_miss_rate_test"],
            "clopper_pearson_ucb_test": report["risk_control"]["clopper_pearson_ucb_test"],
        },
        "fairness_after_fpr_gap": report["fairness_audit"]["after_mitigation"]["fpr_gap"],
        "performance": report["performance"],
    }
    print(json.dumps(summary, indent=2))
