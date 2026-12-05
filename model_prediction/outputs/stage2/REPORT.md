# Stage 2 report: training and evaluation

**Date:** 2026-11-13. **Stage:** 2 of 3 (plan §10), **complete**. **Methods:** exactly those of
`STAGE1_PROPOSAL.md` (approved 2026-11-13). Every change or clarification is in
`DEVIATIONS.md` D7–D15, each marked with whether results had been seen. Stage 3 (figures,
the 2026 test, and the remaining sensitivity analyses) has not been started.

---

## 1. The short answer

**Weather did not add predictive skill beyond the seasonal pattern.**

- **The seasonal baseline did best.** S (county + time of year) predicted held-out seasons
  slightly *better* than SW (S plus temperature, humidity and precipitation). This happened
  in 14 of the 20 seasons.
- **The difference is small, but it is reliable.** It is far too small to matter in
  practice: SW gave, on average, about 0.35% less probability to what actually happened
  in each county-week. But its 95% interval lies entirely below zero.
- **No single weather variable added skill** on top of the other two.
- **Weather alone (W) did worse than the seasonal baseline.**
- **No model could tell a big season from a small one.** All of them got the *shape* of
  the season right, but not its *size*.
- **The models are statistically sound.** The count distribution fits (C3 passes), the
  probabilities are well calibrated, and season and weather were separable (C6 not
  flagged). So this is a result about the data, not a sign that the models were broken.

---

## 2. What was run

| Step | What | Fits | Time |
|---|---|---|---|
| Main comparisons | S, W, SW, SW − temperature, SW − humidity, SW − precipitation; each fitted 20 times, holding out one season (2006–2025) and predicting all 1,334 county-weeks of it | 120 | 92 min |
| Full-data fit | SW on all 20 seasons, for checks C3, C5, C6 (diagnostics only, nothing scored) | 1 | 20 s |
| S2 timing guard | First S2 fold (S2-SW, 2006 held out): 28.8 s × 40 = 0.32 h, under the 2-hour limit, so S2 ran | — | — |
| S2 sensitivity | S and SW with county-specific seasonal timing, 20 folds each | 40 | 14 min |
| S7 sensitivity | Zero-inflated Poisson. **Not run:** it was needed only if C3 failed, and C3 passed | 0 | — |
| Scoring | Log score (main), CRPS and statewide errors (secondary), 10,000-resample season bootstrap (seed 20261113), rules R1–R3 | — | ~1 min |

All fits used `mgcv::bam(family = nb(), method = "fREML", discrete = TRUE, nthreads = 12)`, one
season at a time, in R 4.6.0 with `mgcv` 1.9.4. Held-out predictions (observed count, predicted
mean, dispersion, both scores, 90% interval) are saved one file per model × season in
`outputs/folds/`. So are 1,000 simulated statewide weekly totals per model × season, which
Stage 3 will use for the Figure 2 bands.

**Run time per season (main run).** The first four seasons were slow: 25.0, 15.9, 13.7 and
15.5 minutes for 2006–2009. Then 2010 took 2.9 minutes, and each of 2011–2025 took 1.2–1.5
minutes. The code, the data size and the settings were the same throughout. Early fits took
2–4 minutes each, later ones 10–20 s. I don't know why. Nothing else heavy was running when I
checked. The likeliest cause is the machine itself (power or thermal state, or other
programs earlier in the afternoon). It does not affect any result.

---

## 3. Problems, fallbacks and changes

| # | What happened | What was done | Results seen? |
|---|---|---|---|
| D7 | C2's `k.check` cannot test the three weather lag surfaces (it returns NA for terms built from lag matrices) | You approved an edf rule for those terms: flag if edf ≥ 90% of the maximum | No |
| D8 | C3's "systematic pattern in the rootogram" was a judgment call | You approved a fixed rule: 2+ neighbouring counts beyond the ±1 lines, same direction | No |
| D9 | C6: three concurvity measures exist | You chose "estimate" to decide | No |
| D10 | Which sensitivity analyses belong in Stage 2 | S2, plus S7 if C3 failed. S1, S3, S5, S6 and S8 stay in Stage 3 | No |
| D11 | Implementation details the proposal did not spell out (seeds, interval definitions, how residuals and coverage are computed) | Fixed and logged before any fit | No |
| D12 | `predict()` crashes in `mgcv` for zero-inflated `bam` fits | S7 would predict with exact covariate values. **Never used** (S7 did not run) | Yes (2006 only); not prompted by results |
| D13 | Your instruction: stop before S7 for review | Built in. Not needed, because C3 passed | Yes |
| D14 | `mgcv::concurvity()` crashed (redundant columns in the weather surfaces) | You approved: `mgcv`'s own code, with only the "worst" measure computed after dropping the redundant columns | Yes; a software fix |
| D15 | Finding: C1's fallback (refit with `discrete = FALSE`) crashes in `mgcv` for any model with weather terms | No change. It was never needed: **all 161 fits converged first time**. If a Stage 3 fit fails C1, the run will stop and ask, as C1 already says | Yes |

