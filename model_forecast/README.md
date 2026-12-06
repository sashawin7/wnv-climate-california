# model_forecast

A new, separate study: forecasting weekly on-season (weeks 22–44) WNV cases per California
county 1, 2 and 4 weeks ahead, using recent case counts and (secondarily) weather. It is
compared against the season-only model S of the finished study `../model_prediction/`, which is
not changed.

**Status: Stage 1b done on the first PC; moving to a second PC for Stage 2 (see `HANDOFF.md`).**
The plan author's decisions are recorded; the plan is not yet frozen. No predictions or scores exist.

| File | What |
|---|---|
| `HANDOFF.md` | **Start here on the second PC:** setup, data copy with checksums, next steps |
| `ANALYSIS_PLAN.md` | Goals, fixed decisions, stages, rules (draft; frozen after approval) |
| `STAGE1_PROPOSAL.md` | Proposed methods, in plain language, with open questions Q1–Q15 |
| `outputs/stage1/REPORT.md` | Stage 1 report: data review for forecasting and the timed fit |
| `DEVIATIONS.md` | Log of every change |
| `run_all` | Rebuilds everything: `bash model_forecast/run_all` |
