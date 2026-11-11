import pytest

from app.matching.name_matcher import match_names
from app.matching.transliteration import (
    detect_script,
    generate_devanagari_latin_candidates,
)


@pytest.mark.parametrize(
    ("latin", "devanagari"),
    [
        ("Tushar", "तुषार"),
        ("Rohan", "रोहन"),
        ("Mohan", "मोहन"),
        ("Shubham", "शुभम"),
        ("Rahul", "राहुल"),
        ("Sita", "सीता"),
        ("Seema", "सीमा"),
        ("Kavita", "कविता"),
        ("Sharma", "शर्मा"),
        ("Kumar", "कुमार"),
    ],
)
def test_latin_devanagari_cross_script_match(latin, devanagari):
    result = match_names(latin, devanagari)

    assert result["similarity_score"] == 100
    assert result["verdict"] == "possible_match"
    assert result["method"] == (
        "devanagari_itrans_transliteration_and_rapidfuzz"
    )
    assert result["transliteration_evidence"] is not None
    assert result["transliteration_evidence"]["matched_candidate"] == (
        latin.casefold()
    )


def test_cross_script_matching_works_in_reverse_order():
    result = match_names("तुषार", "Tushar")

    assert result["similarity_score"] == 100
    assert result["verdict"] == "possible_match"
    assert result["detected_scripts"] == {
        "original": "Devanagari",
        "candidate": "Latin",
    }


def test_cross_script_match_is_not_exact_identity_match():
    result = match_names("Tushar", "तुषार")

    assert result["verdict"] == "possible_match"
    assert result["verdict"] != "exact_match"


def test_transliteration_preserves_long_vowel_information():
    result = generate_devanagari_latin_candidates("सीमा")

    assert result["transliterated_name"] == "sImA"
    assert "seema" in result["candidates"]


def test_script_detection():
    assert detect_script("Tushar") == "Latin"
    assert detect_script("तुषार") == "Devanagari"
    assert detect_script("Tushar तुषार") == "Mixed"
    assert detect_script("123 456") == "Unknown"


def test_same_script_matching_does_not_use_transliteration():
    result = match_names("Tushar", "Tushar")

    assert result["verdict"] == "exact_match"
    assert result["transliteration_evidence"] is None
    assert result["method"] == "unicode_normalization_and_rapidfuzz"


def test_partial_cross_script_similarity_requires_manual_review():
    result = match_names("Tushar", "तुषारा")

    assert result["similarity_score"] < 100
    assert result["verdict"] == "manual_review"


def test_mixed_script_input_is_detected():
    result = match_names("Tushar तुषार", "Tushar")

    assert result["detected_scripts"]["original"] == "Mixed"
    assert result["transliteration_evidence"] is None


def test_unsupported_script_does_not_claim_transliteration():
    result = match_names("Tushar", "تشار")

    assert result["transliteration_evidence"] is None
    assert result["method"] == "unicode_normalization_and_rapidfuzz"


def test_long_vowel_candidates_are_generated():
    result = generate_devanagari_latin_candidates("सीमा")

    assert "seema" in result["candidates"]
    assert "sima" in result["candidates"]
    assert result["candidate_generation_truncated"] is False


def test_large_candidate_space_reports_truncation():
    result = generate_devanagari_latin_candidates("आ" * 9)

    assert result["candidate_generation_truncated"] is True


def test_candidate_limit_is_exposed_in_matching_evidence():
    result = match_names("a" * 9, "आ" * 9)

    assert result["transliteration_evidence"] is not None
    assert (
        result["transliteration_evidence"]["candidate_generation_truncated"]
        is True
    )

