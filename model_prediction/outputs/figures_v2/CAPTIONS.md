# Figure captions and takeaways (corrected run)

These are the **main figures**. They come from the corrected run (DEVIATIONS.md D21), in
which each weather term has its own identical copy of the lag matrix. The model on paper is
unchanged. The original figures in `outputs/figures/` are kept for comparison.

Each figure is saved as PNG (300 dpi) and SVG in this folder. All are 16:9 and use a
colourblind-safe blue/orange pair, with text in black or grey.

**Model names used in the figures:**
- **S** (season only): the county and the time of year.
- **W** (weather only): the county and weather.
- **SW** (season + weather): both. SW is the main model.

The season-only model S has no weather term, so it was not refitted. Its results are the
same as in the original run.

---

## Figure 1. Is it just seasonality? (`fig1_seasonality`)

**Unchanged.** This figure uses no model, so the file is a byte-for-byte copy of the
Stage 3 file.

**Title on slide:** Weather's link with cases comes from the shared seasonal pattern

**Caption:** Correlation between weekly WNV incidence and temperature, humidity and
precipitation from 0 to 16 weeks earlier, in the 11 highest-burden counties (on-season
weeks 22–44, 2006–2025). Orange: raw correlations. Blue: correlations after removing each
county's normal seasonal pattern from both weather and cases. Lines are the average of the
11 county correlations; shading covers the middle half of counties.

**Takeaway:** Weather and cases move together (raw correlations up to about 0.28 for
temperature 6–10 weeks earlier), but only because both follow the calendar. Once the
normal seasonal pattern is removed, every correlation is close to zero.

## Figure 2. How well does it predict? (`fig2_heldout_predictions`)

**Title on slide:** Both models get the shape of the season right, but not its size

**Caption:** Observed (black) and predicted statewide weekly cases for the largest season
(2014), two typical seasons (2006, 2019) and one of the smallest (2025). Each season was
predicted by models fitted to the other 19 seasons. Blue: SW; orange: S. Shaded bands are
90% prediction bands from 1,000 simulations. Both bands are too narrow: each contained 79%
of statewide weeks across all 20 seasons, where 90% was the target. Each panel has its own
vertical scale.

**Takeaway:** Both models predict roughly the same average-sized season every year. They get
the timing roughly right, but they badly under-predict the big year and over-predict the
small one:
- **2014:** 694 observed; 239 predicted by S and 300 by SW;
- **2025:** 86 observed; 278 predicted by S and 304 by SW.

Adding weather does not fix this.

## Figure 3. What adds predictive skill? (`fig3_skill_vs_baseline`)

**Title on slide:** No weather model beat the season-only baseline

**Caption:** Average improvement in log score over the season-only model S, across 20
held-out seasons, with 95% bootstrap intervals (resampling seasons). Zero (black line)
means exactly as good as S; left of zero means worse. The top axis shows the same numbers
as the percentage change in probability the model gave to what actually happened, per
county-week. The right-hand column counts the seasons in which each model beat S.

**Takeaway:**
- Every weather model scored at or slightly below S, and none was reliably better.
- The main model SW was 0.21% worse per county-week, with an interval of −0.46% to +0.03%.
- Two of the reduced models, without temperature and without precipitation, had intervals
  just below zero.
- The differences are tiny (well under 1%), so weather added nothing measurable beyond the
  seasonal pattern.

## Figure 4 (paper or backup). How predicted risk changes with weather and lag (`fig4_exposure_lag_response`)

**Title on slide:** Warm weeks 1-2 months and wet weeks 3-4 months earlier raise risk

**Caption:** What the main model (SW, fitted on all 2006–2025 on-season weeks) learned about
each weather variable, with the county and seasonal curve held fixed.
- **Top row:** the rate ratio of predicted cases if the variable stayed at one value for all
  17 weeks (lags 0–16), against its median (19.0 °C; 6.5 g/kg; 0 mm).
- **Bottom row:** the rate ratio when a single week is at the 90th percentile (26.0 °C;
  8.6 g/kg; 15.7 mm) and all other weeks are at the median, by how many weeks earlier that
  week was.

Shading shows approximate 95% intervals. The precipitation axis uses a log(1 + mm) scale.
These precipitation panels could not be drawn in the original run (D20).

**Takeaway:**
- **Temperature:** sustained weekly means of about 22–28 °C go with 3–4 times more predicted
  cases than 19 °C. A single hot week matters most 5–9 weeks later (about +20%).
- **Humidity:** effects are small (within about ±5% for one week).
- **Precipitation:** a single wet week (about 16 mm) goes with about 10–24% more predicted
  cases 11–16 weeks later. Its effect over the previous 0–8 weeks is unclear.
- **Sustained rain:** the model also links rain of up to about 10 mm a week, every week, to
  more cases. It shows a sharp fall for sustained heavy rain (over about 20 mm every week),
  but summers like that are rare in the data, so that part is extrapolation with very wide
  intervals.

These are the shapes the model fitted, but they did not make its predictions of unseen
seasons any better than the seasonal pattern alone (Figure 3).

## Extra chart. The 2026 final test (`fig_2026_test`)

**Title on slide:** Early 2026: weather helped slightly, within the range of past seasons

**Caption:**
- **Left:** observed statewide weekly cases in 2026 (black) and the predictions of S
  (orange) and SW (blue), with 90% bands, for weeks 22–35 (June to August). All models were
  fitted on 2006–2025 and scored once on 2026. Weeks 36–39, the last four in the CDPH file,
  were excluded because late reports were still arriving.
- **Right:** each model's 2026 gain over S (blue diamond) against its gains in the 20
  held-out seasons (filled grey dots). Hollow dots re-score the held-out seasons over
  weeks 22–35 only, so they cover the same part of the season as 2026. This is extra
  context and was not pre-specified.

