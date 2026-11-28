# NAAM Adversarial Red-Team Report

> **Governance Rule:** Adversarial lookalikes are **never** automatically labeled as genuine identity matches. Generated attack variants carry `human_validation_status: "pending_human_validation"` and require explicit human approval before entering any training cycle.

## Summary (180 held-out test attacks across 15 unseen entities)

- **Baseline naive matcher Attack Success Rate (before hardening)**: **45.56%** (`0.4556`)
- **NAAM hardened 6-script matcher Attack Success Rate (after hardening)**: **0.56%** (`0.0056`)
- **Complete attack + retraining cycle**:
  - Human-validated synthetic training attacks (from `train` split entities only): **300 pairs**
  - Retriever Top-10 Recall on test attacks: **98.33%** (`ASR = 1.67%`)
  - Training positive-vs-negative cosine separation gap improved from `0.3952` to `0.5092` (checkpoint `models/checkpoints/naam_retriever_hardened.npz`)

## Attack Success Rate (ASR) by Category

| Category | Total | Before Hardening ASR | After Hardening ASR |
|---|---|---|---|
| `alternate_spellings` | 15 | 0.0% | 0.0% |
| `transliteration_variations` | 15 | 100.0% | 6.7% |
| `name_order_changes` | 15 | 73.3% | 0.0% |
| `dropped_name_parts` | 15 | 73.3% | 0.0% |
| `added_name_parts` | 15 | 6.7% | 0.0% |
| `initial_substitutions` | 15 | 26.7% | 0.0% |
| `unicode_confusables` | 15 | 0.0% | 0.0% |
| `homoglyph_substitutions` | 15 | 20.0% | 0.0% |
| `cross_script_lookalikes` | 15 | 86.7% | 0.0% |
| `punctuation_attacks` | 15 | 73.3% | 0.0% |
| `whitespace_attacks` | 15 | 0.0% | 0.0% |
| `mixed_script_attacks` | 15 | 86.7% | 0.0% |
| **Overall** | **180** | **45.6%** | **0.6%** |

## Observed Examples

- **Defended (unsuccessful attack)**: `Rahul Sharma` vs `Rаhul Sharma` (Cyrillic `а`) — naive baseline 92% without homoglyph flag; NAAM detects mixed-script homoglyph, folds to Latin (`100%`), and triggers `possible_match` + security alert.
- **Defended (cross-script lookalike)**: `Ivan Petrov` vs `Іvаn Реtrоv` — naive baseline `18%` (evaded); NAAM `100%` (`possible_match`, homoglyph detected).
- **Residual evaded example**: 1 of 15 `transliteration_variations` (specifically Tamil/Han non-Latin cross-script phonetic drift where score fell below manual review threshold).
