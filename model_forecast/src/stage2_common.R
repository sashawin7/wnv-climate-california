# Stage 2 shared code (model_forecast): settings, paths, data and inputs per horizon, folds,
# scores and resumable per-fold files. Sourced by stage2_gam.R, stage2_lgb.R, stage2_hhh4.R,
# the fit drivers and stage2_mechanics_test.R.
# Methods: ANALYSIS_PLAN_frozen_2026-12-06.md, STAGE1_PROPOSAL.md (frozen), DEVIATIONS.md.
# 2026 case values are never read: load_weekly() (stage1b_common.R) drops 2026 rows.
suppressPackageStartupMessages(library(data.table))

.s2_dir <- local({
  a <- commandArgs(trailingOnly = FALSE)
  dirname(normalizePath(sub("^--file=", "", a[grep("^--file=", a)])))
})
source(file.path(.s2_dir, "stage1b_common.R"))  # load_weekly, adjacency_matrix, add_recent_cases, weather_lags

MF   <- normalizePath(file.path(.s2_dir, ".."))
ROOT <- dirname(MF)
.libPaths(c(file.path(MF, ".rlib"), .libPaths()))

# ------------------------------------------------------------------ settings (fixed)
SEED        <- 20261128L
NSIM        <- 2000L                 # statewide draws per model x fold x horizon; hhh4 paths
SEASONS     <- 2006:2025
FWD_TEST    <- 2011:2025             # forward-in-time test seasons
HORIZONS    <- c(1L, 2L, 4L)
MAXLAG      <- 16L
WINDOWS     <- list(w22_44 = c(22L, 44L), w22_51 = c(22L, 51L))
HHH4_FIT_LO <- 19L                   # hhh4 likelihood starts at week 19 (Q5)
GAM_THREADS <- 12L
LGB_THREADS <- 4L                    # fixed for every L fit (D8)

# Output folder: outputs/stage2 unless MF_STAGE2_OUT points elsewhere (the mechanics test
# writes to model_forecast/.cache/, never to outputs/stage2).
OUT2  <- Sys.getenv("MF_STAGE2_OUT", file.path(MF, "outputs", "stage2"))
FOLDS <- file.path(OUT2, "folds")
dir.create(FOLDS, showWarnings = FALSE, recursive = TRUE)
LOGF  <- file.path(OUT2, "run_log.txt")

say <- function(...) {
  msg <- sprintf("[%s] [pid %d] %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S"), Sys.getpid(),
                 paste0(...))
  cat(msg, "\n", sep = "")
  cat(msg, "\n", sep = "", file = LOGF, append = TRUE)
}

# Atomic writes: a crash never leaves a half-written file that a restart would take as done.
write_atomic <- function(x, path) {
  tmp <- paste0(path, ".partial")
  if (grepl("\\.rds$", path)) saveRDS(x, tmp, compress = "gzip")
  else fwrite(x, tmp, compress = if (grepl("\\.gz$", path)) "gzip" else "none")
  stopifnot(file.rename(tmp, path))
}

# Read a .csv.gz fold file (fread reads .gz itself only with R.utils, which is not installed).
read_gz <- function(path) {
  con <- gzfile(path, "rt"); on.exit(close(con))
  fread(text = readLines(con))
}

# ------------------------------------------------------------------ data and inputs
# The weekly series 2006-2025 (all weeks), one row per county-week, sorted by county and t.
load_series <- function() {
  d <- load_weekly(ROOT)
  stopifnot(all(d$mmwr_year %in% SEASONS), !anyNA(d$wnv_cases),
            uniqueN(d$county) == 58, uniqueN(d[, .N, by = county]$N) == 1)
  d
}

# Inputs for horizon h (STAGE1_PROPOSAL.md §3.1, §3.7). Everything for a row of week t uses
# only weeks <= t - h of the same county (own1, own4, std), its neighbours (nb4) or weather.
# Returns the table (sorted by county, t) and weather lag matrices aligned with its rows.
prepare_inputs <- function(d, A, h) {
  f <- add_recent_cases(copy(d), A, h)
  W <- weather_lags(f, h, MAXLAG)
  list(d = f, W = W, h = h, counties = colnames(A))
}

