# Lag correlation figures for presentations and the paper (ggplot2 version).
#
# Reads the outputs of lag_analysis/lag_correlation.py; it does not recompute anything:
#   lag_analysis/outputs/lag_correlations.csv         pooled correlations and per-county IQR
#   lag_analysis/outputs/per_county_correlations.csv  used only to check the county count
#   lag_analysis/outputs/chosen_lags.json             marked lag, years, county threshold
#
# Writes to lag_analysis/outputs/ (each as .png at 300 dpi and .pdf):
#   lag_correlation_slide        three panels, 16:9 slide (13.33 x 7.5 in)
#   lag_correlation_paper        three panels, single page width (6.5 x 3.9 in)
#   lag_correlation_temperature  temperature only, 16:9 slide
#
# Run from the repo root:  Rscript lag_analysis/plot_lag_correlation.R
# Packages: ggplot2, dplyr, jsonlite (theme in R/theme_wnv.R)

suppressPackageStartupMessages({
  library(ggplot2)
  library(dplyr)
  library(jsonlite)
})

# Locate the project root from this script's path, or fall back to the working directory.
script_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
script_dir <- if (length(script_arg)) dirname(normalizePath(sub("^--file=", "", script_arg))) else getwd()
root <- if (file.exists(file.path(script_dir, "..", "R", "theme_wnv.R"))) {
  normalizePath(file.path(script_dir, ".."))
} else {
  getwd()
}
source(file.path(root, "R", "theme_wnv.R"))
out_dir <- file.path(root, "lag_analysis", "outputs")

# Set to FALSE if the journal wants the title and caption in the manuscript text instead.
PAPER_INCLUDE_TITLES <- TRUE

# ------------------------------------------------------------------ inputs
lag_table  <- read.csv(file.path(out_dir, "lag_correlations.csv"))
per_county <- read.csv(file.path(out_dir, "per_county_correlations.csv"))
config     <- fromJSON(file.path(out_dir, "chosen_lags.json"))

panel_titles <- c(tavg = "Average temperature",
                  sph = "Specific humidity",
                  prcp_total = "Total precipitation")
series_labels <- c(anomaly = "Seasonal anomaly (season removed)", raw = "Raw values")

# The labels and caption below say the marked lag is literature-based. Stop if a rebuild of
# the Python analysis ever finds a real relationship, so the wording gets revisited.
meaningful <- vapply(config$details, function(d) isTRUE(d$meaningful_relationship), logical(1))
if (any(meaningful)) {
  stop("chosen_lags.json now reports a meaningful relationship for: ",
       paste(names(meaningful)[meaningful], collapse = ", "),
       ". Update the '(literature-based)' label and caption before using these figures.")
}

n_counties <- length(config$counties_in_per_county_summary)
stopifnot(n_counties == length(unique(per_county$county)),
          all(lag_table$n_counties[lag_table$version %in% names(series_labels)] == n_counties))
years    <- config$case_years_used
min_cw   <- config$min_case_weeks_per_county
excluded <- config$excluded_year

curves <- lag_table |>
  filter(version %in% names(series_labels), variable %in% names(panel_titles)) |>
  mutate(series = factor(version, levels = names(series_labels), labels = series_labels),
         panel  = factor(variable, levels = names(panel_titles), labels = panel_titles))

marked <- tibble(variable = names(config$lags), lag = unlist(config$lags)) |>
  filter(variable %in% names(panel_titles)) |>
  mutate(panel = factor(variable, levels = names(panel_titles), labels = panel_titles))
lag_text <- if (length(unique(marked$lag)) == 1) {
  sprintf("%d-week lag", marked$lag[1])
} else {
  "Marked lag"
}

# Shared y-range for all panels (and all three figures). Each figure adds its own headroom
# above the bands for the lag label, since smaller panels need more of it.
y_lo <- floor(min(curves$county_q25, curves$pooled_corr) * 20) / 20 - 0.02
y_data_hi <- ceiling(max(curves$county_q75, curves$pooled_corr) * 20) / 20

title    <- "Weather and WNV cases line up by season, not week to week"
subtitle <- paste("Raw values (dashed) rise and fall together with the seasons; once each",
                  "county's usual seasonal pattern is removed (solid), the correlation is",
                  "near zero at every lag.")
caption <- sprintf(paste(
  "Spearman correlation between weekly WNV cases and weather k weeks earlier;",
  "lines pool all county-weeks. Case weeks %d–%d; %d excluded.",
  "Bands = middle 50%% of per-county correlations (%d counties with ≥%d case weeks).",
  "Seasonal anomaly = each variable ranked within its county and week of year.",
  "%s based on a 2–4 week weather-to-onset delay (Soverow et al. 2009)",
  "plus a ~5 week onset-to-report delay in CDPH data."),
  years[1], years[2], excluded, n_counties, min_cw, lag_text)

