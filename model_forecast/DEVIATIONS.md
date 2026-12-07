# Deviations log (model_forecast)

Every change to `ANALYSIS_PLAN.md` (once frozen) or to the approved `STAGE1_PROPOSAL.md` is
logged here, with what changed, when, why, who approved it, and whether any results had been
seen ("results seen" / "no results seen"). The plan is still a **draft**; entries before the
freeze record Stage 1 actions that the plan allows only by explicit instruction.

---

## D1. Stage 1 timed test fit, GAM family

- **Date:** 2026-11-28 (Stage 1). **No results seen** (no predictions or scores exist).
- **Allowed by:** the plan author's Stage 1 instructions ("one timed test fit per model family
  is allowed, on training seasons only; record only the time and convergence").
- **What:** one fit of G+W at h = 1 (the slowest proposed GAM) on 2007–2025, weeks 22–44,
  `src/stage1_timed_fit_gam.R`. Only the elapsed time, the convergence flag, the data size and
  the software versions were saved (`outputs/stage1/timed_fit_gam.txt`). The fit object was
  deleted; no prediction, score, coefficient or summary was computed.
- **Outcome:** 16.0 s, converged, no warnings (25,346 rows, 12 threads).
- **Second run of the same fit (process slip, disclosed):** when `run_all` was run once to
  check that it rebuilds Stage 1, it re-ran this timed fit. Same model, same data, same
  script, again time and convergence only: **9.9 s, converged, no warnings**. That second
  run's record is the one now in `timed_fit_gam.txt`. Nothing else was produced. To prevent a
  repeat, `run_all` now skips the timed fit unless `RUN_TIMED_FIT=1` is set.

## D2. LightGBM and hhh4 timed fits not run in Stage 1

- **Date:** 2026-11-28 (Stage 1). **No results seen.**
- **Why:** `lightgbm` (R and Python) and `surveillance` (R) are not installed. The ground rules
  say to ask before installing, so nothing was installed and these two timed fits wait for the
  plan author's answer to STAGE1_PROPOSAL.md Q1 (Stage 1b).

## D3. No download for county adjacency

- **Date:** 2026-11-28 (Stage 1). **No results seen.**
- Adjacency was built from the county boundary file already on disk,
  `data/raw/ca_counties.gpkg` (Census 2023 cartographic boundaries, SHA-256 in
  `outputs/stage1/provenance.json`), read only. Nothing was downloaded.

## D4. Stage 1b: approved packages installed

- **Date:** 2026-12-05 (Stage 1b). **No results seen.**
- **Approved by:** the plan author (STAGE1_PROPOSAL.md Q1, decisions table).
- **What:** `src/stage1b_install_packages.R` installed CRAN binaries of `surveillance` 1.27.0
  and `lightgbm` 4.7.0, with their dependencies (deldir, polyclip, polyCub, sp,
  spatstat.data, spatstat.geom, spatstat.univar, spatstat.utils), into `model_forecast/.rlib/`.
  Nothing outside `model_forecast/` changed. Log: `outputs/environment/stage1b_install_log.txt`.
- **Note:** the binaries were built under R 4.6.2; this machine runs R 4.6.0. Both packages
  load, with a "built under R version 4.6.2" warning only. `.rlib/` is git-ignored.

## D5. Stage 1b: adjacency rebuilt with the 100 m tolerance

- **Date:** 2026-12-05 (Stage 1b). **No results seen** (no case data read).
- **Approved by:** the plan author (STAGE1_PROPOSAL.md Q3: 100 m tolerance).
- **What:** `src/stage1b_adjacency.py` reads only `data/raw/ca_counties.gpkg` and writes
  `outputs/stage1b/adjacency.csv` and `adjacency_log.txt`. 141 pairs (282 rows): the 139
  strict pairs plus Merced–Tuolumne and San Joaquin–Santa Clara, none removed. 2–8
  neighbours per county (median 5), connected. **All later stages use
  `outputs/stage1b/adjacency.csv`.** The strict file `outputs/stage1/adjacency.csv` is kept
  unchanged as the Stage 1 record.

## D6. Stage 1b: timed fits for LightGBM and hhh4

