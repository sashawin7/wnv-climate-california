# Stage 3 report: interpretation, figures, sensitivity analyses and the 2026 test

**Date:** 2026-11-14 (ran unattended overnight). **Stage:** 3 of 3 (plan §10).
**Methods:** exactly those of `STAGE1_PROPOSAL.md` (approved 2026-11-13). Stage 2 results
were not re-run or changed. Every Stage 3 choice and finding is in `DEVIATIONS.md` D16–D20,
each marked "results seen".

---

## Morning summary

**What finished: everything you asked for.**
- **Figures 1–3** (slides): 16:9 PNG at 300 dpi plus SVG, with captions in
  `outputs/figures/CAPTIONS.md`.
- **2026 final test:** six models refitted on 2006–2025 and scored once on 2026 weeks 22–35,
  plus a chart (`fig_2026_test`).
- **Figure 4**, for temperature and humidity.
- **Sensitivity analyses:** S5, S6, S1, S3 and S8.
- **Reproducibility check:** three Stage 2 folds refitted from scratch.
- **`run_all`** now includes Stage 3.
- **Records:** `MANIFEST.txt` and this report.

All 79 Stage 3 fits converged on the first try. None failed, so nothing is incomplete and
the C1 rule (D17) was never needed. The fitting took 30 minutes (00:22–00:52).

**What was skipped:** only **Figure 4's precipitation panels**. A software problem (next
point) makes that curve unreliable, so the figure shows the reason in that space instead.

**What you need to decide: one important thing.**

> **I found a likely software problem that affects how precipitation was modelled, in
> Stage 2 as well as Stage 3 (D20).** In the approved formulas, the three weather terms
> share one "weeks-ago" (lag) matrix. On simulated data, mgcv's fast fitting method
> (`bam(discrete = TRUE)`) mishandles a term that shares that matrix:
> - **With one shared lag matrix,** a real precipitation effect was not recovered, and SW
>   scored *worse* than the season-only model S (−0.025).
> - **With a separate, identical copy of the lag matrix for each term,** the effect was
>   recovered almost exactly, and SW scored *better* than S (+0.004).
>
> On paper, these are the same model.
>
> On the real data, the same warning sign appears for precipitation, but not for
> temperature or humidity.
>
> **So "weather made predictions slightly worse" (R1) could partly be a software artifact,
> not a fact about weather.** I did not fix it myself: that would change the approved
> implementation and mean re-running Stage 2, which only you can approve.
>
> **My recommendation:** approve re-running all weather models with a separate copy of the
> lag matrix for each term. It is a small code change. At tonight's speed, Stage 2's main
> run plus all Stage 3 weather fits would take about 1–2 hours. Until then, treat every
> weather-model result below as **provisional**. The season-only results and Figure 1 do
> not depend on this.

Two smaller points:
1. **Extra context on the 2026 chart.** I also re-scored the 20 held-out seasons over
   weeks 22–35 only, so 2026 can be compared with the same part of the season. This was
   not pre-specified; it is labelled as extra context everywhere it appears (D18). Keep it
   or drop it as you prefer.
2. **Process note, logged as asked.** The Stage 2 incident (a script edited while it was
   running) was missing from `DEVIATIONS.md`. It is now D16. No Stage 3 script was edited
   while running.

---

## 1. Answers to the four questions (plan §1)

These answers combine Stage 2 and Stage 3. Every statement about a **weather** model
carries the D20 caveat above.

### Q1. How well does weather predict on-season cases?

**Not better than knowing the county and the time of year.**
- The season-only model (S) predicted held-out seasons as well as or better than every
  weather model.
- The main model (SW = season + weather) was very slightly worse: −0.0035 log score per
  county-week, about 0.35% less probability given to what actually happened. Its 95%
  interval lies entirely below zero.
- Weather alone (W) was worse still (−0.0072).
- Statewide, SW's weekly predictions were off by about 8 cases a week on average.

Figure 3 shows this.

### Q2. What does the model get right, and what does it get wrong?

**Right:**
- the seasonal shape: cases start in July and peak around week 37–39;
- which counties have cases;
- the share of weeks with no cases;
- honest probabilities at the county level.

