# Statewide WNV time series, alone and paired with each covariate.
#
#   weekly_cases_all_years.png   Total California cases per MMWR week, every year in the data.
#   incidence_2010_2019/         Standardized (z-score) statewide incidence vs. each covariate.
#   raw_cases_2010_2019/         Same, with statewide raw case counts.
#   raw_cases_2006_2025/         Same, raw case counts over every complete year.
#
# Statewide series per week: cases are summed, incidence is total cases / total
# population x 100,000, and each covariate is the population-weighted mean of the
# 58 counties (population itself is the statewide total). Both lines in a dual plot
# are z-scored over the plotted window, so they share one y-axis in SD units.
# Each folder also has overview.png with every covariate as a small panel.
#
# Run from anywhere:  Rscript plots/new_time_series.R

script_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
source(file.path(if (length(script_arg)) dirname(sub("^--file=", "", script_arg)) else "plots", "plot_common.R"))
out_dir <- file.path(plots_dir, "new_time_series")

# Statewide weekly series --------------------------------------------------------

weekly <- df %>%
  group_by(week_start, mmwr_year) %>%
  summarise(
    cases = sum(wnv_cases),
    incidence = sum(wnv_cases) / sum(population) * 1e5,
    across(all_of(setdiff(covariates$var, "population")), ~ weighted.mean(.x, population)),
    population = sum(population),
    .groups = "drop"
  )

# All-years case count ------------------------------------------------------------

last_year <- max(df$mmwr_year)
partial_start <- min(weekly$week_start[weekly$mmwr_year == last_year])
p <- ggplot(weekly, aes(week_start, cases)) +
  annotate("rect", xmin = partial_start, xmax = max(weekly$week_start), ymin = -Inf, ymax = Inf,
           fill = "#e4e3df", alpha = 0.6) +
  annotate("text", x = partial_start, y = max(weekly$cases), label = paste0(last_year, " (partial) "),
           hjust = 1, vjust = 1, size = 3.2, color = ink_2) +
  geom_line(color = col_cases, linewidth = 0.45) +
  scale_x_date(date_breaks = "2 years", date_labels = "%Y", expand = expansion(mult = 0.01)) +
  scale_y_continuous(labels = label_comma(), expand = expansion(mult = c(0, 0.05))) +
  labs(
    title = "Human West Nile virus cases per week, California",
    subtitle = sprintf(
      "Sum of all 58 counties by MMWR week, %s to %s. %s cases total. %d data run through MMWR week %d and may be incomplete.",
      format(min(weekly$week_start), "%b %Y"), format(max(weekly$week_start), "%b %Y"),
      comma(sum(weekly$cases)), last_year, max(df$mmwr_week[df$mmwr_year == last_year])
    ),
    x = NULL, y = "Cases per week", caption = source_note
  ) +
  theme_wnv
save_plot(p, file.path(out_dir, "weekly_cases_all_years.png"), width = 12, height = 5)

# Standardized dual series ----------------------------------------------------------

zscore <- function(x) (x - mean(x)) / sd(x)

dual_plots <- function(years, wnv_col, wnv_label, folder) {
  w <- filter(weekly, mmwr_year %in% years)
  span <- sprintf("%d-%d", min(years), max(years))
  panels <- list()

  for (i in seq_len(nrow(covariates))) {
    cv <- covariates[i, ]
    r <- cor(w[[wnv_col]], w[[cv$var]])
    cov_label <- if (cv$var == "population") "Population (statewide total)" else
      paste0(cv$label, " (population-weighted)")
    long <- tibble(
      week_start = rep(w$week_start, 2),
      z = c(zscore(w[[wnv_col]]), zscore(w[[cv$var]])),
      series = factor(rep(c(wnv_label, cov_label), each = nrow(w)), levels = c(wnv_label, cov_label))
    )
    panels[[cv$var]] <- mutate(long, panel = cv$label, series = ifelse(series == wnv_label, "WNV", "Covariate"))

    p <- ggplot(long, aes(week_start, z, color = series)) +
      geom_hline(yintercept = 0, color = "#b8b7b1", linewidth = 0.3) +
      geom_line(linewidth = 0.45, alpha = 0.9) +
      scale_color_manual(values = setNames(c(col_cases, col_cov), c(wnv_label, cov_label))) +
      scale_x_date(date_breaks = "1 year", date_labels = "%Y", expand = expansion(mult = 0.01)) +
      labs(
        title = sprintf("%s and %s, California %s", wnv_label, tolower(cv$label), span),
        subtitle = sprintf(
          paste0("Each series z-scored over %s (0 = its weekly mean; 1 = one standard deviation). ",
                 "Original units: %s, %s.\nWeekly Pearson r = %.2f (same week, no lag)."),
          span, wnv_units[[wnv_col]], cv$unit, r
        ),
        x = NULL, y = "Standard deviations from mean", caption = source_note
      ) +
      theme_wnv
    save_plot(p, file.path(out_dir, folder, paste0(cv$var, ".png")), width = 12, height = 5.5)
  }

  all <- bind_rows(panels) %>% mutate(panel = factor(panel, levels = covariates$label))
  overview <- ggplot(all, aes(week_start, z, color = series)) +
    geom_hline(yintercept = 0, color = "#b8b7b1", linewidth = 0.25) +
    geom_line(linewidth = 0.25, alpha = 0.85) +
    facet_wrap(~panel, ncol = 3) +
    scale_color_manual(values = c(WNV = col_cases, Covariate = col_cov), breaks = c("WNV", "Covariate"),
                       labels = c(WNV = wnv_label, Covariate = "Covariate named in panel")) +
    scale_x_date(date_breaks = if (length(years) > 12) "4 years" else "2 years", date_labels = "%Y") +
    labs(
      title = sprintf("%s vs. each covariate, California %s (standardized)", wnv_label, span),
      subtitle = "Each series z-scored over the window. Covariates are population-weighted county means; population is the statewide total.",
      x = NULL, y = "Standard deviations from mean", caption = source_note
    ) +
    theme_wnv +
    theme(strip.text = element_text(size = 9, hjust = 0, face = "bold"), axis.text = element_text(size = 7.5))
  save_plot(overview, file.path(out_dir, folder, "overview.png"), width = 14, height = 14)
}

wnv_units <- c(incidence = "cases per 100,000", cases = "cases per week")

dual_plots(inc_years, "incidence", "WNV incidence", "incidence_2010_2019")
dual_plots(inc_years, "cases", "WNV cases", "raw_cases_2010_2019")
dual_plots(min(df$mmwr_year):(last_year - 1), "cases", "WNV cases",
           sprintf("raw_cases_%d_%d", min(df$mmwr_year), last_year - 1))
