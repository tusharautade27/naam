"""Linguist Agent — Script-aware and culturally respectful name parsing.

Capabilities:
- Six-script detection (Latin, Devanagari, Tamil, Arabic, Cyrillic, Han, Mixed).
- Homoglyph / mixed-script confusable detection.
- Name-part splitting (including unspaced Han names and comma-inverted names).
- Initial detection & expansion hints against candidate parts or common forms.
- Family-name-first convention awareness (East Asian Han, comma-separated,
  Slavic surnames) without forcing Western first/last assumptions on mononyms
  or patronymic/nasab traditions.
- Human-readable parsing explanations.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.matching.name_matcher import normalize_name
from app.matching.six_script import (
    detect_script_six,
    detect_token_scripts,
    fold_mixed_confusables,
    romanize_name,
)

# Common initials expansion reference (used only as hypothesis hints, never proof)
_COMMON_INITIAL_HINTS: dict[str, tuple[str, ...]] = {
    "a": ("amit", "ahmad", "arjun", "anjali", "alexei"),
    "b": ("boris",),
    "c": ("claire", "chen"),
    "d": ("deepak", "david", "dmitry", "daniel"),
    "e": ("elena",),
    "f": ("fatima", "fang"),
    "h": ("hannah", "huang"),
    "i": ("ivan",),
    "j": ("jing", "jie"),
    "k": ("kavita", "khalid", "kiran"),
    "l": ("layla", "lucas", "li", "lin"),
    "m": ("muhammad", "mohamed", "meena", "maria", "min"),
    "n": ("nadia", "natasha", "nikolai"),
    "o": ("omar", "olga"),
    "p": ("priya", "patrick"),
    "r": ("rahul", "rajesh", "rohan", "robert"),
    "s": ("suresh", "sergei", "sofia", "samir", "sukarno"),
    "t": ("tushar", "tariq", "tatiana", "thomas", "tao"),
    "v": ("vikram", "vijay"),
    "w": ("wang", "wei"),
    "y": ("yusuf", "yang"),
    "z": ("zhang", "zhao", "zhou"),
}

_ARABIC_PARTICLES = {"al", "el", "bin", "ibn", "bint", "abu", "umm", "abd", "abdul"}
_SLAVIC_PATRONYMIC_SUFFIXES = (
    "ovich", "evich", "ovna", "evna", "ich", "ishna", "ович", "евич", "овна", "евна",
)
_HAN_SINGLE_SURNAMES = {
    "王", "李", "张", "張", "刘", "劉", "陈", "陳", "杨", "楊", "黄", "黃",
    "赵", "趙", "吴", "吳", "周", "徐", "孙", "孫", "马", "馬", "朱", "胡",
    "郭", "何", "林", "高", "罗", "羅", "郑", "鄭", "梁", "谢", "謝", "宋",
    "唐", "许", "許", "韩", "韓", "邓", "鄧", "冯", "馮", "曹", "彭", "曾",
    "萧", "蕭", "田", "董", "袁", "潘", "于", "蒋", "蔣", "蔡", "余", "杜",
    "叶", "葉", "程", "苏", "蘇", "魏", "吕", "呂", "丁", "任", "沈", "姚",
    "卢", "盧", "姜", "崔", "钟", "谭", "譚", "陆", "陸", "汪", "范", "金",
    "石", "廖", "贾", "夏", "韦", "方", "白", "邹", "孟", "熊", "秦", "邱",
}
_ROMANIZED_HAN_SURNAMES = {
    "zhang", "wang", "li", "liu", "chen", "yang", "huang", "zhao", "wu",
    "zhou", "xu", "sun", "ma", "zhu", "hu", "guo", "he", "lin", "gao", "luo",
}


def _split_name_parts(raw_name: str, script: str) -> tuple[list[str], bool]:
    """Split a name into structural parts, preserving comma-inversion clue."""
    comma_inverted = "," in raw_name
    folded, _ = fold_mixed_confusables(raw_name)
    norm = normalize_name(folded)
    tokens = norm.split()

    # Unspaced Han full names (e.g. "张伟") have surname char + given char(s).
    if script == "Han" and len(tokens) == 1 and len(tokens[0]) in (2, 3, 4):
        chars = list(tokens[0])
        if chars[0] in _HAN_SINGLE_SURNAMES:
            return [chars[0], "".join(chars[1:])], comma_inverted

    return tokens, comma_inverted


def _is_initial(token: str) -> bool:
    return len(token) == 1 and token.isalpha()


def parse_name(name: str, reference_parts: list[str] | None = None) -> dict[str, Any]:
    """Parse a name into structural, script, and cultural-convention hypotheses."""
    if not name or not name.strip():
        raise ValueError("Name must not be empty.")

    folded, homoglyph_detected = fold_mixed_confusables(name)
    script = detect_script_six(folded)
    raw_script = detect_script_six(name)
    parts, comma_inverted = _split_name_parts(name, script)
    token_scripts = detect_token_scripts(name)
    romanized = romanize_name(name)

    initials: list[dict[str, Any]] = []
    for idx, part in enumerate(parts):
        if _is_initial(part):
            expansions = list(_COMMON_INITIAL_HINTS.get(part.casefold(), ()))
            if reference_parts:
                ref_matches = [
                    rp for rp in reference_parts
                    if rp.casefold().startswith(part.casefold()) and len(rp) > 1
                ]
                expansions = list(dict.fromkeys([*ref_matches, *expansions]))
            initials.append({
                "index": idx,
                "initial": part,
                "possible_expansions": expansions[:5],
            })

    # Determine ordering & role hypotheses without hard-coding Western assumptions.
    naming_convention = "unspecified"
    likely_given_names: list[str] = []
    likely_family_names: list[str] = []
    particles_or_patronymics: list[str] = []
    explanations: list[str] = []

    if homoglyph_detected:
        explanations.append(
            f"Detected mixed-script homoglyph characters in '{name}' "
            f"(raw script {raw_script}, folded to {script})."
        )

    if len(parts) == 0:
        raise ValueError("Name must contain at least one letter or number.")

    if len(parts) == 1:
        naming_convention = "mononym_or_single_part"
        likely_given_names = [parts[0]]
        explanations.append(
            "Single-token name (mononym or partial record); no given/family split assumed."
        )
    elif comma_inverted:
        naming_convention = "family_first_comma_delimited"
        # Re-split around first comma on folded text to identify family-first block
        before_comma = normalize_name(folded.split(",", 1)[0]).split()
        after_comma = normalize_name(folded.split(",", 1)[1]).split()
        likely_family_names = before_comma
        likely_given_names = after_comma
        explanations.append(
            "Comma delimiter suggests 'Family, Given' ordering."
        )
    elif script == "Han" or (
        len(parts) >= 2 and parts[0].casefold() in _ROMANIZED_HAN_SURNAMES
    ):
        naming_convention = "east_asian_family_first"
        likely_family_names = [parts[0]]
        likely_given_names = parts[1:]
        explanations.append(
            "Follows East Asian family-name-first convention (surname precedes given name)."
        )
    else:
        # Check for Arabic particles or Slavic patronymics
        arabic_particles = [p for p in parts if p in _ARABIC_PARTICLES]
        slavic_patronymics = [
            p for p in parts if any(p.endswith(suf) for suf in _SLAVIC_PATRONYMIC_SUFFIXES)
        ]
        if arabic_particles:
            naming_convention = "arabic_compound_or_nasab"
            particles_or_patronymics = arabic_particles
            # Do not force rigid given/family labels on compound nasab chains
            likely_given_names = [parts[0]]
            likely_family_names = parts[1:]
            explanations.append(
                "Contains Arabic naming particle(s); compound surname/nasab structure preserved."
            )
        elif slavic_patronymics and len(parts) >= 3:
            naming_convention = "slavic_given_patronymic_family"
            likely_given_names = [parts[0]]
            particles_or_patronymics = slavic_patronymics
            likely_family_names = [parts[-1]]
            explanations.append(
                "Detected Slavic patronymic suffix between given name and family name."
            )
        else:
            naming_convention = "multi_part_order_uncertain"
            # Treat first/last as tentative hypotheses only
            likely_given_names = [parts[0]]
            likely_family_names = [parts[-1]]
            if len(parts) > 2:
                particles_or_patronymics = parts[1:-1]
            explanations.append(
                "Multi-part name parsed without assuming fixed cultural first/last order; "
                "all order permutations remain plausible."
            )

    if initials:
        explanations.append(
            f"Detected {len(initials)} initial(s): "
            + ", ".join(item["initial"].upper() for item in initials)
            + "."
        )

    if script == "Mixed":
        explanations.append(
            "Mixed-script input detected; tokens are analyzed individually."
        )

    # Unicode normalization diagnostic
    nfkc = unicodedata.normalize("NFKC", name)
    if nfkc != name:
        explanations.append("Unicode NFKC normalization adjusted non-canonical character forms.")

    return {
        "input_name": name,
        "normalized_name": normalize_name(folded),
        "detected_script": script,
        "raw_script": raw_script,
        "homoglyph_detected": homoglyph_detected,
        "token_scripts": token_scripts,
        "parts": parts,
        "romanized_full": romanized["romanized_full"],
        "is_single_name": len(parts) == 1,
        "naming_convention": naming_convention,
        "likely_given_names": likely_given_names,
        "likely_family_names": likely_family_names,
        "middle_or_patronymic_parts": particles_or_patronymics,
        "initials": initials,
        "explanations": explanations,
        "cultural_caveat": (
            "Name-part roles are structural hypotheses only; naming conventions vary "
            "globally (patronymics, family-first order, mononyms, compound particles)."
        ),
    }


def analyze_name_pair_linguistics(original_name: str, candidate_name: str) -> dict[str, Any]:
    """Run the Linguist Agent jointly on an original and candidate name pair."""
    orig_romanized_parts = romanize_name(original_name)["romanized_full"].split()
    cand_romanized_parts = romanize_name(candidate_name)["romanized_full"].split()

    orig_parse = parse_name(original_name, reference_parts=cand_romanized_parts)
    cand_parse = parse_name(candidate_name, reference_parts=orig_romanized_parts)

    initial_expansions_matched: list[dict[str, str]] = []
    for init in orig_parse["initials"]:
        letter = init["initial"].casefold()
        for c_part in cand_romanized_parts:
            if len(c_part) > 1 and c_part.startswith(letter):
                initial_expansions_matched.append({
                    "side": "original",
                    "initial": init["initial"],
                    "candidate_expansion": c_part,
                })
    for init in cand_parse["initials"]:
        letter = init["initial"].casefold()
        for o_part in orig_romanized_parts:
            if len(o_part) > 1 and o_part.startswith(letter):
                initial_expansions_matched.append({
                    "side": "candidate",
                    "initial": init["initial"],
                    "candidate_expansion": o_part,
                })

    return {
        "original": orig_parse,
        "candidate": cand_parse,
        "initial_expansions_matched": initial_expansions_matched,
        "cross_script_pair": (
            orig_parse["detected_script"] != cand_parse["detected_script"]
            or orig_parse["detected_script"] == "Mixed"
            or cand_parse["detected_script"] == "Mixed"
        ),
        "any_homoglyph_detected": (
            orig_parse["homoglyph_detected"] or cand_parse["homoglyph_detected"]
        ),
    }
