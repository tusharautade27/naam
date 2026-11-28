"""Six-script multilingual name matcher for NAAM.

Extends the core Latin <-> Devanagari matcher in ``app.matching.name_matcher``
to support all six mentor-required scripts (Latin, Devanagari, Tamil, Arabic,
Cyrillic, Han), mixed-script homoglyph folding, initial matching, and
cross-script part alignment without altering the backward-compatible behavior
of ``app.matching.name_matcher.match_names``.
"""

from __future__ import annotations

from typing import Any

from rapidfuzz.fuzz import ratio

from app.matching.name_matcher import normalize_name
from app.matching.six_script import (
    detect_script_six,
    fold_mixed_confusables,
    phonetic_skeleton,
    romanize_name,
    romanize_token,
)

PART_THRESHOLD = 58


def _han_char_split_if_needed(parts: list[str], script: str) -> list[str]:
    """Split unspaced 2-4 character Han names into surname + given parts."""
    if script == "Han" and len(parts) == 1 and 2 <= len(parts[0]) <= 4:
        return [parts[0][0], parts[0][1:]]
    return parts


def _compare_six_script_parts(part1: str, part2: str) -> dict[str, Any]:
    """Compare two normalized parts across any combination of the six scripts."""
    if part1 == part2:
        return {
            "score": 100,
            "method": "exact_normalized",
            "cross_script": False,
            "initial_match": False,
        }

    s1 = detect_script_six(part1)
    s2 = detect_script_six(part2)
    r1 = romanize_token(part1)
    r2 = romanize_token(part2)
    cands1 = r1["candidates"] or [part1]
    cands2 = r2["candidates"] or [part2]

    # Initial check (e.g., "r" vs "rahul" or "राहुल")
    is_initial_1 = len(part1) == 1 and part1.isalpha()
    is_initial_2 = len(part2) == 1 and part2.isalpha()
    if is_initial_1 and not is_initial_2:
        if any(c.startswith(part1) for c in cands2 if c):
            return {
                "score": 82,
                "method": "initial_expansion",
                "cross_script": s1 != s2,
                "initial_match": True,
                "transliterated_pair": (r1["romanized"], r2["romanized"]),
            }
    if is_initial_2 and not is_initial_1:
        if any(c.startswith(part2) for c in cands1 if c):
            return {
                "score": 82,
                "method": "initial_expansion",
                "cross_script": s1 != s2,
                "initial_match": True,
                "transliterated_pair": (r1["romanized"], r2["romanized"]),
            }

    if s1 == s2 and s1 == "Latin":
        raw_score = round(ratio(part1, part2))
        skel1 = phonetic_skeleton(part1)
        skel2 = phonetic_skeleton(part2)
        skel_score = round(ratio(skel1, skel2)) if skel1 and skel2 else 0
        # Modest phonetic boost when spelling varies (e.g. Deepak/Dipak)
        best_score = max(raw_score, round(0.55 * raw_score + 0.45 * skel_score))
        return {
            "score": best_score,
            "method": "latin_phonetic_similarity" if best_score > raw_score else "string_similarity",
            "cross_script": False,
            "initial_match": False,
        }

    # Cross-script or non-Latin comparison via candidate romanizations + phonetic skeleton
    best_score = 0
    best_pair = (cands1[0], cands2[0])
    for c1 in cands1[:8]:
        for c2 in cands2[:8]:
            r_score = round(ratio(c1, c2))
            sk1, sk2 = phonetic_skeleton(c1), phonetic_skeleton(c2)
            sk_score = round(ratio(sk1, sk2)) if sk1 and sk2 else 0
            combined = max(r_score, round(0.6 * r_score + 0.4 * sk_score))
            if combined > best_score:
                best_score = combined
                best_pair = (c1, c2)

    if s1 == s2:
        raw_same = round(ratio(part1, part2))
        best_score = max(best_score, raw_same)

    return {
        "score": best_score,
        "method": "six_script_transliteration" if s1 != s2 else "same_script_similarity",
        "cross_script": s1 != s2,
        "initial_match": False,
        "transliterated_pair": best_pair,
        "schemes": (r1["scheme"], r2["scheme"]),
    }


