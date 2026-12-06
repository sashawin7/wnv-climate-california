# Handoff: context and plan for the model_forecast study

**Updated 2026-12-06 on the second PC: see A5 for the current state and the next steps.**

**Written 2026-12-05, on the first PC, for whoever continues the work on the second PC**
(16 GB RAM, faster CPU), most likely a new Claude Code session that has not seen the
earlier conversation. This file is meant to be enough on its own to understand the project,
the current goal, every decision already made, and what to do next, in order.

Other files hold the full detail and **win if anything here disagrees with them**:
`ANALYSIS_PLAN.md` (goals, fixed rules), `STAGE1_PROPOSAL.md` (exact methods and the
decisions table at its end), `DEVIATIONS.md` (every change, D1 onward). Read them before
writing code; use this file as the map.

---

## Part A. Context

### A1. The project

ClimateWNV (`github.com/sashawin7/wnv-climate-california`) studies human West Nile virus
(WNV) cases and weather in California's 58 counties since 2006.

- **Data pipeline** (`src/`, Python): downloads CDPH weekly WNV cases, NOAA temperature and
  precipitation, gridMET humidity and vapour pressure deficit, US Drought Monitor, Census
  population and county boundaries, and joins them into one table:
  `data/processed/ca_wnv_weather_weekly.csv`, **one row per county per MMWR week**, from
  2006 week 1 to 2026 week 39. Main columns used here: `county`, `mmwr_year`, `mmwr_week`,
  `week_start`, `wnv_cases`, `population`, `tavg` (°C), `sph` (kg/kg), `prcp_total` (mm).
- **Data facts that drive every model choice** (2006–2025):
  - cases are sparse: 92% of on-season county-weeks are 0; variance is up to 12× the mean
    (overdispersed, so negative binomial, not Poisson);
  - 8 counties never had an on-season case, so county effects must be shrunk (random), not
    free (fixed);
  - the top 11 counties hold about 81% of cases;
  - seasons differ a lot: 86 to 694 on-season cases;
  - cases by week: weeks 1–21 had 3 cases in 20 years; weeks 22–44 hold the main season;
    weeks 45–51 hold 13% (2006–17) and 17% (2018–25) of cases; weeks 52–53 are year-end
    catch-up reports (3% then 11%), which no model can predict;
  - reporting delays have grown, so recent seasons have fewer cases inside weeks 22–44.
- **The plan author** is Sasha, the project owner, **new to statistical modelling**. Explain
  choices in plain language, recommend one option when asking, and ask through short
  questions rather than long menus. Sasha makes every decision about goals and methods.

### A2. The first study: `model_prediction/` (finished, do not change)

Question: does weather (temperature, humidity, precipitation over the previous 0–16 weeks)
predict weekly county cases better than county + time of year alone?

- Models: negative binomial GAMs in `mgcv::bam`. **S** = county random effect + smooth
  week-of-year curve (`s(week)`) + log(population) offset. **SW** = S + a penalized
  distributed-lag surface for each weather variable.
- Testing: leave one season out over 2006–2025 (each season predicted by a model trained on
  the other 19), weeks 22–44; 2026 used once as a final test. Main score: negative binomial
  log score per county-week, with a bootstrap over seasons.
- **Result: weather added nothing measurable.** SW vs S: −0.21% per county-week, 95%
  interval [−0.46%, +0.03%]; no decision rule passed.
- **Failures this study tries to fix:**
  - no model could predict **how big a season would be** (S predicted 240–280 cases every
    year; correlation with actual season totals about 0 or negative);
  - **statewide 90% intervals held only 79% of weeks**;
  - residuals stayed autocorrelated (0.16 pooled; about 0.3 in Los Angeles and Orange):
    recent cases carry information the models did not use.
- A pilot (`docs/MODEL_RECOMMENDATIONS.md`) found that adding recent cases cut error by
  18–25%. It motivated this study but its numbers are **not** reused.
- Reusable code: `model_prediction/src/stage2_common.R` (NB log score, exact NB CRPS
  `crps_nb()`, PIT), `v2_common.R` (one lag-matrix copy per weather `te()` term, its fix
  D21), `v2_mechanics_test.R` and `v2_lag_check.R` (tests on simulated data).

