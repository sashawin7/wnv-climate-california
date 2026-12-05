# Scatterplots of county-week WNV case count against each non-repetitive covariate
# in the same row (same week, no lag), all years.
#
#   all_rows/      every county-week
#   cases_1plus/   county-weeks with at least 1 case
#   cases_2plus/   county-weeks with at least 2 cases
#
# Points are jittered vertically (+/-0.2 cases) and semi-transparent so stacked
# integer counts stay visible. The orange line is the mean case count in each
# twentieth (by quantile) of the covariate. Population is plotted on a log10 axis.
# Each folder also has overview.png with every covariate as a small panel.
#
# Run from anywhere:  Rscript plots/wnv_scatter.R

script_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
source(file.path(if (length(script_arg)) dirname(sub("^--file=", "", script_arg)) else "plots", "plot_common.R"))
out_dir <- file.path(plots_dir, "wnv_scatter")
set.seed(1)  # reproducible jitter

subsets <- tribble(
  ~name,          ~min_cases, ~desc,
  "all_rows",     0,          "all county-weeks",
  "cases_1plus",  1,          "county-weeks with at least 1 case",
  "cases_2plus",  2,          "county-weeks with at least 2 cases"
)

# Mean cases within quantile bins of x (ties collapse bins, so drought % with many zeros gets fewer).
binned_mean <- function(x, y, n_bins = 20) {
  breaks <- unique(quantile(x, seq(0, 1, length.out = n_bins + 1)))
  if (length(breaks) < 2) return(tibble(x = mean(x), y = mean(y)))
  bin <- cut(x, breaks, include.lowest = TRUE)
  tibble(x = x, y = y, bin = bin) %>%
    group_by(bin) %>%
    summarise(x = median(x), y = mean(y), .groups = "drop")
}

point_alpha <- function(n) min(0.6, max(0.06, 300 / n))
years_note <- sprintf("MMWR %d-%d", min(df$mmwr_year), max(df$mmwr_year))

for (i in seq_len(nrow(subsets))) {
  s <- subsets[i, ]
  d <- filter(df, wnv_cases >= s$min_cases)
  d$cases_j <- d$wnv_cases + runif(nrow(d), -0.2, 0.2)
  a <- point_alpha(nrow(d))
  panels <- list()
  trends <- list()

  for (j in seq_len(nrow(covariates))) {
    cv <- covariates[j, ]
    x <- d[[cv$var]]
    trend <- binned_mean(x, d$wnv_cases)
    r <- cor(x, d$wnv_cases)
    panels[[cv$var]] <- tibble(x = x, y = d$cases_j, panel = cv$label)
    trends[[cv$var]] <- mutate(trend, panel = cv$label)

    p <- ggplot(tibble(x = x, y = d$cases_j), aes(x, y)) +
      geom_point(color = col_cases, alpha = a, size = 1.1, stroke = 0) +
      geom_line(data = trend, color = col_cov, linewidth = 0.8) +
      geom_point(data = trend, color = col_cov, size = 2.2) +
      scale_y_continuous(breaks = pretty_breaks(), expand = expansion(mult = c(0.02, 0.05))) +
      labs(
        title = sprintf("WNV cases vs. %s: %s", tolower(cv$label), s$desc),
        subtitle = sprintf(
          paste0("Each blue point is one county-week (n = %s, %s), jittered ±0.2 cases vertically. ",
                 "Orange: mean cases per twentieth of the covariate.\nPearson r = %.2f (same week, no lag)."),
          comma(nrow(d)), years_note, r
        ),
        x = sprintf("%s (%s)", cv$label, cv$unit), y = "WNV cases in the county that week",
        caption = source_note
      ) +
      theme_wnv
    p <- p + if (cv$var == "population") {
      scale_x_log10(labels = label_comma())
    } else {
      scale_x_continuous(labels = label_comma())
    }
    save_plot(p, file.path(out_dir, s$name, paste0(cv$var, ".png")), width = 10, height = 6.5)
  }

  # Overview: every covariate except population (needs a log axis of its own).
  keep <- setdiff(covariates$label, "Population")
  all <- bind_rows(panels) %>% filter(panel %in% keep) %>% mutate(panel = factor(panel, levels = keep))
  tr <- bind_rows(trends) %>% filter(panel %in% keep) %>% mutate(panel = factor(panel, levels = keep))
  overview <- ggplot(all, aes(x, y)) +
    geom_point(color = col_cases, alpha = a, size = 0.5, stroke = 0) +
    geom_line(data = tr, color = col_cov, linewidth = 0.6) +
    facet_wrap(~panel, ncol = 4, scales = "free_x") +
    labs(
      title = paste("WNV cases vs. each covariate:", s$desc),
      subtitle = sprintf(
        "One point per county-week (n = %s, %s). Orange: mean cases per twentieth of the covariate. Population is in its own file (log axis).",
        comma(nrow(d)), years_note
      ),
      x = "Covariate value (units in panel's own file)", y = "WNV cases in the county that week",
      caption = source_note
    ) +
    theme_wnv +
    theme(strip.text = element_text(size = 9, hjust = 0, face = "bold"), axis.text = element_text(size = 7.5))
  save_plot(overview, file.path(out_dir, s$name, "overview.png"), width = 14, height = 12)
}