- **Date:** 2026-12-05 (Stage 1b). **No results seen.**
- **Approved by:** the plan author ("go ahead" to the Stage 1b timed fits).
- **What:** `src/stage1b_timed_fit_lgb.R` and `src/stage1b_timed_fit_hhh4.R` (shared data
  preparation in `src/stage1b_common.R`). Each fitted on training seasons 2007–2025 only and
  saved only times and convergence (`outputs/stage1b/timed_fit_lgb.txt`,
  `timed_fit_hhh4.txt`). No forecast of a held-out season, no score, no coefficient, no chosen
  round count or θ was saved or printed.
  - **L+W at h = 1** (slowest L, 54 inputs): full procedure, 5-fold inner CV ≤ 2,000 rounds +
    θ + final refit: **65 s** (61.2 + 4.1), completed, no warnings.
  - **H: 5.8 s; H+W (h = 1): 10.0 s**; both converged, no warnings.
  - **H simulation:** one 2,000-path, 3-week, 58-county simulation (what one h = 4 forecast
    needs) took **0.3 s**. It started inside a training season (2010 week 30) only to measure
    time; the simulated counts were discarded unread. *Disclosure:* timing the simulation goes
    slightly beyond "fit time and convergence", and is recorded here for that reason.
- **Specification details settled while writing the code (no results seen):**
  - hhh4's `ri()` includes the overall intercept, so the formulas use `-1 + ri(...)` (the
    first run stopped with "only one intercept"; nothing was fitted).
  - Neighbour weights use `normalize = TRUE`, surveillance's documented setup (Q4: "the
    standard documented approach"). Each county's cases are shared equally among its
    neighbours; the draft proposal had described the reverse. STAGE1_PROPOSAL.md §3.6 updated.
  - hhh4's population offset is each county's share of the state population, by week.
  - **L at h = 1 without weather** (6 inputs), timed the same way with `LGB_WEATHER=0`
    (`outputs/stage1b/timed_fit_lgb_noweather.txt`): **64 s** (61.2 + 2.9), completed, no
    warnings. LightGBM's time is set by the 5 × 2,000 inner-CV rounds, not by the inputs.

## D7. Second PC set up (HANDOFF.md Part C, steps 1–4)

- **Date:** 2026-12-06 (Stage 1b, second PC). **No results seen** (no case data read beyond
  checksums; no fit run).
