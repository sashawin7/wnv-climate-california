# Forecasting weekly West Nile virus cases in California counties: Stage 2 results

*A self-contained summary of `outputs/stage2/REPORT.md` (generated 2026-12-07). It assumes no
knowledge of the project. A glossary is at the end.*

---

## 1. What this study is about

West Nile virus (WNV) is spread by mosquitoes, and human cases in California arrive each
summer and autumn. This study asks: **can we forecast how many cases each of California's 58
counties will report, one, two or four weeks ahead?** Forecasts like this could help public
health staff decide where and when to put mosquito control and warnings.

An earlier, separate study on the same data tried to predict cases **from weather alone**, and
found that weather added essentially nothing. It also could not tell a big season from a small
one. This study takes a different approach: it lets the forecasts use **recent case counts**
(this county's and its neighbours' cases in the last few weeks, and the season's running
total), as well as weather.

The study was **pre-registered**. Every model, score and decision rule was written down and
frozen on 2026-12-06, before any forecast was made. Any change since then is logged, with the
reason, in `DEVIATIONS.md`. Section 8 lists the changes made while the forecasts were running.
Pre-registration keeps the results honest: nothing was tuned after looking at the results.

This document reports **Stage 2**: testing every model on the past seasons, 2006–2025.
**Stage 3**, a single final test on 2026, has not been done yet.

## 2. The answers in brief

1. **Do recent cases help?** Yes, clearly. All four main models beat a baseline that knows only
   the usual seasonal pattern, at every horizon. They win in 17–20 of the 20 test seasons.
   - The gain shrinks with the horizon: largest one week ahead, smallest four weeks ahead.
   - It is real but modest in absolute terms, because most county-weeks have zero cases and
     zero is easy to forecast.
2. **Which model is best?**
   - The **ensemble E**, an average of a statistical model and a machine-learning model, has
     the best average score in every analysis.
   - The machine-learning model **L** is so close to E that the two cannot be told apart.
   - The pre-registered rule picks the **simpler of tied models**, so the chosen final model is
     **L (LightGBM)**.
   - The epidemic-spread model **H** comes last of the four.
3. **Does weather add anything once recent cases are known?** No. Adding weather never
   improved any model. For LightGBM it made forecasts slightly but measurably worse in three of
   the four analyses.
4. **Can the models tell big seasons from small ones?** Yes, which the earlier weather-only
   study could not do.
   - Forecast season totals correlate strongly with actual season totals: 0.88–0.94 in the
     main analysis.
   - Single seasons can still be off by a factor of about 1.3–1.5 (median) and up to about 2.
   - The statewide 90% forecast ranges contain the real count 83–87% of the time, slightly
     less often than they should.
5. **Where do the forecasts help?** (Descriptive, added after the main results; section 11.)
   Mostly in Los Angeles, Orange, Riverside, San Bernardino, Kern, Butte and Sacramento,
   where season size swings a lot from year to year. In much of the Central Valley they add
   little to the usual seasonal pattern.

## 3. The set-up

**What is forecast.** The number of human WNV cases reported in each county in each week.
- Data: 58 counties, seasons 2006–2025, from the project's processed weekly file. It combines
  cases, population and weather.
- The main scoring window is **weeks 22–44 of the year**, roughly June to October, when almost
  all cases occur.
- A second window, **weeks 22–51**, also covers the late-season tail, because late reports have
  grown over time.
- About **92% of county-weeks have zero cases**.

**Horizons.** Forecasts are made **1, 2 and 4 weeks ahead** ("h = 1, 2, 4"). **Four weeks is
the main horizon**, because that is useful lead time for a public health response. A forecast
four weeks ahead may use only data known four weeks earlier: the cases and weather up to then.

**How the models are tested.** A model is always scored on seasons it never saw while being
fitted. Two schemes are used:

| Scheme | How it works | Test seasons |
|---|---|---|
| **Leave one season out** (main) | Fit on 19 seasons, forecast the 20th; repeat for each season | 20 (2006–2025) |
| **Forward in time** (required second check) | Fit only on seasons before the test season, as in real life | 15 (2011–2025) |

