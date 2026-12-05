# Stage 1 Proposal: methods for predicting on-season WNV cases from weather

**Status: Approved 2026-11-13.** Written and approved 2026-11-13, before any predictions or
scores existed. These choices are now as fixed as the plan itself (ANALYSIS_PLAN.md §6).
The approval changed the draft in several places, and each change is logged in
`DEVIATIONS.md` (D3–D6). The only model fits so far are two timed test fits that recorded
time and convergence only (D1, D2).

**How to read this.** §1 summarizes the methods in a table. §2–§8 take each item of plan
§6 in turn. Each one says *what* is done, *why it fits this data*, *what the alternatives
were* and *which sources support it*. Numbers about the data come from
`outputs/stage1/data_review_log.txt`, and studies are cited by their ID in
`outputs/stage1/LITERATURE_REVIEW.md` (for example A2 = Wimberly et al. 2022). §9 shows how
each Section 5 comparison is fitted, §10 gives the run-time estimate, and §11 records the
answers to the Stage 1 questions.

---

## 1. The methods in one table

| Plan §6 item | Approved method | Section |
|---|---|---|
| Model | A **negative binomial generalized additive model (GAM)** with a population offset (so it models incidence), fitted with R's `mgcv` using `bam(discrete = TRUE)` | §2 |
| County | A **county effect shrunk toward the state average** (random effect) | §2 |
| Time of year | **One shared smooth seasonal curve** over weeks 22–44. County-specific timing is sensitivity analysis S2 | §2 |
| Weather lags | A **distributed lag non-linear model (DLNM)** for each variable: a smooth surface over *weather value × lag 0–16*, with its smoothness chosen automatically from the training seasons | §3 |
| Testing | **Leave-one-season-out**: 20 fits per comparison, each predicting one whole season it never saw | §4 |
| Main score | **Log score** (how much probability the model gave to the case count that actually happened), averaged over county-weeks, then over seasons | §4 |
| Uncertainty in comparisons | **Bootstrap over seasons** (resampling the 20 seasons) of the paired season-by-season score differences | §5 |
| "Weather adds" rule | SW beats S if the 95% interval for the average season-level log-score gain lies **entirely above zero** | §5 |
| "A variable adds" rule | SW beats SW-without-X if the gain's interval (made stricter for 3 tests: 98.3%) lies entirely above zero | §5 |
| Final model | **SW, fixed now.** It is not re-chosen after seeing results | §5 |
| Assumption checks | C1–C7: convergence, basis size, count-distribution fit, calibration, leftover correlation, season/weather overlap, drift over time | §6 |
| Sensitivity analyses | S1 forward-in-time, S2 county-specific timing, S3 weather anomalies, S5 by period, S6 CRPS, S7 zero-inflated Poisson (only if C3 fails), S8 drought | §7 |

---

## 2. Which model, and why

### 2.1 What is done

For county *c* in week *t* of season *y*, the expected number of cases is

```
log(expected cases) = log(population)            ← offset: turns counts into incidence
                    + county effect                (shrunk toward the state average)
                    + seasonal curve(week)         (one shared shape over weeks 22–44)
                    + f_T(temperature, lag 0–16)   (DLNM surface, §3)
                    + f_H(humidity, lag 0–16)      (DLNM surface)
                    + f_P(log(1+precip), lag 0–16) (DLNM surface)
```

The observed count is modelled as **negative binomial** around that expected value. All
the smooth pieces are **penalized splines**: flexible curves with a built-in "wiggliness
penalty" whose strength is chosen automatically from the training data alone. The method
is fast restricted maximum likelihood, `fREML` (Wood 2011; Wood et al. 2016). The model is
one `mgcv::bam()` call, written out in `src/stage1_timed_fit_bam.R`.

In plain words: the model starts from each county's typical rate and the typical shape of
the season. It then asks how much this week's case count goes up or down given the weather
of this week and the previous 16 weeks.

### 2.2 Why this fits the data

