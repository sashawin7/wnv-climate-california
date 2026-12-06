# Stage 2 GAM family: S, G, G+W (STAGE1_PROPOSAL.md §3.2, §3.3, §3.7), with checks C1 and C2.
# mgcv::bam, nb(), fREML, discrete = TRUE, GAM_THREADS threads. Each weather te() term has its
# own identical copy of the lag matrix (model_prediction D21). Sourced after stage2_common.R.
suppressPackageStartupMessages(library(mgcv))

GAM_TERMS <- list(
  county = list(label = "s(county)",  tmpl = 's(county, bs = "re")', k = NA),
  week   = list(label = "s(week)",    tmpl = 's(week, bs = "cr", k = %d)', k = 10),
  own1   = list(label = "s(a_own1)",  tmpl = 's(a_own1, bs = "cr", k = %d)', k = 5),
  own4   = list(label = "s(a_own4)",  tmpl = 's(a_own4, bs = "cr", k = %d)', k = 5),
  nb4    = list(label = "s(a_nb4)",   tmpl = 's(a_nb4, bs = "cr", k = %d)', k = 5),
  std    = list(label = "s(a_std)",   tmpl = 's(a_std, bs = "cr", k = %d)', k = 5),
  T      = list(label = "te(Tm,LmT)", tmpl = 'te(Tm, LmT, bs = "cr", k = c(%d, %d))', k = 5),
  H      = list(label = "te(Hm,LmH)", tmpl = 'te(Hm, LmH, bs = "cr", k = c(%d, %d))', k = 5),
  P      = list(label = "te(Pm,LmP)", tmpl = 'te(Pm, LmP, bs = "cr", k = c(%d, %d))', k = 5))
GAM_MODELS <- list(S  = c("county", "week"),
                   G  = c("county", "week", "own1", "own4", "nb4", "std"),
                   GW = c("county", "week", "own1", "own4", "nb4", "std", "T", "H", "P"))

gam_frame <- function(P, rows) {
  f <- P$d[rows]
  L <- matrix(P$h:MAXLAG, length(rows), MAXLAG - P$h + 1L, byrow = TRUE)
  list(y = f$wnv_cases, county = factor(f$county, levels = P$counties), week = f$mmwr_week,
       lpop = log(f$population), a_own1 = log1p(f$own1_h), a_own4 = log1p(f$own4_h),
       a_nb4 = log1p(f$nb4_h), a_std = log1p(f$std_h),
       Tm = P$W$T[rows, , drop = FALSE], Hm = P$W$H[rows, , drop = FALSE],
       Pm = P$W$P[rows, , drop = FALSE], LmT = L, LmH = L, LmP = L)
}

gam_formula <- function(model, kv) {
  tt <- vapply(GAM_MODELS[[model]], function(n) {
    t <- GAM_TERMS[[n]]
    if (is.na(t$k)) t$tmpl else if (grepl("^te", t$label)) sprintf(t$tmpl, kv[[n]], kv[[n]])
    else sprintf(t$tmpl, kv[[n]])
  }, "")
  as.formula(paste("y ~ offset(lpop) +", paste(tt, collapse = " + ")), env = globalenv())
}

gam_fit_once <- function(form, train) {
  warns <- character(0)
  t0 <- proc.time()[["elapsed"]]
  fit <- tryCatch(withCallingHandlers(
    bam(form, family = nb(), data = train, method = "fREML", discrete = TRUE,
        nthreads = GAM_THREADS),
    warning = function(w) { warns <<- c(warns, conditionMessage(w)); invokeRestart("muffleWarning") }),
    error = function(e) e)
  err <- if (inherits(fit, "error")) conditionMessage(fit) else ""
  list(fit = if (err == "") fit else NULL, ok = err == "" && isTRUE(fit$converged), error = err,
       warnings = warns, seconds = proc.time()[["elapsed"]] - t0)
}

# C2: k.check (k-index < 0.9 with p < 0.05) for s(week) and the recent-case curves; edf >= 90%
# of k' for weather surfaces; not applicable to the county random effect.
gam_c2 <- function(fit) {
  set.seed(SEED)
  kc <- k.check(fit)
  tab <- data.table(term = rownames(kc), kprime = kc[, "k'"], edf = kc[, "edf"],
                    kindex = kc[, "k-index"], pvalue = kc[, "p-value"])
  tab[, rule := fifelse(term == "s(county)", "not applicable",
                fifelse(startsWith(term, "te("), "edf>=0.9k'", "k.check"))]
  tab[, flag := fifelse(rule == "k.check", !is.na(kindex) & kindex < 0.9 & pvalue < 0.05,
                fifelse(rule == "edf>=0.9k'", edf >= 0.9 * kprime, FALSE))]
  tab
}

