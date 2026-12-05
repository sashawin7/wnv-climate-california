# County population in 2019 and 2026: a bar chart and a choropleth map.
#
#   population_bars.png       grouped bars, linear axis
#   population_bars_log.png   same bars, log10 axis (counties span ~1k to ~10M)
#   population_map.png        2019 and 2026 side by side on one color scale
#
# The Census has no 2026 estimate yet. As in build_dataset.py, 2026 reuses the latest
# estimate (2025, co-est2025). 2019 comes from co-est2020, so the two years also
# differ in vintage.
#
# Needs the sf package.  Run from anywhere:  Rscript plots/population_by_county.R

script_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
source(file.path(if (length(script_arg)) dirname(sub("^--file=", "", script_arg)) else "plots", "plot_common.R"))
suppressPackageStartupMessages(library(sf))
out_dir <- file.path(plots_dir, "population_by_county")

pop_raw <- read.csv(file.path(root, "data", "raw", "ca_county_population.csv"),
                    colClasses = c(fips = "character"))
last_year <- max(pop_raw$year)

# 2026 takes the latest estimate when the Census has none for 2026.
years <- c(2019, 2026)
year_labels <- c("2019", if (last_year >= 2026) "2026" else sprintf("2026 (%d estimate)", last_year))
pop <- bind_rows(
  filter(pop_raw, year == 2019) %>% mutate(label = year_labels[1]),
  filter(pop_raw, year == min(2026, last_year)) %>% mutate(label = year_labels[2])
) %>%
  mutate(label = factor(label, levels = year_labels))

stopifnot(all(table(pop$label) == 58))

pop_note <- sprintf(paste0(
  "Census county population estimates (July 1). 2019 from co-est2020; %s from co-est2025.\n",
  "No 2026 estimate exists yet, so 2026 reuses %d, as the processed dataset does."),
  last_year, last_year)
pop_caption <- "Source: data/raw/ca_county_population.csv (US Census Bureau)."
year_cols <- setNames(c(col_cases, col_cov), year_labels)

# Bar chart --------------------------------------------------------------------

# Sort counties by the later year, largest at the top.
order_2026 <- pop %>% filter(label == year_labels[2]) %>% arrange(population) %>% pull(county)
bars <- mutate(pop, county = factor(county, levels = order_2026))

for (log_x in c(FALSE, TRUE)) {
  # Dodge groups run bottom to top, so reverse them to put 2019 above 2026, as in the legend.
  p <- ggplot(bars, aes(population, county, fill = label, group = factor(label, levels = rev(year_labels)))) +
    geom_col(position = position_dodge(width = 0.8), width = 0.75) +
    scale_fill_manual(values = year_cols) +
    labs(
      title = "California population by county, 2019 and 2026",
      subtitle = paste0(pop_note, if (log_x) "\nLog10 population axis." else ""),
      x = "Population", y = NULL, caption = pop_caption
    ) +
    theme_wnv +
    theme(panel.grid.major.y = element_blank(), axis.text.y = element_text(size = 8))
  p <- p + if (log_x) {
    # Zoom with coord_cartesian: scale limits would drop the bars, which start at 0.
    list(scale_x_log10(labels = label_comma(), breaks = 10^(3:7)),
         coord_cartesian(xlim = c(500, 1.6e7), expand = FALSE))
  } else {
    scale_x_continuous(labels = label_comma(), expand = expansion(mult = c(0, 0.03)))
  }
  save_plot(p, file.path(out_dir, if (log_x) "population_bars_log.png" else "population_bars.png"),
            width = 9, height = 12)
}

# Choropleth -------------------------------------------------------------------

counties <- st_read(file.path(root, "data", "raw", "ca_counties.gpkg"), quiet = TRUE) %>%
  st_transform(3310)  # California Albers
map_df <- inner_join(counties, select(pop, fips, label, population), by = "fips")
stopifnot(nrow(map_df) == 2 * 58)

# Sequential blue ramp (reference palette steps 100-700), log scale shared by both panels.
seq_blue <- c("#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b")

p <- ggplot(map_df) +
  geom_sf(aes(fill = population), color = "white", linewidth = 0.2) +
  facet_wrap(~label) +
  scale_fill_gradientn(
    colors = seq_blue, trans = "log10", limits = c(1e3, 1.1e7),
    breaks = c(1e3, 1e4, 1e5, 1e6, 1e7), labels = label_comma(),
    name = "Population (log scale)"
  ) +
  labs(
    title = "California population by county, 2019 and 2026",
    subtitle = pop_note, caption = pop_caption
  ) +
  theme_wnv +
  theme(
    axis.text = element_blank(), panel.grid.major = element_blank(),
    strip.text = element_text(face = "bold", size = 11),
    legend.title = element_text(color = ink_2, size = 9),
    legend.key.width = unit(2.5, "cm"), legend.key.height = unit(0.3, "cm")
  ) +
  guides(fill = guide_colorbar(title.position = "top"))
save_plot(p, file.path(out_dir, "population_map.png"), width = 10, height = 7)