So there are **four analyses**: two windows × two schemes. The main one, which also makes the
final decision, is **weeks 22–44, leave one season out**. The other three are reported in
full as checks on it.

## 4. The models

| Label | What it is, in plain terms |
|---|---|
| **S** (baseline) | Knows only each county's usual level and the usual shape of the season. It forecasts the same "typical year" every year. Every other model is compared with it. |
| **G** | A statistical regression model (a GAM, which fits smooth curves) that starts from S and adds four recent-case inputs: the county's cases in the latest known week; its last 4 weeks; its neighbouring counties' last 4 weeks; and the season-to-date total. |
| **L** | A machine-learning model (LightGBM, a collection of decision trees) with the same information: county, week of the year and the same recent-case inputs. |
| **E** | The ensemble: the plain average of G's and L's forecasts (weights fixed at ½, not fitted). |
| **H** | An epidemic-spread model (hhh4). Cases come from a background rate, plus spread from the county's own recent cases, plus spread from neighbouring counties. Unlike G and L it does not use the season-to-date total. |
| **G+W, L+W, H+W** | The same models with weather added: temperature, humidity and rainfall over the previous weeks (up to 16 weeks back). Used only to answer question 3. |
| **E3** | Average of G, L and H. Reported for interest. |

Every model forecasts a full probability distribution, not just one number. For example: "70%
chance of 0 cases, 20% chance of 1, 7% of 2, …". This is what the scores below assess.

## 5. How forecasts are scored and compared

**Main score: the log score.** For each county-week, take the probability the forecast gave to
the number of cases that actually happened, and take its logarithm.
- Higher (closer to 0) is better.
- A forecast that confidently said "0 cases" in a week with 5 cases is punished heavily.
- Scores are averaged over all county-weeks of a season, then over seasons.
- **Reading the numbers:** a model whose log score is **0.015 higher** than another's gives, on
  average, about **1.5% more probability** to what actually happened in each county-week.
  That sounds small. But it is an average over tens of thousands of county-weeks, most of them
  zero-case weeks that every model forecasts well, so the gains are concentrated in the weeks
  with cases.

**Other scores (reported, not used for decisions):**
- CRPS, another accuracy score for whole distributions;
- the error in statewide weekly totals;
- the error in the timing of the season's peak;
- coverage: how often the real count fell inside the forecast's 50% and 90% ranges.

**Judging uncertainty.** Each comparison is done season by season: model A's score minus model
B's score, in each test season. The **bootstrap** then resamples the seasons 10,000 times to see
how much the average difference could vary by chance. A model "clearly beats" another only if
the whole uncertainty interval is above zero. When several comparisons are made at once, the
intervals are widened (Bonferroni correction) so that a "clear" result is not just luck from
making many comparisons.

**The five decision rules, fixed in advance:**

| Rule | Question | What counts as "yes" |
|---|---|---|
| **R1** | Does each main model beat S? | 95% interval for (model − S) entirely above 0 |
| **R2** | Which main models beat which? | 99.17% interval entirely on one side of 0, at h = 4 |
| **R3** | Does weather help? | 98.3% interval for (model+W − model) entirely above 0, at h = 4 |
| **R4** | Which single model goes forward to the 2026 test? | Best score at h = 4. Models statistically tied with the best are kept, and the tie is broken at h = 2, then h = 1, then by simplicity: G simplest, then H, then L, then E. **Only the main analysis decides.** |
| **R5** | Does it get season size and uncertainty right? | "Tracks season size": correlation of forecast and actual season totals above 0 (95% interval). "Correct coverage": statewide 90% ranges contain the truth 85–95% of the time and 50% ranges 40–60% |

## 6. Results

### Question 1: Do recent cases beat the baseline?

**Yes, for every main model, at every horizon, in all four analyses.**

Gain in log score over S, **4 weeks ahead**. Each cell shows the mean gain, its 95% interval,
and the number of seasons won.

