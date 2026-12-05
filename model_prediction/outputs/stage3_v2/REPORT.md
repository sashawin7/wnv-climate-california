# Corrected run report: every weather model re-run with separate lag-matrix copies

**Date:** 2026-11-14 (ran unattended overnight, 02:00–03:40).

**What this is.** The fix you approved for D20. Every model with a weather term was
re-run with its own identical copy of the lag matrix for each weather term (`te()` term).
- The model on paper did not change. Nothing else changed either: the same terms, basis
  sizes, fitting method, folds, scores, seeds, checks and decision rules (DEVIATIONS.md D21).
- **These corrected results are now the main results**, as decided in D21 before any of them
  existed.
- The original results are untouched in `outputs/folds/`, `outputs/stage2/`,
  `outputs/stage3/` and `outputs/figures/`, and are compared side by side below (§2).

---

## Morning summary

**Everything you asked for finished. Nothing was skipped, and nothing is incomplete.**
- **Step 0:** D21 was written before any code ran.
- **Step 1 (test data):** the fix works. All three known weather effects are recovered (§6).
- **Stage 2:**
  - 100 main folds, 20 S2 folds and the full fit;
  - scores, bootstrap, rules R1–R4 and checks C1–C7;
  - check C6 with `mgcv`'s standard code (it now works).
- **Stage 3:**
  - the 2026 test;
  - Figures 2–4, now including the precipitation panels that Stage 3 had to skip;
  - sensitivity analyses S1, S3, S5, S6 and S8;
  - a reproducibility refit.
- **Fits:** all 182 corrected fits converged first time, with no warnings. No fit failed, so
  the "record and skip" rule (D17) was never needed. Fitting took 71 minutes.
- **Records:** `run_all` updated, `MANIFEST.txt`, this report.

**What changed in the conclusions.**

1. **"Weather made predictions slightly but reliably worse" no longer holds.** In the
   corrected run, the main model SW was 0.21% worse than the season-only model S per
   county-week. The 95% interval runs from −0.46% to +0.03%, so it includes zero. The plain
   reading is now: **weather made no measurable difference**, rather than weather made
   things worse. The decision is the same: R1 does not pass, so weather did not add skill.
2. **Weather alone (W) is now about as good as season alone**: −0.0031, interval
   [−0.0075, +0.0012]. Before, W was clearly worse (−0.0072). Weather can stand in for the
   calendar, but it adds nothing on top of it.
3. **Drought (S8) no longer makes things reliably worse.** The interval now includes zero.
   It still does not help.
4. **SW's statewide uncertainty bands are now too narrow, like S's:** they held 79% of
   weeks, where 90% was the target (88% before). Figure 2 labels both bands accordingly.
5. **Figure 4 now has precipitation.** One wet week (about 16 mm) goes with about 10–24%
   more predicted cases 11–16 weeks later.

**What did not change.**
- No decision rule passes, before or after.
- No model can predict how big a season will be.
- In early 2026, S and SW both predicted the statewide count almost exactly (82 and 81
  predicted, 84 observed).
- The temperature and humidity curves are nearly identical to the original ones.
- Models with only two weather terms (SW without temperature, humidity or precipitation)
  were **not affected at all**: their corrected predictions match the originals to about
  10⁻⁵. D20 had wrongly listed them as possibly affected. The problem only arose with three
  or more weather terms sharing the matrix.

**Things to note. Nothing blocks you.**
1. **The "redundant columns" behind the old C6 crash did not disappear**: each weather
   surface still has 24 columns but only 21 independent ones. This comes from adding the
   surface up over 17 lags, not from sharing the matrix, and it is harmless. `mgcv`'s
   standard concurvity code now runs anyway, and so does the `discrete = FALSE` fallback on
   test data (it was not needed).
2. **The extra "same weeks" context on the 2026 chart** (D18, not pre-specified) is kept and
   labelled as before. Your decision to keep or drop it still stands open.
3. **Check C7's drift for SW** is now just short of significance (Spearman ρ = −0.44,
   p = 0.055; before, p = 0.048). It is the same pattern: recent seasons have fewer
   on-season cases than predicted.
