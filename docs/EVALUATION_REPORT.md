# NAAM Evaluation Report

> **Important:** All benchmark, Name Atlas, retrieval, and baseline numbers below are computed on synthetic datasets with `synthetic_assumed` labels. They are **not** verified real-world identity ground truth and must not be read as real-world production accuracy.

## 1. Six-Script Baseline Comparison (Name Atlas Held-Out Test Split, n=473)

| Method | Coverage | Precision | Recall | F1 | FP | FN |
|---|---|---|---|---|---|---|
| `exact_normalized` | 100.0% | 1.000 | 0.054 | 0.102 | 0 | 299 |
| `levenshtein` | 100.0% | 1.000 | 0.209 | 0.346 | 0 | 250 |
| `jaro_winkler` | 100.0% | 1.000 | 0.269 | 0.424 | 0 | 231 |
| `phonetic` (Latin-only coverage) | 30.0% | 0.971 | 0.731 | 0.834 | 2 | 25 |
| `transliterate_then_compare` | 100.0% | 1.000 | 0.532 | 0.694 | 0 | 148 |
| `multilingual_embedding` | 100.0% | 0.966 | 0.535 | 0.688 | 6 | 147 |
| `proposed_naam` | 100.0% | 0.983 | 0.896 | **0.937** | 5 | 33 |

## 2. Proposed NAAM Results by Script Pair (Test Split)

| Script Pair | Total | Precision | Recall | F1 |
|---|---|---|---|---|
| `Arabic-Cyrillic` | 4 | 0.000 | 0.000 | 0.000 |
| `Arabic-Devanagari` | 15 | 1.000 | 0.933 | 0.966 |
| `Arabic-Han` | 15 | 1.000 | 0.733 | 0.846 |
| `Arabic-Latin` | 33 | 1.000 | 0.933 | 0.966 |
| `Arabic-Tamil` | 21 | 1.000 | 0.733 | 0.846 |
| `Cyrillic-Devanagari` | 15 | 1.000 | 0.933 | 0.966 |
| `Cyrillic-Han` | 19 | 1.000 | 0.800 | 0.889 |
| `Cyrillic-Latin` | 31 | 1.000 | 1.000 | 1.000 |
| `Cyrillic-Tamil` | 15 | 1.000 | 0.867 | 0.929 |
| `Devanagari-Han` | 15 | 1.000 | 0.733 | 0.846 |
| `Devanagari-Latin` | 37 | 1.000 | 1.000 | 1.000 |
| `Devanagari-Tamil` | 21 | 1.000 | 0.933 | 0.966 |
| `Han-Latin` | 32 | 1.000 | 0.867 | 0.929 |
| `Han-Tamil` | 15 | 1.000 | 0.533 | 0.696 |
| `Latin-Latin` | 142 | 0.949 | 1.000 | 0.974 |
| `Latin-Mixed` | 15 | 1.000 | 1.000 | 1.000 |
| `Latin-Tamil` | 31 | 1.000 | 0.867 | 0.929 |

## 3. Cross-Script Retriever (FAISS `IndexFlatIP`, n=316 test queries)

- **Untrained char/phonetic n-gram baseline**: R@1 `78.8%`, R@5 `88.9%`, R@10 `92.7%`, MRR `0.836`, P95 latency `0.218 ms`
- **Trained contrastive projection**: R@1 `78.8%`, R@5 `88.9%`, R@10 `92.7%`, MRR `0.836`, P95 latency `0.217 ms`

## 4. Explanation Quality & Runtime Performance

- **Explanation quality audit (50 test pairs)**: schema completeness `100.0%`, mandatory `manual_review` compliance `100.0%`, score consistency `100.0%`.
- **Adjudicator agreement**: Not applicable — no external human-annotated adjudicator ground truth exists in this prototype.
- **CPU latency (100 pairs)**: Mean `0.108 ms`, P50 `0.070 ms`, P95 `0.300 ms`.
- **Cost per 1,000 checks**: `$0.00` (local CPU execution with no paid external APIs).

## 5. Legacy Synthetic Regression Benchmarks (PR 1–6)

- **150-pair benchmark**: Automatic coverage `91.3%`, Manual-review rate `8.7%`, FP `0`, FN `0`, automatic-split F1 `1.00`.
- **26-pair supplementary set**: Automatic coverage `88.5%`, Manual-review rate `11.5%`, FP `0`, FN `0`, automatic-split F1 `1.00`.

Regenerate via:
```bash
cd backend && .venv/bin/python scripts/run_full_evaluation.py
```
