# Project 4: Mobile Game A/B Test Analysis — "Cookie Cats" Gate Placement
### Rigorous Statistical Hypothesis Testing, SRM Validation, Power Analysis & Executive Decision Memo

[![Python](https://img.shields.io/badge/Python-3.14-blue.svg)](https://www.python.org/)
[![Statsmodels](https://img.shields.io/badge/Statsmodels-0.15-blue.svg)](https://www.statsmodels.org/)
[![SciPy](https://img.shields.io/badge/SciPy-1.18-orange.svg)](https://scipy.org/)
[![A/B Testing](https://img.shields.io/badge/A%2FB%20Testing-Frequentist%20%26%20Bootstrap-green.svg)](https://en.wikipedia.org/wiki/A/B_testing)

---

## 1. Executive Decision Memo: Summary & Quantified Resume Bullet

### Decision Memo
* **To**: Head of Product & Executive Game Producer, Tactile Games
* **From**: Autonomous Data Analytics Agent
* **Date**: November 11, 2026
* **Subject**: Experiment Results & Ship Recommendation for Level 30 vs Level 40 Gate Placement
* **Decision**: **DO NOT SHIP. RETAIN THE GATE AT LEVEL 30.**

### Quantified Resume Bullet
> **"Evaluated an A/B test on 90k+ mobile game players using statsmodels and SciPy; identified a Sample Ratio Mismatch (p=0.0086), filtered extreme gameplay outliers, and proved with 81.7% statistical power that delaying gate placement to Level 40 caused a statistically significant 0.82% point drop in 7-day retention (19.0% to 18.2%, p=0.0016 < Bonferroni alpha 0.025); delivered an executive decision memo rejecting the rollout to protect long-term player habituation."**

---

## 2. Business Problem & Experiment Context

**Cookie Cats** is a classic mobile puzzle game developed by Tactile Games. As players progress through levels, they encounter **"Gates"** that force them to either wait a mandatory countdown or make an in-app purchase (or ask Facebook friends) to continue.

### The Product Hypothesis:
* **Variant A (Control)**: First gate placed at **Level 30** (`gate_30`).
* **Variant B (Test)**: First gate moved further back to **Level 40** (`gate_40`).
* **Product Hypothesis**: Delaying the gate to Level 40 allows new players to play longer uninterrupted, building stronger engagement and boosting player retention.
* **Psychological Counter-Hypothesis (Hedonic Adaptation)**: Forcing an early rest pause at Level 30 prevents player burnout and reignites desire to return; removing or delaying the gate induces cognitive exhaustion and accelerates long-term churn.

---

## 3. Upfront Metric Architecture & Statistical Guardrails

To prevent p-hacking and exploratory bias, all metrics and decision rules were established **before evaluating outcomes**:

| Metric Role | Metric Name | Column | Business Definition | Statistical Threshold |
|---|---|---|---|---|
| **Primary Metric** | **7-Day Player Retention** | `retention_7` | % of players who opened the game 7 days after installation | Two-tailed $z$-test ($\alpha_{\text{adj}} = 0.025$) |
| **Secondary Metric** | **1-Day Player Retention** | `retention_1` | % of players who opened the game 1 day after installation | Two-tailed $z$-test ($\alpha_{\text{adj}} = 0.025$) |
| **Guardrail Metric** | **Total Game Rounds** | `sum_gamerounds` | Total puzzle levels played in the first 14 days | Distribution sanity & outlier audit |

### Multiple-Testing Adjustment (Bonferroni Correction):
Because we evaluate two dependent binary hypotheses simultaneously (1-Day and 7-Day retention), standard testing at $\alpha = 0.05$ inflates the family-wise error rate ($FWER = 1 - (1 - 0.05)^2 \approx 9.75\%$).
* **Significance Criterion**: We enforce a **Bonferroni-adjusted alpha threshold**:
  $$\alpha_{\text{adjusted}} = \frac{0.05}{2} = 0.025$$

---

## 4. Pre-Experiment Data Quality & Sanity Audits

```
Data Quality & Audit Flowchart:
┌─────────────────────────┐
│ Raw Dataset: 90,189 Rows│
└───────────┬─────────────┘
            │
            ├─► 1. Duplicate User Audit ──► 0 duplicates detected
            │
            ├─► 2. SRM Chi-Square Test  ──► p = 0.0086 (Critical Warning: 50.44% vs 49.56%)
            │
            └─► 3. Outlier Filtration   ──► Removed User 6390605 (49,854 rounds)
                                            ▼
                             Clean Sample: 90,188 Players
```

### A. Duplicate User ID Check
- Evaluated `userid.duplicated().sum()`.
- **Finding**: **0 duplicate users**. All records represent unique device installations.

### B. Sample Ratio Mismatch (SRM) Test
We evaluated the observed assignment counts against the intended 50/50 allocation ratio using a **Chi-Square Goodness-of-Fit Test**:
* **Observed Control (`gate_30`)**: 44,700 players (49.56%)
* **Observed Test (`gate_40`)**: 45,489 players (50.44%)
* **Expected Ratio**: 45,094.5 (50.00%) vs 45,094.5 (50.00%)
* **Chi-Square Statistic**: $\chi^2 = 6.9024$
* **p-value**: **$p = 0.0086$** ($p < 0.01$)

> [!WARNING]
> **SRM Alert Detected ($p = 0.0086 < 0.01$)**: The sample ratio deviates slightly from the expected 50/50 split. While the absolute imbalance is modest (49.56% vs 50.44%), an SRM indicates possible unrecorded tracking events, differential network dropouts, or bot filtering differences between variants. We proceed with analysis while highlighting this structural limitation in our decision memo.

### C. Outlier Identification & Treatment
- The 99th percentile of game rounds is **493 rounds**, and the 99.9th percentile is **1,073 rounds**.
- A single user (`userid: 6390605` in `gate_30`) logged **49,854 gamerounds** in 14 days (an average of 3,561 rounds per day — physically impossible human gameplay).
- **Treatment**: Purged this single bot/anomalous record, establishing a clean sample of **90,188 active players** (44,699 in `gate_30`; 45,489 in `gate_40`).

---

## 5. Statistical Hypothesis Testing & Experimental Results

```
Retention Rate Comparison (Control Level 30 vs Test Level 40):
┌───────────────────────────┬─────────────────┬─────────────────┬────────────────────┬───────────┬─────────────┐
│ Metric                    │ Control (Gate30)│ Test (Gate40)   │ Abs Difference     │ z-stat    │ p-value     │
├───────────────────────────┼─────────────────┼─────────────────┼────────────────────┼───────────┼─────────────┤
│ 1-Day Retention (Sec.)    │ 44.82%          │ 44.23%          │ -0.59% pts (-1.3%) │ -1.7871   │ 0.0739 (NS) │
│ 7-Day Retention (Primary) │ 19.02%          │ 18.20%          │ -0.82% pts (-4.3%) │ -3.1574   │ 0.0016 (SIG)│
└───────────────────────────┴─────────────────┴─────────────────┴────────────────────┴───────────┴─────────────┘
*NS: Not Significant at Bonferroni alpha = 0.025 | SIG: Statistically Significant
```

### A. Primary Metric: 7-Day Retention (`retention_7`)
* **Control (`gate_30`) Retention Rate**: **19.02%** ($8,501 / 44,699$)
* **Test (`gate_40`) Retention Rate**: **18.20%** ($8,279 / 45,489$)
* **Absolute Risk Difference**: **-0.82 percentage points**
* **Relative Lift**: **-4.30% relative decrease**
* **95% Wald Confidence Interval**: `[-1.33%, -0.31%]`
* **Two-Proportion z-Statistic**: $z = -3.1574$
* **p-value**: **$p = 0.00159$**
* **Cohen's $h$ Effect Size**: $h = -0.02103$
* **Statistical Conclusion**: **Reject $H_0$**. The decrease in 7-day retention is statistically significant even after the stringent Bonferroni correction ($p = 0.00159 < 0.025$).

### B. Secondary Metric: 1-Day Retention (`retention_1`)
* **Control (`gate_30`) Retention Rate**: **44.82%** ($20,034 / 44,699$)
* **Test (`gate_40`) Retention Rate**: **44.23%** ($20,119 / 45,489$)
* **Absolute Risk Difference**: **-0.59 percentage points** (Relative: -1.32%)
* **95% Wald Confidence Interval**: `[-1.24%, +0.06%]`
* **Two-Proportion z-Statistic**: $z = -1.7871$
* **p-value**: **$p = 0.07392$**
* **Statistical Conclusion**: **Fail to Reject $H_0$** ($p = 0.0739 > 0.025$). The difference in Day-1 retention is not statistically significant.

---

## 6. Non-Parametric Bootstrap Cross-Check ($B = 10,000$ Resamples)

To avoid relying strictly on normal asymptotic approximations, we executed an empirical bootstrap simulation with **10,000 resamples**:

* **Bootstrap 1-Day Difference Mean**: $-0.59\%$ points (95% Empirical CI: `[-1.23%, +0.05%]`). Probability that Gate 40 is worse: **96.2%**.
* **Bootstrap 7-Day Difference Mean**: **$-0.82\%$ points** (95% Empirical CI: `[-1.33%, -0.32%]`).
* **Empirical Probability**: **99.9% probability** that moving the gate to Level 40 reduces 7-day retention ($P(\Delta < 0) = 0.999$).
* *The non-parametric bootstrap perfectly corroborates the parametric z-test results.*

---

## 7. Statistical Power & Minimum Detectable Effect (MDE)

* **Current Sample Size**: 44,699 players per variant ($N_{\text{total}} = 90,188$).
* **Significance Level**: $\alpha = 0.025$ (Bonferroni-corrected).
* **Target Power**: $80\%$ ($\beta = 0.20$).
* **Achieved Statistical Power for 7-Day Metric**: **81.65%** (sufficient power to reliably detect the observed effect).
* **Minimum Detectable Effect (MDE)**:
  - Cohen's $h = 0.0206$
  - Equivalent to **0.82 percentage points** (or $\sim 4.3\%$ relative lift).

### Sample Size Requirements for Detecting Smaller Shifts:
* To detect a **1.0% absolute lift** (+5.3% rel): Requires **29,860 players / variant** (59,720 total).
* To detect a **0.5% absolute lift** (+2.6% rel): Requires **118,289 players / variant** (236,578 total).
* To detect a **0.2% absolute lift** (+1.1% rel): Requires **734,938 players / variant** (1.47M total).

---

## 8. Product Decision & Strategic Rationale

### Recommendation: DO NOT SHIP (Keep Gate at Level 30)

#### 1. Hedonic Adaptation & The "Forced Pause" Effect:
In casual mobile puzzle games, continuous play leads to cognitive fatigue and diminishing returns of satisfaction. The Level 30 gate forces a temporary pause, allowing players to step away, process their accomplishment, and rekindle their desire to play. When the gate is delayed to Level 40, players play until they experience burnout or hit a frustrating loss, permanently abandoning the app.

#### 2. Downstream LTV Destruction:
7-day retention is the strongest early predictor of 30-day and 90-day Lifetime Value (LTV). A **-4.30% relative contraction in 7-day retention** represents a compounding loss of active daily players that no top-of-funnel acquisition can offset.

---

## 9. Critical Limitations of the Experiment

1. **Presence of Sample Ratio Mismatch (SRM)**: The Chi-Square test yielded $p = 0.0086$, indicating a slight variant imbalance (50.44% vs 49.56%). While unlikely to reverse the $-4.3\%$ retention deficit, engineering teams must audit the hash assignment service before running subsequent tests.
2. **Short 7-Day Window**: The experiment lacks 14-day, 30-day, and 60-day tracking to evaluate whether delayed-gate players recover engagement later.
3. **Absence of In-App Purchase (IAP) & Ad Revenue**: The dataset records zero financial telemetry. It is possible (though unlikely) that while Level 40 players retain slightly less, they convert at higher ARPU by spending aggressively to bypass the Level 40 gate. Future experiments must log `iap_revenue_usd` and `ad_impressions`.

---

## 10. Reproducibility Guide

```bash
# 1. Download and extract Cookie Cats dataset via Kaggle API
python project4_ab_test_cookie_cats/scripts/download_data.py

# 2. Execute full statistical pipeline (SRM, Z-test, Bootstrap, Power Analysis)
python project4_ab_test_cookie_cats/scripts/run_ab_analysis.py
```

