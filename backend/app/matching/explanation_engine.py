
from collections import Counter

from rapidfuzz.fuzz import ratio

from app.matching.name_matcher import normalize_name


def explain_name_match(original_name: str, candidate_name: str) -> dict:
    """Generate explainable evidence and a preliminary risk assessment."""

    original = normalize_name(original_name)
    candidate = normalize_name(candidate_name)

    if not original or not candidate:
        raise ValueError("Both names must contain non-whitespace characters.")

    original_parts = original.split()
    candidate_parts = candidate.split()

    original_counts = Counter(original_parts)
    candidate_counts = Counter(candidate_parts)

    common_counts = original_counts & candidate_counts
    common_parts = list(common_counts.elements())

    missing_parts = list((original_counts - candidate_counts).elements())
    additional_parts = list((candidate_counts - original_counts).elements())

    spelling_differences = []
    unmatched_original = missing_parts.copy()
    unmatched_candidate = additional_parts.copy()

    # Find likely spelling variations between unmatched name parts.
    for original_part in missing_parts:
        if not unmatched_candidate:
            break

        best_candidate = max(
            unmatched_candidate,
            key=lambda part: ratio(original_part, part),
        )
        similarity = round(ratio(original_part, best_candidate))

        if similarity >= 60:
            spelling_differences.append({
                "original_part": original_part,
                "candidate_part": best_candidate,
                "similarity_score": similarity,
            })
            unmatched_original.remove(original_part)
            unmatched_candidate.remove(best_candidate)

    overall_score = round(ratio(original, candidate))
    same_parts = not missing_parts and not additional_parts
    order_changed = same_parts and original_parts != candidate_parts

    if same_parts:
        risk_level = "low"
        recommendation = "accept"
        explanation = (
            "All name parts match."
            if not order_changed
            else "All name parts match, but their order is different."
        )
    elif overall_score >= 85:
        risk_level = "medium"
        recommendation = "manual_review"
        explanation = "The names are highly similar, but some name parts differ."
    elif overall_score >= 60:
        risk_level = "medium"
        recommendation = "manual_review"
        explanation = "The names have moderate similarity and need human review."
    else:
        risk_level = "high"
        recommendation = "reject"
        explanation = "The names have low similarity and appear substantially different."

    return {
        "original_name": original_name,
        "candidate_name": candidate_name,
        "similarity_score": overall_score,
        "common_parts": common_parts,
        "missing_parts": unmatched_original,
        "additional_parts": unmatched_candidate,
        "spelling_differences": spelling_differences,
        "name_order_changed": order_changed,
        "risk_level": risk_level,
        "recommendation": recommendation,
        "explanation": explanation,
        "assessment_type": "heuristic_not_a_fraud_decision",
    }
