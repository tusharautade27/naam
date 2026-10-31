import unicodedata

from rapidfuzz.fuzz import ratio


def normalize_name(name: str) -> str:
    """Normalize Unicode, casing and whitespace for comparison."""
    normalized = unicodedata.normalize("NFC", name)
    normalized = normalized.casefold()
    return " ".join(normalized.split())


def match_names(original_name: str, candidate_name: str) -> dict:
    """Compare two names using a baseline string similarity method."""

    original = normalize_name(original_name)
    candidate = normalize_name(candidate_name)

    if not original or not candidate:
        raise ValueError("Both names must contain non-whitespace characters.")

    score = round(ratio(original, candidate))

    if original == candidate:
        verdict = "exact_match"
        reason = "Both names are identical after normalization."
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
        "method": "unicode_normalization_and_rapidfuzz",
        "reasons": [reason],
    }
