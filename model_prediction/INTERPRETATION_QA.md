# Interpreting the prediction study: questions and answers

Sources: `src/stage2_common.R` (model definitions), `outputs/stage3_v2/REPORT.md` (corrected
results, D21), `outputs/figures_v2/CAPTIONS.md`, `src/stage3_fig1_data.py`. All numbers are
from the corrected run (v2).

---

## 1. What is in the season-only model (S)?

S is a negative-binomial GAM fitted with `mgcv::bam` (fREML) to every county-week in the
on-season window (MMWR weeks 22–44) of the 19 training seasons:

```
cases ~ offset(log(population)) + s(county, bs = "re") + s(week, bs = "cr", k = 10)
family = nb()
```

| Component | What it does |
|---|---|
| `offset(log(population))` | Models cases as a *rate* per person, so a county with twice the population is expected to have twice the cases, all else equal. |
| `s(county, bs = "re")` | A random intercept per county: each of the 58 counties gets its own baseline level of risk (Kern and Stanislaus high, coastal counties low), shrunk toward the state average when a county has little data. |
| `s(week, k = 10)` | One smooth seasonal curve (cubic regression spline) over the week of the year, **shared by all counties**. It shifts every county's log rate up and down by the same amount in a given week. |
| Negative binomial | Allows more spread than Poisson (many zero weeks, occasional bursts). |

**What it does *not* contain:**
- **No past cases.** No lagged incidence, no autoregressive term, nothing from earlier weeks of
  the season being predicted. When S predicts week 38 of 2014, it does not know how many cases
  occurred in weeks 22–37 of 2014.
- **No year term.** Nothing distinguishes one year from another.

So yes, your second description is the right one: **S predicts the typical value for that
county and that week, learned from the other 19 seasons.** More precisely, it is a smoothed
version of that typical value (county level × common seasonal shape × population), not a raw
average of the 19 seasons. Its predicted shape is the same every year, and its predicted
season size changes only slightly from fold to fold, because:
- each fold leaves a different season out (leaving out 2014 lowers the average, so S predicts a
  *smaller* season exactly when the real season was big); and
- county populations change a little over time.

That is why S's predicted season totals are *negatively* correlated with the observed totals
(−0.75): it is the expected behaviour of a model with no year-specific information, not a
sign that S has learned something backwards.

A variant, S2, replaced the shared seasonal curve with county-specific seasonal curves
(`s(week, county, bs = "fs")`). Adding weather to that version did not help either.

**The weather models** add, for each of temperature (T), specific humidity (H) and
log(1 + precipitation) (P), a distributed-lag surface `te(X, lag)` over the weather of the
current week and the 16 weeks before (lags 0–16). W = county + weather (no week curve);
SW = county + week curve + weather (the main model); SW − T, SW − H, SW − P drop one variable.
None of the models use past cases.

---

## 2. How to interpret S doing as well as, or better than, the weather models

### "Weather does not help the prediction": fair

This is the robust result. It holds across every check that was run:
- main leave-one-season-out comparison (R1);
- each variable on its own (R2);
- weather instead of season (R3);
- CRPS instead of log score (S6);
- early and late periods (S5);
- forward-in-time testing (S1);
- weather anomalies instead of raw weather (S3);
- adding drought (S8).

No weather model was ever reliably better than S.

### "Weather actually hurts": only partly fair; say it carefully

- **Main analysis:** SW was 0.0021 worse per county-week (about 0.21% less probability given
  to what happened), with a 95% interval of [−0.0046, +0.0003]. The interval includes zero,
  so the correct reading is **"no measurable difference."**
- **Some secondary checks did come out reliably worse:**
  - forward-in-time (−0.0073 [−0.0132, −0.0021]);
  - anomalies (−0.0101);
  - county-specific timing (S2);
  - the 2015–2025 period.
- **The plausible mechanism for small losses is overfitting.** Each weather surface adds
  parameters, which are fitted to noise in the training seasons, so out-of-sample predictions
  get slightly noisier. This is the usual cost of adding uninformative predictors.
- **The size is tiny:** well under 1% per county-week, and about one-twentieth of the
  difference between an easy and a hard season (Figure 6).

Suggested wording: *"Adding weather did not improve prediction. In some tests it made
predictions slightly worse, consistent with the extra flexibility fitting noise. The losses are
small and not consistent across tests."*

### "Weather's effect is fully explained by the shared seasonal pattern": mostly fair for *predictive information at this scale*, but not as a causal statement

Your description is essentially right, but the mechanism is easier to state like this.
Decompose weather in a given county-week as:

