# Stage 2 shared code: data, lag matrices, model formulas, fitting with checks C1 and C2,
# held-out prediction, per-row scores and simulation. Sourced by stage2_fit_folds.R and
# stage2_full_fit_checks.R. Methods: STAGE1_PROPOSAL.md (approved 2026-11-13) and
# DEVIATIONS.md D3, D4, D7, D11.

suppressPackageStartupMessages(library(mgcv))

SEED     <- 20261113
WK_LO    <- 22; WK_HI <- 44; MAXLAG <- 16
SEASONS  <- 2006:2025
NTHREADS <- 12
N_SIM    <- 1000

# ------------------------------------------------------------------ paths and logging
script_dir <- function() {
  a <- commandArgs(trailingOnly = FALSE)
  dirname(normalizePath(sub("^--file=", "", a[grep("^--file=", a)])))
}
MP    <- normalizePath(file.path(script_dir(), ".."))
ROOT  <- normalizePath(file.path(MP, ".."))
OUT2  <- file.path(MP, "outputs", "stage2")
FOLDS <- file.path(MP, "outputs", "folds")
LOGF  <- file.path(OUT2, "run_log.txt")
dir.create(OUT2, showWarnings = FALSE, recursive = TRUE)
dir.create(FOLDS, showWarnings = FALSE, recursive = TRUE)

say <- function(...) {
  msg <- sprintf("[%s] [pid %d] %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S"),
                 Sys.getpid(), paste0(...))
  cat(msg, "\n", sep = "")
  cat(msg, "\n", sep = "", file = LOGF, append = TRUE)
}

# Write a CSV atomically (temp name in the same folder, then rename), so a crash never
# leaves a half-written file that a restart would mistake for a finished one.
write_atomic <- function(df, path) {
  tmp <- paste0(path, ".partial")
  write.csv(df, tmp, row.names = FALSE)
  file.rename(tmp, path)
}

# ------------------------------------------------------------------ data
# 2026 rows are dropped by their year field (column 3) before anything else is parsed
# (DEVIATIONS.md D11), so no 2026 case value is read.
load_data <- function(extra = character(0)) {
  csv <- file.path(ROOT, "data/processed/ca_wnv_weather_weekly.csv")
  lines <- readLines(csv)
  hdr <- strsplit(lines[1], ",", fixed = TRUE)[[1]]
  stopifnot(hdr[3] == "mmwr_year")
  yr <- suppressWarnings(as.integer(sub("^[^,]*,[^,]*,([^,]*),.*$", "\\1", lines[-1])))
  keep_rows <- which(yr %in% SEASONS)
  keep <- c("county", "mmwr_year", "mmwr_week", "tavg", "sph", "prcp_total",
            "population", "wnv_cases", extra)
  cc <- ifelse(hdr %in% keep, NA, "NULL")
  d <- read.csv(text = c(lines[1], lines[-1][keep_rows]), colClasses = cc)
  rm(lines)
  stopifnot(all(d$mmwr_year %in% SEASONS))
  d <- d[order(d$county, d$mmwr_year, d$mmwr_week), ]
  d$hum  <- d$sph * 1000            # specific humidity, g/kg (plan section 4)
  d$lprc <- log1p(d$prcp_total)     # log(1 + mm) (proposal section 3.1)

  idx <- setNames(seq_len(nrow(d)), paste(d$county, d$mmwr_year, d$mmwr_week))
  on  <- which(d$mmwr_week >= WK_LO & d$mmwr_week <= WK_HI)
  lagmat <- function(v) {
    m <- sapply(0:MAXLAG, function(L)
      v[idx[paste(d$county[on], d$mmwr_year[on], d$mmwr_week[on] - L)]])
    stopifnot(!anyNA(m))
    m
  }
  dat <- list(
    cases  = d$wnv_cases[on],
    county = factor(d$county[on]),
    year   = d$mmwr_year[on],
    week   = d$mmwr_week[on],
    pop    = d$population[on],
    logpop = log(d$population[on]),
    Tm = lagmat(d$tavg), Hm = lagmat(d$hum), Pm = lagmat(d$lprc),
    Lm = matrix(0:MAXLAG, nrow = length(on), ncol = MAXLAG + 1, byrow = TRUE)
  )
  if ("usdm_dsci" %in% extra) dat$Dm <- lagmat(d$usdm_dsci)
  stopifnot(length(dat$cases) == 58 * 23 * length(SEASONS), !anyNA(dat$cases))
  dat
}

