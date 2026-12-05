# Stage 2: SW fitted to all 20 seasons (2006-2025), for the "full" assumption checks only
# (STAGE1_PROPOSAL.md section 6): C3 (count distribution, in-sample part), C5 (leftover
# week-to-week correlation) and C6 (concurvity). C1 and C2 are applied to this fit as to
# every fold. These are diagnostics only: nothing here is used to tune anything scored.
#
# Usage (from model_prediction/):  Rscript --vanilla src/stage2_full_fit_checks.R
# Outputs (outputs/stage2/): full_fit_info.csv, full_fit_kcheck.csv,
#   c3_full_rootogram.csv, c3_full_summary.csv, full_fit_residuals.csv,
#   c5_autocorrelation.csv, c6_concurvity.csv

a <- commandArgs(trailingOnly = FALSE)
source(file.path(dirname(normalizePath(sub("^--file=", "", a[grep("^--file=", a)]))),
                 "stage2_common.R"))

TOP11 <- c("Los Angeles", "Orange", "Kern", "Stanislaus", "Riverside", "Fresno", "Butte",
           "San Bernardino", "Sacramento", "Tulare", "San Joaquin")   # Q4 (DEVIATIONS D6)

say("stage2_full_fit_checks.R started")
dat <- load_data()
stopifnot(all(TOP11 %in% levels(dat$county)))
r <- fit_with_checks("SW", dat, "SW full fit (2006-2025)")
fit <- r$fit
theta <- fit$family$getTheta(TRUE)
mu <- fitted(fit)
y  <- dat$cases
write.csv(data.frame(model = "SW", seasons = "2006-2025", n = length(y), converged = r$ok,
                     c1_fallback_discrete_false = r$c1_fallback,
                     n_warnings = length(r$warnings),
                     warnings = paste(r$warnings, collapse = " | "), c2_action = r$c2_action,
                     theta = theta, edf_total = sum(fit$edf), fit_seconds = round(r$seconds, 1)),
          file.path(OUT2, "full_fit_info.csv"), row.names = FALSE)
write.csv(r$kcheck, file.path(OUT2, "full_fit_kcheck.csv"), row.names = FALSE)

# ---- C3 (in-sample): rootogram and grouped counts
kmax <- max(y, 20)
expd <- vapply(0:kmax, function(k) sum(dnbinom(k, size = theta, mu = mu)), 0)
obs  <- tabulate(y + 1, nbins = kmax + 1)
root <- data.frame(count = 0:kmax, observed = obs, expected = expd,
                   gap = sqrt(obs) - sqrt(expd))
write.csv(root, file.path(OUT2, "c3_full_rootogram.csv"), row.names = FALSE)
write.csv(data.frame(n = length(y), observed_zero_share = mean(y == 0),
                     expected_zero_share = mean(dnbinom(0, size = theta, mu = mu))),
          file.path(OUT2, "c3_full_summary.csv"), row.names = FALSE)

# Randomized quantile residuals (Dunn & Smyth 1996), seed fixed
set.seed(SEED)
Fy   <- pnbinom(y, size = theta, mu = mu)
Fym1 <- ifelse(y > 0, pnbinom(y - 1, size = theta, mu = mu), 0)
rq   <- qnorm(pmin(pmax(runif(length(y), Fym1, Fy), 1e-12), 1 - 1e-12))
res  <- data.frame(county = as.character(dat$county), season = dat$year, week = dat$week,
                   observed = y, fitted = mu, rq_resid = rq)
write.csv(res, file.path(OUT2, "full_fit_residuals.csv"), row.names = FALSE)

# ---- C5: autocorrelation of residuals at lags 1-4 within county-season, 11 top counties
acf_rows <- list()
for (cn in c("ALL 11 (pooled)", TOP11)) {
  sub <- if (cn == "ALL 11 (pooled)") res[res$county %in% TOP11, ] else res[res$county == cn, ]
  sub <- sub[order(sub$county, sub$season, sub$week), ]
  for (L in 1:4) {
    key  <- paste(sub$county, sub$season, sub$week)
    lagk <- match(paste(sub$county, sub$season, sub$week - L), key)
    ok <- !is.na(lagk)
    acf_rows[[length(acf_rows) + 1]] <- data.frame(
      county = cn, lag = L, n_pairs = sum(ok),
      autocorrelation = cor(sub$rq_resid[ok], sub$rq_resid[lagk[ok]]))
  }
}
acf_tab <- do.call(rbind, acf_rows)
write.csv(acf_tab, file.path(OUT2, "c5_autocorrelation.csv"), row.names = FALSE)

