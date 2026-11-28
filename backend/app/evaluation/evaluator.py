from app.evaluation.dataset import (
    EVALUATION_DATASET,
    SUPPLEMENTARY_DATASET,
)
from app.evaluation.metrics import calculate_metrics
from app.matching.name_matcher import match_names

LABEL_NOTICE = (
    "Labels are synthetic assumed labels created for preliminary algorithm "
    "evaluation. They are not verified identity ground truth, and these "
    "results must not be read as real-world accuracy."
)


def _predicted_label(verdict: str) -> str:
    if verdict in ("exact_match", "possible_match"):
        return "match"
    if verdict == "no_match":
        return "non_match"
    return "manual_review"


def evaluate_dataset(dataset: list[dict] | None = None) -> dict:
    """Evaluate the name matching engine against a labeled dataset."""

    if dataset is None:
        dataset = EVALUATION_DATASET

    results = []

    for item in dataset:
        try:
            prediction = match_names(item["name1"], item["name2"])
            verdict = prediction["verdict"]
            results.append({
                **item,
                "predicted_label": _predicted_label(verdict),
                "similarity_score": prediction["similarity_score"],
                "verdict": verdict,
            })
        except (ValueError, KeyError) as error:
            results.append({
                **item,
                "predicted_label": "error",
                "error": str(error),
            })

    # Include all cases so errors are counted in the report.
    overall_metrics = calculate_metrics(results)

    category_metrics = {}
    for category in sorted({item["category"] for item in results}):
        category_metrics[category] = calculate_metrics(
            [item for item in results if item["category"] == category]
        )

    verdict_counts: dict[str, int] = {}
    for item in results:
        key = item.get("verdict", "error")
        verdict_counts[key] = verdict_counts.get(key, 0) + 1

    return {
        "label_type": "synthetic_assumed_labels",
        "label_notice": LABEL_NOTICE,
        "overall": overall_metrics,
        "by_category": category_metrics,
        "verdict_counts": dict(sorted(verdict_counts.items())),
        "error_count": overall_metrics["error_count"],
        "manual_review_cases": [
            item for item in results
            if item["predicted_label"] == "manual_review"
        ],
        "misclassified_cases": [
            item for item in results
            if item["predicted_label"] in ("match", "non_match")
            and item["predicted_label"] != item["label"]
        ],
        "results": results,
    }


def evaluate_all() -> dict:
    """Evaluate the 150-pair benchmark and the supplementary dataset."""
    return {
        "benchmark": evaluate_dataset(EVALUATION_DATASET),
        "supplementary": evaluate_dataset(SUPPLEMENTARY_DATASET),
    }
