
def calculate_metrics(results: list[dict]) -> dict:
    """Calculate binary classification metrics.

    Manual-review predictions are excluded from binary metrics
    and counted separately.
    """
    true_positive = 0
    true_negative = 0
    false_positive = 0
    false_negative = 0
    manual_review = 0

    for item in results:
        expected = item["label"]
        predicted = item["predicted_label"]

        if predicted == "manual_review":
            manual_review += 1
        elif expected == "match" and predicted == "match":
            true_positive += 1
        elif expected == "non_match" and predicted == "non_match":
            true_negative += 1
        elif expected == "non_match" and predicted == "match":
            false_positive += 1
        elif expected == "match" and predicted == "non_match":
            false_negative += 1

    precision_denominator = true_positive + false_positive
    recall_denominator = true_positive + false_negative

    precision = (
        true_positive / precision_denominator
        if precision_denominator else 0.0
    )

    recall = (
        true_positive / recall_denominator
        if recall_denominator else 0.0
    )

    f1_score = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    return {
        "total": len(results),
        "true_positive": true_positive,
        "true_negative": true_negative,
        "false_positive": false_positive,
        "false_negative": false_negative,
        "manual_review": manual_review,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1_score, 4),
    }
