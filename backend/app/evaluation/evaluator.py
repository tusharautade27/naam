
from app.matching.name_matcher import match_names
from app.evaluation.dataset import EVALUATION_DATASET
from app.evaluation.metrics import calculate_metrics


def evaluate_dataset(dataset: list[dict] | None = None) -> dict:
    """Evaluate the name matching engine against a labeled dataset."""

    if dataset is None:
        dataset = EVALUATION_DATASET

    results = []

    for item in dataset:
        try:
            prediction = match_names(
                item["name1"],
                item["name2"],
            )

            verdict = prediction["verdict"]

            if verdict in ("exact_match", "possible_match"):
                predicted_label = "match"
            elif verdict == "no_match":
                predicted_label = "non_match"
            else:
                predicted_label = "manual_review"

            results.append({
                **item,
                "predicted_label": predicted_label,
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

    categories = sorted({
        item["category"] for item in results
    })

    for category in categories:
        category_results = [
            item for item in results
            if item["category"] == category
        ]

        category_metrics[category] = calculate_metrics(
            category_results
        )

    return {
        "overall": overall_metrics,
        "by_category": category_metrics,
        "error_count": overall_metrics["error_count"],
        "results": results,
    }
