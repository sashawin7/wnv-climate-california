# model_forecast

A new, separate study: forecasting weekly on-season (weeks 22–44) WNV cases per California
county 1, 2 and 4 weeks ahead, using recent case counts and (secondarily) weather. It is
compared against the season-only model S of the finished study `../model_prediction/`, which is
not changed.

**Status: plan FROZEN 2026-12-06 (D9); Stage 1b done on both PCs; Stage 2 code next.** The
second PC is set up (D7) and re-timed (D8). No predictions or scores exist.

| File | What |
|---|---|
| `HANDOFF.md` | **Start here on the second PC:** setup, data copy with checksums, next steps |
| `ANALYSIS_PLAN.md` | Goals, fixed decisions, stages, rules (frozen 2026-12-06) |
| `ANALYSIS_PLAN_frozen_2026-12-06.md`, `.sha256` | The frozen copy and its SHA-256 (`sha256sum -c` from this folder) |
| `STAGE1_PROPOSAL.md` | Proposed methods, in plain language, with open questions Q1–Q15 |
| `outputs/stage1/REPORT.md` | Stage 1 report: data review for forecasting and the timed fit |
| `DEVIATIONS.md` | Log of every change |
| `run_all` | Rebuilds everything: `bash model_forecast/run_all` |
