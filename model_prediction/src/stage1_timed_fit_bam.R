# Stage 1: second timed test fit of SW (DEVIATIONS.md D2), for the run-time estimate only.
# Same rules as D1: no predictions, scores, coefficients, smooths or summaries are computed,
# printed or saved. Only elapsed time, convergence flag, data size and versions.
#
# Differences from D1 (src/stage1_timed_fit.R), as specified by the plan author:
#   - one shared seasonal curve + shrunk county effect s(county, bs = "re")
#     instead of county-specific curves s(week, county, bs = "fs")
#   - bam(family = nb(), method = "fREML", discrete = TRUE, nthreads = 12)
#     instead of gam(method = "REML")
# Data: on-season weeks 22-44 of 2007-2025 (19 seasons), as in D1.
#
# Run from model_prediction/:  Rscript --vanilla src/stage1_timed_fit_bam.R

suppressPackageStartupMessages(library(mgcv))
set.seed(20261113)

args <- commandArgs(trailingOnly = FALSE)
here <- dirname(normalizePath(sub("^--file=", "", args[grep("^--file=", args)])))
mp   <- normalizePath(file.path(here, ".."))
root <- normalizePath(file.path(mp, ".."))
out  <- file.path(mp, "outputs", "stage1")

WK_LO <- 22; WK_HI <- 44; MAXLAG <- 16
TRAIN <- 2007:2025
NTHREADS <- 12

keep <- c("county", "mmwr_year", "mmwr_week", "tavg", "sph", "prcp_total",
          "population", "wnv_cases")
csv <- file.path(root, "data/processed/ca_wnv_weather_weekly.csv")
hdr <- names(read.csv(csv, nrows = 1))
cc  <- ifelse(hdr %in% keep, NA, "NULL")
t_read <- system.time({
  d <- read.csv(csv, colClasses = cc)
  d <- d[d$mmwr_year %in% 2006:2025, ]          # drop 2026 (and its cases) immediately
})

# ---- 0-16 week lag matrices (lags never cross a year: earliest needed week is 6)
d <- d[order(d$county, d$mmwr_year, d$mmwr_week), ]
d$hum  <- d$sph * 1000
d$lprc <- log1p(d$prcp_total)
idx <- setNames(seq_len(nrow(d)), paste(d$county, d$mmwr_year, d$mmwr_week))
on  <- which(d$mmwr_week >= WK_LO & d$mmwr_week <= WK_HI & d$mmwr_year %in% TRAIN)
lagmat <- function(v) {
  sapply(0:MAXLAG, function(L)
    v[idx[paste(d$county[on], d$mmwr_year[on], d$mmwr_week[on] - L)]])
}
dat <- list(
  cases  = d$wnv_cases[on],
  county = factor(d$county[on]),
  week   = d$mmwr_week[on],
  logpop = log(d$population[on]),
  Tm = lagmat(d$tavg), Hm = lagmat(d$hum), Pm = lagmat(d$lprc),
  Lm = matrix(0:MAXLAG, nrow = length(on), ncol = MAXLAG + 1, byrow = TRUE)
)
stopifnot(!anyNA(dat$Tm), !anyNA(dat$Hm), !anyNA(dat$Pm))

# ---- SW as approved 2026-11-13 (STAGE1_PROPOSAL.md Sections 2 and 9)
form_SW <- cases ~ offset(logpop) +
  s(week, bs = "cr", k = 10) +                 # one shared seasonal curve
  s(county, bs = "re") +                       # shrunk county effect
  te(Tm, Lm, bs = "cr", k = c(5, 5)) +         # temperature x lag 0-16
  te(Hm, Lm, bs = "cr", k = c(5, 5)) +         # humidity x lag 0-16
  te(Pm, Lm, bs = "cr", k = c(5, 5))           # log(1+precip) x lag 0-16

n_warn <- 0L
t_fit <- system.time(
  fit <- withCallingHandlers(
    bam(form_SW, family = nb(), method = "fREML", discrete = TRUE,
        nthreads = NTHREADS, data = dat),
    warning = function(w) { n_warn <<- n_warn + 1L; invokeRestart("muffleWarning") })
)
conv <- isTRUE(fit$converged)
rm(fit); invisible(gc())

lines <- c(
  "Stage 1 timed test fit D2 (DEVIATIONS.md). Time only: no predictions or scores computed.",
  sprintf("date: %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S %Z")),
  sprintf("model: SW (approved spec), mgcv::bam, family nb(), method fREML, discrete=TRUE, nthreads=%d",
          NTHREADS),
  sprintf("training seasons: %d-%d (%d seasons), weeks %d-%d", min(TRAIN), max(TRAIN),
          length(TRAIN), WK_LO, WK_HI),
  sprintf("rows: %d; counties: %d", length(dat$cases), nlevels(dat$county)),
  sprintf("read CSV, elapsed seconds: %.1f", t_read[["elapsed"]]),
  sprintf("model fit, elapsed seconds: %.1f", t_fit[["elapsed"]]),
  sprintf("fit converged (mgcv flag): %s; warnings during fit: %d", conv, n_warn),
  sprintf("R: %s; mgcv %s; cores available: %d", R.version.string,
          as.character(packageVersion("mgcv")), parallel::detectCores()),
  "",
  "Earlier attempt D1 (gam, REML, county-specific 'fs' seasonal curves, single-threaded):",
  "did not finish; stopped after about 32 min wall clock (12:24:30-12:56:29), no output."
)
writeLines(lines, file.path(out, "timed_fit.txt"))
cat(lines, sep = "\n")
