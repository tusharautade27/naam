import itertools
import math
import unicodedata

from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate


MAX_CANDIDATE_COMBINATIONS = 256


def detect_script(name: str) -> str:
    """Detect whether a name uses Latin, Devanagari, or mixed scripts."""
    scripts = set()

    for character in name:
        if not character.isalpha():
            continue

        codepoint = ord(character)

        if 0x0900 <= codepoint <= 0x097F:
            scripts.add("Devanagari")
        elif "LATIN" in unicodedata.name(character, ""):
            scripts.add("Latin")
        else:
            scripts.add("Other")

    if not scripts:
        return "Unknown"

    if len(scripts) > 1:
        return "Mixed"

    return scripts.pop()


def _itrans_variants(itrans: str) -> tuple[list[str], bool]:
    """
    Generate common Latin spelling variants from an ITRANS representation.

    The original ITRANS representation is retained separately because
    uppercase characters can encode phonetic distinctions. Candidate
    spellings are case-folded intentionally for ordinary Roman-name input.
    """
    choices = []

    for character in itrans:
        if character == "A":
            choices.append(("a", "aa"))
        elif character == "I":
            choices.append(("i", "ee"))
        elif character == "U":
            choices.append(("u", "oo"))
        else:
            choices.append((character.casefold(),))

    total_combinations = math.prod(len(choice) for choice in choices)
    truncated = total_combinations > MAX_CANDIDATE_COMBINATIONS

    variants = itertools.islice(
        itertools.product(*choices),
        MAX_CANDIDATE_COMBINATIONS,
    )

    results = []

    for parts in variants:
        candidate = "".join(parts)

        if candidate and candidate not in results:
            results.append(candidate)

        # Preserve both possibilities for a final inherent vowel.
        if itrans.endswith("a") and candidate.endswith("a"):
            shortened = candidate[:-1]

            if shortened and shortened not in results:
                results.append(shortened)

    return results, truncated


def generate_devanagari_latin_candidates(name: str) -> dict:
    """Generate Latin comparison candidates for a Devanagari name."""
    normalized = unicodedata.normalize("NFC", name).strip()

    if not normalized:
        raise ValueError("Name must not be empty.")

    if detect_script(normalized) != "Devanagari":
        raise ValueError("Expected a Devanagari name.")

    itrans = transliterate(
        normalized,
        sanscript.DEVANAGARI,
        sanscript.ITRANS,
    )

    candidates, truncated = _itrans_variants(itrans)

    return {
        "source_script": "Devanagari",
        "target_script": "Latin",
        "transliteration_scheme": "ITRANS",
        "transliterated_name": itrans,
        "candidates": candidates,
        "candidate_generation_truncated": truncated,
    }
