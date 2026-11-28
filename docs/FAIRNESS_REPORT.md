# NAAM Fairness Audit Report

## Governance Principles

1. **No demographic inference**: NAAM never infers ethnicity, nationality, or religion from names.
2. **Audit-only metadata**: Documented `origin_group` labels in Name Atlas are **never** passed to `match_names`, `match_names_multilingual`, or `CrossScriptEncoder`.
3. **Group-agnostic mitigation**: Improvements come strictly from six-script transliteration, length-normalized part alignment, and homoglyph folding — never group-specific thresholds.

## Held-Out Test Split Disparity Audit ($n = 473$)

- **Before mitigation** (legacy permissive whole-string ratio $\ge 52$):
  - `FPR gap (max - min)`: `9.09%` (`0.0909`)
  - `FNR gap (max - min)`: `2.10%` (`0.0210` — uniformly high ~68–70% miss rate across all groups because cross-script names failed across the board)
- **After mitigation** (NAAM six-script part alignment + homoglyph folding):
  - `FPR gap (max - min)`: `9.09%` (`0.0909`)
  - `FNR gap (max - min)`: `17.41%` (`0.1741` — overall FNR dropped dramatically from ~69% to 3.2%–20.6%, with residual misses concentrated in Han/East Asian and shared-surname Western negatives)

| Origin Group (Audit Only) | Total (Pos / Neg) | Before → After FPR | After FPR 95% Wilson CI | Before → After FNR | Manual Review Rate |
|---|---|---|---|---|---|
| `arabic_middle_eastern` | 92 (62 / 30) | 0.0% → **0.0%** | [0.0%, 11.4%] | 69.4% → **3.2%** | 13.0% |
| `east_asian` | 95 (63 / 32) | 0.0% → **0.0%** | [0.0%, 10.7%] | 73.0% → **20.6%** | 7.4% |
| `slavic_cyrillic` | 95 (63 / 32) | 6.3% → **6.3%** | [1.7%, 20.2%] | 69.8% → **7.9%** | 25.3% |
| `south_asian` | 92 (62 / 30) | 0.0% → **0.0%** | [0.0%, 11.4%] | 69.4% → **3.2%** | 17.4% |
| `western_latin` | 99 (66 / 33) | 9.1% → **9.1%** | [3.1%, 23.6%] | 68.2% → **16.7%** | 20.2% |

## Statistical Uncertainty & Limitations

- Negative counts per group are 30–33 pairs, producing wide 95% Wilson confidence intervals (e.g., `[3.1%, 23.6%]` for `western_latin` FPR).
- Any group with `< 30` total samples or `< 20` negatives automatically triggers an `insufficient_data_warning` in `app/agents/auditor/fairness.py`.
- Synthetic Name Atlas results do not substitute for post-deployment auditing on real human-reviewed screening logs.
