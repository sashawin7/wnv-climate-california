# Histograms of county-week WNV cases and incidence (one row = one county in one MMWR week).
#
#   raw_cases/   wnv_cases, all years: all rows, rows with 1+ cases, rows with 2+ cases.
#   incidence/   incidence_per_100k, 2010-2019 only (see plot_common.R): same three subsets,
#                still filtered on raw case count.
#
# Each histogram is drawn twice: linear count axis (<name>.png) and log10 count axis
# (<name>_log.png), because zero-case rows dwarf everything else.
#
# Run from anywhere:  Rscript plots/wnv_case_histograms.R

script_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
source(file.path(if (length(script_arg)) dirname(sub("^--file=", "", script_arg)) else "plots", "plot_common.R"))
out_dir <- file.path(plots_dir, "wnv_case_histograms")

subsets <- tribble(
  ~name,          ~min_cases, ~desc,
  "all_rows",     0,          "all county-weeks",
  "cases_1plus",  1,          "county-weeks with at least 1 case",
  "cases_2plus",  2,          "county-weeks with at least 2 cases"
)

stats_line <- function(x) {
  sprintf("n = %s county-weeks.  Mean %s, median %s, max %s.",
          comma(length(x)), signif(mean(x), 3), signif(median(x), 3), signif(max(x), 3))
}

histogram <- function(d, col, title, x_lab, span, binwidth, boundary, path) {
  x <- d[[col]]
  for (log_y in c(FALSE, TRUE)) {
    p <- ggplot(d, aes(.data[[col]])) +
      geom_histogram(binwidth = binwidth, boundary = boundary, closed = "left",
                     fill = col_cases, color = "white", linewidth = 0.2) +
      labs(
        title = title,
        subtitle = paste0(stats_line(x), "  ", span,
                          if (log_y) "\nLog10 count axis; empty bins are not drawn." else ""),
        x = x_lab, y = "Number of county-weeks", caption = source_note
      ) +
      theme_wnv
    p <- p + if (log_y) {
      scale_y_log10(labels = label_comma(), expand = expansion(mult = c(0, 0.05)))
    } else {
      scale_y_continuous(labels = label_comma(), expand = expansion(mult = c(0, 0.05)))
    }
    save_plot(p, sub("\\.png$", if (log_y) "_log.png" else ".png", path), width = 10, height = 5.5)
  }
}

# Raw cases: one bar per integer count.
for (i in seq_len(nrow(subsets))) {
  s <- subsets[i, ]
  d <- filter(df, wnv_cases >= s$min_cases)
  histogram(
    d, "wnv_cases",
    title = paste("WNV cases per county-week:", s$desc),
    x_lab = "Human WNV cases in the county that week",
    span = sprintf("MMWR %d-%d.", min(df$mmwr_year), max(df$mmwr_year)),
    binwidth = 1, boundary = -0.5,
    path = file.path(out_dir, "raw_cases", paste0(s$name, ".png"))
  )
}

# Incidence: 60 equal bins across the subset's range.
inc <- filter(df, mmwr_year %in% inc_years)
for (i in seq_len(nrow(subsets))) {
  s <- subsets[i, ]
  d <- filter(inc, wnv_cases >= s$min_cases)
  histogram(
    d, "incidence_per_100k",
    title = paste("WNV incidence per county-week:", s$desc),
    x_lab = "County WNV incidence that week (cases per 100,000 residents)",
    span = sprintf("MMWR %d-%d (single Census release).", min(inc_years), max(inc_years)),
    binwidth = max(d$incidence_per_100k) / 60, boundary = 0,
    path = file.path(out_dir, "incidence", paste0(s$name, ".png"))
  )
}
