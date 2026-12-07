# Stage 2 run: H (one fit per fold, all horizons) and H+W (one fit per fold and horizon) for
# every window and fold (resumable). Usage: Rscript src/stage2_run_hhh4.R [w22_44] [w22_51]
.a <- commandArgs(trailingOnly = FALSE)
.dir <- dirname(normalizePath(sub("^--file=", "", .a[grep("^--file=", .a)])))
source(file.path(.dir, "stage2_common.R")); source(file.path(.dir, "stage2_hhh4.R"))
t0 <- driver_start("hhh4 family (H, H+W)")
d <- load_series(); A <- adjacency_matrix(MF, sort(unique(d$county)))
S <- hhh4_series(d, A)
for (win in run_windows()) for (fold in fold_list()) for (m in c("H", "HW")) run_hhh4_fold(S, win, m, fold)
driver_end("hhh4 family", t0, c("H", "HW"))
