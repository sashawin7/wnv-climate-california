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
