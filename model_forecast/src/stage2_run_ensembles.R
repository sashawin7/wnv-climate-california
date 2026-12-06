# Stage 2 run: ensembles E and E3 for every window, horizon and fold (resumable). Needs the G,
# L and H folds. Usage: Rscript src/stage2_run_ensembles.R [w22_44] [w22_51]
.a <- commandArgs(trailingOnly = FALSE)
.dir <- dirname(normalizePath(sub("^--file=", "", .a[grep("^--file=", .a)])))
source(file.path(.dir, "stage2_common.R")); source(file.path(.dir, "stage2_gam.R"))
source(file.path(.dir, "stage2_hhh4.R")); source(file.path(.dir, "stage2_ensemble.R"))
t0 <- driver_start("ensembles (E, E3)")
d <- load_series(); A <- adjacency_matrix(MF, sort(unique(d$county)))
S <- hhh4_series(d, A)
for (win in run_windows()) for (fold in fold_list()) {
  cache <- new.env()                                  # H refit shared by the three horizons
  for (h in HORIZONS) run_ensemble_fold(S, win, h, fold, cache)
}
driver_end("ensembles", t0, c("E", "E3"))