| Model | Main: weeks 22–44, leave-one-out (20 seasons) | Weeks 22–44, forward (15) | Weeks 22–51, leave-one-out (20) | Weeks 22–51, forward (15) |
|---|---|---|---|---|
| **E** | **+0.0151** [0.0103, 0.0209], 19/20 | **+0.0148** [0.0094, 0.0215], 14/15 | **+0.0144** [0.0097, 0.0205], 20/20 | **+0.0149** [0.0086, 0.0223], 15/15 |
| **L** | +0.0146 [0.0093, 0.0208], 19/20 | +0.0130 [0.0074, 0.0190], 12/15 | +0.0141 [0.0093, 0.0204], 20/20 | +0.0130 [0.0073, 0.0198], 14/15 |
| **G** | +0.0122 [0.0080, 0.0175], 19/20 | +0.0122 [0.0067, 0.0189], 13/15 | +0.0119 [0.0075, 0.0177], 19/20 | +0.0125 [0.0062, 0.0197], 13/15 |
| **H** | +0.0105 [0.0056, 0.0164], 17/20 | +0.0105 [0.0055, 0.0167], 13/15 | +0.0096 [0.0048, 0.0156], 17/20 | +0.0103 [0.0043, 0.0170], 13/15 |

**The gain is larger at shorter horizons.** In the main analysis E gains +0.028 one week
ahead, +0.024 two weeks ahead and +0.015 four weeks ahead. Recent cases are most informative
about the near future.

Another view of the same improvement: the error in **statewide weekly totals** (main analysis,
4 weeks ahead) falls from **7.6 cases per week for S** to 5.2–5.7 for G, L and E.

### Question 2: Which model is best?

**Ranking by average score at 4 weeks ahead: E > L > G > H, in every analysis.**

Which differences are clear (R2, 4 weeks ahead):

| Comparison | Main | Weeks 22–44 forward | Weeks 22–51 leave-one-out | Weeks 22–51 forward |
|---|---|---|---|---|
| E vs L | no clear difference | no clear difference | no clear difference | no clear difference |
| E vs G | **E better** | **E better** | **E better** | **E better** |
| E vs H | **E better** | **E better** | **E better** | **E better** |
| L vs G | no clear difference | no clear difference | no clear difference | no clear difference |
| L vs H | **L better** | no clear difference | **L better** | no clear difference |
| G vs H | no clear difference | no clear difference | no clear difference | **G better** |

**The final choice (R4).**
- In the main analysis, E is best at every horizon, but L is statistically tied with E at
  every horizon (in the main analysis, E's lead over L at h = 4 is 0.0005, interval −0.0012 to
  +0.0022).
- The rule therefore keeps both and picks the simpler one: **L**.
- The same choice comes out of two of the three other analyses. Only weeks 22–51 forward picks
  E, because there E pulls clearly ahead of L at h = 2.
- **L is the model that will be tested on 2026 in Stage 3** (together with S, for comparison).

**In plain terms:** averaging the statistical and machine-learning models is slightly better
than either alone, but not by enough to be sure. The machine-learning model alone does as well
as can be distinguished. The epidemic-spread model H is consistently the weakest of the four.
That is probably partly because it lacks the season-to-date total, which tells the other models
whether the current season is running big or small.

Adding H to the ensemble (E3) gives the same score as E at 4 weeks ahead (−0.2763 for both in
the main analysis), so H adds nothing that G and L lack.

### Question 3: Does weather add anything?

**No.** Weather never clearly improved any model. Its effect was close to zero or negative:

| 4 weeks ahead, main analysis | Change in log score from adding weather | Seasons improved |
|---|---|---|
| G+W vs G | −0.0008 [−0.0035, +0.0019] | 9 of 20 |
| L+W vs L | **−0.0026 [−0.0045, −0.0007]**: clearly worse | 4 of 20 |
| H+W vs H | −0.0014 [−0.0036, +0.0006] | 9 of 20 |

The same holds in the other three analyses. L+W is clearly worse in three of the four.
- A likely reason, supported by check C6 below: with many extra weather inputs, LightGBM fits
  the training seasons too closely ("overfits") and forecasts new seasons less well.
- This agrees with the earlier weather-only study. Once recent cases are known, weather carries
  no extra usable signal at these horizons.

### Question 4: Season size and honest uncertainty

**Do the models know whether a season is big or small?** Yes. Each test season's forecast
total (summed over its weeks), compared with the actual total, 4 weeks ahead:

