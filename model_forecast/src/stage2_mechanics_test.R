# Stage 2 mechanics test (HANDOFF.md Part C step 7; STAGE1_PROPOSAL.md §7). SIMULATED CASES ONLY.
#
# The real case column is dropped as soon as the table is read. Cases are then simulated from
# a known process on the real counties, populations, calendar, weather and adjacency:
#   mu[t, c] = 58 * popshare[t, c] * 0.04 * exp(3 cos(2 pi (week - 32) / 52))      (season)
#            + 0.45 * y[t-1, c]                                                    (own county)
#            + 0.25 * sum_j y[t-1, j] * W[j, c]                                    (neighbours)
#   y ~ NB(mu, size 3).
# The test runs the same functions the Stage 2 run uses (stage2_gam.R, stage2_lgb.R,
# stage2_hhh4.R) and checks:
#   A. information rule: inputs for week t never change when cases or weather after t - h change,
#      and do change when week t - h changes (so the test can see a leak);
#   B. held-out isolation: changing the held-out season's cases (and weather for H+W) leaves
#      every fit identical (G, L, H, H+W coefficients / predictions);
#   C. the hhh4 forecast of week t (paths and parameter-draw paths) ignores everything after
#      t - h, at h = 1, 2, 4;
#   D. our hhh4 one-week mean equals predict(); a mixture of identical NBs scores like one NB;
#   E. G, L and H recover the direction of the own-county, neighbour and season effects;
#   F. end to end: one fold of every model and both ensembles writes complete files (members'
#      draws regenerated exactly from their recipes) and is skipped on a rerun.
# Writes fold files to model_forecast/.cache/stage2_mechanics/ (git-ignored, deleted first) and
# the report to outputs/stage2/mechanics_test.txt. Stops with an error if any check fails.
.a <- commandArgs(trailingOnly = FALSE)
.dir <- dirname(normalizePath(sub("^--file=", "", .a[grep("^--file=", .a)])))
.out <- file.path(dirname(.dir), ".cache", "stage2_mechanics")
unlink(.out, recursive = TRUE)
dir.create(.out, recursive = TRUE)
Sys.setenv(MF_STAGE2_OUT = normalizePath(.out))
source(file.path(.dir, "stage2_common.R"))
source(file.path(.dir, "stage2_gam.R"))
source(file.path(.dir, "stage2_lgb.R"))
source(file.path(.dir, "stage2_hhh4.R"))
source(file.path(.dir, "stage2_ensemble.R"))
REPORT <- file.path(MF, "outputs", "stage2", "mechanics_test.txt")
dir.create(dirname(REPORT), showWarnings = FALSE, recursive = TRUE)
T_START <- proc.time()[["elapsed"]]

RES <- list()
check <- function(name, ok, detail = "") {
  ok <- isTRUE(ok)
  RES[[length(RES) + 1]] <<- data.table(check = name, result = if (ok) "PASS" else "FAIL", detail = detail)
  say(if (ok) "PASS  " else "FAIL  ", name, if (nzchar(detail)) paste0("  [", detail, "]") else "")
}
same <- function(a, b, tol = 0) {
  if (tol == 0) return(identical(a, b))
  isTRUE(max(abs(a - b)) <= tol)
}
timed <- list()
tick <- function(lbl, expr) { s <- proc.time()[["elapsed"]]; v <- expr
  timed[[lbl]] <<- proc.time()[["elapsed"]] - s; v }

# ------------------------------------------------------------------ simulated cases
d <- load_series()
d[, wnv_cases := NULL]                                    # the real case column is never used
cn <- sort(unique(d$county)); A <- adjacency_matrix(MF, cn)
POP <- as.matrix(dcast(d, t ~ county, value.var = "population")[, ..cn])
share <- POP / rowSums(POP)
cal <- d[county == cn[1], .(t, mmwr_year, mmwr_week)]
Wn <- A / rowSums(A)
TRUE_LAM <- 0.45; TRUE_PHI <- 0.25; TRUE_PEAK <- 32
set.seed(SEED)
nu <- 58 * share * 0.04 * exp(3 * cos(2 * pi * (cal$mmwr_week - TRUE_PEAK) / 52))
Ysim <- matrix(0L, nrow(POP), length(cn))
for (t in seq_len(nrow(POP))) {
  mu <- nu[t, ] + if (t > 1) TRUE_LAM * Ysim[t - 1, ] + TRUE_PHI * drop(Ysim[t - 1, ] %*% Wn) else 0
  Ysim[t, ] <- rnbinom(length(cn), size = 3, mu = mu)
}
d[, wnv_cases := Ysim[cbind(t, match(county, cn))]]
say(sprintf("simulated cases: %d county-weeks, total %d, largest %d, share zero %.2f",
            nrow(d), sum(d$wnv_cases), max(d$wnv_cases), mean(d$wnv_cases == 0)))