# Fit with C1 (no automatic fallback: a failure is returned, not retried) and C2 (double a
# flagged term's k once, refit; report if still flagged).
gam_fit_checked <- function(model, train) {
  kv <- setNames(lapply(GAM_MODELS[[model]], function(n) GAM_TERMS[[n]]$k), GAM_MODELS[[model]])
  r <- gam_fit_once(gam_formula(model, kv), train)
  if (!r$ok) return(r)
  kc <- gam_c2(r$fit)[, stage := "initial"]
  r$c2 <- "none"
  flagged <- kc[flag == TRUE, term]
  if (length(flagged)) {
    for (lbl in flagged) {
      n <- names(GAM_TERMS)[vapply(GAM_TERMS, `[[`, "", "label") == lbl]
      kv[[n]] <- 2L * kv[[n]]
    }
    s0 <- r$seconds
    r2 <- gam_fit_once(gam_formula(model, kv), train)
    r2$seconds <- r2$seconds + s0
    if (!r2$ok) return(r2)
    kc2 <- gam_c2(r2$fit)[, stage := "after doubling"]
    still <- kc2[flag == TRUE & term %in% flagged, term]
    r2$c2 <- paste0("doubled: ", paste(flagged, collapse = "; "),
                    if (length(still)) paste0(" | still flagged: ", paste(still, collapse = "; ")) else "")
    kc <- rbind(kc, kc2); r <- r2
  }
  r$kcheck <- kc
  r$kv <- kv
  r
}

# Held-out forecasts: NB(mu, theta) per county-week; statewide draws from NSIM coefficient
# draws (mgcv posterior) followed by NB draws. `means` holds what the ensemble script needs to
# regenerate the county-mean draws exactly (lpmatrix, coefficients, covariance, offset, seed).
gam_forecast <- function(fit, test) {
  theta <- fit$family$getTheta(TRUE)
  X <- predict(fit, newdata = test, type = "lpmatrix")
  eta <- drop(X %*% coef(fit)) + test$lpop
  chk <- predict(fit, newdata = test, type = "response")
  if (max(abs(log(chk) - eta)) > 1e-6) stop("lpmatrix prediction does not match predict()")
  mu <- exp(eta)
  sc <- nb_scores(test$y, mu, theta)
  set.seed(SEED)
  B <- rmvn(NSIM, coef(fit), vcov(fit))
  MU <- exp(X %*% t(B) + test$lpop)
  Ys <- matrix(rnbinom(length(MU), size = theta, mu = as.vector(MU)), nrow = nrow(MU))
  list(scores = sc, theta = theta, draws = statewide_draws(test$week, Ys),
       means = list(X = X, beta = coef(fit), V = vcov(fit), off = test$lpop, seed = SEED,
                    nsim = NSIM, theta = theta))
}

# One fold: model in {S, G, GW}; S is horizon-free and written with h = 0.
run_gam_fold <- function(P, win, model, fold) {
  h_lab <- if (model == "S") 0L else P$h
  ff <- fold_files(win, model, h_lab, fold$scheme, fold$season)
  tag <- sprintf("%s %s h=%d %s %d", win, model, h_lab, fold$scheme, fold$season)
  if (fold_done(ff)) { say(tag, ": already done, skipped"); return(invisible("skipped")) }
  t0 <- proc.time()[["elapsed"]]
  r_tr <- window_rows(P, win, fold$train)
  r_te <- window_rows(P, win, fold$season)
  stopifnot(!any(P$d$mmwr_year[r_tr] == fold$season))
  train <- gam_frame(P, r_tr); test <- gam_frame(P, r_te)
  r <- gam_fit_checked(model, train)
  if (!r$ok) {
    record_failure(ff, tag, paste("converged =", if (is.null(r$fit)) NA else r$fit$converged,
                                  "; error:", r$error))
    return(invisible("failed"))
  }
  fc <- gam_forecast(r$fit, test)
  write_atomic(fold_rows(P$d[r_te], fc$scores), ff[["rows"]])
  write_atomic(fc$draws, ff[["draws"]])
  if (model == "G") write_atomic(fc$means, ff[["means"]])
  write_atomic(cbind(window = win, model = model, h = h_lab, scheme = fold$scheme,
                     season = fold$season, r$kcheck), sub("_fit\\.csv$", "_kcheck.csv", ff[["fit"]]))
  write_atomic(data.table(window = win, model = model, h = h_lab, scheme = fold$scheme,
                          season = fold$season, n_train = length(r_tr), n_test = length(r_te),
                          converged = r$ok, n_warnings = length(r$warnings),
                          warnings = paste(r$warnings, collapse = " | "), c2 = r$c2,
                          k_used = paste(names(r$kv), unlist(lapply(r$kv, function(v) ifelse(is.na(v), "-", v))),
                                         sep = "=", collapse = ";"),
                          theta = fc$theta, edf_total = sum(r$fit$edf),
                          fit_seconds = round(r$seconds, 1),
                          fold_seconds = round(proc.time()[["elapsed"]] - t0, 1),
                          finished_at = format(Sys.time(), "%Y-%m-%d %H:%M:%S")),
               ff[["fit"]])                                  # written last: marks the fold done
  say(tag, ": done in ", round(proc.time()[["elapsed"]] - t0, 1), " s; C2 = ", r$c2,
      "; warnings = ", length(r$warnings))
  invisible("done")
}