### A3. This study: `model_forecast/`

**Goal: forecast weekly county WNV cases 1, 2 and 4 weeks ahead, using everything that would
have been known at the time, including recent case counts, and compare models fairly.**

Questions (ANALYSIS_PLAN.md §1):
1. How much better than the season-only model S can we forecast, at each horizon?
2. Which model is best: G, L, E or H (below)?
3. Once recent cases are in, does weather add anything?
4. Can any model track season size and give statewide intervals with correct coverage?

### A4. Status on 2026-12-05

| Item | Status |
|---|---|
| Stage 1: data review (`outputs/stage1/`), GAM timed fit (D1) | Done |
| Plan author's answers to Q1–Q15 and new decisions | Done; table at the end of `STAGE1_PROPOSAL.md`, summarised in Part B |
| Stage 1b on the first PC: packages (D4), 100 m adjacency (D5), LightGBM and hhh4 timed fits (D6) | Done |
| Second PC: set up and re-timed (Part C steps 1–5; D7, D8) | Done 2026-12-06. LightGBM fixed at 4 threads; projection about 11.9 h |
| Plan frozen | **Yes, 2026-12-06** (Part C step 6; D9) |
| Stage 2 code | **Written and tested 2026-12-06** (D10); see A5 |
| Predictions or scores | **None exist** (only on simulated data, in the mechanics test) |

**Why the move to the second PC:** Stage 2 projects to about 13–14 hours on the first PC,
over the 12-hour stop rule (Q15). LightGBM is about two-thirds of it.

### A5. Status at the end of 2026-12-06 (second PC) and what comes next

