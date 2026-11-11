import unicodedata

from rapidfuzz.fuzz import ratio

from app.matching.transliteration import (
    detect_script,
    generate_devanagari_latin_candidates,
)


def normalize_name(name: str) -> str:
    """Normalize Unicode, casing and whitespace for comparison."""
    normalized = unicodedata.normalize("NFC", name)
    normalized = normalized.casefold()
    return " ".join(normalized.split())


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
        raise ValueError("Both names must contain non-whitespace characters.")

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

    if original == candidate:
        verdict = "exact_match"
        reason = "Both names are identical after normalization."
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
    }
