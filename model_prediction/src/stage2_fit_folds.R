# Stage 2: leave-one-season-out fits, one fold at a time, resumable.
#
# Usage (from model_prediction/):
#   Rscript --vanilla src/stage2_fit_folds.R main     # 6 Section 5 models x 20 seasons
#   Rscript --vanilla src/stage2_fit_folds.R s2time   # S2: time the first fold (S2-SW, 2006)
#   Rscript --vanilla src/stage2_fit_folds.R s2       # S2: remaining folds (S2-S, S2-SW x 20)
#   Rscript --vanilla src/stage2_fit_folds.R s7       # S7 (only if C3 failed): ziP, 6 x 20
#
# Each finished model x season writes four files to outputs/folds/ (predictions, statewide
# simulation draws, k-check table, fit record; the fit record is written last). Folds whose
# files all exist are skipped, so an interrupted run can simply be restarted.
# Progress, with timestamps and this R process's PID, goes to outputs/stage2/run_log.txt.

a <- commandArgs(trailingOnly = FALSE)
source(file.path(dirname(normalizePath(sub("^--file=", "", a[grep("^--file=", a)]))),
                 "stage2_common.R"))
job <- commandArgs(trailingOnly = TRUE)[1]
if (is.na(job)) job <- "main"

say("stage2_fit_folds.R job '", job, "' started (R ", R.version$major, ".", R.version$minor,
    ", mgcv ", as.character(packageVersion("mgcv")), ", nthreads ", NTHREADS, ")")
dat <- load_data()
say("data loaded: ", length(dat$cases), " on-season county-weeks, seasons ",
    min(dat$year), "-", max(dat$year))

if (job == "main") {
  for (season in SEASONS) for (m in MAIN_MODELS) run_fold(dat, m, season)
} else if (job == "s2time") {
  secs <- run_fold(dat, "S2_SW", SEASONS[1])
  if (is.na(secs)) {
    secs <- read.csv(fold_paths("S2_SW", SEASONS[1])[["fit"]])$fold_seconds
  }
  proj_h <- secs * 40 / 3600
  dec <- if (proj_h > 2) "STOP: projection over 2 hours; ask the plan author" else
    "OK: projection within 2 hours; run S2"
  lines <- c("S2 run-time guard (STAGE1_PROPOSAL.md section 7; DEVIATIONS.md D4, D11)",
             sprintf("first S2 fold: S2_SW, season %d held out", SEASONS[1]),
             sprintf("fold time, seconds: %.1f", secs),
             sprintf("projection for 40 fits, hours: %.2f", proj_h),
             sprintf("decision: %s", dec))
  writeLines(lines, file.path(OUT2, "s2_timing.txt"))
  say("S2 timing: ", sprintf("%.1f s x 40 = %.2f h. %s", secs, proj_h, dec))
} else if (job == "s2") {
  tim <- readLines(file.path(OUT2, "s2_timing.txt"))
  if (!any(grepl("^decision: OK", tim)) && Sys.getenv("S2_APPROVED") != "1") {
    say("S2 not run: the timing guard projected over 2 hours and S2_APPROVED is not set.")
    quit(save = "no", status = 4)
  }
  for (season in SEASONS) for (m in c("S2_S", "S2_SW")) run_fold(dat, m, season)
} else if (job == "s7") {
  # S7 runs only if check C3 failed (STAGE1_PROPOSAL.md section 6; DEVIATIONS.md D8, D10)
  dec <- readLines(file.path(OUT2, "c3_decision.txt"))
  if (!any(grepl("^C3: FAIL", dec))) {
    say("S7 not run: check C3 did not fail.")
    quit(save = "no", status = 0)
  }
  if (Sys.getenv("S7_APPROVED") != "1") {           # D13: plan author reviews C3 first
    say("S7 not run: C3 failed, but S7 waits for the plan author's go-ahead (S7_APPROVED=1).")
    quit(save = "no", status = 6)
  }
  for (season in SEASONS) for (m in S7_MODELS) run_fold(dat, m, season)
} else stop("unknown job: ", job)

say("stage2_fit_folds.R job '", job, "' finished")
