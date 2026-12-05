# Stage 3 shared code. Sources the Stage 2 code unchanged (stage2_common.R) and adds only
# what Stage 3 needs (DEVIATIONS.md D17, D18):
#   - progress log in outputs/stage3/run_log.txt
#   - C1 without the discrete = FALSE refit: a failed fit is recorded and skipped (D17)
#   - the S8 drought surface and the Stage 3 model names (S1_*, S3_SW, S8_SWD)
#   - data builders for the 2026 test and for S3 (weather anomalies)
#   - one generic resumable fit-and-score step, and the Figure 4 curves
# Models, formulas, scores and simulation are the Stage 2 functions, unchanged.

.s3_args <- commandArgs(trailingOnly = FALSE)
source(file.path(dirname(normalizePath(sub("^--file=", "", .s3_args[grep("^--file=", .s3_args)]))),
                 "stage2_common.R"))

OUT3 <- file.path(MP, "outputs", "stage3")
dir.create(OUT3, showWarnings = FALSE, recursive = TRUE)
LOGF <- file.path(OUT3, "run_log.txt")        # say() now logs to the Stage 3 log

# ------------------------------------------------------------------ models
TERM$D <- list(label = "te(Dm,Lm)", tmpl = 'te(Dm, Lm, bs = "cr", k = c(%d, %d))', k = 5)
MODELS$S1_S   <- MODELS$S
MODELS$S1_SW  <- MODELS$SW
MODELS$S3_SW  <- MODELS$SW                    # same terms; the data hold anomalies
MODELS$S8_SWD <- c(MODELS$SW, "D")            # SW + drought surface

# ------------------------------------------------------------------ C1 for Stage 3 (D17)
fit_c1 <- function(form, train, tag, family = nb()) {
  r <- fit_once(form, train, discrete = TRUE, family = family)
  r$c1_fallback <- FALSE
  if (!r$ok) {
    say(tag, ": C1 FAILED (converged = ",
        if (is.null(r$fit)) "NA" else r$fit$converged, "; error: ", r$error,
        "). Recorded and skipped; no discrete = FALSE refit (DEVIATIONS.md D17).")
  }
  r
}

# fit_with_checks() from Stage 2, but it returns early (ok = FALSE) when C1 fails, either
# on the first fit or on the C2 refit, instead of stopping the run.
fit_with_checks3 <- function(model, train, tag) {
  kvals <- default_k(model)
  r <- fit_c1(build_formula(model, kvals), train, tag, model_family(model))
  if (!r$ok) { r$stage_failed <- "initial fit"; return(r) }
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
    if (!r$ok) { r$stage_failed <- "C2 refit"; return(r) }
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

# ------------------------------------------------------------------ data
# Weekly rows for the given years, all weeks, sorted by county, year, week.
read_weekly <- function(years) {
  csv <- file.path(ROOT, "data/processed/ca_wnv_weather_weekly.csv")
  lines <- readLines(csv)
  hdr <- strsplit(lines[1], ",", fixed = TRUE)[[1]]
  stopifnot(hdr[3] == "mmwr_year")
  yr <- suppressWarnings(as.integer(sub("^[^,]*,[^,]*,([^,]*),.*$", "\\1", lines[-1])))
  keep_rows <- which(yr %in% years)
  keep <- c("county", "mmwr_year", "mmwr_week", "tavg", "sph", "prcp_total",
            "population", "wnv_cases", "usdm_dsci")
  cc <- ifelse(hdr %in% keep, NA, "NULL")
  d <- read.csv(text = c(lines[1], lines[-1][keep_rows]), colClasses = cc)
  rm(lines)
  d <- d[order(d$county, d$mmwr_year, d$mmwr_week), ]
  rownames(d) <- NULL
  d$hum  <- d$sph * 1000
  d$lprc <- log1p(d$prcp_total)
  d
}

# Model data (as stage2 load_data) for the weekly rows `on`, with lag matrices built from
# the columns named in `cols` (T, H, P and optionally D).
make_dat <- function(d, on, cols = c(T = "tavg", H = "hum", P = "lprc"), drought = FALSE) {
  idx <- setNames(seq_len(nrow(d)), paste(d$county, d$mmwr_year, d$mmwr_week))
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
    Tm = lagmat(d[[cols[["T"]]]]), Hm = lagmat(d[[cols[["H"]]]]), Pm = lagmat(d[[cols[["P"]]]]),
    Lm = matrix(0:MAXLAG, nrow = length(on), ncol = MAXLAG + 1, byrow = TRUE)
  )
  if (drought) dat$Dm <- lagmat(d$usdm_dsci)
  stopifnot(!anyNA(dat$cases), !anyNA(dat$pop), nlevels(dat$county) == 58)
  dat
}

