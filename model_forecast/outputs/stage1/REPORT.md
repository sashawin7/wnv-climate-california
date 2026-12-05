# Stage 1 report: data review for forecasting, and timed test fit

**Date:** 2026-11-28. **Status: Stage 1 done; waiting for your approval.** Stage 2 has not
started. No predictions or scores exist.

## Summary

**What was done:**
- the draft plan (`ANALYSIS_PLAN.md`);
- the methods proposal with 15 open questions (`STAGE1_PROPOSAL.md`);
- the data review below (`src/stage1_data_review.py`, full log in `data_review_log.txt`);
- county adjacency, from the boundary file already on disk (**no download**);
- the GAM-family timed fit (time and convergence only).

**What needs you:**
1. **Q1, packages.** `surveillance` (hhh4) and `lightgbm` are **not installed**, so the L and H
   timed fits could not run (D2). Proposed: install both CRAN R packages into a project-local
   library, `model_forecast/.rlib/`. Neither the project `.venv` nor the system R library would
   change.
2. **Q2–Q15** in `STAGE1_PROPOSAL.md` §10, each with a recommendation.
3. **Freezing the plan** after you approve.

**Process note:** the GAM timed fit ran twice, the second time by accident when I checked
that `run_all` rebuilds Stage 1. Both runs recorded time and convergence only (16.0 s and
9.9 s, both converged). This is disclosed in D1, and `run_all` no longer re-runs the fit by
default.

## Key findings (on-season county-weeks, weeks 22–44 of 2006–2025, n = 26,680)

1. **Recent cases are often zero.**
   - At h = 4, a county's count in the latest known week (t − 4) is nonzero in only 5.9% of
     county-weeks.
   - Its 4-week sum (t−7 … t−4) is nonzero in 11.1%, and in 53.4% of the weeks that had a case.
   - For the top 11 counties the 4-week sum is nonzero in 33%; for the other 39 counties with
     cases, 7%. Some counties have no on-season cases at all (finding 4).
2. **Cases persist for about 4–6 weeks within a county.**
   - Median autocorrelation of log(1 + cases), 21 counties with ≥ 50 cases: lag 1 0.33, lag 2
     0.31, lag 4 0.24, lag 6 0.17, lag 8 0.06.
   - After removing each county's usual seasonal pattern: 0.23, 0.24, 0.18, 0.13, 0.05.
   - So recent cases carry information beyond the season at every planned horizon, though less
     at h = 4.
   - Persistence is strong in Los Angeles, Orange and Riverside (deseasonalized lag 1 =
     0.59–0.69) and weak in San Joaquin and Tulare (0.06–0.12).
3. **Neighbours carry extra information.**
   - When a county's own 4-week window is zero (h = 4), the chance of a case is 8.1% if its
     neighbours had cases, against 2.6% if they had none.
   - Own and neighbour windows correlate only 0.50.
4. **Things that could break a model:**
   - 8 counties never had an on-season case (Alpine, Del Norte, Lassen, Mariposa, Plumas, San
     Benito, Sierra, Trinity).
   - With one season held out, 8–10 counties have zero training cases. Forward in time it is
     8–18, the worst being the 2011 fold, which trains on 5 seasons.
   - 9–10 counties' recent-case inputs are always zero.
   - So county effects must be shrunk (random), never free parameters. This covers hhh4's
     county intercepts too.
   - Every county has at least one neighbour with cases.
5. **Every scored county-week has every input** at every horizon. No window crosses a year
   boundary: the earliest week reached is week 15 for cases and week 6 for weather. Rows for
   2026 exist up to week 39, so 2026 forecasts of weeks 22–35 have their inputs. 2026 case
   values were not read.
6. **Adjacency:**
   - 139 county pairs; 2–8 neighbours per county (median 5); the graph is connected.
   - San Francisco touches Alameda and Marin across the bay.
   - A 100 m tolerance would add two corner pairs (Q3).
7. **Limitations to carry forward:**
   - The share of each year's cases in weeks 22–44 fell from 89% (2006–2012) to 71%
     (2020–2025), because of reporting delays.
   - The file holds **final** counts, not the counts as known at the time. Recent-case
     forecasts will therefore look somewhat better than a real-time forecaster could achieve,
     most of all at h = 1 (Q11).

## Timed test fits (time and convergence only)

| Family | Status |
|---|---|
| GAM (G+W, h = 1, the slowest GAM; 2007–2025; 25,346 rows) | 16.0 s, converged, no warnings (second, accidental run: 9.9 s, converged; D1) |
| LightGBM | Not run: package not installed (Q1) |
| hhh4 | Not run: package not installed (Q1) |

**Projected run time:** about 2.5–4 h for everything except hhh4. The hhh4 time is unknown
until it is timed in Stage 1b (`STAGE1_PROPOSAL.md` §8).

## Files in `outputs/stage1/`

| File | Contents |
|---|---|
| `data_review_log.txt` | Every number above, and more |
| `recent_cases_nonzero.csv` | How often own/neighbour recent cases are nonzero, by horizon and county group; case rates with and without them |
| `acf_by_county.csv`, `acf_summary.csv` | Autocorrelation at lags 1–8, raw and deseasonalized, 21 counties |
| `neighbour_relation.csv` | Own and neighbour recent counts vs this week's count, by horizon |
| `feature_coverage.csv` | Input coverage by horizon, 2006–2025 and 2026 |
| `adjacency.csv` | County adjacency (one row per direction) |
| `season_totals.csv`, `onseason_share_by_year.csv` | Statewide on-season totals; share of each year's cases in weeks 22–44 |
| `timed_fit_gam.txt` | Timed fit record |
| `provenance.json` | SHA-256 of the input CSV and boundary file |
| `MANIFEST.txt` | Every Stage 1 file with its SHA-256 |

**Note on the review's descriptive numbers.** They use all 20 seasons, as `model_prediction`'s
Stage 1 did. They are descriptions of the data that inform the proposal, not tuned settings. No
fitted model or score was involved. The pilot's results (`docs/MODEL_RECOMMENDATIONS.md`) were
not used.
