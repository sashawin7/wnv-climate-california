# Stage 2 hhh4 family: H, H+W (STAGE1_PROPOSAL.md §3.6, §3.7, §4.2, §4.3), checks C1, C8, C9.
# Sourced after stage2_common.R.
#
# One-week model:  mu[t, c] = nu[t, c] + lambda[t, c] * y[t-1, c] + phi[t, c] * (y[t-1, ] %*% W)[c]
# (nu, lambda, phi from surveillance::meanHHH; W = getNEweights(fit); checked against
# predict(fit) in the mechanics test).
# Forecast of week t made at t - h:
#   - county-week scores: 2,000 paths from the observed counts at t - h with the fitted
#     parameters; week t is the exact average of the paths' NB distributions (h = 1: exact NB);
#   - statewide draws: 2,000 paths, each with its own parameter draw from N(coef, vcov), then an
#     NB draw at week t; the paths' week-t means are what E3 averages (§3.5, §5.3).
# D14 (C8 fallback, §4.2 alternative): at the horizons in HHH4_DIRECT_H, H and H+W are instead
# "direct h-week" models: hhh4 refitted with its own-county and neighbour terms at lag h
# (y[t-h] predicts week t), so the forecast of week t is one exact NB given the observed counts
# at t - h, as for G and L; nothing between t - h and t is simulated. Statewide draws: one
# parameter draw per path, then an NB draw at week t. At h = 1 the two methods are the same.
suppressPackageStartupMessages({ library(surveillance); library(mgcv) })

HHH4_EXPLODE <- 400                    # C8: 10 x the largest observed county-week count
HHH4_C9_TOL  <- 0.001
HHH4_C9_NSIM <- 5000L
HHH4_DIRECT_H <- c(2L, 4L)             # D14: direct h-week fits at these horizons

# Series in hhh4's wide layout. Rows of Y = t (1..1044), columns = counties (alphabetical, as A).
hhh4_series <- function(d, A) {
  cn <- colnames(A)
  stopifnot(identical(cn, sort(unique(d$county))))
  wide <- function(dt, v) as.matrix(dcast(dt, t ~ county, value.var = v)[, ..cn])
  Y <- wide(d, "wnv_cases"); POP <- wide(d, "population")
  cal <- d[county == cn[1], .(t, mmwr_year, mmwr_week)]
  stopifnot(identical(cal$t, seq_len(nrow(Y))), !anyNA(Y))
  wk <- cal$mmwr_week
  rep_m <- function(v) matrix(v, nrow(Y), ncol(Y))
  waves <- list(s1 = rep_m(sin(2 * pi * wk / 52)), c1 = rep_m(cos(2 * pi * wk / 52)),
                s2 = rep_m(sin(4 * pi * wk / 52)), c2 = rep_m(cos(4 * pi * wk / 52)))
  dw <- copy(d)[, sph_g := sph * 1000][, lprcp := log1p(prcp_total)]
  WX <- list(tavg = wide(dw, "tavg"), sph_g = wide(dw, "sph_g"), lprcp = wide(dw, "lprcp"))
  x <- sts(observed = Y, epoch = seq_len(nrow(Y)), frequency = 52, neighbourhood = A,
           population = POP / rowSums(POP))
  list(x = x, Y = Y, cal = cal, waves = waves, WX = WX, counties = cn, d = d)
}

# Likelihood weeks: training seasons, weeks 19 to the window's last week (§4.3, Q5).
hhh4_subset <- function(S, win, seasons)
  which(S$cal$mmwr_year %in% seasons & S$cal$mmwr_week >= HHH4_FIT_LO &
          S$cal$mmwr_week <= WINDOWS[[win]][2])
hhh4_test_weeks <- function(S, win, season)
  which(S$cal$mmwr_year == season & S$cal$mmwr_week >= WINDOWS[[win]][1] &
          S$cal$mmwr_week <= WINDOWS[[win]][2])