**Where the project is:** `C:\Users\sasha\projects\ClimateWNV_PC` on the second PC, moved out
of OneDrive at the plan author's request (D11). Branch `forecast-stage1b`, pushed to GitHub.
Any copy under `OneDrive\Documents\projects\` is old and is not the working copy.

| Item | Status |
|---|---|
| Part C steps 1–6 (software, code, data, packages, re-timing, freeze) | Done (D7–D9) |
| Step 7 part 1: shared code, model functions, mechanics test | Done (D10); commit `4210e10` |
| Step 7 part 2: run scripts and ensembles | Done (D10); commit `324f427` |
| Mechanics test (`src/stage2_mechanics_test.R`) | **81 checks, all pass** (`outputs/stage2/mechanics_test.txt`) |
| Plan author: run time may exceed 12 hours | Decided 2026-12-06 (D10): Q15 no longer stops Stage 2 |
| Step 7 part 3: `src/stage2_summarize.py`, `src/stage2_c3_hhh4.R`, `run_all STAGES=2` | Written and tested on invented folds only (D13) |
| Real Stage 2 fits | **Launched 2026-12-06 14:18** with `src/stage2_launch.ps1` (D12); progress: `python src/stage2_summarize.py --status` |

**After the fits finish (D12, D13):** `Rscript src/stage2_c3_hhh4.R`, then `python src/stage2_summarize.py`, then `python src/write_manifest.py stage2`; review `outputs/stage2/REPORT.md` with the plan author. If the launcher was interrupted, start it again (it resumes).

**Plan author's intended next session:** launch the real fits in the background, one at a
time, and write the summary script while they run (it only reads finished fold files).
Expected run time from the simulated-data timings: about 15–16 h (GAM ~1 h, LightGBM ~7 h,
H ~1 h, H+W ~5 h, ensembles ~1.5 h); real data may differ. Log the real timings.

**How to launch** (from the project root, in Git Bash; R is per-user, not on PATH):

```bash
R="$LOCALAPPDATA/Programs/R/R-4.6.2/bin/Rscript.exe"
cd model_forecast
"$R" src/stage2_mechanics_test.R          # optional re-check on simulated data (~9 min)
"$R" src/stage2_run_gam.R && "$R" src/stage2_run_lgb.R && \
"$R" src/stage2_run_hhh4.R && "$R" src/stage2_run_ensembles.R
```

Run it detached and log to `outputs/stage2/run_log.txt` (each script appends there itself).
Each script skips finished folds, so after a crash or restart just run the same command
again. A failed C1/C8 check writes `*_FAILED.txt` and the run carries on; the summary must
then stop before any result and ask (STAGE1_PROPOSAL.md §7).

**Stage 2 file layout (actual; Step 7's table was a proposal):**

| File | Does |
|---|---|
| `src/stage2_common.R` | settings (seed, NSIM, windows, horizons, threads), data, inputs per horizon, folds, NB and mixture scores, atomic resumable fold files, `read_gz` |
| `src/stage2_gam.R` | S, G, G+W: fit with C1/C2, forecasts, coefficient-draw statewide draws; G saves a recipe for the ensembles |
| `src/stage2_lgb.R` | L, L+W: inner 5-fold CV over seasons, θ out of fold (C6), refit, NB draws |
| `src/stage2_hhh4.R` | H, H+W: fit with C1, paths for h = 2, 4 (exact NB mixture), parameter-draw statewide paths, C8, C9 |
| `src/stage2_ensemble.R` | E, E3: average of means, geometric-mean θ; regenerates G's and H's draws and checks them against the stored draws |
| `src/stage2_run_*.R` | the four run scripts above |
| `outputs/stage2/folds/<window>/<model>_h<h>_<scheme>_<season>*` | per fold: rows `.csv.gz` (county-week scores), `_draws.csv.gz` (2,000 statewide draws per week), `_fit.csv` (written last: marks the fold done), `_kcheck.csv` (GAM), `_means.rds` (G, H recipes), `_FAILED.txt` |

Models are named S, G, GW, L, LW, H, HW, E, E3 in file names; S uses h = 0. Rows files hold
county, season, week, population, observed, mu, theta (NA for the H mixture), logscore, crps,
F_y, F_ym1 (for PIT) and q05, q25, q75, q95.

**Still to write (Step 7 part 3), following Step 8 and STAGE1_PROPOSAL.md §5–§7:**
`src/stage2_summarize.py` (read only the fold files: stop first if any `_FAILED.txt` exists;
mean log score and CRPS; season bootstrap, 10,000 resamples, seed 20261128, the same resamples
for every comparison; seasons won; paired t-test; R1–R5; coverage, county-week and statewide;
PIT; season-total correlation; peak-week error; C2–C9 summaries; run times; tables, plots,
`outputs/stage2/REPORT.md` with a plain-language summary first), and `STAGES="2"` in `run_all`.

---

## Part B. The study design, with every decision

### B1. Ground rules (ANALYSIS_PLAN.md §4; not negotiable without the plan author)

1. Every score comes from whole seasons the model never saw in training.
2. Every model is always compared with S.
3. **No peeking:** no tuning, weights, dispersion or input choice may use the held-out season
   or 2026.
4. Rules are fixed before results exist. 5. Results are reported whatever they show.
6. **If something cannot be done as planned, stop and ask; do not improvise.**
7. Every change goes in `DEVIATIONS.md`, marked "results seen" or "no results seen".
- **2026 case values are never read before Stage 3.** `load_weekly()` in
  `src/stage1b_common.R` drops 2026 rows.
- Seed **20261128** everywhere. Fits are resumable (a finished model × season file is
  skipped). Each stage writes `MANIFEST.txt` (SHA-256) and `REPORT.md`, and **stops for the
  plan author's review**.
- Install nothing new and download nothing without asking.
- *Note:* ANALYSIS_PLAN.md §4 says "no git". The plan author has since chosen to move the
  work between PCs through git; commit only on a branch, and never commit `data/` or `.rlib/`.

### B2. Data, weeks and testing

- **Seasons:** 2006–2025 for comparisons; 2026 weeks 22–35 for the final test (file ends at
  week 39; the last 4 weeks are dropped as incomplete).
- **Scoring windows:** primary **weeks 22–44** (26,680 county-weeks). Required secondary
  **weeks 22–51**, reported in the main text next to the primary. Each window has its own fits
  (models fitted on that window's rows). The final-model rule R4 uses weeks 22–44 only. Weeks
  1–21 and 52–53 are never scored.
- **Horizons:** h = 1, 2, 4 weeks; **h = 4 is primary.** No longer horizons, no case window
  longer than 4 weeks (deseasonalised autocorrelation falls from 0.23 at lag 1 to 0.05 at
  lag 8).
- **Information rule:** a forecast of week t at horizon h uses only cases and weather up to
  week t − h. No year effects, no trend.
- **Testing schemes:**
  - **leave one season out** over 2006–2025 (20 folds), primary;
  - **forward in time:** each season 2011–2025 forecast from earlier seasons only (15 folds),
    reported in the main text;
  - **final:** one fit on 2006–2025 for 2026 (Stage 3).

### B3. Inputs

Built within each county from the full weekly series (STAGE1_PROPOSAL.md §3.1;
code in `src/stage1b_common.R`, `add_recent_cases()` and `weather_lags()`):

| Input | Definition | Used by |
|---|---|---|
| `own1` | cases in week t − h | G, L |
| `own4` | cases in weeks t−h−3 … t−h | G, L |
| `nb4` | sum of `own4` over adjacent counties | G, L (H has its own neighbour term) |
| `std` | season-to-date: cases in weeks 18 … t−h of the same season | **G, L only** (decided 2026-12-05) |
| weather | `tavg`, `sph`×1000 (g/kg), `log1p(prcp_total)` at lags h … 16 | the +W variants only |

G and L use `log1p()` of each case input. **Adjacency: `outputs/stage1b/adjacency.csv`**
(counties within 100 m: 141 pairs), not the Stage 1 strict file.

### B4. Models (fixed list)

| Label | Model | Role |
|---|---|---|
| **S** | `mgcv::bam`, NB: `offset(log pop) + s(county, bs="re") + s(week, bs="cr", k=10)`; `method="fREML", discrete=TRUE, nthreads=12` | Reference for everything |
| **G** | S + `s(log1p(own1))` + `s(log1p(own4))` + `s(log1p(nb4))` + `s(log1p(std))`, each `bs="cr", k=5`; one fit per horizon | Main |
| **L** | LightGBM, Poisson objective, `init_score` = log pop + log(training cases ÷ training population-weeks); inputs county (categorical), week, the 4 case inputs. Fixed settings (lr 0.02, 15 leaves, 100 per leaf, feature/bagging 0.8, L2 1, `min_data_per_group` 100, `cat_smooth` 10, deterministic). **Round count by 5-fold inner CV over whole training seasons (≤ 2,000 rounds); θ by ML on the out-of-fold means**; refit on all training seasons. Forecast = NB(mean, θ). One fit per horizon | Main |
| **H** | `surveillance::hhh4`, `family="NegBin1"`. Endemic: `-1 + ri(type="iid", corr="none")` + 2 sine/cosine waves in MMWR week, offset = county share of state population. Own autoregression: `-1 + ri(...)` + 1 wave. Neighbours: `1` + 1 wave, `weights = neighbourhood(x) == 1, normalize = TRUE` (each county's cases shared equally among its neighbours). Likelihood only on training seasons' weeks 19–44 (19–51 for the secondary window) via `control$subset`. **Fitted once per fold; h = 2, 4 by simulating 2,000 paths** from the counts at t − h; week t scored as the average of the exact NB distributions given each path's week t − 1 | Main |
| **E** | Ensemble of G and L: **average of the members' means**, `mu_E = ½ mu_G + ½ mu_L`, `y ~ NB(mu_E, theta_E)`, `theta_E = sqrt(theta_G · theta_L)` from the same fold. Nothing fitted to E's own scores | Main |
| **G+W, L+W, H+W** | + weather: G+W adds a `te(X, lag)` surface per variable over lags h–16, **each with its own lag-matrix copy**; L+W adds the raw lag columns; H+W adds each variable as a 3-df natural-spline distributed lag (linear in value) in the endemic part, fitted per horizon | Secondary, question 3 |
| **E3** | ⅓ each of G, L, H, by averaging means as for E (θ: cube root of the product) | Secondary |

Reasoning for these choices is in STAGE1_PROPOSAL.md §3; the timed-fit code in
`src/stage1b_timed_fit_*.R` already implements G+W, L/L+W and H/H+W fits.

### B5. Scores (STAGE1_PROPOSAL.md §5)

- **Main score: NB log score per county-week**, averaged over a season's county-weeks, then
  over seasons. Gain over S per season; positive = better.
- Secondary: exact CRPS; statewide weekly MAE; 50%/90% interval coverage, county-week and
  statewide; season-total correlation (log observed vs log forecast statewide totals across
  seasons); peak-week error; PIT histograms.
- **Statewide distributions:** 2,000 joint draws of all 58 counties, summed. S, G: coefficient
  draws from mgcv's posterior then NB draws. H: the simulated paths with parameter draws.
  L: NB draws at L's means (no parameter uncertainty; stated, Q14). E, E3: draws of the
  averaged county means, then NB(`theta_E`) noise.
- **Uncertainty:** per-season differences, bootstrap over seasons, **10,000 resamples, seed
  20261128, the same resamples for every comparison**, percentile intervals; plus seasons won
  and a paired t-test as a check.

### B6. Decision rules (fixed; STAGE1_PROPOSAL.md §6)

"Passes" = mean gain above 0 and the interval entirely above 0.

| Rule | What | Interval |
|---|---|---|
| R1 | G, L, E, H each vs S at h = 1, 2, 4 | 95% |
| R2 | all 6 pairs of G, L, E, H at h = 4 | 99.17% |
| R3 | G+W vs G, L+W vs L, H+W vs H at h = 4 | 98.3% |
| R4 | **final model**, see below | 99.17% |
| R5 | season size and coverage | 95% |

**R4 (decided by the plan author).** "Tied with the best" = the 99.17% interval for
(model − best) includes 0. Among G, L, E, H: keep the best at h = 4 and all tied with it; of
those, keep the best at h = 2 and all tied with it; of those, the best at h = 1 and all tied;
if several remain, the simplest in the order **G < H < L < E**. Report the caveat that h = 1
scores are the most flattered by final (not real-time) counts.

**R5.** *Tracks season size:* season-total correlation > 0 with its 95% bootstrap interval
above 0. *Correct coverage:* statewide 90% intervals hold 85–95% of weeks **and** 50%
intervals hold 40–60%. Question 4 is "yes" for a model that passes both at h = 4. Under
leave-one-season-out, S shows a spurious negative season-size correlation (holding out a big
year makes training years look small); the forward-in-time version has no such artefact.

R1–R5 are computed for both testing schemes and both scoring windows; only
leave-one-season-out, weeks 22–44 decides R4.

### B7. Checks (STAGE1_PROPOSAL.md §7)

| # | Check | If it fails |
|---|---|---|
| C1 | Convergence (mgcv flag; hhh4 convergence, finite log-likelihood, positive-definite Fisher information; L's round count below 2,000) | Record `*_FAILED.txt`, finish the other fits, then **stop and ask**. No automatic fallback |
| C2 | Basis size: `k.check` (k-index < 0.9, p < 0.05); weather surfaces edf ≥ 90% of k′ | Double k once in that fold and refit; if still flagged, report |
| C3 | Count distribution / rootogram, main models at h = 4 | Report |
| C4 | PIT and coverage | Report and label |
| C5 | Leftover autocorrelation of randomised quantile residuals, top 11 counties | Report; lag-h value > 0.2 is a limitation |
| C6 | L's θ out of fold vs in sample; L's PIT | Report |
| C7 | Drift: observed ÷ forecast season totals vs year (Spearman) | Report |
| C8 | hhh4 stability: largest eigenvalue of the epidemic matrix at peak; any simulated county-week > 400 | **Stop and ask**; fallback offered: direct h-week hhh4 |
| C9 | hhh4 Monte Carlo error: log score of path halves differ > 0.001 | Rerun with 5,000 paths |

### B8. Known limitations to state in the write-up

- Counts are **final, not as known at the time** (late reports), so recent-case models look
  somewhat better than a real-time forecaster could do, most of all at h = 1 (Q11).
- **2026 is not a blind test:** its counts were seen in `model_prediction`. Only the R4 model
  and S are scored on it (Q10).
- No previous-season totals: they would leak the held-out season under leave-one-season-out
  (Q12).
- L's statewide bands lack parameter uncertainty (Q14).

---

## Part C. The plan, step by step

### Step 1. Software on the second PC

| Software | First PC | How |
|---|---|---|
| Git for Windows (with Git Bash) | — | `run_all` is a bash script |
| R | 4.6.0 | any 4.6.x; record the version |
| `mgcv`, `data.table` (main R library) | 1.9-4, 1.18.6.1 | `install.packages(c("mgcv", "data.table"))` |
| Python | 3.13.3 | |
| Claude Code | — | optional |

**The GPU is not used.** mgcv and hhh4 are CPU-only, CRAN's `lightgbm` is a CPU build, and
LightGBM's GPU mode is not deterministic, which the plan requires.

### Step 2. Code

```bash
git clone https://github.com/sashawin7/wnv-climate-california
cd wnv-climate-california
git checkout forecast-stage1b        # until PR #3 is merged; then main
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