- **Approved by:** the plan author ("make all of the appropriate software updates and
  preparation as described in the handoff document", 2026-12-06).
- **Machine:** AMD Ryzen 5 3600XT, **6 cores / 12 logical processors** (the first PC reported
  14), 16 GB RAM, Windows 11 (build 26200).
- **R:** **4.6.2** (2026-10-29), installed per user at
  `%LOCALAPPDATA%\Programs\R\R-4.6.2` (the first PC ran 4.6.0; the handoff allows any 4.6.x).
  An older R 4.5.2 in `C:\Program Files\R` is left in place and not used. Main library: `mgcv`
  1.9-4 and `data.table` 1.18.6.1, the same as the first PC; `nlme` 3.1-171 (first PC 3.1-169)
  and `Matrix` 1.7-6 (1.7-5) ship with R and are slightly newer.
- **`model_forecast/.rlib/`:** `src/stage1b_install_packages.R`, unchanged, installed
  `surveillance` 1.27.0 and `lightgbm` 4.7.0, the same versions as D4, with the same
  dependencies plus `jsonlite` and `R6` (presumably already in the first PC's main library).
  Log: `outputs/environment/stage1b_install_log_pc2.txt`.
- **Python:** 3.13.17 (first PC 3.13.3); project `.venv` rebuilt from `requirements.txt`, so
  some package versions differ from the first PC (e.g. pandas 3.1.2 vs 3.0.6). Python is used
  only for data review, adjacency, summaries and figures, not for fitting.
- **Environment records:** `outputs/environment/R_sessionInfo_pc2.txt` (new script
  `src/stage1b_session_info.R`, which loads the packages with `.rlib` first),
  `python_packages_pc2.txt`, `python_version_pc2.txt`. The first PC's files are kept unchanged.
- **Data:** not copied by hand. The branch `forecast-stage1b` now carries `data/` (commit
  4024699, made after HANDOFF.md was written, which said `data/` is not in git). Checked
  against HANDOFF.md step 3: `data/processed/ca_wnv_weather_weekly.csv` SHA-256
  `a7ebb9a0…82971e` and `data/raw/ca_counties.gpkg` `09405473…72d7cbe`, **both match**. The
  pipeline in `src/` was not run.
- **Adjacency:** `src/stage1b_adjacency.py` re-run: **141 pairs**, adding Merced–Tuolumne and
  San Joaquin–Santa Clara, 2–8 neighbours, connected. The rewritten `outputs/stage1b/adjacency.csv`
  and `adjacency_log.txt` are byte-for-byte unchanged from D5.

## D8. Second PC: timed fits, LightGBM thread trials, Stage 2 projection (HANDOFF.md step 5)

- **Date:** 2026-12-06 (Stage 1b, second PC). **No results seen.** Same scripts and rules as
  D1/D6: training seasons 2007–2025 only, weeks 22–44; only times and convergence recorded.
- **Approved by:** the plan author (HANDOFF.md step 5, via the instruction in D7).
- **Code change (no effect on any model):** `src/stage1b_timed_fit_lgb.R` now reads its
  thread count from the environment variable `LGB_NTHREAD` (default 12, as before), so the
  thread trials the handoff asks for can run without editing the script.
- **Where the records are:** each run's file was renamed to `*_pc2*.txt` in
  `outputs/stage1b/`, and the first PC's files (`outputs/stage1/timed_fit_gam.txt`,
  `outputs/stage1b/timed_fit_*.txt`) were restored unchanged from git.
- **Times on this PC** (all completed or converged, no warnings):

  | Fit | Second PC | First PC |
  |---|---|---|
  | G+W, h = 1 (`timed_fit_gam_pc2.txt`; strict adjacency, no `std`, timing only) | 9.9 s | 9.9–16.0 s |
  | H | 7.4 s | 5.8 s |
  | H+W, h = 1 | 14.3 s | 10.0 s |
  | hhh4 simulation, 2,000 paths × 3 weeks | 0.6 s | 0.3 s |
  | L+W, h = 1, full procedure, 12 / 8 / 6 / 4 / 3 / 2 threads | 89.4 / 72.8 / 65.4 / 53.4 / 51.8 / 53.7 s | 65 s (12 threads) |
  | L (no weather), h = 1, 4 threads | 39.4 s | 64 s (12 threads) |

- **LightGBM threads:** with about 25,000 rows, more threads are slower; 2–4 threads tie.
  **Proposed for Stage 2: 4 threads** (fastest tie with the most headroom for the larger
  weeks 22–51 window). Deterministic mode reproduces results only at a fixed thread count, so
  this must be fixed before any Stage 2 fit (plan author to confirm).
- **Projection** (STAGE1_PROPOSAL.md §8.2 counts; every GAM at the G+W time, which is
  conservative; weeks 22–51 fits × 1.3 for its extra rows; hhh4 simulations for h = 2 and 4,
  35 test seasons × 23 or 30 weeks, for H and for H+W; draws, scores and checks 45 min per
  window): **weeks 22–44 about 5.3 h, weeks 22–51 about 6.6 h, total about 11.9 h**, of which
  LightGBM is about 54%. This is just under the 12-hour stop rule (Q15) and well within the
  estimate's uncertainty, so it is reported to the plan author before Stage 2.
- **Plan author's decisions (2026-12-06, "sounds good, let's proceed", no results seen):**
  LightGBM uses **4 threads** for every L and L+W fit in Stages 2 and 3; Stage 2 goes ahead
  under the 12-hour rule; fits still run **one at a time** (running several LightGBM fits side
  by side was offered and not taken up).

## D9. Plan frozen

- **Date:** 2026-12-06, after D8 and **before any Stage 2 code or fit. No results seen**: no
  predictions or scores exist.
- **Approved by:** the plan author (HANDOFF.md step 6; "let's proceed", 2026-12-06).
- **Text brought in line with decisions already made, just before the freeze** (none changes
  a model, input, score or rule):
  - `ANALYSIS_PLAN.md`: status set to frozen; §4 "no git" replaced by the plan author's
    2026-12-05 decision to move the work between PCs through git on a branch (HANDOFF.md
    B1); the Stage 1 row no longer says "this one".
  - `STAGE1_PROPOSAL.md`: status set to approved and frozen; four places that still
    described the ensembles as mixtures of distributions now say "average of the means"
    (Q13: §1 table, §5.1, §5.3); §4.1 now names `outputs/stage1b/adjacency.csv` as the
    100 m file (D5); the LightGBM thread setting is 4 and §8 states the D8 projection.
  - `README.md` and `HANDOFF.md` status lines updated.
- **Frozen copy:** `ANALYSIS_PLAN_frozen_2026-12-06.md`, identical to `ANALYSIS_PLAN.md`,
  SHA-256 `deae77ce2fe74f0729626d7d7ecf1815a7d816c281199570a55c926f1cbc1446`
  (`ANALYSIS_PLAN_frozen_2026-12-06.sha256`; check with `sha256sum -c` from
  `model_forecast/`).
- **Line endings:** the hash is of the file with LF line endings, as `model_prediction`'s
  frozen plan was hashed. This PC's git converts text files to CRLF on checkout, which would
  change the bytes, so `model_forecast/.gitattributes` marks the frozen copy and its hash file
  `-text` (never converted).

## D10. Stage 2 code and mechanics test (implementation details)

- **Date:** 2026-12-06. **No results seen**: only simulated cases were used (the real case
  column is dropped on reading in the test); no real fit, forecast or score exists.
- **Code layout:** each model family's fitting and forecasting is in one function file
  (`src/stage2_gam.R`, `stage2_lgb.R`, `stage2_hhh4.R`, sharing `stage2_common.R`). The
  mechanics test and the Stage 2 run call the same functions. One set of resumable files per
  window × model × horizon × scheme × season in `outputs/stage2/folds/` (rows, statewide
  draws, fit record; S is written with h = 0). Each file is written under a temporary name and
  renamed, and the fit record is written last, so a restart never takes a half-written fold as
  done.
- **LightGBM starting values (fix to the Stage 1b timing script, which was time-only):** in
  the inner cross-validation the validation seasons' starting value used *their own* case
  rate. Stage 2 uses the rate of the seasons the booster is trained on, everywhere. The test
  checks that changing the held-out season leaves rounds, θ and predictions identical.
- **hhh4 reproducibility:** `ri()` draws the random effects' starting values with `rnorm()`,
  so two fits on identical data differed by up to 8e-10. The seed (20261128) is now set just
  before every `hhh4()` call; fits are reproducible, which E3 needs (below).
- **H+W lag basis:** `splines::ns(h:16, df = 3)` without an intercept is 0 at lag h in every
  column, which would force the weather effect at the most recent allowed lag to zero (the
  Stage 1b timing script had this; it was time-only). The basis now includes the intercept
  (`intercept = TRUE`, the usual distributed-lag choice, as in the dlnm package): still 3
  coefficients per variable, 9 in total, as planned (§3.7). Found by the mechanics test.
- **hhh4 forecasts (§4.2):** county-week scores use 2,000 paths with the fitted parameters
  and the exact NB mixture; statewide draws use 2,000 further paths, each with its own
  parameter draw from N(coefficients, covariance) (`mgcv::rmvn`), as §5.3 asks. C1 for H uses
  `fit$cov` (the inverse Fisher information: finite, positive eigenvalues). C8 records the
  spectral radius at the test season's observed statewide peak week and over all test weeks,
  and the largest simulated count; above 400 the fold is recorded as failed (C8) and the run
  carries on, so the summary stops before any result, as for C1.
- **Files for the ensembles:** G stores a small recipe (prediction matrix, coefficients,
  covariance, offsets, seed) from which its 2,000 county-mean draws are regenerated exactly;
  H stores its coefficients and seed, and the ensemble script refits H (reproducible, above)
  and regenerates its parameter-draw paths, instead of storing about 20 MB per fold. L's means
  are in its rows file (no parameter uncertainty, Q14).
- **CRPS bug caught before use:** the new score function passed the whole θ vector inside the
  per-row CRPS sum (the `model_prediction` version is only ever given one θ, so its results
  are unaffected). Fixed; the test checks CRPS against an independent formula.
- **Exact mixture scores** are computed with the NB recurrence for all rows and paths at once
  (same exact result, checked against a direct calculation; about 10× faster).
- `.gz` files are read through base R's `gzfile` (data.table needs R.utils for that, which is
  not installed). `model_forecast/.cache/` is git-ignored.
