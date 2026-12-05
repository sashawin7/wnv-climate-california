# Deviations from ANALYSIS_PLAN.md

Every change to the frozen plan (`ANALYSIS_PLAN_frozen_2026-11-13.md`,
SHA-256 `92e601e43022bd3b1fd86386c2fb1351cd2d23db2f763e5a0be71db6ca6e143c`) is logged here:
what changed, when, why, who approved it, and whether any results had been seen.

---

## D1. One timed test fit during Stage 1

- **Date:** 2026-11-13 (Stage 1).
- **Plan text affected:** Section 10, Stage 1 ("No model fitting") and Section 6 ("Nothing is
  fitted until I approve the proposal").
- **Change:** one fit of the proposed main model (SW) on 19 of the 20 analysis seasons, used
  only to time it so the proposal can give a realistic run-time estimate.
- **Approved by:** the plan author, in the written Stage 1 instructions for this session
  ("this one test fit is allowed; report its time only, not its predictions or scores").
- **Safeguards:** the script (`src/stage1_timed_fit.R`) makes no predictions and computes no
  scores. It saves only the elapsed time, whether the fitting algorithm reported convergence,
  the data size and the software versions (`outputs/stage1/timed_fit.txt`). The fitted model
  is discarded and no coefficients, smooths or summaries are printed or saved.
- **Results seen before the change:** none. No model results exist.
- **Outcome:** the fit used `mgcv::gam(family = nb(), method = "REML")` with the originally
  proposed county-specific seasonal curves (`s(week, county, bs = "fs")`). It **did not
  finish**: started 12:24:30, stopped on the plan author's instruction at 12:56:29 (about
  32 minutes wall clock, about 29 minutes CPU, single-threaded). Nothing was written by the
  script (`outputs/stage1/timed_fit.txt` was never created). No results of any kind exist.

## D2. A second timed test fit, with a faster fitter and a simpler seasonal term

- **Date:** 2026-11-13 (Stage 1), after D1 failed to finish.
- **Plan text affected:** the same as D1 (Section 10, Stage 1; Section 6).
- **Change:** one more timed fit of SW, on the same 19 seasons (2007–2025) as D1, with two
  changes the plan author specified:
  (1) one shared seasonal curve plus a shrunk county effect, `s(county, bs = "re")`, in
  place of the county-specific `fs` term;
  (2) `bam(..., family = nb(), method = "fREML", discrete = TRUE, nthreads = 12)` in place of
  `gam(..., method = "REML")`.
