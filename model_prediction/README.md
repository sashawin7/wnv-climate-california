# model_prediction

This folder holds the prediction study for the ClimateWNV project. The question is whether
weather (temperature, humidity and precipitation over the previous 0–16 weeks) helps
predict weekly West Nile virus cases in California counties beyond what the county and time
of year already predict. Each of the 20 seasons from 2006 to 2025 is predicted by models
fitted to the other 19, and 2026 is used once as a final test.

**Short answer:** No. No weather model was reliably better than the season-only model, and
none of the plan's pre-set decision rules (R1–R3) was passed.

## Where to start

| File | What it is |
|---|---|
| `outputs/stage3_v2/REPORT.md` | **The current results.** Start with its "Morning summary". |
| `outputs/figures_v2/` | **The current figures**, with captions and takeaways in `CAPTIONS.md`. |
| `ANALYSIS_PLAN.md` | The analysis plan, frozen before any model was fitted (see below). |
| `DEVIATIONS.md` | Every departure from the plan, numbered D1–D21, with the reason for each. |
| `STAGE1_PROPOSAL.md` | The Stage 1 data review and the proposed model details. |

## Which results are current

The current results are in **`outputs/stage3_v2/`**, **`outputs/stage2_v2/`**,
**`outputs/folds_v2/`** and **`outputs/figures_v2/`**. They come from the corrected run
described in DEVIATIONS.md D21. In that run, each weather term has its own copy of the lag
matrix. The model on paper is unchanged.

The original **`outputs/stage2/`**, **`outputs/stage3/`** and **`outputs/figures/`** (and the
weather-model files in `outputs/folds/`) are **superseded by D21**. Models with three or more
weather terms shared one lag matrix, which affected their fits (D20). These outputs are kept
unchanged as a record. `outputs/stage3_v2/comparison_original_vs_corrected.md` puts the two
runs side by side.

Some files did not change and are still in use:
- `outputs/stage1/`, the data review.
- The season-only model's folds in `outputs/folds/` (S, S1_S, S2_S). That model has no
  weather term, so it was not refitted.
- Figure 1, which uses no model. `figures_v2/` has an identical copy.

## How to rebuild everything

From the project root:

```bash
bash model_prediction/run_all                 # all stages: 1, 2, 3 and the corrected run v2
STAGES=v2 bash model_prediction/run_all       # the corrected run only
```

- **Inputs** (read only): `data/processed/ca_wnv_weather_weekly.csv` and files in `data/raw/`.
- **Software:** R 4.6.0 with mgcv 1.9.4, and Python from the project's `.venv`. The exact
  versions used are recorded in `outputs/environment/`.
- **Fitting is resumable.** Finished model × season files are skipped, so after an
  interruption, run the same command again. To refit from scratch, empty the fold folders
  first.
- **Built-in checks:**
  - The corrected run starts with a software check on simulated data
    (`src/v2_lag_check.R`). If that check fails, `run_all` stops before fitting.
  - Other stop points and options (`SKIP_TIMED_FIT`, `S2_APPROVED`, `S7_APPROVED`) are
    explained at the top of `run_all`.
- **Run time:** the corrected run's 182 fits took about 71 minutes using 12 threads.
- **Temporary files:** tool caches go in `.cache/`, never in system temp folders.

## Checking the files

- **Plan:** `ANALYSIS_PLAN_frozen_2026-11-13.md` is the frozen copy of the plan, and
  `ANALYSIS_PLAN_frozen_2026-11-13.sha256` holds its SHA-256 hash.
- **Each stage:** each stage folder has a `MANIFEST.txt` listing the files that stage wrote.
- **Whole folder:** `outputs/FINAL_MANIFEST.txt` lists every file in this folder (except
  `.cache/`) with its size, timestamp and SHA-256.