4. **The original Stage 2 and Stage 3 reports still describe the original results.** I left
   them unchanged, as asked. This report supersedes them for every weather-model number.
   The Stage 1–3 manifests are now out of date for `DEVIATIONS.md`, `run_all` and
   `src/write_manifest.py`, which changed tonight. This is expected: each manifest records
   its own stage.

---

## 1. Answers to the four questions (plan §1), from the corrected results

### Q1. How well does weather predict on-season cases?

**No better than knowing the county and the time of year.**
- The main model (SW) and the season-only model (S) predicted held-out seasons about equally
  well. SW scored 0.0021 lower per county-week (0.21% less probability given to what
  actually happened), with a 95% interval of [−0.0046, +0.0003]. It beat S in 8 of the 20
  seasons.
- Weather alone (W) was also about as good as S: −0.0031 [−0.0075, +0.0012].
- Statewide, both models' weekly predictions were off by about 7.6 cases a week on average.
- **Forward-in-time check (S1, mentioned in the main text, as approved):** when each season
  is predicted only from earlier seasons, SW is worse than S by −0.0073 [−0.0132, −0.0021],
  in 15 test seasons 2011–2025. In a true forecast setting, adding weather cost a little
  accuracy.

Figure 3 shows this.

### Q2. What does the model get right, and what does it get wrong?

**Right:**
- the seasonal shape: cases start in July and peak around weeks 37–39 (peak week off by
  2–3 weeks on average);
- which counties have cases;
- the share of weeks with no cases (92.2% observed, 92.1% predicted);
- honest probabilities at the county level (flat PIT histograms).

**Wrong: the size of a season.** Every model predicts roughly the same average-sized season
each year:
- **2014:** 694 cases observed; S predicted 239, SW 300;
- **2025:** 86 observed; S predicted 278, SW 304 (Figure 2).

SW's predicted season totals barely track the observed ones (correlation −0.14; S: −0.75).
The errors drift over time: recent seasons have fewer on-season cases than predicted, which
fits the growing reporting delays (C7). Statewide 90% bands for both S and SW held only 79%
of weeks, so both are somewhat over-confident.

### Q3. Real predictive information, or just the shared seasonal pattern?

**The shared seasonal pattern.** Two independent pieces of evidence agree:
- **Figure 1 (no model involved).** Raw correlations between weather and incidence are
  sizeable: up to 0.28 for temperature and 0.21 for humidity 10 weeks earlier, and −0.16 for
  precipitation 15 weeks earlier. After each county's normal seasonal pattern is removed
  from both, every correlation is close to zero (largest 0.045).
- **Model comparisons:**
  - Weather alone does about as well as the calendar alone (W vs S).
  - Weather on top of the calendar adds nothing measurable (SW vs S).
  - The model could tell weather apart from the season (C6 not flagged: concurvity
    "estimate" 0.10–0.23, limit 0.8), so this is not a case of the two being
    inseparable.
  - Weather anomalies (S3) and drought (S8) did not help either.

One small hint, not a test: W's predicted season totals are uncorrelated with the observed
ones (−0.07). S's are strongly negatively correlated (−0.75), which is expected for a model
with no year-specific information. So weather may carry a little information about season
size, but far too little to improve the scores.

### Q4. Which climate variables matter most?

**None reliably adds skill on top of the other two** (R2 fails for all three):
- **Temperature:** removing it changed nothing (gain −0.0001).
- **Precipitation:** removing it changed nothing (gain −0.0001).
- **Humidity:** removing it made predictions very slightly better (−0.0018; 98.3% interval
  [−0.0036, +0.0000]).

No ranking of importance is supported.

**What the model learned (Figure 4) is plausible:**
- **Temperature:** sustained weekly means of about 22–28 °C go with 3–4 times more predicted
  cases than 19 °C. A single hot week (26 °C) matters most 5–9 weeks later (about +20%).
- **Precipitation:** a single wet week (about 16 mm) goes with about 10–24% more predicted
  cases 11–16 weeks later.
- **Humidity:** effects are small (within about ±5% for one week).

But these shapes did not translate into better predictions of unseen seasons.

---