**Wrong: the size of a season.** Every model predicts roughly the same, average-sized
season each year:
- **2014:** 694 cases observed, about 240–250 predicted;
- **2025:** 86 observed, about 280–300 predicted (Figure 2).

Because the models miss season size, SW's season totals correlate *negatively* with the
observed totals (−0.34). Their errors also drift over time: recent seasons have fewer
on-season cases than predicted, which fits the growing reporting delays.

### Q3. Real predictive information, or just the shared seasonal pattern?

**Mostly the shared seasonal pattern.** This answer stands on two pieces of evidence:
- **Figure 1 (no model involved, so D20 does not apply).** Raw correlations between weather
  and incidence are sizeable: up to 0.28 for temperature and 0.21 for humidity 10 weeks
  earlier, and −0.16 for precipitation 15 weeks earlier. After each county's normal
  seasonal pattern is removed from both, every correlation is close to zero (largest:
  0.045).
- **Model comparisons.** Adding weather to the seasonal model did not improve held-out
  predictions, and the model could tell weather apart from the season (C6). The model
  comparisons are provisional under D20.

There is one hint that the conclusion survives D20. "SW without precipitation" has no
precipitation term at all, and the SW diagnostic suggests its temperature and humidity
terms are unaffected. It also did not beat S (−0.0020, 95% interval [−0.0039, −0.0001]).
This suggests, but does not prove, that the finding holds for temperature and humidity.

### Q4. Which climate variables matter most?

**None reliably adds skill on top of the others** (R2 fails for all three).
- Removing temperature or precipitation changed almost nothing, and removing humidity
  helped slightly.
- What the model *learned* (Figure 4) is plausible. Weeks with a mean of about 22–28 °C go
  with several times more predicted cases than 19 °C, and a single hot week matters most
  5–9 weeks later (about +20%). Humidity effects are small.
- But these shapes did not translate into better predictions of unseen seasons.
- The precipitation result (R2) and curve are the parts most exposed to D20.

---

## 2. Sensitivity results

**These do not change R1–R4.** They are checks on how robust the main result is. All of
them use the approved implementation, so the weather models carry the D20 caveat.

"Gain" means improvement in the average log score (positive = better), season by season.
"Passes" means the gain is above zero and its whole interval lies above zero.

| Analysis | Comparison | Mean gain | Interval | Seasons won | Result |
|---|---|---|---|---|---|
| **S5** 2006–2014 | R1: SW vs S | −0.0032 | 95% [−0.0095, +0.0021] | 4/9 | Does not pass |
| | R2: temperature / humidity / precipitation | −0.0024 / −0.0045 / −0.0030 | 98.3%, all include 0 | 3, 4, 5 /9 | None passes |
| | R3: W vs S | −0.0062 | 95% [−0.0135, +0.0007] | 3/9 | (no pass/fail) |
| **S5** 2015–2025 | R1: SW vs S | −0.0037 | 95% [−0.0060, −0.0012] | 2/11 | Does not pass (reliably worse) |
| | R2: temperature / humidity / precipitation | −0.0007 / −0.0021 / −0.0003 | 98.3%, all include 0 | 4, 5, 6 /11 | None passes |
| | R3: W vs S | −0.0080 | 95% [−0.0122, −0.0044] | 1/11 | (no pass/fail) |
| **S6** CRPS instead of log score | R1: SW vs S | −0.0014 | 95% [−0.0035, +0.0006] | 9/20 | Does not pass |
| | R2: temperature / humidity / precipitation | −0.0001 / −0.0018 / −0.0011 | 98.3%, all include 0 | 9, 9, 7 /20 | None passes |
| | R3: W vs S | −0.0016 | 95% [−0.0044, +0.0012] | 8/20 | (no pass/fail) |
| **S1** forward-in-time (test 2011–2025, train only on earlier seasons) | R1: SW vs S | **−0.0100** | 95% [−0.0205, −0.0022] | 2/15 | Does not pass (reliably worse) |
| **S3** weather as anomalies | SW (anomalies) vs S | **−0.0161** | 95% [−0.0232, −0.0093] | 4/20 | Does not pass (reliably worse) |
| **S8** add drought | SW + drought vs SW | **−0.0136** | 95% [−0.0263, −0.0031] (98.3%: [−0.0293, −0.0012]) | 8/20 | Does not pass (reliably worse) |

