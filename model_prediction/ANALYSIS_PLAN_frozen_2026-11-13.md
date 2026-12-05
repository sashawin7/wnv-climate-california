# Analysis Plan: Predicting On-Season WNV Cases from Weather

**Status:** pre-specified, finalized 2026-11-13 before any model was fitted. All work is
local; nothing is committed to git. All work for this analysis lives in the
`model_prediction/` folder at the project root (Section 9). To show the plan came first, a
frozen copy (`model_prediction/ANALYSIS_PLAN_frozen_2026-11-13.md`) and its SHA-256 hash
(`model_prediction/ANALYSIS_PLAN_frozen_2026-11-13.sha256`) are saved before Stage 1 starts.
Neither is edited afterwards. Changes after that point go in `model_prediction/DEVIATIONS.md`
(what changed, when, why, and whether results had been seen), never by editing this file
silently.

**Who decides what.** This plan sets the goals, the data, the predictors and the ground rules.
The technical methods (which models, how they are scored and compared, which assumptions are
checked) are proposed by Claude Code in Stage 1, explained in plain language, and approved by
me before any model is fitted. The final write-up says so.

**Pilot disclosure.** An exploratory pilot (November 2026, `docs/MODEL_RECOMMENDATIONS.md`)
informed this plan. All reported results come from the analysis below.

---

## 1. Research question and goal

**Question:** How can we use our climate explanatory variables to predict WNV cases in the
on-season?

**Goal:** Model weekly county on-season WNV incidence from weather predictors only, measure
how well it predicts seasons it has not seen, and answer:

1. How well does weather predict on-season cases?
2. What does the model get right, and what does it get wrong?
3. Does weather carry real predictive information, or do cases and weather just share the
   same seasonal pattern?
4. Which climate variables matter most?

## 2. Data

- Source: `data/processed/ca_wnv_weather_weekly.csv`, read-only (record the build date and
  the CDPH download date from `data/raw/download_log.csv` in the Stage 1 report). This file
  and `data/raw/` are the only things outside `model_prediction/` that the analysis reads.
- Unit of analysis: county × MMWR week.
- Counties: all 58.
- **On-season window:** MMWR weeks 22–44 (about June–October), used for both fitting and
  scoring.
- **Seasons for building and testing the model:** 2006–2025 (20 seasons).
- **Final test season:** 2026, on-season weeks that are in the CDPH file, excluding the last
  4 weeks in the file (still gaining late reports, OPEN_QUESTIONS A6). Not used for anything
  before Stage 3.

## 3. Outcome

- `wnv_cases` (weekly human disease cases, county of residence, week reported).
- Adjusted for county population, so the model is of incidence.

## 4. Predictors

**Weather (the only time-varying predictors allowed):**

| Variable | Definition | Lags |
|---|---|---|
| Temperature | `tavg`, weekly mean of daily average temperature (°C) | 0–16 weeks |
| Humidity | `sph × 1000`, specific humidity (g/kg) | 0–16 weeks |
| Precipitation | `prcp_total`, weekly total (mm) | 0–16 weeks |

Each on-season week can use weather from that week and the 16 weeks before it, including
weeks before week 22.

**Also allowed:** county, time of year (the seasonal cycle), county population.

