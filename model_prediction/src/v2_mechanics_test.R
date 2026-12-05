# Corrected run (v2): mechanics test of the new code path before launch (DEVIATIONS.md D21).
# Real covariates, SIMULATED case counts: no project case value enters any fit here. Writes only
# to model_prediction/.cache/smoke/ (deleted afterwards); feeds no result.
# Usage (from model_prediction/): Rscript --vanilla src/v2_mechanics_test.R

a <- commandArgs(trailingOnly = FALSE)
source(file.path(dirname(normalizePath(sub("^--file=", "", a[grep("^--file=", a)]))), "v2_common.R"))
SMOKE <- file.path(MP, ".cache", "smoke")
dir.create(SMOKE, showWarnings = FALSE, recursive = TRUE)
LOGF <- file.path(SMOKE, "log.txt")

for (m in c("W", "SW", "SW_noT", "SW_noH", "SW_noP", "S2_SW", "S8_SWD", "S", "S1_S", "S2_S"))
  say(m, ": ", deparse1(build_formula(m, default_k(m))))

dat <- load_data()
stopifnot(is.null(dat$Lm), identical(dat$LmT, dat$LmH), identical(dat$LmT, dat$LmP),
          all(dat$LmT[1, ] == 0:16))
set.seed(1)
dat$cases <- rnbinom(length(dat$cases), size = 0.5,
                     mu = exp(dat$logpop - 11.5 - 0.004 * (dat$week - 36)^2 +
                              0.03 * (dat$Tm[, 7] - 20)))          # SIMULATED counts
tr <- which(dat$year %in% 2007:2009); te <- which(dat$year == 2006)
run_fit3(dat, "SW", 2006, tr, te, SMOKE, "MECHANICS SW (simulated cases)", "2007-2009",
         after = function(fit, train) dlnm_curves(fit, train, file.path(SMOKE, "fig4_curves.csv")))
run_fit3(dat, "W", 2006, tr, te, SMOKE, "MECHANICS W (simulated cases)", "2007-2009")
stopifnot(all(file.exists(out_paths(SMOKE, "SW", 2006)[1:4])), all(file.exists(out_paths(SMOKE, "W", 2006)[1:4])))
kc <- read.csv(out_paths(SMOKE, "SW", 2006)[["kcheck"]])
say("SW kcheck terms: ", paste(unique(kc$term), collapse = ", "), "; rules: ",
    paste(unique(kc$rule), collapse = ", "))
stopifnot(all(c("te(Tm,LmT)", "te(Hm,LmH)", "te(Pm,LmP)") %in% kc$term),
          all(kc$rule[startsWith(kc$term, "te(")] == "edf>=0.9k'"))
c4 <- read.csv(file.path(SMOKE, "fig4_curves.csv"))
say("fig4 curves: ", nrow(c4), " rows; variables ", paste(unique(c4$variable), collapse = ", "))
stopifnot(setequal(unique(c4$variable), c("Tm", "Hm", "Pm")))

# C6 code path: rank per term and the standard concurvity call (as in v2_full_fit_checks.R)
r <- fit_with_checks3("SW", subset_rows(dat, tr), "MECHANICS SW full-fit path")
X <- model.matrix(r$fit)
for (sm in r$fit$smooth) {
  Xi <- X[, sm$first.para:sm$last.para, drop = FALSE]
  say("rank ", sm$label, ": ", qr(Xi, tol = 1e-7)$rank, "/", ncol(Xi))
}
cc <- tryCatch(concurvity(r$fit, full = FALSE), error = function(e) e)
say("standard concurvity: ", if (inherits(cc, "error")) paste("ERROR", conditionMessage(cc)) else
    paste("runs; estimate s(week) row:", paste(sprintf("%.3f", cc$estimate["s(week)", c("te(Tm,LmT)", "te(Hm,LmH)", "te(Pm,LmP)")]), collapse = " ")))

# data builders used by final2026 / S3 / S8
d <- read_weekly(2006:2007)
on <- which(d$mmwr_week >= WK_LO & d$mmwr_week <= WK_HI)
dd <- make_dat(d, on)
stopifnot(is.null(dd$Lm), !is.null(dd$LmP))
da <- add_anomalies(d, 2007)
dd <- make_dat(da, on, cols = c(T = "tavg_anom", H = "hum_anom", P = "lprc_anom"))
stopifnot(is.null(dd$Lm), !is.null(dd$LmT))
d8 <- load_data(extra = "usdm_dsci")
stopifnot(!is.null(d8$LmD), identical(d8$LmD, d8$LmT))
say("MECHANICS TEST PASSED")
