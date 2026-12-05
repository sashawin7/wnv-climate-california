# Stage 1 literature review: predicting WNV (and related) cases from weather

Searched 2026-11-13. Each entry says what the study did, what it found, and why it matters
for this analysis. Facts are taken from each paper's abstract, its full text where it could
be read, or (where marked) a publisher or institutional summary. Where something could not
be confirmed, the entry says so.

**Read this first.** No published study does exactly what this analysis does, which is
weekly human WNV case counts for every county in a state, predicted from weather alone and
scored on whole held-out seasons. The closest are the South Dakota ArboMAP papers (weekly,
county-level, weather distributed lags, but a yes/no outcome) and one California study
(monthly, 11 counties). The rest of the evidence comes from annual US county studies,
European weekly studies and dengue studies, and these supply most of the methods.

---

## A. West Nile virus, human cases, weekly or monthly, county or similar

### A1. Davis et al. 2017, South Dakota (ArboMAP, first version)
Davis JK, Vincent G, Hildreth MB, Kightlinger L, Carlson C, Wimberly MC. *Integrating
environmental monitoring and mosquito surveillance to predict vector-borne disease:
prospective forecasts of a West Nile virus outbreak.* PLoS Currents Outbreaks 2017.
<https://pmc.ncbi.nlm.nih.gov/articles/PMC5503719>

- **What they did:** 66 counties, 2004–2016, county × week. Outcome: whether a county-week
  had at least one human case (yes/no), modelled with logistic regression. Predictors:
  county indicators, daily temperature and precipitation over the previous 180 days
  entered as *distributed lags* (one smooth curve of weight against lag, here a
  polynomial), and a mosquito-infection date. They made genuine forecasts during 2016.
- **What they found:** the temperature effect peaked about 27 days before the week. Precipitation
  showed no clear pattern. Out-of-sample AUC was about 0.85. Early in 2016 the weather-only
  forecast caught that the season would be early and above average but **underestimated
  its size**. Adding mosquito data fixed this by late July.
- **Relevance:** this is the closest design to ours. It supports distributed lags of several
  weeks, and it warns that weather alone may miss the size of big outbreak years.

### A2. Wimberly et al. 2022, South Dakota (ArboMAP, four-year validation)
Wimberly MC, Davis JK, Hildreth MB, Clayton JL. *Integrated forecasts based on public health
surveillance and meteorological data predict West Nile virus in a high-risk region of North
America.* Environmental Health Perspectives 130(8):087006, 2022.
<https://pmc.ncbi.nlm.nih.gov/articles/PMC9380861>

- **What they did:** county × week, epidemiological weeks 22–40 (almost our window). Yes/no
  outcome, logistic regression with **county effects + a seasonal curve + distributed lags
  (0–120 days) of temperature and vapour-pressure deficit**. Each lag curve is a penalized
  (thin-plate) spline, which keeps it smooth. The **baseline model was county + seasonal
  curve only**, the same idea as our model S. Forecasts for 2016–2019 were made from models
  trained only on earlier years and scored with AUC and absolute errors.
- **What they found:** weather-only and mosquito-only models did as well as or better than the
  county + season baseline, and combining both did best (AUC about 0.85). Weather entered as
  **anomalies** (departures from the normal for that time of year) did better than raw
  weather.
- **Relevance:** the S-versus-SW comparison is established practice, smoothed distributed
  lags are standard, and the anomaly result supports one of our sensitivity analyses
  (proposal §7).

### A3. Parker 2024, California
Parker N. *Exploring the role of temperature and other environmental factors in West Nile
virus incidence and prediction in California counties from 2017–2022 using a zero-inflated
model.* PLoS Neglected Tropical Diseases 18(6):e0012051, 2024.
<https://pmc.ncbi.nlm.nih.gov/articles/PMC11226093/>

- **What they did:** 11 high-burden California counties (largely the same counties as our
  Figure 1), monthly CDPH case counts 2017–2022. Two models were compared: a zero-inflated
  negative binomial, and a negative binomial GEE with autocorrelation. Predictors were
  prior-month temperature and rainfall plus county and month. Trained on 2017–2021, tested
  on 2022, scored by mean squared error.
- **What they found:** each +1 °F in prior-month temperature went with about 5% more cases.
  The models over-predicted the 2022 peak. The author **used monthly rather than weekly
  data "to remove inconsistent lags in reporting"** in the CDPH series.
- **Relevance:** this is the only California county study found. It uses the same data
  source, supports a negative binomial count model, and independently flags the CDPH
  reporting-delay problem that we also see in our data (Stage 1 report §2).