## 2. Original vs corrected, side by side

"Gain" is the improvement in average log score per county-week, season by season (positive =
better than the reference). "Passes" means the gain is above zero and its whole interval is
above zero. R1, R3 and the sensitivity tests use 95% intervals, and R2 uses 98.3%. The full
table, including R2 and R3 within S5 and S6, is in `comparison_original_vs_corrected.md` /
`.csv`.

### Main rules (Stage 2) and S2

| Rule | Comparison | Original (shared lag matrix) | Corrected (separate copies) | Result, corrected |
|---|---|---|---|---|
| **R1** | SW vs S | −0.0035 [−0.0065, −0.0007]; won 6/20 | **−0.0021 [−0.0046, +0.0003]; won 8/20** | Does not pass (no longer reliably worse) |
| **R2** temperature | SW vs SW − T | −0.0015 [−0.0044, +0.0016]; 7/20 | −0.0001 [−0.0020, +0.0020]; 9/20 | Does not pass |
| **R2** humidity | SW vs SW − H | −0.0032 [−0.0070, +0.0003]; 9/20 | −0.0018 [−0.0036, +0.0000]; 6/20 | Does not pass |
| **R2** precipitation | SW vs SW − P | −0.0015 [−0.0047, +0.0010]; 11/20 | −0.0001 [−0.0015, +0.0011]; 11/20 | Does not pass |
| **R3** (no pass/fail) | W vs S | −0.0072 [−0.0112, −0.0034]; 4/20 | **−0.0031 [−0.0075, +0.0012]; 8/20** | Weather alone now about as good as S |
| **R4** | Final model | SW | SW | Unchanged (fixed in advance) |
| **S2** county-specific timing | S2-SW vs S2-S | −0.0037 [−0.0062, −0.0014]; 7/20 | −0.0030 [−0.0054, −0.0007]; 5/20 | Does not pass (still slightly, reliably worse) |

### Sensitivity analyses (Stage 3). These never change R1–R4

| Analysis | Comparison | Original | Corrected | Result, corrected |
|---|---|---|---|---|
| **S5** 2006–2014 | R1: SW vs S | −0.0032 [−0.0095, +0.0021]; 4/9 | +0.0004 [−0.0042, +0.0041]; 6/9 | Does not pass |
| | R2: T / H / P | −0.0024 / −0.0045 / −0.0030 | +0.0012 / −0.0009 / +0.0006 | None passes |
| | R3: W vs S | −0.0062 [−0.0135, +0.0007] | +0.0003 [−0.0073, +0.0062] | (no pass/fail) |
| **S5** 2015–2025 | R1: SW vs S | −0.0037 [−0.0060, −0.0012]; 2/11 | −0.0042 [−0.0065, −0.0020]; 2/11 | Does not pass (reliably worse) |
| | R2: T / H / P | −0.0007 / −0.0021 / −0.0003 | −0.0012 / −0.0025 / −0.0008 | None passes |
| | R3: W vs S | −0.0080 [−0.0122, −0.0044] | −0.0059 [−0.0103, −0.0010] | (no pass/fail) |
| **S6** CRPS instead of log score | R1: SW vs S | −0.0014 [−0.0035, +0.0006]; 9/20 | −0.0007 [−0.0032, +0.0017]; 10/20 | Does not pass |
| | R2: T / H / P | −0.0001 / −0.0018 / −0.0011 | +0.0006 / −0.0011 / −0.0005 | None passes |
| | R3: W vs S | −0.0016 [−0.0044, +0.0012] | −0.0007 [−0.0045, +0.0029] | (no pass/fail) |
| **S1** forward-in-time (test 2011–2025) | R1: SW vs S | −0.0100 [−0.0205, −0.0022]; 2/15 | −0.0073 [−0.0132, −0.0021]; 5/15 | Does not pass (reliably worse) |
| **S3** weather as anomalies | SW (anomalies) vs S | −0.0161 [−0.0232, −0.0093]; 4/20 | −0.0101 [−0.0187, −0.0032]; 6/20 | Does not pass (reliably worse) |
| **S8** add drought | SW + drought vs SW | −0.0136 [−0.0263, −0.0031]; 8/20 | −0.0040 [−0.0093, +0.0002]; 7/20 | Does not pass (no longer reliably worse) |

