# Stage 2 run: L, L+W for every window, horizon and fold (resumable), 4 threads (D8).
# Usage: Rscript src/stage2_run_lgb.R [w22_44] [w22_51]
.a <- commandArgs(trailingOnly = FALSE)
.dir <- dirname(normalizePath(sub("^--file=", "", .a[grep("^--file=", .a)])))
source(file.path(.dir, "stage2_common.R")); source(file.path(.dir, "stage2_lgb.R"))
t0 <- driver_start("LightGBM family (L, L+W)")
d <- load_series(); A <- adjacency_matrix(MF, sort(unique(d$county)))
for (win in run_windows()) for (h in HORIZONS) {
  P <- prepare_inputs(d, A, h)
  for (fold in fold_list()) for (m in c("L", "LW")) run_lgb_fold(P, win, m, fold)
}
driver_end("LightGBM family", t0, c("L", "LW"))