### A4. Moirano et al. 2024, Europe
Moirano G, Fletcher C, Semenza JC, Lowe R. *Short-term effect of temperature and
precipitation on the incidence of West Nile neuroinvasive disease in Europe: a multi-country
case-crossover analysis.* Lancet Regional Health – Europe, 2024/2025.
<https://pmc.ncbi.nlm.nih.gov/articles/PMC11665362/> (summary:
<https://ess.bsc.es/news/west-nile-virus-infections-in-europe>)

- **What they did:** 3,437 neuroinvasive cases in 20 countries, 2014–2022, weekly. A
  case-crossover design with distributed lag non-linear models (DLNMs) of weekly mean
  temperature and precipitation. (The full text was not readable here; details are from the
  abstract and search summaries, and the exact spatial unit was not confirmed.)
- **What they found:** the temperature effect was strongest at a **2-week lag** and the
  precipitation effect at a **3-week lag**. Risk rose steeply at weekly temperatures above
  about 23 °C.
- **Relevance:** this is an explanatory, not predictive, study, but it supports a DLNM for
  weekly WNV data and short lags in the 0–16-week window.

### A5. DeFelice et al. 2017, Suffolk County, New York
DeFelice NB, Little E, Campbell SR, Shaman J. *Ensemble forecast of human West Nile virus
cases and mosquito infection rates.* Nature Communications 8:14592, 2017.
<https://doi.org/10.1038/ncomms14592>

- **What they did:** a mechanistic bird–mosquito–human transmission model, updated weekly
  with mosquito infection and human case data (data assimilation), 2001–2014.
- **What they found:** more than 65% of forecasts got the season's total human cases right up
  to 9 weeks before the last case.
- **Relevance:** it shows the alternative "mechanistic" route. That route needs mosquito and
  case data as inputs, which our plan does not allow (Section 4), so it is not an option here.

---

## B. West Nile virus, annual county studies and forecasting challenges

### B1. Holcomb et al. 2023, CDC 2020 WNV forecasting challenge
Holcomb KM, et al. *Evaluation of an open forecasting challenge to assess skill of West Nile
virus neuroinvasive disease prediction.* Parasites & Vectors 16:11, 2023.
<https://pubmed.ncbi.nlm.nih.gov/36635782/> (full text:
<https://vtechworks.lib.vt.edu/items/35f5a0cd-9734-4d12-aff0-bd3c9e1c6e36/full>)

- **What they did:** 15 teams forecast annual neuroinvasive cases for every US county in 2020,
  as probability distributions. Forecasts were scored for accuracy, calibration and
  discrimination ("logarithmic score" is a keyword of the paper) and compared with simple
  benchmark models.
- **What they found:** **no model beat a simple negative binomial distribution fitted to each
  county's past case counts.** Among models with extra data, climate inputs went with higher
  skill. Outbreak years were hardest to predict.
- **Relevance:** it sets expectations. Beating a "typical pattern" baseline is hard, which is
  exactly why the plan makes S the baseline (ground rule 2). It also supports a negative
  binomial distribution and probabilistic scoring.

### B2. Harp et al. 2025, CDC 2022 WNV forecasting challenge
Harp RD, Holcomb KM, Retkute R, et al. *Evaluation of the 2022 West Nile virus forecasting
challenge, USA.* Parasites & Vectors 18:152, 2025.
<https://doi.org/10.1186/s13071-025-06767-2> (summary:
<https://www.networkscienceinstitute.org/publications/evaluation-of-the-2022-west-nile-virus-forecasting-challenge-usa>)

- **What they did:** the same design for 2022, scored with **both the logarithmic score and
  the weighted interval score**.
- **What they found:** the two scores gave similar rankings. The team ensemble was best, but
  a historical negative binomial baseline was close. Models using climate or mosquito data
  had *less* skill, which the authors suggest may be overfitting.
- **Relevance:** it supports using the log score as the main score with an interval/CRPS-type
  score as a check, and it warns that weather models can overfit. That is a reason for
  penalized (self-smoothing) models and strict held-out testing.

### B3. Keyel et al. 2019, New York and Connecticut
Keyel AC, et al. *Seasonal temperatures and hydrological conditions improve the prediction
of West Nile virus infection rates in Culex mosquitoes and human case counts in New York and
Connecticut.* PLoS ONE 14(6):e0217854, 2019.
<https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6546252/>

- **What they did:** random forests selected the most useful climate variables for mosquito
  infection rates and for county-level human cases.
- **What they found:** climate variables improved prediction of county human cases. Mean
  **minimum** temperature in July–September was selected in every analysis.
- **Relevance:** it is an example of the machine-learning alternative (§2 of the proposal),
  and it suggests minimum temperature as a candidate sensitivity variable.