subset_rows <- function(dat, rows) {
  lapply(dat, function(x) if (is.matrix(x)) x[rows, , drop = FALSE] else x[rows])
}

# ------------------------------------------------------------------ models (proposal section 9)
# Each model is a list of terms; each term has a label (as mgcv names it), a template and a
# basis size, so check C2 can double one term's basis size.
TERM <- list(
  week   = list(label = "s(week)",   tmpl = 's(week, bs = "cr", k = %d)', k = 10),
  county = list(label = "s(county)", tmpl = 's(county, bs = "re")',      k = NA),
  T = list(label = "te(Tm,Lm)", tmpl = 'te(Tm, Lm, bs = "cr", k = c(%d, %d))', k = 5),
  H = list(label = "te(Hm,Lm)", tmpl = 'te(Hm, Lm, bs = "cr", k = c(%d, %d))', k = 5),
  P = list(label = "te(Pm,Lm)", tmpl = 'te(Pm, Lm, bs = "cr", k = c(%d, %d))', k = 5),
  # S2 (sensitivity): county-specific seasonal timing, replaces county effect + shared curve
  fs = list(label = "s(week,county)",
            tmpl = 's(week, county, bs = "fs", xt = "cr", k = 5)', k = NA)
)

MODELS <- list(
  S       = c("county", "week"),
  W       = c("county", "T", "H", "P"),
  SW      = c("county", "week", "T", "H", "P"),
  SW_noT  = c("county", "week", "H", "P"),
  SW_noH  = c("county", "week", "T", "P"),
  SW_noP  = c("county", "week", "T", "H"),
  S2_S    = c("week", "fs"),
  S2_SW   = c("week", "fs", "T", "H", "P")
)
MAIN_MODELS <- c("S", "W", "SW", "SW_noT", "SW_noH", "SW_noP")
# S7 (only if check C3 fails): the six main models with mgcv's zero-inflated Poisson family
for (m in MAIN_MODELS) MODELS[[paste0("S7_", m)]] <- MODELS[[m]]
S7_MODELS <- paste0("S7_", MAIN_MODELS)
model_family <- function(model) if (startsWith(model, "S7_")) ziP() else nb()

term_string <- function(name, k) {
  t <- TERM[[name]]
  if (is.na(t$k)) return(t$tmpl)
  if (name == "week") sprintf(t$tmpl, k) else sprintf(t$tmpl, k, k)
}

build_formula <- function(model, kvals) {
  terms <- vapply(MODELS[[model]], function(n) term_string(n, kvals[[n]]), "")
  as.formula(paste("cases ~ offset(logpop) +", paste(terms, collapse = " + ")),
             env = globalenv())
}

default_k <- function(model) {
  setNames(lapply(MODELS[[model]], function(n) TERM[[n]]$k), MODELS[[model]])
}

# ------------------------------------------------------------------ fitting with C1
fit_once <- function(form, train, discrete, family = nb()) {
  warns <- character(0)
  t0 <- proc.time()[["elapsed"]]
  fit <- tryCatch(
    withCallingHandlers(
      bam(form, family = family, method = "fREML", discrete = discrete,
          nthreads = NTHREADS, data = train),
      warning = function(w) {
        warns <<- c(warns, conditionMessage(w)); invokeRestart("muffleWarning")
      }),
    error = function(e) e)
  el <- proc.time()[["elapsed"]] - t0
  err <- if (inherits(fit, "error")) conditionMessage(fit) else ""
  ok  <- err == "" && isTRUE(fit$converged)
  list(fit = if (err == "") fit else NULL, ok = ok, error = err, warnings = warns,
       seconds = el, discrete = discrete)
}

