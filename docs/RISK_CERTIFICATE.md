# NAAM Preliminary Risk Control Report

> **Status: Preliminary / Experimental — NOT a Certified Production Guarantee.**
> Results below are computed on the synthetic Name Atlas dataset (`synthetic_assumed` labels) and must not be interpreted as certified real-world regulatory compliance.

## Risk Definition & Statistical Method

- **Target risk**: False-Negative Rate (`FNR`), defined as the fraction of assumed-positive pairs scoring below alert threshold $\tau$.
- **Calibration set**: Name Atlas `val` split ($n_{\text{cal}} = 220$ positive pairs, disjoint by `entity_id` from train and test).
- **Held-out test set**: Name Atlas `test` split ($n_{\text{test}}^{+} = 316$ positive pairs, $n_{\text{test}}^{-} = 157$ negative pairs).
- **Confidence level**: $1 - \delta = 95\%$ ($\delta = 0.05$).
- **Selection rule**: Highest threshold $\hat{\tau}$ whose calibration exact Clopper-Pearson upper confidence bound satisfies $\text{UCB}_{0.95}(\text{FNR}_{\text{cal}}) \le \alpha$.

## Observed Calibration & Test Results ($\alpha = 0.15$)

- **Selected threshold**: $\hat{\tau} = 70$
- **Observed test miss rate (FNR)**: `18.35%` (`0.1835`)
- **95% Clopper-Pearson UCB (test)**: `22.31%` (`0.2231`)
- **95% Hoeffding UCB (test)**: `25.24%` (`0.2524`)
- **Observed test false alert rate (FPR)**: `0.00%` (`0.0000`)
- **Manual-review volume on test ($70 \le s < 82$)**: `49` pairs (`10.36%`)

## Threshold Trade-off Sweep

| Threshold $\tau$ | Cal. FNR | Cal. 95% UCB | Test FNR | Test 95% UCB | Test FPR | Manual Review Vol. |
|---|---|---|---|---|---|---|
| 90 | 52.3% | 58.0% | 46.8% | 51.6% | 0.0% | 0 (0.0%) |
| 85 | 39.5% | 45.3% | 38.0% | 42.7% | 0.0% | 0 (0.0%) |
| 80 | 27.7% | 33.1% | 29.1% | 33.6% | 0.0% | 15 (3.2%) |
| 75 | 17.7% | 22.5% | 22.5% | 26.7% | 0.0% | 36 (7.6%) |
| **70** | **10.5%** | **14.5%** | **18.4%** | **22.3%** | **0.0%** | **49 (10.4%)** |
| 65 | 6.8% | 10.3% | 13.6% | 17.2% | 1.9% | 67 (14.2%) |
| 62 | 5.0% | 8.1% | 10.4% | 13.9% | 3.2% | 86 (18.2%) |
| 50 | — | — | 9.5% | 12.7% | 7.0% | — |

## Assumptions & Limitations

1. Calibration and test splits are entity-disjoint (`0` entity overlap), assuming approximate exchangeability within the synthetic Name Atlas distribution.
2. Notice that at $\alpha = 0.15$, calibration selected $\tau = 70$ ($\text{UCB}_{\text{cal}} = 14.49\%$), while held-out test FNR was `18.35%` due to finite-sample variance across only 10 validation vs 15 test entity clusters. Stricter targets ($\alpha = 0.10$) select $\tau = 62$, bringing test FNR down to `10.44%`.
3. Real-world production traffic exhibits domain shifts not captured in synthetic benchmarks; larger verified calibration corpora are required before any production certification claim.