### Step 3. Data: copy by hand, never rebuild

`data/` is not in git. Copy these two files from the first PC into the same folders:

| File | SHA-256 |
|---|---|
| `data/processed/ca_wnv_weather_weekly.csv` (67 MB) | `a7ebb9a0e0b4982356761941513759d2163814949dd69881b2c375d3ce82971e` |
| `data/raw/ca_counties.gpkg` (0.8 MB) | `0940547311ac2526629330290590021015293271ee88c1ebe5ad54df972d7cbe` |

```bash
sha256sum data/processed/ca_wnv_weather_weekly.csv data/raw/ca_counties.gpkg
```

Both must match exactly. **Do not run the pipeline in `src/`:** it downloads the current CDPH
file, which has changed since 2026-10-05.

### Step 4. Packages and setup check

In PowerShell from `model_forecast/` (a long multi-line `Rscript -e` from Git Bash crashed R
on the first PC; script files work):

```powershell
& "C:\Program Files\R\R-4.6.0\bin\Rscript.exe" src\stage1b_install_packages.R
```

This installs `surveillance` and `lightgbm` into `model_forecast/.rlib/` (git-ignored); first
PC: surveillance 1.27.0, lightgbm 4.7.0. Then:

```bash
.venv/Scripts/python model_forecast/src/stage1b_adjacency.py
```

