# Corrected run (v2): every weather-model fit, with a separate copy of the lag matrix for each
# te() term (DEVIATIONS.md D21). One fit at a time, resumable.
#
# Usage (from model_prediction/):
#   Rscript --vanilla src/v2_fit.R s2main     # Stage 2: W, SW, SW_noT, SW_noH, SW_noP x 20 seasons
#   Rscript --vanilla src/v2_fit.R s2time     # Stage 2: S2 run-time guard (first S2_SW fold, x 40 <= 2 h)
#   Rscript --vanilla src/v2_fit.R s2         # Stage 2: S2_SW x 20 (only if the guard says OK)
#   Rscript --vanilla src/v2_fit.R final2026  # Stage 3: five weather models on 2006-2025, scored on 2026
#                                             #          (also writes the Figure 4 curves from SW)
#   Rscript --vanilla src/v2_fit.R s1         # Stage 3: S1 forward-in-time, SW x test seasons 2011-2025
#   Rscript --vanilla src/v2_fit.R s3         # Stage 3: S3 weather anomalies, SW x 20 seasons
#   Rscript --vanilla src/v2_fit.R s8         # Stage 3: S8 drought, SW + drought x 20 seasons
#   Rscript --vanilla src/v2_fit.R repro      # Stage 3: reproducibility, SW 2014 refitted from scratch
#   Rscript --vanilla src/v2_fit.R stage3     # final2026, s1, s3, s8, repro, in that order
# (SW on all 20 seasons for checks C3, C5, C6: src/v2_full_fit_checks.R.)
#
# Models without a lag matrix (S, S1_S, S2_S, and the S 2026 fit) are reused from the original
# run and never refitted (D21). Finished fits (all four files) and fits recorded as failed
# (*_FAILED.txt; C1 as D17, no discrete = FALSE refit) are skipped on restart.
#   s2main, s2, s1, s3, s8 -> outputs/folds_v2/      final2026 -> outputs/stage3_v2/final2026/
#   repro -> outputs/stage3_v2/repro_folds/          log -> outputs/stage3_v2/run_log.txt

a <- commandArgs(trailingOnly = FALSE)
source(file.path(dirname(normalizePath(sub("^--file=", "", a[grep("^--file=", a)]))), "v2_common.R"))
job <- commandArgs(trailingOnly = TRUE)[1]
ALL <- c("s2main", "s2time", "s2", "final2026", "s1", "s3", "s8", "repro")
jobs <- if (is.na(job)) stop("give a job") else if (job == "stage3")
  c("final2026", "s1", "s3", "s8", "repro") else job
stopifnot(all(jobs %in% ALL))
WEATHER_MODELS <- setdiff(MAIN_MODELS, REUSED)          # W, SW, SW_noT, SW_noH, SW_noP
stopifnot(identical(WEATHER_MODELS, c("W", "SW", "SW_noT", "SW_noH", "SW_noP")))

say("v2_fit.R job '", job, "' started (R ", R.version$major, ".", R.version$minor,
    ", mgcv ", as.character(packageVersion("mgcv")), ", nthreads ", NTHREADS,
    "; separate lag-matrix copies, D21)")
say("formula SW: ", deparse1(build_formula("SW", default_k("SW"))))

# ------------------------------------------------------------------ Stage 2 main folds
if ("s2main" %in% jobs) {
  dat <- load_data()
  stopifnot(is.null(dat$Lm), identical(dat$LmT, dat$LmH), identical(dat$LmT, dat$LmP))
  say("data loaded: ", length(dat$cases), " on-season county-weeks, seasons ",
      min(dat$year), "-", max(dat$year))
  for (season in SEASONS) for (m in WEATHER_MODELS)
    run_fit3(dat, m, season, which(dat$year != season), which(dat$year == season), FOLDS,
             sprintf("v2 %s held-out %d", m, season), "the other 19 seasons")
  rm(dat); invisible(gc())
}

# ------------------------------------------------------------------ S2 timing guard and folds
if ("s2time" %in% jobs) {
  dat <- load_data()
  p <- out_paths(FOLDS, "S2_SW", SEASONS[1])
  run_fit3(dat, "S2_SW", SEASONS[1], which(dat$year != SEASONS[1]), which(dat$year == SEASONS[1]),
           FOLDS, sprintf("v2 S2_SW held-out %d (S2 timing guard)", SEASONS[1]), "the other 19 seasons")
  if (file.exists(p[["fit"]])) {
    secs <- read.csv(p[["fit"]])$fold_seconds
    proj_h <- secs * 40 / 3600
    dec <- if (proj_h > 2) "STOP: projection over 2 hours; ask the plan author" else
      "OK: projection within 2 hours; run S2"
  } else {
    secs <- NA; proj_h <- NA; dec <- "STOP: the first S2 fold failed C1 (recorded); S2 incomplete"
  }
  writeLines(c("S2 run-time guard (STAGE1_PROPOSAL.md section 7; DEVIATIONS.md D4, D11, D21)",
               sprintf("first S2 fold: S2_SW (separate lag copies), season %d held out", SEASONS[1]),
               sprintf("fold time, seconds: %.1f", secs),
               sprintf("projection for 40 fits, hours: %.2f", proj_h),
               sprintf("decision: %s", dec)), file.path(OUT2, "s2_timing.txt"))
  say("S2 timing (v2): ", sprintf("%.1f s x 40 = %.2f h. %s", secs, proj_h, dec))
  rm(dat); invisible(gc())
}
if ("s2" %in% jobs) {
  tim <- readLines(file.path(OUT2, "s2_timing.txt"))
  if (!any(grepl("^decision: OK", tim))) {
    say("S2 (v2) not run: ", tim[grepl("^decision", tim)])
  } else {
    dat <- load_data()
    for (season in SEASONS)
      run_fit3(dat, "S2_SW", season, which(dat$year != season), which(dat$year == season), FOLDS,
               sprintf("v2 S2_SW held-out %d", season), "the other 19 seasons")
    rm(dat); invisible(gc())
  }
}

