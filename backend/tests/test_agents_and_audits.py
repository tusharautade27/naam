"""Tests for Linguist, Retriever, Adjudicator, Adversary, Risk, and Fairness modules."""

import pytest

from app.agents.adjudicator.adjudicator import adjudicate_pair
from app.agents.adversary.red_team import (
    ATTACK_CATEGORIES,
    evaluate_single_name_attacks,
    generate_attacks_for_name,
)
from app.agents.auditor.fairness import evaluate_fairness
from app.agents.auditor.risk_control import clopper_pearson_ucb, evaluate_risk_control
from app.agents.linguist.linguist import analyze_name_pair_linguistics, parse_name
from app.agents.retriever.encoder import CrossScriptEncoder
from app.agents.retriever.index import VectorRetrieverIndex, evaluate_retriever
from app.agents.retriever.trainer import _build_training_pairs


def test_linguist_handles_diverse_cultural_conventions():
    han = parse_name("张伟")
    assert han["detected_script"] == "Han"
    assert han["naming_convention"] == "east_asian_family_first"
    assert han["likely_family_names"] == ["张"]
    assert han["likely_given_names"] == ["伟"]

    comma = parse_name("Sharma, Rahul")
    assert comma["naming_convention"] == "family_first_comma_delimited"
    assert comma["likely_family_names"] == ["sharma"]
    assert comma["likely_given_names"] == ["rahul"]

    mononym = parse_name("Sukarno")
    assert mononym["is_single_name"] is True
    assert mononym["naming_convention"] == "mononym_or_single_part"

    pair = analyze_name_pair_linguistics("R. Sharma", "Rahul Sharma")
    assert pair["initial_expansions_matched"]


def test_retriever_index_and_evaluation():
    encoder = CrossScriptEncoder.load()
    gallery = [
        {"entity_id": "E1", "name": "Rahul Sharma"},
        {"entity_id": "E2", "name": "Ivan Petrov"},
        {"entity_id": "E3", "name": "Zhang Wei"},
    ]
    index = VectorRetrieverIndex(gallery, encoder=encoder)
    hits, lat = index.search("राहुल शर्मा", top_k=3)
    assert lat >= 0.0
    assert hits[0]["entity_id"] == "E1"

    eval_res = evaluate_retriever(split="test", encoder=encoder)
    assert 0.0 <= eval_res["recall_at_1"] <= eval_res["recall_at_5"] <= eval_res["recall_at_10"] <= 1.0
    assert eval_res["p95_latency_ms"] >= 0.0


def test_adjudicator_uses_metadata_counterfactuals_and_requires_human_approval():
    match_res = adjudicate_pair(
        original_name="Rahul Sharma",
        candidate_name="राहुल शर्मा",
        original_dob="1985-09-14",
        candidate_dob="1985-09-14",
        original_location="India",
        candidate_location="India",
    )
    assert match_res["human_approval_required"] is True
    assert match_res["recommended_action"] == "manual_review"
    assert match_res["metadata_checks"]["dob"]["status"] == "exact_match"
    assert match_res["supporting_evidence"]

    conflict_res = adjudicate_pair(
        original_name="Rahul Sharma",
        candidate_name="Rahul Sharma",
        original_dob="1985-09-14",
        candidate_dob="1970-01-01",
    )
    assert conflict_res["human_approval_required"] is True
    assert conflict_res["metadata_checks"]["dob"]["status"] == "conflict"
    assert any("DOB conflict" in cf for cf in conflict_res["counterfactual_checks"])


def test_adversary_generates_12_categories_and_enforces_human_validation_gate():
    attacks = generate_attacks_for_name("Rahul Sharma")
    assert len(attacks) == 12
    assert {a["category"] for a in attacks} == set(ATTACK_CATEGORIES)
    assert all(a["human_validation_status"] == "pending_human_validation" for a in attacks)

    # Trainer must reject unvalidated attack pairs
    pos, neg = _build_training_pairs(
        [],
        extra_validated_pairs=[
            {"name1": "Rahul", "name2": "Rаhul", "label": "match", "human_validated": False},
            {"name1": "Rahul", "name2": "Rahool", "label": "match", "human_validated": True},
        ],
    )
    assert len(pos) == 1
    assert pos[0] == ("Rahul", "Rahool")
    assert neg == []

    probe = evaluate_single_name_attacks("Rahul Sharma")
    assert probe["total_attacks"] == 12
    assert probe["after_asr"] <= probe["before_asr"]


def test_risk_control_bounds_and_preliminary_flag():
    assert clopper_pearson_ucb(0, 100, delta=0.05) > 0.0
    rc = evaluate_risk_control(target_risk_alpha=0.15, delta=0.05)
    assert rc["certification_status"] == "preliminary_experimental_not_certified"
    assert rc["clopper_pearson_ucb_test"] >= rc["observed_miss_rate_test"]
    assert rc["confidence_level"] == 0.95
    assert len(rc["threshold_sweep"]) >= 5


def test_fairness_auditor_never_uses_origin_metadata_and_warns_on_small_samples():
    fair = evaluate_fairness(split="test")
    assert fair["origin_metadata_used_in_matching"] is False
    assert fair["ethnicity_or_religion_inferred"] is False
    assert "fpr_gap" in fair["before_mitigation"]
    assert "fpr_gap" in fair["after_mitigation"]

    # Check insufficient data warning on tiny synthetic group
    from app.agents.auditor.fairness import _evaluate_group_metrics

    tiny = _evaluate_group_metrics(
        [{"name1": "A", "name2": "B", "label": "non_match", "origin_group": "tiny_group"}],
        mode="after_mitigation",
    )
    assert tiny["groups"]["tiny_group"]["insufficient_data_warning"] is True
