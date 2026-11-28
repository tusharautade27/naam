"""Explainable matching evidence for human reviewers.

The explanation is derived from the same alignment used by ``match_names``,
so no matching work is repeated. NAAM never decides whether two records
belong to the same person: ``recommendation`` is always ``manual_review``.
"""

from app.matching.name_matcher import match_names

ASSESSMENT_TYPE = "heuristic_not_an_identity_decision"


def _explanation_text(match: dict) -> str:
    alignment = match["alignment"]
    pairs = alignment["pairs"]
    score = match["similarity_score"]
    exact = [p for p in pairs if p["similarity_score"] == 100]
    cross = bool(pairs) and all("matched_candidate" in p for p in pairs)

    if alignment["fully_aligned"] and pairs and len(exact) == len(pairs):
        text = "All name parts match"
        if cross:
            text += " through transliteration"
        if alignment["order_changed"]:
            text += ", but their order is different"
        return text + "."
    if score >= 85:
        return "The names are highly similar, but some name parts differ."
    if score >= 60:
        return "The names have moderate similarity and need human review."
    return "The names have low similarity and appear substantially different."


def _review_guidance(match: dict) -> str:
    base = (
        "Human review is required. Similarity and transliteration evidence "
        "do not establish that two records belong to the same person."
    )
    alignment = match["alignment"]
    notes = []
    if alignment["unmatched_original"] or alignment["unmatched_candidate"]:
        notes.append("Check the name parts that could not be matched.")
    if any(p["status"] in ("similar", "transliteration_similar")
           for p in alignment["pairs"]):
        notes.append("Check the spelling differences between paired parts.")
    if alignment["order_changed"]:
        notes.append("Check whether the name order reflects a different "
                     "naming convention.")
    evidence = match["transliteration_evidence"]
    if evidence and evidence["candidate_generation_truncated"]:
        notes.append("Transliteration candidates were limited, so some "
                     "spellings may not have been compared.")
    return " ".join([base, *notes])


def explain_from_match(match: dict) -> dict:
    """Build the explanation from an existing ``match_names`` result."""
    alignment = match["alignment"]
    pairs = alignment["pairs"]

    common_parts = [
        p["original_part"] for p in pairs if p["similarity_score"] == 100
    ]
    spelling_differences = [
        {
            "original_part": p["original_part"],
            "candidate_part": p["candidate_part"],
            "similarity_score": p["similarity_score"],
        }
        for p in pairs
        if p["similarity_score"] < 100
    ]
    transliteration_matches = [
        {
            "original_part": p["original_part"],
            "candidate_part": p["candidate_part"],
            "transliterated_name": p["transliterated_name"],
            "matched_candidate": p["matched_candidate"],
            "similarity_score": p["similarity_score"],
        }
        for p in pairs
        if "matched_candidate" in p
    ]

    return {
        "original_name": match["original_name"],
        "candidate_name": match["candidate_name"],
        "normalized_original": match["normalized_original"],
        "normalized_candidate": match["normalized_candidate"],
        "detected_scripts": match["detected_scripts"],
        "similarity_score": match["similarity_score"],
        "common_parts": common_parts,
        "missing_parts": alignment["unmatched_original"],
        "additional_parts": alignment["unmatched_candidate"],
        "spelling_differences": spelling_differences,
        "transliteration_matches": transliteration_matches,
        "name_order_changed": alignment["order_changed"],
        "part_alignment": pairs,
        "recommendation": "manual_review",
        "explanation": _explanation_text(match),
        "review_guidance": _review_guidance(match),
        "assessment_type": ASSESSMENT_TYPE,
    }


def explain_name_match(original_name: str, candidate_name: str) -> dict:
    """Generate explainable evidence for two names (no identity decision)."""
    return explain_from_match(match_names(original_name, candidate_name))