# ------------------------------------------------------------------ 2026 final test
if ("final2026" %in% jobs) {
  w26 <- weeks_2026()
  say("2026 test: last 2026 week in the CDPH file = ", w26$last_in_file, "; scored weeks ",
      min(w26$scored), "-", max(w26$scored), " (last 4 weeks in the file dropped)")
  d <- read_weekly(c(SEASONS, 2026))
  on <- which((d$mmwr_year %in% SEASONS & d$mmwr_week >= WK_LO & d$mmwr_week <= WK_HI) |
              (d$mmwr_year == 2026 & d$mmwr_week %in% w26$scored))
  dat <- make_dat(d, on)
  rm(d)
  tr <- which(dat$year %in% SEASONS); te <- which(dat$year == 2026)
  stopifnot(length(tr) == 58 * 23 * 20, length(te) == 58 * length(w26$scored))
  out <- file.path(OUT3, "final2026")
  dir.create(out, showWarnings = FALSE, recursive = TRUE)
  writeLines(c(sprintf("last 2026 week in data/raw/wnv_human_cases.csv: %d", w26$last_in_file),
               sprintf("scored 2026 weeks: %d-%d", min(w26$scored), max(w26$scored)),
               sprintf("test county-weeks: %d", length(te)),
               "S_2026 is reused from outputs/stage3/final2026/ (no lag matrix, D21)"),
             file.path(out, "weeks_2026.txt"))
  for (m in WEATHER_MODELS) {
    after <- NULL
    if (m == "SW") after <- function(fit, train) dlnm_curves(fit, train, file.path(OUT3, "fig4_curves.csv"))
    run_fit3(dat, m, 2026, tr, te, out, sprintf("v2 %s trained 2006-2025, scored 2026", m),
             "all seasons 2006-2025", after = after)
  }
  if (!file.exists(file.path(OUT3, "fig4_curves.csv")) &&
      file.exists(out_paths(out, "SW", 2026)[["fit"]]))
    say("NOTE: SW 2026 fit exists but fig4_curves.csv does not (Figure 4 incomplete)")
  rm(dat); invisible(gc())
}

# ------------------------------------------------------------------ S1 forward-in-time
if ("s1" %in% jobs) {
  dat <- load_data()
  for (season in 2011:2025)
    run_fit3(dat, "S1_SW", season, which(dat$year < season), which(dat$year == season), FOLDS,
             sprintf("v2 S1_SW test %d (trained 2006-%d)", season, season - 1),
             sprintf("seasons 2006-%d", season - 1))
  rm(dat); invisible(gc())
}

# ------------------------------------------------------------------ S3 anomalies
if ("s3" %in% jobs) {
  d <- read_weekly(SEASONS)
  on <- which(d$mmwr_week >= WK_LO & d$mmwr_week <= WK_HI)
  for (season in SEASONS) {
    if (out_done(FOLDS, "S3_SW", season)) { say("v2 S3_SW held-out ", season, ": already done, skipped"); next }
    da <- add_anomalies(d, setdiff(SEASONS, season))
    dat <- make_dat(da, on, cols = c(T = "tavg_anom", H = "hum_anom", P = "lprc_anom"))
    stopifnot(length(dat$cases) == 58 * 23 * 20, is.null(dat$Lm))
    run_fit3(dat, "S3_SW", season, which(dat$year != season), which(dat$year == season), FOLDS,
             sprintf("v2 S3_SW held-out %d (anomalies, normals from the other 19 seasons)", season),
             "the other 19 seasons")
    rm(da, dat); invisible(gc())
  }
  rm(d)
}

# ------------------------------------------------------------------ S8 drought
if ("s8" %in% jobs) {
  dat <- load_data(extra = "usdm_dsci")
  stopifnot(!is.null(dat$Dm), !anyNA(dat$Dm), identical(dat$LmD, dat$LmT))
  for (season in SEASONS)
    run_fit3(dat, "S8_SWD", season, which(dat$year != season), which(dat$year == season), FOLDS,
             sprintf("v2 S8_SWD held-out %d", season), "the other 19 seasons")
  rm(dat); invisible(gc())
}

# ------------------------------------------------------------------ reproducibility
if ("repro" %in% jobs) {
  dat <- load_data()
  run_fit3(dat, "SW", 2014, which(dat$year != 2014), which(dat$year == 2014),
           file.path(OUT3, "repro_folds"), "v2 REPRO SW held-out 2014", "the other 19 seasons")
  rm(dat)
}

say("v2_fit.R job '", job, "' finished")