P <- setNames(lapply(HORIZONS, function(h) prepare_inputs(d, A, h)), paste0("h", HORIZONS))
S <- hhh4_series(d, A)

# ------------------------------------------------------------------ A. information rule (inputs)
INPUTS <- c("own1_h", "own4_h", "nb4_h", "std_h")
set.seed(SEED + 1L)
cuts <- sample(cal[mmwr_week >= 22 & mmwr_week <= 51]$t, 6)
for (h in HORIZONS) {
  P0 <- P[[paste0("h", h)]]
  for (t0 in cuts) {
    e <- copy(d)
    e[t > t0 - h, `:=`(wnv_cases = wnv_cases + 7L, tavg = tavg + 5, sph = sph * 1.5,
                       prcp_total = prcp_total + 10)]
    Pe <- prepare_inputs(e, A, h)
    old <- P0$d$t <= t0; nxt <- P0$d$t == t0 + 1
    unchanged <- identical(as.list(P0$d[old, ..INPUTS]), as.list(Pe$d[old, ..INPUTS])) &&
      all(vapply(c("T", "H", "P"), function(v) identical(P0$W[[v]][old, ], Pe$W[[v]][old, ]), TRUE))
    sees <- all(P0$d$own1_h[nxt] != Pe$d$own1_h[nxt]) &&
      all(P0$W$T[nxt, 1] != Pe$W$T[nxt, 1])
    check(sprintf("A inputs h=%d cut t=%d: unchanged up to t when weeks > t-h change", h, t0), unchanged)
    check(sprintf("A inputs h=%d cut t=%d: week t+1 does change (test can see a leak)", h, t0), sees)
  }
}
check("A recent-case inputs use the right lag (own1_h at t = cases at t-h, same county)",
      all(vapply(HORIZONS, function(h) {
        f <- P[[paste0("h", h)]]$d
        all(f[, (own1_h == shift(wnv_cases, h)) | is.na(own1_h), by = county]$V1)
      }, TRUE)))

# ------------------------------------------------------------------ B. held-out isolation
WIN <- "w22_44"; HOLD <- 2015L
fold <- fold_list("loso")[[match(HOLD, SEASONS)]]
dh <- copy(d)[mmwr_year == HOLD, wnv_cases := wnv_cases * 3L + 5L]
P4 <- P$h4; P4h <- prepare_inputs(dh, A, 4L)
r_tr <- window_rows(P4, WIN, fold$train); r_te <- window_rows(P4, WIN, fold$season)

gG <- tick("G fit", gam_fit_checked("G", gam_frame(P4, r_tr)))
gGh <- gam_fit_checked("G", gam_frame(P4h, r_tr))
check("B G: converged on simulated data", gG$ok && gGh$ok)
check("B G: coefficients identical when the held-out season's cases change",
      same(coef(gG$fit), coef(gGh$fit), 1e-10),
      sprintf("max diff %.2e", max(abs(coef(gG$fit) - coef(gGh$fit)))))

trL <- lgb_frame(P4, r_tr, FALSE); teL <- lgb_frame(P4, r_te, FALSE)
lL <- tick("L fit", lgb_fit(trL)); lLh <- lgb_fit(lgb_frame(P4h, r_tr, FALSE))
pL <- predict(lL$model, teL$X, type = "raw"); pLh <- predict(lLh$model, teL$X, type = "raw")
check("B L: chosen rounds below the cap", lL$ok, sprintf("rounds %d, theta %.3f, in-sample theta %.3f",
                                                       lL$best, lL$theta, lL$theta_in))
