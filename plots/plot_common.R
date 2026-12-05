# Shared setup for the plot scripts in plots/: project paths, data loading, the
# covariate list, colors and the ggplot theme.
#
# Sourced by new_time_series.R, wnv_case_histograms.R and wnv_scatter.R.

suppressPackageStartupMessages({
  library(ggplot2)
  library(dplyr)
  library(tidyr)
  library(scales)
})

# Locate the project root from the calling script's path, or fall back to the working directory.
script_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
script_dir <- if (length(script_arg)) dirname(normalizePath(sub("^--file=", "", script_arg))) else getwd()
root <- if (file.exists(file.path(script_dir, "..", "src", "config.py"))) {
  normalizePath(file.path(script_dir, ".."))
} else {
  getwd()
}
data_path <- file.path(root, "data", "processed", "ca_wnv_weather_weekly.csv")
plots_dir <- file.path(root, "plots")

df <- read.csv(data_path, colClasses = c(fips = "character"))
df$week_start <- as.Date(df$week_start)
df$sph <- df$sph * 1000  # kg/kg -> g/kg, easier to read

# Incidence uses 2010-2019 only: every year in it comes from the Census co-est2020
# release. 2020 onward comes from co-est2025, and statewide population drops ~375k
# between 2020 and 2021 at that switch.
inc_years <- 2010:2019

# Non-repetitive covariates. Excluded: every *_lag column, n_days (data coverage),
# log_pop (repeats population), usdm_d1plus (sum of d1-d4), pop_carried_forward.
covariates <- tribble(
  ~var,          ~label,                                            ~unit,
  "tmax",        "Mean daily maximum temperature",                  "°C",
  "tmin",        "Mean daily minimum temperature",                  "°C",
  "tavg",        "Mean daily average temperature",                  "°C",
  "prcp_total",  "Total weekly precipitation",                      "mm",
  "rmax",        "Mean daily maximum relative humidity",            "%",
  "rmin",        "Mean daily minimum relative humidity",            "%",
  "sph",         "Mean specific humidity",                          "g/kg",
  "vpd",         "Mean vapor pressure deficit",                     "kPa",
  "usdm_d0",     "Area in D0 (abnormally dry)",                     "% of county",
  "usdm_d1",     "Area in D1 (moderate drought)",                   "% of county",
  "usdm_d2",     "Area in D2 (severe drought)",                     "% of county",
  "usdm_d3",     "Area in D3 (extreme drought)",                    "% of county",
  "usdm_d4",     "Area in D4 (exceptional drought)",                "% of county",
  "usdm_dsci",   "Drought Severity and Coverage Index",             "DSCI, 0-500",
  "population",  "Population",                                      "people"
)

# Categorical slots 1 and 2 of the reference palette (validated colorblind-safe pair).
col_cases <- "#2a78d6"
col_cov <- "#eb6834"
ink_2 <- "#52514e"

theme_wnv <- theme_minimal(base_size = 12) +
  theme(
    plot.title = element_text(face = "bold", size = 14),
    plot.subtitle = element_text(color = ink_2, size = 10, lineheight = 1.1),
    plot.caption = element_text(color = ink_2, size = 8, hjust = 0),
    plot.caption.position = "plot",
    plot.title.position = "plot",
    axis.title = element_text(color = ink_2, size = 10),
    axis.text = element_text(color = ink_2),
    legend.position = "top",
    legend.justification = "left",
    legend.title = element_blank(),
    legend.text = element_text(color = "#1f1f1e", size = 10),
    panel.grid.minor = element_blank(),
    panel.grid.major = element_line(color = "#e4e3df", linewidth = 0.3),
    plot.background = element_rect(fill = "white", color = NA),
    plot.margin = margin(12, 16, 10, 12)
  )

source_note <- "Source: data/processed/ca_wnv_weather_weekly.csv (CDPH cases; NOAA nClimGrid; gridMET; US Drought Monitor; Census)."

save_plot <- function(p, path, width = 10, height = 5.5, dpi = 300) {
  dir.create(dirname(path), showWarnings = FALSE, recursive = TRUE)
  ggsave(path, p, width = width, height = height, dpi = dpi, bg = "white")
  cat("Wrote", sub(paste0(plots_dir, "/"), "", path, fixed = TRUE), "\n")
}