**In plain words:**
- **S5:** the conclusion is the same before and after the reporting-delay change. Weather
  never helped, and SW was reliably worse only in 2015–2025.
- **S6:** with CRPS, weather still never helps, but SW is no longer reliably worse. So
  "reliably worse" depends on the score; "does not help" does not.
- **S1 (mentioned in the main text, as approved):** when each season is predicted only from
  earlier seasons, a true forecast, SW is worse than S by more (−0.010) than under
  leave-one-season-out (−0.0037 on the same 15 seasons). Learning from later seasons did not
  flatter the weather models in a way that changed the answer.
- **S3:** weather anomalies (weather minus each county's normal for that week, with
  normals from the training seasons only) predicted worse than raw weather (−0.0126 vs SW).
- **S8:** adding drought made SW worse, not better.
- **Caveat on S3 and S8:** both still share one lag matrix across the weather terms (S8 adds
  a fourth term), so they are especially exposed to D20.

S2 (county-specific timing) ran in Stage 2: same conclusion as R1. S7 was not needed
because C3 passed.

---

## 3. The 2026 final test

**This covers the early season only:** 2026 weeks 22–35 (June to August), before the
typical statewide peak (median week 39). The CDPH file's last 2026 week is 39, and the last
four weeks (36–39) were excluded because late reports were still arriving (plan §2). That
leaves 812 county-weeks and **84 cases** statewide.

| Model | 2026 log score | Gain vs S | Where 2026 falls among the 20 held-out seasons' gains | Statewide cases, weeks 22–35 (observed 84) |
|---|---|---|---|---|
| S | −0.1990 | — | — | 82 predicted (90%: 55–118) |
| W | −0.2002 | −0.0011 | above 15 of 20 | 77 (46–139) |
| **SW** | **−0.1989** | **+0.0001** | above 14 of 20 | 70 (35–135) |
| SW − temperature | −0.1976 | +0.0014 | above 16 of 20 | 83 (56–119) |
| SW − humidity | −0.1953 | +0.0037 | above 17 of 20 | 82 (58–117) |
| SW − precipitation | −0.1964 | +0.0027 | above 16 of 20 | 81 (54–117) |

**In plain words:**
- In early 2026 the season-only model predicted the statewide count almost exactly (82 vs
  84). SW scored the same as S (gain +0.0001).
- Every model's 2026 result lies inside the range of the 20 past seasons, so 2026 agrees
  with them: weather did not help.
- All six models' 90% bands contained every observed statewide week in 2026.
- **Extra context, not pre-specified:** re-scored over the same weeks 22–35, past seasons'
  gains for SW range from −0.023 to +0.012, and 2026 sits in the middle (above 8 of 20).
- One season and 14 weeks is a small test. On its own it cannot confirm or overturn
  anything.
- The SW refit matches Stage 2's full SW fit on the same data exactly (same dispersion
  0.426874, same effective degrees of freedom 83.249).

---

## 4. Reproducibility check

S 2014, SW 2014 and SW 2025 were refitted from scratch with the Stage 2 data loader and
model code, into a separate folder (`outputs/stage3/repro_folds/`; the saved folds were not
touched).

**Largest difference across everything compared: 0.** The comparison covered predicted
means, dispersion, both scores, quantiles and all 1,000 simulation draws. The refits
reproduce the saved predictions bit for bit, including which basis sizes check C2 doubled.

---

## 5. Limitations

- **The software issue (D20).** This is the most important limitation now. The
  precipitation term was probably not modelled as specified in any model that also has
  another weather term. Weather-model results are provisional until the models are re-run
  with separate lag matrices.
- **Season size.** No model can predict whether a season will be big or small. This is the
  largest source of error (2014 under-predicted by about 2.8×, 2025 over-predicted by about
  3.5×). Weather at lags of 0–16 weeks did not supply that information here.
