# Weekly time series of every variable in the processed dataset (lag columns excluded).
#
# Each plot summarizes the 58 counties for each MMWR week:
#   - wnv_cases, population: statewide total
#   - incidence_per_100k:    statewide (total cases / total population x 100,000)
#   - everything else:       median county (line) and 10th-90th percentile of counties (band)
#
# Input:  data/processed/ca_wnv_weather_weekly.csv  (run python -m src.build_dataset first)
# Output: plots/basic_time_series_plots/<variable>.png, plus all_variables_overview.png
#
# Run from anywhere:  Rscript plots/basic_time_series.R

suppressPackageStartupMessages({
  library(ggplot2)
  library(dplyr)
  library(tidyr)
  library(scales)
})

# Locate the project root from this script's path, or fall back to the working directory.
script_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
script_dir <- if (length(script_arg)) dirname(normalizePath(sub("^--file=", "", script_arg))) else getwd()
root <- if (file.exists(file.path(script_dir, "..", "src", "config.py"))) {
  normalizePath(file.path(script_dir, ".."))
} else {
  getwd()
}
data_path <- file.path(root, "data", "processed", "ca_wnv_weather_weekly.csv")
out_dir <- file.path(root, "plots", "basic_time_series_plots")
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)

df <- read.csv(data_path, colClasses = c(fips = "character"))
df$week_start <- as.Date(df$week_start)
df$sph <- df$sph * 1000  # kg/kg -> g/kg, easier to read

# Variable, axis label, how to summarize across counties, and a short description.
vars <- tribble(
  ~var,                 ~label,                                   ~summary,     ~what,
  "wnv_cases",          "Cases",                                  "total",      "Human WNV disease cases reported (CDPH)",
  "incidence_per_100k", "Cases per 100,000",                      "incidence",  "WNV incidence",
  "tmax",               "°C",                                     "spread",     "Mean daily maximum temperature (NOAA nClimGrid)",
  "tmin",               "°C",                                     "spread",     "Mean daily minimum temperature (NOAA nClimGrid)",
  "tavg",               "°C",                                     "spread",     "Mean daily average temperature (NOAA nClimGrid)",
  "prcp_total",         "mm per week",                            "spread",     "Total weekly precipitation (NOAA nClimGrid)",
  "n_days",             "Days",                                   "spread",     "Days of NOAA weather in the week",
  "rmax",               "%",                                      "spread",     "Mean daily maximum relative humidity (gridMET)",
  "rmin",               "%",                                      "spread",     "Mean daily minimum relative humidity (gridMET)",
  "sph",                "g/kg",                                   "spread",     "Mean specific humidity (gridMET)",
  "vpd",                "kPa",                                    "spread",     "Mean vapor pressure deficit (gridMET)",
  "usdm_d0",            "% of county area",                       "spread",     "Area in D0, abnormally dry (US Drought Monitor)",
  "usdm_d1",            "% of county area",                       "spread",     "Area in D1, moderate drought (US Drought Monitor)",
  "usdm_d2",            "% of county area",                       "spread",     "Area in D2, severe drought (US Drought Monitor)",
  "usdm_d3",            "% of county area",                       "spread",     "Area in D3, extreme drought (US Drought Monitor)",
  "usdm_d4",            "% of county area",                       "spread",     "Area in D4, exceptional drought (US Drought Monitor)",
  "usdm_d1plus",        "% of county area",                       "spread",     "Area in drought, D1 or worse (US Drought Monitor)",
  "usdm_dsci",          "DSCI (0-500)",                           "spread",     "Drought Severity and Coverage Index (US Drought Monitor)",
  "population",         "People",                                 "total",      "Population, July 1 estimate (Census)",
  "log_pop",            "log(population)",                        "spread",     "Log of county population (Census)"
)

subtitles <- c(
  total     = "California total, by MMWR week",
  incidence = "California total cases / total population x 100,000, by MMWR week",
  spread    = "Line: median of the 58 counties. Band: 10th-90th percentile of counties. By MMWR week"
)

