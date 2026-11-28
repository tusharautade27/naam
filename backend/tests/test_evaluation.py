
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


def test_report_flags_synthetic_labels_and_lists_review_cases():
    report = evaluate_dataset()

    assert report["label_type"] == "synthetic_assumed_labels"
    assert "not verified identity ground truth" in report["label_notice"]
    assert report["manual_review_cases"] is not None
    assert sum(report["verdict_counts"].values()) == 150


def test_misclassified_cases_match_error_counts():
    report = evaluate_dataset()
    overall = report["overall"]

    assert len(report["misclassified_cases"]) == (
        overall["false_positive"] + overall["false_negative"]
    )


def test_supplementary_dataset_covers_new_categories():
    from app.evaluation.dataset import SUPPLEMENTARY_DATASET

    report = evaluate_dataset(SUPPLEMENTARY_DATASET)

    assert {"name_order", "punctuation", "cross_script_multipart",
            "multipart_different", "mixed_script"} == set(report["by_category"])
    assert report["overall"]["false_positive"] == 0
    assert report["overall"]["error_count"] == 0


def test_invalid_pair_is_counted_as_error():
    report = evaluate_dataset([
        {"name1": "!!!", "name2": "Rahul", "label": "non_match", "category": "x"}
    ])

    assert report["error_count"] == 1


def test_markdown_report_renders_both_datasets():
    from app.evaluation.report import render_markdown_report

    text = render_markdown_report()

    assert "synthetic assumed labels" in text
    assert "Benchmark dataset" in text
    assert "Supplementary dataset" in text