- **Mechanics test** (`src/stage2_mechanics_test.R`, report `outputs/stage2/mechanics_test.txt`):
  81 checks, all pass (information rule for every input and horizon, held-out isolation for G,
  L, H and H+W, hhh4 forecasts ignore weeks after t − h, scores, effect recovery, one fold of
  every model and of E and E3 end to end).
- **Run scripts and ensembles (Step 7 part 2):** `src/stage2_run_gam.R`, `stage2_run_lgb.R`,
  `stage2_run_hhh4.R`, `stage2_run_ensembles.R` (each resumable, windows as arguments) and
  `stage2_ensemble.R`. Before each ensemble fold, G's and H's draw-k county means are
  regenerated from their recipes and their statewide draws must match the members' stored
  draws exactly, or the run stops.
- **Plan author's decision on run time (2026-12-06, no results seen):** "it is okay if they
  take longer than 12 hours." The Q15 stop rule no longer stops Stage 2 on run time: the run
  goes ahead even if the updated projection (H+W was slower on simulated data than in the
  Stage 1b timing) exceeds 12 hours. Real timings are still logged. The fits are launched
  only when the plan author says so.

## D11. Project moved out of OneDrive

- **Date:** 2026-12-06, after D10. **No results seen.**
- **Plan author's request:** "I don't need this on OneDrive, I want to keep it local."
- The whole project folder was copied with robocopy from
  `C:\Users\sasha\OneDrive\Documents\projects\ClimateWNV_PC` to
  `C:\Users\sasha\projects\ClimateWNV_PC` (33,612 files, 0 failed). The copy was checked: git
  branch and last commit intact, the data's SHA-256 matches HANDOFF (`a7ebb9a0…`), the frozen
  plan's hash verifies, the `.venv` Python and the `.rlib` R packages load from the new path.