### 2026 test (weeks 22–35; 84 cases observed; one season, so no interval)

| Model | Original: gain vs S; predicted cases | Corrected: gain vs S; predicted cases | Corrected: 2026 gain is above how many of the 20 held-out seasons' gains |
|---|---|---|---|
| S | 0; 82 | 0; 82 (S not refitted) | — |
| W | −0.0011; 77 | +0.0009; 92 | 12 of 20 |
| **SW** | +0.0001; 70 | **+0.0036; 81** | 16 of 20 |
| SW − temperature | +0.0014; 83 | +0.0014; 83 | 16 of 20 |
| SW − humidity | +0.0037; 82 | +0.0037; 82 | 17 of 20 |
| SW − precipitation | +0.0027; 81 | +0.0027; 81 | 16 of 20 |

**In plain words:**
- **The overall picture is the same before and after:** weather never reliably helped,
  under any score, period, testing design or form of the weather data.
- **What changed is mainly how bad weather looked.** Most corrected gains are closer to zero
  (R1, R3, S8, S6, S5 early period).
- **Where the correction changed nothing.** The two-weather-term models' numbers are
  identical, as expected from §5. The forward-in-time check (S1), the anomalies check (S3),
  S2 and the 2015–2025 period still show SW slightly but reliably worse than S.
- **"Does not help" is robust; "hurts" is not.** "Reliably worse" depends on the score, the
  period and the testing design.

---

## 3. The 2026 final test

**This covers the early season only:** 2026 weeks 22–35 (June to August), before the
typical statewide peak (median week 39). The CDPH file's last 2026 week is 39, and the last
four weeks (36–39) were excluded because late reports were still arriving (plan §2). That
leaves 812 county-weeks and **84 cases** statewide.

| Model | 2026 log score | Gain vs S | Statewide cases, weeks 22–35 (observed 84) |
|---|---|---|---|
| S | −0.1990 | — | 82 predicted (90%: 55–118) |
| W | −0.1982 | +0.0009 | 92 (66–128) |
| **SW** | **−0.1954** | **+0.0036** | 81 (57–114) |
| SW − temperature | −0.1976 | +0.0014 | 83 (57–123) |
| SW − humidity | −0.1953 | +0.0037 | 82 (56–116) |
| SW − precipitation | −0.1964 | +0.0027 | 81 (57–115) |

- In early 2026, SW scored slightly better than S: +0.0036, about 0.36% more probability per
  county-week. That is above 16 of the 20 held-out seasons' gains. All the models were close
  to the observed statewide count.
- **2026 is inside the range of past seasons for every model, so it agrees with them.** Some
  past seasons showed small gains for weather too, and on average weather did not help.
- **Extra context, not pre-specified:** re-scored over the same weeks 22–35, SW's past
  gains range from −0.019 to +0.017, and 2026 is above 17 of 20.
- Every model's 90% band contained every observed statewide week in 2026.
- One season and 14 weeks is a small test. On its own it cannot confirm or overturn
  anything.
- The SW refit matches the corrected full SW fit on the same data exactly (dispersion
  0.444773, effective degrees of freedom 82.312).

---

## 4. Assumption checks, corrected run

