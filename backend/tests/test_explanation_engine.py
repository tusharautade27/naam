import pytest

from app.matching.explanation_engine import explain_name_match


def test_identical_names_all_parts_match():
    result = explain_name_match("Rahul Sharma", "Rahul Sharma")

    assert result["similarity_score"] == 100
    assert result["common_parts"] == ["rahul", "sharma"]
    assert result["missing_parts"] == []
    assert result["additional_parts"] == []
    assert result["explanation"] == "All name parts match."


def test_spelling_variation_is_reported_for_review():
    result = explain_name_match("Rahul Sharma", "Rahul Sharm")

    assert len(result["spelling_differences"]) == 1
    assert result["spelling_differences"][0]["original_part"] == "sharma"
    assert "Check the spelling differences" in result["review_guidance"]


def test_different_names_have_no_common_parts():
    result = explain_name_match("Rahul Sharma", "Amit Kumar")

    assert result["common_parts"] == []
    assert "substantially different" in result["explanation"]


def test_missing_name_part_is_reported():
    result = explain_name_match("Rahul Sharma", "Rahul")

    assert "sharma" in result["missing_parts"]


def test_name_order_change_is_detected():
    result = explain_name_match("Rahul Sharma", "Sharma Rahul")

    assert result["name_order_changed"] is True
    assert "order is different" in result["explanation"]


@pytest.mark.parametrize(
    ("original", "candidate"),
    [
        ("Rahul Sharma", "Rahul Sharma"),
        ("Rahul Sharma", "Amit Kumar"),
        ("Rahul Sharma", "राहुल शर्मा"),
        ("Rahul Sharma", "Rahul"),
    ],
)
def test_never_returns_automated_identity_decision(original, candidate):
    result = explain_name_match(original, candidate)

    assert result["recommendation"] == "manual_review"
    assert "risk_level" not in result
    assert result["assessment_type"] == "heuristic_not_an_identity_decision"
    assert "Human review is required" in result["review_guidance"]


def test_cross_script_explanation_uses_transliteration_evidence():
    result = explain_name_match("Rahul Sharma", "राहुल शर्मा")

    assert result["common_parts"] == ["rahul", "sharma"]
    assert result["missing_parts"] == []
    assert result["additional_parts"] == []
    assert len(result["transliteration_matches"]) == 2
    assert "through transliteration" in result["explanation"]
    assert result["detected_scripts"] == {
        "original": "Latin",
        "candidate": "Devanagari",
    }


def test_cross_script_reverse_direction_and_order_change():
    result = explain_name_match("शर्मा राहुल", "Rahul Sharma")

    assert result["name_order_changed"] is True
    assert result["missing_parts"] == []
    assert len(result["transliteration_matches"]) == 2


@pytest.mark.parametrize(
    ("original", "candidate"),
    [
        ("   ", "Rahul Sharma"),
        ("Rahul Sharma", "   "),
        ("!!!", "Rahul"),
    ],
)
def test_empty_names_are_rejected(original, candidate):
    with pytest.raises(ValueError):
        explain_name_match(original, candidate)


def test_mixed_direct_and_transliterated_matches_use_accurate_explanation():
    result = explain_name_match("Tushar शर्मा", "Tushar Sharma")

    assert len(result["transliteration_matches"]) == 1
    assert "through transliteration" not in result["explanation"]
    assert "All name parts match" in result["explanation"]


def test_recommendation_remains_manual_review_for_mixed_script_matches():
    result = explain_name_match("Tushar शर्मा", "Tushar Sharma")

    assert result["recommendation"] == "manual_review"
    assert "Human review is required" in result["review_guidance"]