- Nothing in the code, data or methods changed. The old OneDrive copy is no longer the working
  copy; the plan author deletes it.

## D12. Stage 2 launched unattended (run procedure only)

- **Date:** 2026-12-06, 14:18 EST. **No results seen** (launched before any real fold existed).
- **Plan author's request:** to launch and leave the PC without having to watch it ("launch",
  2026-12-06).
- **Before launch:** the plan author set the PC to never sleep or turn the screen off,
  restarted it, which installed a pending Windows update (Windows 11 build 26200 → 26300; R,
  packages, Python and data unchanged), and paused Windows Update until 2026-12-08.
- **New file `src/stage2_launch.ps1`** runs the four run scripts one after another, as HANDOFF
  A5, with two changes to the procedure (none to a model, input, score or rule):
  - GAM, LightGBM and hhh4 each run whatever happened to the one before. HANDOFF A5 joined them
    with `&&`, so one unexpected R error would have skipped every later script. The ensembles
    still run last and stop by themselves if a member fold is missing. Recorded C1/C8 failures
    were already non-fatal and are unchanged.
  - It asks Windows to stay awake while it runs (`SetThreadExecutionState`, released when it
    ends), and each script's console output, including any R error, is kept in
    `outputs/stage2/console_<name>.txt`. Start and exit codes are added to `run_log.txt`.
- **Started detached** through Windows' process service (`Win32_Process.Create`), so it does not
  depend on the editor. If it is interrupted, starting the launcher again resumes from the
  finished folds.
- **First launch stopped after 4 folds (14:19:30).** The launcher, cmd and R all received a
  Ctrl+C at the moment a short watcher process in the editor session ended; the most likely
  cause is that session's clean-up, though this is not certain. The 4 finished folds (S 2006,
  G h=1 2006, G+W h=1 2006, S 2007, weeks 22-44, leave-one-season-out) were complete and are
  kept; no half-written file was left. **Relaunched at 14:42** with a hardened launcher:
  each R script runs in its own hidden console, the launcher ignores Ctrl+C, and a script that
  exits with an error is started again (resuming) until it exits cleanly or 3 attempts in a row
  add no fold. No model, input or result is affected: every fold is computed the same way
  whichever launch runs it.

## D13. Stage 2 summary script and run_all STAGES="2" (implementation details)

- **Date:** 2026-12-06, written while the real fits ran (D12). **No results seen**: the script
  was tested only on invented fold files in a temporary folder outside the project (made-up
  counties and counts, never the real data); it has not been run on a real fold.