It must report **141 pairs**, adding Merced–Tuolumne and San Joaquin–Santa Clara. Log a
`DEVIATIONS.md` entry "second PC set up" with R, package and CPU details.

### Step 5. Re-time and re-project

Run the timed fits (time and convergence only, as D6):

```powershell
& "C:\Program Files\R\R-4.6.0\bin\Rscript.exe" src\stage1b_timed_fit_hhh4.R
& "C:\Program Files\R\R-4.6.0\bin\Rscript.exe" src\stage1b_timed_fit_lgb.R
$env:LGB_WEATHER='0'; & "C:\Program Files\R\R-4.6.0\bin\Rscript.exe" src\stage1b_timed_fit_lgb.R
& "C:\Program Files\R\R-4.6.0\bin\Rscript.exe" src\stage1_timed_fit_gam.R
```

(`stage1_timed_fit_gam.R` reads the old strict adjacency and lacks `std`; it is only for
timing. It writes to `outputs/stage1/`, so move its output to `outputs/stage1b/` afterwards to
keep the Stage 1 record unchanged.)

First-PC times: G+W 10–16 s; H 6 s; H+W 10 s; one 2,000-path hhh4 simulation 0.3 s;
**LightGBM 64–65 s per full procedure, with or without weather** (set by the 5 × 2,000 inner-CV
rounds). Try LightGBM with `NTHREAD` 4 and 8 in `stage1b_timed_fit_lgb.R`: with 25,000 rows,
fewer threads may be faster. **Fix the Stage 2 thread count before any Stage 2 fit:**
deterministic mode reproduces results only for the same thread count.

