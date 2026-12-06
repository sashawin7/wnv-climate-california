# Model Recommendations: Weekly County WNV Cases

Which model to use to predict `wnv_cases` for a county-week row of
`data/processed/ca_wnv_weather_weekly.csv`, using county, mean temperature, total precipitation,
specific humidity and their lags. This answers [B11 in OPEN_QUESTIONS.md](OPEN_QUESTIONS.md#b11--which-statistical-model).

The recommendation rests on three things: a review of the data, what earlier WNV studies used,
and a test of the candidate models on this dataset with leave-one-season-out cross-validation.
Checked November 2026 against the build of 2026-10-16 (CDPH file updated 2026-10-05).

## In short

- **Weather adds very little predictive skill on this data.** With county, temperature,
  precipitation and humidity at lags 0–16 weeks, the best model beats a plain county +
  week-of-year baseline by about 3% (Poisson deviance). Weather mainly encodes the seasonal cycle,
  and it doesn't predict whether a season will be big or small.
- **Recent case counts are the strongest predictor.** Cases from 4+ weeks earlier cut prediction
  error by 18%; from the last 4 weeks, by 25%. Once they're in, weather adds nothing. Whether the
  model may use them depends on what it's for ([Decision 1](#decisions-to-make)).
- **Recommended model: a negative binomial GAM** (`mgcv::bam` in R) with a log(population)
  offset, a county random effect, a smooth seasonal curve and, for forecasting, a smooth term for
  recent cases. It ties for the best out-of-sample score, gives a full count distribution
  (intervals, probabilities of ≥ 1 case), and its assumptions are met or can be handled (Section 4).
- **Add weather as a distributed-lag term (DLNM)** when the question is about weather. The fitted
  temperature curve is sensible (peak risk at 24–26 °C, 6–9 weeks before the report), but expect
  it to describe the seasonal pattern more than add prediction.
- **If the model may use weather inputs only, LightGBM is the most accurate.** With a Poisson loss
  and population offset it beats the seasonal baseline by 2.7%, against 0.7% for the GAM. Keep it
  as the comparison model either way.
- **Not needed:** zero-inflated or hurdle models. A negative binomial with county and season terms
  predicts the share of zeros almost exactly, in and out of sample.
- **Always report skill against the seasonal baseline,** with whole seasons hehld out. Forecasting
  challenges found simple historical baselines hard to beat, and that holds here too.

---

## 1. What the data look like

These facts decide which models are valid. Numbers are for 2006 week 1 to 2026 week 39 unless
noted.

| Feature | Value | What it means for the model |
|---|---|---|
| Rows | 62,814 county-weeks (58 counties) | Enough for a GAM or boosting; not for deep learning |
| Cases | 6,770 | |
| Zeros | 95.7% of rows | Needs a count model that allows many zeros |
| Mean, variance of weekly cases | 0.108, 0.82 | Variance 7.6× the mean: overdispersed, so Poisson is wrong |
| Weeks with cases | MMWR weeks 24–53 (3 cases earlier, ever) | Weeks 1–17 carry no information; fit on weeks 18–53 |
| Counties with no case ever | 8 (Alpine, Del Norte, Lassen, Mariposa, Plumas, San Benito, Sierra, Trinity) | County as a *fixed* effect breaks for these; use a random effect |
| Concentration | Top 11 counties have 81% of cases; Los Angeles alone 30% | Results are driven by a few counties |
| Year-to-year range | 106 (2010) to 801 (2014) cases | The hardest part to predict |
| Week 52/53 | 263 + 68 cases, a spike after the season has ended | Year-end catch-up reports (A2); no model can predict them |
| Weekly autocorrelation of cases (big counties) | r = 0.5–0.77 at lag 1; Fresno 0.15 | Rows are not independent |

**Weather is mostly a stand-in for the season.** Raw temperature is correlated with cases, peaking
8–10 weeks earlier (Spearman ρ = 0.28; humidity 0.17; precipitation −0.13). But when each county's
usual seasonal cycle is subtracted from both weather and cases, the correlation drops to almost
nothing at every lag from 0 to 20 weeks (|r| < 0.04). Unusually warm or humid weeks are not
followed by unusually many cases, at least not linearly. Summer-average anomalies don't track
season totals either (r ≈ 0.05 by county-year, 0.08 statewide).

**Collinearity.** Among in-season rows, `tavg` correlates 0.98–0.99 with `tmax` and `tmin` and
0.89 with `vpd`, and 0.61 with `sph`. Neighbouring lags are also correlated (`tavg` with its
4-week lag: 0.76). Use one temperature variable, and model the lags jointly rather than as
separate regressors. Once the seasonal cycle is removed, the three requested variables are only
weakly correlated (0.14–0.29), so they can enter together.

**Precipitation** is 0 in 65% of summer weeks and heavily skewed. `log1p(prcp_total)` works
better than the raw total.

## 2. What earlier studies used

| Study | Data | Model | Relevant finding |
|---|---|---|---|
| [Parker et al. 2024, *PLOS NTD*](https://pmc.ncbi.nlm.nih.gov/articles/PMC11226093/) | CDPH cases, 11 high-burden CA counties, 2017–2022, **monthly** | Zero-inflated NB; NB GEE with AR(1); month and county factors; weather lagged 1 month | IRR ≈ 1.05 per °F. GEE predicted peaks better; ZINB fit winter zeros but did worse in the season. Monthly counts used "to remove inconsistent lags in reporting" |
| [Holcomb et al. 2023, *Parasites & Vectors*](https://vtechworks.lib.vt.edu/items/35f5a0cd-9734-4d12-aff0-bd3c9e1c6e36/full); [Harp et al. 2025](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12020065/) | CDC WNV forecasting challenges, US counties, yearly | Many teams' models vs a NB baseline fitted to each county's past counts | **The historical baseline scored as well as or better than complex models.** Climate data helped somewhat; mosquito and land-use data did not |
| [ArboMAP (Davis, Wimberly et al.); Nekorchuk et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10766066/) | US counties, **weekly** | Binomial GAM in `mgcv::bam`, weather as smooth distributed lags over 151–181 days, plus mosquito infection rates | The closest published design to ours. A South Dakota validation reached AUC 0.85 ([PubMed 35972761](https://www.pubmed.gov/35972761/)) |
| [Gasparrini et al. 2017, *Biometrics*](https://researchonline.lshtm.ac.uk/id/eprint/3429699) | Method | Penalized distributed lag non-linear models in `mgcv` | Smoothing penalties choose the shape of the lag curve, so lags needn't be picked in advance |
| [Shocket et al. 2020, *eLife*](https://elifesciences.org/articles/58511.pdf) | US counties; lab trait data | Thermal performance models | **WNV transmission peaks at about 24 °C and falls at higher temperatures.** Temperature must enter nonlinearly |
| [Reisen et al. 2006, *J Med Entomol*](https://bioone.org/journals/journal-of-medical-entomology/volume-43/issue-2/0022-2585(2006)043[0309:EOTOTT]2.0.CO;2/Effects-of-Temperature-on-the-Transmission-of-West-Nile-Virus/10.1603/0022-2585(2006)043[0309:EOTOTT]2.0.CO;2.full) | *Culex tarsalis*, California | Lab degree-day model | Virus development stops below 14.3 °C and needs 109 degree-days. Used in California's response plan |
| [Paull et al. 2017, *Proc R Soc B*](https://doi.org/10.1098/rspb.2016.2078) | US states, 15 years | Regression on drought, temperature, prior immunity | Drought and **prior-year epidemics** (immunity) drive year-to-year size more than temperature does |
| [Wimberly et al. 2014, *AJTMH*](https://pmc.ncbi.nlm.nih.gov/articles/PMC4183387/) | US regions | Yearly anomalies | Effects of temperature and precipitation anomalies differ by region |
| [Keyel et al. 2019, *PLOS ONE*](https://pmc.ncbi.nlm.nih.gov/articles/PMC6546252) | NY and CT | Random forest, leave-one-year-out CV | Climate improved county-level prediction of human cases; still over- and under-predicted |
| [Lowe et al. 2021, *Lancet Planet Health*](https://core.ac.uk/download/417953992.pdf) | Dengue, Brazil | Bayesian spatiotemporal DLNM (INLA) | A possible later extension: borrows strength between neighbouring areas |

Three lessons from these studies:

1. **Count model:** negative binomial with a population offset is the standard. Zero inflation is
   used sometimes, but didn't help predictions in the California study.
2. **Weather lags:** the delays add up along the chain from weather to mosquito to infection to
   report (OPEN_QUESTIONS B3). Studies that let the data choose the lag shape (ArboMAP, DLNMs)
   use windows of 5–6 months. Temperature effects are nonlinear and peak around 24 °C.
3. **Validation:** hold out whole years, and always compare against a historical baseline.

## 3. Models tested on this data

**Set-up.** Leave-one-season-out cross-validation over 2006–2025: each season in turn is held
out, the model is fitted to the other 19, and the held-out season is predicted. Rows are MMWR
weeks 18–53 (40,832 held-out county-weeks, 6,515 cases). 2026 is left out because its season is
incomplete. All models use a log(population) offset.

Weather inputs are lags 0–16 weeks of `tavg`, `sph` (g/kg) and `log1p(prcp_total)`. "Cases 4+
weeks earlier" is log(1 + cases in weeks *t*−7 to *t*−4), which would be known 4 weeks ahead.
"1+ weeks earlier" uses weeks *t*−4 to *t*−1.

**Scores** (lower is better for the first three). Poisson deviance and NB log score are per
county-week. The last two columns measure whether the model gets the **size of each season** right
(correlation of log statewide totals across the 20 held-out years) and **timing within the
season** (correlation of statewide weekly totals, averaged over years).

| Model | Inputs | Poisson deviance | NB log score | MAE | Season size r | Weekly timing r |
|---|---|---|---|---|---|---|
| Historical mean | County × week-of-year mean incidence | 0.752 | — | 0.211 | −0.63 | 0.78 |
| **GAM: seasonal baseline** | County + week of year | 0.493 | 0.2450 | 0.214 | −0.62 | 0.77 |
| GAM: + weather DLNM | + temp, humidity, precip lags 0–16 | 0.489 | 0.2455 | 0.211 | 0.00 | 0.78 |
| LightGBM: seasonal baseline | County + week of year | 0.490 | — | 0.214 | −0.63 | 0.78 |
| LightGBM: weather only | County + weather lags (no week) | 0.485 | — | 0.206 | −0.01 | 0.78 |
| LightGBM: + weather | County + week + weather lags | 0.477 | — | 0.204 | −0.02 | 0.79 |
| LightGBM: + weather + last season | + previous season's incidence | 0.469 | — | 0.200 | 0.23 | 0.79 |
| GAM: season + cases 4+ wk earlier | No weather | 0.404 | 0.2367 | 0.186 | 0.91 | 0.77 |
| GAM: + weather DLNM + cases 4+ wk earlier | | 0.406 | 0.2374 | 0.185 | 0.85 | 0.78 |
| LightGBM: + weather + cases 4+ wk earlier | | 0.404 | — | 0.182 | 0.78 | 0.78 |
| LightGBM: + weather + cases 1+ wk earlier | | 0.370 | — | 0.170 | 0.93 | 0.80 |

The negative season-size correlations of the baselines are an artefact of leaving a year out: a
held-out big year makes the training years look smaller, and the reverse, so the prediction moves
the wrong way. A model with no year-specific information should be read as r ≈ 0.

**What the scores show:**

1. **Weather adds very little beyond county and season.** The weather DLNM improves the GAM's
   deviance by 0.7% and makes its log score slightly worse. LightGBM gains 2.7%. The weather-only
   LightGBM model (no week-of-year term) does as well as the seasonal baseline, which shows the
   weather is mainly encoding the season.
2. **Weather does not predict how big a season will be.** All models built from weather alone
   have season-size correlations of about 0. They predicted 2014 (801 cases) at about 365 and 2025
   (117 cases) at about 360.
3. **Recent cases are the strongest predictor.** Cases from 4+ weeks earlier cut deviance by 18%
   and bring season-size correlation to 0.91. Cases from the last 4 weeks cut it by 25%.
4. **Weather adds nothing once recent cases are in.** Adding the weather DLNM to the GAM with
   4-week cases makes it slightly worse (deviance 0.404 → 0.406, log score 0.2367 → 0.2374).
   LightGBM with weather and 4-week cases (0.404) ties the GAM without weather.
5. **GAM and LightGBM perform about the same.** LightGBM is slightly better with weather inputs
   (0.477 vs 0.489), probably because it picks up interactions such as weather × county. The two
   tie once recent cases are added.
6. **Year-end weeks are unpredictable.** Weeks 52–53 have the same deviance under every model
   (about 1,450), consistent with catch-up reporting (A2).

**The weather effects the GAM finds are biologically sensible, even if they add little to
prediction.** In the full-data fit:

- **Temperature (significant):** risk rises from 12 °C to a peak at 24–26 °C, then falls. A
  sustained 28 °C is lower risk than 24 °C, and 30 °C is about as risky as 20 °C. This matches the
  24 °C optimum in Shocket et al. 2020.
- **Timing:** the lag curve peaks 6–9 weeks before the report week. A +5 °C week at lag 7 raises
  risk by about 10%.
- **Precipitation:** significant (p < 0.001).
- **Humidity:** not significant once temperature is in (p = 0.11–0.39).

The temperature effect is nearly confounded with the seasonal curve (concurvity 0.90), so it
shouldn't be read as a precise causal estimate.

## 4. Assumptions of the recommended model, checked

Checked on the negative binomial GAM with weather DLNM (full-data fit leaving out 2014) and on
the cross-validated predictions.

| Assumption | Met? | Evidence | If not, what to do |
|---|---|---|---|
| Outcome is a non-negative count | Yes | `wnv_cases` is an integer ≥ 0 | |
| Variance follows the negative binomial (μ + μ²/θ) | Yes | θ = 0.38–0.43, strong overdispersion. Expected vs observed counts: 0s 36,333 vs 36,362; 1s 1,438 vs 1,358; 2s 430 vs 453; 3s 196 vs 206 | The largest weeks are slightly underpredicted (≥ 10 cases: 68 expected vs 82 observed). Acceptable; note it |
| No excess zeros | Yes | Expected zeros match observed within 0.1%. Out of sample, predicted share of zeros 93.6% vs 93.65% observed | No zero-inflation needed |
| Correct functional form | Yes | Smooth terms; temperature response is unimodal, which a linear term would miss | Keep splines; don't use linear lag terms |
| Rows independent given the predictors | **No**, without a recent-cases term | Residual lag-1 autocorrelation 0.13 pooled over 8 high-burden counties; 0.17–0.27 in Los Angeles, Kern, Riverside and Orange | For forecasting, add the recent-cases term. For confidence intervals on weather effects, resample whole seasons (block bootstrap by year) |
| Population offset is right | Yes, with the county effect | Across counties, cases scale with population^0.79 (95% CI 0.76–0.82), not 1:1. The county random effect absorbs this; the offset then only handles population change within a county | Don't drop the county term. Sensitivity check: replace the offset with `s(log_pop)` |
| Weather terms are separable from the season | **Partly** | Concurvity of the temperature term with the other terms is 0.90 | Fine for prediction. Don't treat the temperature curve as a precise causal estimate; report it with a model without `s(week)` as a sensitivity check |
| County random effects roughly normal | Not checked | 58 counties; the 8 zero-case counties get very low fitted rates (largest weekly mean 0.006) | Check a Q–Q plot of the county effects |
| Seasons are comparable (for cross-validation) | Can't test fully | Reporting may have changed over time (L2), e.g. in 2020 | Plot residuals by year; keep 2026 as a separate final test |
| Predictors known at prediction time | Depends on use | Same-week weather (lag 0) and recent cases aren't known in advance | For an *h*-week-ahead forecast, use only weather lags ≥ *h* and cases lagged ≥ *h* (the cross-validation above used weather lags from 0, which slightly flatters weather in the 4-week models) |

**Resources** are covered in [Resources](#resources): everything needed is installed except
LightGBM, which is a one-line install.

## 5. Recommended specification

**Data preparation**

1. From the full weekly table, sorted by county and week, build lags 0–16 of `tavg`,
   `sph × 1000` (g/kg) and `log1p(prcp_total)` by shifting within each county. The existing
   `*_lag<k>` columns only go to 8 weeks.
2. For forecasting *h* weeks ahead, build `roll_h = log1p(cases in weeks t−h−3 … t−h)` within
   each county.
3. Fit on MMWR weeks 18–53 of 2006–2025. Weeks 1–17 had 3 cases in 20 years; predict them as 0.

**Model** (R, `mgcv`)

```r
library(mgcv)
lagmat <- function(d, v) as.matrix(d[, sprintf("%s_L%02d", v, 0:16)])
dat <- as.list(d)
dat$Tm <- lagmat(d, "tavg"); dat$Sm <- lagmat(d, "sph_g"); dat$Pm <- lagmat(d, "lprcp")
# one copy of the lag matrix per term; mgcv's identifiability check fails if they share one
dat$L1 <- dat$L2 <- dat$L3 <- matrix(0:16, nrow(d), 17, byrow = TRUE)

fit <- bam(wnv_cases ~ offset(log_pop)
             + s(county, bs = "re")         # county level, shrunk toward the state mean
             + s(week, k = 12)              # seasonal curve
             + te(Tm, L1, k = c(5, 5))      # temperature: exposure x lag surface
             + te(Sm, L2, k = c(5, 5))      # specific humidity
             + te(Pm, L3, k = c(4, 5))      # log(1 + precipitation)
             + s(roll_h, k = 4),            # recent cases (forecasting only)
           family = nb(), data = dat, method = "fREML",
           discrete = TRUE, nthreads = 8)
```

`county` must be a factor and `week` numeric. Each `te(matrix, lag matrix)` term is summed across
its 17 columns, which is how `mgcv` fits a penalized distributed lag non-linear model (Gasparrini
et al. 2017).

**Comparison model** (Python, LightGBM)

- `objective = "poisson"`, with `init_score = log_pop + log(training cases / training
  population)`. Without the second part the boosting starts far from the data and doesn't
  converge.
- Inputs: county (categorical), week, the 51 lag columns, and optionally the recent-cases term.
- Settings used here: learning rate 0.03, 500 rounds, 15 leaves, at least 100 rows per leaf,
  feature fraction 0.7, bagging 0.8, L2 penalty 1.
- These weren't tuned. If tuning, do it inside each training fold (nested), never on the held-out
  season.

**Validation**

1. Leave one season out over 2006–2025, as in Section 3.
2. Report Poisson deviance, NB log score, MAE, season-total calibration and within-season timing,
   always next to the seasonal baseline.
3. Report skill separately for the 11 high-burden counties.
4. Final check: predict 2026 with a model fitted on 2006–2025, after the last few incomplete
   weeks are dropped (A6).

**Sensitivity analyses:** without weeks 52–53 (B2); monthly counts (B4); `s(log_pop)` instead of
the offset; and no `s(week)` term, to see how much of the weather effect is seasonal.

## 6. Models not recommended

| Model | Why not |
|---|---|
| Poisson GLM | Variance is 7.6× the mean. Prediction intervals would be far too narrow |
| Zero-inflated or hurdle NB | The NB already predicts the zeros (Section 4). It adds a second set of parameters to estimate and interpret, and in Parker et al. 2024 it did worse in the season |
| NB GEE with AR(1) (Parker et al.) | Good for population-average coefficients with robust standard errors. But it has no likelihood, so no predictive distribution, AIC or log score, and `statsmodels` GEE can't fit smooth lag surfaces. Its job here is inference, not prediction |
| County as a fixed effect | The 8 counties with no cases have estimates of −∞, so the fit fails to converge. A random effect shrinks them toward the state mean instead |
| Year fixed or random effects | A new year's effect is unknown when predicting it, so the model would fall back to the average year. Fine for explaining past years, useless for predicting new ones. Use prior-season incidence or recent cases instead |
| Separate regressors for each lag (`tavg_lag1` … `tavg_lag8`) | Neighbouring lags are highly correlated (r ≈ 0.7–0.8), so coefficients swing in sign and size. The distributed-lag term estimates one smooth lag curve instead |
| Random forest | Squared-error loss doesn't respect counts or population. LightGBM with a Poisson loss and an offset does the same job better |
| LSTM or other deep learning | 20 seasons and 6,770 cases are far too few. Forecasting challenges found complex models no better than simple ones |
| Spatiotemporal Bayesian model (INLA, BYM2) | A sensible later step: it would borrow strength between neighbouring counties. Not now: INLA isn't installed, it needs a county adjacency graph, and it fits more slowly. Try it if residuals show clear spatial structure |
| Random k-fold cross-validation | Rows from the same season share a year effect and are autocorrelated, so random folds leak information and overstate skill. Hold out whole seasons |

## Decisions to make

**1. Can the model use recent case counts?** This is the biggest choice, and it depends on what
the model is for.

| Purpose | Lagged cases | Use |
|---|---|---|
| Measure how weather relates to cases | No: they sit on the causal path and absorb the weather effect | Model without AR terms; report exposure–lag curves |
| Forecast cases *h* weeks ahead | Yes, lagged at least *h* weeks (only data that would exist at forecast time) | Model with `roll_h` (Section 5), and weather lags ≥ *h* |
| Predict the season before it starts | Only last season's total | Model with `prev_inc` |

A reasonable default is to fit both: the weather-only model for the climate question and the
4-week-ahead model for prediction, reporting each against the seasonal baseline.

**2. Year-end catch-up cases (B2).** No model predicts weeks 52–53 any better than another: their
deviance is the same (about 1,440–1,460) for every model, 7–10% of the total. Fit with and without weeks 52–53 as a sensitivity check. Dropping them is the
cleaner choice for the weather question.

**3. Weekly vs monthly (B4).** The weekly model works: the NB fits the counts well, and the
seasonal timing is predicted at r ≈ 0.78–0.80. Monthly counts would reduce reporting noise but
cut the data to a quarter. Keep weekly as the main analysis; a monthly refit is a cheap
robustness check against Parker et al. 2024.

**4. Which counties (B5).** Keep all 58 in the fit: the county random effect handles the
zero-case counties, and their predictions stay near zero (largest fitted weekly mean 0.006).
Report skill separately for the 11 high-burden counties, since they drive the totals.

## Resources

What the recommended work needs, and what this machine has (checked November 2026):

| Need | Status |
|---|---|
| R with `mgcv` | R 4.6.0 with `mgcv`, `data.table`, `MASS`, `lme4`, `ggplot2` already installed |
| Time to fit the main GAM | 1–2 minutes with `bam(..., discrete = TRUE, nthreads = 12)`; 10 minutes without `discrete`. Adding the recent-cases term cuts it to about 30 s. Leave-one-season-out cross-validation is 20 fits per model, so 10–40 minutes. Fit one model at a time with many threads: three 4-thread fits in parallel were slower overall |
| Memory | Under 1 GB per fit; the machine has 15 GB and 14 cores |
| LightGBM | Not in `requirements.txt`. `pip install lightgbm` (4.x); a full 20-fold run of six models takes a few minutes |
| `dlnm` R package | Optional, for plotting exposure–lag surfaces. Not installed (`install.packages("dlnm")`) |
| Python-only alternative | `statsmodels` can fit an NB GLM with spline bases, but it has no smoothing penalties or random effects, so lag curves have to be chosen by hand. Use R for the GAM |
| Data | Everything needed is in the processed table. Lags beyond 8 weeks have to be built by shifting within county. The table starts at 2006 week 1, so 16-week lags exist from week 17 onward, before the fitting window starts |

The cross-validation scripts behind Section 3 are not in the repository yet. They were run from a
scratch folder and can be added as `src/model_cv.R` and `src/model_cv_gbm.py` if wanted.
