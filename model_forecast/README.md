# model_forecast

A new, separate study: forecasting weekly on-season (weeks 22–44) WNV cases per California
county 1, 2 and 4 weeks ahead, using recent case counts and (secondarily) weather. It is
compared against the season-only model S of the finished study `../model_prediction/`, which is
not changed.

**Status (2026-12-06): plan FROZEN (D9). Stage 2 fitting code written and tested on simulated
data (81 checks pass, D10); the real Stage 2 fits have NOT been launched.** Still to write:
the Stage 2 summary script and `run_all STAGES=2`. No real prediction or score exists. The
project now lives outside OneDrive at `C:\Users\sasha\projects\ClimateWNV_PC` (D11). See
`HANDOFF.md` A5 for exactly where things stand and what to do next.

| File | What |
|---|---|
| `HANDOFF.md` | **Start here on the second PC:** setup, data copy with checksums, next steps |
| `ANALYSIS_PLAN.md` | Goals, fixed decisions, stages, rules (frozen 2026-12-06) |
| `ANALYSIS_PLAN_frozen_2026-12-06.md`, `.sha256` | The frozen copy and its SHA-256 (`sha256sum -c` from this folder) |
| `STAGE1_PROPOSAL.md` | Proposed methods, in plain language, with open questions Q1–Q15 |
| `outputs/stage1/REPORT.md` | Stage 1 report: data review for forecasting and the timed fit |
| `DEVIATIONS.md` | Log of every change |
| `src/stage2_common.R`, `stage2_gam.R`, `stage2_lgb.R`, `stage2_hhh4.R`, `stage2_ensemble.R` | Stage 2 functions: inputs, folds, scores, each model family's fit and forecast, ensembles |
| `src/stage2_run_gam.R`, `stage2_run_lgb.R`, `stage2_run_hhh4.R`, `stage2_run_ensembles.R` | Stage 2 run scripts (resumable; windows as arguments) |
| `src/stage2_mechanics_test.R`, `outputs/stage2/mechanics_test.txt` | Mechanics test on simulated cases and its report |
| `run_all` | Rebuilds everything: `bash model_forecast/run_all` |