Projection (STAGE1_PROPOSAL.md §8.2), per window, both windows (22–51 has about 30% more rows):

| Work | Count per window |
|---|---|
| S | 36 fits (20 LOSO + 15 forward + 1 final) |
| G, G+W, L, L+W, H+W | 108 fits each (36 × 3 horizons) |
| H | 36 fits + simulations (35 seasons × 23–30 weeks × h = 2, 4) |
| Draws, scores, bootstrap, checks | about 45 min |

Log the times and the projection in `DEVIATIONS.md`. **Under 12 hours: go on. Over: stop and
ask** (options already discussed: run anyway, since fits are resumable; stop LightGBM's inner
search after 200 rounds without improvement; or score LightGBM on weeks 22–44 only).

### Step 6. Freeze the plan (plan author approves)

Copy `ANALYSIS_PLAN.md` to `ANALYSIS_PLAN_frozen_<date>.md`, save its SHA-256 next to it
(as `model_prediction/` did), and mark the status frozen in `ANALYSIS_PLAN.md`, `README.md`
and `STAGE1_PROPOSAL.md`. After this, every change is a numbered deviation.

### Step 7. Write the Stage 2 code

**Parts 1 and 2 done 2026-12-06; the actual layout is in A5.** Proposed layout (as first
written):