- **What:** `src/stage2_summarize.py` (Step 7 part 3), `src/stage2_c3_hhh4.R`, `STAGES="2"`
  in `run_all`, and a `stage2` file list in `src/write_manifest.py`. No file that the running
  fits load was edited.
- **Details fixed now, before any result** (STAGE1_PROPOSAL.md §5-§7 left them open):
  - **Stops before any score** if any `*_FAILED.txt` exists or any of the 1,750 folds is
    missing; writes a short `REPORT.md` saying why.
  - **Bootstrap:** one matrix of 10,000 season resamples per testing scheme
    (`numpy.random.default_rng(20261128).integers`, 20 seasons leave-one-season-out, 15 forward),
    used for every comparison in that scheme, including R4's ties and R5's correlation
    interval. Two-sided percentile intervals; seasons won and a paired t-test alongside.
  - **R2** is read both ways: "X beats Y" if X − Y passes, "Y beats X" if its interval lies
    below 0. **R4** "tied" = the 99.17% interval for (model − best) contains 0.
  - **R5:** season totals are the sums over the window's weeks of the forecast means. Statewide
    coverage uses the 5/25/75/95% quantiles of the 2,000 statewide draws (numpy linear
    interpolation, as `model_prediction`), inclusive, pooled over all season-weeks; county-week
    coverage uses the stored discrete quantiles. A bootstrap resample whose totals are all
    identical (correlation undefined) is dropped and counted.
  - **Peak-week error** per season (first week of the maximum), then averaged. **Statewide MAE**
    per season, then averaged.
  - **C3:** main models at h = 4, pooled over each scheme's held-out folds; both of
    `model_prediction`'s rules (zeros off by > 2 percentage points; the D8 rootogram rule) are
    reported as flags (C3 is report-only here). H's expected counts at h = 4 come from the exact
    path mixture, which the fold files do not store: `src/stage2_c3_hhh4.R` refits H in each
    fold, regenerates the identical paths and checks that they reproduce the stored log scores
    exactly before using them.
  - **C5:** the top 11 counties by on-season cases (weeks 22-44, 2006-2025); randomized
    quantile residuals (seed 20261128); lags 1-4 within county-season, pooled Pearson
    correlation; the lag-h value > 0.2 is flagged.
  - **C7:** Spearman ρ of observed ÷ forecast season totals against year, each model at h = 4
    and S.
  - **S reproducibility (§3.2):** S's leave-one-season-out forecasts, weeks 22-44, are compared
    with `model_prediction`'s saved S folds (largest relative difference in a forecast mean).
- **`run_all`:** `STAGES="2"` runs the four fit scripts (each whatever happened to the one
  before, as D12), the ensembles, C3 for H, the summary and the manifest. New `ENV_TAG`
  (second PC: `ENV_TAG=_pc2`) so a PC's environment records never overwrite another's; the
  Rscript fallback now finds the per-user R 4.6.2.

## D14. hhh4 C8 failures: switch to the pre-registered direct h-week fallback (unattended)

- **Date:** 2026-12-07, about 01:50 EST. **No results seen:** no score of any model was read;
  only the hhh4 run log's C8 lines (largest simulated count, ρ) and fit records were looked at.
- **What happened:**
  - The first hhh4 run (D12) finished at 00:49 on 2026-12-07 with 175 of 420 H/H+W fold-horizons
    failing C8 (a simulated county-week above 400): 132 of 140 at h = 4, 41 of 140 at h = 2, and
    2 H+W folds at h = 1 (weeks 22-44, forward 2011 and 2012).
  - The PC was then shut down by accident (about 00:49, between the hhh4 step and the
    ensembles). No fold file was damaged (writes are atomic; recent `.gz` files tested), and the
    ensembles had not started.
- **Plan:** STAGE1_PROPOSAL.md §7 C8: "If paths explode, stop and ask. The proposed fallback is
  direct h-week hhh4 (§4.2)."
- **Plan author's decision (asked, 2026-12-07 ~01:45):** to run a diagnostic and then retrain
  without further input, overnight, as soon as possible. The fallback named in the plan is
  applied as written; nothing else about hhh4 is changed.