| Check | Corrected result | Original |
|---|---|---|
| **C1** convergence | 182/182 fits converged first time, no warnings. No fallback or skip was needed (D17) | 161/161 (Stage 2), 79/79 (Stage 3) |
| **C2** basis size | The seasonal curve was flagged in every fit that has one; doubling did not clear it (reported, as C2 says). No weather surface was flagged (edf 2.0–15.3 of 24); nor was the drought surface (9.0–12.6) | Same pattern |
| **C3** count distribution | **Pass.** Zeros: 92.23% observed vs 92.18% expected (full fit) and 92.12% (held-out). Rootogram rule passes. S7 is not needed | Pass |
| **C4** honest uncertainty | County-week 90% intervals cover 98.3–98.4% (a counting effect of mostly-zero counties; PIT histograms flat, 0.99–1.01). **Statewide: S 79%, SW 79%**, W 78%, SW − X 77–80%. All below 85% | SW was 88.5% |
| **C5** leftover correlation | Pooled lag-1 residual autocorrelation 0.163 (below 0.2). The Figure 4 season-block bootstrap is not triggered, and Figure 4 intervals are labelled "approximate" | 0.166 |
| **C6** season/weather overlap | **`mgcv`'s standard `concurvity()` now runs** (all three measures). "Estimate" (decides): temperature 0.23, humidity 0.11, precipitation 0.10. Not flagged. "Worst": 0.90, 0.70, 0.65 | Needed the D14 workaround; 0.22 / 0.11 / 0.12 |
| **C7** drift | Observed ÷ predicted season totals fall over time: SW ρ = −0.44 (p = 0.055), S ρ = −0.38 (p = 0.10) | SW ρ = −0.45 (p = 0.048) |

**Secondary scores** (reported, not used for decisions):
- **CRPS skill vs S:** SW −0.5%, W −0.4%, SW − H +0.2%.
- **Statewide weekly mean absolute error:** S 7.6, SW 7.6 cases.
- **Peak-week error:** S 2.5, SW 2.6 weeks.
- **Season-total correlation:** S −0.75, SW −0.14, W −0.07.

---

## 5. What the fix actually changed

- **Models with three or more weather terms changed:** W, SW, S2-SW, S1's SW, S3 and S8.
  For SW's held-out predictions:
  - the median county-week prediction moved by a factor of 1.3;
  - 36% of county-weeks moved by more than 1.5×;
  - the largest changes were in small counties with near-zero predicted rates.

  Statewide totals moved less (2014: 251 → 300 predicted; 2025: 297 → 304).
- **Two-surface models did not change:** SW − T, SW − H and SW − P agree with the originals
  to about 10⁻⁵ on the log scale. So `mgcv`'s mishandling needed at least three surfaces
  sharing one lag matrix. D20's list of possibly affected models was too broad, and this is
  recorded in D21.
- **Internal consistency is restored.**
  - For SW fitted on 2006–2025, mgcv's discretized prediction and the exact prediction now
    agree to 0.005 on the log scale. Before the fix, the gap was 1.00, almost all of it from
    the precipitation term.
  - The Figure 4 curves are the same by both routes.
- **The reproducibility check passes.** The corrected SW 2014 fold, refitted from scratch,
  matches the saved one exactly (largest difference 0, across predicted means, dispersion,
  both scores, quantiles and all 1,000 simulation draws).

---

## 6. Step 1: the test on simulated data (`lag_check.txt`)

The pass rule was fixed in D21 before running.
- **Part A (the original check, rerun):** identical to the saved Stage 3 output, 22 of 22
  lines.
- **Part B (known effects in all three weather variables):**
  - **With separate copies, all three effects were recovered**, by both prediction routes.
    The largest errors against the truth were 0.022, 0.004 and 0.033 on the log scale,
    against limits of 0.025, 0.015 and 0.058. The fit agreed with its exact prediction to
    0.003.
  - **With the shared matrix, the model failed.** Its own fitted values differed from the
    specified model by up to 1.63 on the log scale. The precipitation-like curve was wrong
    (error 0.27 against a limit of 0.058), while temperature and humidity looked close.
- **Part C (diagnostics):**
  - **Redundant columns:** each surface has 24 columns of rank 21 either way. The shared
    version also lost one column from the second and third surfaces; those were the
    unwanted constraints.
  - **`bam(discrete = FALSE)`:** fails with the shared matrix (the D15 error, reproduced)
    and runs with separate copies.

**Verdict: the fix works on test data**, so the re-run went ahead.

A separate mechanics test ran the new code once on real weather values with **simulated
case counts**, before launch (D21). It was then deleted.

---

## 7. Limitations

- **Season size.** No model can predict whether a season will be big or small. This is the
  largest source of error (2014 under-predicted by about 2.3–2.9×; 2025 over-predicted by
  about 3.2–3.5×). Weather at lags of 0–16 weeks did not supply that information here.