| Script | Does |
|---|---|
| `src/stage2_common.R` | extends `stage1b_common.R`: window (22–44 / 22–51) and horizon arguments; fold lists (LOSO, forward, final); NB log score, exact CRPS and PIT (reuse `model_prediction/src/stage2_common.R`); writing one forecast file per model × horizon × window × fold; skip if it exists |
| `src/stage2_mechanics_test.R` | simulated data with known own-lag, neighbour and season effects: G, L and H must recover the direction of each, the inputs must never see weeks after t − h, and held-out seasons must not enter training rows. **If it fails, stop before any real fit** |
| `src/stage2_fit_gam.R` | S, G, G+W |
| `src/stage2_fit_lgb.R` | L, L+W (inner CV, θ, refit) |
| `src/stage2_fit_hhh4.R` | H (simulation for h = 2, 4), H+W (per horizon); checks C8, C9 |
| `src/stage2_ensembles.R` | E and E3 from the saved member forecasts |
| `src/stage2_summarize.py` | scores, bootstrap, R1–R5, C3–C7, tables and `outputs/stage2/REPORT.md` |
| `run_all` | add `STAGES="2"` |

Forecast files (e.g. `outputs/stage2/folds/w22_44/G_h4_loso_2014.csv.gz`) hold, per
county-week: county, season, week, observed count, forecast mean, θ (or the H mixture's log
score, CRPS and PIT values directly), plus a separate statewide-draws file. Save no 2026
values.

### Step 8. Run Stage 2

`STAGES=2 bash model_forecast/run_all`, fits one at a time. Then the summary and
`outputs/stage2/REPORT.md`: answers to questions 1–4 under R1–R5, both schemes, both windows,
checks C1–C9, run times, and a plain-language summary at the top. **Stop for the plan
author's review.**

### Step 9. Stage 3 (after approval)

The R4 model and S: one fit on 2006–2025, forecasts of 2026 weeks 22–35 at h = 1, 2, 4 (h = 4
primary), scored against the 20 held-out seasons' gains; figures; final report stating that
2026 is not blind.

### Step 10. Bring results back

Commit `model_forecast/` (code, outputs, `DEVIATIONS.md`, reports) on a branch and push. Never
commit `data/` or `.rlib/`.

---

## Part D. Easy mistakes

- Reading 2026 case values before Stage 3.
- Using `outputs/stage1/adjacency.csv` (strict) instead of `outputs/stage1b/adjacency.csv`.
- Writing hhh4 formulas with `1 + ri(...)`: `ri()` already holds the intercept; use `-1`.
- Mixing ensemble distributions: the decision is **averaging the means** (Q13).
- Giving `std` to H, or forgetting it in G and L.
- Sharing one lag matrix between weather `te()` terms (the bug `model_prediction` fixed in D21).
- Tuning anything on the held-out season, including LightGBM's round count and θ.
- Scoring weeks 22–51 with models fitted on weeks 22–44.
- Changing a rule, model or input after seeing results without a logged deviation and the plan
  author's approval.
