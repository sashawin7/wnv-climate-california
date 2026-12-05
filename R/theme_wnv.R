# Shared ggplot2 theme, colors and save helper for the ClimateWNV figures.
#
# Use in any script:
#   source(file.path(root, "R", "theme_wnv.R"))
#   ggplot(...) + theme_wnv()                          # slides (default sizes)
#   ggplot(...) + theme_wnv(base_size = 8.5)           # paper, single page width
#   wnv_save(p, "path/without_extension", width = 13.33, height = 7.5)   # PNG + PDF
#
# Needs: ggplot2 (only). PNG and PDF use R's built-in Cairo devices, so no extra font or
# graphics packages are required.

suppressPackageStartupMessages(library(ggplot2))

# Okabe-Ito colors (colorblind-safe), plus neutrals. Use `focus` for the series the figure
# is about and `secondary` for the comparison series; pair every color difference with a
# line type or point shape difference so figures still read in grayscale.
wnv_colors <- c(
  focus     = "#0072B2",  # Okabe-Ito blue
  secondary = "#E69F00",  # Okabe-Ito orange
  accent    = "#D55E00",  # Okabe-Ito vermillion
  green     = "#009E73",  # Okabe-Ito bluish green
  ink       = "#1A1A1A",  # titles, panel titles
  ink_2     = "#4D4D4D",  # subtitles, axis titles, axis text
  ink_3     = "#7A7A7A",  # captions, reference annotations
  grid      = "#E6E6E6",  # gridlines
  reference = "#A6A6A6"   # reference lines (zero line, marked lags)
)

# Minimal theme: white background, light horizontal gridlines only, no panel borders.
# Text sizes scale from base_size. At the default 13 pt on a 13.33 x 7.5 in slide:
# title ~17.5 pt, panel titles ~14 pt, axis titles 12 pt, axis text / legend / caption 11+ pt.
theme_wnv <- function(base_size = 13, base_family = "sans") {
  theme_minimal(base_size = base_size, base_family = base_family) %+replace%
    theme(
      plot.background    = element_rect(fill = "white", colour = NA),
      panel.background   = element_rect(fill = "white", colour = NA),
      panel.grid.major.x = element_blank(),
      panel.grid.minor   = element_blank(),
      panel.grid.major.y = element_line(colour = wnv_colors[["grid"]], linewidth = 0.35),
      axis.ticks.x       = element_line(colour = wnv_colors[["grid"]], linewidth = 0.35),
      axis.ticks.length.x = unit(0.25, "lines"),
      axis.title         = element_text(colour = wnv_colors[["ink_2"]], size = rel(0.92)),
      axis.title.x       = element_text(colour = wnv_colors[["ink_2"]], size = rel(0.92),
                                        margin = margin(t = base_size * 0.6)),
      axis.title.y       = element_text(colour = wnv_colors[["ink_2"]], size = rel(0.92),
                                        angle = 90, margin = margin(r = base_size * 0.6)),
      axis.text          = element_text(colour = wnv_colors[["ink_2"]], size = rel(0.88)),
      strip.background   = element_blank(),
      strip.text         = element_text(colour = wnv_colors[["ink"]], face = "bold",
                                        size = rel(1.08), hjust = 0,
                                        margin = margin(b = base_size * 0.5)),
      panel.spacing.x    = unit(base_size * 1.6, "pt"),
      legend.position    = "top",
      legend.justification = "left",
      legend.direction   = "horizontal",
      legend.title       = element_blank(),
      legend.text        = element_text(colour = wnv_colors[["ink"]], size = rel(0.92),
                                        margin = margin(r = base_size * 1.2, l = base_size * 0.3)),
      legend.key.width   = unit(base_size * 2.6, "pt"),
      legend.margin      = margin(0, 0, 0, 0),
      legend.box.spacing = unit(base_size * 0.6, "pt"),
      plot.title.position   = "plot",
      plot.caption.position = "plot",
      plot.title         = element_text(colour = wnv_colors[["ink"]], face = "bold",
                                        size = rel(1.35), hjust = 0,
                                        margin = margin(b = base_size * 0.45)),
      plot.subtitle      = element_text(colour = wnv_colors[["ink_2"]], size = rel(1.0),
                                        hjust = 0, lineheight = 1.15,
                                        margin = margin(b = base_size * 0.9)),
      plot.caption       = element_text(colour = wnv_colors[["ink_3"]], size = rel(0.85),
                                        hjust = 0, lineheight = 1.2,
                                        margin = margin(t = base_size * 1.0)),
      plot.margin        = margin(base_size * 1.2, base_size * 1.4,
                                  base_size * 1.0, base_size * 1.2)
    )
}

# Wrap text to `width` characters per line (for subtitles and captions).
wnv_wrap <- function(x, width) paste(strwrap(x, width = width), collapse = "\n")

# Save one figure as PNG (300 dpi) and PDF (fonts embedded via Cairo), same size.
wnv_save <- function(plot, path_stem, width, height, dpi = 300) {
  dir.create(dirname(path_stem), showWarnings = FALSE, recursive = TRUE)
  ggsave(paste0(path_stem, ".png"), plot, width = width, height = height, units = "in",
         dpi = dpi, type = "cairo", bg = "white")
  ggsave(paste0(path_stem, ".pdf"), plot, width = width, height = height, units = "in",
         device = cairo_pdf, bg = "white")
  invisible(paste0(path_stem, c(".png", ".pdf")))
}