- **Reporting delays.** The share of a year's cases reported inside weeks 22–44 fell from a
  median of 89% (2006–2012) to 71% (2020–2025). Model errors drift over time in the same
  direction (C7). S5 shows the conclusion holds in both periods, but recent on-season counts
  understate true incidence.
- **Small 2026 test.** One season, 14 weeks, 84 cases, early season only, with the last four
  weeks excluded as incomplete.
- **Things weather cannot capture.** Bird immunity after big outbreak years, mosquito
  control, human behaviour and testing practice all change season size from year to year,
  and none is in the models. Drought (S8) did not help either, though S8 is exposed to D20.
  Longer-range drought effects (beyond 16 weeks) were not tested.
- **Testing design.** Leave-one-season-out is not a true forecast. The forward-in-time check
  (S1) gave the same answer, more strongly.
- **Uncertainty bands.** S's statewide 90% bands were too narrow (79% coverage); SW's were
  about right (88%). Figure 4's intervals are approximate (C5).
- **Precision.** All the gains are tiny, well under 1% of probability per county-week. "Did
  not help" is a robust reading. "Reliably hurt" depends on the score (S6) and may depend on
  D20.

---

## 6. Key numbers for the write-up

All log-score gains are per county-week, relative to the season-only model S, from 20
held-out seasons (2006–2025) unless stated otherwise. Weather-model numbers are provisional
(D20).

- **Data:** 58 counties × weeks 22–44 × 20 seasons = 26,680 county-weeks; 92% have zero
  cases.
- **Figure 1 (11 counties):**
  - largest raw correlation with incidence: temperature 0.28 (10 weeks earlier), humidity
    0.21 (10 weeks), precipitation −0.16 (15 weeks);
  - after removing the seasonal pattern: all |r| ≤ 0.045.
- **R1 (SW vs S):** −0.0035, 95% [−0.0065, −0.0007]; SW beat S in 6 of 20 seasons. Does
  not pass.
- **R2 (98.3%):** temperature −0.0015 [−0.0044, +0.0016]; humidity −0.0032 [−0.0070,
  +0.0003]; precipitation −0.0015 [−0.0047, +0.0010]. None passes.
- **R3 (W vs S):** −0.0072, 95% [−0.0112, −0.0034]; 4 of 20 seasons.
- **Mean log scores:** S −0.2914; SW −0.2949; W −0.2986.
- **Statewide:**
  - weekly mean absolute error: S 7.6, SW 7.8 cases;
  - 90% band coverage: S 79%, SW 88%;
  - peak-week error: 2–3 weeks.
- **Season size:**
  - 2014: 694 observed vs 239 (S) and 251 (SW) predicted;
  - 2025: 86 observed vs 278 and 297;
  - correlation of predicted with observed season totals: S −0.75, SW −0.34.
- **Sensitivity (none passes):**
  - S1 forward-in-time: −0.0100 [−0.0205, −0.0022];
  - S3 anomalies: −0.0161 vs S;
  - S8 drought: −0.0136 vs SW;
  - S6 CRPS, R1: −0.0014 [−0.0035, +0.0006];
  - S5: R1 fails in 2006–2014 and in 2015–2025.
- **2026 (weeks 22–35):** 84 observed; S predicted 82, SW 70; SW gain vs S +0.0001, inside
  the range of past seasons.
- **Figure 4 (SW):**
  - 26 °C in one week → about 1.2× predicted cases 6–8 weeks later;
  - 22–28 °C held for 17 weeks → 3–5× against 19 °C;
  - one humid week (8.6 g/kg) changes predicted cases by at most about ±5%;
  - humidity held for 17 weeks: 0.9–1.6× (wide intervals).
- **Reproducibility:** largest difference 0.
- **Software check (D20, simulated data):**
  - shared lag matrix: SW −0.025 vs S;
  - separate lag matrices: SW +0.004 vs S.

---

## 7. What was run, and how

