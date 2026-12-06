# Stage 2 run: S, G, G+W for every window, horizon and fold (resumable: finished folds are
# skipped). Usage: Rscript src/stage2_run_gam.R [w22_44] [w22_51]
.a <- commandArgs(trailingOnly = FALSE)
.dir <- dirname(normalizePath(sub("^--file=", "", .a[grep("^--file=", .a)])))
source(file.path(.dir, "stage2_common.R")); source(file.path(.dir, "stage2_gam.R"))
t0 <- driver_start("GAM family (S, G, G+W)")
d <- load_series(); A <- adjacency_matrix(MF, sort(unique(d$county)))
for (win in run_windows()) for (h in HORIZONS) {
  P <- prepare_inputs(d, A, h)
  for (fold in fold_list()) {
    if (h == HORIZONS[1]) run_gam_fold(P, win, "S", fold)       # S has no horizon (h = 0)
    for (m in c("G", "GW")) run_gam_fold(P, win, m, fold)
  }
}
driver_end("GAM family", t0, c("S", "G", "GW"))