| Model | Main: correlation [95% interval] | Typical factor off | Weeks 22–44 forward: correlation |
|---|---|---|---|
| **G** | 0.94 [0.90, 0.98] | 1.29× | 0.91 |
| **E** | 0.92 [0.86, 0.97] | 1.36× | 0.89 |
| **L** | 0.89 [0.79, 0.97] | 1.44× | 0.84 |
| **H** | 0.88 [0.78, 0.96] | 1.44× | 0.80 |
| **S** (baseline) | −0.77 | 1.71× | −0.09 |

- **"Typical factor off"** is the median ratio between forecast and actual season totals. 1.36×
  means a typical season's total is off by about a third in one direction or the other.
- Example (E, main analysis): the big 2014 season came in at 1.42× its forecast total, and 2025
  at 0.54×.
- **The baseline S cannot track season size at all.** It forecasts the same typical season
  every year. Its negative correlation is mechanical: when a big season is left out of the
  training data, the "typical year" S learns is smaller, so S forecasts *less* in exactly the
  big seasons.

**Are the uncertainty ranges honest?** For a 90% range we want the truth inside it about 90%
of the time (the rule accepts 85–95%). For a 50% range, 40–60%.

| Statewide weekly totals, 4 weeks ahead | 90% range contains truth | 50% range contains truth | Meets R5 (both parts) |
|---|---|---|---|
| G | 86% | 58% | yes (main analysis) |
| E | 85% | 58% | yes (main analysis) |
| L | 87% | 57% | yes (main analysis) |
| H | 83% | 55% | no (90% range too narrow) |

- In the **forward-in-time** analyses the ranges are a little too narrow: 80–86% for the 90%
  ranges. Only L passes, and only in weeks 22–44.
- Overall, the statewide ranges are **slightly overconfident**, especially when forecasting
  forward in time.
- At the single county-week level, the 90% ranges contain the truth about 98.5% of the time.
  This is expected rather than a flaw: most county-weeks are forecast as "very probably zero",
  and zero is what happens.

## 7. Quality checks

| Check | What it asks | Result |
|---|---|---|
| **Data integrity** | Same observed counts for every model; scores recomputed independently | Passed. Every test season has the expected 1,334 (or 1,740) county-weeks. Scores recomputed in Python match R to 10⁻¹². |
| **C1 Fitting succeeded** | Did every model fit converge? | Yes: every fit of S, G, L, H and their weather versions converged, with no warnings (the ensembles need no fitting). All 1,750 test runs finished. |
| **C2 Curve flexibility** (G, S) | Do G's smooth curves have enough room to bend? | Often flagged, even after the allowed one-time doubling of flexibility (for example, in 64 of 105 G fits the neighbour-cases curve stayed flagged). The plan treats this as report-only. It suggests G could gain a little from more flexible curves, which would not change the ranking above. |
| **C3 Right number of zeros** | Does each model forecast the right share of zero-case weeks? | Yes: within 0.6 percentage points everywhere (actual ≈ 92%). A few minor mismatches at rare counts (15–16 cases) in the forward analyses. |
| **C5 Leftover patterns** | After the forecast, are the errors in consecutive weeks still related? | No: all below the 0.2 flag (largest 0.08). |
| **C6 LightGBM overconfidence** | How much tighter does L fit training data than new data? | L fits training data about 2× more tightly than new seasons, and **L+W 6–11× more tightly**. This is why L's uncertainty was set from held-out data, and it explains why weather hurt L. |
| **C7 Drift over time** | In forward testing, do forecasts get worse in later years? | **Yes, for every model.** The ratio of actual to forecast season totals falls over 2011–2025 (Spearman ρ ≈ −0.7): recent seasons came in smaller than models trained on earlier years expected. Section 9 discusses this. |
| **C8 hhh4 stability** | Do H's simulated case counts stay realistic? | After the two fixes in section 8: yes. No simulated county-week exceeded the 400-case limit (largest 381). |
| **S reproducibility** | Does this study's S match the earlier study's S? | Close but not identical: season scores agree within 0.00014, while individual forecast means differ by up to 2.7%. This does not affect any comparison, because all comparisons here use this study's own S. It is noted for follow-up. |

