# Only for H as a path mixture (before D14; since D14 H at h = 4 is an exact NB and the summary
# computes its C3 like G's and L's).
# Stage 2 check C3 for H at h = 4 (STAGE1_PROPOSAL.md §7): expected number of county-weeks with
# 0, 1, 2, ... cases under H's forecast distribution. For h = 2, 4 that distribution is the
# exact mixture of NB distributions over 2,000 simulated paths (§4.2), which the fold files do
# not store. This script refits H in each fold (reproducible: the seed is set before hhh4(),
# D10), regenerates exactly the paths hhh4_forecast_point() used (same seed, same number of
# paths as recorded in the fit file), and checks that the regenerated mixture gives exactly the
# stored log scores before using it (D13). Runs after stage2_run_hhh4.R; reads finished H folds.
# Usage: Rscript src/stage2_c3_hhh4.R [w22_44] [w22_51]
# Output: outputs/stage2/c3_H_expected.csv (window, scheme, season, count, expected, observed).
.a <- commandArgs(trailingOnly = FALSE)
.dir <- dirname(normalizePath(sub("^--file=", "", .a[grep("^--file=", .a)])))
source(file.path(.dir, "stage2_common.R")); source(file.path(.dir, "stage2_hhh4.R"))

H_C3 <- 4L
KMAX <- 60L                  # counts 0..KMAX are tabulated; the rest is the remainder
OUTF <- file.path(OUT2, "c3_H_expected.csv")

t0 <- driver_start("C3 for H (h = 4): expected count frequencies")
d <- load_series(); A <- adjacency_matrix(MF, sort(unique(d$county)))
S <- hhh4_series(d, A)
res <- list()
for (win in run_windows()) for (fold in fold_list()) {
  ff <- fold_files(win, "H", H_C3, fold$scheme, fold$season)
  tag <- sprintf("%s H h=%d %s %d", win, H_C3, fold$scheme, fold$season)
  if (!file.exists(ff[["fit"]])) stop(tag, ": fold not finished; run stage2_run_hhh4.R first")
  rec <- fread(ff[["fit"]]); stored <- read_gz(ff[["rows"]])
  if ("forecast" %in% names(rec) && rec$forecast == "direct")
    stop(tag, ": H is a direct h-week NB here (D14); C3 is computed by stage2_summarize.py")
  fr <- hhh4_fit_checked(S, hhh4_subset(S, win, fold$train))
  if (!fr$ok || !identical(readRDS(ff[["means"]])$coef, fr$fit$coefficients))
    stop(tag, ": the refit differs from the stored fit")
  tt <- hhh4_test_weeks(S, win, fold$season)
  y <- as.vector(S$Y[tt, ])
  # The same steps as hhh4_forecast_point() for h > 1, with the recorded number of paths.
  th <- fr$fit$coefficients; size <- exp(th[fr$od])
  weeks <- (min(tt) - H_C3 + 1L):max(tt)
  cp <- hhh4_components(fr, th, weeks)
  set.seed(SEED)
  p <- hhh4_run_paths(fr, S, tt, H_C3, rec$nsim_scores, cp$nu, cp$lam, cp$phi, size, weeks,
                      draw_t = FALSE)
  M <- hhh4_rows(p$MU)
  ls <- log(rowMeans(dnbinom(y, size = size, mu = M)))
  dmax <- max(abs(ls - stored$logscore))
  if (!identical(stored$observed, as.integer(y)) || dmax > 1e-9)
    stop(tag, sprintf(": regenerated paths do not reproduce the stored log scores (max diff %.2e)", dmax))
  ex <- vapply(0:KMAX, function(k) sum(rowMeans(dnbinom(k, size = size, mu = M))), 0)
  res[[length(res) + 1L]] <- data.table(window = win, scheme = fold$scheme, season = fold$season,
                                        count = c(0:KMAX, -1L),       # -1 = more than KMAX
                                        expected = c(ex, length(y) - sum(ex)),
                                        observed = c(tabulate(y + 1L, KMAX + 1L), sum(y > KMAX)),
                                        logscore_check_maxdiff = dmax)
  say(tag, ": C3 expected counts done (log scores reproduced, max diff ", signif(dmax, 2), ")")
}
write_atomic(rbindlist(res), OUTF)
driver_end("C3 for H", t0, "none")