### B4. Smith et al. 2020, Nebraska
Smith et al. *Using climate to explain and predict West Nile virus risk in Nebraska.*
GeoHealth 4:e2020GH000244, 2020. <https://pmc.ncbi.nlm.nih.gov/articles/PMC7453133>

- **What they did:** generalized additive models (GAMs), county × year, with temperature and
  drought lagged 12–36 months.
- **What they found:** warm temperatures and a dry year after a wet one were the strongest
  predictors. The models beat a "same as last year" model.
- **Relevance:** it supports GAMs for this problem and points to drought (not in our main
  predictors) as a candidate sensitivity analysis.

### B5. Paull et al. 2017, United States
Paull SH, et al. *Drought and immunity determine the intensity of West Nile virus epidemics
and climate change impacts.* Proceedings of the Royal Society B 284:20162078, 2017.
<https://doi.org/10.1098/rspb.2016.2078> (open copy:
<https://escholarship.org/content/qt5zs942s2/qt5zs942s2.pdf>)

- **What they found:** **drought** was the main climate driver of larger epidemics.
  Immunity from earlier epidemics damped later ones.
- **Relevance:** (i) it is the main argument for an optional drought sensitivity analysis.
  (ii) Immunity is a between-year effect that our weather-only model cannot capture (the
  plan forbids case-based and year-specific terms), so it is a known limitation.

### B6. Shocket et al. 2020, thermal biology
Shocket MS, et al. *Transmission of West Nile and five other temperate mosquito-borne
viruses peaks at temperatures between 23 °C and 26 °C.* eLife 9:e58511, 2020.
<https://elifesciences.org/articles/58511>

- **What they found:** in laboratory-based models, transmission peaks at 24–25 °C and falls
  at higher temperatures. US county human incidence rose and then fell with summer
  temperature, peaking near 24 °C.
- **Relevance:** **the temperature effect should be allowed to be curved (rise then fall), not a
  straight line.** On-season weekly temperatures in our data run 12–28 °C (5–95%), which
  spans that peak, so the model must allow a non-linear temperature response.

### B7. Hartley et al. 2012, California
Hartley DM, et al. *Effects of temperature on emergence and seasonality of West Nile virus in
California.* American Journal of Tropical Medicine and Hygiene 86(5):884–894, 2012.
<https://pmc.ncbi.nlm.nih.gov/articles/PMC3335698>

- **What they found:** a mechanistic model in which temperature drove WNV's spread and
  seasonality in California after its 2003 arrival.
- **Relevance:** it is California-specific support for temperature as the leading weather
  driver.

---

## C. Related mosquito-borne diseases (dengue), weekly or monthly, small areas

### C1. Lowe et al. 2018, Barbados
Lowe R, et al. *Nonlinear and delayed impacts of climate on dengue risk in Barbados: a
modelling study.* PLoS Medicine 15(7):e1002613, 2018.
<https://pmc.ncbi.nlm.nih.gov/articles/PMC6049902/>

- **What they did:** monthly dengue cases, DLNMs inside a hierarchical (mixed) model for
  drought, rainfall and minimum temperature, tested in "prediction mode" against a baseline.
- **What they found:** drought raised risk up to 5 months later and excess rain 1–2 months
  later. Prediction mode got 86% of outcome categories right, against 64% for the baseline.
- **Relevance:** it shows DLNM + hierarchical model used for prediction and compared with a
  seasonal baseline, the same structure we propose.

### C2. Lowe et al. 2021, Brazil
Lowe R, et al. *Combined effects of hydrometeorological hazards and urbanisation on dengue
risk in Brazil: a spatiotemporal modelling study.* Lancet Planetary Health 5(4):e209–e219,
2021. <https://researchonline.lshtm.ac.uk/4660590>

- **What they did:** monthly cases in 558 micro-regions, 2001–2019, DLNMs within a Bayesian
  spatiotemporal model.
- **What they found:** extremely wet conditions raised risk within 0–3 months and drought at
  3–5 months.
- **Relevance:** it is the standard large-scale template (DLNM + area random effects + count
  distribution). It uses Bayesian software (INLA); we propose an equivalent penalized
  approach (proposal §2).

### C3. Lowe et al. 2016, Brazil (early-warning evaluation)
Lowe R, et al. *Evaluating probabilistic dengue risk forecasts from a prototype early warning
system for Brazil.* eLife 5:e11285, 2016. <https://elifesciences.org/articles/11285>

- **What they found:** the climate-informed forecast beat a **"seasonal average" null model**
  (hit rate 57% vs 33%).
- **Relevance:** it is another precedent for judging climate models against a seasonal
  baseline.

