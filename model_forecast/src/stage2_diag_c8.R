# Stage 2 C8 diagnostic (DEVIATIONS.md D14). For every hhh4 fold that failed C8 with the
# simulated-path forecasts (the first run, files moved to outputs/stage2/folds_archive_paths/,
# plus the 2 h = 1 failures, since D15 in outputs/stage2/folds_archive_direct/), refit that fold exactly as then
# (lag 1; reproducible, D10) and record WHICH simulation went above the limit:
#   - paths_fixed_between: the county-week score paths (fitted parameters), weeks t-h+1..t-1
#     (exactly the maximum the first run checked for these paths);
#   - paths_fixed_with_t: the same paths plus an NB draw at week t;
#   - paths_param: the statewide-draw paths (one parameter draw per path), all simulated weeks
#     (exactly the maximum the first run checked for these paths);
#   - mu_param_max: the largest week-t mean in the parameter-draw paths (an extreme parameter
#     draw shows up here even at h = 1).
# Report only: reads no score and changes no fold. Output: outputs/stage2/c8_diagnostic.csv.
.a <- commandArgs(trailingOnly = FALSE)
.dir <- dirname(normalizePath(sub("^--file=", "", .a[grep("^--file=", .a)])))
source(file.path(.dir, "stage2_common.R")); source(file.path(.dir, "stage2_hhh4.R"))

ARCH <- file.path(OUT2, "folds_archive_paths")
OUTF <- file.path(OUT2, "c8_diagnostic.csv")
files <- c(list.files(ARCH, pattern = "^(H|HW)_h[0-9]_.*_FAILED[.]txt$", recursive = TRUE, full.names = TRUE),
           list.files(file.path(OUT2, "folds_archive_direct"), pattern = "^HW_h1_.*_FAILED[.]txt$",
                      recursive = TRUE, full.names = TRUE))          # D15: moved there
t0 <- driver_start(sprintf("C8 diagnostic (%d failed simulated-path folds)", length(files)))
d <- load_series(); A <- adjacency_matrix(MF, sort(unique(d$county)))
S <- hhh4_series(d, A)
res <- list()
for (f in files) {
  win <- basename(dirname(f))
  p <- regmatches(basename(f), regexec("^(H|HW)_h([0-9])_([a-z]+)_([0-9]{4})_FAILED", basename(f)))[[1]]
  model <- p[2]; h <- as.integer(p[3]); scheme <- p[4]; season <- as.integer(p[5])
  fold <- Filter(function(x) x$scheme == scheme && x$season == season, fold_list())[[1]]
  tag <- sprintf("%s %s h=%d %s %d", win, model, h, scheme, season)
  subset <- hhh4_subset(S, win, fold$train); tt <- hhh4_test_weeks(S, win, season)
  fr <- hhh4_fit_checked(S, subset, if (model == "HW") h else NULL, 1L)
  if (!fr$ok) { say(tag, ": diagnostic refit failed C1; skipped"); next }
  th <- fr$fit$coefficients; size <- exp(th[fr$od])
  weeks <- (min(tt) - h + 1L):max(tt)
  cp <- hhh4_components(fr, th, weeks)
  set.seed(SEED)
  a <- hhh4_run_paths(fr, S, tt, h, NSIM, cp$nu, cp$lam, cp$phi, size, weeks, draw_t = FALSE)$maxsim
  set.seed(SEED)
  b <- hhh4_run_paths(fr, S, tt, h, NSIM, cp$nu, cp$lam, cp$phi, size, weeks, draw_t = TRUE)$maxsim
  pp <- hhh4_param_paths(fr, S, tt, h, redraw = TRUE)       # as in the first run
  c8 <- hhh4_c8(fr, S, tt)
  res[[length(res) + 1L]] <- data.table(window = win, model = model, h = h, scheme = scheme,
    season = season, size = size, paths_fixed_between = a, paths_fixed_with_t = b,
    paths_param = pp$maxsim, mu_param_max = max(pp$means), rho_peak = c8[["rho_peak"]],
    rho_max = c8[["rho_max"]],
    cause = if (is.na(a) || a > HHH4_EXPLODE) "score paths (fitted parameters)" else
            if (is.na(pp$maxsim) || pp$maxsim > HHH4_EXPLODE) "statewide paths (parameter draws) only" else
            "neither (not reproduced)")
  say(tag, sprintf(": C8 diagnostic: score paths max %.0f; parameter-draw paths max %.0f", a, pp$maxsim))
}
out <- rbindlist(res)
write_atomic(out, OUTF)
say("C8 diagnostic causes: ", paste(sprintf("%s = %d", names(table(out$cause)), table(out$cause)), collapse = "; "))
driver_end("C8 diagnostic", t0, "none")