# ---- C6: concurvity between the seasonal curve and each weather surface
# mgcv::concurvity() (1.9.4) stops with "singular matrix in 'backsolve'": each weather lag
# surface has exactly redundant columns (rank 21 of 23-24), and only the 'worst' measure
# needs the matrix inversion that fails. Approved fix (DEVIATIONS.md D14): mgcv's own code
# for full = FALSE, copied below unchanged for 'observed' and 'estimate' ('estimate'
# decides, D9); for 'worst' only, each term's exactly redundant columns are dropped first.
# 'worst' depends only on the space the columns span, which dropping them does not change.
independent_cols <- function(M) {
  q <- qr(M, tol = 1e-7, LAPACK = FALSE)
  M[, sort(q$pivot[seq_len(q$rank)]), drop = FALSE]
}
concurvity_c6 <- function(b) {
  m <- length(b$smooth)
  X <- model.matrix(b)
  X <- X[rowSums(is.na(X)) == 0, ]
  X <- qr.R(qr(X, tol = 0, LAPACK = FALSE))
  stop <- start <- rep(1, m); lab <- rep("", m)
  for (i in 1:m) {
    start[i] <- b$smooth[[i]]$first.para; stop[i] <- b$smooth[[i]]$last.para
    lab[i] <- b$smooth[[i]]$label
  }
  if (min(start) > 1) {
    start <- c(1, start); stop <- c(min(start) - 1, stop); lab <- c("para", lab); m <- m + 1
  }
  conc <- list()
  for (i in 1:3) conc[[i]] <- matrix(1, m, m)
  for (i in 1:m) {
    Xi <- X[, start[i]:stop[i], drop = FALSE]
    r <- ncol(Xi)
    for (j in 1:m) if (i != j) {
      Xj <- X[, start[j]:stop[j], drop = FALSE]
      R <- qr.R(qr(cbind(Xi, Xj), LAPACK = FALSE, tol = 0))[, -(1:r), drop = FALSE]
      Rt <- qr.R(qr(R, tol = 0))
      # 'worst' on full-rank versions of the two terms (the approved fix)
      Xi_r <- independent_cols(Xi); Xj_r <- independent_cols(Xj); r_r <- ncol(Xi_r)
      R_r  <- qr.R(qr(cbind(Xi_r, Xj_r), LAPACK = FALSE, tol = 0))[, -(1:r_r), drop = FALSE]
      Rt_r <- qr.R(qr(R_r, tol = 0))
      conc[[1]][i, j] <- svd(forwardsolve(t(Rt_r), t(R_r[1:r_r, , drop = FALSE])))$d[1]^2
      # 'observed' and 'estimate': mgcv's code, unchanged
      beta <- b$coef[start[j]:stop[j]]
      conc[[2]][i, j] <- sum((R[1:r, , drop = FALSE] %*% beta)^2) / sum((Rt %*% beta)^2)
      conc[[3]][i, j] <- sum(R[1:r, ]^2) / sum(R^2)
    }
  }
  for (i in 1:3) rownames(conc[[i]]) <- colnames(conc[[i]]) <- lab
  names(conc) <- c("worst", "observed", "estimate")
  conc
}
cc <- concurvity_c6(fit)
season_lbl <- "s(week)"
c6 <- list()
for (meas in c("worst", "observed", "estimate")) {
  m <- cc[[meas]]
  for (w in c("te(Tm,Lm)", "te(Hm,Lm)", "te(Pm,Lm)")) {
    c6[[length(c6) + 1]] <- data.frame(
      measure = meas, weather_term = w,
      weather_explained_by_season = m[season_lbl, w],   # [i, j]: term j explained by term i
      season_explained_by_weather = m[w, season_lbl])
  }
}
c6 <- do.call(rbind, c6)
write.csv(c6, file.path(OUT2, "c6_concurvity.csv"), row.names = FALSE)

say("SW full fit: converged = ", r$ok, "; C1 fallback = ", r$c1_fallback, "; C2 = ",
    r$c2_action, "; fit ", round(r$seconds, 1), " s. Checks C3 (in-sample), C5, C6 written.")
say("stage2_full_fit_checks.R finished")
