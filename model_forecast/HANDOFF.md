# Handoff: running model_forecast on the second PC

**Written 2026-12-05.** This file is the bridge between the PC where Stages 1 and 1b were done
and the second PC (16 GB RAM, faster CPU) where Stage 2 will run. A new Claude Code session on
the second PC does not see the earlier conversation: everything it needs is here, in
`README.md`, `ANALYSIS_PLAN.md`, `STAGE1_PROPOSAL.md` and `DEVIATIONS.md`. **Read those four
files before doing anything.**

## Where things stand

| Item | Status |
|---|---|
| Stage 1 (data review, GAM timed fit) | Done, D1–D3 |
| Plan author's answers to Q1–Q15 and the new decisions | Done, recorded at the end of `STAGE1_PROPOSAL.md` |
| Stage 1b: packages installed (D4), adjacency rebuilt with the 100 m rule (D5), LightGBM and hhh4 timed fits (D6) | Done on the first PC |
| **Plan frozen** | **No.** Waits for the run-time check on the second PC (step 5) |
| **Stage 2 code** | **Not written yet** |
| Predictions or scores of any kind | **None exist.** Nothing has been forecast for a held-out season |

**Why the move:** on the first PC Stage 2 projects to about 13–14 hours, over the plan's
12-hour stop rule (Q15). LightGBM is about two-thirds of that (65 s per training procedure,
216 per scoring window). The second PC's faster CPU may bring it under 12 hours.

**The GPU will not be used.** mgcv and hhh4 run on the CPU only, and CRAN's `lightgbm` is a
CPU build. A GPU build of LightGBM is not deterministic, which the plan requires
(STAGE1_PROPOSAL.md §3.4: deterministic mode, fixed seed).

## Steps on the second PC

### 1. Software

Install the same major versions as the first PC (recorded in `outputs/environment/`):

| Software | First PC | Notes |
|---|---|---|
| Git for Windows (includes Git Bash) | — | `run_all` is a bash script |
| R | 4.6.0 | Any 4.6.x is acceptable; record the version (step 4) |
| R packages in the main library | mgcv 1.9-4, data.table 1.18.6.1 | `install.packages(c("mgcv", "data.table"))` |
| Python | 3.13.3 | For the data review and manifests |
| Claude Code | — | Optional, to continue the work with Claude |

### 2. Code