# Covariates: the waves, plus for H+W at horizon h a 3-df natural-spline distributed lag over
# lags h..16 per weather variable, the variable centred on the likelihood weeks (§3.7). The lag
# basis includes the intercept (as dlnm's default lag basis): without it every basis column is 0
# at lag h and the effect at the most recent allowed lag would be forced to zero (D10).
hhh4_covariates <- function(S, subset, h = NULL) {
  cov <- S$waves
  if (!is.null(h)) {
    B <- splines::ns(h:MAXLAG, df = 3, intercept = TRUE)
    for (v in names(S$WX)) {
      Wv <- S$WX[[v]]; Wv <- Wv - mean(Wv[subset, ])
      lagged <- lapply(h:MAXLAG, function(l)
        rbind(matrix(0, l, ncol(Wv)), Wv[seq_len(nrow(Wv) - l), , drop = FALSE]))
      for (k in 1:3) cov[[sprintf("w_%s_%d", v, k)]] <- Reduce(`+`, Map(`*`, lagged, B[, k]))
    }
  }
  cov
}

hhh4_control <- function(S, subset, cov, lag = 1L) {
  wterms <- grep("^w_", names(cov), value = TRUE)
  wterms <- if (length(wterms)) paste("+", wterms, collapse = " ") else ""
  list(end = list(f = as.formula(paste("~ -1 + ri(type = 'iid', corr = 'none') + s1 + c1 + s2 + c2",
                                       wterms)), offset = population(S$x)),
       ar = list(f = ~ -1 + ri(type = "iid", corr = "none") + s1 + c1, lag = lag),
       ne = list(f = ~ 1 + s1 + c1, weights = neighbourhood(S$x) == 1, normalize = TRUE, lag = lag),
       family = "NegBin1", subset = subset, data = cov)
}

# Fit with C1: no error, hhh4's convergence flag, finite log-likelihood, positive-definite
# Fisher information (its inverse, fit$cov, finite with positive eigenvalues). No automatic
# fallback. ri() draws the random effects' starting values with rnorm(), so the seed is set
# just before hhh4(): every fit is then reproducible (E3 regenerates H's paths from a refit).
hhh4_fit_checked <- function(S, subset, h_weather = NULL, lag = 1L) {
  warns <- character(0)
  t0 <- proc.time()[["elapsed"]]
  ctl <- hhh4_control(S, subset, hhh4_covariates(S, subset, h_weather), lag)
  set.seed(SEED)
  fit <- tryCatch(withCallingHandlers(hhh4(S$x, ctl), warning = function(w) {
    warns <<- c(warns, conditionMessage(w)); invokeRestart("muffleWarning") }),
    error = function(e) e)
  sec <- proc.time()[["elapsed"]] - t0
  if (inherits(fit, "error"))
    return(list(ok = FALSE, why = paste("error:", conditionMessage(fit)), warnings = warns, seconds = sec))
  ev <- tryCatch(1 / max(eigen(fit$cov, symmetric = TRUE, only.values = TRUE)$values),
                 error = function(e) NA_real_)            # smallest eigenvalue of the Fisher info
  ok <- isTRUE(fit$convergence) && is.finite(fit$loglikelihood) && all(is.finite(fit$cov)) &&
    isTRUE(min(eigen(fit$cov, symmetric = TRUE, only.values = TRUE)$values) > 0)
  if (ok) {   # D14: our mean formula with y[t - lag] must equal hhh4's own fitted means
    cp <- hhh4_components(list(m = terms(fit)), fit$coefficients, subset)
    mine <- cp$nu + cp$lam * S$Y[subset - lag, ] + cp$phi * (S$Y[subset - lag, , drop = FALSE] %*% getNEweights(fit))
    if (!isTRUE(all.equal(unname(mine), unname(fitted(fit)), tolerance = 1e-8)))
      stop(sprintf("hhh4 mean formula with lag %d does not reproduce fitted(): code error", lag))
  }
  list(ok = ok, fit = fit, m = terms(fit), W = getNEweights(fit), lag = lag,
       od = grep("overdisp", names(fit$coefficients)), min_eigen_fisher = ev,
       why = sprintf("convergence = %s; loglik = %s; smallest Fisher eigenvalue = %s",
                     fit$convergence, format(fit$loglikelihood), format(ev)),
       warnings = warns, seconds = sec)
}

