# Analysis plan: forecasting weekly on-season WNV cases

**Status: FROZEN (2026-12-06).** Drafted 2026-11-28; frozen by the plan author after approving
`STAGE1_PROPOSAL.md`, before any Stage 2 fit and with no predictions or scores in existence.
The frozen copy is `ANALYSIS_PLAN_frozen_2026-12-06.md`, with its SHA-256 in
`ANALYSIS_PLAN_frozen_2026-12-06.sha256`. Neither is edited afterwards. Every change from now
on is a numbered entry in `DEVIATIONS.md`, never a silent edit of this file.

**Who decides what.** The plan author (Sasha) set the goals, fixed decisions and ground rules
in §1–§4, and is new to statistical modelling. Claude Code proposes the technical methods in
plain language (`STAGE1_PROPOSAL.md`). Nothing technical is used until the plan author
approves it. Once approved, the proposal is as fixed as this plan.

---

## 1. Goal and questions

Build forecasting models for weekly county West Nile virus (WNV) case counts in the on-season
and compare them fairly. A forecast may use any data in the dataset that would have been known
when it was made, including recent case counts.

1. **How much better than the season-only baseline (S) can we forecast, at each horizon?**
2. **Which model does best:** (G) a negative binomial GAM with recent cases, (L) LightGBM with
   recent cases, (E) an equal-weight ensemble of G and L, or (H) an hhh4 endemic–epidemic
   model?
3. **Once recent cases are in, does weather add anything?**
4. **Can any of them predict season size, and give statewide intervals with correct
   coverage?** These were the main failures of the first study (`model_prediction/`).

## 2. Relation to earlier work

- **`model_prediction/`** is a finished, separate study (weather-only prediction; null result).
  Nothing in it is changed. This study reuses its lessons:
  - its season-only model S;
  - its scoring;
  - its season bootstrap;
  - one lag-matrix copy per `te()` weather term (its D21).
- **Pilot disclosure.** `docs/MODEL_RECOMMENDATIONS.md` (2026-11-11) already reported scores for
  a GAM and a LightGBM with recent cases. They used different weeks (18–53) and mixed horizons,
  and weather lags started at 0.
  - That exploratory pilot motivated this study.
  - Its numbers are **not** results of this study and are not reused.
  - It does not choose any method here.
- **2026 is not a blind test.** The 2026 observed counts (weeks 22–35) were already seen in
  `model_prediction`'s final test (84 cases statewide). The 2026 test here is still used only
  once, for the final model chosen by the rule in §6. The write-up must say it is not blind.

## 3. Data (fixed)

- **Input, read only:** `data/processed/ca_wnv_weather_weekly.csv`. The data, the pipeline and
  the project `.venv` stay unchanged.
- **Outcome:** `wnv_cases`, the weekly county count, with a `log(population)` offset.
- **Units:** all 58 California counties.
- **Seasons:** 2006–2025 for model comparison; 2026 for the final test.
- **Scored weeks:** MMWR weeks 22–44 (the on-season window of `model_prediction`), so each
  season has 58 × 23 = 1,334 scored county-weeks, and 26,680 in all.
- **Required secondary scoring window: MMWR weeks 22–51** (plan author's decision,
  2026-12-05, no results seen). Weeks 45–51 held 13% of 2006–2017 cases and 17% of 2018–2025
  cases, so the late-season tail is scored too. Every model, rule (R1–R5) and score is also
  reported on weeks 22–51, in the main text next to the primary results; decisions (R4) still
  use weeks 22–44. Weeks 52–53 (year-end catch-up reports: 3% of cases in 2006–2017, 11% in
  2018–2025) and weeks 1–21 (3 cases in 20 seasons) are never scored. Models are fitted on the
  rows of the window being scored.
- **2026 final test:** the 2026 on-season weeks in the file minus the last 4. The file ends at
  week 39, so weeks 22–35 are scored (812 county-weeks).

## 4. Forecasting set-up and ground rules (fixed)

**Horizons.** Forecasts are made h = 1, 2 and 4 weeks ahead. **The primary horizon is 4
weeks.**