# C1: if the fit errors or does not converge, refit once with discrete = FALSE; if that
# also fails, stop the run (DEVIATIONS.md D3, D11).
fit_c1 <- function(form, train, tag, family = nb()) {
  r <- fit_once(form, train, discrete = TRUE, family = family)
  r$c1_fallback <- FALSE
  if (!r$ok) {
    say(tag, ": C1 failed with discrete = TRUE (converged = ",
        if (is.null(r$fit)) "NA" else r$fit$converged, "; error: ", r$error,
        "). Refitting once with discrete = FALSE.")
    r2 <- fit_once(form, train, discrete = FALSE, family = family)
    r2$c1_fallback <- TRUE
    r2$warnings <- c(paste("[discrete=TRUE attempt]", r$warnings), r2$warnings)
    r2$seconds <- r$seconds + r2$seconds
    if (!r2$ok) {
      say(tag, ": C1 FAILED AGAIN with discrete = FALSE (error: ", r2$error,
          "). Stopping as the approved fallback requires: ask the plan author.")
      quit(save = "no", status = 3)
    }
    r <- r2
  }
  r
}

# ------------------------------------------------------------------ C2
# s(week): mgcv k.check, k-index < 0.9 with p < 0.05. Weather surfaces: edf >= 0.9 k'
# (DEVIATIONS.md D7). County effect and S2's fs term: not applicable.
c2_table <- function(fit) {
  set.seed(SEED)
  kc <- k.check(fit)
  tab <- data.frame(term = rownames(kc), kprime = kc[, "k'"], edf = kc[, "edf"],
                    kindex = kc[, "k-index"], pvalue = kc[, "p-value"],
                    row.names = NULL)
  tab$rule <- ifelse(tab$term == "s(week)", "k.check",
              ifelse(grepl("^te\\(", tab$term), "edf>=0.9k'", "not applicable"))
  tab$flag <- with(tab, ifelse(rule == "k.check", !is.na(kindex) & kindex < 0.9 & pvalue < 0.05,
                        ifelse(rule == "edf>=0.9k'", edf >= 0.9 * kprime, FALSE)))
  tab
}

label_to_name <- function(lbl) {
  names(TERM)[vapply(TERM, function(t) t$label, "") == lbl]
}

# Fit a model on training rows with C1 and C2 applied. Returns the final fit and records.
fit_with_checks <- function(model, train, tag) {
  kvals <- default_k(model)
  r <- fit_c1(build_formula(model, kvals), train, tag, model_family(model))
  kc <- c2_table(r$fit); kc$stage <- "initial"
  c2_action <- "none"
  flagged <- kc$term[kc$flag]
  if (length(flagged) > 0) {
    for (lbl in flagged) { n <- label_to_name(lbl); kvals[[n]] <- 2 * kvals[[n]] }
    c2_action <- paste("doubled:", paste(flagged, collapse = "; "))
    say(tag, ": C2 flagged ", paste(flagged, collapse = ", "),
        ". Doubling basis size and refitting once.")
    r0_seconds <- r$seconds
    r <- fit_c1(build_formula(model, kvals), train, paste(tag, "(C2 refit)"),
                model_family(model))
    r$seconds <- r$seconds + r0_seconds
    kc2 <- c2_table(r$fit); kc2$stage <- "after doubling"
    still <- kc2$term[kc2$flag & kc2$term %in% flagged]
    if (length(still) > 0) {
      c2_action <- paste0(c2_action, " | still flagged after doubling: ",
                          paste(still, collapse = "; "))
      say(tag, ": C2 still flagged after doubling: ", paste(still, collapse = ", "),
          " (reported, per C2).")
    }
    kc <- rbind(kc, kc2)
  }
  r$kcheck <- kc
  r$c2_action <- c2_action
  r$kvals <- kvals
  r
}

# ------------------------------------------------------------------ prediction and scores
crps_nb <- function(y, mu, theta) {
  K <- pmax(y, qnbinom(1 - 1e-10, size = theta, mu = mu))
  vapply(seq_along(y), function(i) {
    k <- 0:K[i]
    sum((pnbinom(k, size = theta, mu = mu[i]) - (k >= y[i]))^2)
  }, 0)
}