**Fallbacks actually used:** only C2's (doubling the seasonal curve's basis size, see §5). No
C1 fallback, no S7.

**One process note.** The main R run finished all 120 folds and logged "job 'main'
finished". It then exited with an error, because I had edited its script file (to add the
S7 stop) while it was running. R reads a script as it goes, so it hit the edited text. All
120 fold files were already complete. The second run skipped them all, confirming this.
`outputs/stage2/main_stdout.txt` shows the error. I did not edit any running script after
that.

---

## 4. Decision rules (main score: log score, held-out seasons)

The **gain** is the improvement in the average log score, season by season. Positive means
the first model predicted better. A gain of *g* means the model gave `exp(g)` times as much
probability to what actually happened, per county-week. For example, −0.0035 means about
0.35% less.

| Rule | Comparison | Mean gain | Interval | Seasons won | Result |
|---|---|---|---|---|---|
| **R1** (question 3) | SW vs S | **−0.0035** | 95%: [−0.0065, −0.0007] | 6 / 20 | **Does not pass.** Weather did not add skill. The interval lies entirely *below* zero: SW was reliably, though very slightly, *worse* than S |
| **R2** temperature | SW vs SW − temperature | −0.0015 | 98.3%: [−0.0044, +0.0016] | 7 / 20 | Does not pass |
| **R2** humidity | SW vs SW − humidity | −0.0032 | 98.3%: [−0.0070, +0.0003] | 9 / 20 | Does not pass |
| **R2** precipitation | SW vs SW − precipitation | −0.0015 | 98.3%: [−0.0047, +0.0010] | 11 / 20 | Does not pass |
| **R3** (no pass/fail) | W vs S | **−0.0072** | 95%: [−0.0112, −0.0034] | 4 / 20 | Weather alone predicted worse than the seasonal baseline |
| **R4** | Final model | — | — | — | **SW**, as fixed in advance. It stays the model for Figures 2 and 4 and the 2026 test, and the write-up will say plainly that weather did not add skill |

- **R2 ranking by gain:** temperature (−0.00150) ≈ precipitation (−0.00151) > humidity
  (−0.00318). All three gains are negative. Dropping any one variable made SW no worse, and
  dropping humidity made it slightly better.
- **The paired t-tests agree** (reported as a check): R1 t-interval [−0.0067, −0.0003],
  p = 0.03; R3 p = 0.002; none of the R2 tests is significant.
- **Mean log scores:** S −0.2914, SW without humidity −0.2917, SW without temperature
  −0.2934, SW without precipitation −0.2934, SW −0.2949, W −0.2986.

---

## 5. Assumption checks

