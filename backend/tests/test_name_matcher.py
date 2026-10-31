import pytest

from app.matching.name_matcher import match_names, normalize_name


def test_normalize_name():
    assert normalize_name("  Tushar   Autade  ") == "tushar autade"


def test_case_insensitive_exact_match():
    result = match_names("Tushar", "tushar")
    assert result["verdict"] == "exact_match"
    assert result["similarity_score"] == 100


def test_whitespace_normalization():
    result = match_names("Mohamed   Ali", "mohamed ali")
    assert result["verdict"] == "exact_match"


def test_similar_names():
    result = match_names("Mohamed Ali", "Mohamed Aly")
    assert result["verdict"] == "possible_match"


def test_different_names():
    result = match_names("Tushar", "Alexander")
    assert result["verdict"] == "no_match"


def test_empty_names_are_rejected():
    with pytest.raises(ValueError):
        match_names("   ", "Tushar")
