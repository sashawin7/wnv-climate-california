# Stage 1b timed test fit, hhh4 family. TIME AND CONVERGENCE ONLY.
# Fits H and H+W (h = 1) once each on the full weekly series 2006-2025 with only the training
# seasons 2007-2025, weeks 19-44, in the likelihood (STAGE1_PROPOSAL.md §3.6, §3.7, §4.3).
# Also times one 2,000-path simulation of 3 weeks (what one h = 4 forecast needs) started
# inside a TRAINING season (2010 week 30); the simulated counts are discarded unread.
# No forecast of any held-out season, no score, no coefficient or summary is saved or printed.
# Writes: outputs/stage1b/timed_fit_hhh4.txt
src <- function() { a <- commandArgs(FALSE); dirname(sub("^--file=", "", a[grep("^--file=", a)])) }
source(file.path(src(), "stage1b_common.R"))
P <- mf_paths(); dir.create(P$OUT, showWarnings = FALSE, recursive = TRUE)
suppressPackageStartupMessages(library(surveillance))
H <- 1L; MAXLAG <- 16L; SEED <- 20261128L; NSIM <- 2000L
set.seed(SEED)

t0 <- proc.time()[["elapsed"]]
d <- load_weekly(P$ROOT)
cn <- sort(unique(d$county))
A <- adjacency_matrix(P$MF, cn)
t_read <- proc.time()[["elapsed"]] - t0

t1 <- proc.time()[["elapsed"]]
wide <- function(v) { m <- as.matrix(dcast(d, t ~ county, value.var = v)[, ..cn]); m }
Y <- wide("wnv_cases"); POP <- wide("population")
cal <- d[county == cn[1], .(t, mmwr_year, mmwr_week)]
stopifnot(nrow(cal) == nrow(Y), !anyNA(Y))
wk <- cal$mmwr_week
rep_m <- function(v) matrix(v, nrow(Y), ncol(Y))
cov <- list(s1 = rep_m(sin(2 * pi * wk / 52)), c1 = rep_m(cos(2 * pi * wk / 52)),
            s2 = rep_m(sin(4 * pi * wk / 52)), c2 = rep_m(cos(4 * pi * wk / 52)))
x <- sts(observed = Y, epoch = seq_len(nrow(Y)), frequency = 52,
         neighbourhood = A, population = POP / rowSums(POP))
subset <- which(cal$mmwr_year %in% 2007:2025 & wk >= 19 & wk <= 44)
# weather: constrained distributed lag, natural spline over lags h..16 with 3 df (§3.7)
B <- splines::ns(H:MAXLAG, df = 3)
d[, sph_g := sph * 1000][, lprcp := log1p(prcp_total)]
for (v in c("tavg", "sph_g", "lprcp")) {
  Wv <- wide(v); Wv <- Wv - mean(Wv[subset, ])              # centred on training weeks
  lagged <- lapply(H:MAXLAG, function(l) rbind(matrix(0, l, ncol(Wv)), Wv[seq_len(nrow(Wv) - l), ]))
  for (k in 1:3) cov[[sprintf("w_%s_%d", v, k)]] <- Reduce(`+`, Map(`*`, lagged, B[, k]))
}
t_prep <- proc.time()[["elapsed"]] - t1

ctl <- function(weather) {
  wterms <- if (weather) paste("+", grep("^w_", names(cov), value = TRUE), collapse = " ") else ""
  list(end = list(f = as.formula(paste("~ -1 + ri(type = 'iid', corr = 'none') + s1 + c1 + s2 + c2",
                                       wterms)),
                  offset = population(x)),
       ar = list(f = ~ -1 + ri(type = "iid", corr = "none") + s1 + c1),
       ne = list(f = ~ 1 + s1 + c1, weights = neighbourhood(x) == 1, normalize = TRUE),
       family = "NegBin1", subset = subset, data = cov)
}
nw <- 0L
quiet <- function(expr) withCallingHandlers(expr, warning = function(w) {
  nw <<- nw + 1L; invokeRestart("muffleWarning") })
time_fit <- function(weather) {
  s <- proc.time()[["elapsed"]]
  f <- quiet(hhh4(x, ctl(weather)))
  list(fit = f, sec = proc.time()[["elapsed"]] - s, conv = isTRUE(f$convergence))
}
nw0 <- nw; fH <- time_fit(FALSE); wH <- nw - nw0
t_sim <- {
  start <- which(cal$mmwr_year == 2010 & wk == 30)
  s <- proc.time()[["elapsed"]]
  sim <- quiet(simulate(fH$fit, nsim = NSIM, seed = SEED, subset = (start + 1):(start + 3),
                        y.start = Y[start, , drop = FALSE], simplify = TRUE))
  rm(sim); proc.time()[["elapsed"]] - s
}
nw0 <- nw; fW <- time_fit(TRUE); wW <- nw - nw0
convH <- fH$conv; convW <- fW$conv; secH <- fH$sec; secW <- fW$sec
rm(fH, fW)                                                    # nothing from the fits is kept

out <- file.path(P$OUT, "timed_fit_hhh4.txt")
writeLines(c(
  "Stage 1b timed test fit, hhh4 family. Time and convergence only: no forecast of any",
  "held-out season, no score, coefficient or summary was computed, saved or printed.",
  sprintf("date: %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S %Z")),
  "H:   NegBin1; endemic ~ iid county RE (incl. intercept) + 2 MMWR-week waves, population offset;",
  "     own AR ~ iid county RE (incl. intercept) + 1 wave; neighbours ~ 1 + 1 wave, adjacency (100 m rule,",
  "     D5) weights, normalize = TRUE (surveillance's documented setup)",
  "H+W: H + tavg, sph (g/kg), log1p(prcp) each as a 3-df natural-spline distributed lag over",
  "     lags 1-16 in the endemic part (h = 1)",
  sprintf("series: %d weeks x %d counties (2006-2025); likelihood rows: %d weeks (2007-2025, weeks 19-44)",
          nrow(Y), ncol(Y), length(subset)),
  sprintf("read CSV, elapsed seconds: %.1f", t_read),
  sprintf("build sts object and covariates, elapsed seconds: %.1f", t_prep),
  sprintf("H fit, elapsed seconds: %.1f; converged: %s; warnings: %d", secH, convH, wH),
  sprintf("H+W fit, elapsed seconds: %.1f; converged: %s; warnings: %d", secW, convW, wW),
  sprintf("H simulation, %d paths x 3 weeks x %d counties (from 2010 week 30, a training week; output discarded), elapsed seconds: %.1f",
          NSIM, ncol(Y), t_sim),
  sprintf("R: %s; surveillance %s; cores: %d", R.version.string,
          packageVersion("surveillance"), parallel::detectCores())), out)
cat(readLines(out), sep = "\n")
