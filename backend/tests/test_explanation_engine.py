
import pytest

from app.matching.explanation_engine import explain_name_match


def test_identical_names_have_low_risk():
    result = explain_name_match("Rahul Sharma", "Rahul Sharma")

    assert result["similarity_score"] == 100
    assert result["risk_level"] == "low"
    assert result["recommendation"] == "accept"
    assert result["common_parts"] == ["rahul", "sharma"]


def test_spelling_variation_requires_manual_review():
    result = explain_name_match("Rahul Sharma", "Rahul Sharm")

    assert result["risk_level"] == "medium"
    assert result["recommendation"] == "manual_review"
    assert len(result["spelling_differences"]) == 1


def test_different_names_are_high_risk():
    result = explain_name_match("Rahul Sharma", "Amit Kumar")

    assert result["risk_level"] == "high"
    assert result["recommendation"] == "reject"


def test_missing_name_part_is_reported():
    result = explain_name_match("Rahul Sharma", "Rahul")

    assert "sharma" in result["missing_parts"]


def test_name_order_change_is_detected():
    result = explain_name_match("Rahul Sharma", "Sharma Rahul")

    assert result["name_order_changed"] is True
    assert result["risk_level"] == "low"


@pytest.mark.parametrize(
    "original,candidate",
    [
        ("   ", "Rahul Sharma"),
        ("Rahul Sharma", "   "),
    ],
)
def test_empty_names_are_rejected(original, candidate):
    with pytest.raises(ValueError):
        explain_name_match(original, candidate)
