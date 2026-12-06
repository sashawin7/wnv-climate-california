# Stage 1 proposal: methods for forecasting weekly on-season WNV cases

**Status: APPROVED and FROZEN (2026-12-06).** Drafted 2026-11-28; the plan author's decisions
(2026-12-05) are in the table at the end and override the recommendations in §10. Frozen
together with `ANALYSIS_PLAN.md` (`ANALYSIS_PLAN_frozen_2026-12-06.md`, D9). These choices are
now as fixed as the plan: every later change is a numbered entry in `DEVIATIONS.md`. No
predictions or scores existed at the freeze; the only fits were timed test fits that recorded
time and convergence only (D1, D6, D8).

**How to read this.**
- §1 is the whole proposal in one table.
- §2 gives the facts from the data review that drive the choices
  (`outputs/stage1/data_review_log.txt`).
- §3–§9 follow items a–g of the Stage 1 instructions. Each says *what* is proposed, *why*,
  and *what else was considered*.
- §10 lists the open questions, each with a recommendation.

**Words used throughout.**
- **County-week:** one county in one MMWR week.
- **Training seasons:** the seasons a model learns from.
- **Held-out season:** the season it is scored on, which it never saw.
- **Gain:** the improvement in mean log score over S (positive = better).

---

## 1. The proposal in one table

| Item | Proposed | § |
|---|---|---|
| Recent-case inputs (all main models) | Known at week t − h: the county's own count that week; its 4-week sum (t−h−3 … t−h); the adjacent counties' 4-week sum; for G and L also the county's season-to-date total (weeks 18 … t−h) | 3.1 |
| **S** | As in `model_prediction`: `s(county, re) + s(week, cr, k=10)`, NB, `bam` | 3.2 |
| **G** | S + smooth terms for the four recent-case inputs (on the log(1 + count) scale) | 3.3 |
| **L** | LightGBM, Poisson loss with a log-population starting value. Settings fixed; the number of boosting rounds and an NB dispersion chosen by an inner cross-validation **inside the training seasons only** | 3.4 |
| **E**, **E3** | One NB centred on the equal-weight average of the members' means (½ each; ⅓ each), dispersion the geometric mean of the members' θ (Q13) | 3.5 |
| **H** | `surveillance::hhh4`, NegBin1. Endemic: county random intercept + population offset + 2 seasonal waves. Own-county autoregression: random intercept + 1 seasonal wave. Neighbours: adjacent counties, weights shared out equally, 1 seasonal wave | 3.6 |
| Weather variants | G+W: penalized DLNM surfaces over lags h–16, one lag-matrix copy per term. L+W: the raw lag columns. H+W: a linear distributed lag with a smooth lag curve, in the endemic part | 3.7 |
| County adjacency | Built locally from `data/raw/ca_counties.gpkg` (Census 2023 cartographic boundaries, already on disk). **No download needed** | 4.1 |
| hhh4 at h = 2, 4 | One fitted one-week model, run forward by simulating 2,000 paths from the counts known at t − h; the forecast is an exact mixture of NB distributions | 4.2 |
| hhh4 without leakage | Full weekly series, but only the training seasons' weeks 19–44 enter the likelihood (`subset`) | 4.3 |
| Scores | NB log score (main); CRPS, statewide MAE, 50/90% coverage, season-total correlation, peak-week error. Season bootstrap, 10,000 resamples | 5 |
| Rules | R1 vs S (95%); R2 pairwise at h = 4 (Bonferroni 99.17%); R3 weather (98.3%); R4 final-model rule; R5 season size and coverage | 6 |
| Checks | C1–C9 with fallbacks | 7 |
| Run time | About 2–4 h without hhh4. hhh4 is unknown until it is timed (Stage 1b) | 8 |

---

## 2. What the data review found that matters here

All figures are for on-season county-weeks (weeks 22–44, 2006–2025, n = 26,680) unless
stated otherwise. They come from `outputs/stage1/`.