| Step | What | Fits | Time |
|---|---|---|---|
| Figure 1 | Correlations by lag, raw and deseasonalized, 11 counties (no model) | 0 | seconds |
| Figures 2–3 | Drawn from saved Stage 2 predictions, simulations and gains (nothing recomputed) | 0 | seconds |
| 2026 test | S, W, SW, SW − T, SW − H, SW − P on 2006–2025, scored on 2026 weeks 22–35 | 6 | 1.3 min |
| Figure 4 | Curves from the SW 2026 refit (= SW on all 2006–2025) | (same fit) | — |
| S1 | S and SW, test seasons 2011–2025, each trained on earlier seasons | 30 | 3.6 min |
| S3 | SW with weather anomalies, 20 leave-one-season-out folds | 20 | 10.2 min |
| S8 | SW + drought, 20 folds | 20 | 13.5 min |
| Reproducibility | S 2014, SW 2014, SW 2025 | 3 | 0.8 min |
| S5, S6 | Re-scoring of saved Stage 2 predictions | 0 | seconds |
| Software check (D20) | Simulated data only; feeds no result | (toy) | 3 min |

**Fit checks across all 79 Stage 3 fits:**
- **C1 (convergence):** 79/79 converged first time, no warnings.
- **C2 (basis size):** the seasonal curve was flagged and doubled in most fits and stayed
  flagged, as in Stage 2 (reported, per C2). The drought surface was never flagged (edf
  6.7–15.0 of 23).

**Changes and findings logged in `DEVIATIONS.md`:**
- **D16:** the Stage 2 script-edit incident (logged now).
- **D17:** your no-fallback C1 instruction (never triggered).
- **D18:** Stage 3 implementation details, fixed before any Stage 3 result.
- **D19:** Figure 4 uses the same prediction route as all scored predictions, plus a
  diagnostic of the two routes.
- **D20:** the shared-lag-matrix finding, and why the precipitation panel is skipped.

### Files

- **`outputs/figures/`:**
  - `fig1_seasonality`, `fig2_heldout_predictions`, `fig3_skill_vs_baseline`,
    `fig4_exposure_lag_response`, `fig_2026_test` (each `.png` and `.svg`);
  - `CAPTIONS.md`.
- **`outputs/stage3/`:**
  - all numbers above: `stage3_results_log.txt`;
  - rules: `sensitivity_rules.csv`;
  - 2026: `final2026_scores.csv`, `final2026_secondary.csv`,
    `final2026_statewide_weekly.csv`, `final2026/`;
  - reproducibility: `repro_check.csv`, `repro_folds/`;
  - Figure 1: `fig1_correlations_*.csv`;
  - Figure 2: `fig2_statewide_series.csv`;
  - Figure 4: `fig4_curves.csv`, `fig4_curves_discrete_vs_exact.csv`;
  - software check: `shared_lag_check.txt`;
  - per-season scores: `s1_/s3_/s8_season_logscores.csv`;
  - context table: `heldout_same_weeks_totals_SW.csv`;
  - logs: `run_log.txt` (timestamped, with process IDs), `fit_stdout.txt`;
  - `MANIFEST.txt`.
- **`outputs/folds/`:** new Stage 3 sets: `S1_S_*`, `S1_SW_*` (2011–2025), `S3_SW_*`,
  `S8_SWD_*` (2006–2025), four files each.
- **Code:**
  - shared code: `src/stage3_common.R`, `src/stage3_style.py`;
  - fitting: `src/stage3_fit.R`;
  - figures: `src/stage3_fig1_data.py`, `src/stage3_figures_1to3.py`,
    `src/stage3_figures_4_2026.py`;
  - summary: `src/stage3_summarize.py`;
  - software check: `src/stage3_shared_lag_check.R`.
- **Rebuild:** `STAGES=3 bash model_prediction/run_all`. Finished fits are skipped.
- **`MANIFEST.txt`:** every Stage 3 file, with size, timestamp and SHA-256. The Stage 1 and
  Stage 2 manifests are now out of date for `DEVIATIONS.md`, `run_all` and
  `src/write_manifest.py`, which changed in Stage 3. This is expected: each manifest records
  its own stage.