| Feature of our data (Stage 1 review) | What it requires | How the model handles it |
|---|---|---|
| Cases are **counts**, and 92% of on-season county-weeks are zero; the largest weekly county count is 40 | A count distribution, not a bell curve | Negative binomial counts |
| Counts vary **more than a Poisson** model allows (variance/mean 1.2–11.6 in counties with ≥50 cases) | Extra variance | The negative binomial has a dispersion parameter, estimated from the data |
| Counties differ hugely in **population** (1,114 to 9.8 million) | Model incidence, not raw counts | `log(population)` offset (plan §3) |
| **8 counties never had an on-season case** in 20 seasons, and 17 had cases in ≤2 seasons. In each leave-one-season-out fold, 8–10 counties have zero training cases | A free per-county parameter would run off to "minus infinity" for these counties and break the fit | A **shrunk (random) county effect**: counties with little data are pulled toward the state average |
| Strong **seasonal shape**. Timing differs somewhat by county (the average case week runs from 35.3 in Butte to 39.1 in Los Angeles) | A seasonal curve | One shared curve (approved, Q2). Whether county-specific timing changes the conclusions is tested in **S2** |
| Temperature effects are expected to **rise then fall** (peak ≈24–25 °C, B6), and on-season temperatures span 12–28 °C | Curved, not straight-line, weather effects | A DLNM lets each weather–risk curve bend (§3) |
| Weather at neighbouring lags is **highly correlated** (temperature: r = 0.81 at 1 week, 0.60 at 4 weeks) | Separate coefficients for each of 17 lags would be unstable | Smooth lag curves (§3) |
| Only **20 seasons** and ~5,250 on-season cases | Guard against overfitting (B2 warns climate models overfit) | Penalties shrink unhelpful wiggles toward simple shapes, and every score comes from held-out seasons |

### 2.3 Alternatives considered