## 8. Changes made during the run (all logged before any result was seen)

The runs took about 9 hours of computing in total. Two changes to model H were needed along the
way. Both were decided with the plan author **before any score was looked at**.

1. **H's forecast method two and four weeks ahead (DEVIATIONS D14).**
   - H naturally forecasts one week ahead. The plan had it reach 2 or 4 weeks ahead by
     simulating week by week, feeding each simulated week into the next.
   - In 175 of 420 test runs, these simulations "exploded" to unrealistic counts: thousands to
     billions of cases in a county-week.
   - The plan had named a backup in advance: fit H to predict h weeks ahead **directly** from
     the counts h weeks earlier, as G and L already do. This was applied to all H and H+W
     forecasts at 2 and 4 weeks, so every season uses the same method.
2. **H's uncertainty ranges (D15).**
   - After change 1, 14 runs still exploded. All 14 came from a step that randomly varied H's
     fitted settings to widen its statewide uncertainty ranges. In seasons with little training
     data, a few of those random variations were extreme.
   - H now builds its ranges from its fitted settings, exactly as L does. Every H and H+W
     forecast was rerun this way.
   - Consequence: H's and L's statewide ranges leave out uncertainty in the fitted settings,
     which may make them slightly narrower than they should be. G's ranges include it.
3. **A diagnostic after the fact** confirmed that both changes were needed:
   - 63 of the original 175 explosions came from the week-by-week simulation itself (fixed by
     change 1);
   - 112 came only from the random variation of settings (fixed by change 2).

Other logged changes concern how the computer runs were organised: running unattended, and
restarting after interruptions. They do not affect any result. Every run resumes exactly where
it stopped, and each test season's result is the same whichever run produced it.

## 9. Limitations

- **Counts are final, not "as known at the time".** The data hold the final case counts. In a
  real forecasting week, the most recent counts would be incomplete because of reporting
  delays. This flatters all recent-case models, most of all at 1 week ahead. The 4-week results
  are the most realistic.
- **Recent seasons were over-forecast (check C7).** Forecasting forward in time, every model's
  forecasts for the latest seasons were too high. In the main analysis, too, 2025's actual
  total was about half of E's forecast. Possible causes are genuinely smaller recent seasons, or changes in testing
  and reporting. The models have no year trend, by design. Anyone using them in practice
  should watch for this.
- **Statewide uncertainty ranges are slightly too narrow**, especially forward in time. For L
  and H they leave out uncertainty in the fitted settings (section 8).
- **The gains are modest in absolute terms.** They are consistent (most seasons) and clear
  (intervals above zero), but recent cases improve rather than transform the forecasts.
- **2026 will not be a fully blind test.** The 2026 counts (weeks 22–35) were already seen in
  the earlier study. Stage 3 still uses them only once, for the model chosen here.

## 10. What happens next

**Stage 3** will forecast 2026 (weeks 22–35) once, with the chosen model **L** and the
baseline S, and write the final report. Stage 3 starts only after the plan author has reviewed
these Stage 2 results.

## 11. County-level results (descriptive, added after the main results)

Sections 6–7 pool all 58 counties. This section asks **where** the forecasts help. It was
added after the main results had been read, so it is **descriptive only**. It changes no
decision: L remains the chosen model whatever it shows, and no county result is labelled
"pass" or "fail". Every measure and the county list were fixed (DEVIATIONS D16) before any
county score was computed.

**Which counties.** Every county that had cases in **at least 15 of the 20 seasons**: 18
counties holding about 91% of all cases. The other 40 counties are scored together as one
group.
- The reason is that each county's uncertainty interval is built by resampling its seasons,
  and seasons with no cases in that county carry almost no information. A county needs cases
  in most seasons for its own result to mean anything.
- The 15-of-20 cut is a judgement call: the data show no natural break.

**Model and set-up:** L, the chosen model, 4 weeks ahead, weeks 22–44, leave one season out.
Full tables for S, G, L, E and H, all horizons and the forward-in-time check are in
`outputs/stage2/county/`.