- **Change (fixed now, before any rerun):**
  - **H and H+W at h = 2 and 4, every fold** (not only the failed ones, so each model × horizon
    uses one method for all seasons) are **direct h-week hhh4 models**: the same formulas
    (§3.6, §3.7), but the own-county and neighbour terms use the counts at lag h (`ar$lag` =
    `ne$lag` = h in `hhh4()`), so y[t − h] predicts week t. The forecast is one exact NB given
    the observed counts at t − h, scored like G and L; nothing between t − h and t is
    simulated. H is now fitted once per horizon (lag h). h = 1 is unchanged (lag 1, same model).
  - Statewide draws: one parameter draw per path from N(coef, vcov), then one NB draw at week t.
    E3 regenerates these exactly from a refit with the same lag (checked against the stored draws).
  - **C8 is unchanged and still applies** to every simulated count (now only the week-t draws):
    a fold above 400 is recorded as failed. C9 does not apply to direct fits (no Monte Carlo in
    the scores; recorded as NA). C8's ρ is still recorded, but for a lag-h fit it is an h-week
    multiplier, so it is not comparable with the lag-1 values. **C3 for H** at h = 4 is now
    computed from the stored NB like G and L; `src/stage2_c3_hhh4.R` is not needed and
    `run_all` no longer calls it.
  - Each fit checks that our mean formula with y[t − h] reproduces hhh4's `fitted()` values;
    otherwise the run stops (code error).
  - The 2 h = 1 H+W failures are **not** changed (the direct fallback is the same model at
    h = 1). They stay failed. That stops the summary until the plan author decides.
- **Files:** the first run's H/H+W h = 2, 4 fold files (107 finished, 173 failed) were moved,
  unchanged, to `outputs/stage2/folds_archive_paths/`. Code: `src/stage2_hhh4.R` (direct
  option, `HHH4_DIRECT_H = c(2, 4)`), `src/stage2_ensemble.R` (refit with the stored lag),
  `src/stage2_summarize.py` (C3 for H from the stored NB when present), `run_all`.
- **Tested before launch** in a scratch folder outside the project, on one real fold (weeks
  22-44, 2006 held out, h = 4; no score read): the formula check passed; changing cases after
  t − h left the forecast unchanged and changing week t − h moved it (no leak); H, H+W, E and E3
  wrote complete files, and E3's regeneration of H's draws matched exactly.
- **Diagnostic** (`src/stage2_diag_c8.R`, report only, `outputs/stage2/c8_diagnostic.csv`):
  for each of the 175 failed simulated-path folds, it refits the fold as in the first run and
  records whether the score paths (fitted parameters) or only the statewide parameter-draw paths
  went above 400. It runs last so that it does not delay the rerun.
- **Run** (`src/stage2_launch_d14.ps1`, same procedure as D12): hhh4 (only the h = 2, 4 folds
  are missing, so only they run), ensembles, summary (stops if any fold failed), diagnostic.

## D15. hhh4 statewide draws from the fitted parameters; C8 above 400 flagged, not failed

- **Date:** 2026-12-07, about 09:00 EST. **No results seen:** only C8 lines and fit records were
  read; no score of any model.
- **What happened after D14:** the direct-fit rerun finished at 02:56 with 14 of 420 H/H+W
  fold-horizons still failing C8. All 14 came from the statewide-draw paths, which drew the
  parameters once per path from N(coef, vcov): the county-week forecasts involve no simulation
  for direct fits or h = 1. 12 of the 14 were forward folds tested on 2011-2017 (5-11 training
  seasons, so wide parameter uncertainty); 9 were H+W. Some draws gave counts in the millions,
  two too large to store (NA).
- The D14 launcher (like the D12 launcher at 00:49) stopped without trace the moment the hhh4
  step ended (02:56); no shutdown, sleep or crash was logged by Windows at either time. The
  ensembles, summary and diagnostic did not run.
