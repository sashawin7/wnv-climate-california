# Stage 1: ONE timed test fit of the proposed main model (SW), for the run-time estimate only.
# Approved exception to "no model fitting in Stage 1"; see DEVIATIONS.md D1.
#
# What this script does NOT do: predict, score, print or save the fitted model, its
# coefficients, smooths, summaries or any diagnostics. It records only elapsed time, the
# convergence flag reported by mgcv, the data size and software versions.
#
# Data: on-season weeks 22-44 of seasons 2007-2025 (19 seasons; 2006 left out, chosen
# arbitrarily as "fold 1"). Case values for 2026 are dropped immediately after reading.
#
# Run from model_prediction/:  Rscript src/stage1_timed_fit.R

suppressPackageStartupMessages(library(mgcv))
set.seed(20261113)

args <- commandArgs(trailingOnly = FALSE)
here <- dirname(normalizePath(sub("^--file=", "", args[grep("^--file=", args)])))
mp   <- normalizePath(file.path(here, ".."))
root <- normalizePath(file.path(mp, ".."))
out  <- file.path(mp, "outputs", "stage1")

WK_LO <- 22; WK_HI <- 44; MAXLAG <- 16
TRAIN <- 2007:2025

keep <- c("county", "mmwr_year", "mmwr_week", "tavg", "sph", "prcp_total",
          "population", "wnv_cases")
hdr <- names(read.csv(file.path(root, "data/processed/ca_wnv_weather_weekly.csv"), nrows = 1))
cc  <- ifelse(hdr %in% keep, NA, "NULL")
t_read <- system.time({
  d <- read.csv(file.path(root, "data/processed/ca_wnv_weather_weekly.csv"),
                colClasses = cc)
  d <- d[d$mmwr_year %in% 2006:2025, ]          # drop 2026 (and its cases) immediately
})

# ---- build the 0-16 week lag matrices (lags never cross a year: earliest needed week is 6)
d <- d[order(d$county, d$mmwr_year, d$mmwr_week), ]
d$hum  <- d$sph * 1000
d$lprc <- log1p(d$prcp_total)
key <- paste(d$county, d$mmwr_year, d$mmwr_week)
idx <- setNames(seq_len(nrow(d)), key)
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

# ---- the proposed main model SW (STAGE1_PROPOSAL.md, Section 2)
form_SW <- cases ~ offset(logpop) +
  s(week, bs = "cr", k = 10) +                                  # shared seasonal curve
  s(week, county, bs = "fs", xt = "cr", k = 5) +                # county deviations (shrunk)
  te(Tm, Lm, bs = "cr", k = c(5, 5)) +                          # temperature x lag 0-16
  te(Hm, Lm, bs = "cr", k = c(5, 5)) +                          # humidity x lag 0-16
  te(Pm, Lm, bs = "cr", k = c(5, 5))                            # log(1+precip) x lag 0-16

t_fit <- system.time(
  fit <- gam(form_SW, family = nb(), method = "REML", data = dat)
)
conv <- isTRUE(fit$converged) && isTRUE(fit$outer.info$conv == "full convergence")
rm(fit); invisible(gc())

lines <- c(
  "Stage 1 timed test fit (DEVIATIONS.md D1). Time only: no predictions or scores computed.",
  sprintf("date: %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S %Z")),
  "model: SW (proposal Section 2), mgcv::gam, family nb(), method REML",
  sprintf("training seasons: %d-%d (%d seasons), weeks %d-%d", min(TRAIN), max(TRAIN),
          length(TRAIN), WK_LO, WK_HI),
  sprintf("rows: %d; counties: %d", length(dat$cases), nlevels(dat$county)),
  sprintf("read CSV, elapsed seconds: %.1f", t_read[["elapsed"]]),
  sprintf("model fit, elapsed seconds: %.1f", t_fit[["elapsed"]]),
  sprintf("fit converged (mgcv flags): %s", conv),
  sprintf("R: %s; mgcv %s; cores available: %d", R.version.string,
          as.character(packageVersion("mgcv")), parallel::detectCores())
)
writeLines(lines, file.path(out, "timed_fit.txt"))
cat(lines, sep = "\n")