![Gain over the baseline by county](county/fig_county_gain_h4.png)

| County | Cases, 20 seasons | Gain over S [95% interval] | Seasons better than S | Avg. error per week, cases (L / S) | Forecast chance of ≥1 case: weeks with cases / weeks without | Season-total correlation | Typical factor off, season total |
|---|---|---|---|---|---|---|---|
| Los Angeles | 1,389 | **+0.087** [0.032, 0.147] | 16/20 | 2.28 / 3.05 | 65% / 28% | 0.84 | 1.58× |
| Orange | 551 | **+0.180** [0.047, 0.394] | 17/20 | 1.21 / 1.61 | 47% / 20% | 0.90 | 2.02× |
| Kern | 421 | **+0.149** [0.028, 0.354] | 16/20 | 0.90 / 1.17 | 44% / 23% | 0.74 | 1.30× |
| Stanislaus | 322 | **+0.020** [0.004, 0.037] | 12/20 | 0.72 / 0.73 | 41% / 21% | 0.47 | 1.38× |
| Riverside | 320 | **+0.094** [0.027, 0.191] | 17/20 | 0.78 / 0.88 | 45% / 17% | 0.81 | 1.90× |
| Fresno | 263 | +0.004 [−0.024, 0.029] | 13/20 | 0.69 / 0.71 | 38% / 21% | 0.60 | 1.62× |
| Butte | 257 | **+0.071** [0.051, 0.091] | 18/20 | 0.62 / 0.71 | 43% / 16% | 0.85 | 1.73× |
| San Bernardino | 209 | **+0.058** [0.019, 0.101] | 13/20 | 0.53 / 0.62 | 38% / 16% | 0.84 | 1.87× |
| Sacramento | 185 | **+0.028** [0.008, 0.048] | 16/20 | 0.56 / 0.60 | 33% / 17% | 0.82 | 1.94× |
| Tulare | 167 | −0.003 [−0.020, 0.013] | 10/20 | 0.49 / 0.50 | 31% / 17% | 0.53 | 1.29× |
| San Joaquin | 145 | +0.001 [−0.013, 0.015] | 12/20 | 0.41 / 0.42 | 28% / 16% | 0.47 | 1.23× |
| Yolo | 126 | +0.002 [−0.022, 0.022] | 13/20 | 0.40 / 0.41 | 27% / 14% | 0.49 | 1.86× |
| Glenn | 82 | +0.021 [−0.003, 0.042] | 16/20 | 0.26 / 0.29 | 21% / 10% | 0.41 | 2.18× |
| Placer | 77 | +0.009 [−0.014, 0.025] | 17/20 | 0.26 / 0.27 | 22% / 10% | 0.60 | 1.53× |
| Merced | 73 | +0.009 [−0.012, 0.030] | 13/20 | 0.25 / 0.25 | 20% / 10% | 0.68 | 1.93× |
| Contra Costa | 62 | +0.005 [−0.006, 0.015] | 13/20 | 0.22 / 0.22 | 18% / 9% | 0.54 | 1.21× |
| Kings | 59 | +0.005 [−0.005, 0.016] | 13/20 | 0.21 / 0.22 | 16% / 9% | 0.66 | 1.75× |
| Madera | 51 | −0.004 [−0.011, 0.002] | 8/20 | 0.19 / 0.19 | 13% / 8% | 0.22 | 1.75× |
| Other 40 counties (pooled) | 495 | +0.003 [0.001, 0.004] | 15/20 | 0.05 / 0.05 | 12% / 2% | 0.79 | 1.78× |

*Bold: the interval lies entirely above zero. "Typical factor off" compares 1 + forecast total
with 1 + actual total, because a county's season total can be zero.*

**What the county results show**

1. **The gains are concentrated in a few counties.** L clearly beats the baseline in 8 of the
   18 counties: Los Angeles, Orange, Kern, Riverside, San Bernardino, Butte, Sacramento and
   Stanislaus.
   - In Orange and Kern the gain is about **10 times the statewide average**.
   - In the other 10 counties, including most of the southern Central Valley (Fresno, Tulare,
     San Joaquin, Madera, Merced, Kings), the gain is close to zero. The recent-case model
     does no better there than the typical-year baseline.
