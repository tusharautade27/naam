"""Adjudicator Agent — Evidence-grounded candidate investigation.

Responsibilities:
- Investigates retrieved or submitted candidate name pairs.
- Combines six-script part alignment, transliteration evidence, Linguist
  structural analysis, and optional corroborating metadata (DOB, location, aliases).
- Computes counterfactual checks from actual observed inputs.
- Never invents evidence and NEVER makes automated final identity or sanctions
  decisions; ``human_approval_required`` is always True.
"""

from __future__ import annotations

from typing import Any

from app.agents.linguist.linguist import analyze_name_pair_linguistics
from app.agents.retriever.encoder import CrossScriptEncoder
from app.matching.multilingual_matcher import match_names_multilingual
from app.matching.name_matcher import normalize_name


def _compare_dates(dob1: str | None, dob2: str | None) -> dict[str, Any]:
    d1 = (dob1 or "").strip()
    d2 = (dob2 or "").strip()
    if not d1 or not d2:
        return {"status": "missing", "detail": "Date of birth missing on one or both records."}
    if d1 == d2:
        return {"status": "exact_match", "detail": f"Exact DOB match ({d1})."}
    y1, y2 = d1[:4], d2[:4]
    if y1.isdigit() and y1 == y2:
        return {
            "status": "partial_year_match",
            "detail": f"Birth year matches ({y1}), full date differs ({d1} vs {d2}).",
        }
    return {"status": "conflict", "detail": f"Dates of birth conflict ({d1} vs {d2})."}


def _compare_locations(loc1: str | None, loc2: str | None) -> dict[str, Any]:
    l1 = normalize_name(loc1 or "")
    l2 = normalize_name(loc2 or "")
    if not l1 or not l2:
        return {"status": "missing", "detail": "Location/country missing on one or both records."}
    if l1 == l2 or l1 in l2 or l2 in l1:
        return {"status": "match", "detail": f"Location/country aligns ({loc1} ~ {loc2})."}
    return {"status": "mismatch", "detail": f"Locations differ ({loc1} vs {loc2})."}


def _compare_aliases(
    orig_name: str,
    cand_name: str,
    orig_aliases: list[str] | None,
    cand_aliases: list[str] | None,
) -> dict[str, Any]:
    a_orig = [a.strip() for a in (orig_aliases or []) if a and a.strip()]
    a_cand = [a.strip() for a in (cand_aliases or []) if a and a.strip()]
    if not a_orig and not a_cand:
        return {"status": "missing", "detail": "No aliases supplied for corroboration."}

    best_alias_score = 0
    best_alias_pair: tuple[str, str] | None = None
    for alias in a_cand:
        res = match_names_multilingual(orig_name, alias)
        if res["similarity_score"] > best_alias_score:
            best_alias_score = res["similarity_score"]
            best_alias_pair = (orig_name, alias)
    for alias in a_orig:
        res = match_names_multilingual(alias, cand_name)
        if res["similarity_score"] > best_alias_score:
            best_alias_score = res["similarity_score"]
            best_alias_pair = (alias, cand_name)

    if best_alias_score >= 82 and best_alias_pair:
        return {
            "status": "alias_match",
            "score": best_alias_score,
            "detail": f"Supplied alias match: '{best_alias_pair[0]}' ~ '{best_alias_pair[1]}' ({best_alias_score}%).",
        }
    return {
        "status": "no_alias_match",
        "score": best_alias_score,
        "detail": "Supplied aliases did not strengthen the match.",
    }