**No horizon beyond 4 weeks and no recent-case window longer than 4 weeks** (plan author's decision, 2026-12-05, no results seen).
A county's seasonally adjusted week-to-week correlation falls from 0.23 at lag 1 to 0.05 at
lag 8, so horizons of 8+ weeks would reproduce S, and longer case windows would add sparse,
correlated inputs. The one longer input is the season-to-date total (STAGE1_PROPOSAL.md §3.1),
which measures how big the season is rather than week-to-week persistence.

**Information rule.** A forecast for week t at horizon h may use only:
- cases reported up to week t − h;
- weather up to week t − h;
- earlier seasons' cases, through what the model learned in training.

Year effects are not allowed.

**Model list (fixed; nothing is added or dropped after results are seen).**

| Label | Model | Role |
|---|---|---|
| **S** | Season-only GAM of `model_prediction` (county random effect + `s(week)`), refit on this study's rows | Reference for every comparison |
| **G** | S + recent-case terms, including the season-to-date total | Main |
| **L** | LightGBM with county, week of year and recent cases, including the season-to-date total | Main |
| **E** | Equal-weight ensemble of G and L (weights fixed at ½, not fitted) | Main |
| **H** | hhh4 (R package `surveillance`), negative binomial, with endemic (county, season), autoregressive (own recent cases) and neighbourhood (adjacent counties' recent cases) components | Main |
| **G+W, L+W, H+W** | The same models plus `tavg`, `sph` (g/kg) and `log1p(prcp_total)` at lags h to 16 | Secondary; answer question 3 |
| **E3** | Equal-weight ensemble of G, L and H | Secondary |

**Testing.**
- **Primary: leave one season out over 2006–2025.** Each season is forecast by models trained
  on the other 19.
- **Required secondary: forward in time.** Each test season 2011–2025 is forecast by models
  trained only on earlier seasons. This is reported **in the main text**, because reporting
  delays have grown over time.
- **Final test:** 2026 weeks 22–35, used once (§6, §2).

**Ground rules** (the same as `model_prediction`):
1. Every score comes from whole seasons the model never saw in training.
2. Every model is always compared with S.
3. **No peeking.** No tuning, weights, dispersion or feature choice may use the held-out
   season or 2026.
4. Rules are fixed before results exist.
5. Results are reported whatever they show.
6. If something cannot be done as planned, stop and ask rather than improvise.
7. Every change is logged in `DEVIATIONS.md`, marked "results seen" or "no results seen".

**Process.**
- All work is inside `model_forecast/`. Git is used only to move the work between computers
  (plan author's decision, 2026-12-05): commits go on a branch, never on `main`, and the
  project-local R library `.rlib/` is never committed.
- Code is in `src/` and the seed is 20261128.
- Fits are resumable: a finished model × season is skipped.
- Each stage writes `MANIFEST.txt` (with SHA-256) and `REPORT.md`.
- `run_all` rebuilds everything.
- Any missing package or download is raised with the plan author first.

## 5. Scores (details in STAGE1_PROPOSAL.md §5)

- **Main score:** the negative binomial **log score** per county-week (as in
  `model_prediction`). It is averaged over a season's county-weeks, then over seasons.
- **Secondary scores:**
  - CRPS;
  - statewide weekly mean absolute error;
  - 50% and 90% interval coverage, county-week and statewide;
  - season-total correlation;
  - peak-week error.
- **Uncertainty:** paired season-level differences, with a bootstrap over seasons (10,000
  resamples).

## 6. Decision rules (proposed in STAGE1_PROPOSAL.md §6; fixed once approved)

- **R1 (question 1).** Each of G, L, E and H is compared with S at each horizon. A model
  "beats S" at a horizon if its mean gain is above zero and the 95% interval lies entirely
  above zero.
- **R2 (question 2).** G, L, E and H are compared in pairs at the primary horizon, with a
  multiple-comparison correction.
- **R3 (question 3).** Weather "adds skill" to X if the interval for X+W vs X lies entirely
  above zero.
- **R4 (final model).** A rule, fixed in advance, picks the final model: the highest mean log
  score at h = 4. Statistical ties are broken by the score at h = 2, then h = 1, then by
  simplicity (STAGE1_PROPOSAL.md §6).
- **R5 (question 4).** Fixed definitions of "tracks season size" and "correct coverage".

## 7. Stages

| Stage | What | Fitting |
|---|---|---|
| **1** | This plan (as a draft); the forecasting data review (`outputs/stage1/`); the methods proposal; one timed test fit per model family | Only the timed fits, which record time and convergence only |
| **1b** | After approval: install the approved packages, run the remaining timed fits (L, H), update the run-time estimate, and **freeze this plan** | Timed fits only |
| **2** | All models × horizons under leave-one-season-out and forward-in-time testing; scores; bootstrap; rules R1–R5; assumption checks | Yes |
| **3** | The 2026 final test of the model chosen by R4 (and S); figures; final report | Yes (2026 only) |

Each stage ends with a report and stops for the plan author's review before the next one.

## 8. What is deliberately not done

- No year effects and no long-term trend.
- No predictors other than those in the dataset.
- Nothing from `model_prediction` or the pilot is reused as a result.
- 2026 case values are not read before Stage 3.
- No model is added or dropped, and no rule is changed, after results are seen without a
  logged deviation.