| Finding | Number | Consequence |
|---|---|---|
| Cases are sparse | 92.2% of county-weeks are zero; 5,254 cases; the largest weekly county count is 40 | Count models with many zeros; NB, not Poisson |
| Over-dispersion | Variance/mean 1.2–11.6 (counties with ≥ 50 cases) | Negative binomial everywhere, including L's forecast distribution |
| **The latest week alone is often zero** | Own count at t−4 is nonzero in 5.9% of county-weeks; only 34.5% of weeks with a case had it | A single week is a noisy signal. A **4-week sum** is nonzero twice as often (11.1%) and covers 53.4% of case weeks at h = 4 |
| **Own-county autocorrelation lasts about 4–6 weeks** | Median over 21 counties of r(log1p cases, lag k): 0.33, 0.31, 0.31, 0.24, 0.19, 0.17, 0.11, 0.06 for k = 1…8. After removing each county's seasonal pattern: 0.23 → 0.05 | Recent cases carry information beyond the season at h = 1–4. The signal sits mostly in the 4 weeks just before t − h |
| Big differences between counties | Los Angeles, Orange and Riverside have lag-1 r ≈ 0.7 (deseasonalized 0.6–0.7); San Joaquin 0.19 (0.06), Tulare 0.24 (0.12) | The strength of persistence varies by county. hhh4's random autoregression intercepts allow for this; G uses one shared curve (§3.3) |
| **Neighbours add information** | At h = 4, when a county's own 4-week window is 0 (89% of county-weeks), it has a case in 8.1% of weeks if its neighbours had cases, against 2.6% if they had none. Deseasonalized r with the neighbour window: 0.20 (own: 0.36). Own and neighbour windows correlate only 0.50 | Give the neighbour signal to every main model, not only to H (Q2) |
| Zero-case counties | 8 counties have never had an on-season case. With one season held out, 8–10 counties have no training case; forward-in-time, 8–18 | Shrunk (random) county effects in S, G and H; nothing per-county may be a free parameter. 9–10 counties' own recent-case inputs are always 0 |
| No county is isolated | Every county has 2–8 neighbours, the graph is connected, and every no-case county has a neighbour with cases | The neighbourhood term is defined everywhere |
| All inputs exist | Every scored county-week has all recent-case and weather inputs at every horizon. The earliest week any input reaches is week 15 (cases) and week 6 (weather), so no window crosses a year boundary. 2026 has rows to week 39, so the 2026 inputs exist (2026 case values were not read) | No row is dropped for a missing input |
| Weeks 19–21 are empty | 0 cases in weeks 19–21 over 20 seasons (3 cases in weeks 1–21) | Lets hhh4 run forward from week 18 safely (§4.3) |
| **Reporting delays have grown** | Share of a year's cases in weeks 22–44: median 89% (2006–2012) vs 71% (2020–2025) | Forward-in-time testing matters, and its results are reported in the main text (plan §4) |
| **Counts are final, not real-time** | The file holds each week's count as of the 2026-10-05 download | A real forecaster would have seen fewer recent cases because of late reports. Our recent-case inputs are **somewhat optimistic**, most of all at h = 1. This cannot be fixed with this file; it is a stated limitation (Q11) |

---

## 3. (a) Exact specification of each model

### 3.1 Recent-case inputs (the same for G, L and H's data)

For a forecast of week t at horizon h, everything is computed within each county from the full
weekly series (all weeks of the year, so windows can reach before week 22):

| Input | Definition | Why |
|---|---|---|
| `own1` | Cases in week t − h (the latest known week) | Most recent signal |
| `own4` | Cases in weeks t−h−3 … t−h (4-week sum, includes `own1`) | Smooths sparse weekly counts; autocorrelation is about flat over lags 1–3 and falls after 4 |
| `nb4` | Sum of `own4` over the county's adjacent counties | Neighbour signal (§2) |
| `std` | Cases in weeks 18 … t−h of the same season (season-to-date total, includes `own4`). G and L only | Says whether **this season is running big or small**, which `model_prediction`'s models could not tell (season-size correlation about 0). Added by the plan author's decision, 2026-12-05, no results seen |

G and L use `log(1 + x)` of each, which keeps the largest values (own4 up to 104, nb4 up to
169 at h = 4) from dominating. `std` starts at week 18 because weeks 1–21 had 3 cases in
20 seasons, so the start week makes no practical difference. For early forecasts (week 22 at
h = 4) it covers only weeks 18–18 and is almost always 0; its value grows through the season.

**H does not get `std`.** hhh4 forecasts 2 and 4 weeks ahead by running its one-week model
forward (§4.2), and a season-to-date covariate would have to be updated along each simulated
path. H's own-county autoregression and county random effects already carry the season's
level forward. This is a stated difference between H and G/L in question 2. Only cases from the **same season** enter, because all windows
end at least 4 weeks after week 1. So in leave-one-season-out testing, the held-out season's
cases never appear in a training row.

*Considered and not proposed:*
- separate lags 1–8 (they are strongly correlated and sparse);
- a statewide recent count;
- **previous-season totals**, which the rules allow. Under leave-one-season-out, the season
  after the held-out one would carry the held-out season's total as an input, which leaks it
  into training (Q12).

### 3.2 S (reference)

Exactly as in `model_prediction`:

```
wnv_cases ~ NB(mu, theta)
log(mu) = log(population) + s(county, bs = "re") + s(week, bs = "cr", k = 10)
mgcv::bam(family = nb(), method = "fREML", discrete = TRUE, nthreads = 12)
```

S uses no recent cases, so one fit per fold serves all three horizons, and its score is the
same at each horizon. As a reproducibility check, its leave-one-season-out forecasts are
compared with `model_prediction`'s saved S folds (read only). They should agree, because the
rows and the model are the same.

### 3.3 G = S + recent cases

```
log(mu) = log(population) + s(county, bs = "re") + s(week, bs = "cr", k = 10)
          + s(log1p(own1), bs = "cr", k = 5)
          + s(log1p(own4), bs = "cr", k = 5)
          + s(log1p(nb4),  bs = "cr", k = 5)
          + s(log1p(std),  bs = "cr", k = 5)
```

- **In plain words:** S's county level and seasonal curve, multiplied up or down according to
  how many cases the county and its neighbours have had recently.
