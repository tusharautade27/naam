import pytest

from app.matching.name_matcher import match_names, normalize_name
from app.matching.part_matching import align_parts, compare_parts


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("  Rahul   SHARMA ", "rahul sharma"),
        ("O'Brien", "obrien"),
        ("O’Brien", "obrien"),
        ("Sharma, Rahul", "sharma rahul"),
        ("Mary-Ann", "mary ann"),
        ("R. K. Sharma", "r k sharma"),
        ("Ｒａｈｕｌ", "rahul"),
        ("Rahul​ Sharma", "rahul sharma"),
        ("राहुल शर्मा", "राहुल शर्मा"),
        ("राहुल।", "राहुल"),
    ],
)
def test_normalize_name_handles_case_punctuation_and_unicode(raw, expected):
    assert normalize_name(raw) == expected


def test_devanagari_vowel_signs_survive_normalization():
    assert normalize_name("तुषार") == "तुषार"


@pytest.mark.parametrize("value", ["!!!", "...", "  - , ", "​"])
def test_punctuation_only_names_are_rejected(value):
    with pytest.raises(ValueError):
        match_names(value, "Rahul")


def test_punctuation_difference_is_an_exact_normalized_match():
    result = match_names("O'Brien", "OBrien")

    assert result["verdict"] == "exact_match"


def test_name_order_variation_same_script():
    result = match_names("Rahul Sharma", "Sharma Rahul")

    assert result["verdict"] == "possible_match"
    assert result["verdict"] != "exact_match"
    assert result["alignment"]["order_changed"] is True
    assert "different order" in result["reasons"][0]


def test_comma_separated_surname_first_is_handled():
    result = match_names("Sharma, Rahul", "Rahul Sharma")

    assert result["verdict"] == "possible_match"


@pytest.mark.parametrize(
    ("original", "candidate"),
    [
        ("Rahul Sharma", "राहुल शर्मा"),
        ("राहुल शर्मा", "Rahul Sharma"),
        ("Rahul Sharma", "शर्मा राहुल"),
        ("शर्मा राहुल", "Rahul Sharma"),
        ("Amit Kumar", "अमित कुमार"),
    ],
)
def test_multi_part_cross_script_both_directions_and_order(original, candidate):
    result = match_names(original, candidate)

    assert result["similarity_score"] == 100
    assert result["verdict"] == "possible_match"
    assert result["transliteration_evidence"] is not None
    assert result["method"] == "part_alignment_with_transliteration"
    assert result["alignment"]["fully_aligned"] is True


def test_cross_script_evidence_lists_matched_candidates_per_part():
    result = match_names("Rahul Sharma", "राहुल शर्मा")

    assert result["transliteration_evidence"]["matched_candidate"] == (
        "rahul sharma"
    )


def test_unrelated_multi_part_cross_script_names_do_not_match():
    result = match_names("Rahul Sharma", "अमित कुमार")

    assert result["verdict"] == "no_match"


def test_single_part_behaviour_is_unchanged():
    result = match_names("Tushar", "तुषार")

    assert result["method"] == "devanagari_itrans_transliteration_and_rapidfuzz"
    assert result["verdict"] == "possible_match"


def test_missing_part_is_not_upgraded_by_alignment():
    result = match_names("Rahul Sharma", "Rahul")

    assert result["verdict"] == "manual_review"
    assert result["alignment"]["unmatched_original"] == ["sharma"]


def test_mixed_script_name_still_reports_mixed_and_aligns_parts():
    result = match_names("Tushar तुषार", "Tushar")

    assert result["detected_scripts"]["original"] == "Mixed"
    assert result["verdict"] != "exact_match"


def test_unsupported_script_never_claims_transliteration():
    result = match_names("Rahul Sharma", "راهول شارما")

    assert result["transliteration_evidence"] is None
    assert result["detected_scripts"]["candidate"] == "Other"


def test_compare_parts_reports_method():
    assert compare_parts("tushar", "तुषार")["method"] == "transliteration"
    assert compare_parts("tushar", "tushar")["method"] == "string_similarity"


def test_align_parts_pairs_greedily_without_reusing_parts():
    alignment = align_parts("rahul rahul", "rahul")

    assert len(alignment["pairs"]) == 1
    assert alignment["unmatched_original"] == ["rahul"]


def test_same_inputs_give_identical_results():
    first = match_names("Rahul Sharma", "राहुल शर्मा")
    second = match_names("Rahul Sharma", "राहुल शर्मा")

    assert first == second


def test_transliteration_evidence_score_excludes_direct_matches():
    result = match_names("Tushar शर्मा", "Tushar Sharm")

    cross_script_pairs = [
        pair
        for pair in result["alignment"]["pairs"]
        if pair["method"] == "transliteration"
    ]

    assert len(cross_script_pairs) == 1
    assert result["similarity_score"] == 96
    assert (
        result["transliteration_evidence"]["similarity_score"]
        == cross_script_pairs[0]["similarity_score"]
    )