# nu, lambda, phi (weeks x counties) for parameter vector theta over the series rows `weeks`.
hhh4_components <- function(fr, theta, weeks) {
  mh <- meanHHH(theta, fr$m, subset = weeks, total.only = FALSE)
  list(nu = mh$endemic, lam = mh$ar.exppred, phi = mh$ne.exppred)
}

# Paths for every test week t in tt, from the observed counts at t - h. `cp(i)` returns the
# components of week index i (rows of weeks); with parameter draws they are nsim x counties
# matrices, else vectors over counties. Returns the week-t means as an array
# [test week, path, county], the week-t draws if asked, and the largest simulated count.
hhh4_run_paths <- function(fr, S, tt, h, nsim, NU, LAM, PHI, size, weeks, draw_t, direct = FALSE) {
  nC <- ncol(S$Y); W <- fr$W
  MU <- array(0, c(length(tt), nsim, nC))
  YT <- if (draw_t) array(0L, c(length(tt), nsim, nC)) else NULL
  maxsim <- 0
  step <- function(Yc, iu) {
    if (length(dim(NU)) == 3L) NU[, iu, ] + LAM[, iu, ] * Yc + PHI[, iu, ] * (Yc %*% W)
    else rep(NU[iu, ], each = nsim) + rep(LAM[iu, ], each = nsim) * Yc +
      rep(PHI[iu, ], each = nsim) * (Yc %*% W)
  }
  sz <- rep_len(size, nsim)                     # one size per path (row); recycled down columns
  for (j in seq_along(tt)) {
    t <- tt[j]
    Yc <- matrix(S$Y[t - h, ], nsim, nC, byrow = TRUE)
    if (h > 1 && !direct) for (u in (t - h + 1):(t - 1)) {
      Yc <- matrix(rnbinom(nsim * nC, size = sz, mu = step(Yc, u - weeks[1] + 1L)), nsim, nC)
      maxsim <- max(maxsim, Yc)
    }
    M <- step(Yc, t - weeks[1] + 1L)
    MU[j, , ] <- M
    if (draw_t) {
      Yt <- matrix(rnbinom(nsim * nC, size = sz, mu = M), nsim, nC)
      YT[j, , ] <- Yt; maxsim <- max(maxsim, Yt)
    }
  }
  list(MU = MU, YT = YT, maxsim = maxsim)
}

# Reorder [test week, path, county] to county-major rows (county, then week: the rows-file
# order) x paths.
hhh4_rows <- function(A) matrix(aperm(A, c(1, 3, 2)), dim(A)[1] * dim(A)[3], dim(A)[2])

# County-week forecast with the fitted parameters (§4.2 steps 1-3) and C9.
hhh4_forecast_point <- function(fr, S, tt, h, nsim = NSIM, direct = FALSE) {
  th <- fr$fit$coefficients; size <- exp(th[fr$od])
  weeks <- (min(tt) - h + 1L):max(tt)
  cp <- hhh4_components(fr, th, weeks)
  y <- as.vector(S$Y[tt, ])                     # county-major: column-wise of tt x counties
  if (h == 1L || direct) {            # exact NB given the observed counts at t - h (D14)
    stopifnot(fr$lag == h)
    mu <- as.vector(cp$nu[tt - weeks[1] + 1L, ] + cp$lam[tt - weeks[1] + 1L, ] * S$Y[tt - h, ] +
                      cp$phi[tt - weeks[1] + 1L, ] * (S$Y[tt - h, , drop = FALSE] %*% fr$W))
    return(list(scores = nb_scores(y, mu, size), nsim = NA_integer_, c9 = NA_real_, maxsim = 0))
  }
  set.seed(SEED)
  p <- hhh4_run_paths(fr, S, tt, h, nsim, cp$nu, cp$lam, cp$phi, size, weeks, draw_t = FALSE)
  M <- hhh4_rows(p$MU)
  D <- dnbinom(y, size = size, mu = M)          # y recycled down the path columns
  half <- seq_len(nsim / 2)
  c9 <- abs(mean(log(rowMeans(D[, half]))) - mean(log(rowMeans(D[, -half]))))
  list(scores = mix_scores(y, M, size), nsim = nsim, c9 = c9, maxsim = p$maxsim)
}

