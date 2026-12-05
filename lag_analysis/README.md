# Weather lag analysis (for visualizations)

Picks one lag each for average temperature (`tavg`), humidity (`sph`, specific humidity) and
total precipitation (`prcp_total`), for use in the project's plots. **Modeling does not use
these lags**; `model_prediction/` has its own pre-specified setup.

Rebuild everything from the merged dataset (`data/processed/ca_wnv_weather_weekly.csv`):

```bash
python lag_analysis/lag_correlation.py      # about 1-2 minutes
python lag_analysis/lag_correlation.py --plot-only   # redraw lag_correlation.png from outputs/, seconds
```

## Outputs (`outputs/`)

| File | Contents |
|---|---|
| `chosen_lags.json` | `"lags": {"tavg": 8, "sph": 8, "prcp_total": 8}`, plus how each was chosen |
| `lag_correlations.csv` | Pooled correlation, 95% interval, per-county median and IQR, for every version × variable × lag 0–12 |
| `per_county_correlations.csv` | Each county's correlation (27 counties with ≥ 20 case weeks) |
| `lag_correlation.png` | Slide figure: one panel per variable, raw vs. seasonal anomaly |

## Presentation and paper figures (R)

```bash
Rscript lag_analysis/plot_lag_correlation.R   # run after the Python script
```

Reads the three output files above (it recomputes nothing). Writes `.png` (300 dpi) and `.pdf`:

| File | Use |
|---|---|
| `lag_correlation_slide` | Three panels, 16:9 slide (13.33 × 7.5 in) |
| `lag_correlation_paper` | Three panels, single page width (6.5 in). Set `PAPER_INCLUDE_TITLES <- FALSE` to drop the title and caption |
| `lag_correlation_temperature` | Temperature only, 16:9 slide |

Needs ggplot2, dplyr and jsonlite (`install.packages(c("ggplot2", "dplyr", "jsonlite"))`).
The shared theme, colors and save helper for all project ggplot figures are in
[`R/theme_wnv.R`](../R/theme_wnv.R). The older `lag_correlation.png` is the Python script's
quick-look figure.

## Reading the lags in a plot script

```python
import json
LAGS = json.load(open("lag_analysis/outputs/chosen_lags.json", encoding="utf-8"))["lags"]
# LAGS["tavg"] -> 8
```

```r
lags <- jsonlite::read_json("lag_analysis/outputs/chosen_lags.json")$lags
# lags$tavg -> 8
```

A lag of *k* means weather from *k* weeks before the week a case was **reported**. Shift
within each county by date, e.g. match on `week_start - 7*k days`, never by row position.

## Method in brief

- Case weeks 2006–2025. 2026 (the held-out modeling year) is excluded everywhere, including
  from the seasonal averages.
- Spearman correlation, because cases are mostly zeros and skewed. Weather is lagged by joining
  on (county, date), so a lag never crosses counties or gaps. A check confirms the shifted
  values equal the pipeline's own `*_lag1…8` columns.
- **Raw** version: values as they are. **Seasonal anomaly** version: each variable ranked
  within its county × week-of-year group (one value per year), so it measures "unusual for
  this county at this time of year". The lags are chosen from the anomaly version.
- 95% intervals come from resampling whole years (2,000 replicates).
- Lag rule: take the strongest anomaly correlation. If it lies outside the plausible window
  and a statistically tied lag lies inside it, take that lag instead. If no lag reaches
  |ρ| ≥ 0.05 with an interval excluding 0, fall back to the biologically expected lag
  (8 weeks: about 2–4 weeks from weather to symptom onset in the literature, plus about
  5 weeks from onset to CDPH report).

## Result

Raw correlations are moderate and peak at 9–10 weeks (temperature +0.26, humidity +0.17,
precipitation −0.15), but that is the seasonal cycle: weather peaks in July and cases peak in
September–October. Once the seasons are removed, no lag from 0 to 12 weeks shows a
relationship for any variable (|ρ| ≤ 0.02). That also holds with 4-week averages and without
the week 52/53 catch-up reports. So all three lags are **biological defaults, not
data-driven**, and the config flags them that way (`"meaningful_relationship": false`).

A literal "value minus seasonal mean" anomaly (`anomaly_minus_mean` in the CSV) shows
precipitation at about −0.10. That is an artifact: with mostly-zero data, the ranks of those
differences still track the calendar. The rank-within-group version removes it.