- **Plan author's decision ("proceed", 2026-12-07, after the options were set out):**
  - **Statewide draws for H and H+W use the fitted parameters** in every path (no parameter
    draws), as L already does (Q14); each path still has its own NB counts. This changes
    STAGE1_PROPOSAL.md §4.2 step 4 / §5.3 for hhh4 only. E3 regenerates H's draws the same
    way (checked against the stored draws, as before).
  - **C8:** a simulated county-week above 400 is now **flagged and reported** (`c8_flag` in the
    fit record, the C8 table and a log line), not a failure; the fold is scored as it is. A
    count too large to store still fails the fold (the run cannot use it).
  - **Every** H and H+W fold-horizon is rerun (all 420), so each model uses one method for all
    seasons. The D14 files (406 finished, 14 failed) were moved unchanged to
    `outputs/stage2/folds_archive_direct/`.
  - The earlier parameter-draw version is kept in the code only for the C8 diagnostic
    (`redraw = TRUE`), which now looks for the 2 h = 1 failures in `folds_archive_direct/`.
- **Tested before the rerun** in a scratch folder outside the project (no score read):
  H weeks 22-44 forward 2015 h = 1, 2; H+W h = 2 forward 2015 (the worst D14 failure,
  ρ_max 44,751) and H+W h = 1 forward 2012 (a count of 82 million under parameter draws). All
  wrote complete files; largest simulated counts 114, 133, 99 and 76 (no flag); E and E3 h = 2
  forward 2015 ran and E3's regeneration of H matched exactly.
- **Run procedure:** `src/stage2_finish_d15.cmd`, a plain cmd chain (hhh4, ensembles, summary,
  diagnostic; each whatever happened to the one before, start and exit lines in `run_log.txt`),
  started detached and hidden through Windows' process service. The PowerShell launcher is not
  used. The PC's own power settings keep it awake.

## D16. County-level scoring (descriptive, added after Stage 2 results)

- **Date:** 2026-12-07. **Results seen:** the Stage 2 report (statewide and pooled results) had
  been read. **No county-level score had been computed or seen** when this specification was
  fixed. The county selection uses observed case counts only.
- **Plan author's request:** county-based scoring, to show where the forecasts work. **It is
  descriptive only:** it changes no model, rule or decision. R4's choice (L) stands whatever
  it shows, and no pass/fail labels are given.
- **Counties (plan author's choice, 2026-12-07):** every county with at least one case (weeks
  22-44) in **at least 15 of the 20 seasons 2006-2025**, which is 18 counties: Los Angeles,
  Orange, Kern, Stanislaus, Riverside, Fresno, Butte, San Bernardino, Sacramento, Tulare, San
  Joaquin, Yolo, Merced, Contra Costa, Madera, Glenn, Placer, Kings. The other 40 counties are
  scored together as one pooled group.
  - Why: each county's uncertainty interval resamples seasons, and seasons without cases carry
    almost no information, so a county needs cases in most seasons. 15 of 20 (three
    quarters) also marks counties where WNV recurs nearly every year. The cut is a judgement
    call; the data show no natural break. (The earlier "top 11 counties" list came from the
    exploratory pilot, as a cut near 80% of cases, and has no statistical basis.)
- **Forecasts:** the existing fold files only (nothing refitted). Weeks 22-44; leave one season
  out (main) and forward in time (check); models S, G, L, E, H; horizons 1, 2, 4 (h = 4 main).
- **Measures** for each county (and the pooled group) × model × horizon:
  1. **Log score gain over S:** per season, the mean log score over the county's county-weeks,
     model minus S; the mean over seasons; a 95% percentile season bootstrap (the same 10,000
     resamples as the summary, seed 20261128); seasons won (difference > 0).
  2. **Mean absolute error** of the forecast mean, in cases per county-week (and S's).
  3. **Detecting case weeks:** P(≥ 1 case) = 1 − P(0) from each county-week's NB forecast;
     its average in weeks with cases and in weeks without; and the Brier score for the event
     "≥ 1 case" (lower is better), with S's.
  4. **Season totals:** forecast total = sum of the forecast means over the season's weeks.
     Correlation across seasons of log(1 + total), and the median and largest factor off,
     exp|log(1 + actual) − log(1 + forecast)|. The summary's R5 uses log totals; 1 + is added
     because a county's season total can be 0.
  5. **County-week coverage** of the stored 50% and 90% ranges (inclusive).
- **Outputs:** `src/stage2_county.py`; tables in `outputs/stage2/county/`; one chart (log score
  gain over S at h = 4 with 95% intervals, L and E, counties in case-count order, not by
  result); a section in `outputs/stage2/report_straight.md`.