- **Shape:** each recent-case curve is smooth and penalized, so it can level off (for example,
  20 recent cases need not mean twice the risk of 10). The penalty pulls it toward a straight
  line when the data do not support bends.
- **One fit per horizon:** G is fitted separately for h = 1, 2 and 4, because the inputs
  differ. Same fitter as S.
- **Not proposed:**
  - county-specific recent-case curves (most counties have too few cases);
  - a recent-cases × week interaction (it would let persistence fade late in the season, but
    it adds a surface that is hard to estimate). L can find such interactions on its own, which
    is one reason to compare the two.

### 3.4 L = LightGBM

**Inputs:** county (categorical), MMWR week, `log1p(own1)`, `log1p(own4)`, `log1p(nb4)`,
`log1p(std)`.

**How it gets a full count distribution.** LightGBM predicts a mean, not a distribution. To
score it with the same NB log score as G:
1. **Mean.** Use the Poisson objective, starting each row from
   `log(population) + log(training cases ÷ training population-weeks)`. This is the offset; without
   the second part, boosting starts far from the data.
2. **Inner cross-validation, training seasons only.** Split the training seasons into 5
   groups of whole seasons (assigned in year order). Train on 4 groups and predict the 5th, in
   turn, for up to 2,000 rounds. This gives an out-of-fold mean for every training row at every
   round count.
3. **Number of rounds.** Choose the round count with the lowest out-of-fold Poisson deviance.
4. **Dispersion.** Estimate the NB dispersion θ by maximum likelihood on those **out-of-fold**
   means at the chosen round count, holding the means fixed. In-sample means would be too
   close to the data and give a θ that is too confident.