# ---- S7 only: mgcv's zero-inflated Poisson (?ziP, b = 0). The linear predictor eta is
# log(lambda); P(y = 0) = 1 - p and P(y = k > 0) = p * dpois(k, lambda) / (1 - exp(-lambda)),
# with p = 1 - exp(-exp(theta1 + exp(theta2) * eta)), theta on mgcv's raw scale.
zip_parts <- function(eta, th) {
  lam <- exp(eta)
  p <- -expm1(-exp(th[1] + exp(th[2]) * eta))
  p <- pmin(pmax(p, 1e-15), 1 - 1e-15)
  list(lam = lam, p = p, nz = -expm1(-lam))           # nz = 1 - exp(-lambda)
}
zip_cdf <- function(k, z, i) {                         # k: vector of counts, row i
  ifelse(k < 0, 0, (1 - z$p[i]) + z$p[i] * (ppois(k, z$lam[i]) - exp(-z$lam[i])) / z$nz[i])
}
zip_quant <- function(q, z) {
  vapply(seq_along(z$lam), function(i) {
    k <- 0
    while (zip_cdf(k, z, i) < q) k <- k + 1
    k
  }, 0)
}
predict_and_score_zip <- function(fit, test) {
  th  <- fit$family$getTheta(FALSE)
  # predict() on a discrete ziP fit fails inside mgcv 1.9.4 (predict.bamd: "1:dk$nr[i]:
  # NA/NaN argument"); discrete = FALSE builds the same prediction matrix from the exact
  # covariate values instead of the discretization grid (DEVIATIONS.md D12).
  X   <- predict(fit, newdata = test, type = "lpmatrix", discrete = FALSE)
  eta <- drop(X %*% coef(fit)) + test$logpop
  z   <- zip_parts(eta, th)
  mu  <- z$p * z$lam / z$nz
  mu_chk <- predict(fit, newdata = test, type = "response", discrete = FALSE)
  if (max(abs(mu_chk - mu) / pmax(mu, 1e-12)) > 1e-6)
    stop("ziP mean does not match predict(type = 'response')")
  y <- test$cases
  logscore <- ifelse(y == 0, log1p(-z$p),
                     log(z$p) + dpois(y, z$lam, log = TRUE) - log(z$nz))
  Fy   <- vapply(seq_along(y), function(i) zip_cdf(y[i], z, i), 0)
  Fym1 <- vapply(seq_along(y), function(i) zip_cdf(y[i] - 1, z, i), 0)
  crps <- vapply(seq_along(y), function(i) {
    K <- max(y[i], qpois(1 - 1e-10, z$lam[i]))
    k <- 0:K
    sum((zip_cdf(k, z, i) - (k >= y[i]))^2)
  }, 0)
  rows <- data.frame(
    county = as.character(test$county), season = test$year, week = test$week,
    population = test$pop, observed = y, mu = mu, theta = NA_real_,
    zip_lambda = z$lam, zip_p = z$p, logscore = logscore, crps = crps, F_y = Fy, F_ym1 = Fym1,
    q05 = zip_quant(0.05, z), q25 = zip_quant(0.25, z),
    q75 = zip_quant(0.75, z), q95 = zip_quant(0.95, z))
  set.seed(SEED)
  B <- rmvn(N_SIM, coef(fit), vcov(fit))
  etas <- X %*% t(B) + test$logpop
  zs <- zip_parts(as.vector(etas), th)
  pos <- runif(length(zs$lam)) < zs$p
  ys <- ifelse(pos, qpois(runif(length(zs$lam), exp(-zs$lam), 1), zs$lam), 0)
  ys <- matrix(pmax(ys, as.numeric(pos)), nrow = nrow(etas))   # guard: positive draws >= 1
  sw <- rowsum(ys, test$week)
  draws <- data.frame(week = as.integer(rownames(sw)), sw)
  names(draws) <- c("week", sprintf("d%04d", seq_len(N_SIM)))
  list(rows = rows, draws = draws, theta = paste(signif(th, 6), collapse = ";"))
}

