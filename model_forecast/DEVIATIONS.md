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