| Check | Result | Meaning |
|---|---|---|
| **C1** convergence | **Pass.** 120/120 main fits, 40/40 S2 fits and the full fit converged first time, with no errors and no warnings. The only warnings were 20 benign `mgcv` notes in S2-S, saying that both of its seasonal terms are smooths of `week`, as S2 defines | Every model was fitted properly |
| **C2** basis size | **Seasonal curve:** flagged by `k.check` in all 100 folds that have one. Its basis size was doubled (10 → 20) as the fallback requires. It was **still flagged in 99 of 100**, which is reported, as C2 says. **Weather surfaces:** never flagged (edf 7–12 out of a maximum of 23–24) | Doubling did not help, and the curve used only about 5.6 of its 19 available degrees of freedom. So the flag is not about the curve being too stiff. Most likely the leftover pattern by week is the year-to-year variation in timing and size that no fixed seasonal curve can capture |
| **C3** count distribution | **Pass.** Zeros: 92.23% observed vs 92.27% expected (full fit) and 92.37% (held-out); differences −0.04 and −0.15 percentage points, against a limit of 2. Rootogram: no two neighbouring counts beyond ±1. Single counts beyond ±1: 2 cases (under-predicted: 421 weeks seen, 370 and 364 expected), 11 cases (over-predicted), 16 cases (held-out only). See `c3_rootogram.png` | The negative binomial describes the counts well, including the zeros. S7 was not needed |
| **C4** honest uncertainty | **County-week:** 90% intervals covered 98.2–98.4% for every model, which is outside 85–95%. **Statewide weeks:** SW 88.5% (within range); S 79.1%, W 84.6%, SW − X 77.8–80.0% (below). **PIT histograms:** flat (0.99–1.02 in every bin, for S and SW) | At county level the over-coverage is mostly a counting effect. When a county's likely outcomes are mostly 0, its 90% interval is often just "0", which covers every zero week. The flat PIT histogram, which allows for this, suggests county-week probabilities are well calibrated. Statewide, the models other than SW are somewhat **over-confident** (bands too narrow), so Stage 3 will label the S band in Figure 2 that way |
| **C5** leftover correlation | Pooled lag-1 residual autocorrelation **0.166** (lags 2–4: 0.16), below 0.2. By county: Orange 0.33, Kern 0.30, Los Angeles 0.27 and Riverside 0.27 are above 0.2; the rest are 0.03–0.17 | Some week-to-week momentum is left over, as expected (outbreaks build up). The Figure 4 season-block bootstrap is **not** triggered. Figure 4 intervals will be labelled "approximate" |
| **C6** season/weather overlap | "Estimate" (decides): temperature 0.22, humidity 0.11, precipitation 0.12 (the larger direction). **None above 0.8, so nothing is flagged.** "Worst" (reported only): temperature 0.89, humidity 0.69, precipitation 0.65 | The model could tell weather apart from the seasonal curve. "Weather added nothing" is therefore not just a sign of the two being inseparable. ("Worst" is a deliberately pessimistic upper bound) |
| **C7** drift over time | Observed ÷ predicted season totals **fall over time**. SW: Spearman ρ = −0.45 (p = 0.048), about −5.5% per year. S: ρ = −0.38 (p = 0.10). Big under-predictions in 2007–2008 and 2012–2017 (2014: observed 2.8× predicted); big over-predictions in 2009–2011 and 2018–2025 except 2023 (2025: observed 0.29× predicted). See `c7_drift.png` | Recent seasons have fewer on-season cases than the models expect. This fits the growing reporting delay found in Stage 1 (Q3), and also a real decline. Stage 3's S5 (results by period) will check whether the conclusions differ before and after 2015 |

---

## 6. Sensitivity analysis run in Stage 2

**S2, county-specific seasonal timing** (each county's seasonal curve can shift, shrunk
toward the shared one):

- **Same conclusion as R1.** SW vs S under S2: gain −0.0037, 95% [−0.0062, −0.0014], 7/20
  seasons won. Weather still did not add skill, and was again slightly worse.
- **County-specific timing helped a little, but not reliably.** S2-S vs S: +0.0023,
  95% [−0.0004, +0.0051], won 17/20 seasons. S2-SW vs SW: +0.0021, [−0.0004, +0.0049].
- **This is a sensitivity analysis.** By the pre-set rules, it does not change R1–R4.

**S7** did not run, because C3 passed.

---

## 7. Secondary scores (reported, not used for decisions)

| Model | CRPS (lower better) | CRPS skill vs S | Statewide weekly mean abs. error (cases) | Statewide 90% coverage | Season-total correlation (obs vs pred) | Peak-week error (mean, weeks) |
|---|---|---|---|---|---|---|
| S | 0.154 | 0 | 7.6 | 79% | −0.75 | 2.5 |
| W | 0.155 | −1.0% | 8.2 | 85% | −0.24 | 2.1 |
| SW | 0.155 | −0.9% | 7.8 | 88% | −0.34 | 2.3 |
| SW − temperature | 0.155 | −0.9% | 7.6 | 79% | −0.33 | 2.6 |
| SW − humidity | 0.154 | +0.2% | 7.6 | 80% | −0.23 | 2.4 |
| SW − precipitation | 0.154 | −0.2% | 7.7 | 78% | −0.29 | 2.7 |

- **CRPS tells the same story as the log score.** No model clearly beats S. (Stage 3's S6
  formally re-applies the rules with CRPS.)
- **The season-total correlations are all negative.** For S, that is what to expect from a
  model with no information about the particular year. Leaving a season out and predicting
  it from the average of the other 19 automatically predicts "more than usual" for small
  years and "less than usual" for big ones. If weather could predict season size, SW would
  push this correlation up toward +1. It moves it only to −0.34, so **weather gives little
  real signal about how big a season will be.**