# 2026 scored weeks (plan section 2; DEVIATIONS.md D18): on-season weeks up to the last
# 2026 week in the CDPH file minus 4.
weeks_2026 <- function() {
  raw <- read.csv(file.path(ROOT, "data/raw/wnv_human_cases.csv"))
  last <- max(raw$Week[raw$Year == 2026])
  list(last_in_file = last, scored = WK_LO:min(WK_HI, last - 4))
}

# S3 (DEVIATIONS.md D18): anomalies against normals from the training seasons only.
add_anomalies <- function(d, train_years) {
  sel <- d$mmwr_year %in% train_years & d$mmwr_week >= WK_LO - MAXLAG & d$mmwr_week <= WK_HI
  for (v in c("tavg", "hum", "lprc")) {
    nm <- tapply(d[[v]][sel], list(d$county[sel], d$mmwr_week[sel]), mean)
    norm <- nm[cbind(match(d$county, rownames(nm)), match(d$mmwr_week, colnames(nm)))]
    d[[paste0(v, "_anom")]] <- d[[v]] - norm      # NA outside weeks 6-44 (never used)
  }
  d
}

# ------------------------------------------------------------------ generic fit step
out_paths <- function(outdir, model, season) {
  b <- file.path(outdir, sprintf("%s_%d", model, season))
  c(pred = paste0(b, ".csv"), draws = paste0(b, "_statewide_draws.csv"),
    fit = paste0(b, "_fit.csv"), kcheck = paste0(b, "_kcheck.csv"),
    failed = paste0(b, "_FAILED.txt"))
}
out_done <- function(outdir, model, season) {
  p <- out_paths(outdir, model, season)
  all(file.exists(p[c("pred", "draws", "fit", "kcheck")])) || file.exists(p[["failed"]])
}

# Fit `model` on dat[train_rows], predict and score dat[test_rows], write the four files
# (fit record last). Skips finished or recorded-as-failed fits. `after` (optional) is
# called with the fit and training data before the fit record is written.
run_fit3 <- function(dat, model, season, train_rows, test_rows, outdir, tag,
                     train_desc, after = NULL) {
  p <- out_paths(outdir, model, season)
  if (out_done(outdir, model, season)) {
    say(tag, ": already done", if (file.exists(p[["failed"]])) " (recorded as FAILED)" else "",
        ", skipped")
    return(invisible(NA))
  }
  dir.create(outdir, showWarnings = FALSE, recursive = TRUE)
  t0 <- proc.time()[["elapsed"]]
  train <- subset_rows(dat, train_rows)
  test  <- subset_rows(dat, test_rows)
  r <- tryCatch(fit_with_checks3(model, train, tag),
                error = function(e) list(ok = FALSE, error = conditionMessage(e),
                                         stage_failed = "C2 check"))
  ps <- NULL
  if (isTRUE(r$ok)) {
    ps <- tryCatch(predict_and_score(r$fit, test, model), error = function(e) e)
    if (inherits(ps, "error")) {
      r$ok <- FALSE; r$stage_failed <- "prediction"; r$error <- conditionMessage(ps)
      say(tag, ": prediction FAILED: ", r$error)
    }
  }
  if (!isTRUE(r$ok)) {
    writeLines(c(sprintf("model: %s; season: %d; training: %s", model, season, train_desc),
                 sprintf("failed at: %s", r$stage_failed),
                 sprintf("error: %s", if (is.null(r$error)) "" else r$error),
                 sprintf("converged flag: %s",
                         if (is.null(r$fit)) "NA" else r$fit$converged),
                 "No predictions written. Not retried with discrete = FALSE (DEVIATIONS.md D17).",
                 sprintf("recorded at: %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S"))),
               p[["failed"]])
    say(tag, ": FAILED and skipped (", r$stage_failed, ")")
    return(invisible(NA))
  }
  if (!is.null(after)) {
    ae <- tryCatch({ after(r$fit, train); NULL }, error = function(e) conditionMessage(e))
    if (!is.null(ae)) say(tag, ": extra step after the fit FAILED (", ae,
                          "); the fit's predictions are still saved")
  }
  total <- proc.time()[["elapsed"]] - t0
  info <- data.frame(
    model = model, season = season, training = train_desc,
    n_train = length(train$cases), n_test = length(test$cases),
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
  write_atomic(info, p[["fit"]])          # written last: marks the fit as complete
  say(tag, ": done in ", round(total, 1), " s (fit ", round(r$seconds, 1), " s); converged = ",
      r$ok, "; C2 = ", r$c2_action, "; warnings = ", length(r$warnings))
  rm(r, ps); invisible(gc())
  invisible(total)
}