```bash
git clone https://github.com/sashawin7/wnv-climate-california
cd wnv-climate-california
git checkout forecast-stage1b        # the branch with this handoff, until it is merged
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

### 3. Data: copy by hand, do not rebuild

`data/` is not in git. **Copy these two files from the first PC** (USB drive or cloud
storage) into the same folders, then check their SHA-256:

| File | SHA-256 |
|---|---|
| `data/processed/ca_wnv_weather_weekly.csv` (67 MB) | `a7ebb9a0e0b4982356761941513759d2163814949dd69881b2c375d3ce82971e` |
| `data/raw/ca_counties.gpkg` (0.8 MB) | `0940547311ac2526629330290590021015293271ee88c1ebe5ad54df972d7cbe` |

```bash
sha256sum data/processed/ca_wnv_weather_weekly.csv data/raw/ca_counties.gpkg
```

**Both must match exactly. Do not rebuild them with the pipeline in `src/`:** it downloads
the current CDPH file, which has changed since 2026-10-05, so the data would no longer be the
data Stage 1 reviewed.

### 4. Packages for model_forecast

From `model_forecast/`, in PowerShell (a long multi-line `Rscript -e` from Git Bash crashed R
on the first PC; scripts are fine):

```powershell
& "C:\Program Files\R\R-4.6.0\bin\Rscript.exe" src\stage1b_install_packages.R
```

This installs `surveillance` and `lightgbm` into `model_forecast/.rlib/` (git-ignored). Adjust
the R path to the installed version. Then check that the setup reproduces the first PC:

```bash
.venv/Scripts/python model_forecast/src/stage1b_adjacency.py
```

It must report **141 pairs**, adding Merced–Tuolumne and San Joaquin–Santa Clara. Record the
R version, package versions and CPU in a new `DEVIATIONS.md` entry ("second PC set up").

### 5. Re-time on the second PC

Run the three timed fits again (time and convergence only, as in D6):

```powershell
& "C:\Program Files\R\R-4.6.0\bin\Rscript.exe" src\stage1b_timed_fit_hhh4.R
& "C:\Program Files\R\R-4.6.0\bin\Rscript.exe" src\stage1b_timed_fit_lgb.R
$env:LGB_WEATHER='0'; & "C:\Program Files\R\R-4.6.0\bin\Rscript.exe" src\stage1b_timed_fit_lgb.R
```

Also try LightGBM with fewer threads (set `NTHREAD` to 4, then 8, in
`stage1b_timed_fit_lgb.R`). With only 25,000 rows, 12 threads may be slower than 4. Thread
count changes speed only, not the model. **Fix the thread count used in Stage 2 before any
Stage 2 fit runs,** because LightGBM's deterministic mode reproduces results only for the
same thread count.

Then redo the projection in STAGE1_PROPOSAL.md §8.2 with these times, for **both** scoring
windows (weeks 22–44, and 22–51, which has about 30% more rows). Log the times and the
projection as a `DEVIATIONS.md` entry.

- **Under 12 hours:** go on to step 6.
- **Over 12 hours:** stop and ask the plan author (Q15). The options already discussed:
  running anyway (fits are resumable), stopping LightGBM's inner search after 200 rounds
  without improvement (a small change of method), or scoring LightGBM on weeks 22–44 only.

### 6. Freeze the plan (plan author approves)

Copy `ANALYSIS_PLAN.md` to `ANALYSIS_PLAN_frozen_<date>.md`, save its SHA-256 alongside it, and
set the status line in `ANALYSIS_PLAN.md` and `README.md` to frozen. From then on every change
goes in `DEVIATIONS.md`.

### 7. Write and check the Stage 2 code, then run it

- Write the Stage 2 scripts in `model_forecast/src/` exactly as specified in
  STAGE1_PROPOSAL.md §3–§7, reusing `stage1b_common.R` for data preparation. Add them to
  `run_all` under `STAGES="2"`.
- **Before fitting real folds,** test the code on simulated data with known effects, as
  `model_prediction` did (`model_prediction/src/v2_mechanics_test.R`, `v2_lag_check.R`). If the
  check fails, stop before any real fit.
- Run Stage 2 under the plan's ground rules (ANALYSIS_PLAN.md §4): resumable fits, one at a
  time, seed 20261128. Stage 2 ends with `outputs/stage2/REPORT.md` and stops for the plan
  author's review.

### 8. Bring the results back

Commit `model_forecast/` (code, outputs, `DEVIATIONS.md`) on a branch and push. Never commit
`data/` or `.rlib/`.

## Things that are easy to get wrong

- **2026 case values are never read before Stage 3.** `load_weekly()` in `stage1b_common.R`
  drops 2026 rows; keep it that way in Stage 2.
- **Use `outputs/stage1b/adjacency.csv`** (100 m rule), not `outputs/stage1/adjacency.csv`.
- **hhh4 formulas use `-1 + ri(...)`.** `ri()` already contains the intercept.
- **The ensemble averages the members' means** (Q13), with θ fixed as the geometric mean of
  the members' θ. It does not mix the distributions.
- **The final-model rule R4 uses the tie-break cascade** h = 4 → h = 2 → h = 1 → simplicity
  (Q8).
- **Season-to-date total `std`** goes into G and L only, not H.
- **Every model is fitted twice:** once on weeks 22–44 (primary) and once on weeks 22–51
  (secondary). hhh4 fits weeks 19–44 and 19–51.