check("B L: rounds, theta and predictions identical when the held-out season's cases change",
      lL$best == lLh$best && same(lL$theta, lLh$theta, 1e-12) && same(pL, pLh, 1e-12))

subset <- hhh4_subset(S, WIN, fold$train); tt <- hhh4_test_weeks(S, WIN, HOLD)
Sh <- hhh4_series(dh, A)
fH <- tick("H fit", hhh4_fit_checked(S, subset)); fHh <- hhh4_fit_checked(Sh, subset)
check("B H: C1 passes on simulated data", fH$ok, fH$why)
check("B H: coefficients identical when the held-out season's cases change",
      identical(fH$fit$coefficients, fHh$fit$coefficients))
Sw <- copy(S); Sw$WX <- lapply(S$WX, function(m) { m[S$cal$mmwr_year == HOLD, ] <- m[S$cal$mmwr_year == HOLD, ] + 3; m })
fW <- tick("H+W fit (h=4)", hhh4_fit_checked(S, subset, 4L)); fWh <- hhh4_fit_checked(Sw, subset, 4L)
check("B H+W: C1 passes on simulated data", fW$ok, fW$why)
check("B H+W: coefficients identical when the held-out season's weather changes",
      identical(fW$fit$coefficients, fWh$fit$coefficients))

# ------------------------------------------------------------------ C. hhh4 forecasts ignore weeks after t - h
tstar <- tt[12]
for (h in HORIZONS) {
  base_p <- hhh4_forecast_point(fH, S, tstar, h)
  base_q <- hhh4_param_paths(fH, S, tstar, h, nsim = 200L)
  Sa <- S; late <- S$cal$t > tstar - h & S$cal$mmwr_year == HOLD
  Sa$Y[late, ] <- Sa$Y[late, ] + 9
  pa <- hhh4_forecast_point(fH, Sa, tstar, h); qa <- hhh4_param_paths(fH, Sa, tstar, h, nsim = 200L)
  Sb <- S; Sb$Y[tstar - h, ] <- Sb$Y[tstar - h, ] + 9
  pb <- hhh4_forecast_point(fH, Sb, tstar, h)
  check(sprintf("C H h=%d: forecast of week t unchanged when weeks > t-h change", h),
        identical(base_p$scores$mu, pa$scores$mu) && identical(base_q$draws, qa$draws) &&
          identical(base_q$means, qa$means))
  check(sprintf("C H h=%d: forecast changes when week t-h changes (test can see a leak)", h),
        all(pb$scores$mu != base_p$scores$mu))
}
# H+W at h = 4: weather after t - h in the held-out season cannot move the forecast
wp <- hhh4_forecast_point(fW, S, tstar, 4L)
Swl <- copy(S); late <- S$cal$t > tstar - 4L & S$cal$mmwr_year == HOLD
Swl$WX <- lapply(S$WX, function(m) { m[late, ] <- m[late, ] + 3; m })
fWl <- hhh4_fit_checked(Swl, subset, 4L)
check("C H+W h=4: fit and forecast of week t unchanged when weather after t-h changes",
      identical(fW$fit$coefficients, fWl$fit$coefficients) &&
        identical(wp$scores$mu, hhh4_forecast_point(fWl, S, tstar, 4L)$scores$mu))
cvW <- hhh4_covariates(S, subset, 4L); cvWl <- hhh4_covariates(Swl, subset, 4L)
check("C H+W h=4: weather inputs for weeks <= t unchanged; week t+1 changes",
      all(vapply(grep("^w_", names(cvW), value = TRUE), function(v)
        identical(cvW[[v]][1:tstar, ], cvWl[[v]][1:tstar, ]) &&
          any(cvW[[v]][tstar + 1, ] != cvWl[[v]][tstar + 1, ]), TRUE)))

# ------------------------------------------------------------------ D. hhh4 means and mixture scores
p1 <- hhh4_forecast_point(fH, S, tt, 1L)
pr <- as.vector(predict(fH$fit, newSubset = tt, type = "response"))
check("D H h=1: our one-week mean equals predict(fit)", same(p1$scores$mu, pr, 1e-10),
      sprintf("max diff %.2e", max(abs(p1$scores$mu - pr))))