# ------------------------------------------------------------------ Figure 4 curves (D18)
# Exposure-response (cumulative over lags 0-16) and lag-response (90th percentile vs the
# reference) for each weather surface of an SW fit, with approximate 95% intervals from
# the posterior covariance of the coefficients.
dlnm_curves <- function(fit, train, out_csv) {
  beta <- coef(fit); V <- vcov(fit)
  labs <- vapply(fit$smooth, function(s) s$label, "")
  rows <- list()
  for (v in c("Tm", "Hm", "Pm")) {
    sm <- fit$smooth[[which(labs == sprintf("te(%s,Lm)", v))]]
    ii <- sm$first.para:sm$last.para
    vals <- as.vector(train[[v]])
    ref  <- median(vals)
    hi   <- unname(quantile(vals, 0.90))
    xg   <- seq(quantile(vals, 0.01), quantile(vals, 0.99), length.out = 61)
    # Two routes to the surface's basis (DEVIATIONS.md D19). "discrete": mgcv's discretized
    # prediction, the route the fit itself and every scored prediction use (shown in
    # Figure 4). "exact": PredictMat at the exact values (saved as a check).
    # The reference row is the first row of each call, so both share one discretization.
    basis <- function(M, route) {
      M <- rbind(rep(ref, MAXLAG + 1), M)
      if (route == "exact") {
        dd <- list(M, matrix(0:MAXLAG, nrow(M), MAXLAG + 1, byrow = TRUE))
        names(dd) <- c(v, "Lm")
        X <- PredictMat(sm, dd, n = nrow(M))
      } else {
        nd <- subset_rows(train, rep(1, nrow(M)))
        nd[[v]] <- M
        X <- predict(fit, newdata = nd, type = "lpmatrix")[, ii, drop = FALSE]
      }
      sweep(X[-1, , drop = FALSE], 2, X[1, ])          # contrast with the reference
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
  # Diagnostic only (DEVIATIONS.md D19): PredictMat evaluates each surface at the exact
  # covariate values, as predict(discrete = FALSE) does; the Stage 2 predictions used mgcv's
  # discretized prediction. Measure how far apart the two are on 2,000 training rows.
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
  if (any(vapply(fit$smooth, function(s) s$label == "te(Pm,Lm)", TRUE))) {
    sm <- fit$smooth[[which(labs == "te(Pm,Lm)")]]; ii <- sm$first.para:sm$last.para
    pm <- PredictMat(sm, list(Pm = nd$Pm, Lm = nd$Lm), n = length(rs))
    say("Figure 4 check: max |PredictMat - exact lpmatrix| for te(Pm,Lm) = ",
        signif(max(abs(pm - lpE[, ii])), 3))
  }
  write_atomic(chk, sub("\\.csv$", "_discrete_vs_exact.csv", out_csv))
  say("Discrete vs exact prediction (diagnostic, D19): max |difference| in the log mean over ",
      length(rs), " training rows = ", signif(max(abs(de)), 3), "; mean = ", signif(mean(abs(de)), 3))
}