window_rows <- function(P, win, seasons) {
  w <- WINDOWS[[win]]
  r <- which(P$d$mmwr_year %in% seasons & P$d$mmwr_week >= w[1] & P$d$mmwr_week <= w[2])
  stopifnot(!anyNA(P$d[r, .(wnv_cases, own1_h, own4_h, nb4_h, std_h)]),
            !anyNA(P$W$T[r, ]), !anyNA(P$W$H[r, ]), !anyNA(P$W$P[r, ]))
  r
}

# ------------------------------------------------------------------ folds (plan §4)
fold_list <- function(schemes = c("loso", "forward")) {
  out <- list()
  if ("loso" %in% schemes)
    for (y in SEASONS) out[[length(out) + 1]] <- list(scheme = "loso", season = y,
                                                      train = setdiff(SEASONS, y))
  if ("forward" %in% schemes)
    for (y in FWD_TEST) out[[length(out) + 1]] <- list(scheme = "forward", season = y,
                                                       train = SEASONS[SEASONS < y])
  out
}

# One set of files per window x model x horizon x scheme x season. S has no horizon: h = 0.
fold_files <- function(win, model, h, scheme, season) {
  dir.create(file.path(FOLDS, win), showWarnings = FALSE, recursive = TRUE)
  b <- file.path(FOLDS, win, sprintf("%s_h%d_%s_%d", model, h, scheme, season))
  c(rows = paste0(b, ".csv.gz"), draws = paste0(b, "_draws.csv.gz"),
    means = paste0(b, "_means.rds"), fit = paste0(b, "_fit.csv"), failed = paste0(b, "_FAILED.txt"))
}
fold_done <- function(ff) file.exists(ff[["fit"]]) || file.exists(ff[["failed"]])

# C1 failure: record and carry on; the summary stops before any result (STAGE1_PROPOSAL.md §7).
record_failure <- function(ff, tag, why) {
  writeLines(c(tag, why, format(Sys.time(), "%Y-%m-%d %H:%M:%S")), ff[["failed"]])
  say(tag, ": C1 FAILED (", why, "). Recorded; continuing with the other fits.")
}

# ------------------------------------------------------------------ scores (§5)
# Exact CRPS for a negative binomial (model_prediction/src/stage2_common.R crps_nb, which is
# only ever given one theta; here theta may differ by row, so it is indexed per row).
crps_nb <- function(y, mu, theta) {
  theta <- rep_len(theta, length(y))
  K <- pmax(y, qnbinom(1 - 1e-10, size = theta, mu = mu))
  vapply(seq_along(y), function(i) {
    k <- 0:K[i]
    sum((pnbinom(k, size = theta[i], mu = mu[i]) - (k >= y[i]))^2)
  }, 0)
}

# Per county-week scores of NB(mu, theta) forecasts.
nb_scores <- function(y, mu, theta) {
  theta <- rep_len(theta, length(y))
  data.table(mu = mu, theta = theta,
             logscore = dnbinom(y, size = theta, mu = mu, log = TRUE),
             crps = crps_nb(y, mu, theta),
             F_y = pnbinom(y, size = theta, mu = mu),
             F_ym1 = ifelse(y > 0, pnbinom(y - 1, size = theta, mu = mu), 0),
             q05 = qnbinom(0.05, size = theta, mu = mu), q25 = qnbinom(0.25, size = theta, mu = mu),
             q75 = qnbinom(0.75, size = theta, mu = mu), q95 = qnbinom(0.95, size = theta, mu = mu))
}

