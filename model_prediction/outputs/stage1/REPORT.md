# Stage 1 report: data review, literature review, approved methods

**Date:** 2026-11-13. **Stage:** 1 of 3 (plan §10), **complete**. **Proposal:** approved
2026-11-13 (`STAGE1_PROPOSAL.md`). **Model results:** none exist. The only fits were two
timed test fits that recorded time and convergence only (DEVIATIONS.md D1, D2). Stage 2 has
not been started.

## 1. What I did

1. **Froze the plan.** I copied `ANALYSIS_PLAN.md` to `ANALYSIS_PLAN_frozen_2026-11-13.md`
   and saved its SHA-256 (`92e601e43022bd3b1fd86386c2fb1351cd2d23db2f763e5a0be71db6ca6e143c`)
   in `ANALYSIS_PLAN_frozen_2026-11-13.sha256`, before any other work. The copy is
   byte-identical to the plan, and neither file has been touched since.
2. **Reviewed the data** (`src/stage1_data_review.py` → `outputs/stage1/`), limited to
   2006–2025. 2026 case data was never read (§4).
3. **Reviewed the literature** (`outputs/stage1/LITERATURE_REVIEW.md`): 17 studies plus 10
   methods references, each with a link.
4. **Wrote the proposal**, got your answers, and **updated it to the approved version**
   (`STAGE1_PROPOSAL.md`, marked "Approved 2026-11-13"). Every change from the draft is in
   `DEVIATIONS.md` D3–D6.
5. **Ran two timed test fits**, both time and convergence only:
   - **D1** (`gam`, county-specific seasonal curves) did not finish. You stopped it after
     about 32 minutes.
   - **D2** (`bam(discrete = TRUE)`, one shared curve + shrunk county effect) took **26.7 s**
     and converged. Recorded in `outputs/stage1/timed_fit.txt`.
6. **Set up** the plan §9 layout, `run_all` (Stage 1 steps), `DEVIATIONS.md`, package
   versions in `outputs/environment/` and `MANIFEST.txt`.

## 2. What I found in the data

**Provenance (plan §2).**
- **Processed CSV built:** 2026-10-16 14:09 (US Eastern), taken from the file's
  last-modified time. There is no separate build log. SHA-256 `a7ebb9a0…2971e`
  (full value in `provenance.json`).
- **CDPH case file downloaded:** 2026-10-06 16:31 UTC (`data/raw/download_log.csv`). The
  weather, population and drought sources were all downloaded the same day
  (`download_dates_by_source.csv`).

**Lags (plan task 1).** Every one of the 26,680 on-season county-weeks (58 counties × weeks
22–44 × 20 seasons) has all 51 lagged weather values (3 variables × lags 0–16). The drought
index for S8 is also complete. The series has no gaps, no duplicates and no missing values,
and every week has 7 days of weather. My lags match the pipeline's own lag columns exactly.
The longest lag reaches back only to week 6 of the same year. For 2026 (weather columns
only), weeks 22–39 are present, and all their lags can be built.

**Features that shaped the model:**
- **Mostly zeros, with occasional bursts.** 92% of on-season county-weeks have no cases; the
  largest single county-week has 40. Counts vary more than a Poisson model allows.
  → a negative binomial count model.
- **Very uneven across counties.** 5 counties hold 57% of cases and the 11 largest hold 81%.
  8 counties never had an on-season case in 20 seasons. → a county effect "shrunk" toward
  the state average.
- **The same seasonal shape every year, very different heights.** Season totals range from 86
  (2025) to 694 (2014), an 8-fold range, and the statewide peak falls in weeks 33–42
  (median 39). Each county's average seasonal curve explains only about a quarter of the
  week-to-week variation in the top counties. The rest (mostly between-year differences)
  is what weather would have to explain. See `fig_s1_season_totals.png` and
  `fig_s2_seasonal_curves.png`.
- **Weather is mostly seasonal too.** 87% of the variation in weekly temperature is just
  "which county, which time of year", against 65% for humidity and 31% for precipitation.
  So separating weather from season is the central difficulty, which is why S vs SW is the
  key comparison.
- **Neighbouring weeks of weather are strongly correlated** (temperature r = 0.81 at 1 week).
  → smooth lag curves, not 17 separate effects.
- **Summer rain is mostly zero** (60% of on-season weeks). → precipitation enters as
  log(1 + mm).