### C4. Colón-González et al. 2021, Vietnam
Colón-González FJ, et al. *Probabilistic seasonal dengue forecasting in Vietnam: a modelling
study using superensembles.* PLoS Medicine 18(3):e1003542, 2021.
<https://doi.org/10.1371/journal.pmed.1003542>

- **What they did:** province × month, Bayesian spatiotemporal models with climate inputs,
  scored with the CRPS against a baseline.
- **What they found:** the climate models were only **slightly** better than the baseline on
  average, but much better at detecting outbreaks (69% vs 54.5%).
- **Relevance:** expect modest average gains. It is also a reason to report how well big
  seasons are captured, not only average scores.

### C5. Johansson et al. 2019, dengue forecasting challenge
Johansson MA, et al. *An open challenge to advance probabilistic forecasting for dengue
epidemics.* PNAS 116(48):24268–24274, 2019. <https://pmc.ncbi.nlm.nih.gov/articles/PMC6883829/>

- **What they did:** 16 teams. Forecasts were scored with the **logarithmic score** ("the
  average logarithm of the probability assigned to the observed outcome") against seasonal
  (SARIMA) baselines.
- **What they found:** skill was lowest in high-incidence seasons, and ensembles beat single
  models.
- **Relevance:** it is a precedent for the log score as the main score.

---

## D. Methods references (used in the proposal)

| Topic | Source |
|---|---|
| Distributed lag non-linear models (DLNM) | Gasparrini A, Armstrong B, Kenward MG. Statistics in Medicine 29:2224–2234, 2010. <https://pmc.ncbi.nlm.nih.gov/articles/PMC2998707> |
| Penalized DLNMs fitted as GAMs with mgcv | Gasparrini A, Scheipl F, Armstrong B, Kenward MG. Biometrics 73:938–948, 2017. <https://researchonline.lshtm.ac.uk/id/eprint/3429699> |
| Automatic smoothness selection (REML) | Wood SN. JRSS-B 73:3–36, 2011. <https://researchportal.bath.ac.uk/en/publications/fast-stable-restricted-maximum-likelihood-and-marginal-likelihood/> |
| Negative binomial (and other) GAMs with estimated dispersion | Wood SN, Pya N, Säfken B. JASA 111:1548–1563, 2016. <https://arxiv.org/abs/1511.03864> |
| County-specific curves shrunk to a shared curve (hierarchical GAMs) | Pedersen EJ, Miller DL, Simpson GL, Ross N. PeerJ 7:e6876, 2019. <https://peerj.com/articles/6876> |
| Proper scoring rules (log score, CRPS) | Gneiting T, Raftery AE. JASA 102:359–378, 2007. <https://doi.org/10.1198/016214506000001437> |
| Interval score / WIS for epidemic forecasts | Bracher J, Ray EL, Gneiting T, Reich NG. PLoS Comput Biol 17:e1008618, 2021. <https://pmc.ncbi.nlm.nih.gov/articles/PMC7880475> |
| Blocked cross-validation for dependent data | Roberts DR, et al. Ecography 40:913–929, 2017. <https://doi.org/10.1111/ecog.02881> |
| Randomized quantile residuals for count models | Dunn PK, Smyth GK. J Comput Graph Stat 5:236–244, 1996. <https://gksmyth.github.io/pubs/residual.html> |
| Rootograms (count-distribution fit check) | Kleiber C, Zeileis A. The American Statistician 70:296–303, 2016. <https://arxiv.org/abs/1605.01311> |

## E. What the literature implies for this analysis

1. **Model family:** count regression with a **negative binomial** distribution (B1, B2, A3)
   and a log link with a population offset. This is the most common choice and handles the
   extra variability seen in our data.
2. **Weather lags:** **distributed lags with smooth lag curves** (A1, A2, A4, C1, C2). Curved
   (non-linear) exposure–response is needed at least for temperature (B6, A4).
3. **County differences:** handled with random (shrunken) county effects (C2, D-Pedersen)
   rather than one free parameter per county. This matters because 8 of our 58 counties
   never had an on-season case.
4. **Baseline:** "county + seasonal curve" is the standard benchmark (A2, C3), and simple
   baselines are hard to beat (B1, B2, C4).
5. **Scoring:** probabilistic, proper scores. The log score is the usual main score (B1, B2,
   C5), with the CRPS/WIS as a check (B2, C4, D-Bracher).
6. **Testing:** whole held-out seasons (blocked cross-validation, D-Roberts). The South
   Dakota work (A2) trained on past years only, which motivates a forward-in-time
   sensitivity check.
7. **Known gaps of weather-only models:** they underestimate outbreak size (A1, C4, C5),
   immunity and drought matter (B5), and reporting delays affect the timing of CDPH weekly
   data (A3).