```
weather(county, year, week) = climatology(county, week) + anomaly(county, year, week)
```

- **The climatology part** is the normal weather for that county at that time of year. It is
  almost completely determined by county and week, the same two things S already knows. So
  any information weather carries through its climatology is redundant with S. This is why
  W (weather, no calendar) scores about the same as S (calendar, no weather): weather can
  *stand in* for the calendar, because the calendar is mostly what weather is tracking.
- **The anomaly part** (this summer hotter or wetter than normal for this county) is the only
  thing weather could add beyond S. Figure 1 shows its correlation with case anomalies is
  about zero at every lag. The models that used it, directly (S3) or inside SW, did not
  predict better.

So: **the variance in incidence that weather "explains" is, in this data, the variance that is
already explained by county and week.** Weather adds no detectable predictive information
beyond that.

It is *not* a problem of the two being statistically inseparable. The concurvity check (C6)
was 0.10–0.23, well below the 0.8 limit, so the model could tell weather apart from the
seasonal curve. It simply found the extra part uninformative.

**What this does *not* show:**
1. **That weather has no causal effect on WNV.** Temperature drives mosquito development and
   viral replication. That biology happens *within* the seasonal cycle, and is the reason the
   seasonal cycle exists. The result says that **year-to-year departures** from normal weather,
   measured this way, did not predict departures from normal cases.
2. **That the fitted effects are zero.** Figure 4 shows plausible shapes, for example warm weeks
   5–9 weeks earlier going with more cases. They are just not strong or stable enough to
   improve predictions of new seasons.
3. **That other weather data would also fail.** Several things could hide a real signal:
   - **Spatial scale:** county averages blur local conditions in mosquito habitat.
   - **Outcome noise:** human cases are rare, delayed and under-reported, and the reporting
     delays are growing (C7).
   - **Unmodelled drivers:** bird immunity, mosquito control and immunity from earlier
     outbreaks probably drive season size more than weather does.
   - **Sample size:** with only 20 seasons, a modest year-level effect is hard to detect.
4. **That it holds for season size.** One hint goes the other way. W's predicted season totals
   are uncorrelated with the observed totals (−0.07), whereas S's are −0.75. Weather may carry a
   little information about season size, but far too little to change the scores.

**Bottom line:** at the county-week scale, with these data, weather's association with cases
is the seasonal association. Its predictive content is already captured by knowing the county
and the week, and the year-specific part of weather adds nothing measurable.

---

## 3. The figures

### Figure 1: "Weather's link with cases comes from the shared seasonal pattern"
(`outputs/figures_v2/fig1_seasonality.png`; no model involved)

**How it was made** (`src/stage3_fig1_data.py`):
1. **Data:** the 11 highest-burden counties, weeks 22–44, 2006–2025 (11 × 20 × 23 = 5,060
   county-weeks). Precipitation is on a log(1 + mm) scale.
2. **Lags:** for each county-week, the weekly incidence was paired with each weather variable
   from *L* weeks earlier, for L = 0 to 16.
3. **Raw correlation (orange):** the Pearson correlation of incidence with lagged weather,
   computed separately in each county.
4. **Seasonal pattern removed (blue):** for each county, its 2006–2025 average for each week of
   the year was subtracted from both incidence and weather. This leaves anomalies, for example
   "2014 week 35 in Kern, compared with a normal week 35 in Kern". The anomalies were then
   correlated.
5. **Summary:** the line is the mean of the 11 county correlations. The shading is the middle
   half of counties (25th–75th percentile).

**Reading it:**
- **x-axis:** how many weeks before the case week the weather was measured.
- **Orange curves:**
  - **Temperature:** rises from about −0.08 at lag 0 to a plateau of about 0.28 at lags 6–10.
  - **Humidity:** peaks at about 0.21 near lag 10.
  - **Precipitation:** becomes more negative with lag, to about −0.16 at lag 15.
  - These are exactly what seasonality produces. Hot, humid weeks in July and August come
    6–10 weeks before the September case peak. Spring rain falls about 15 weeks before the
    peak, and the peak itself is dry. The near-zero or negative values at lag 0 also fit: by
    the time cases peak in late September, temperatures are already falling.
- **Blue curves:** within about ±0.05 of zero at every lag, for all three variables, with tight
  shading. Once both series are expressed as departures from normal, weather departures say
  essentially nothing about case departures.

**Connection:** this is the model-free version of the main result. It predicts that adding
weather to a model that already knows the seasonal pattern will not help, and Figure 3 confirms
that. One limit: these are linear, same-county, one-lag-at-a-time correlations. They would miss
a non-linear or cumulative effect, which is why the distributed-lag models were still worth
fitting.