- **Reporting delays.** The share of a year's cases reported inside weeks 22–44 fell from a
  median of 89% (2006–2012) to 71% (2020–2025). Model errors drift the same way (C7). S5
  shows the "no added skill" conclusion holds in both periods. SW was reliably worse only in
  2015–2025.
- **Over-confident statewide bands.** S's and SW's 90% statewide bands held only 79% of weeks.
  Figure 4's intervals are approximate (C5).
- **Small 2026 test.** One season, 14 weeks, 84 cases, early season only, with the last four
  weeks excluded as incomplete.
- **Things weather cannot capture.** Bird immunity after big outbreak years, mosquito
  control, human behaviour and testing practice all change season size, and none is in the
  models. Drought (S8) did not help. Drought effects beyond 16 weeks were not tested.
- **Testing design.** Leave-one-season-out is not a true forecast. The forward-in-time check
  (S1) gave the same answer, more strongly.
- **Precision.** All the gains are tiny, well under 1% of probability per county-week. "Did
  not help" is a robust reading. "Reliably hurt" depends on the score, the period and the
  testing design.
- **Figure 4 extremes.** The fall in predicted risk for sustained heavy rain (over about
  20 mm every week) and for very cold or very hot sustained temperatures lies where data
  are sparse, and its intervals are very wide.
- **Software.** The fix removes the D20 problem: the fit, both prediction routes and
  simulated known effects now agree. The 3 redundant columns per surface remain; they are
  handled by the penalty and affect nothing scored.

---

## 8. Key numbers for the write-up (corrected run)

All log-score gains are per county-week, relative to the season-only model S, from 20
held-out seasons (2006–2025) unless stated otherwise.

- **Data:** 58 counties × weeks 22–44 × 20 seasons = 26,680 county-weeks; 92% have zero
  cases.
- **Figure 1** (11 counties; unchanged):
  - largest raw correlation: temperature 0.28 (10 weeks earlier), humidity 0.21,
    precipitation −0.16 (15 weeks);
  - after removing the seasonal pattern: all |r| ≤ 0.045.
- **R1 (SW vs S):** −0.0021, 95% [−0.0046, +0.0003]; SW beat S in 8 of 20 seasons. Does not
  pass.
- **R2 (98.3%):** none passes.
  - temperature −0.0001 [−0.0020, +0.0020];
  - humidity −0.0018 [−0.0036, +0.0000];
  - precipitation −0.0001 [−0.0015, +0.0011].
- **R3 (W vs S):** −0.0031, 95% [−0.0075, +0.0012]; 8 of 20 seasons.
- **Mean log scores:** S −0.2914; SW − H −0.2917; SW − T −0.2934; SW − P −0.2934;
  SW −0.2935; W −0.2945.
- **Statewide:**
  - weekly mean absolute error: S 7.6, SW 7.6 cases;
  - 90% band coverage: S 79%, SW 79%;
  - peak-week error: 2–3 weeks.
- **Season size:**
  - 2014: 694 observed vs 239 (S) and 300 (SW) predicted;
  - 2025: 86 observed vs 278 and 304;
  - correlation of predicted with observed season totals: S −0.75, SW −0.14.
- **Sensitivity (none passes):**
  - S2 −0.0030 [−0.0054, −0.0007];
  - S1 forward-in-time −0.0073 [−0.0132, −0.0021];
  - S3 anomalies −0.0101 vs S;
  - S8 drought −0.0040 vs SW [−0.0093, +0.0002];
  - S6 CRPS, R1: −0.0007 [−0.0032, +0.0017];
  - S5: R1 fails in 2006–2014 (+0.0004) and in 2015–2025 (−0.0042).
- **2026 (weeks 22–35):** 84 observed; S predicted 82, SW 81; SW gain vs S +0.0036, above
  16 of 20 past seasons' gains and inside their range.
- **Figure 4 (SW):**
  - 26 °C in one week → about 1.2× predicted cases 6–8 weeks later;
  - 22–28 °C held for 17 weeks → 3–4× against 19 °C;
  - 16 mm of rain in one week → 1.1–1.24× predicted cases 11–16 weeks later;
  - one humid week (8.6 g/kg) → at most about ±5%.