| Alternative | What it is | Why not the main choice |
|---|---|---|
| **Poisson** count model | Like this model, but with variance equal to the mean | Our counts are clearly over-dispersed (variance/mean up to 11.6). Poisson would give overconfident predictions and unfair log scores |
| **Zero-inflated** or **hurdle** negative binomial (used by A3) | Adds a separate "structural zero" process | Our zeros are explained by small counties, early/late weeks and low rates, which the negative binomial already produces. It adds a second sub-model to fit and justify. A zero-inflated model is kept as sensitivity S7 if the zero check C3 fails |
| **Logistic** model of "any case yes/no" (A1, A2) | Predicts presence, not counts | It throws away count information, while the plan asks for incidence |
| **Unpenalized DLNM** with hand-picked flexibility (A4; Gasparrini 2010) | The same structure, but someone picks the number of bends in advance | Picking the flexibility is a judgment call that would invite tuning. The penalized version chooses it from each training set automatically (Gasparrini et al. 2017) |
| **Bayesian hierarchical model** with INLA (C1, C2) | A very similar model, fitted with Bayesian software | Statistically close to this one (penalized smoothing is an "empirical Bayes" version of the same idea). INLA is not on CRAN, needs a separate install, and is harder to make reproducible |
| **Machine learning** (random forest, boosting; B3) | Flexible prediction without a specified shape | Weaker uncertainty estimates, and no direct exposure–lag–response curves for Figure 4. With ~5,000 cases and 20 seasons, overfitting risk is high (B2). It is also hard to fit the S/W/SW structure cleanly |
| **Mechanistic** transmission model (A5, B7) | Simulates birds, mosquitoes and people | Needs mosquito and case inputs, which the plan (§4) forbids |
| **Time-series models** (e.g. SARIMA, C5) | Predicts from recent case counts | Case-based predictors are forbidden (plan §4) |
| **County-specific seasonal curves** in the main models (the draft's choice) | Each county's curve shifts a little, shrunk toward the shared one (Pedersen et al. 2019) | Replaced at approval (Q2) by one shared curve. Also, its `gam()` test fit did not finish in 32 minutes (D1). Kept as sensitivity S2 |

### 2.4 Software and fitting method (approved: Q1, D3)

- **R 4.6.0 with `mgcv` 1.9.4.** `mgcv` ships with R, so **no new package was installed**.
  The project `.venv` and R's libraries are untouched, and R's temporary files are
  redirected into `model_prediction/.cache/rtmp`. Python stays in use for data review,
  scoring and figures.
- **Fitter: `bam(..., family = nb(), method = "fREML", discrete = TRUE, nthreads = 12)`.**
  `bam` is `mgcv`'s fitter for large data. `discrete = TRUE` rounds each covariate onto a
  fine grid of unique values so the heavy matrix calculations run once per grid value
  rather than once per row. This is a small, documented approximation that makes fitting
  much faster. The timed SW fit took 26.7 s with `bam`, against more than 32 minutes
  (unfinished) for `gam()` with the draft's county-specific curves (D1, D2).
- **Folds run one at a time**, each using 12 of the machine's 14 cores, rather than many
  fits side by side.

---

## 3. How the weather lags enter the model

### 3.1 What is done

For each weather variable, every on-season week uses that week's value and the 16 weeks
before it (17 numbers per variable, 51 in total). The 17 numbers are not given 17
separate effects. Instead the model fits one **smooth surface**: risk as a function of
*(weather value, how many weeks ago)*. Each week's contribution is read off that surface,
and the contributions are added up. This is a **distributed lag non-linear model**
(Gasparrini 2010), fitted in its penalized form (Gasparrini et al. 2017) as `mgcv`
`te(X, L)` terms:

- **Value direction:** a penalized cubic spline with 5 basis functions, so the curve can rise
  and fall.
- **Lag direction:** a penalized cubic spline over lags 0–16 with 5 basis functions, so the
  effect can build up and fade.
- **How smooth:** chosen automatically inside each training fold, so it is never set by
  looking at results. Spline knots sit at quantiles of the training data only.
- **Precipitation** enters as `log(1 + mm)`. In on-season weeks 60% of rainfall values are
  exactly 0, and the top 5% exceed 16 mm (some exceed 50 mm). On the raw scale a handful of
  storm weeks would control the curve. The log transform is fixed in advance, so it uses no
  data.
- **Humidity** is `sph × 1000` (g/kg) and **temperature** is `tavg` (°C), exactly as plan §4
  defines them.

### 3.2 Data check (plan task 1)

All 26,680 on-season county-weeks in 2006–2025 (58 × 23 × 20) have all 51 lagged values.
The weekly series has no gaps or duplicates, and our lags match the pipeline's own lag
columns exactly. Lag 16 for week 22 is week 6 of the same year, so no lag ever crosses into
the previous year. The drought index for S8 (`usdm_dsci`) is also complete at lags 0–16.

### 3.3 Alternatives considered

| Alternative | Why not |
|---|---|
| 17 separate coefficients per variable (unconstrained distributed lag) | Neighbouring lags are highly correlated (temperature r = 0.81 at 1 week). The coefficients would swing wildly and overfit |
| Pre-averaged windows (e.g. mean of lags 0–4, 5–8, 9–16) | The window edges are arbitrary choices, and the effect is forced to be flat within each window |
| A single "best lag" per variable chosen by screening | Picking the lag after looking at the data is a form of peeking, and it ignores spread-out effects |
| Linear-in-value distributed lag (DLM) | Cannot capture the rise-then-fall temperature response (B6, A4) |

---

## 4. How prediction skill is scored

### 4.1 Testing design: leave one season out

Each comparison model is fitted 20 times. Each time, one whole season (2006, …, 2025) is
held out, the model is trained on the other 19, and it then predicts every county-week of
the held-out season (58 counties × weeks 22–44 = 1,334 predictions). This follows ground
rule 1 and the blocked cross-validation advice of Roberts et al. (2017): weeks within a
season are not independent, so whole seasons are held out. No data-driven choice (knots,
smoothness, dispersion, discretization grid) uses the held-out season. All of them are
re-made inside each fold.

Leave-one-season-out lets the model learn from *later* seasons as well as earlier ones, so
it is not a true forecast. The forward-in-time check **S1** (train only on earlier seasons,
as in A2) is a sensitivity analysis, but **its result is mentioned in the main text** next
to the main result (approved, Q6).

### 4.2 Each prediction is a full probability distribution

For every held-out county-week the model gives a negative binomial distribution: the
probability of 0 cases, 1 case, 2 cases, and so on. Scoring whole distributions, rather
than single numbers, rewards a model for being right about its uncertainty too (Gneiting &
Raftery 2007).

### 4.3 Main score: the log score

**What:** for each county-week, `log(probability the model gave to the count that actually
happened)`. It is averaged over the season's 1,334 county-weeks, then over the 20 seasons.
Higher (closer to 0) is better. Comparisons use the **difference** from model S, season by
season.

**Plain-language reading:** a log-score gain of *g* means the model gave, on average,
`exp(g)` times as much probability to what actually happened, per county-week. For example,
*g* = 0.05 means about 5% more.

**Why this one:**
- It is a *strictly proper* score: a model can only do best by reporting its honest beliefs
  (Gneiting & Raftery 2007).
- It is the main score of the CDC WNV and dengue forecasting challenges (B1, B2, C5), and
  it gave the same rankings as the interval score in B2.
- It judges both the expected count and the spread, which matters for the uncertainty
  bands in Figure 2.
- It is the out-of-sample version of the quantity the model is fitted by (likelihood), so
  scores and fitting agree.

**Drawback, and the guard against it:** the log score punishes heavily when a model gives
almost zero probability to a big outbreak week. That is arguably a good property (missing
outbreaks matters), but it can let a few weeks dominate. The CRPS is the guard: it is a
secondary score, and sensitivity S6 re-applies the decision rules with it.

### 4.4 Secondary scores (reported, not used for decisions)

| Score | What it tells you | Source |
|---|---|---|
| **CRPS** (ranked probability score for counts), county-week, and its skill vs S | Like "average error in cases" but for whole distributions; less sensitive to rare surprises | Gneiting & Raftery 2007; Bracher et al. 2021; C4 |
| **Statewide weekly totals:** mean absolute error, and 50% / 90% interval coverage | How well the statewide curve in Figure 2 is tracked | — |
| **Season totals:** predicted vs observed statewide total per season, and their correlation across the 20 seasons | Whether big years are predicted as big (question 2; A1, C4) | — |
| **Statewide peak week error** | Timing | C5 |
| **Calibration:** do 90% intervals contain the truth about 90% of the time? (county-week and statewide) | Whether the uncertainty is honest | — |

---

## 5. Uncertainty in the comparisons, and the decision rules

### 5.1 How uncertainty is measured

For each comparison, the per-season log-score differences are computed: for example
`d_y = score_SW(y) − score_S(y)` for each of the 20 held-out seasons. Seasons are the
independent units here, since weeks inside a season share one outbreak. A **bootstrap**
then resamples the 20 seasons with replacement 10,000 times (seed 20261113) and takes the
mean each time. The middle 95% of those means is the **95% interval**. We also report in
how many of the 20 seasons the model beat S.

*Why this method:* it makes no assumption about the shape of the differences, it respects
the season structure, and it is easy to explain. *Alternatives:* a paired t-test across
seasons (assumes roughly normal differences, reported alongside as a check), the
Diebold–Mariano test (built for one long time series, not 20 separate seasons), and
bootstrapping individual county-weeks (ignores the correlation within a season, so the
intervals would be too narrow).

### 5.2 Decision rules (fixed now, before any results)

- **R1, "weather adds skill beyond the season" (question 3, primary):** the average gain of
  SW over S is above zero **and its 95% bootstrap interval lies entirely above zero.**
  Otherwise we report that weather did not reliably add skill.
- **R2, "variable X adds skill" (question 4):** the gain of SW over SW-without-X is above
  zero and its interval lies entirely above zero. Because there are three such tests,
  each uses a **98.3% interval** (Bonferroni: 5% ÷ 3), which keeps the chance of a false
  "adds" across all three at 5% or less. Variables are ranked by the size of the gain.
  *Caveat:* temperature and humidity are correlated (r = 0.61 raw, 0.18 after removing
  the seasonal pattern), so "drop one" measures what each adds **on top of the others**.
  Shared information is credited to neither.
- **R3, "weather alone" (W vs S):** reported with its 95% interval and the count of seasons
  won. There is no pass/fail. It answers "how much can weather alone predict?"
- **R4, the final model:** **SW, chosen now.** It is not replaced by whichever comparison
  scores best, because picking the winner after seeing results would flatter it. If R1
  fails, SW is still the model for Figures 2 and 4 and for the 2026 test, and the write-up
  says plainly that weather did not add skill.
- **2026 test (Stage 3):** all six models are refitted on all 20 seasons and scored on 2026
  with the same scores. With one season there is no bootstrap interval, so 2026 is shown
  against the spread of the 20 held-out seasons. **The write-up must say that the 2026 test
  covers the early season only** (approved, Q7). 2026 weather runs to week 39, so if the
  CDPH file ends there too, the scored weeks are 22–35, before the typical statewide peak
  (median week 39).
- **Sensitivity results never change R1–R4.** They are reported as checks on how robust the
  main result is.

---

## 6. Assumption checks, and what happens if one fails (approved, C1 amended per D3)

Checks run in Stage 2. "Fold" checks run inside every training fit. "Full" checks run on SW
fitted to all 20 seasons, and they are diagnostics only: they are not used to tune anything
that is scored.

| # | Check | How | If it fails |
|---|---|---|---|
| C1 | **Fit converged** (fold) | `mgcv` convergence flag; no errors | Refit that fold once with `bam(..., discrete = FALSE)` (the same model without the discretization approximation). If it still fails: **stop and ask** |
| C2 | **Enough flexibility** (fold) | `mgcv` basis-dimension test (`k.check`): k-index < 0.9 with p < 0.05 | Double that term's basis size once, in that fold (training data only), and log it. If it still fails, report it |
| C3 | **Count distribution fits**, especially zeros (full + held-out) | Rootogram (Kleiber & Zeileis 2016); observed vs expected number of zeros and of 1, 2, 3–5, 6–10, >10; randomized quantile residuals (Dunn & Smyth 1996) | If expected zeros are off by more than 2 percentage points, or the rootogram shows a systematic pattern, run **S7** (zero-inflated Poisson) and report both. The main results stay negative binomial unless the plan author approves a switch (logged in DEVIATIONS.md) |
| C4 | **Honest uncertainty** (held-out) | 90% intervals cover 85–95% of held-out county-weeks and statewide weeks; PIT histogram | Report it. Label the Figure 2 bands as over- or under-confident. Score comparisons are unaffected because both models are judged the same way |
| C5 | **Leftover week-to-week correlation** (full) | Autocorrelation of residuals at lags 1–4 within county-season, 11 top counties | Expected to some degree (outbreaks build up). It does not bias held-out scores, which are bootstrapped by season. Figure 4 intervals are labelled "approximate", and a season-block bootstrap of Figure 4 is run if lag-1 autocorrelation exceeds 0.2 |
| C6 | **Season and weather overlap** (concurvity) (full) | `mgcv::concurvity` between the seasonal term and each weather term | If above 0.8: the shapes in Figure 4 and the per-variable importance are flagged as "not separable from the season" in the write-up. Prediction scores are unaffected |
| C7 | **Drift over time** (held-out) | Season-total residual (observed ÷ predicted) plotted against year | Report it. This matters because of the reporting-delay trend found in Stage 1 (§11, Q3) |

---

## 7. Sensitivity analyses (approved list)

Each one re-runs the same leave-one-season-out design (unless noted) and is scored with
the same rules. None changes the main conclusions or the final model.

| # | Sensitivity | What it tests | Fits |
|---|---|---|---|
| S1 | **Forward-in-time testing:** train only on seasons before the test season, test 2011–2025 (so every fold has at least 5 training seasons) | Whether leave-one-season-out flatters the models by learning from future seasons (A2; Roberts et al. 2017). **Mentioned in the main text** | S, SW × 15 |
| S2 | **County-specific seasonal timing:** S and SW with `s(week, bs="cr", k=10) + s(week, county, bs="fs", xt="cr", k=5)` in place of the county effect + shared curve | Whether the conclusions depend on one shared seasonal curve (average timing differs by ~4 weeks between counties) | S, SW × 20 |
| S3 | **Weather as anomalies:** each weather value minus that county's average for that week, with averages computed from the training seasons only | Wimberly et al. (A2) found anomalies predicted better; it also separates weather from season more cleanly | SW × 20 |
| S5 | **Results by period** (2006–2014 vs 2015–2025), from the same held-out predictions | Whether the conclusion holds after the reporting-delay change (Q3) | none (re-scoring only) |
| S6 | **CRPS instead of the log score** for R1 and R2 | Whether the decision depends on the score | none (re-scoring only) |
| S7 | **Zero-inflated Poisson** (`mgcv` `ziP`), all six models | **Only if check C3 fails** | 6 × 20 |
| S8 | **Add drought:** SW + `te(DSCI_lag0..16, L)`, using the US Drought Monitor index already in the CSV (`usdm_dsci`, 0–500), compared with SW | Drought is the main climate driver of epidemic size in B5 and B4, and the 16-week precipitation window may be too short to capture it (Q5). **Sensitivity only** (plan §4 approval) | SW+drought × 20 |

**Struck at approval:** S4 (lags 0–8), S9 (minimum temperature), S10 (vapour-pressure
deficit).

**S2 run-time guard:** S2's county-specific term is the one that made the D1 fit so slow.
Before running S2 in Stage 2, the first S2 fold is timed. If that time × 40 fits projects
to **more than 2 hours**, Claude Code stops and reports before running the rest (D4).

---

## 8. What is deliberately *not* done

- No predictor uses case counts, no year effects, no long-term trend (plan §4).
- No weather or drought variable beyond `tavg`, `sph`, `prcp_total` in the main models.
  Drought appears only in S8.
- Nothing about the scoring or rules changes after Stage 2 starts. Anything that has to
  change goes in DEVIATIONS.md, marked with whether results had been seen.
- 2026 case data is not read until Stage 3.

---

## 9. How each Section 5 comparison is fitted

All six use the same data (2006–2025, weeks 22–44, all 58 counties), the same negative
binomial distribution, the same population offset, the same 20 leave-one-season-out folds
and the same scores. They differ only in which terms are included:

| Label | `mgcv` terms (plus `offset(log(population))`) | Notes |
|---|---|---|
| **S** | `s(county, bs="re") + s(week, bs="cr", k=10)` | Baseline: county level + one shared seasonal curve |
| **W** | `s(county, bs="re") + te(T,L) + te(H,L) + te(P,L)` | No time-of-year term, so any seasonality must come through the weather |
| **SW** | S terms + `te(T,L) + te(H,L) + te(P,L)` | Main and final model |
| **SW − temperature** | S terms + `te(H,L) + te(P,L)` | |
| **SW − humidity** | S terms + `te(T,L) + te(P,L)` | |
| **SW − precipitation** | S terms + `te(T,L) + te(H,L)` | |

`te(X,L)` = `te(X_lag0..16, L, bs="cr", k=c(5,5))`. T = `tavg`, H = `sph×1000`, P =
`log(1+prcp_total)`. Every model is fitted with
`bam(..., family = nb(), method = "fREML", discrete = TRUE, nthreads = 12)`, which estimates
the dispersion within each fold. Folds run one after another.

**Held-out predictions** are saved one file per model × season in `outputs/folds/` (plan
§9). Each file holds, per county-week, the observed count, the predicted mean, the
dispersion, and both scores, so partial runs are never lost. **Uncertainty bands** for
Figure 2 come from simulation: 1,000 draws of the model coefficients from their estimated
uncertainty (`mgcv`'s posterior covariance), each followed by a negative binomial draw per
county-week, summed to statewide totals. Seeds are fixed (20261113).

---

## 10. Estimated run time

**The timed test (D2).** One `bam` fit of SW on 19 seasons (25,346 rows) took **26.7 s** of
wall-clock time with 12 threads and converged without warnings. Reading the CSV took 1.7 s.
(The draft's `gam()` fit with county-specific curves had not finished after 32 minutes,
D1.)

**Estimate.** SW is the largest main model, so its time is used for every fit. Smaller
models (S, SW − X) and shorter training sets (S1) should be faster.

| Work | Fits | Estimate |
|---|---|---|
| Main comparisons: 6 models × 20 folds | 120 | ≈ 55 min |
| Full-data fits: SW for checks C3, C5, C6 (Stage 2); 6 models on all 20 seasons for 2026 and Figure 4 (Stage 3) | 7 | ≈ 3 min |
| S1 forward-in-time (S, SW × 15) | 30 | ≈ 15 min |
| S3 anomalies (SW × 20) | 20 | ≈ 10 min |
| S8 drought (SW + drought × 20; 4 weather surfaces, so somewhat slower) | 20 | ≈ 12 min |
| S5, S6 re-scoring; bootstrap (10,000 × 20 seasons); simulation for Figure 2 and check C4; k-checks; figures | — | ≈ 20–30 min (guess, not timed) |
| **Total without S2 and S7** | **197** | **≈ 2 hours** |
| S2 county-specific timing (S, SW × 20) | 40 | **Unknown.** Timed on its first fold and run only if projected ≤ 2 hours (§7) |
| S7 zero-inflated Poisson (only if C3 fails) | 120 | Unknown, probably ≈ 1 hour or more. Run only if triggered |

**How sure is this?** It rests on one fit, so treat it as ±50%. Folds differ in data and
may need different numbers of iterations, and W (no seasonal term) may converge more
slowly. Nothing here is near a limit that would require changing the design. Stage 2 logs
the actual time of every fit.

---

## 11. Answers to the Stage 1 questions (recorded at approval, 2026-11-13)

| # | Question (short) | Decision | Logged |
|---|---|---|---|
| Q1 | Fit models in R? | **Yes:** R 4.6.0 with `mgcv` | D6 |
| Q2 | County-specific seasonal timing in the main models? | **No:** one shared curve + shrunk county effect. County-specific timing becomes S2 | D4 |
| Q3 | Growing reporting delays (on-season share of cases fell from a median of 89% in 2006–2012 to 71% in 2020–2025) | **(a)** Accept and report it, and run S5 (results by period). The analysis window and outcome stay as the plan defines them | D6 |
| Q4 | How to pick Figure 1's "11 highest-burden counties" | **By total on-season cases:** Los Angeles, Orange, Kern, Stanislaus, Riverside, Fresno, Butte, San Bernardino, Sacramento, Tulare, San Joaquin | D6 |
| Q5 | Drought sensitivity S8? | **Yes, as a sensitivity analysis only** | D5 |
| Q6 | How to report forward-in-time testing (S1) | **A sensitivity analysis, mentioned in the main text** | D5 |
| Q7 | 2026 test covers early season only | **Accepted.** The write-up says so | D6 |
| Q8 | Optional S9 (minimum temperature), S10 (VPD)? | **Struck** | D5 |
| Q9 | Figure 2 seasons | **2014 (largest), 2025 (smallest), 2006 and 2019** (tied closest to the median on-season total of 221) | D6 |
| — | Sensitivity list | Keep S1, S3, S5, S6, S7 (only if C3 fails), S8; add S2; **strike S4** | D5 |
| — | Assumption checks | C1–C7 approved as written. C1's fallback was amended because `bam` is now the main fitter (D3) | D3 |
