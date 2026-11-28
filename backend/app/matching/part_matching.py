"""Name-part alignment used by matching and explanation.

Each name is split into parts (tokens). Parts are paired greedily by best
similarity, so name-order variation, missing/additional parts, spelling
variation and Latin <-> Devanagari transliteration are all handled at the
part level. The result is the single source of truth for both the screening
verdict and the explanation, so nothing is calculated twice.
"""

from functools import lru_cache

from rapidfuzz.fuzz import ratio

from app.matching.transliteration import (
    detect_script,
    generate_devanagari_latin_candidates,
)

# Minimum part-level similarity for two parts to be paired as "similar".
PART_SIMILARITY_THRESHOLD = 60

_SUPPORTED_CROSS_SCRIPT = {"Latin", "Devanagari"}


@lru_cache(maxsize=2048)
def _devanagari_candidates(part: str) -> tuple[str, tuple[str, ...], bool]:
    result = generate_devanagari_latin_candidates(part)
    return (
        result["transliterated_name"],
        tuple(result["candidates"]),
        result["candidate_generation_truncated"],
    )


def compare_parts(original_part: str, candidate_part: str) -> dict:
    """Score one pair of already-normalized name parts."""
    original_script = detect_script(original_part)
    candidate_script = detect_script(candidate_part)

    if {original_script, candidate_script} == _SUPPORTED_CROSS_SCRIPT:
        if original_script == "Devanagari":
            devanagari, latin = original_part, candidate_part
        else:
            devanagari, latin = candidate_part, original_part

        transliterated, candidates, truncated = _devanagari_candidates(
            devanagari
        )
        score, best = max(
            (round(ratio(latin, value)), value) for value in candidates
        )
        return {
            "score": score,
            "method": "transliteration",
            "cross_script": True,
            "transliterated_name": transliterated,
            "matched_candidate": best,
            "devanagari_side": (
                "original" if original_script == "Devanagari" else "candidate"
            ),
            "candidate_generation_truncated": truncated,
        }

    return {
        "score": round(ratio(original_part, candidate_part)),
        "method": "string_similarity",
        "cross_script": False,
    }


def align_parts(original: str, candidate: str) -> dict:
    """Align the parts of two normalized names.

    Returns pairs (with status), unmatched parts on each side, whether the
    matched parts appear in a different order, and an aggregate score.
    """
    original_parts = original.split()
    candidate_parts = candidate.split()

    scored = []
    for i, original_part in enumerate(original_parts):
        for j, candidate_part in enumerate(candidate_parts):
            detail = compare_parts(original_part, candidate_part)
            if detail["score"] >= PART_SIMILARITY_THRESHOLD:
                scored.append((detail["score"], i, j, detail))

    # Highest score first; ties resolved by position for determinism.
    scored.sort(key=lambda item: (-item[0], item[1], item[2]))

    used_original: set[int] = set()
    used_candidate: set[int] = set()
    chosen = []

    for score, i, j, detail in scored:
        if i in used_original or j in used_candidate:
            continue
        used_original.add(i)
        used_candidate.add(j)
        chosen.append((i, j, detail))

    chosen.sort(key=lambda item: item[0])

    pairs = []
    for i, j, detail in chosen:
        score = detail["score"]
        if score == 100:
            status = (
                "transliteration_match"
                if detail["cross_script"]
                else "exact"
            )
        else:
            status = "transliteration_similar" if detail["cross_script"] else "similar"

        pair = {
            "original_part": original_parts[i],
            "candidate_part": candidate_parts[j],
            "original_index": i,
            "candidate_index": j,
            "similarity_score": score,
            "status": status,
            "method": detail["method"],
        }
        if detail["cross_script"]:
            pair["transliterated_name"] = detail["transliterated_name"]
            pair["matched_candidate"] = detail["matched_candidate"]
            pair["devanagari_side"] = detail["devanagari_side"]
            pair["candidate_generation_truncated"] = detail[
                "candidate_generation_truncated"
            ]
        pairs.append(pair)

    unmatched_original = [
        part for i, part in enumerate(original_parts) if i not in used_original
    ]
    unmatched_candidate = [
        part for j, part in enumerate(candidate_parts) if j not in used_candidate
    ]

    # Order changed when matched parts do not keep the same relative order.
    candidate_order = [pair["candidate_index"] for pair in pairs]
    order_changed = candidate_order != sorted(candidate_order)

    weight_total = 0
    weighted_score = 0.0
    for pair in pairs:
        weight = max(len(pair["original_part"]), len(pair["candidate_part"]))
        weight_total += weight
        weighted_score += pair["similarity_score"] * weight
    for part in unmatched_original + unmatched_candidate:
        weight_total += len(part)

    aligned_score = round(weighted_score / weight_total) if weight_total else 0

    return {
        "score": aligned_score,
        "pairs": pairs,
        "unmatched_original": unmatched_original,
        "unmatched_candidate": unmatched_candidate,
        "order_changed": order_changed,
        "fully_aligned": not unmatched_original and not unmatched_candidate,
    }