predict_and_score <- function(fit, test, model = "") {
  if (startsWith(model, "S7_")) return(predict_and_score_zip(fit, test))
  theta <- fit$family$getTheta(TRUE)
  X   <- predict(fit, newdata = test, type = "lpmatrix")
  eta <- drop(X %*% coef(fit)) + test$logpop
  mu  <- exp(eta)
  mu_chk <- predict(fit, newdata = test, type = "response")
  if (max(abs(log(mu_chk) - eta)) > 1e-6)
    stop("lpmatrix prediction does not match predict(type = 'response')")
  y <- test$cases
  rows <- data.frame(
    county = as.character(test$county), season = test$year, week = test$week,
    population = test$pop, observed = y, mu = mu, theta = theta,
    logscore = dnbinom(y, size = theta, mu = mu, log = TRUE),
    crps     = crps_nb(y, mu, theta),
    F_y      = pnbinom(y, size = theta, mu = mu),
    F_ym1    = ifelse(y > 0, pnbinom(y - 1, size = theta, mu = mu), 0),
    q05 = qnbinom(0.05, size = theta, mu = mu), q25 = qnbinom(0.25, size = theta, mu = mu),
    q75 = qnbinom(0.75, size = theta, mu = mu), q95 = qnbinom(0.95, size = theta, mu = mu)
  )
  # Simulation (proposal section 9; DEVIATIONS.md D11): coefficient draws, then NB draws.
  set.seed(SEED)
  B <- rmvn(N_SIM, coef(fit), vcov(fit))
  mus <- exp(X %*% t(B) + test$logpop)
  ys  <- matrix(rnbinom(length(mus), size = theta, mu = as.vector(mus)), nrow = nrow(mus))
  sw  <- rowsum(ys, test$week)                     # statewide weekly totals, 23 x N_SIM
  draws <- data.frame(week = as.integer(rownames(sw)), sw)
  names(draws) <- c("week", sprintf("d%04d", seq_len(N_SIM)))
  list(rows = rows, draws = draws, theta = theta)
}

# ------------------------------------------------------------------ one fold, resumable
fold_paths <- function(model, season) {
  b <- file.path(FOLDS, sprintf("%s_%d", model, season))
  c(pred = paste0(b, ".csv"), draws = paste0(b, "_statewide_draws.csv"),
    fit = paste0(b, "_fit.csv"), kcheck = paste0(b, "_kcheck.csv"))
}

fold_done <- function(model, season) all(file.exists(fold_paths(model, season)))

run_fold <- function(dat, model, season) {
  p <- fold_paths(model, season)
  tag <- sprintf("%s held-out %d", model, season)
  if (fold_done(model, season)) { say(tag, ": already done, skipped"); return(invisible(NA)) }
  t0 <- proc.time()[["elapsed"]]
  train <- subset_rows(dat, which(dat$year != season))
  test  <- subset_rows(dat, which(dat$year == season))
  # (all 58 counties have rows in every season, so the county factor levels are identical)
  r <- fit_with_checks(model, train, tag)
  ps <- predict_and_score(r$fit, test, model)
  total <- proc.time()[["elapsed"]] - t0
  info <- data.frame(
    model = model, season = season, n_train = length(train$cases), n_test = length(test$cases),
    converged = r$ok, c1_fallback_discrete_false = r$c1_fallback, discrete = r$discrete,
    n_warnings = length(r$warnings), warnings = paste(r$warnings, collapse = " | "),
    c2_action = r$c2_action,
    k_used = paste(names(r$kvals), unlist(lapply(r$kvals, function(v) ifelse(is.na(v), "-", v))),
                   sep = "=", collapse = ";"),
    theta = ps$theta, edf_total = sum(r$fit$edf), n_coef = length(coef(r$fit)),
    fit_seconds = round(r$seconds, 1), fold_seconds = round(total, 1),
    finished_at = format(Sys.time(), "%Y-%m-%d %H:%M:%S"))
  write_atomic(ps$rows, p[["pred"]])
  write_atomic(ps$draws, p[["draws"]])
  write_atomic(cbind(model = model, season = season, r$kcheck), p[["kcheck"]])
  write_atomic(info, p[["fit"]])          # written last: marks the fold as complete
  say(tag, ": done in ", round(total, 1), " s (fit ", round(r$seconds, 1), " s); converged = ",
      r$ok, "; C1 fallback = ", r$c1_fallback, "; C2 = ", r$c2_action,
      "; warnings = ", length(r$warnings))
  rm(r, ps); invisible(gc())
  invisible(total)
}