# Statewide draws with parameter uncertainty (§4.2 step 4, §5.3). Also returns the paths'
# week-t means (county-major rows x paths) for E3. Deterministic given (fit, tt, h, seed), so
# the ensemble script regenerates the means from a refit instead of storing them.
# D15: by default every path uses the fitted parameters (no parameter draws, as L, Q14); the
# NB draws still give each path its own counts. redraw = TRUE is the earlier version (one
# parameter draw per path from N(coef, vcov)), kept only for the C8 diagnostic.
hhh4_param_paths <- function(fr, S, tt, h, nsim = NSIM, seed = SEED, direct = FALSE, redraw = FALSE) {
  set.seed(seed)
  weeks <- (min(tt) - h + 1L):max(tt)
  nW <- length(weeks); nC <- ncol(S$Y)
  if (redraw) {
    TH <- rmvn(nsim, fr$fit$coefficients, vcov(fr$fit))
    NU <- LAM <- PHI <- array(0, c(nsim, nW, nC))
    for (k in seq_len(nsim)) {
      cp <- hhh4_components(fr, TH[k, ], weeks)
      NU[k, , ] <- cp$nu; LAM[k, , ] <- cp$lam; PHI[k, , ] <- cp$phi
    }
    size <- exp(TH[, fr$od])
  } else {
    th <- fr$fit$coefficients
    cp <- hhh4_components(fr, th, weeks)
    NU <- cp$nu; LAM <- cp$lam; PHI <- cp$phi; size <- exp(th[fr$od])
  }
  p <- hhh4_run_paths(fr, S, tt, h, nsim, NU, LAM, PHI, size, weeks, draw_t = TRUE,
                      direct = direct)
  wk <- rep(S$cal$mmwr_week[tt], nC)
  list(means = hhh4_rows(p$MU), draws = statewide_draws(wk, hhh4_rows(p$YT)), maxsim = p$maxsim)
}

# C8: spectral radius of the epidemic matrix diag(lambda) + diag(phi) t(W) at the test season's
# observed statewide peak week, and the largest over the test weeks.
hhh4_c8 <- function(fr, S, tt) {
  cp <- hhh4_components(fr, fr$fit$coefficients, tt)
  rho <- vapply(seq_along(tt), function(j)
    max(Mod(eigen(diag(cp$lam[j, ]) + diag(cp$phi[j, ]) %*% t(fr$W), only.values = TRUE)$values)), 0)
  c(rho_peak = rho[which.max(rowSums(S$Y[tt, , drop = FALSE]))], rho_max = max(rho))
}