- **Timing is roughly right.** The predicted statewide peak is on average 2–3 weeks off.

---

## 8. What this means for the four questions (plan §1)

These are Stage 2 answers. Stage 3 adds the figures, the 2026 test and the remaining
sensitivity analyses (S1 forward-in-time, S3 weather anomalies, S5 by period, S6 CRPS, S8
drought), which test how robust they are.

1. **How well does weather predict on-season cases?** Not better than knowing the county
   and the time of year. The main model (SW) predicts the typical county-by-week pattern
   well: a well-calibrated count distribution, and a peak week within 2–3 weeks. But that
   skill comes from the seasonal pattern, not the weather. Statewide weekly predictions are
   off by about 8 cases a week on average.
2. **What does the model get right, and what does it get wrong?**
   - **Right:** which counties have cases, the seasonal shape, the share of zero weeks, and
     roughly honest probabilities.
   - **Wrong:** the **size of a season**. It under-predicts big years (2014: 694 cases
     observed, about 250 predicted) and over-predicts small recent years (2025: 86
     observed, about 300 predicted). Its errors also drift over time (C7), consistent with
     growing reporting delays.
3. **Does weather carry real predictive information, or do cases and weather just share the
   seasonal pattern?** In this analysis, **the predictive value of weather was entirely
   accounted for by the seasonal pattern.** Once the seasonal curve was in the model, adding
   weather made predictions very slightly worse (R1: reliably below zero), and weather alone
   did worse than season alone (R3). The model could separate weather from the season (C6
   not flagged), so this is not a case of the two being impossible to tell apart. Caveats:
   - this is leave-one-season-out testing;
   - weather enters as raw values with lags of 0–16 weeks;
   - Stage 3's S3 (weather anomalies) and S8 (drought) test other forms of the weather
     signal.
4. **Which climate variables matter most?** **None reliably adds skill** on top of the other
   two (R2 fails for all three). By point estimate, removing temperature or precipitation
   changed almost nothing, and removing humidity improved predictions slightly. No ranking
   of importance is supported.

---

## 9. What needs your attention

Nothing blocks Stage 3. To note or confirm:

1. **C1's fallback does not work for weather models (D15).** No Stage 2 fit needed it. If a
   Stage 3 fit fails to converge, the run will stop and ask you.
2. **The S Figure 2 band will be labelled "over-confident"** (C4: 79% statewide coverage).
   The SW band is within range.
3. **C2 flagged the seasonal curve in every fold**, even after doubling. The approved rule
   says to report this, and I've reported it. My reading is that it reflects year-to-year
   differences, not a curve that is too stiff (§5). It would need your decision only if you
   want something done about it, for example an extra sensitivity analysis.
4. **The Stage 1 manifest is now out of date for three files I changed in Stage 2:**
   `DEVIATIONS.md`, `run_all` and `src/write_manifest.py`. That is expected: each manifest
   records its stage's files as they were then. The Stage 2 manifest has their current
   versions.

---

## 10. Files

- **`outputs/stage2/`:**
  - Results: `stage2_results_log.txt` (all numbers above), `decision_rules.csv`,
    `logscore_gain_vs_S.csv`, `logscore_gain_by_season.csv`, `season_scores.csv`,
    `secondary_scores.csv`, `season_totals_*.csv`.
  - Checks: `c2_*`, `c3_*`, `c4_*`, `c5_*`, `c6_*`, `c7_*` (tables and charts),
    `full_fit_*`.
  - S2: `s2_timing.txt`, `s2_result.csv`, `s2_fit_records.csv`.
  - Logs: `fit_records_all_folds.csv`, `run_log.txt` (timestamped, with process IDs),
    `main_stdout.txt`, `run_all_stage2_stdout.txt`.
- **`outputs/folds/`:** 160 model × season sets (120 main and 40 S2), each with four files:
  predictions, simulation draws, k-check table and fit record.
- **Code:** `src/stage2_common.R`, `src/stage2_fit_folds.R`, `src/stage2_full_fit_checks.R`,
  `src/stage2_summarize.py`.
- **Rebuild:** `STAGES=2 bash model_prediction/run_all`. Finished folds are skipped; empty
  `outputs/folds/` first to refit from scratch.
- **`MANIFEST.txt`:** every file written in Stage 2, with size, timestamp and SHA-256.
