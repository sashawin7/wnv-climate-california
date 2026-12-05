# Stage 3 model fits, one at a time, resumable (DEVIATIONS.md D17, D18).
#
# Usage (from model_prediction/):
#   Rscript --vanilla src/stage3_fit.R final2026  # six Section 5 models on 2006-2025, scored on 2026
#                                                 # (also writes the Figure 4 curves from SW)
#   Rscript --vanilla src/stage3_fit.R s1         # S1 forward-in-time: S, SW x test seasons 2011-2025
#   Rscript --vanilla src/stage3_fit.R s3         # S3 weather anomalies: SW x 20 seasons
#   Rscript --vanilla src/stage3_fit.R s8         # S8 drought: SW + drought x 20 seasons
#   Rscript --vanilla src/stage3_fit.R repro      # reproducibility: S 2014, SW 2014, SW 2025
#   Rscript --vanilla src/stage3_fit.R all        # all of the above, in that order
#
# Finished fits (all four files present) and fits recorded as failed (*_FAILED.txt) are
# skipped, so an interrupted run can simply be restarted. Progress, with timestamps and this
# R process's PID, goes to outputs/stage3/run_log.txt.
#   final2026 -> outputs/stage3/final2026/      S1, S3, S8 -> outputs/folds/ (S1_*, S3_SW_*, S8_SWD_*)
#   repro     -> outputs/stage3/repro_folds/    (the saved Stage 2 folds are never touched)

a <- commandArgs(trailingOnly = FALSE)
source(file.path(dirname(normalizePath(sub("^--file=", "", a[grep("^--file=", a)]))),
                 "stage3_common.R"))
job <- commandArgs(trailingOnly = TRUE)[1]
if (is.na(job)) job <- "all"
jobs <- if (job == "all") c("final2026", "s1", "s3", "s8", "repro") else job
stopifnot(all(jobs %in% c("final2026", "s1", "s3", "s8", "repro")))

say("stage3_fit.R job '", job, "' started (R ", R.version$major, ".", R.version$minor,
    ", mgcv ", as.character(packageVersion("mgcv")), ", nthreads ", NTHREADS, ")")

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
  say("2026 test data: ", length(tr), " training county-weeks (2006-2025), ", length(te),
      " test county-weeks (2026)")
  out <- file.path(OUT3, "final2026")
  dir.create(out, showWarnings = FALSE, recursive = TRUE)
  writeLines(c(sprintf("last 2026 week in data/raw/wnv_human_cases.csv: %d", w26$last_in_file),
               sprintf("scored 2026 weeks: %d-%d", min(w26$scored), max(w26$scored)),
               sprintf("test county-weeks: %d", length(te))),
             file.path(out, "weeks_2026.txt"))
  for (m in MAIN_MODELS) {
    after <- NULL
    if (m == "SW") after <- function(fit, train) dlnm_curves(fit, train, file.path(OUT3, "fig4_curves.csv"))
    run_fit3(dat, m, 2026, tr, te, out, sprintf("%s trained 2006-2025, scored 2026", m),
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
  for (season in 2011:2025) for (m in c("S1_S", "S1_SW")) {
    run_fit3(dat, m, season, which(dat$year < season), which(dat$year == season), FOLDS,
             sprintf("%s test %d (trained 2006-%d)", m, season, season - 1),
             sprintf("seasons 2006-%d", season - 1))
  }
  rm(dat); invisible(gc())
}

# ------------------------------------------------------------------ S3 anomalies
if ("s3" %in% jobs) {
  d <- read_weekly(SEASONS)
  on <- which(d$mmwr_week >= WK_LO & d$mmwr_week <= WK_HI)
  for (season in SEASONS) {
    if (out_done(FOLDS, "S3_SW", season)) { say("S3_SW held-out ", season, ": already done, skipped"); next }
    da <- add_anomalies(d, setdiff(SEASONS, season))
    dat <- make_dat(da, on, cols = c(T = "tavg_anom", H = "hum_anom", P = "lprc_anom"))
    stopifnot(length(dat$cases) == 58 * 23 * 20)
    run_fit3(dat, "S3_SW", season, which(dat$year != season), which(dat$year == season), FOLDS,
             sprintf("S3_SW held-out %d (anomalies, normals from the other 19 seasons)", season),
             "the other 19 seasons")
    rm(da, dat); invisible(gc())
  }
  rm(d)
}

# ------------------------------------------------------------------ S8 drought
if ("s8" %in% jobs) {
  dat <- load_data(extra = "usdm_dsci")
  stopifnot(!is.null(dat$Dm), !anyNA(dat$Dm))
  for (season in SEASONS) {
    run_fit3(dat, "S8_SWD", season, which(dat$year != season), which(dat$year == season), FOLDS,
             sprintf("S8_SWD held-out %d", season), "the other 19 seasons")
  }
  rm(dat); invisible(gc())
}

# ------------------------------------------------------------------ reproducibility
if ("repro" %in% jobs) {
  dat <- load_data()                        # the Stage 2 loader, unchanged
  out <- file.path(OUT3, "repro_folds")
  for (ms in list(c("S", 2014), c("SW", 2014), c("SW", 2025))) {
    m <- ms[1]; season <- as.integer(ms[2])
    run_fit3(dat, m, season, which(dat$year != season), which(dat$year == season), out,
             sprintf("REPRO %s held-out %d", m, season), "the other 19 seasons")
  }
  rm(dat)
}

say("stage3_fit.R job '", job, "' finished")