def adjudicate_pair(
    original_name: str,
    candidate_name: str,
    original_dob: str | None = None,
    candidate_dob: str | None = None,
    original_location: str | None = None,
    candidate_location: str | None = None,
    original_aliases: list[str] | None = None,
    candidate_aliases: list[str] | None = None,
    encoder: CrossScriptEncoder | None = None,
) -> dict[str, Any]:
    """Produce an evidence-grounded Adjudicator investigation for human reviewers."""
    match_res = match_names_multilingual(original_name, candidate_name)
    linguistics = analyze_name_pair_linguistics(original_name, candidate_name)
    enc = encoder or CrossScriptEncoder.load()
    emb_cosine = round(enc.cosine_similarity(original_name, candidate_name), 4)

    dob_check = _compare_dates(original_dob, candidate_dob)
    loc_check = _compare_locations(original_location, candidate_location)
    alias_check = _compare_aliases(
        original_name, candidate_name, original_aliases, candidate_aliases
    )

    supporting: list[str] = []
    conflicting: list[str] = []
    missing_info: list[str] = []

    name_score = match_res["similarity_score"]
    alignment = match_res["alignment"]

    if name_score >= 85:
        supporting.append(
            f"High name similarity score ({name_score}%) across scripts "
            f"({match_res['detected_scripts']['original']} vs "
            f"{match_res['detected_scripts']['candidate']})."
        )
    elif name_score >= 60:
        supporting.append(
            f"Moderate name similarity ({name_score}%) requiring closer inspection."
        )
    else:
        conflicting.append(f"Low overall name similarity score ({name_score}%).")

    if match_res["transliteration_evidence"]:
        te = match_res["transliteration_evidence"]
        supporting.append(
            f"Transliteration bridge: '{te['romanized_original']}' vs '{te['romanized_candidate']}' "
            f"(schemes: {', '.join(te['schemes'])})."
        )

    if alignment["pairs"]:
        matched_summary = ", ".join(
            f"{p['original_part']}↔{p['candidate_part']} ({p['similarity_score']}%)"
            for p in alignment["pairs"]
        )
        supporting.append(f"Aligned name parts: {matched_summary}.")

    if alignment["unmatched_original"]:
        conflicting.append(
            f"Unmatched original part(s): {', '.join(alignment['unmatched_original'])}."
        )
    if alignment["unmatched_candidate"]:
        conflicting.append(
            f"Unmatched candidate part(s): {', '.join(alignment['unmatched_candidate'])}."
        )

    if match_res["homoglyph_detected"]:
        conflicting.append(
            "Mixed-script homoglyph/confusable characters detected; verify source integrity."
        )

    if linguistics["initial_expansions_matched"]:
        for exp in linguistics["initial_expansions_matched"]:
            supporting.append(
                f"Initial '{exp['initial'].upper()}' is compatible with '{exp['candidate_expansion']}'."
            )

    # Metadata corroboration (only observed values, never invented)
    if dob_check["status"] in ("exact_match", "partial_year_match"):
        supporting.append(dob_check["detail"])
    elif dob_check["status"] == "conflict":
        conflicting.append(dob_check["detail"])
    else:
        missing_info.append(dob_check["detail"])

    if loc_check["status"] == "match":
        supporting.append(loc_check["detail"])
    elif loc_check["status"] == "mismatch":
        conflicting.append(loc_check["detail"])
    else:
        missing_info.append(loc_check["detail"])

    if alias_check["status"] == "alias_match":
        supporting.append(alias_check["detail"])
    elif alias_check["status"] == "missing":
        missing_info.append(alias_check["detail"])

    # Counterfactual checks derived strictly from actual input transformations
    counterfactuals: list[str] = []
    if alignment["order_changed"]:
        counterfactuals.append(
            "Counterfactual (order invariance): Reordering tokens accounts for the "
            f"position swap while preserving {name_score}% part similarity."
        )
    if alignment["unmatched_original"] or alignment["unmatched_candidate"]:
        core_avg = round(
            sum(p["similarity_score"] for p in alignment["pairs"]) / len(alignment["pairs"])
        ) if alignment["pairs"] else 0
        counterfactuals.append(
            f"Counterfactual (unmatched part dropped): If unmatched tokens were secondary/middle "
            f"names, aligned core parts alone score {core_avg}%."
        )
    if linguistics["initial_expansions_matched"]:
        counterfactuals.append(
            "Counterfactual (initial expansion): Expanding the matched initial to the full "
            "candidate token is plausible, but remains ambiguous because other names share that initial."
        )
    if dob_check["status"] == "missing" or loc_check["status"] == "missing":
        counterfactuals.append(
            "Counterfactual (corroboration): Name similarity alone cannot confirm identity; "
            "supplying matching DOB and country/jurisdiction is required to escalate or clear."
        )
    if dob_check["status"] == "conflict":
        counterfactuals.append(
            "Counterfactual (DOB conflict): Even with high name similarity, conflicting DOB "
            "strongly weighs against same-person identity unless a data-entry error is verified."
        )

    # Compute bounded confidence score (0.0 - 1.0) explicitly marked heuristic
    base_conf = (0.75 * (name_score / 100.0)) + (0.25 * max(0.0, emb_cosine))
    if dob_check["status"] == "exact_match":
        base_conf = min(0.95, base_conf + 0.12)
    elif dob_check["status"] == "conflict":
        base_conf = max(0.05, base_conf - 0.30)
    if loc_check["status"] == "match":
        base_conf = min(0.95, base_conf + 0.05)
    elif loc_check["status"] == "mismatch":
        base_conf = max(0.05, base_conf - 0.10)
    confidence = round(float(min(0.98, max(0.02, base_conf))), 4)

    # Adjudicator verdict (advisory triage only, NEVER final automated decision)
    if dob_check["status"] == "conflict" and name_score < 95:
        verdict = "review_likely_non_match"
        guidance = (
            "Dates of birth conflict despite spelling/transliteration similarity. "
            "Human analyst should verify DOB accuracy before clearing."
        )
    elif name_score >= 82 or alias_check["status"] == "alias_match":
        verdict = "escalate_for_human_review"
        guidance = (
            "Strong name or alias evidence found. Mandatory human approval required "
            "with secondary identifiers (DOB, passport/ID, jurisdiction) before any action."
        )
    elif match_res["verdict"] == "manual_review" or name_score >= 60:
        verdict = "manual_review_inconclusive"
        guidance = (
            "Partial or ambiguous evidence (spelling variation, initial, or missing parts). "
            "Obtain missing corroborating attributes and complete human review."
        )
    else:
        verdict = "review_likely_non_match"
        guidance = (
            "Low name similarity and no corroborating alias match. "
            "Confirm whether any unlinked transliteration or secondary record exists."
        )

    return {
        "verdict": verdict,
        "human_approval_required": True,
        "recommended_action": "manual_review",
        "confidence": confidence,
        "confidence_basis": "heuristic_name_and_metadata_evidence",
        "embedding_cosine": emb_cosine,
        "screening": match_res,
        "linguist": linguistics,
        "metadata_checks": {
            "dob": dob_check,
            "location": loc_check,
            "aliases": alias_check,
        },
        "supporting_evidence": supporting,
        "conflicting_evidence": conflicting,
        "missing_information": missing_info,
        "counterfactual_checks": counterfactuals,
        "explanation": match_res["reasons"][0],
        "review_guidance": guidance,
    }