**Takeaway:**
- In early 2026, S and SW both predicted the statewide count almost exactly (82 and 81
  predicted, 84 observed).
- SW scored slightly better than S (gain +0.0036, about 0.36% more probability per
  county-week). That beats 16 of the 20 past seasons' gains, but it is inside their range.
- One season and 14 weeks is a small test, and it covers the early season only, before
  the usual peak (median peak week 39).

## Figure 5 (descriptive, not pre-specified). Does adding weather improve the predicted season shape? (`fig5b_slide`; paper/backup version `fig5_absolute_scores`)

**Not pre-specified (D22).** Requested after the results were seen. It uses only the
existing held-out predictions; nothing was refitted, and no decision rule (R1–R4) or check
uses it. Data: `outputs/figure5_v2/fig5_season_scores.csv`.

The first version (dots by season, ordered by season size, with a log-score panel) is kept
unchanged as `fig5_absolute_scores_v1` and `fig5b_slide_v1`.

**Title on slide:** Adding weather doesn't consistently improve the predicted season shape

**What is plotted:** the weekly statewide correlation. For each model and held-out season,
predicted means and observed cases are summed over the 58 counties for each of weeks 22–44.
The value is the Pearson correlation between the two 23-week series. Each season was
predicted by models fitted to the other 19 seasons.

**Caption (slide, `fig5b_slide`):** one dot per held-out season (2006–2025), labelled with
its year:
- **x-axis:** S's correlation (season only);
- **y-axis:** SW's correlation (season + weather).

Both axes run from 0.55 to 1.00.

**Caption (paper/backup, `fig5_absolute_scores`):** the same design in two square panels
with identical axes:
- **Panel A:** SW against S, as on the slide;
- **Panel B:** W (weather only) against S.

**How to read the diagonal:** the grey dashed line is y = x, where both models track the
season's weekly shape equally well.
- A dot above the line is a season where the weather model's predicted shape matched the
  observed one better than S's ("weather helped").
- A dot below the line is a season where it matched worse ("weather hurt").
- The distance from the line shows how much better or worse.

**Counting rule:** a season counts as "above the line" only if the weather model's
correlation is higher than S's and the two differ when rounded to 2 decimals. Seasons equal
to 2 decimals are counted separately.

**Takeaway:**
- **SW vs S:** SW was above the line in 7 of 20 seasons, below it in 9, and equal to
  2 decimals in 4 (2009, 2014, 2015, 2021). Median correlation: S 0.85, SW 0.82.
- **W vs S:** W was above the line in 10 of 20 seasons, below it in 9, and equal to
  2 decimals in 1 (2014). Median correlation: S 0.85, W 0.82.
- **No consistent improvement:** the dots fall on both sides of the line. Weather improved
  the shape in some seasons (for example 2012, 2020, 2006) and worsened it in others (for
  example 2017, 2010, 2022).
- **Why every correlation is high:** cases rise in summer and fall in autumn every year,
  and every model reproduces this shared seasonal shape, which S already captures. So a
  high correlation says little about weather.
- **What correlation leaves out:** it ignores the size of the season, which is where all
  models fail (Figure 2).

## Figure 6 (descriptive, not pre-specified). Per-season log scores: S vs SW and S vs W (`fig6_slide`; paper/backup version `fig6_absolute_scores`)

**Not pre-specified (D23).** Requested after the results were seen, as a complement to
Figure 3 in the same metric. It uses only the existing per-season held-out log scores
(`outputs/stage2_v2/season_scores.csv`); nothing was refitted, and no decision rule
(R1–R4) or check uses it. These values were checked to reproduce R1 and R3 exactly. Data:
`outputs/figure6_v2/`.

**Title on slide:** Weather changes the score far less than the seasons differ from each
other

**What is plotted:** one dot per held-out season (2006–2025), labelled with its year. Each
dot shows the mean log score per county-week in that season: the log of the probability
the model gave to the observed count, averaged over the season's county-weeks. Log scores
are negative, and **closer to 0 is better**.
- **x-axis:** S (season only).
- **y-axis:** SW (season + weather) on the slide and in paper Panel A; W (weather only) in
  paper Panel B.

Both axes run from −0.50 to −0.15 in both versions. Each season was predicted by models
fitted to the other 19.

**How to read the diagonal:** the grey dashed line is y = x, equal performance.
- A dot above the line is a season where the weather model gave more probability to what
  actually happened than S ("weather helped").
- A dot below the line is a season where it gave less ("weather hurt").
- Position along the line shows how hard the season was to predict.
- Distance from the line shows the effect of adding weather.

Five small seasons (2011, 2020, 2021, 2024, 2025) sit almost on top of each other near
−0.20, so their labels mark the group rather than single dots.

**Takeaway:**
- **SW vs S:** SW was above the line in 8 of 20 seasons. Mean difference −0.0021 per
  county-week, the R1 gain shown in Figure 3.
- **W vs S:** W was above the line in 8 of 20 seasons. Mean difference −0.0031, the R3
  gain.
- **The seasons differ far more than the models:**
  - S's per-season score ranges from −0.477 (2014, the largest season) to −0.177 (2009), a
    spread of 0.30.
  - The largest single-season difference between SW and S is 0.014 (2008, SW worse), about
    one-twentieth of that spread.
  - For W the largest difference is 0.025 (2008).
  - So every dot sits close to the diagonal. Which season it is matters far more than
    whether weather is in the model.
- **Relation to Figure 3:** Figure 3 summarizes the same per-season differences as an
  average with a bootstrap interval. Figure 6 shows each season, and how small the
  differences are next to the season-to-season range.