yy <- as.vector(S$Y[tt, ]); mm <- p1$scores$mu; sz <- p1$scores$theta[1]
ms <- mix_scores(yy, matrix(mm, length(mm), 40), sz); ns <- nb_scores(yy, mm, sz)
cols <- c("mu", "logscore", "crps", "F_y", "F_ym1", "q05", "q25", "q75", "q95")
check("D mixture of identical NBs scores exactly like that NB",
      all(vapply(cols, function(v) same(ms[[v]], as.numeric(ns[[v]]), 1e-8), TRUE)),
      sprintf("max diff %.2e", max(vapply(cols, function(v) max(abs(ms[[v]] - ns[[v]])), 0))))
# Independent check of the NB CRPS: E|X - y| - E|X - X'| / 2, by summation, with theta by row.
cy <- c(0, 3, 9, 40, 2); cm <- c(0.4, 1.5, 1.5, 25, 6); ct <- c(0.3, 3, 1.1, 2, 50)
alt2 <- vapply(seq_along(cy), function(i) {                 # E|X-X'| = 2 sum_k F(k)(1 - F(k))
  k <- 0:5000; pk <- dnbinom(k, size = ct[i], mu = cm[i]); Fk <- cumsum(pk)
  sum(pk * abs(k - cy[i])) - sum(Fk * (1 - Fk))
}, 0)
check("D NB CRPS (row-specific theta) equals E|X-y| - E|X-X'|/2",
      same(crps_nb(cy, cm, ct), alt2, 1e-8), sprintf("max diff %.2e", max(abs(crps_nb(cy, cm, ct) - alt2))))
set.seed(SEED + 2L)
my <- c(0, 2, 7, 30, 1, 0); MUt <- matrix(rgamma(6 * 50, 2, 2 / rep(c(0.2, 2, 5, 20, 0.8, 3), 50)), 6)
slow <- rbindlist(lapply(1:6, function(i) {
  m <- MUt[i, ]; K <- max(my[i], qnbinom(1 - 1e-10, size = 2.5, mu = max(m)))
  Fk <- vapply(0:K, function(k) mean(pnbinom(k, size = 2.5, mu = m)), 0)
  data.table(logscore = log(mean(dnbinom(my[i], size = 2.5, mu = m))),
             crps = sum((Fk - (0:K >= my[i]))^2), F_y = Fk[my[i] + 1],
             F_ym1 = if (my[i] > 0) Fk[my[i]] else 0, q05 = which(Fk >= 0.05 - 1e-12)[1] - 1,
             q95 = which(Fk >= 0.95 - 1e-12)[1] - 1)
}))
fast <- mix_scores(my, MUt, 2.5)
check("D fast mixture scores equal a direct calculation (paths that differ)",
      all(vapply(names(slow), function(v) same(fast[[v]], slow[[v]], 1e-9), TRUE)),
      sprintf("max diff %.2e", max(vapply(names(slow), function(v) max(abs(fast[[v]] - slow[[v]])), 0))))
p4 <- tick("H point paths h=4 (23 weeks)", hhh4_forecast_point(fH, S, tt, 4L))
check("C9 computed for H h=4 (2,000 paths)", is.finite(p4$c9), sprintf("halves differ by %.5f", p4$c9))
q4 <- tick("H parameter paths h=4 (23 weeks)", hhh4_param_paths(fH, S, tt, 4L))
q4b <- hhh4_param_paths(fH, S, tt, 4L)
check("D H parameter-draw paths are reproducible (E3 regenerates them from a refit)",
      identical(q4$means, q4b$means) && identical(q4$draws, q4b$draws))
check("D H statewide draws: one row per test week, 2,000 draws",
      nrow(q4$draws) == length(tt) && ncol(q4$draws) == NSIM + 1L && !anyNA(q4$draws))
c8 <- hhh4_c8(fH, S, tt)
check("C8 computed (spectral radius, largest simulated count)", all(is.finite(c8)),
      sprintf("rho_peak %.3f, rho_max %.3f, max simulated %d (true process rho ~ %.2f)",
              c8[["rho_peak"]], c8[["rho_max"]], as.integer(max(p4$maxsim, q4$maxsim)),
              max(Mod(eigen(TRUE_LAM * diag(length(cn)) + TRUE_PHI * t(Wn), only.values = TRUE)$values))))