# Scores of an equal-weight mixture of NB(MU[i, p], size) over p (hhh4 at h = 2, 4: §4.2).
# MU: one row per county-week, one column per path. Exact log score, CRPS, PIT and quantiles.
# The mixture's probabilities for k = 0, 1, ... are built for all rows and paths at once with
# the NB recurrence p(k+1) = p(k) (k + size) / (k + 1) * mu / (mu + size), summed up to
# K_i = max(y_i, NB(size, max_p MU[i, p]) quantile at 1 - 1e-10), as crps_nb does.
mix_scores <- function(y, MU, size) {
  n <- length(y)
  K <- pmax(y, qnbinom(1 - 1e-10, size = size, mu = apply(MU, 1, max)))
  o <- order(K, decreasing = TRUE); Ks <- K[o]              # rows drop out once k > K_i
  r <- MU[o, , drop = FALSE] / (MU[o, , drop = FALSE] + size)
  Pk <- exp(size * (log(size) - log(MU[o, , drop = FALSE] + size)))   # NB pmf at k = 0
  pm <- matrix(0, n, max(K) + 1L)                            # mixture pmf, k = 0..max(K)
  pm[o, 1] <- rowMeans(Pk)
  for (k in seq_len(max(K))) {
    na <- sum(Ks >= k)
    if (na < nrow(Pk)) { Pk <- Pk[seq_len(na), , drop = FALSE]; r <- r[seq_len(na), , drop = FALSE] }
    Pk <- Pk * ((k - 1 + size) / k) * r
    pm[o[seq_len(na)], k + 1L] <- rowMeans(Pk)
  }
  Fm <- pm
  for (k in seq_len(ncol(pm) - 1L)) Fm[, k + 1L] <- Fm[, k] + pm[, k + 1L]
  kk <- col(Fm) - 1L
  keep <- kk <= K
  ind <- kk >= y
  crps <- rowSums(ifelse(keep, (Fm - ind)^2, 0))
  q <- function(a) apply(ifelse(keep, Fm, 1), 1, function(f) which(f >= a - 1e-12)[1] - 1L)
  data.table(mu = rowMeans(MU), theta = NA_real_,
             logscore = log(rowMeans(dnbinom(y, size = size, mu = MU))), crps = crps,
             F_y = Fm[cbind(seq_len(n), y + 1L)],
             F_ym1 = ifelse(y > 0, Fm[cbind(seq_len(n), pmax(y, 1L))], 0),
             q05 = q(0.05), q25 = q(0.25), q75 = q(0.75), q95 = q(0.95))
}

# Statewide weekly totals of simulated county counts: Ysim has one row per county-week (in the
# order of `week`) and one column per draw.
statewide_draws <- function(week, Ysim) {
  sw <- rowsum(Ysim, week)
  dt <- data.table(week = as.integer(rownames(sw)), sw)
  setnames(dt, c("week", sprintf("d%04d", seq_len(ncol(Ysim)))))
  dt
}

# Rows file for one fold: identity columns + scores.
fold_rows <- function(f, sc) {
  cbind(data.table(county = f$county, season = f$mmwr_year, week = f$mmwr_week,
                   population = f$population, observed = f$wnv_cases), sc)
}

# ------------------------------------------------------------------ run scripts
# Windows to run: the command-line arguments (w22_44, w22_51), or both.
run_windows <- function() {
  a <- commandArgs(trailingOnly = TRUE)
  if (!length(a)) return(names(WINDOWS))
  stopifnot(all(a %in% names(WINDOWS)))
  a
}
driver_start <- function(name) {
  say("==== ", name, " started; windows: ", paste(run_windows(), collapse = ", "))
  proc.time()[["elapsed"]]
}
driver_end <- function(name, t0, models) {
  failed <- list.files(FOLDS, pattern = sprintf("^(%s)_h.*_FAILED[.]txt$", paste(models, collapse = "|")),
                       recursive = TRUE)
  say("==== ", name, " finished in ", round((proc.time()[["elapsed"]] - t0) / 60, 1), " min; ",
      length(failed), " failed fold(s)", if (length(failed)) paste0(": ", paste(failed, collapse = ", ")) else "")
}
