# Stage 1 timed test fit, GAM family (model_forecast). TIME AND CONVERGENCE ONLY.
# Fits the slowest proposed GAM (G+W at horizon h = 1: S terms + recent-case terms + three
# weather DLNM surfaces over lags 1-16, each te() term with its own lag-matrix copy, D21 of
# model_prediction) once, on training seasons 2007-2025 (weeks 22-44). Makes no predictions
# and computes no scores; prints and saves no coefficients, smooths or summaries.
# Writes: outputs/stage1/timed_fit_gam.txt

suppressPackageStartupMessages({ library(mgcv); library(data.table) })
args <- commandArgs(trailingOnly = FALSE)
MF <- normalizePath(file.path(dirname(sub("^--file=", "", args[grep("^--file=", args)])), ".."))
ROOT <- dirname(MF)
OUT <- file.path(MF, "outputs", "stage1")
H <- 1L; WIN <- 4L; MAXLAG <- 16L
set.seed(20261128)

t0 <- proc.time()[["elapsed"]]
d <- fread(file.path(ROOT, "data", "processed", "ca_wnv_weather_weekly.csv"),
           select = c("county", "mmwr_year", "mmwr_week", "week_start", "tavg", "sph",
                      "prcp_total", "population", "wnv_cases"))
d[mmwr_year >= 2026, wnv_cases := NA_integer_]          # 2026 cases never used
setorder(d, county, week_start)
d[, t := seq_len(.N), by = county]
adj <- fread(file.path(OUT, "adjacency.csv"))
t_read <- proc.time()[["elapsed"]] - t0

t1 <- proc.time()[["elapsed"]]
# recent-case features (counts known up to week t-h)
d[, own4 := frollsum(wnv_cases, WIN, align = "right"), by = county]
d[, own4_h := shift(own4, H), by = county]
d[, own1_h := shift(wnv_cases, H), by = county]
Y4 <- dcast(d, t ~ county, value.var = "own4")
cn <- setdiff(names(Y4), "t")
A <- matrix(0, length(cn), length(cn), dimnames = list(cn, cn))
A[cbind(adj$county, adj$neighbour)] <- 1
NB4 <- as.matrix(Y4[, ..cn]) %*% t(A)                     # neighbours' 4-week sums
nb_long <- data.table(t = rep(Y4$t, length(cn)), county = rep(cn, each = nrow(Y4)),
                      nb4 = as.vector(NB4))
d <- merge(d, nb_long, by = c("t", "county"))
setorder(d, county, t)
d[, nb4_h := shift(nb4, H), by = county]
# weather lag matrices, lags h..16
lagm <- function(v) sapply(H:MAXLAG, function(k) d[, shift(get(v), k), by = county]$V1)
d[, sph_g := sph * 1000][, lprcp := log1p(prcp_total)]
Tm <- lagm("tavg"); Hm <- lagm("sph_g"); Pm <- lagm("lprcp")
keep <- d$mmwr_year %in% 2007:2025 & d$mmwr_week >= 22 & d$mmwr_week <= 44
tr <- d[keep]
dat <- list(y = tr$wnv_cases, county = factor(tr$county), week = tr$mmwr_week,
            lpop = log(tr$population), a_own1 = log1p(tr$own1_h), a_own4 = log1p(tr$own4_h),
            a_nb4 = log1p(tr$nb4_h), Tm = Tm[keep, ], Hm = Hm[keep, ], Pm = Pm[keep, ])
L <- matrix(H:MAXLAG, sum(keep), MAXLAG - H + 1, byrow = TRUE)
dat$LmT <- L; dat$LmH <- L; dat$LmP <- L                   # separate copies (D21)
stopifnot(!anyNA(unlist(dat[c("y", "a_own1", "a_own4", "a_nb4")])), !anyNA(dat$Tm))
t_prep <- proc.time()[["elapsed"]] - t1

f <- y ~ offset(lpop) + s(county, bs = "re") + s(week, bs = "cr", k = 10) +
  s(a_own1, bs = "cr", k = 5) + s(a_own4, bs = "cr", k = 5) + s(a_nb4, bs = "cr", k = 5) +
  te(Tm, LmT, bs = "cr", k = c(5, 5)) + te(Hm, LmH, bs = "cr", k = c(5, 5)) +
  te(Pm, LmP, bs = "cr", k = c(5, 5))
nw <- 0L
t2 <- proc.time()[["elapsed"]]
fit <- withCallingHandlers(
  bam(f, family = nb(), data = dat, method = "fREML", discrete = TRUE, nthreads = 12),
  warning = function(w) { nw <<- nw + 1L; invokeRestart("muffleWarning") })
t_fit <- proc.time()[["elapsed"]] - t2
conv <- isTRUE(fit$converged)
rm(fit)                                                     # nothing from the fit is kept

writeLines(c(
  "Stage 1 timed test fit, GAM family. Time and convergence only: no predictions, scores,",
  "coefficients or summaries were computed or saved.",
  sprintf("date: %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S %Z")),
  "model: G+W at h = 1 (slowest proposed GAM): S terms + s(own1) + s(own4) + s(nb4) +",
  "       te(T,L) + te(H,L) + te(P,L), lags 1-16, separate lag copies; mgcv::bam, nb(),",
  "       fREML, discrete = TRUE, nthreads = 12",
  "training seasons: 2007-2025 (19 seasons), weeks 22-44",
  sprintf("rows: %d; counties: %d", sum(keep), nlevels(dat$county)),
  sprintf("read CSV, elapsed seconds: %.1f", t_read),
  sprintf("build features, elapsed seconds: %.1f", t_prep),
  sprintf("model fit, elapsed seconds: %.1f", t_fit),
  sprintf("fit converged (mgcv flag): %s; warnings during fit: %d", conv, nw),
  sprintf("R: %s; mgcv %s; cores available: %d", R.version.string,
          packageVersion("mgcv"), parallel::detectCores())),
  file.path(OUT, "timed_fit_gam.txt"))
cat(readLines(file.path(OUT, "timed_fit_gam.txt")), sep = "\n")