- **Reproducibility:** largest difference 0.
- **The fix:**
  - SW discrete vs exact prediction: 0.005 (was 1.00);
  - two-surface models unchanged (≈10⁻⁵).

---

## 9. What was run, and how

| Step | What | Fits | Time |
|---|---|---|---|
| Step 0 | D21 written in `DEVIATIONS.md` | — | 02:05 |
| Step 1 | `src/v2_lag_check.R` (simulated data); mechanics test (simulated cases) | (test only) | 5 min |
| Stage 2 main | W, SW, SW − T, SW − H, SW − P × 20 seasons | 100 | 28 min |
| Full fit | SW on 2006–2025: checks C3 (in-sample), C5, C6 | 1 | 35 s |
| S2 | Timing guard (41 s × 40 = 0.46 h, under 2 h), then S2-SW × 20 | 20 | 12 min |
| 2026 test | 5 weather models on 2006–2025, scored on 2026; Figure 4 curves from SW | 5 | 1.5 min |
| S1 | SW, test seasons 2011–2025, each trained on earlier seasons | 15 | 3.7 min |
| S3 | SW with weather anomalies × 20 | 20 | 9 min |
| S8 | SW + drought × 20 | 20 | 14 min |
| Reproducibility | SW 2014 refitted from scratch | 1 | 0.4 min |
| Summaries | Stage 2 rules and checks; S5, S6 re-scoring; Stage 3 summaries; comparison table; figures | — | ~1 min |

**Reused, not refitted** (no weather term, so no lag matrix, as checked from their formulas
in `src/v2_common.R`):
- S: the 20 folds and the 2026 fit;
- S1's S folds;
- S2's S folds.

### Files

- **`outputs/stage3_v2/`:**
  - this report and `MANIFEST.txt`;
  - side-by-side: `comparison_original_vs_corrected.md` / `.csv`;
  - all Stage 3 numbers: `stage3_results_log.txt`;
  - sensitivity rules: `sensitivity_rules.csv`, `s1_/s3_/s8_season_logscores.csv`;
  - 2026: `final2026_*.csv` and `final2026/` (fits);
  - Figure 4: `fig4_curves.csv`, `fig4_curves_discrete_vs_exact.csv`;
  - Figure 2: `fig2_statewide_series.csv`;
  - reproducibility: `repro_check.csv`, `repro_folds/`;
  - Step 1: `lag_check.txt`, `lag_check_verdict.txt`;
  - context table: `heldout_same_weeks_totals_SW.csv`;
  - logs: `run_log.txt` (timestamped, with process IDs), `fit_stdout.txt`,
    `summarize_stdout.txt`, `lag_check_stdout.txt`.
- **`outputs/stage2_v2/`:** the corrected Stage 2 summary:
  - `stage2_results_log.txt`;
  - `decision_rules.csv`, `logscore_gain_vs_S.csv`, `season_scores.csv`,
    `secondary_scores.csv`;
  - checks `c2_*` to `c7_*`, including `c6_method.txt` and `c6_term_rank.csv`;
  - S2: `s2_*`;
  - full fit: `full_fit_*`.
- **`outputs/folds_v2/`:** 175 corrected fold sets (W, SW, SW − T/H/P, S2-SW, S1-SW,
  S3-SW, S8-SWD), each with four files.
- **`outputs/figures_v2/`:**
  - Figures 1–4 and the 2026 chart (PNG at 300 dpi, plus SVG). Figure 1 is copied
    unchanged;
  - `CAPTIONS.md`.
- **Code:**
  - `src/v2_common.R`: the only change to the model code, the separate lag copies;
  - `src/v2_fit.R`, `src/v2_full_fit_checks.R`;
  - `src/v2_lag_check.R`, `src/v2_mechanics_test.R`;
  - `src/v2_summarize_stage2.py`: runs `src/stage2_summarize.py` unchanged;
  - `src/v2_summarize_stage3.py`, `src/v2_figures.py`, `src/v2_compare.py`.
- **Rebuild:** `STAGES=v2 bash model_prediction/run_all` (or simply `run_all`, which now
  includes v2). Finished fits are skipped.