# ------------------------------------------------------------------ plot
lag_plot <- function(data, marks, base_size, x_breaks, label_text, wrap_sub, wrap_cap,
                     titles = TRUE, facet = TRUE, title_text = title, headroom = 0.07) {
  pt <- base_size / 13  # scale marks with the text size
  y_hi <- y_data_hi + headroom
  p <- ggplot(data, aes(lag_weeks, pooled_corr)) +
    geom_hline(yintercept = 0, colour = wnv_colors[["ink_2"]], linewidth = 0.4 * pt) +
    geom_vline(data = marks, aes(xintercept = lag), colour = wnv_colors[["reference"]],
               linewidth = 0.55 * pt, linetype = "22") +
    geom_text(data = marks, aes(x = lag - 0.25, y = y_hi, label = label_text),
              inherit.aes = FALSE, hjust = 1, vjust = 1, lineheight = 0.95,
              size = base_size * 0.85 / .pt, colour = wnv_colors[["ink_3"]]) +
    geom_ribbon(aes(ymin = county_q25, ymax = county_q75, fill = series),
                alpha = 0.13, colour = NA) +
    geom_line(aes(colour = series, linetype = series, linewidth = series)) +
    geom_point(aes(colour = series, shape = series, size = series),
               fill = "white", stroke = 0.8 * pt) +
    scale_colour_manual(values = c(wnv_colors[["focus"]], wnv_colors[["secondary"]]),
                        drop = FALSE) +
    scale_fill_manual(values = c(wnv_colors[["focus"]], wnv_colors[["secondary"]]),
                      guide = "none", drop = FALSE) +
    scale_linetype_manual(values = c("solid", "42"), drop = FALSE) +
    scale_linewidth_manual(values = c(1.5, 0.75) * pt, drop = FALSE) +
    scale_shape_manual(values = c(16, 24), drop = FALSE) +   # filled circle, open triangle
    scale_size_manual(values = c(2.6, 1.9) * pt, drop = FALSE) +
    scale_x_continuous(breaks = x_breaks, expand = expansion(add = 0.4)) +
    # No gridlines in the label headroom above the data.
    scale_y_continuous(breaks = seq(-1, y_data_hi + 1e-9, by = 0.1), limits = c(y_lo, y_hi),
                       labels = function(v) sub("^-", "−", sprintf("%.1f", v)),
                       expand = expansion(0)) +
    labs(x = "Weeks before case report week",
         y = "Correlation with WNV cases (Spearman ρ)") +
    theme_wnv(base_size = base_size)
  if (facet) p <- p + facet_wrap(~panel, nrow = 1)
  if (titles) {
    p <- p + labs(title = title_text, subtitle = wnv_wrap(subtitle, wrap_sub),
                  caption = wnv_wrap(caption, wrap_cap))
  }
  p
}

label_full <- paste(lag_text, "(literature-based)")
label_two_lines <- paste0(lag_text, "\n(literature-based)")

# 1. Slide, three panels, 16:9.
slide <- lag_plot(curves, marked, base_size = 13, x_breaks = seq(0, 12, 2),
                  label_text = label_two_lines, wrap_sub = 170, wrap_cap = 175)
wnv_save(slide, file.path(out_dir, "lag_correlation_slide"), width = 13.33, height = 7.5)

# 2. Paper, three panels, single page width (6.5 in text block).
paper <- lag_plot(curves, marked, base_size = 8.5, x_breaks = seq(0, 12, 4),
                  label_text = label_two_lines, wrap_sub = 120, wrap_cap = 135,
                  titles = PAPER_INCLUDE_TITLES, headroom = 0.13)
wnv_save(paper, file.path(out_dir, "lag_correlation_paper"), width = 6.5,
         height = if (PAPER_INCLUDE_TITLES) 4.1 else 3.0)

# 3. Temperature only, 16:9 slide. Same shared y-range, so it matches the three-panel figure.
temp <- lag_plot(filter(curves, variable == "tavg"), filter(marked, variable == "tavg"),
                 base_size = 15, x_breaks = 0:12, label_text = label_full,
                 wrap_sub = 140, wrap_cap = 150, facet = FALSE,
                 title_text = "Temperature and WNV cases line up by season, not week to week")
wnv_save(temp, file.path(out_dir, "lag_correlation_temperature"), width = 13.33, height = 7.5)

cat("Wrote lag_analysis/outputs/: lag_correlation_slide, lag_correlation_paper,",
    "lag_correlation_temperature (.png and .pdf)\n")
