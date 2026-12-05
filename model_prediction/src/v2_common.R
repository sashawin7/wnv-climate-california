# Corrected run (v2) shared code (DEVIATIONS.md D21). Sources the Stage 3 code (which sources
# the Stage 2 code) unchanged, then changes ONLY:
#   - each te() term gets its own identical copy of the lag matrix: te(Tm, LmT), te(Hm, LmH),
#     te(Pm, LmP), te(Dm, LmD); the shared Lm is removed from the model data
#   - output folders: outputs/folds_v2/, outputs/stage2_v2/, outputs/stage3_v2/ (the original
#     folders are never written), and the progress log outputs/stage3_v2/run_log.txt
#   - the Figure 4 curve function, generalized to the new term labels (method unchanged, D18-D19)
# Everything else (terms, basis sizes, family, fitting method, C1 as D17, C2 as D7, scores,
# simulation, seeds) is the Stage 2/3 code, unchanged.

.v2_args <- commandArgs(trailingOnly = FALSE)
source(file.path(dirname(normalizePath(sub("^--file=", "", .v2_args[grep("^--file=", .v2_args)]))),
                 "stage3_common.R"))

ORIG_FOLDS <- file.path(MP, "outputs", "folds")         # read only (reused S, S1_S, S2_S folds)
ORIG_OUT3  <- file.path(MP, "outputs", "stage3")         # read only
FOLDS <- file.path(MP, "outputs", "folds_v2")
OUT2  <- file.path(MP, "outputs", "stage2_v2")
OUT3  <- file.path(MP, "outputs", "stage3_v2")
for (p in c(FOLDS, OUT2, OUT3)) dir.create(p, showWarnings = FALSE, recursive = TRUE)
LOGF  <- file.path(OUT3, "run_log.txt")

# Models with no lag matrix (no te() term): reused from the original run, never refitted here.
REUSED <- c("S", "S1_S", "S2_S")
stopifnot(!any(grepl("te(", vapply(REUSED, function(m) deparse1(build_formula(m, default_k(m))), ""),
                     fixed = TRUE)))

# ------------------------------------------------------------------ the fix (D21)
TERM$T <- list(label = "te(Tm,LmT)", tmpl = 'te(Tm, LmT, bs = "cr", k = c(%d, %d))', k = 5)
TERM$H <- list(label = "te(Hm,LmH)", tmpl = 'te(Hm, LmH, bs = "cr", k = c(%d, %d))', k = 5)
TERM$P <- list(label = "te(Pm,LmP)", tmpl = 'te(Pm, LmP, bs = "cr", k = c(%d, %d))', k = 5)
TERM$D <- list(label = "te(Dm,LmD)", tmpl = 'te(Dm, LmD, bs = "cr", k = c(%d, %d))', k = 5)
LAGNAME <- c(Tm = "LmT", Hm = "LmH", Pm = "LmP", Dm = "LmD")

add_lag_copies <- function(dat) {
  stopifnot(is.matrix(dat$Lm))
  for (v in names(LAGNAME)) if (!is.null(dat[[v]])) dat[[LAGNAME[[v]]]] <- dat$Lm
  dat$Lm <- NULL                               # no formula can use the shared matrix any more
  dat
}
.load_data_s2 <- load_data
load_data <- function(extra = character(0)) add_lag_copies(.load_data_s2(extra))
.make_dat_s3 <- make_dat
make_dat <- function(...) add_lag_copies(.make_dat_s3(...))

