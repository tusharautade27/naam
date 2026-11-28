# NAAM Final Capstone Project Report

## 1. Executive Summary

NAAM (Multilingual Cross-Script Name Matching and Screening) is an end-to-end, human-in-the-loop name-screening platform supporting **six writing systems** (Latin, Devanagari, Tamil, Arabic, Cyrillic, and Han), FAISS-backed vector retrieval, culturally respectful structural name parsing, evidence-grounded adjudication, adversarial red-teaming, statistical risk control, and fairness auditing.

## 2. Problem & Motivation

Traditional watchlist screening relies on exact or edit-distance string matching, which fails severely across writing systems (e.g., `exact_normalized` achieves `0.102` F1 and `levenshtein` `0.346` F1 on Name Atlas), while phonetic rules cover only Latin text (`30.0%` coverage). Moreover, opaque black-box match scores fail compliance explainability requirements and remain vulnerable to homoglyph and formatting evasion attacks.

## 3. System Components Implemented

1. **Name Atlas (6-Script Dataset)**: 1,605 pairs across 50 entity-disjoint clusters (`train=822`, `val=310`, `test=473`), `0` entity leakage across splits, explicit `synthetic_assumed` provenance.
2. **Six-Script Matching & 7-Method Baseline Suite**: Unified evaluation comparing Exact, Levenshtein, Jaro-Winkler, Phonetic, Transliterate-then-Compare (`0.694` F1), Multilingual Embedding (`0.688` F1), and Proposed NAAM (`0.937` F1).
3. **Cross-Script Retriever**: 512-dim char/romanized/phonetic/byte encoder with CPU contrastive metric learning and FAISS `IndexFlatIP` (`Recall@10 = 92.7%`, `MRR = 0.836`, `P95 latency = 0.217 ms`).
4. **Linguist Agent**: Six-script detection, mixed-script homoglyph detection, East Asian family-first parsing, comma inversion, Arabic particles, Slavic patronymics, mononyms, and initial expansion hints.
5. **Adjudicator Agent**: Evidence-grounded synthesis combining alignment, transliteration, optional DOB/location/aliases, missing-info flags, counterfactual checks, and mandatory human approval (`human_approval_required = true`).
6. **Adversary Red Team**: 12 attack categories reducing evasion ASR from `45.6%` to `0.6%` after hardening, plus a complete human-validated Retriever retraining cycle.
7. **Statistical Risk & Fairness Auditors**: Entity-disjoint Conformal Risk Control + Clopper-Pearson UCBs (`preliminary_experimental_not_certified`) and origin-group fairness auditing (`origin_metadata_used_in_matching = false`).
8. **Full-Stack Screening Workbench**: FastAPI backend + React/TypeScript frontend supporting single-pair investigation, UN/OFAC sample Top-10 screening, bulk CSV upload/validation/export, human-review triage, and live evaluation/audit dashboards.

## 4. Academic Honesty & Limitations

- All evaluation metrics are derived from synthetic Name Atlas and legacy synthetic datasets; no verified real-world sanctions identity labels were fabricated.
- Watchlist screening defaults to a documented local sample dataset (`data/raw/sanctions_sample.json`) for offline reproducibility.
- Risk-control bounds are explicitly labeled preliminary/experimental on synthetic calibration splits.