def align_six_script_parts(
    norm_original: str,
    norm_candidate: str,
    script_original: str,
    script_candidate: str,
) -> dict[str, Any]:
    """Greedy deterministic part alignment across all six scripts."""
    orig_parts = _han_char_split_if_needed(norm_original.split(), script_original)
    cand_parts = _han_char_split_if_needed(norm_candidate.split(), script_candidate)

    scored: list[tuple[int, int, int, dict[str, Any]]] = []
    for i, op in enumerate(orig_parts):
        for j, cp in enumerate(cand_parts):
            detail = _compare_six_script_parts(op, cp)
            if detail["score"] >= PART_THRESHOLD:
                scored.append((detail["score"], i, j, detail))

    scored.sort(key=lambda item: (-item[0], item[1], item[2]))
    used_o: set[int] = set()
    used_c: set[int] = set()
    chosen: list[tuple[int, int, dict[str, Any]]] = []

    for _, i, j, detail in scored:
        if i in used_o or j in used_c:
            continue
        used_o.add(i)
        used_c.add(j)
        chosen.append((i, j, detail))

    chosen.sort(key=lambda item: item[0])
    pairs: list[dict[str, Any]] = []
    for i, j, detail in chosen:
        sc = detail["score"]
        if detail.get("initial_match"):
            status = "initial_match"
        elif sc == 100:
            status = "transliteration_match" if detail["cross_script"] else "exact"
        else:
            status = "transliteration_similar" if detail["cross_script"] else "similar"
        pair_rec: dict[str, Any] = {
            "original_part": orig_parts[i],
            "candidate_part": cand_parts[j],
            "original_index": i,
            "candidate_index": j,
            "similarity_score": sc,
            "status": status,
            "method": detail["method"],
            "cross_script": detail["cross_script"],
        }
        if "transliterated_pair" in detail:
            pair_rec["romanized_original_part"] = detail["transliterated_pair"][0]
            pair_rec["romanized_candidate_part"] = detail["transliterated_pair"][1]
        pairs.append(pair_rec)

    unmatched_o = [p for i, p in enumerate(orig_parts) if i not in used_o]
    unmatched_c = [p for j, p in enumerate(cand_parts) if j not in used_c]
    cand_indices = [p["candidate_index"] for p in pairs]
    order_changed = cand_indices != sorted(cand_indices)

    weight_total = 0.0
    weighted_sum = 0.0
    for p in pairs:
        # Use romanized length when cross-script so Han 1-char surnames weight fairly
        lo = len(p.get("romanized_original_part", p["original_part"]))
        lc = len(p.get("romanized_candidate_part", p["candidate_part"]))
        w = float(max(lo, lc, 1))
        weight_total += w
        weighted_sum += p["similarity_score"] * w
    for up in unmatched_o + unmatched_c:
        # Milder penalty for middle/additional parts so missing/middle names route to review
        weight_total += max(len(romanize_token(up)["romanized"]), 1) * 0.65

    aligned_score = round(weighted_sum / weight_total) if weight_total else 0

    return {
        "score": min(100, aligned_score),
        "pairs": pairs,
        "unmatched_original": unmatched_o,
        "unmatched_candidate": unmatched_c,
        "order_changed": order_changed,
        "fully_aligned": not unmatched_o and not unmatched_c,
    }


def match_names_multilingual(original_name: str, candidate_name: str) -> dict[str, Any]:
    """Screen a name pair across all six scripts with homoglyph & part alignment."""
    raw_orig_script = detect_script_six(original_name)
    raw_cand_script = detect_script_six(candidate_name)

    folded_orig, homoglyph_orig = fold_mixed_confusables(original_name)
    folded_cand, homoglyph_cand = fold_mixed_confusables(candidate_name)

    norm_orig = normalize_name(folded_orig)
    norm_cand = normalize_name(folded_cand)
    if not norm_orig or not norm_cand:
        raise ValueError("Both names must contain at least one letter or number.")

    script_orig = detect_script_six(folded_orig)
    script_cand = detect_script_six(folded_cand)

    rom_orig = romanize_name(folded_orig)
    rom_cand = romanize_name(folded_cand)

    alignment = align_six_script_parts(norm_orig, norm_cand, script_orig, script_cand)

    # Whole-string comparison (both normalized and romanized)
    whole_raw = round(ratio(norm_orig, norm_cand))
    whole_rom = round(ratio(rom_orig["romanized_full"], rom_cand["romanized_full"]))
    whole_compact = round(
        ratio(
            "".join(rom_orig["romanized_full"].split()),
            "".join(rom_cand["romanized_full"].split()),
        )
    )
    score = max(alignment["score"], whole_raw, whole_rom if script_orig != script_cand else 0,
                whole_compact if ("Han" in (script_orig, script_cand)) else 0)

    cross_script = script_orig != script_cand or "Mixed" in (script_orig, script_cand)
    homoglyph_detected = homoglyph_orig or homoglyph_cand

    if norm_orig == norm_cand and not homoglyph_detected:
        verdict = "exact_match"
        reason = "Both names are identical after Unicode normalization."
    elif norm_orig == norm_cand and homoglyph_detected:
        verdict = "possible_match"
        reason = (
            "Names match after mixed-script homoglyph folding; "
            "human review required to inspect potential spoofing."
        )
    elif score >= 82:
        verdict = "possible_match"
        reason = (
            "Strong cross-script or structural name match detected across parts; "
            "human review is required."
        )
    elif score >= 62 or (
        bool(alignment["pairs"])
        and all(p["similarity_score"] >= 80 for p in alignment["pairs"])
        and (not alignment["unmatched_original"] or not alignment["unmatched_candidate"])
    ):
        verdict = "manual_review"
        reason = (
            "Partial, initial, or spelling-variant similarity detected; "
            "human review is required."
        )
    else:
        verdict = "no_match"
        reason = "Low cross-script and structural similarity."

    transliteration_evidence = None
    if cross_script or script_orig != "Latin" or script_cand != "Latin":
        transliteration_evidence = {
            "source_script": script_orig,
            "target_script": script_cand,
            "romanized_original": rom_orig["romanized_full"],
            "romanized_candidate": rom_cand["romanized_full"],
            "schemes": sorted(
                {t["scheme"] for t in rom_orig["tokens"] + rom_cand["tokens"]}
            ),
            "similarity_score": score,
        }

    return {
        "original_name": original_name,
        "candidate_name": candidate_name,
        "normalized_original": norm_orig,
        "normalized_candidate": norm_cand,
        "similarity_score": score,
        "verdict": verdict,
        "cross_script": cross_script,
        "homoglyph_detected": homoglyph_detected,
        "detected_scripts": {
            "original": script_orig,
            "candidate": script_cand,
            "raw_original": raw_orig_script,
            "raw_candidate": raw_cand_script,
        },
        "transliteration_evidence": transliteration_evidence,
        "alignment": alignment,
        "reasons": [reason],
    }