# ------------------------------------------------------------------ E. effects recovered
gd <- gam_frame(P4, r_te)
at <- function(v, x) { g <- gd; g[[v]] <- rep(x, length(g$y)); mean(predict(gG$fit, g, type = "link")) }
hi_lo <- function(v) at(v, quantile(gd[[v]], 0.95)) - at(v, 0)
wkf <- sapply(22:44, function(w) at("week", w))
check("E G: more own-county recent cases -> higher forecast (s(own1), s(own4) rise)",
      hi_lo("a_own1") > 0 && hi_lo("a_own4") > 0,
      sprintf("own1 %.2f, own4 %.2f (log scale)", hi_lo("a_own1"), hi_lo("a_own4")))
check("E G: more neighbour cases -> higher forecast (s(nb4) rises)", hi_lo("a_nb4") > 0,
      sprintf("%.2f", hi_lo("a_nb4")))
check("E G: season curve peaks inside the season (true peak week 32)",
      (22:44)[which.max(wkf)] %in% 26:40, sprintf("peak week %d", (22:44)[which.max(wkf)]))
pdL <- function(v) { X <- teL$X; X[, v] <- quantile(teL$X[, v], 0.95); a <- mean(predict(lL$model, X, type = "raw"))
  X[, v] <- 0; a - mean(predict(lL$model, X, type = "raw")) }
check("E L: more own-county and neighbour recent cases -> higher forecast",
      pdL("own1") + pdL("own4") > 0 && pdL("nb4") > 0,
      sprintf("own1 %.2f, own4 %.2f, nb4 %.2f (log scale)", pdL("own1"), pdL("own4"), pdL("nb4")))
cpH <- hhh4_components(fH, fH$fit$coefficients, tt)
peakH <- S$cal$mmwr_week[tt][which.max(rowSums(cpH$nu))]
check("E H: own-county and neighbour parts positive and near the truth (0.45, 0.25)",
      abs(mean(cpH$lam) - TRUE_LAM) < 0.15 && abs(mean(cpH$phi) - TRUE_PHI) < 0.15,
      sprintf("mean lambda %.3f, mean phi %.3f", mean(cpH$lam), mean(cpH$phi)))
check("E H: endemic season curve peaks near week 32", abs(peakH - TRUE_PEAK) <= 4,
      sprintf("peak week %d", peakH))

# ------------------------------------------------------------------ F. one fold end to end
for (m in names(GAM_MODELS)) tick(paste("fold", m), run_gam_fold(P4, WIN, m, fold))
for (m in c("L", "LW")) tick(paste("fold", m), run_lgb_fold(P4, WIN, m, fold))
tick("fold H (h=1,2,4)", run_hhh4_fold(S, WIN, "H", fold))
tick("fold HW (h=4)", run_hhh4_fold(S, WIN, "HW", fold, 4L))
expect <- rbind(data.table(model = c("S", "G", "GW", "L", "LW"), h = c(0L, 4L, 4L, 4L, 4L)),
                data.table(model = "H", h = HORIZONS), data.table(model = "HW", h = 4L))
for (i in seq_len(nrow(expect))) {
  ff <- fold_files(WIN, expect$model[i], expect$h[i], "loso", HOLD)
  rows <- if (file.exists(ff[["rows"]])) read_gz(ff[["rows"]]) else NULL
  dr <- if (file.exists(ff[["draws"]])) read_gz(ff[["draws"]]) else NULL
  fit <- if (file.exists(ff[["fit"]])) fread(ff[["fit"]]) else NULL
  ok <- !file.exists(ff[["failed"]]) && !is.null(rows) && nrow(rows) == 58 * 23 && !anyNA(rows[, !"theta"]) &&
    !is.null(dr) && dim(dr)[1] == 23 && dim(dr)[2] == NSIM + 1 && !is.null(fit) &&
    (!(expect$model[i] %in% c("G", "H")) || file.exists(ff[["means"]]))
  check(sprintf("F %s h=%d: rows (1,334), statewide draws (23 x 2,000), fit file%s", expect$model[i],
                expect$h[i], if (expect$model[i] %in% c("G", "H")) ", means recipe" else ""), ok,
        if (!is.null(fit)) paste(names(fit)[names(fit) %in% c("rounds", "c2", "c9_diff", "c8_max_sim")],
                                 unlist(fit[, intersect(names(fit), c("rounds", "c2", "c9_diff", "c8_max_sim")), with = FALSE]),
                                 sep = " = ", collapse = "; ") else "")
}
check("F a rerun skips finished folds",
      identical(run_gam_fold(P4, WIN, "G", fold), "skipped") &&
        identical(run_lgb_fold(P4, WIN, "L", fold), "skipped") &&
        identical(run_hhh4_fold(S, WIN, "H", fold), "skipped"))