# ------------------------------------------------------------------ Figure 4 curves (D18, D19)
# Same method as stage3_common.R dlnm_curves(); only the term lookup is generalized to the
# separate lag copies. Both routes (discrete, used for Figure 4; exact, saved as a check) and
# the discrete-vs-exact diagnostic, as in Stage 3.
dlnm_curves <- function(fit, train, out_csv) {
  beta <- coef(fit); V <- vcov(fit)
  labs <- vapply(fit$smooth, function(s) s$label, "")
  rows <- list()
  for (v in c("Tm", "Hm", "Pm")) {
    lname <- LAGNAME[[v]]
    sm <- fit$smooth[[which(labs == sprintf("te(%s,%s)", v, lname))]]
    ii <- sm$first.para:sm$last.para
    vals <- as.vector(train[[v]])
    ref  <- median(vals)
    hi   <- unname(quantile(vals, 0.90))
    xg   <- seq(quantile(vals, 0.01), quantile(vals, 0.99), length.out = 61)
    basis <- function(M, route) {
      M <- rbind(rep(ref, MAXLAG + 1), M)
      if (route == "exact") {
        dd <- list(M, matrix(0:MAXLAG, nrow(M), MAXLAG + 1, byrow = TRUE))
        names(dd) <- c(v, lname)
        X <- PredictMat(sm, dd, n = nrow(M))
      } else {
        nd <- subset_rows(train, rep(1, nrow(M)))
        nd[[v]] <- M
        X <- predict(fit, newdata = nd, type = "lpmatrix")[, ii, drop = FALSE]
      }
      sweep(X[-1, , drop = FALSE], 2, X[1, ])
    }
    contrast <- function(D, kind, x, lag, route) {
      est <- drop(D %*% beta[ii])
      se  <- sqrt(pmax(rowSums((D %*% V[ii, ii]) * D), 0))
      data.frame(route = route, variable = v, kind = kind, x = x, lag = lag, reference = ref,
                 log_rr = est, se = se, rr = exp(est),
                 rr_lo = exp(est - 1.96 * se), rr_hi = exp(est + 1.96 * se))
    }
    M <- matrix(ref, MAXLAG + 1, MAXLAG + 1); diag(M) <- hi
    for (route in c("discrete", "exact")) {
      rows[[length(rows) + 1]] <- contrast(basis(matrix(xg, length(xg), MAXLAG + 1), route),
                                           "cumulative lags 0-16", xg, NA, route)
      rows[[length(rows) + 1]] <- contrast(basis(M, route), "lag-response at 90th percentile",
                                           hi, 0:MAXLAG, route)
    }
    say("Figure 4 ", v, ": reference ", signif(ref, 4), ", 90th percentile ", signif(hi, 4))
  }
  write_atomic(do.call(rbind, rows), out_csv)
  set.seed(SEED)
  rs <- sort(sample.int(length(train$cases), min(2000, length(train$cases))))
  nd <- subset_rows(train, rs)
  lpD <- predict(fit, newdata = nd, type = "lpmatrix")
  lpE <- predict(fit, newdata = nd, type = "lpmatrix", discrete = FALSE)
  chk <- list()
  for (sm in fit$smooth) {
    ii <- sm$first.para:sm$last.para
    dc <- drop((lpD[, ii, drop = FALSE] - lpE[, ii, drop = FALSE]) %*% beta[ii])
    chk[[length(chk) + 1]] <- data.frame(term = sm$label, rows = length(rs),
      max_abs_basis_diff = max(abs(lpD[, ii] - lpE[, ii])),
      max_abs_contribution_diff = max(abs(dc)), mean_abs_contribution_diff = mean(abs(dc)))
  }
  de <- drop((lpD - lpE) %*% beta)
  chk[[length(chk) + 1]] <- data.frame(term = "whole linear predictor (log mean)", rows = length(rs),
    max_abs_basis_diff = NA, max_abs_contribution_diff = max(abs(de)),
    mean_abs_contribution_diff = mean(abs(de)))
  chk <- do.call(rbind, chk)
  sm <- fit$smooth[[which(labs == "te(Pm,LmP)")]]; ii <- sm$first.para:sm$last.para
  pm <- PredictMat(sm, list(Pm = nd$Pm, LmP = nd$LmP), n = length(rs))
  say("Figure 4 check: max |PredictMat - exact lpmatrix| for te(Pm,LmP) = ",
      signif(max(abs(pm - lpE[, ii])), 3))
  write_atomic(chk, sub("\\.csv$", "_discrete_vs_exact.csv", out_csv))
  say("Discrete vs exact prediction (diagnostic, D19): max |difference| in the log mean over ",
      length(rs), " training rows = ", signif(max(abs(de)), 3), "; mean = ", signif(mean(abs(de)), 3))
}
