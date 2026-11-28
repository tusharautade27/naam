import unicodedata

from rapidfuzz.fuzz import ratio

from app.matching.part_matching import align_parts
from app.matching.transliteration import (
    detect_script,
    generate_devanagari_latin_candidates,
)

# Characters removed outright (join the surrounding letters): apostrophes and
# periods, e.g. "O'Brien" -> "obrien", "R. K." -> "r k".
_DELETED_PUNCTUATION = set("'\u2019\u02bc\u0060.\u00b4")
# Invisible formatting characters that never carry name information.
_INVISIBLE = {"\u200b", "\u200c", "\u200d", "\ufeff", "\u00ad"}


def normalize_name(name: str) -> str:
    """Normalize Unicode, case, punctuation and whitespace for comparison.

    Combining marks (for example Devanagari vowel signs) are preserved.
    Apostrophes and periods are removed; other punctuation and symbols
    (commas, hyphens, slashes, ...) separate name parts.
    """
    normalized = unicodedata.normalize("NFKC", name).casefold()

    cleaned = []
    for character in normalized:
        if character in _INVISIBLE or character in _DELETED_PUNCTUATION:
            continue
        if unicodedata.category(character)[0] in ("P", "S"):
            cleaned.append(" ")
        else:
            cleaned.append(character)

    return " ".join("".join(cleaned).split())


def _cross_script_similarity(
    original_name: str,
    candidate_name: str,
    original_script: str,
    candidate_script: str,
) -> dict | None:
    """Compare Latin and Devanagari names using transliteration evidence."""
    scripts = {original_script, candidate_script}

    if scripts != {"Latin", "Devanagari"}:
        return None

    devanagari_name = (
        original_name
        if original_script == "Devanagari"
        else candidate_name
    )
    latin_name = (
        original_name
        if original_script == "Latin"
        else candidate_name
    )

    transliteration = generate_devanagari_latin_candidates(
        devanagari_name
    )

    normalized_latin = normalize_name(latin_name)

    comparisons = [
        (
            round(ratio(normalized_latin, normalize_name(value))),
            value,
        )
        for value in transliteration["candidates"]
    ]

    best_score, best_candidate = max(
        comparisons,
        key=lambda item: item[0],
    )

    return {
        "similarity_score": best_score,
        "transliterated_name": transliteration["transliterated_name"],
        "matched_candidate": best_candidate,
        "transliteration_scheme": transliteration[
            "transliteration_scheme"
        ],
        "source_script": transliteration["source_script"],
        "target_script": transliteration["target_script"],
        "candidate_generation_truncated": transliteration[
            "candidate_generation_truncated"
        ],
    }


def match_names(original_name: str, candidate_name: str) -> dict:
    """Compare names using normalization and cross-script evidence."""
    original = normalize_name(original_name)
    candidate = normalize_name(candidate_name)

    if not original or not candidate:
        raise ValueError(
            "Both names must contain at least one letter or number."
        )

    original_script = detect_script(original_name)
    candidate_script = detect_script(candidate_name)

    evidence = _cross_script_similarity(
        original_name,
        candidate_name,
        original_script,
        candidate_script,
    )

    if evidence is not None:
        score = evidence["similarity_score"]
        method = "devanagari_itrans_transliteration_and_rapidfuzz"
    else:
        score = round(ratio(original, candidate))
        method = "unicode_normalization_and_rapidfuzz"

    alignment = align_parts(original, candidate)
    cross_pairs = [
        pair for pair in alignment["pairs"] if "matched_candidate" in pair
    ]
    multi_part = len(original.split()) > 1 or len(candidate.split()) > 1

    # Part-level alignment handles name order and per-part transliteration.
    # It is used only when it gives stronger evidence than whole-string
    # comparison, so single-name behaviour is unchanged.
    if multi_part and alignment["score"] > score:
        score = alignment["score"]
        method = (
            "part_alignment_with_transliteration"
            if cross_pairs
            else "part_alignment_and_rapidfuzz"
        )
        if cross_pairs:
            evidence = _alignment_evidence(alignment, cross_pairs)

    if evidence is None and cross_pairs:
        evidence = _alignment_evidence(alignment, cross_pairs)

    all_parts_equivalent = (
        alignment["fully_aligned"]
        and bool(alignment["pairs"])
        and all(p["similarity_score"] == 100 for p in alignment["pairs"])
    )

    if original == candidate:
        verdict = "exact_match"
        reason = "Both names are identical after normalization."
    elif all_parts_equivalent and alignment["order_changed"]:
        verdict = "possible_match"
        reason = (
            "All name parts match, but in a different order. "
            "Human review is required to assess identity."
        )
    elif evidence is not None and score == 100:
        verdict = "possible_match"
        reason = (
            "The names have an exact transliteration candidate match. "
            "Human review is required to assess identity."
        )
    elif evidence is not None and score >= 60:
        verdict = "manual_review"
        reason = (
            "The cross-script names have partial transliteration similarity. "
            "Human review is required."
        )
    elif evidence is not None:
        verdict = "no_match"
        reason = "The cross-script names have low transliteration similarity."
    elif score >= 85:
        verdict = "possible_match"
        reason = "The names have high string similarity."
    elif score >= 60:
        verdict = "manual_review"
        reason = "The names have moderate string similarity."
    else:
        verdict = "no_match"
        reason = "The names have low string similarity."

    # One name fully contained in the other (e.g. a missing surname) is a
    # common partial-record pattern; route it to review instead of rejecting.
    one_side_contained = (
        bool(alignment["pairs"])
        and all(p["similarity_score"] == 100 for p in alignment["pairs"])
        and (
            not alignment["unmatched_original"]
            or not alignment["unmatched_candidate"]
        )
    )
    if verdict == "no_match" and one_side_contained:
        verdict = "manual_review"
        reason = (
            "All parts of one name match the other name, but the other name "
            "has additional parts. Human review is required."
        )

    return {
        "original_name": original_name,
        "candidate_name": candidate_name,
        "normalized_original": original,
        "normalized_candidate": candidate,
        "similarity_score": score,
        "verdict": verdict,
        "method": method,
        "reasons": [reason],
        "detected_scripts": {
            "original": original_script,
            "candidate": candidate_script,
        },
        "transliteration_evidence": evidence,
        "alignment": alignment,
    }


def _alignment_evidence(
    alignment: dict,
    cross_pairs: list[dict],
) -> dict:
    """Summarise per-part transliteration evidence in the evidence shape."""
    ordered = sorted(cross_pairs, key=lambda pair: pair["original_index"])
    return {
        "similarity_score": round(
            sum(pair["similarity_score"] for pair in ordered) / len(ordered)
        ),
        "transliterated_name": " ".join(
            pair["transliterated_name"] for pair in ordered
        ),
        "matched_candidate": " ".join(
            pair["matched_candidate"] for pair in ordered
        ),
        "transliteration_scheme": "ITRANS",
        "source_script": "Devanagari",
        "target_script": "Latin",
        "candidate_generation_truncated": any(
            pair["candidate_generation_truncated"] for pair in ordered
        ),
    }