- **Approved by:** the plan author, in writing, 2026-11-13 ("I approve one more timed test
  fit, under the same rules as D1").
- **Safeguards:** the same as D1. `src/stage1_timed_fit_bam.R` records only the elapsed time,
  the convergence flag, the data size and software versions (`outputs/stage1/timed_fit.txt`).
  No predictions, scores, coefficients or summaries.
- **Results seen before the change:** none.
- **Outcome:** finished in **26.7 s** (read 1.7 s), converged, no warnings (25,346 rows,
  58 counties, 12 threads). No other output. Recorded in `outputs/stage1/timed_fit.txt`.

---

The entries below record changes from the draft `STAGE1_PROPOSAL.md` made when the plan
author reviewed it on 2026-11-13. They are changes to methods (plan §6), not to
`ANALYSIS_PLAN.md` itself. **No model results had been seen for any of them**: no
predictions or scores exist, and the only fits (D1, D2) recorded time and convergence only.

## D3. Fitting method: `bam(discrete = TRUE)` for all models

- **Draft:** `gam(..., family = nb(), method = "REML")`.
- **Approved:** `bam(..., family = nb(), method = "fREML", discrete = TRUE, nthreads = 12)` for
  every model in Stage 2 and 3. Folds (held-out seasons) run **one at a time**, each using
  12 threads, rather than many fits in parallel.
- **Why:** D1 (`gam`) did not finish in 32 minutes. D2 (`bam`) took 26.7 s. The plan author
  had made the switch conditional on D2 finishing "in a few minutes".
- **Knock-on change to check C1** (convergence fallback): the draft said "refit with `bam()`",
  which is now the main fitter. The fallback becomes "refit that fold once with
  `bam(..., discrete = FALSE)` (the same model without the discretization approximation);
  if it still fails, stop and ask." Flagged in the Stage 1 report for the plan author to
  confirm.

## D4. Seasonal term: one shared curve plus a shrunk county effect

- **Draft:** S and SW used a shared curve plus shrunk county-specific seasonal curves,
  `s(week, bs="cr", k=10) + s(week, county, bs="fs", xt="cr", k=5)`. W used `s(county, bs="re")`.
- **Approved (answer to Q2):** all main models use `s(county, bs = "re")` for the county
  effect. S and its derivatives (SW and SW − X) add one shared curve, `s(week, bs = "cr", k = 10)`.
  County-specific timing becomes sensitivity analysis **S2**.
- **Condition:** if S2 is projected to take more than a few hours with `bam`, Claude Code
  stops and tells the plan author before running it (Stage 2).

## D5. Sensitivity analyses

- **Kept:** S1 (forward-in-time testing: sensitivity only, but mentioned in the main text,
  answer to Q6), S3 (weather anomalies), S5 (results by period, answer to Q3), S6 (CRPS
  as the decision score) and S7 (zero-inflated Poisson, **only if check C3 fails**).
- **Added:** S2 (county-specific seasonal timing, see D4).
- **Approved from the optional list:** S8 (add drought, US Drought Monitor DSCI, lags 0–16),
  **as a sensitivity analysis only** (answer to Q5). This is the approval plan §4 requires
  for any drought variable.
- **Struck:** S4 (lags 0–8), S9 (minimum temperature), S10 (VPD) (answer to Q8).

## D6. Other decisions recorded at approval (these confirm the draft; nothing else changes)

- **Q1:** model fitting uses R 4.6.0 with `mgcv` (1.9.4, shipped with R). No new packages.
  R's temp files go to `model_prediction/.cache/rtmp`.
- **Q3:** the growing reporting delay is accepted and reported, and S5 is run.
- **Q4:** Figure 1's 11 highest-burden counties are ranked by total on-season cases,
  2006–2025.
- **Q7:** accepted. The write-up must say that the 2026 test covers the early season only.
- **Q9:** Figure 2 seasons are 2014, 2025, 2006 and 2019.
- **Assumption checks C1–C7:** approved as written (C1 as amended in D3).

---

The entries below were made at the start of Stage 2 (2026-11-13), **before any Stage 2 model
was fitted to the project data**. The only fitting done before them was a mechanics test on
simulated toy data (no project data), run to confirm which `mgcv` functions work with the
approved model terms.

## D7. Check C2 for the weather surfaces: an edf rule replaces k.check

- **Date:** 2026-11-13, start of Stage 2. **No results seen.**
- **Problem:** C2 says "`mgcv` basis-dimension test (`k.check`): k-index < 0.9 with p < 0.05".
  `mgcv` 1.9.4's `k.check` returns no value (NA) for any term built from matrix arguments,
  which includes all three weather lag surfaces `te(X_lag0..16, L)`, and for factor terms
  (the county random effect). Confirmed from the `k.check` source code and on toy data. So
  C2 cannot be run as written for the weather terms.
- **Approved change (plan author, 2026-11-13):**
  - **Seasonal curve `s(week)`:** `k.check` exactly as written.
  - **Each weather surface:** flagged if its effective degrees of freedom (edf) reach 90% or
    more of its maximum (k' = 24). This follows `mgcv`'s own guidance (`?choose.k`): a basis
    can only be too small when the edf approaches k'.
  - **County random effect** (and S2's county-specific `fs` term): not applicable. A random
    effect has one coefficient per county, so there is no basis size to choose.
  - **Fallback, unchanged:** a flagged term's basis size is doubled once in that fold
    (`s(week)`: k = 10 → 20; weather surface: k = c(5,5) → c(10,10)) and the fold is refitted.
    If the term is still flagged, it is reported.

## D8. Check C3: a fixed definition of a "systematic pattern" in the rootogram

- **Date:** 2026-11-13, start of Stage 2. **No results seen.**
- **Problem:** C3 runs S7 if the expected share of zeros is off by more than 2 percentage
  points "or the rootogram shows a systematic pattern". The second condition was a judgment
  call, so it is fixed here before any results exist.
- **Approved definition (plan author, 2026-11-13):** a systematic pattern means two or more
  *neighbouring* case counts between 1 and 20 where the hanging-rootogram gap,
  sqrt(observed frequency) − sqrt(expected frequency), lies beyond the standard ±1 reference
  lines (Tukey's limits; Kleiber & Zeileis 2016) *in the same direction*. C3 is checked on
  SW fitted to all 20 seasons and on SW's pooled held-out predictions. A failure in either
  (zeros rule or rootogram rule) triggers S7.

## D9. Check C6: which concurvity measure decides

- **Date:** 2026-11-13, start of Stage 2. **No results seen.**
- **Approved (plan author, 2026-11-13):** `mgcv::concurvity(full = FALSE)` gives three
  measures ("worst", "observed", "estimate"). The **"estimate"** measure decides. A weather
  variable is flagged if its pairwise concurvity with the seasonal curve exceeds 0.8 in
  either direction. All three measures are reported.

## D10. Which sensitivity analyses run in Stage 2

- **Date:** 2026-11-13, start of Stage 2. **No results seen.**
- **Confirmed (plan author, 2026-11-13):** Stage 2 runs **S2** (its first fold timed first,
  and the rest run only if the projection is 2 hours or less) and **S7, only if C3 fails**
  (C3's fallback). S1, S3, S5, S6 and S8 stay in Stage 3, as plan §10 says.

## D11. Implementation details fixed before any results (Claude Code's choices)

- **Date:** 2026-11-13, start of Stage 2. **No results seen.** These fill in details that the
  proposal does not spell out. None of them changes a score, a rule or a model.
  - **Data:** rows for 2026 are dropped by their year field before any other field is parsed,
    so no 2026 case value is ever read into the analysis.
  - **C1:** a fit passes if it raises no error and `mgcv` reports convergence. Warnings are
    logged but do not fail C1. If the `discrete = FALSE` refit also fails, the run stops.
  - **C2:** `k.check` uses its default subsample of 5,000 rows and 400 permutations, with
    the seed set to 20261113 before each call. All terms flagged in a fold are doubled
    together in one refit. That refit goes through C1 too, and its predictions are the ones
    scored.
  - **Per-row scores**, computed in R when each fold finishes: log score =
    `dnbinom(y, size = theta, mu, log = TRUE)`. CRPS = ranked probability score, the sum over
    counts 0..K of (F(k) − 1{y ≤ k})², with K = max(y, the 1 − 10⁻¹⁰ quantile). Python
    aggregates them and independently recomputes the log score with `scipy` as a cross-check.
  - **Simulation** (proposal §9): 1,000 coefficient draws from `mgcv`'s posterior covariance,
    each followed by one negative binomial draw per county-week, seed 20261113 per fold. Run
    for all six models (and S2), and summed to statewide weekly totals. These draws give the
    statewide 50% and 90% intervals (C4, secondary scores, Figure 2 in Stage 3).
  - **C4:** a county-week's 90% interval is the 5th–95th percentile of its negative binomial
    distribution (endpoints included). A statewide week's interval is the 5th–95th percentile
    of the 1,000 draws. The PIT histogram uses the non-randomized PIT for counts (Czado,
    Gneiting & Held 2009), with 10 bins.
  - **C3 held-out:** SW's held-out predictions pooled over the 20 folds. Expected frequency of
    each count = the sum of the predicted negative binomial probabilities.
  - **C5:** randomized quantile residuals of SW fitted to all 20 seasons (seed 20261113).
    Lag-k autocorrelation = the Pearson correlation of residual pairs k weeks apart within
    the same county-season, pooled over the 11 counties of Q4, for k = 1–4. The Figure 4
    block bootstrap (Stage 3) is triggered if the pooled lag-1 value exceeds 0.2.
  - **C7:** for SW and S, each season's statewide observed ÷ predicted total (predicted =
    sum of county-week means), shown against year with its Spearman correlation. Report
    only.
  - **Secondary scores:** statewide predicted weekly value = the sum of county-week means.
    Peak week = the first week with the highest value.
  - **Bootstrap:** the same 10,000 season resamples (seed 20261113) for every comparison,
    with percentile intervals. A paired t-test across seasons is reported alongside.
  - **S2 timing:** "the first S2 fold" is S2-SW with 2006 held out (the slower of the two S2
    models), timed from start of fit to saved predictions. The projection is that time × 40.

## D12. S7 only: predictions from the zero-inflated Poisson use exact covariate values

- **Date:** 2026-11-13, during Stage 2. **Results seen:** yes, the six main-model folds
  for season 2006, seen while testing the summary code. The change is a software
  workaround and was not prompted by any result.
- **Problem:** in `mgcv` 1.9.4, `predict()` on a `bam(discrete = TRUE)` fit with the `ziP`
  family fails inside `mgcv` (`predict.bamd`: "1:dk$nr[i]: NA/NaN argument"). The same
  call works for `nb()` fits. Reproduced on toy data.
- **Change:** S7's held-out predictions and simulations use
  `predict(..., discrete = FALSE)`. This builds the prediction matrix from the exact
  covariate values rather than the discretization grid. The fit itself is unchanged
  (`bam(discrete = TRUE)`, as approved). On toy data, the two routes differ by about 10⁻⁴
  on the log scale. This applies only if S7 runs (that is, only if C3 fails). The main
  models are not affected.

## D13. S7 waits for the plan author's review of C3

- **Date:** 2026-11-13, during Stage 2. **Results seen:** yes, the main-model folds
  finished so far (season 2006 in detail, while testing the summary code).
- **Change (plan author's instruction):** if C3 fails, Stage 2 stops before S7 and reports
  the C3 results (zero shares and rootograms, full fit and held-out), the projected S7 run
  time, the main run's time per season and the number of folds where C2 doubled the seasonal
  curve. S7 starts only after the plan author replies (`S7_APPROVED=1` in `run_all`). The
  main run is unchanged.

## D14. Check C6: how concurvity is computed

- **Date:** 2026-11-13, during Stage 2. **Results seen:** yes. All 120 main folds and the
  decision-rule results existed when this was decided. The change is a software fix, not a
  response to any result.
- **Problem:** `mgcv::concurvity()` stopped with "singular matrix in 'backsolve'" on SW
  fitted to all 20 seasons. Each weather lag surface has exactly redundant columns: its
  model-matrix rank is 21, against 23–24 columns. The penalty handles this in fitting and
  prediction. Of the three measures, only "worst" needs the matrix inversion that fails.
- **Approved fix (plan author, 2026-11-13):** use `mgcv`'s own code for `full = FALSE`,
  copied into `src/stage2_full_fit_checks.R`. "Observed" and "estimate" are computed exactly
  as `mgcv` does; "estimate" still decides (D9). For "worst" only, each term's exactly
  redundant columns are dropped first (pivoted QR, tolerance 10⁻⁷). "Worst" depends only on
  the space the columns span, so this does not change what it measures. The full-model
  version (`full = TRUE`), which C6 does not use, is no longer produced.

## D15. Finding: the C1 fallback cannot be used for models with weather terms

- **Date:** 2026-11-13, during Stage 2. **Results seen:** yes. **No change made.**
- **Finding:** while diagnosing D14, refitting SW with `bam(..., discrete = FALSE)` (the C1
  fallback, D3) stopped with an `mgcv` error in `gam.side` ("incorrect number of
  dimensions"). It appears to come from the same redundant columns. In Stage 2 the fallback
  was never needed: all 120 fold fits, and the full fit, converged with `discrete = TRUE`.
  If a fit fails C1 in Stage 3, the fallback would fail too, so the run would stop and ask,
  as C1 already says.

---

The entries below were made at the start of Stage 3 (2026-11-14), **before any Stage 3
result existed**. Stage 2 results had been seen (they are final and are not re-run or
changed). No method, setting, score or rule below was chosen because of a Stage 2 result.

## D16. Stage 2 process incident: a script was edited while it was running

- **Date of incident:** 2026-11-13, during Stage 2. Logged here 2026-11-14 (start of
  Stage 3); it had been described only in `outputs/stage2/REPORT.md` §3. **Results seen:**
  yes (the main folds were finishing).
- **What happened:** while the main R job (`src/stage2_fit_folds.R main`, pid 5492, started
  14:55:53) was running, Claude Code edited that script to add the S7 stop (D13). R reads a
  script as it executes, so after the last fold it read the edited text and stopped with
  `Error: unexpected ')' in "ason)"` (`outputs/stage2/main_stdout.txt`). By then the job had
  logged "job 'main' finished" (16:30:15) and all 120 fold files were complete.
- **Effect on results:** none. Each fold's files are written atomically and the fit record
  last, so no partial fold could exist. The rerun at 16:30:21 (pid 18720) found all 120
  folds complete and skipped every one (`outputs/stage2/run_log.txt`).
- **Safeguard from now on:** no script is edited while any process is running it. Stage 3
  scripts are finished and checked before they are launched.

## D17. Stage 3: C1 failures are recorded and skipped, with no `discrete = FALSE` refit

- **Date:** 2026-11-14, start of Stage 3. **Results seen:** yes (Stage 2).
- **Instruction (plan author, Stage 3 instructions):** if a fit fails to converge, do not
  retry with `discrete = FALSE` (that fallback is broken for weather models, D15). Record
  the failure, skip that fit and carry on. An analysis missing fits because of this is
  reported as incomplete and is not computed from partial data.
- **Change:** in Stage 3 code (`src/stage3_common.R`), C1's fallback is replaced by:
  record the failure (`*_FAILED.txt` next to the fold's files, and `outputs/stage3/run_log.txt`),
  write no predictions for that fit, and go on to the next one. This replaces C1's "stop and
  ask" for Stage 3 only. Stage 2 code and results are unchanged.

## D18. Stage 3 implementation details fixed before any Stage 3 result (Claude Code's choices)

- **Date:** 2026-11-14, start of Stage 3. **Results seen:** yes (Stage 2), no Stage 3
  results. These fill in details the plan and proposal leave open. None changes a model,
  score or decision rule.
- **2026 final test (proposal §5.2; plan §2).** Scored weeks: 2026 on-season weeks up to the
  last week in the CDPH file minus 4. The file's last 2026 week is 39, so weeks 36–39 are
  dropped and **weeks 22–35** (58 counties × 14 weeks = 812 county-weeks) are scored. Each of
  the six models is fitted once on all 2006–2025 on-season county-weeks, with C1 (as D17)
  and C2 exactly as in the folds, and scored with the same per-row scores and 1,000-draw
  simulation. The 2026 gain of each model over S is shown against the 20 per-season held-out
  gains from Stage 2. **Additional context, not pre-specified:** the 20 held-out seasons are
  also re-scored over weeks 22–35 only, from the saved predictions, so 2026 can be compared
  with the same part of the season. This is labelled as extra context everywhere it appears.
- **Figure 1 (plan §8).** Seasons 2006–2025 only (no 2026 data); weeks 22–44; the 11 counties
  of Q4. Incidence = cases ÷ population × 100,000. Weather on the scale the models use
  (°C; g/kg; log(1 + mm)). For lag L, each week's incidence is paired with the weather L
  weeks earlier. *Raw:* Pearson correlation within each county (20 seasons × 23 weeks = 460
  pairs). *Deseasonalized:* the same after subtracting, within each county, the 2006–2025 mean
  for that MMWR week from incidence (outcome week) and from weather (the weather's own week).
  Shown: the average over the 11 counties, with the middle half of counties (25th–75th
  percentile) shaded. Descriptive only, so the normals use all 20 seasons.
- **Figure 2.** Predicted line = statewide sum of county-week predicted means (as D11).
  Band = 5th–95th percentile of the 1,000 saved statewide simulation draws (90% band). The S
  band is labelled over-confident (C4: it covered 79% of statewide weeks); SW's covered 88.5%.
- **Figure 3.** Gains over S and their 95% season-bootstrap intervals exactly as saved in
  `outputs/stage2/logscore_gain_vs_S.csv` (not recomputed). A second axis shows the same
  values as 100 × (exp(gain) − 1), "% more probability given to what happened" (proposal §4.3).
- **Figure 4.** From SW fitted on 2006–2025 (the 2026 refit). Reference value for each
  variable = the median of all values in its training lag matrix. *Exposure-response:* the
  rate ratio if the variable were held at value x at every lag 0–16, against the reference,
  for x from its 1st to 99th percentile. *Lag-response:* the rate ratio at each lag for the
  variable at its 90th percentile, against the reference, other lags at the reference. 95%
  intervals from `mgcv`'s posterior covariance of the coefficients, **labelled approximate**
  (C5 did not trigger the season-block bootstrap). Precipitation is shown in mm.
- **Sensitivity rules ("same rule as R1/R2").** Gains are season-level, positive = better;
  bootstrap = 10,000 resamples of the seasons in the comparison, seed 20261113. "Passes" =
  mean gain > 0 and the interval entirely above 0.
  - **S5 by period:** R1 (95%), R2 (98.3%) and R3 (95%, no pass/fail) within 2006–2014 (9
    seasons) and 2015–2025 (11 seasons), from the saved predictions.
  - **S6 CRPS:** R1, R2 and R3 with each season's mean CRPS (gain = reference CRPS − model
    CRPS), using the same 10,000 resamples as Stage 2.
  - **S1 forward-in-time:** test seasons 2011–2025, each trained on all earlier seasons
    (2006 to the season before); S and SW; R1 rule over the 15 seasons.
  - **S3 anomalies:** in each leave-one-season-out fold, the normal for a county and MMWR
    week (weeks 6–44) is the mean over the 19 training seasons; anomaly = value − normal.
    Applied to `tavg`, `sph × 1000` and `log(1 + prcp_total)`, the values as they enter the
    models (precipitation on the log scale, since anomalies in mm cannot be log-transformed).
    The held-out season uses the training normals. Lag matrices are then built from the
    anomalies. SW with anomalies is compared with the Stage 2 S folds using the R1 rule
    (95%); its comparison with Stage 2 SW is reported as context.
  - **S8 drought:** SW + `te(DSCI_lag0..16, L, bs = "cr", k = c(5, 5))` on the raw DSCI
    (0–500), with C2's edf rule applied to the drought surface like the other weather terms.
    Compared with Stage 2 SW. One test, so the R1-style 95% interval decides; the 98.3%
    interval is shown too. Its comparison with S is reported as context.
  - **Folds missing because of a C1 failure (D17):** the analysis is reported as incomplete.
- **Reproducibility check.** S 2014, SW 2014 and SW 2025 are refitted with the Stage 2 data
  loader and model code into `outputs/stage3/repro_folds/`; the saved folds are not touched.
  Compared: predicted means, dispersion, both scores, quantiles and simulation draws; the
  largest absolute difference (and the largest relative difference in the predicted mean) is
  reported.

## D19. Figure 4 uses mgcv's discretized prediction route; a diagnostic of discrete vs exact prediction

- **Date:** 2026-11-14, start of Stage 3, before any Stage 3 model was fitted to project
  data. **Results seen:** Stage 2 yes; Stage 3 none. Found while testing the Figure 4 code
  on **simulated data only**.
- **Finding (simulated data):** when all three weather surfaces share one lag matrix `Lm`
  (as in the approved formulas), `bam(discrete = TRUE)` represents the second and third
  surfaces slightly differently from their exact spline basis. mgcv's discretized
  prediction (`predict(..., discrete = TRUE)`, the default, used for every Stage 2
  prediction) matches the fit's own in-sample values (to 0.001 on the log scale), while
  exact prediction (`discrete = FALSE`, or `PredictMat`) differed by up to 0.14–0.44 on the
  log scale on toy data. With one weather surface, or with a separate copy of the lag matrix
  for each surface, the two routes agree (≤ 0.003). In a simulation with a known humidity
  effect, the effect was recovered equally well either way (correlation 0.998 with the
  truth) and the deviance explained hardly changed (0.042 vs 0.043).
- **What this means:** the Stage 2 predictions and scores are internally consistent (the
  same discrete route as the fit). Nothing is re-run or changed. Whether the shared lag
  matrix matters for the real data is reported as an open point for the plan author.
- **Change (Figure 4 only):** curves are computed through mgcv's discretized prediction (the
  route the fit and all scores use), with the reference row in the same call. Curves from
  the exact route are saved alongside (`outputs/stage3/fig4_curves.csv`, column `route`) as a
  check. **Diagnostic added:** for SW fitted on 2006–2025, the discrete and exact linear
  predictors are compared on 2,000 training rows (seed 20261113) and reported
  (`outputs/stage3/fig4_curves_discrete_vs_exact.csv`). Diagnostic only; nothing is scored
  or chosen from it.

## D20. Finding: a shared lag matrix distorts the precipitation surface in `bam(discrete = TRUE)`; Figure 4's precipitation panel is skipped

- **Date:** 2026-11-14, during Stage 3. **Results seen:** yes (Stage 2; and the Stage 3
  diagnostic of D19 for SW fitted on 2006–2025). **No result is changed or re-run.** This
  needs the plan author's decision.
- **Evidence, real data (D19 diagnostic, SW fitted on 2006–2025):** discrete vs exact
  prediction agree for temperature (max difference 0.004 on the log scale) and humidity
  (0.003), but not for **precipitation (max 1.00, mean 0.24)**. The two routes give different
  precipitation curves (the lag pattern of one looks roughly like the other reversed).
- **Evidence, simulated data** (`src/stage3_shared_lag_check.R`, output
  `outputs/stage3/shared_lag_check.txt`; no project data, not part of the analysis): with a known, lag-dependent effect of a zero-heavy, precipitation-like
  variable entered third, as in SW:
  - **one lag matrix shared by the three surfaces** (as in the approved formulas): the fit's
    own in-sample values differ from the specified model's by up to 1.0 on the log scale, and
    neither prediction route recovers the true lag curve;
  - **a separate, identical copy of the lag matrix for each surface:** both routes agree
    (≤ 0.001), and the true lag curve is recovered almost exactly;
  - **held-out skill (3 simulated seasons):** SW with the shared lag matrix scored *worse*
    than S (mean log-score gain −0.025), while the same model with separate copies scored
    *better* than S (+0.004).
- **Likely cause (not confirmed):** mgcv treats the surfaces as sharing a covariate (`Lm`)
  and adds side constraints between them, which its discrete method then handles
  inconsistently. This would also explain D14 (exactly redundant columns in each surface)
  and D15 (`discrete = FALSE` failing in `gam.side`).
- **What it may affect:** every model with precipitation plus at least one other weather
  surface (W, SW, SW − temperature, SW − humidity, and the Stage 3 S1, S3, S8 and 2026 fits).
  Temperature and humidity looked unaffected in the SW diagnostic. So Stage 2's R1 result
  (SW slightly but reliably worse than S), R2 for precipitation, and R3 may partly reflect
  this software issue rather than the data.
- **What was done:** all approved analyses were still run and reported exactly as approved,
  with this caveat. **Figure 4's precipitation panel is skipped** (neither route gives a
  trustworthy curve), and the reason is shown on the figure. Temperature and humidity are
  shown. No real-data fit with separate lag matrices was run, since that would change the
  approved implementation.
- **Decision needed:** whether to re-run the weather models with a separate copy of the lag
  matrix for each surface (`te(Tm, LmT)`, `te(Hm, LmH)`, `te(Pm, LmP)`). On paper this is the
  identical model; only the software representation changes. It would mean re-running
  Stage 2 and the Stage 3 fits.

---

The entry below was made on 2026-11-14 (02:05), after Stage 3, **before any corrected
result existed**. All original Stage 2 and Stage 3 results had been seen.

## D21. Fix for D20: one identical copy of the lag matrix per `te()` term; every weather-model result is re-run

- **Date:** 2026-11-14, after Stage 3. **Results seen:** yes (all original Stage 2 and
  Stage 3 results, which used the shared lag matrix). **No corrected result existed when
  this entry was written.**
- **Approved by:** the plan author, in writing (session instructions, 2026-11-14: "I approve
  the fix for the shared lag-table problem (D20)").
- **Problem.** The approved formulas share one lag matrix (`Lm`) across the `te()` terms,
  for example `te(Tm, Lm) + te(Hm, Lm) + te(Pm, Lm)`. The D20 evidence shows that `mgcv` then
  applies identifiability constraints (and a discrete representation) that do not fit the
  approved model: the fitted surfaces differ from the specified ones, and a known effect is
  not recovered on simulated data.
- **Fix.** Each `te()` term gets its own, identical copy of the lag matrix:
  `te(Tm, LmT) + te(Hm, LmH) + te(Pm, LmP)`, and in S8 also `te(Dm, LmD)`. The copies hold
  exactly the same values (lags 0–16). **The model on paper does not change.** Nothing else
  changes: the same terms, basis sizes (`k = c(5, 5)`, doubled to `c(10, 10)` by C2), family,
  fitting method (`bam(nb(), fREML, discrete = TRUE, nthreads = 12)`), folds, scores, seeds,
  simulation, checks (C1 as D17; C2 as D7) and decision rules (R1–R4 and the sensitivity
  rules of D18).
- **Decided before seeing any corrected result:** the corrected results **replace the
  originals as the main results, whatever they show.** The original shared-lag-matrix
  results are kept unchanged in their original folders and reported alongside.
- **Pilot disclosure.** The pilot's code (`docs/MODEL_RECOMMENDATIONS.md`) already used
  separate copies for this reason. Its code comment reads "one copy of the lag matrix per
  term; mgcv's identifiability check fails if they share one". Only that code snippet was
  read, not the pilot's results.
- **Implementation details, fixed now (Claude Code's choices; none changes a model, score
  or rule):**
  - **Step 1 test on simulated data (no project data)**, `src/v2_lag_check.R`, output
    `outputs/stage3_v2/lag_check.txt`:
    - **Part A** reruns the original check (`src/stage3_shared_lag_check.R`: same code, same
      seed). It writes to the v2 folder so that the original output file is not
      overwritten. Its lines are then compared with the saved original output.
    - **Part B** has a known, lag-dependent effect in **all three** weather variables, in
      the same data layout:
      - temperature-like: 0.025 (x − 20) exp(−((lag − 6)/3)²);
      - humidity-like: −0.02 (x − 6)(1 − lag/16);
      - precipitation-like (zero-heavy): 0.06 x (lag − 5)/8.
    - **Pass rule, fixed before running.** The fix "works on test data" if, in Part B with
      separate copies, all three of the following hold for each of the three variables:
      - (a) the fit's own in-sample log mean matches both the discrete and the exact
        prediction within 0.01;
      - (b) the lag-response curve (one week at a high value against the reference value)
        is within 25% of the largest true value at every lag, by both prediction routes;
      - (c) the cumulative exposure–response curve (the value held at every lag, over the
        5th–95th percentile) is within 25% of the largest true value at every point, by
        both routes.

      The reference values are 20, 6 and 0, and the high values 24, 9 and 2.8. If the rule
      fails, the re-run stops there and is reported.
    - **Part C** records the following for the shared and separate fits of Part B:
      - each surface's number of columns and the rank of those columns in the model matrix
        (the "redundant columns" behind D14);
      - whether `mgcv::concurvity(full = FALSE)` runs;
      - whether `bam(discrete = FALSE)` runs (D15).

      This is diagnostic only.
  - **Where the corrected results go.** New folders, so no original file is overwritten:
    - `outputs/folds_v2/`: held-out fold files;
    - `outputs/stage2_v2/`: the Stage 2 summary and checks;
    - `outputs/stage3_v2/`: the 2026 test, Figure 4 curves, sensitivity results, the
      reproducibility check, logs, the report and the manifest;
    - `outputs/figures_v2/`: the figures.

    Progress is logged with timestamps and process IDs in `outputs/stage3_v2/run_log.txt`.
  - **Models with no lag matrix are reused, not refitted.** These are S (the 20 main folds
    and the 2026 fit), S1's S folds and S2's S folds (`S2_S`). Their formulas,
    `s(county, bs = "re") + s(week, bs = "cr", k = 10)` and S2's `s(week) + s(week, county,
    bs = "fs")`, contain no `te()` term, so the lag matrix never enters them. They are read
    from their original files.
  - **Refitted with separate copies:**
    - Stage 2:
      - W, SW, SW − T, SW − H and SW − P, each for all 20 seasons;
      - `S2_SW` for all 20 seasons, after the same S2 run-time guard as before (first fold
        time × 40 ≤ 2 hours);
      - SW on all 20 seasons, for C3, C5 and C6.
    - Stage 3:
      - the five weather models for the 2026 test, with Figure 4 from the SW refit;
      - S1's SW folds (2011–2025);
      - S3 (20 folds);
      - S8 (20 folds).
    - S5 and S6 are re-scored.
    - Reproducibility: SW 2014 is refitted from scratch into `outputs/stage3_v2/repro_folds/`
      and compared with `outputs/folds_v2/SW_2014*`.
  - **C6:** first `mgcv::concurvity(fit, full = FALSE)`, unchanged, reporting all three
    measures. If it still fails, the D14-approved code is used, and the report says so.
    "Estimate" decides, as in D9. The rank of each surface's columns in the full fit is
    recorded.
  - **S7** runs only if the corrected C3 fails, and then waits for the plan author (D13).
  - **Unchanged from Stage 3:** Figure 1 (it uses no model) is copied into
    `outputs/figures_v2/` unchanged. The Stage 3 "same weeks" extra context for 2026 (D18)
    is kept and labelled the same way.
  - **Mechanics test before launch.** The new code path is run once on real covariates with
    **simulated case counts**, into `model_prediction/.cache/`. No project case data enter
    that fit; it is deleted afterwards and feeds no result.
- **Outcome** (added 2026-11-14, 03:35, after the corrected run; **results seen**). Nothing
  above was changed after any corrected result was seen.
  - **Step 1 (simulated data) passed the pre-set rule.**
    - Part A reproduced the original check exactly (22 of 22 lines).
    - In Part B, with separate copies, all three known effects were recovered by both
      prediction routes. The fit agreed with both its discrete and its exact prediction to
      within 0.0034.
    - With the shared matrix, the model's own fitted values differed from the exact model
      by up to 1.63 on the log scale, and the precipitation-like curve was wrong. The
      temperature and humidity curves were close to the truth, but the fit as a whole fails
      rule (a).
  - **Redundant columns (D14):** they do **not** disappear. Each surface has 24 columns of
    rank 21, on simulated and on real data. This redundancy comes from summing a
    lag-only function over lags 0–16, not from sharing the lag matrix. With the shared
    matrix, `mgcv` had also dropped one column from the second and third surfaces (24, 23,
    23 columns); those were the unwanted constraints.
  - **C6:** `mgcv::concurvity(full = FALSE)` now runs unchanged on the real full SW fit, so
    the D14 code was not needed.
  - **D15:** `bam(discrete = FALSE)` now runs with separate copies (simulated data). It was
    not used: C1 followed D17, and no fit failed.
  - **Fits:** all 182 corrected fits (fold, 2026, reproducibility and full fits) converged
    first time, with no warnings, so nothing is incomplete. No weather surface was flagged
    by C2 (edf 2.0–15.3 of 24).
  - **Which models changed (correcting D20).** D20 said every model with precipitation plus
    another weather surface might be affected. In fact:
    - **Unchanged:** the two-surface models (SW − T, SW − H, SW − P). Their corrected
      predictions match the originals to about 10⁻⁵ on the log scale.
    - **Changed:** only models with three or more surfaces sharing the matrix: W, SW, S2-SW,
      S1's SW, S3 and S8. For SW, the median county-week prediction moved by 1.3×.
  - **Corrected results.** These replace the originals as the main results, as decided
    above. They are in `outputs/stage2_v2/`, `outputs/stage3_v2/` and `outputs/figures_v2/`,
    and summarized in `outputs/stage3_v2/REPORT.md`.

---

The entry below was made on 2026-11-14 (14:46), after the corrected run. **All corrected
results had been seen.** It was written before any code for the new figure.

## D22. Added descriptive Figure 5: absolute per-season scores (not pre-specified)

- **Date:** 2026-11-14, after the corrected run. **Status: results seen** (all original
  and corrected Stage 2 and Stage 3 results).
- **Requested by:** Sasha (the plan author), in writing (session instructions,
  2026-11-14), after seeing the results. Existing figures show only gains relative to S
  (Figure 3); this figure shows each model's absolute performance per season, with S
  always alongside.
- **What is added:** a descriptive Figure 5 (`outputs/figures_v2/fig5_absolute_scores`,
  plus a one-panel slide version `fig5b_slide`) and its tables in `outputs/figure5_v2/`,
  made by `src/v2_figure5.py`:
  - **Panel A:** each model's mean log score per county-week in each of the 20 held-out
    seasons, taken from `outputs/stage2_v2/season_scores.csv` as already computed.
  - **Panel B:** a **new descriptive metric**, the weekly statewide correlation: for each
    model and held-out season, the Pearson correlation between predicted and observed
    statewide weekly cases (predicted means and observed cases summed over the 58 counties,
    weeks 22–44, so 23 weeks per season).
- **Uses only existing held-out predictions:** `outputs/folds_v2/` for the weather models
  (W, SW, SW − T, SW − H, SW − P) and the original `outputs/folds/` for S, which was not
  refitted (D21). **Nothing is refitted.**
- **What is not affected:** no method, model, score, decision rule (R1–R4) or check
  (C1–C7) changes. The weekly statewide correlation is not used for any decision. No
  existing figure, table, report or manifest is changed, except `CAPTIONS.md` (a Figure 5
  entry is added), this log and `run_all` (the new script is added under `STAGES=v2`).
- **Redesign (added 2026-11-14, after the first version of Figure 5 was seen; requested
  by Sasha):** Redesigned for readability (scatter vs S with y = x line); same data and
  metric; earlier version kept as _v1.
  - Each dot is one held-out season: S's weekly statewide correlation on the x-axis, SW's
    (slide; paper Panel A) or W's (paper Panel B) on the y-axis.
  - The correlations are read from `outputs/figure5_v2/fig5_season_scores.csv`. The script
    still rebuilds that file from the fold files so that `run_all` reproduces it, and the
    rebuilt file was checked to be byte-identical to the one listed in the manifest.
  - **Counting rule for the subtitles:** a season counts as "higher" only if the weather
    model's correlation is above S's and the two differ when rounded to 2 decimals.
    Seasons equal to 2 decimals are counted separately as ties.
  - The first version's files were renamed `fig5_absolute_scores_v1.*` and
    `fig5b_slide_v1.*`, are kept unchanged, and are not regenerated.

---

The entry below was made on 2026-11-14, after the corrected run and after Figure 5 (D22).
**All corrected results had been seen.** It was written before any code for the new figure.

## D23. Added descriptive Figure 6: per-season log scores, S vs SW and S vs W (not pre-specified)

- **Date:** 2026-11-14, after the corrected run. **Status: results seen** (all original
  and corrected Stage 2 and Stage 3 results, and Figure 5).
- **Requested by:** Sasha (the plan author), in writing (session instructions,
  2026-11-14), after seeing the results. It complements Figure 3 in the same metric, the
  log score. Figure 3 shows only the average gain over S; Figure 6 shows each held-out
  season's score for S against SW and W.
- **What is added:** a descriptive Figure 6 (`outputs/figures_v2/fig6_slide`, and a
  two-panel paper/backup version `fig6_absolute_scores`) and its tables in
  `outputs/figure6_v2/`, made by `src/v2_figure6.py`.
- **Data:** only the existing per-season held-out mean log scores per county-week
  (`outputs/stage2_v2/season_scores.csv`, the source of the corrected R1 and R3). The
  script first checks that these reproduce R1 (SW − S) and R3 (W − S): the mean
  difference over the 20 seasons and the number of seasons won. It stops if either check
  fails.
- **Nothing is refitted.** No method, model, score, decision rule (R1–R4) or check
  (C1–C7) changes.
- **Figure 5 (correlation, D22) is kept unchanged.** No existing figure, table, report or
  manifest is changed, except `CAPTIONS.md` (a Figure 6 entry is added), this log and
  `run_all` (the new script is added under `STAGES=v2`).