# One fold: model in {H, HW}. H is fitted once and forecast at every horizon; HW is fitted once
# per horizon (its weather lags start at h).
run_hhh4_fold <- function(S, win, model, fold, horizons = HORIZONS) {
  todo <- Filter(function(h) !fold_done(fold_files(win, model, h, fold$scheme, fold$season)), horizons)
  for (h in setdiff(horizons, todo))
    say(sprintf("%s %s h=%d %s %d: already done, skipped", win, model, h, fold$scheme, fold$season))
  if (!length(todo)) return(invisible("skipped"))
  subset <- hhh4_subset(S, win, fold$train)
  stopifnot(!any(S$cal$mmwr_year[subset] == fold$season),
            !any(S$cal$mmwr_year[subset - 1L] == fold$season))   # no lag reaches the held-out season
  tt <- hhh4_test_weeks(S, win, fold$season)
  r_te <- which(S$d$mmwr_year == fold$season & S$d$mmwr_week >= WINDOWS[[win]][1] &
                  S$d$mmwr_week <= WINDOWS[[win]][2])
  stopifnot(identical(S$d$county[r_te], rep(S$counties, each = length(tt))),  # rows-file order
            identical(as.numeric(S$d$wnv_cases[r_te]), as.numeric(S$Y[tt, ])))   # = county-major
  frH <- list()                                   # H fits by lag (D14)
  for (h in todo) {
    direct <- h %in% HHH4_DIRECT_H; lag <- if (direct) h else 1L
    ff <- fold_files(win, model, h, fold$scheme, fold$season)
    tag <- sprintf("%s %s h=%d %s %d", win, model, h, fold$scheme, fold$season)
    t0 <- proc.time()[["elapsed"]]
    fr <- if (model == "H") {
            k <- as.character(lag)
            if (is.null(frH[[k]])) frH[[k]] <- hhh4_fit_checked(S, subset, NULL, lag)
            frH[[k]]
          } else hhh4_fit_checked(S, subset, h, lag)
    if (!fr$ok) { record_failure(ff, tag, fr$why); next }
    fp <- hhh4_forecast_point(fr, S, tt, h, direct = direct)
    if (!is.na(fp$c9) && fp$c9 > HHH4_C9_TOL) {
      say(tag, sprintf(": C9 halves differ by %.5f > %.3f; rerunning with %d paths", fp$c9,
                       HHH4_C9_TOL, HHH4_C9_NSIM))
      fp <- hhh4_forecast_point(fr, S, tt, h, HHH4_C9_NSIM, direct = direct)
    }
    pp <- hhh4_param_paths(fr, S, tt, h, direct = direct)
    c8 <- hhh4_c8(fr, S, tt)
    maxsim <- suppressWarnings(max(fp$maxsim, pp$maxsim))
    # D15: above the limit is flagged and reported, not failed (the fitted model itself is then
    # explosive and is scored as it is); a count too large to store (NA) still fails the fold.
    if (is.na(maxsim) || anyNA(pp$draws)) {
      record_failure(ff, tag, sprintf("C8: a simulated count was too large to store; rho_peak = %.3f; rho_max = %.3f",
                                      c8[["rho_peak"]], c8[["rho_max"]]))
      next
    }
    c8_flag <- maxsim > HHH4_EXPLODE
    if (c8_flag) say(tag, sprintf(": C8 FLAG (reported, not failed; D15): a simulated county-week reached %.0f (limit %d)",
                                  maxsim, HHH4_EXPLODE))
    write_atomic(fold_rows(S$d[r_te], fp$scores), ff[["rows"]])
    write_atomic(pp$draws, ff[["draws"]])
    if (model == "H") write_atomic(list(model = model, window = win, h = h, scheme = fold$scheme,
                                        season = fold$season, coef = fr$fit$coefficients,
                                        seed = SEED, nsim = NSIM, lag = lag, direct = direct),
                                   ff[["means"]])
    write_atomic(data.table(window = win, model = model, h = h, scheme = fold$scheme,
                            season = fold$season, forecast = if (direct) "direct" else "paths",
                            lag = lag, n_lik_weeks = length(subset),
                            n_test = length(r_te), converged = fr$ok,
                            loglik = fr$fit$loglikelihood, n_coef = length(fr$fit$coefficients),
                            size = exp(fr$fit$coefficients[[fr$od]]),
                            min_eigen_fisher = fr$min_eigen_fisher,
                            n_warnings = length(fr$warnings),
                            warnings = paste(fr$warnings, collapse = " | "),
                            nsim_scores = fp$nsim, c9_diff = fp$c9,
                            c8_rho_peak = c8[["rho_peak"]], c8_rho_max = c8[["rho_max"]],
                            c8_max_sim = maxsim, c8_flag = c8_flag,
                            statewide_draws = "fitted parameters (D15)", fit_seconds = round(fr$seconds, 1),
                            fold_seconds = round(proc.time()[["elapsed"]] - t0, 1),
                            finished_at = format(Sys.time(), "%Y-%m-%d %H:%M:%S")), ff[["fit"]])
    say(tag, ": done in ", round(proc.time()[["elapsed"]] - t0, 1), " s; C9 = ",
        format(fp$c9, digits = 3), "; C8 rho_peak = ", round(c8[["rho_peak"]], 3),
        ", max simulated = ", maxsim)
  }
  invisible("done")
}