2. **A likely reason: how much a county's seasons vary.** Recent cases help most where season
   size swings a lot from year to year. Orange's biggest season was 36 times its typical one.
   In the Central Valley counties, seasons are steadier, so the typical-year baseline already
   does well.
   - Across the 18 counties, the gain rises with year-to-year variability (Spearman
     correlation 0.7).
   - This explanation was checked after the fact and is a pattern, not a proof.
3. **In counties with gains, the models also know when a season will be big.** Season-total
   correlations there are 0.74–0.90 (except Stanislaus, 0.47), against 0.22–0.68 in the
   counties without gains. The baseline S, which forecasts the same typical year every time,
   is negatively correlated in every county.
4. **Warning of case weeks.** In Los Angeles, L gives a 65% average chance of at least one
   case in weeks that did have cases, against 28% in weeks that didn't. The separation is
   weaker in the small counties, for example 13% vs 8% in Madera.
5. **Weekly errors are small in cases but only modestly better than the baseline.** The
   biggest improvement is in Los Angeles: an average error of 2.3 cases per week instead
   of 3.0.
6. **Single seasons can still be badly off.** In Los Angeles one season's forecast total was
   off by a factor of 13, while the typical miss was 1.6×.
7. **County-week ranges are too wide rather than too narrow.** The 90% ranges contain the
   truth 96–99% of the time, and the 50% ranges 83–92% of the time. This is mostly because of
   the many zero-case weeks, which every model forecasts confidently.
8. **Forward in time (check),** the same counties show the gains. Los Angeles, Orange,
   Riverside, San Bernardino, Kern, Butte and Sacramento keep clear gains. Stanislaus loses
   its gain, and several Central Valley counties (Fresno, San Joaquin, Tulare, Madera, Yolo)
   turn slightly negative, though not clearly so.

**What this means in practice:** the forecasts are most useful in Southern California (Los
Angeles, Orange, Riverside, San Bernardino), Kern, Butte and Sacramento. In much of the
Central Valley, they add little to knowing the usual seasonal pattern.

---

## Glossary

| Term | Meaning |
|---|---|
| **County-week** | One county in one week: the unit that is forecast |
| **Horizon (h)** | How many weeks ahead the forecast is made: 1, 2 or 4 |
| **Season** | One year's on-season weeks (22–44, or 22–51) |
| **Leave one season out** | Fit on all seasons but one, forecast that one; repeat for each |
| **Forward in time** | Fit only on earlier seasons, forecast the next, as in real use |
| **Log score** | Log of the probability the forecast gave to what happened. Higher is better. A difference of 0.01 ≈ 1% more probability on the outcome |
| **CRPS** | Another score for probability forecasts: how far the forecast distribution is from the outcome. Lower is better |
| **Bootstrap** | Resampling the test seasons many times to see how much a result could vary by chance |
| **Interval [a, b]** | The range a result plausibly lies in. "Entirely above 0" means a clear improvement |
| **Bonferroni correction** | Widening intervals when making several comparisons, so that "clear" results are not due to chance |
| **Coverage** | How often the real value fell inside the forecast's range (for example, the 90% range should contain it about 90% of the time) |
| **Ensemble** | A forecast made by averaging other models' forecasts |
| **GAM** | Generalised additive model: a regression model that fits smooth curves |
| **LightGBM** | A machine-learning method that combines many small decision trees |
| **hhh4** | A statistical model of disease spread: background cases, plus spread within a county, plus spread from neighbouring counties |
| **Overfitting** | Fitting the training data so closely that the model does worse on new data |
| **Pre-registration** | Fixing all methods and decision rules before seeing any results |

## Where the details are

- Full tables for all four analyses, all checks and run times: `outputs/stage2/REPORT.md`.
- Season-by-season scores: `outputs/stage2/season_scores.csv`. All comparisons:
  `outputs/stage2/comparisons.csv`.
- The frozen plan: `ANALYSIS_PLAN_frozen_2026-12-06.md`. Methods: `STAGE1_PROPOSAL.md`.
  Every change: `DEVIATIONS.md`.
