"""Tests for six-script handling, Name Atlas leakage prevention, and 7 baselines."""

from app.datasets.name_atlas import build_name_atlas, compute_dataset_statistics
from app.matching.baselines import METHOD_NAMES, evaluate_all_baselines
from app.matching.multilingual_matcher import match_names_multilingual
from app.matching.six_script import (
    SUPPORTED_SCRIPTS,
    detect_script_six,
    fold_mixed_confusables,
    romanize_name,
)


def test_detect_script_six_covers_all_required_scripts():
    assert detect_script_six("Rahul Sharma") == "Latin"
    assert detect_script_six("राहुल शर्मा") == "Devanagari"
    assert detect_script_six("ராகுல் சர்மா") == "Tamil"
    assert detect_script_six("راهول شارما") == "Arabic"
    assert detect_script_six("Иван Петров") == "Cyrillic"
    assert detect_script_six("张伟") == "Han"
    assert detect_script_six("Tushar तुषार") == "Mixed"
    assert len(SUPPORTED_SCRIPTS) == 6


def test_homoglyph_folding_only_affects_mixed_latin_tokens():
    # Pure Cyrillic name must NOT be folded into Latin
    pure_cyr, flag_cyr = fold_mixed_confusables("Иван Петров")
    assert flag_cyr is False
    assert pure_cyr == "Иван Петров"

    # Mixed Latin + Cyrillic 'а' (U+0430) MUST be detected and folded
    mixed, flag_mix = fold_mixed_confusables("Rаhul Sharma")
    assert flag_mix is True
    assert mixed == "Rahul Sharma"


def test_six_script_cross_script_matching():
    pairs = [
        ("Rahul Sharma", "राहुल शर्मा"),
        ("Suresh Krishnan", "சுரேஷ் கிருஷ்ணன்"),
        ("Muhammad Ali", "محمد علي"),
        ("Ivan Petrov", "Иван Петров"),
        ("Zhang Wei", "张伟"),
    ]
    for orig, cand in pairs:
        res = match_names_multilingual(orig, cand)
        assert res["similarity_score"] >= 80, f"Failed on {orig} vs {cand}: {res}"
        assert res["verdict"] in ("possible_match", "manual_review")
        assert res["cross_script"] is True


def test_romanize_name_produces_nonempty_output_across_scripts():
    for sample in ("राहुल शर्मा", "சுரேஷ்", "محمد علي", "Иван Петров", "张伟"):
        rom = romanize_name(sample)
        assert rom["romanized_full"]


def test_name_atlas_has_zero_entity_leakage_and_all_scripts():
    records = build_name_atlas(seed=42)
    stats = compute_dataset_statistics(records)

    assert stats["total_pairs"] >= 1000
    assert stats["leakage_check"] == {
        "train_val_overlap": 0,
        "train_test_overlap": 0,
        "val_test_overlap": 0,
    }
    assert set(stats["splits"]) == {"train", "val", "test"}
    assert set(stats["label_sources"]) == {"synthetic_assumed"}
    # Ensure every one of the 6 scripts appears in script pairs
    all_sp_text = " ".join(stats["script_pairs"].keys())
    for sc in SUPPORTED_SCRIPTS:
        assert sc in all_sp_text


def test_all_seven_baselines_evaluate_cleanly():
    report = evaluate_all_baselines(split="test")
    assert set(report["methods"].keys()) == set(METHOD_NAMES)
    assert report["methods"]["phonetic"]["overall"]["coverage"] < 1.0
    assert report["methods"]["proposed_naam"]["overall"]["coverage"] == 1.0
    assert (
        report["methods"]["proposed_naam"]["overall"]["f1"]
        > report["methods"]["exact_normalized"]["overall"]["f1"]
    )