### Figure 2: "Both models get the shape of the season right, but not its size"
(`outputs/figures_v2/fig2_heldout_predictions.png`)

**How it was made:**
1. **Training and prediction:** for each panel's year, S and SW were fitted to the other 19
   seasons and used to predict every county-week of the held-out year.
2. **Statewide totals:** predicted means were summed over the 58 counties for each week. These
   are the solid lines (orange S, blue SW). The black dots are the observed statewide cases.
3. **Bands:** 1,000 simulated seasons were drawn from each fitted model's negative-binomial
   distribution and summed statewide. The shaded band is the 5th–95th percentile of those
   draws, a 90% prediction band.
4. **Panels:** four seasons were chosen to cover the range: the largest (2014), two typical
   (2006, 2019) and one of the smallest (2025). Each panel has its own y-scale, so compare
   shapes rather than heights across panels.

**Reading it:**
- **Shape:** good. Both models rise from about week 28 and peak around weeks 36–39, as the
  observed data do. On average the predicted peak week was off by only 2–3 weeks.
- **Size:** poor. Predictions are about the same size every year (S about 240–280 cases):
  - **2014:** 694 observed; S predicted 239 and SW 300. Observed weeks sit far above both bands
    from week 35 on.
  - **2025:** 86 observed; S predicted 278 and SW 304. The observed values sit at or below the
    bottom of the bands.
  - **2006 and 2019:** the predictions look good because those seasons happened to be close to
    average.
- **SW vs S:** SW moves slightly in the right direction for 2014 (300 vs 239), but the wrong way
  for 2025 (304 vs 278). It is not a systematic fix.
- **Bands:** both are too narrow. Each held only 79% of statewide weeks across all 20 seasons,
  against a 90% target. The models do not allow for whole-season shifts up or down, because
  nothing in them varies by year. County-level probabilities were well calibrated (flat PIT),
  so the over-confidence comes from correlated errors that add up statewide, such as a big year
  being big everywhere.

**Connection:** this shows *where* the prediction problem lies. Timing is mostly the calendar,
and the calendar is easy. Season size is the hard part, and weather was the candidate to explain
it. It did not. This also explains why the log-score differences in Figure 3 are so small: most
of each model's score comes from the shared shape, which both models get equally right.

### Figure 3: "No weather model beat the season-only baseline"
(`outputs/figures_v2/fig3_skill_vs_baseline.png`)

**How it was made:**
1. **Log score:** for every held-out county-week, the log of the probability the model gave to
   the observed count. This is a proper score that rewards both accuracy and honest uncertainty.
2. **Season averages:** each model's log score was averaged over each held-out season's
   county-weeks, and S's average was subtracted, giving 20 per-season gains.
3. **Dot:** the mean of those 20 gains.
4. **Interval:** a 95% bootstrap interval from resampling the 20 seasons 10,000 times. Seasons
   are the unit of resampling, because county-weeks within a season are not independent.
5. **Top axis:** the same gain converted to the percentage change in probability, since
   exp(gain) − 1 ≈ gain for small gains.
6. **Right column:** the number of the 20 seasons in which the model's season score beat S's.

**Reading it:**
- **The black line at 0** means "exactly as good as S". The blue shaded area to the right means
  better than S.
- **SW (main model, bold):** −0.0021 [−0.0046, +0.0003]. Beat S in 8 of 20 seasons.
- **W:** −0.0031 [−0.0075, +0.0012]. Beat S in 8 of 20 seasons. Weather without the calendar does
  about as well as the calendar alone, which supports the climatology argument in §2.
- **SW without temperature and SW without precipitation:** intervals end at or just below zero.
  These are the "two lie entirely below it" in the subtitle: slightly but reliably worse than S.
- **SW without humidity:** closest to zero (−0.0003), and it beat S in 12 of 20 seasons. Humidity
  added the most noise.
- **No interval lies entirely above zero.** The pre-set rule R1 (SW's gain above zero with its
  interval above zero) fails.
- **Scale:** all effects are under 0.8% in probability per county-week, which is negligible.

**Note on reading the reduced models.** Each row is compared with S, not with SW. Removing a
variable from SW is tested separately (rule R2, vs SW): no single variable reliably helped.

**Connection:** this is the formal answer to the study question. It agrees with Figure 1
(weather anomalies are uncorrelated with case anomalies) and Figure 2 (weather does not fix
season size). The 2026 test was a small positive for SW (+0.0036), but it falls inside the
range of the past 20 seasons, so it does not change this conclusion.