5. **Final fit.** Refit on all training seasons with the chosen rounds. The forecast for a
   held-out county-week is NB(mean = L's prediction, θ).

The held-out season and 2026 are never used in steps 2–4.

**Settings, fixed in advance** (conventional values for a small, noisy count dataset):

| Setting | Value | Meaning |
|---|---|---|
| learning rate | 0.02 | small steps; the round count is chosen as above |
| max rounds | 2,000 | upper limit for step 2 |
| `num_leaves` | 15 | small trees |
| `min_data_in_leaf` | 100 | each leaf needs 100 county-weeks, so trees cannot isolate single outbreaks |
| `feature_fraction`, `bagging_fraction` | 0.8, 0.8 (bagging every round) | some randomness against overfitting |
| `lambda_l2` | 1 | mild shrinkage |
| county | categorical, `min_data_per_group` 100, `cat_smooth` 10 | stops rare counties from getting their own branches |
| seed, threads | 20261128, deterministic mode, **4 threads** (fixed for every L fit; D8) | reproducible |

*Disclosure:* these resemble the untuned settings of the pilot (learning rate 0.03, 500 rounds,
15 leaves, 100 per leaf). Both are generic defaults for data like these. No pilot score was used
to set them.

*Alternative: tune the settings by nested cross-validation* (a grid over leaves, leaf size and
learning rate, chosen inside each training set). It is allowed by the rules but adds about 10×
the fitting time. With 20 seasons, the choice of settings is itself noisy. Not recommended (Q6);
the round count, the setting that matters most, is already chosen inside the training seasons.

### 3.5 E and E3 (ensembles)

**Decided (Q13, plan author, 2026-12-05): average the means.** For each county-week the
ensemble's forecast is one NB distribution centred on the equal-weight average of its members'
predicted means:

`mu_E = ½ mu_G + ½ mu_L`,  `y ~ NB(mu_E, theta_E)`

E3 uses ⅓ each of G, L and H. The log score and CRPS are computed from this NB.

- **Dispersion, fixed now with no tuning:** `theta_E` is the geometric mean of the members'
  dispersions from the same training fold (`sqrt(theta_G · theta_L)`; for E3 the cube root of
  the three). Nothing is fitted to the ensemble's own scores, so nothing can use the held-out
  season.
- **Statewide draws:** draw k of the ensemble uses the average of the members' county means in
  their draw k, then NB(`theta_E`) noise. Each draw stays whole, so the link between counties
  within a draw is kept.
- **No weights are fitted.**
- **Alternative not chosen:** mixing the members' full distributions (the "linear pool"),
  which widens the forecast when members disagree.

### 3.6 H = hhh4 endemic–epidemic model

**Data object.** An `sts` object: the full weekly series (1,083 weeks × 58 counties),
populations, and the adjacency matrix (§4.1).

**Model** (`surveillance::hhh4`, family `"NegBin1"`, one dispersion parameter):

```
mu[c,t] = e[c] * exp(endemic part)                ← background cases, scaled by population
        + lambda[c,t] * y[c,t-1]                  ← own county's cases last week
        + phi[t] * sum over neighbours j of w[j,c] * y[j,t-1]   ← adjacent counties' cases

endemic part:   intercept + county random intercept (iid) + 2 sine/cosine waves in MMWR week
log lambda:     intercept + county random intercept (iid) + 1 sine/cosine wave in MMWR week
log phi:        intercept + 1 sine/cosine wave in MMWR week
w[j,c]:         1 / (number of j's neighbours) if j is adjacent to c, else 0
                (normalize = TRUE: each county's cases are shared equally among its
                neighbours, surveillance's documented setup; Q4 decision, D6)
```

- **In plain words:** expected cases = a background level (county size × county level ×
  seasonal curve), plus a share of last week's cases in the county, plus a share of last week's
  cases in the neighbouring counties.
- **Season terms:** the waves let all three parts change over the season (for example,
  persistence can fade in October).
- **Waves use the MMWR week number,** `sin(2π·week/52)` and `cos(2π·week/52)`, so every year
  lines up, as in G's `s(week)`.
- **County effects are random (shrunk), not fixed,** because of the zero-case counties (§2).
- **Neighbourhood weights:** adjacent counties only (100 m rule, D5). Each county's cases are
  shared out equally among its neighbours (`normalize = TRUE`, the package's documented
  setup), so no weight is estimated.
- **Random intercepts:** in hhh4, `ri()` already contains the overall intercept, so the
  formulas are written `~ -1 + ri(...) + ...`. The model is unchanged.
- **Alternatives (Q4 discusses them):**
  - a power-law decay over 2nd- and 3rd-order neighbours (`W_powerlaw`), which estimates one
    more parameter;
  - county-specific dispersion (`NegBinM`), which is unstable with 8 zero-case counties.

*The hhh4 one-week model is fitted once per fold* and then used for all horizons (§4.2). So H
needs 36 fits (20 leave-one-season-out, 15 forward-in-time, 1 final). G and L need one fit per
horizon.

### 3.7 Weather variants (question 3)

Weather inputs: `tavg` (°C), `sph × 1000` (g/kg) and `log1p(prcp_total)`, at lags h to 16
(13 lags at h = 4). Each weather window ends at t − h.

- **G+W:** G plus `te(Xm, LmX, bs = "cr", k = c(5, 5))` for each variable. This is the same
  penalized distributed-lag surface as `model_prediction`'s SW, but over lags h–16. **Each term
  gets its own identical copy of the lag matrix** (`model_prediction` D21). Its C2 rule (edf ≥
  90% of k′) applies to the surfaces.
- **L+W:** L plus the 3 × (17 − h) raw lag columns. Same settings and inner cross-validation.
- **H+W:** hhh4 has no penalized smooths, so each variable enters the **endemic part** as a
  *constrained distributed lag*: the effect at lag l is a smooth curve over l (a natural spline
  with 3 degrees of freedom), linear in the weather value. That is 3 coefficients per variable,
  9 in total.
  - To respect the information rule during simulation, every simulated week uses weather at
    lags h–16 *relative to that week*, so nothing after t − h is used. H+W is therefore fitted
    once per horizon.
  - Limitation: the effect is linear in the value, so it cannot show the rise-and-fall
    temperature response that G+W can.

---

## 4. (b, c) hhh4: adjacency, multi-week forecasts, and no leakage

### 4.1 County adjacency (no download needed)

- **Source:** `data/raw/ca_counties.gpkg`, which the project pipeline built from the US Census
  Bureau's 2023 cartographic boundary file `cb_2023_us_county_500k.zip`
  (`https://www2.census.gov/geo/tiger/GENZ2023/shp/`; URL in `src/config.py`). It is already
  on disk (SHA-256 `0940547311ac…`), so **nothing has to be downloaded**. The file is read
  only.
- **Rule (decided, Q3, plan author, 2026-12-05): 100 m tolerance.** Two counties are adjacent
  if their boundaries come within 100 m of each other, computed in California Albers
  (EPSG:3310). This adds Merced–Tuolumne and San Joaquin–Santa Clara to the strict-touching
  pairs below, for 141 pairs. The 100 m file is
  `outputs/stage1b/adjacency.csv` (Stage 1b, D5), used by every later stage; the strict file
  `outputs/stage1/adjacency.csv` is kept unchanged as the Stage 1 record. *The figures below are for the strict rule as first built.*
  - This gives 139 pairs, saved in `outputs/stage1/adjacency.csv` (one row per direction).
  - Every county has 2–8 neighbours (median 5), and the graph is connected.
- **Points for you to check (Q3):**
  - San Francisco is adjacent to Alameda and Marin through boundaries that run across the bay.
    These are legal boundaries, and mosquitoes and birds cross the water.
  - A 100 m tolerance would add two corner contacts (Merced–Tuolumne,
    San Joaquin–Santa Clara). Proposed: no tolerance.
- **If you prefer** official TIGER/Line boundaries (not cartographic), that file would have
  to be downloaded. I would ask first and log the download. I don't recommend it: the result
  would almost certainly be the same.

### 4.2 How hhh4 forecasts 2 and 4 weeks ahead, scored like G and L

hhh4 is a one-week-ahead model: next week depends on this week's counts. For a forecast of
week t made at t − h:

1. **Start** from the observed counts in all 58 counties up to week t − h (the information
   rule).
2. **Simulate** the in-between weeks t−h+1 … t−1 forward, **2,000 times**, all 58 counties
   together. Each week's counts are drawn from the fitted model, given the previous simulated
   week.
3. **Score week t without simulating it.** In each path, week t's forecast is an exact NB
   distribution given that path's week t − 1. The forecast is the **average of the 2,000 NB
   distributions**. This mixture is scored with the same log score and CRPS as G and L.
   - There is no "probability zero" problem, which a histogram of simulated counts would have.
   - At h = 1 it is exactly hhh4's own one-week forecast.
4. **Statewide forecasts** sum the 58 counties within each path, so the counties keep their
   correlation. Parameter uncertainty is added by drawing the parameters from their estimated
   sampling distribution once per path (see §5.3 for G and L).
5. **Monte Carlo check (C9):** the log score from paths 1–1,000 vs 1,001–2,000 should differ by
   less than 0.001 per county-week. If not, use 5,000 paths.

*Alternative (Q4): direct h-week models,* refitting hhh4 with lag h (y at t−h predicting t).
This gives an exact NB without simulation and mirrors how G and L work. But it is not how hhh4
is meant to forecast: it drops the week-to-week chain. Proposed only as a fallback if
simulation fails check C8.

### 4.3 Fitting hhh4 under leave-one-season-out without leakage

- **Likelihood subset.** hhh4 is fitted to the full, continuous weekly series, but
  `control$subset` puts **only the training seasons' weeks 19–44** in the likelihood. The
  held-out season's weeks contribute nothing.
- **No backdoor through lags.** The model looks back only one week. The earliest training week
  in the likelihood (week 19) looks back to week 18 of the same year, so a held-out season's
  counts can never enter as an input for a training week.
- **Why weeks 19–44, not 22–44.** A 4-week forecast of week 22 starts from week 18 and
  simulates weeks 19–21, so the model should be fitted on those weeks too. They contain 0
  cases in 20 seasons, so they add almost nothing except a well-defined starting point. S, G
  and L are fitted on weeks 22–44 as in `model_prediction` (Q5). All models are scored on the
  same weeks 22–44.
- **Forward in time:** the subset is the earlier seasons' weeks 19–44.
- **Random effects** are estimated inside each fit (hhh4's penalized likelihood), from the
  subset only.

---

## 5. (d) Scores

Every model is scored on the **same county-weeks**: weeks 22–44 of each held-out season, all
58 counties, at each horizon.

### 5.1 Main score: NB log score per county-week

For each county-week, the log of the probability the forecast gave to the observed count. It
is averaged over the season's 1,334 county-weeks, then over seasons. The comparison with S is
season by season.

A gain of g means `exp(g)` times as much probability per county-week (g = 0.05 ≈ 5% more). This
is as in `model_prediction`, and it is strictly proper: no model can do better by reporting
something other than its honest forecast.

How each model gives its distribution:
- **S and G:** NB(mean, θ) from the fit;
- **L:** NB(LightGBM mean, θ estimated out of fold), §3.4;
- **H:** a mixture of NB distributions, §4.2;
- **E and E3:** NB(average of the members' means, θ_E), §3.5.

### 5.2 Secondary scores (reported, not used for decisions except in R5)

| Score | Definition |
|---|---|
| CRPS | Ranked probability score for counts, per county-week, computed exactly from the forecast distribution (as `model_prediction` D11) |
| Statewide weekly MAE | Mean over weeks of \|statewide forecast mean − observed statewide count\| |
| Coverage, county-week | Share of county-weeks whose count lies in the central 50% and 90% interval of its forecast distribution |
| Coverage, statewide | The same for statewide weekly totals, from the statewide simulation draws (§5.3) |
| Season-total correlation | Across seasons, the Pearson correlation of log observed vs log forecast statewide totals (the sums over weeks 22–44 of the h-week-ahead forecast means). **Note:** this measures tracking *during* the season, since each week's forecast is made only h weeks earlier. It is not a pre-season forecast |
| Peak-week error | \|first week with the highest forecast mean − first week with the highest observed count\|, statewide |
| PIT histogram | Non-randomized PIT for counts, 10 bins (`model_prediction` D11) |

### 5.3 Statewide forecast distributions

These are needed for statewide coverage, which was question 4's failure in `model_prediction`.
Each model gives 2,000 draws of the 58 counties together, summed to a statewide count.

| Model | How the draws are made |
|---|---|
| S, G | Coefficients drawn from `mgcv`'s posterior, then an NB draw per county-week (as `model_prediction`) |
| H | Simulated paths, with parameter draws (§4.2) |
| L | NB draws at L's means. **LightGBM gives no parameter uncertainty,** so L's statewide bands may be too narrow. This is stated, not fixed (Q14) |
| E, E3 | Draw k averages the members' county means in their draw k, then NB(θ_E) noise (§3.5) |

### 5.4 Uncertainty in comparisons

- For each comparison, take the per-season differences in mean log score. Seasons are the
  independent units.
- Resample the seasons with replacement **10,000 times** (seed 20261128), with the **same
  resamples for every comparison**, and take the percentile interval of the mean.
- Also report the number of seasons won and, as a check, a paired t-test.
- The same procedure is used for the forward-in-time results (15 seasons) and for CRPS.

---

## 6. (e) Decision rules, fixed before results

"Passes" means the mean gain is above zero **and** the interval lies entirely above zero. All
rules use leave-one-season-out (20 seasons). The **same rules are computed for forward-in-time
testing (2011–2025) and reported in the main text** next to them. Forward-in-time results do not
change R4.

| Rule | Question | Comparison | Interval | Reading |
|---|---|---|---|---|
| **R1** | 1 | G, L, E, H each vs S, at h = 1, 2, 4 (12 comparisons) | 95% | "Beats S at horizon h" if it passes. Gains and intervals are reported for every one |
| **R2** | 2 | All 6 pairs among G, L, E, H at h = 4 | **99.17%** (Bonferroni: 5% ÷ 6) | "X beats Y" if X − Y passes. Ranked by mean log score. h = 1, 2 are reported without pass/fail |
| **R3** | 3 | G+W vs G, L+W vs L, H+W vs H at h = 4 | **98.3%** (Bonferroni: 5% ÷ 3) | "Weather adds skill to X" if it passes. Other horizons are reported without pass/fail (Q7) |
| **R4** | final model | Among G, L, E, H at h = 4 | 99.17% | See below |
| **R5** | 4 | Season size and coverage, each model × horizon | 95% | See below |

**R4, the final-model rule (fixed now).**
1. Find the model with the highest mean log score at h = 4 (call it B).
2. Simplicity order: **G < H < L < E**.
   - G is S plus three terms.
   - H is a small parametric model, with about 12 parameters plus random effects.
   - L is hundreds of trees.
   - E needs two models.
3. **Tie-break cascade (decided, Q8, plan author, 2026-12-05).** A model is *tied* with the
   best at a horizon if its 99.17% season-bootstrap interval for (model − best at that horizon)
   includes 0.
   - Keep B and every model tied with B at h = 4.
   - Among those kept, find the best at h = 2; keep it and every kept model tied with it.
   - Among those kept, find the best at h = 1; keep it and every kept model tied with it.
   - If more than one model is left, choose the simplest in the order above.
   - *Caveat to report:* h = 1 scores are the most inflated by final rather than real-time
     counts (Q11), and they can decide the winner only at the third step.
4. This runs whatever the result, even if no model beats S. S is always reported next to it.
   Weather variants and E3 are not eligible (they are secondary).

**R5, season size and coverage (question 4).**
- **Tracks season size** at horizon h: the season-total correlation (§5.2) is above 0, with a
  95% season-bootstrap interval entirely above 0. Also reported: the median and the largest
  factor by which the season total was off, and 2014 and 2025, the seasons `model_prediction`
  missed.
  - *Expectation to keep in mind:* under leave-one-season-out, S has a spurious *negative*
    correlation (`model_prediction`: −0.75), because holding out a big year makes the training
    years look small. The forward-in-time version does not have this artefact.
- **Correct statewide coverage:** 90% intervals contain 85–95% of statewide weeks, **and** 50%
  intervals contain 40–60%. The same bands are applied county-week by county-week, but see C4
  for why county-week 90% coverage can look high for counting reasons.
- **Question 4 is answered "yes" for a model** if it passes both parts at h = 4.

**2026 final test (Stage 3).**
- The R4 model and S are fitted once on 2006–2025 and forecast 2026 weeks 22–35 at h = 1, 2
  and 4 (h = 4 primary).
- They are scored with the same scores. With one season there is no interval, so 2026's gain
  is shown against the 20 held-out seasons' gains.
- The write-up states that the 2026 counts were already seen in `model_prediction` and that
  weeks 22–35 are early season only.

---

## 7. (f) Assumption checks and fallbacks

"Fold" checks run inside every training fit. "Pooled" checks use the held-out forecasts.

| # | Check | How | If it fails |
|---|---|---|---|
| C1 | **Converged** (fold) | S, G: `mgcv` convergence flag, no error. H: hhh4's `convergence` flag, a finite log-likelihood and a positive-definite Fisher information. L: the chosen round count is below the 2,000 cap | Record it (`*_FAILED.txt`) and carry on with the other fits. **Then stop before any summary and ask** (ground rule 6). No automatic fallback, because `model_prediction` D15/D17 showed that automatic fallbacks can be broken. Proposed fallbacks to offer you: S/G: `discrete = FALSE`; H: a different optimizer start; L: cap at 4,000 rounds |
| C2 | **Enough flexibility** (fold) | `k.check` for `s(week)` and the three recent-case curves (k-index < 0.9 with p < 0.05). For weather surfaces, edf ≥ 90% of k′ (as `model_prediction` D7) | Double that term's k once in that fold (training data only) and refit. If still flagged, report it (as before: `model_prediction` found `s(week)` flagged in every fold, and doubling did not clear it, which is harmless for prediction) |
| C3 | **Count distribution** (pooled) | Observed vs expected number of 0, 1, 2, 3–5, 6–10, >10, and the rootogram rule of `model_prediction` D8, for each main model at h = 4 | Report it. The main analysis stays NB; any switch needs your approval |
| C4 | **Honest uncertainty** (pooled) | PIT histograms; 50/90% coverage, county-week and statewide (R5) | Report it, and label any over- or under-confident bands. County-week 90% coverage is naturally high when most forecasts put 90%+ on zero (in `model_prediction`: 98%), so the PIT histogram is the better county-week check |
| C5 | **Leftover autocorrelation** (pooled) | Lag-1 to lag-4 autocorrelation of randomized quantile residuals of the held-out forecasts, within county-season, top 11 counties | Report it. A forecast model should leave less than S did (`model_prediction`: 0.16). If the pooled lag-h value exceeds 0.2, the recent-case terms are not capturing the persistence; this is reported as a limitation |
| C6 | **L's dispersion** (fold) | θ out of fold vs θ in sample; L's PIT | Report it. A U-shaped PIT would mean θ is too large |
| C7 | **Drift over time** (pooled) | Observed ÷ forecast season totals against year, Spearman ρ, each model at h = 4 | Report it (reporting delays) |
| C8 | **hhh4 stability** (fold) | The largest eigenvalue of the fitted epidemic matrix (λ + φW) at the season's peak week; the largest simulated county count | If paths explode (any simulated county-week above 10× the largest observed count, 400), stop and ask. The proposed fallback is direct h-week hhh4 (§4.2) |
| C9 | **Monte Carlo error** (hhh4) | Log score from the two halves of the paths | If the halves differ by more than 0.001, rerun with 5,000 paths |

---

## 8. (g) Run time

### 8.1 Timed test fit (done, D1)

| Family | Model timed | Rows | Fit time | Converged |
|---|---|---|---|---|
| GAM | **G+W at h = 1**, the slowest GAM (3 recent-case curves + 3 weather surfaces over 16 lags), 2007–2025 | 25,346 | **16.0 s**; a second, accidental run of the same fit 9.9 s (D1) (12 threads) | yes, no warnings, both runs |
| LightGBM | not yet: **`lightgbm` is not installed** | — | — | — |
| hhh4 | not yet: **`surveillance` is not installed** | — | — | — |

Only time and convergence were recorded (`outputs/stage1/timed_fit_gam.txt`). The L and H timed
fits wait for your package decision (Q1), in Stage 1b.

### 8.2 Number of fits

Each set of folds = 20 leave-one-season-out + 15 forward-in-time + 1 final (2006–2025) = 36
fits.

| Model | Sets of folds | Fits | Time per fit (basis) | Estimate |
|---|---|---|---|---|
| S | 1 (horizon-free) | 36 | ~5 s (fewer terms than the timed fit) | 3 min |
| G | 3 horizons | 108 | ~5–8 s | 15 min |
| G+W | 3 | 108 | ≤ 16 s (timed, worst case) | 30 min |
| Coefficient draws and statewide draws, S/G/G+W | — | — | — | 15 min |
| L | 3 | 108 × 6 trainings (5 inner + final) | **guess** 2–4 s per training (25k rows, 5 inputs, ≤ 2,000 rounds) | 20–45 min |
| L+W | 3 | 108 × 6 | **guess** 4–10 s (up to 51 inputs) | 45–110 min |
| H | 1 (horizon-free) | 36 | **unknown** (hhh4 with random effects, ~58 × 500 rows in the likelihood) | — |
| H simulation | 3 horizons × 35 test seasons × 23 weeks × 2,000 paths | — | **unknown**, probably minutes per season | — |
| H+W | 3 | 108 | unknown | — |
| Scores, bootstrap (10,000 × several comparisons), checks, figures | — | — | — | 20–30 min |

- **Total without hhh4: about 2.5–4 hours.**
- **hhh4:** if one fit takes 1 minute, H and H+W add about 2.5 h. If it takes 5 minutes, about
  12 h. The Stage 1b timed fit settles this.
- **Stage 2 stop rule:** if the Stage 1b projection for the whole of Stage 2 exceeds **12
  hours**, I stop and ask before Stage 2.

Fits run one at a time, as in `model_prediction`: GAMs with 12 threads, LightGBM with 4 (D8).
All fits are resumable. The Stage 1b projection on the second PC is about 11.9 hours for both
scoring windows, under the 12-hour rule (D8).

---

## 9. Software

- **R 4.6.0:** `mgcv` 1.9.4 and `data.table` (installed).
- **To install, with your approval (Q1):**
  - `surveillance` (CRAN, for hhh4; it also brings `polyCub`, `sp`, `xtable`, `spatstat.geom`
    and others);
  - `lightgbm` (CRAN R package, 4.x).
- **Where:** proposed is a **project-local R library, `model_forecast/.rlib/`**, so the system R
  library and the project `.venv` stay untouched. The versions are recorded in
  `outputs/environment/`. All fitting then stays in R.
- **Python (project `.venv`, read only):** data review, scoring summaries and figures
  (`pandas`, `numpy`, `scipy`, `geopandas` are installed).
- **Temporary files** go in `model_forecast/.cache/`.

---

## 10. (h) Open questions, with my recommendations

| # | Question | Recommendation |
|---|---|---|
| **Q1** | `surveillance` and `lightgbm` are missing. May I install them from CRAN into `model_forecast/.rlib/`? (Alternative: Python `lightgbm` in a new venv inside `model_forecast/`, never the project `.venv`) | **Yes, both as R packages in `model_forecast/.rlib/`.** One language for all fitting; nothing outside `model_forecast/` changes |
| **Q2** | Should G and L also get the neighbours' recent cases (`nb4`), or only H? | **Yes, all three.** Then question 2 compares model *types* on the same information. Otherwise H would win or lose partly because it alone sees the neighbours |
| **Q3** | Adjacency: strict touching (139 pairs; includes San Francisco–Alameda and –Marin across the bay), or a 100 m tolerance (adds Merced–Tuolumne and San Joaquin–Santa Clara)? | **Strict, as built.** No tolerance is needed for a clean boundary file |
| **Q4** | hhh4 at h = 2, 4: simulate paths (§4.2), or fit direct h-week models? Neighbour weights: first-order, equal shares, or a power law over farther neighbours? | **Simulate paths; first-order equal shares.** This is the standard use of hhh4 with the fewest estimated weights. Direct h-week hhh4 is only a fallback under C8 |
| **Q5** | Fit hhh4 on weeks 19–44 (so the simulation's starting weeks are inside the fitted range), while S, G and L use 22–44? | **Yes.** Weeks 19–21 had 0 cases in 20 seasons. All models are scored on the same weeks 22–44 |
| **Q6** | LightGBM: fixed settings plus inner-CV round count and θ (§3.4), or a full nested grid search? | **Fixed settings, inner-CV round count and θ.** About 10× cheaper. Tuning on 20 seasons is noisy, and the round count is the setting that matters most |
| **Q7** | Weather rule R3: one test per model family at h = 4 with a 98.3% (Bonferroni) interval, or 95% each? | **98.3% at h = 4.** It keeps the chance of a false "weather helps" across the three tests at 5% |
| **Q8** | Final-model rule R4 and the simplicity order G < H < L < E | **As written (§6).** Fixed now, so the winner cannot be picked after seeing results |
| **Q9** | R5 definitions: season-total correlation interval above 0, and statewide 90% coverage 85–95% with 50% coverage 40–60% | **As written.** The 85–95% band is `model_prediction`'s C4 band |
| **Q10** | 2026 test: only the R4 model and S, at all three horizons with h = 4 primary? | **Yes**, as the plan says. Other models' 2026 scores are not computed, so there is nothing to be tempted by |
| **Q11** | Counts in the file are final, not as known at the time (late reports). Accept it and state it as a limitation? | **Accept and state it.** No historical "as reported then" counts are in the dataset. It makes all recent-case models (not S) look somewhat better than a real-time forecaster could do, most of all at h = 1 |
| **Q12** | Previous-season county totals as an input (the rules allow earlier seasons' cases)? | **No.** Under leave-one-season-out, the next season's rows would carry the held-out season's total into training, which leaks it. It could be a forward-in-time-only sensitivity analysis, but that changes the model list, which is fixed |
| **Q13** | Ensembles: mix the full distributions (linear pool) rather than averaging the means? | **Mix the distributions.** It is the standard, and it needs no extra dispersion |
| **Q14** | L's statewide bands carry no parameter uncertainty (LightGBM has none to draw from). Accept and state it, or bootstrap-refit L (about 100× the cost)? | **Accept and state it.** R5 coverage for L is then read with that caveat |
| **Q15** | Stage 2 stop rule: stop and ask if the Stage 1b projection exceeds 12 hours? | **Yes** |

### Decisions (plan author, 2026-12-05, no results seen)

| # | Decision |
|---|---|
| Q1 | Install `surveillance` and `lightgbm` as R packages in `model_forecast/.rlib/` |
| Q2 | All of G, L and H get the neighbours' recent cases |
| Q3 | **100 m tolerance** for adjacency (not the recommendation): 141 pairs (§4.1) |
| Q4 | The standard documented hhh4 approach: one-week model, run forward by simulating paths; direct neighbours with equal (row-normalised) weights |
| Q5 | hhh4 fits weeks 19–44 (19–51 for the weeks 22–51 analysis); all models are scored on the same weeks |
| Q6 | LightGBM: fixed settings; round count and θ by inner CV within training seasons |
| Q7 | R3 at h = 4 with 98.3% intervals |
| Q8 | **R4 with the tie-break cascade h = 4 → h = 2 → h = 1 → simplicity** (§6; not the recommendation) |
| Q9 | R5 as written |
| Q10 | 2026 test: only the R4 model and S |
| Q11 | Final (not real-time) counts accepted and stated as a limitation |
| Q12 | No previous-season totals |
| Q13 | **Ensembles average the members' means** (§3.5; not the recommendation) |
| Q14 | LightGBM's statewide bands carry no parameter uncertainty; accepted and stated |
| Q15 | Stop and ask if the Stage 1b projection exceeds 12 hours (this includes refitting every model on weeks 22–51) |
| New | Season-to-date total `std` added to G and L (§3.1); weeks 22–51 a required secondary scoring window; no horizons past 4 weeks (plan §3–§4) |