**Not allowed:** any predictor built from case counts (recent cases, last season's cases),
year-specific effects, and any other weather or drought variables, unless approved as a
sensitivity analysis in Stage 1.

## 5. Comparisons the analysis must make

These answer questions 3 and 4 in Section 1, whatever model is chosen.

| Label | Uses | Answers |
|---|---|---|
| **S** | county + time of year | Baseline: how much is just the seasonal pattern? |
| **W** | county + weather | How much can weather alone predict? |
| **SW** | county + time of year + weather | Main model: does weather add anything beyond the season? |
| **SW without temperature** | | How much does temperature matter? |
| **SW without humidity** | | How much does humidity matter? |
| **SW without precipitation** | | How much does precipitation matter? |

## 6. What Claude Code decides in Stage 1

Claude Code reviews the data and the published literature, then proposes in
`model_prediction/STAGE1_PROPOSAL.md`:

- which model(s) to use and why, with sources;
- how the weather lags enter the model;
- how prediction skill is scored, and which score is the main one;
- how uncertainty in the comparisons is measured;
- the rule for choosing the final model, and the rule for saying that weather or a single
  variable "adds" predictive skill;
- which model assumptions are checked, and what happens if one fails;
- any sensitivity analyses.

Every choice is explained in plain language: what it is, why it fits this data, and what
the alternatives were. Nothing is fitted until I approve the proposal. After approval, these
choices are as fixed as the rest of this plan.

## 7. Ground rules

These hold whatever Claude Code proposes:

1. **Test on unseen seasons.** Every reported skill score comes from predicting whole seasons
   the model was not trained on.
2. **Always compare with the seasonal baseline (S).** Weather only counts as useful if it
   beats S.
3. **No peeking.** Nothing about a held-out season (or 2026) is used to build or tune the
   model that predicts it.
4. **Rules before results.** How models are scored, compared and chosen is fixed in the
   approved proposal, before any results exist.
5. **Report what happens.** Results are reported whether or not weather turns out to help,
   and whether or not 2026 agrees with the other seasons.
6. **Stop, don't improvise.** If something can't be done as planned, Claude Code stops and
   asks. Any approved change goes in `DEVIATIONS.md`.

## 8. Figures

The main results are shown in three figures, one per question. Claude Code may adjust the
details (exact layout, which uncertainty band) as long as each figure answers its question.

**Figure 1: Is it just seasonality?** For each weather variable, its correlation with
incidence at lags 0–16 weeks, shown two ways: raw, and after removing each county's normal
seasonal pattern from both weather and cases. Uses the 11 highest-burden counties.

**Figure 2: How well does it predict?** Predicted vs observed statewide weekly cases, from the
held-out predictions of S and SW, for four seasons: 2014 (the largest), 2025 (one of the
smallest), and the two seasons closest to the median season total. Predictions include an
uncertainty band.

**Figure 3: What adds predictive skill?** How much W, SW, and SW without each variable improve
on the seasonal baseline S, with uncertainty intervals.

**Figure 4 (paper or backup):** how predicted risk changes with each weather variable and with
lag, from the final model.

## 9. Reproducibility

All work for this analysis lives in `model_prediction/` at the project root:

```
model_prediction/
├── ANALYSIS_PLAN.md                         this plan
├── ANALYSIS_PLAN_frozen_2026-11-13.md       frozen copy (never edited)
├── ANALYSIS_PLAN_frozen_2026-11-13.sha256   its hash
├── DEVIATIONS.md                            changes to the plan, with reasons
├── STAGE1_PROPOSAL.md                       proposed methods (Stage 1)
├── run_all                                  one entry point that rebuilds everything
├── src/                                     all code
└── outputs/
    ├── stage1/  stage2/  stage3/            per-stage outputs, MANIFEST.txt, REPORT.md
    ├── folds/                               held-out predictions, one file per model × season
    ├── figures/                             Figures 1–4
    └── environment/                         package versions
```

- Nothing is written outside `model_prediction/`, and nothing goes in temp folders. The data
  pipeline, the data files, and the rest of the repo are not changed.
- All work is local. No git commits, branches or pushes.
- At the end of each stage, write `outputs/stageN/MANIFEST.txt` (every file written in that
  stage, with size, timestamp and SHA-256) and `outputs/stageN/REPORT.md` (what was done,
  what was found, and what needs a decision, in plain language).
- `run_all` rebuilds everything from the processed CSV.
- Package versions are recorded in `outputs/environment/`. Any new Python package goes in a
  virtual environment inside `model_prediction/`, not the project `.venv`.
- Fixed random seeds throughout.
- Held-out predictions are saved per model and season, so partial runs are not lost.

## 10. Stages

1. **Explore + literature review → proposal.** No model fitting. Produces
   `STAGE1_PROPOSAL.md` covering everything in Section 6. I approve or edit it before Stage 2.
2. **Train + evaluate.** Runs the approved methods for every comparison in Section 5, applies
   the approved rules, and runs the assumption checks.
3. **Interpret + visualize.** Figures 1–4, any approved sensitivity analyses, the 2026 final
   test, and a plain-language results summary that answers the four questions in Section 1.
