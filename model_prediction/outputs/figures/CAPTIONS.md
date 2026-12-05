# Figure captions and takeaways

Each figure is saved as PNG (300 dpi) and SVG in this folder. All figures are 16:9 and use
a colourblind-safe blue/orange pair, with text in black or grey.

**Model names used in the figures:**
- **S** (season only): the county and the time of year.
- **W** (weather only): the county and weather.
- **SW** (season + weather): both. SW is the main model.

**Caveat for every chart that shows a weather model (Figures 2–4 and the 2026 chart):**
an overnight check found that the software may not have modelled precipitation
exactly as specified (DEVIATIONS.md D20; Stage 3 REPORT.md). Temperature and humidity
look unaffected. Until that is resolved, read the weather-model results as provisional.

---

## Figure 1. Is it just seasonality? (`fig1_seasonality`)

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
90% prediction bands from 1,000 simulations. The S band is too narrow (it contained 79% of
statewide weeks across all 20 seasons, where 90% was the target); the SW band contained
88%. Each panel has its own vertical scale.

**Takeaway:** Both models predict roughly the same average-sized season every year. They
get the timing roughly right but badly under-predict the big year (2014: 694 observed,
about 240–250 predicted) and over-predict the small one (2025: 86 observed, about
280–300 predicted). Adding weather does not fix this.

## Figure 3. What adds predictive skill? (`fig3_skill_vs_baseline`)

**Title on slide:** No weather model reliably beat the season-only baseline

**Caption:** Average improvement in log score over the season-only model S, across 20
held-out seasons, with 95% bootstrap intervals (resampling seasons). Zero (black line)
means exactly as good as S; left of zero means worse. The top axis shows the same numbers
as the percentage change in probability the model gave to what actually happened, per
county-week. The right-hand column counts the seasons in which each model beat S.

**Takeaway:** Every weather model scored at or below the season-only model. For four of the
five, including the main model SW, the whole interval lies below zero. The differences are
tiny (well under 1%), so weather added nothing measurable beyond the seasonal pattern.

## Figure 4 (paper or backup). How predicted risk changes with weather and lag (`fig4_exposure_lag_response`)

**Title on slide:** The main model links warm weeks to higher risk 1-2 months later

**Caption:** What the main model (SW, fitted on all 2006–2025 on-season weeks) learned about
each weather variable, with the county and seasonal curve held fixed. Top row: the rate
ratio of predicted cases if temperature or humidity stayed at one value for all 17 weeks
(lags 0–16), against its median (19.0 °C; 6.5 g/kg). Bottom row: the rate ratio when a
single week is at the 90th percentile (26.0 °C; 8.6 g/kg) and all other weeks are at the
median, by how many weeks earlier that week was. Shading shows approximate 95% intervals.
The precipitation panels are not shown: a software issue in how the model stores the
precipitation surface makes its curve unreliable (DEVIATIONS.md D20).

**Takeaway:** The model learned a plausible temperature effect: sustained weekly means of
about 22–28 °C go with several times more predicted cases than 19 °C, and a single hot week
matters most 5–9 weeks later (about +20%). Humidity effects are small. These shapes are
what the model fitted, but they did not make its predictions of unseen seasons any better
than the seasonal pattern alone (Figure 3).

## Extra chart. The 2026 final test (`fig_2026_test`)

**Title on slide:** Early 2026: weather added little to the season-only forecast

**Caption:** Left: observed statewide weekly cases in 2026 (black) and the predictions of S
(orange) and SW (blue), with 90% bands, for weeks 22–35 (June to August). All models were
refitted on 2006–2025 and scored once on 2026. Weeks 36–39, the last four in the CDPH file,
were excluded because late reports were still arriving. Right: each model's 2026 gain over
S (blue diamond) against its gains in the 20 held-out seasons (filled grey dots). Hollow
dots re-score the held-out seasons over weeks 22–35 only, so they cover the same part of
the season as 2026 (extra context, not pre-specified).

**Takeaway:** In early 2026 the season-only model predicted the statewide count almost
exactly (82 predicted, 84 observed), and SW scored the same as S (gain +0.0001). Every
model's 2026 result sits inside the range of past seasons. This covers the early season
only, before the usual peak (median peak week 39).