rm_g <- readRDS(fold_files(WIN, "G", 4L, "loso", HOLD)[["means"]])
rows_g <- read_gz(fold_files(WIN, "G", 4L, "loso", HOLD)[["rows"]])
check("F G means recipe reproduces G's means", same(exp(drop(rm_g$X %*% rm_g$beta) + rm_g$off), rows_g$mu, 1e-6))

tick("fold E, E3 (h=4)", run_ensemble_fold(S, WIN, 4L, fold, new.env()))
rd <- function(m) read_gz(fold_files(WIN, m, 4L, "loso", HOLD)[["rows"]])
fd <- function(m) fread(fold_files(WIN, m, 4L, "loso", HOLD)[["fit"]])
eG <- rd("G"); eL <- rd("L"); eH <- rd("H"); eE <- rd("E"); eE3 <- rd("E3")
check("F E: mean = (G + L) / 2, theta = sqrt(theta_G theta_L), members' draws regenerated exactly",
      same(eE$mu, (eG$mu + eL$mu) / 2, 1e-9) &&
        same(fd("E")$theta, sqrt(fd("G")$theta * fd("L")$theta), 1e-9) &&
        isTRUE(fd("E")$members_regenerated_and_checked))
check("F E3: mean = (G + L + H) / 3, theta = cube root of the product, H refit identical",
      same(eE3$mu, (eG$mu + eL$mu + eH$mu) / 3, 1e-9) &&
        same(fd("E3")$theta, (fd("G")$theta * fd("L")$theta * fd("H")$size)^(1 / 3), 1e-9) &&
        isTRUE(fd("E3")$members_regenerated_and_checked))
check("F E, E3: statewide draws 23 x 2,000; a rerun skips them",
      all(vapply(c("E", "E3"), function(m) identical(dim(read_gz(fold_files(WIN, m, 4L, "loso", HOLD)[["draws"]])),
                                                      c(23L, NSIM + 1L)), TRUE)) &&
        identical(run_ensemble_fold(S, WIN, 4L, fold, new.env()), "skipped"))

# ------------------------------------------------------------------ report
res <- rbindlist(RES)
nfail <- sum(res$result == "FAIL")
lines <- c(
  "Stage 2 mechanics test. SIMULATED CASES ONLY: the real case column was dropped on reading;",
  "cases were simulated from a known process on the real counties, populations, calendar,",
  "weather and adjacency (see the header of src/stage2_mechanics_test.R). No real fit, forecast",
  "or score was made. Fold files went to model_forecast/.cache/stage2_mechanics/ (not kept).",
  sprintf("date: %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S %Z")),
  sprintf("simulated series: %d county-weeks, total %d cases, largest %d", nrow(d), sum(d$wnv_cases), max(d$wnv_cases)),
  sprintf("result: %d checks, %d passed, %d failed", nrow(res), nrow(res) - nfail, nfail), "",
  sprintf("%-4s  %s%s", res$result, res$check, ifelse(nzchar(res$detail), paste0("  [", res$detail, "]"), "")), "",
  "elapsed seconds (simulated data; real data may differ):",
  sprintf("  %-34s %7.1f", names(timed), unlist(timed)),
  sprintf("  %-34s %7.1f", "whole test", proc.time()[["elapsed"]] - T_START),
  sprintf("R: %s; mgcv %s; lightgbm %s; surveillance %s", R.version.string, packageVersion("mgcv"),
          packageVersion("lightgbm"), packageVersion("surveillance")))
writeLines(lines, REPORT)
cat(lines, sep = "\n")
if (nfail > 0) stop(nfail, " mechanics check(s) failed: no real fit may run (see ", REPORT, ")")