**Two data issues:**
1. **Reporting delays are growing.** Cases are dated by the week they were *reported*. The
   share of each season's cases inside weeks 22–44 fell from a median of 89% (2006–2012) to
   85% (2013–2019) to 71% (2020–2025), with a low of 52% in 2022. *Decision (Q3):* accept
   it, report it, and run S5 (results by period).
2. **91 raw CDPH cases are labelled "Week 53"** in years with no week 53 (2010, 2012, 2013,
   2017–2019), and the pipeline drops them. All are outside weeks 22–44, so the on-season
   outcome is unaffected: on-season totals match the raw file exactly (5,254 cases). This
   label may be a CDPH catch-all for unknown or late weeks.

## 3. The approved methods (short version; details in STAGE1_PROPOSAL.md)

- **Model:** a negative binomial generalized additive model with a population offset. It
  includes a shrunk county effect, one shared smooth seasonal curve, and for each weather
  variable a smooth "value × lag 0–16" surface (a penalized distributed lag non-linear
  model). It is fitted in R 4.6.0 with `mgcv::bam(discrete = TRUE)`, using 12 threads with
  one fold at a time. No new packages were installed.
- **Testing:** leave one whole season out, 20 times per comparison. A forward-in-time check
  (S1) is mentioned in the main text.
- **Main score:** the log score. The CRPS and statewide errors are secondary.
- **Uncertainty:** a bootstrap over the 20 seasons.
- **Rules:** weather "adds" if SW's gain over S has a 95% interval entirely above zero. A
  single variable "adds" if dropping it loses skill with a 98.3% interval entirely above
  zero. The final model is SW, fixed in advance.
- **Sensitivity analyses:** S1, S2 (county-specific timing), S3, S5, S6, S7 (only if check C3
  fails), S8 (drought). S4, S9 and S10 were struck.
- **Estimated Stage 2 + 3 run time:** about **2 hours** for everything except S2 and S7
  (197 fits at about 27 s each, plus scoring and figures), with an uncertainty of about
  ±50% since it rests on one timed fit. S2 is timed on its first fold and run only if it
  projects to 2 hours or less. S7 runs only if needed.

## 4. How the ground rules were kept

- **Nothing written outside `model_prediction/`.** R's temp folder and matplotlib's font
  cache are redirected into `model_prediction/.cache/`. The one temp folder left behind by
  the stopped D1 run was empty and has been removed. No git commands were used. The data
  files, pipeline, plan and project `.venv` were not changed. The project `.venv` was used
  read-only, and no packages were missing, so no `model_prediction/.venv` was needed.
- **No peeking at 2026 cases.** Case columns were loaded only for 2006–2025. For 2026 only key
  and weather columns were read, to confirm the lags can be built. The raw CDPH file was
  read to cross-check 2006–2025 totals, and its 2026 rows were dropped right after loading,
  before any computation or display.
- **Pilot not consulted.** I did not read `docs/MODEL_RECOMMENDATIONS.md` (the pilot) or other
  project docs. Plan §2 limits reading outside `model_prediction/` to the processed CSV and
  `data/raw/`.
- **Plan exceptions logged:** the two timed fits (D1, D2), and the changes from the draft
  proposal (D3–D6). No results had been seen for any of them.
- **A process note:** while D1 ran, my "wait until finished" check mistakenly watched two R
  processes started at 10:31 AM that are not part of this analysis (perhaps your editor's R
  session). That is why I could not report when D1 finished. Those processes were not
  touched. Only D1's own processes were stopped.

## 5. What still needs your attention

Nothing blocks Stage 2. Three small things to confirm or note:

1. **C1 fallback wording (D3).** C1 originally said "if a fit fails, refit with `bam()`". Since
   `bam` is now the main fitter, I changed the fallback to "refit that fold once with
   `bam(discrete = FALSE)` (no approximation); if that fails, stop and ask." Please confirm,
   or tell me to make it simply "stop and ask".
2. **S2 threshold.** You asked me to tell you before running S2 if it would take "more than a
   few hours". I wrote the threshold as **2 hours projected** (time the first S2 fold × 40).
   Tell me if you want a different number.
3. **2026 coverage (Q7).** This is already recorded. Stage 3's write-up will say that the
   2026 test covers the early season only (probably weeks 22–35).

## 6. Files

`MANIFEST.txt` in this folder lists every file written in Stage 1, with size, timestamp and
SHA-256. To rebuild Stage 1, run `bash model_prediction/run_all` (set `SKIP_TIMED_FIT=1` to
skip the timed fit).
