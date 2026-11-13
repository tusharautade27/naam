
from app.evaluation.evaluator import evaluate_dataset
from app.evaluation.metrics import calculate_metrics


def test_evaluation_dataset_returns_results():
    report = evaluate_dataset()

    assert report["overall"]["total"] == 150
    assert len(report["results"]) == 150


def test_evaluation_contains_all_categories():
    report = evaluate_dataset()

    expected_categories = {
        "latin",
        "devanagari",
        "cross_script",
        "spelling_variation",
        "different_names",
    }

    assert set(report["by_category"].keys()) == expected_categories


def test_metrics_calculation():
    results = [
        {"label": "match", "predicted_label": "match"},
        {"label": "match", "predicted_label": "non_match"},
        {"label": "non_match", "predicted_label": "match"},
        {"label": "non_match", "predicted_label": "non_match"},
    ]

    metrics = calculate_metrics(results)

    assert metrics["true_positive"] == 1
    assert metrics["true_negative"] == 1
    assert metrics["false_positive"] == 1
    assert metrics["false_negative"] == 1
    assert metrics["precision"] == 0.5
    assert metrics["recall"] == 0.5
    assert metrics["f1_score"] == 0.5


def test_manual_review_is_counted_separately():
    results = [
        {"label": "match", "predicted_label": "manual_review"},
    ]

    metrics = calculate_metrics(results)

    assert metrics["manual_review"] == 1
    assert metrics["true_positive"] == 0
    assert metrics["false_negative"] == 0


def test_empty_dataset():
    report = evaluate_dataset([])

    assert report["overall"]["total"] == 0
    assert report["overall"]["f1_score"] == 0.0
    assert report["by_category"] == {}