summarize_var <- function(v, how) {
  g <- group_by(df, week_start)
  s <- switch(how,
    total     = summarise(g, value = sum(.data[[v]]), lo = NA_real_, hi = NA_real_),
    incidence = summarise(g, value = sum(wnv_cases) / sum(population) * 1e5, lo = NA_real_, hi = NA_real_),
    spread    = summarise(g,
      value = median(.data[[v]], na.rm = TRUE),
      lo = quantile(.data[[v]], 0.1, na.rm = TRUE),
      hi = quantile(.data[[v]], 0.9, na.rm = TRUE)
    )
  )
  ungroup(s)
}

blue <- "#2a78d6"
theme_ts <- theme_minimal(base_size = 11) +
  theme(
    plot.title = element_text(face = "bold"),
    plot.subtitle = element_text(color = "#52514e", size = 9),
    plot.caption = element_text(color = "#52514e", size = 8),
    axis.title = element_text(color = "#52514e", size = 9),
    axis.text = element_text(color = "#52514e"),
    panel.grid.minor = element_blank(),
    panel.grid.major = element_line(color = "#e4e3df", linewidth = 0.3),
    plot.background = element_rect(fill = "white", color = NA)
  )

caption <- sprintf(
  "Source: data/processed/ca_wnv_weather_weekly.csv, MMWR %d wk %d to %d wk %d",
  min(df$mmwr_year), df$mmwr_week[which.min(df$week_start)],
  max(df$mmwr_year), df$mmwr_week[which.max(df$week_start)]
)

summaries <- list()
for (i in seq_len(nrow(vars))) {
  r <- vars[i, ]
  s <- summarize_var(r$var, r$summary)
  summaries[[r$var]] <- mutate(s, var = r$var, what = r$what)

  p <- ggplot(s, aes(week_start, value))
  if (r$summary == "spread") {
    p <- p + geom_ribbon(aes(ymin = lo, ymax = hi), fill = blue, alpha = 0.18)
  }
  p <- p +
    geom_line(color = blue, linewidth = 0.35) +
    scale_x_date(date_breaks = "2 years", date_labels = "%Y", expand = expansion(mult = 0.01)) +
    scale_y_continuous(labels = label_comma()) +
    labs(title = r$what, subtitle = subtitles[[r$summary]], x = NULL, y = r$label, caption = caption) +
    theme_ts

  ggsave(file.path(out_dir, paste0(r$var, ".png")), p, width = 10, height = 4, dpi = 200)
  cat("Wrote", paste0(r$var, ".png"), "\n")
}

# One overview image with every variable as a small panel (its own y-scale each).
all <- bind_rows(summaries) %>%
  mutate(panel = factor(paste0(var, "\n", what), levels = paste0(vars$var, "\n", vars$what)))
overview <- ggplot(all, aes(week_start, value)) +
  geom_ribbon(aes(ymin = lo, ymax = hi), fill = blue, alpha = 0.18, na.rm = TRUE) +
  geom_line(color = blue, linewidth = 0.25) +
  facet_wrap(~panel, ncol = 4, scales = "free_y") +
  scale_x_date(date_breaks = "4 years", date_labels = "%Y") +
  scale_y_continuous(labels = label_comma()) +
  labs(
    title = "All variables, California, by MMWR week",
    subtitle = paste(
      "Cases and population: statewide totals. Incidence: statewide rate.",
      "Others: median county (line) and 10th-90th percentile of counties (band). sph in g/kg."
    ),
    x = NULL, y = NULL, caption = caption
  ) +
  theme_ts +
  theme(strip.text = element_text(size = 7.5, hjust = 0), axis.text = element_text(size = 7))
ggsave(file.path(out_dir, "all_variables_overview.png"), overview, width = 14, height = 15, dpi = 170)
cat("Wrote all_variables_overview.png\n")
