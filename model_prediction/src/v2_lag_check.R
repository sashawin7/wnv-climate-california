# Corrected run (v2), Step 1: software check on SIMULATED DATA ONLY (DEVIATIONS.md D20, D21).
#
# Part A  reruns the original check (src/stage3_shared_lag_check.R: same code, same seed), writing
#         to the v2 folder so the original output is not overwritten, and compares its lines
#         with the saved original output (outputs/stage3/shared_lag_check.txt).
# Part B  known, lag-dependent effects in ALL THREE weather variables; shared vs separate lag
#         matrices; pass rule fixed in D21 before running.
# Part C  redundant columns (D14), mgcv::concurvity(full = FALSE) and bam(discrete = FALSE)
#         (D15), for the shared and the separate fits of Part B. Diagnostic only.
#
# No project data are read and nothing here feeds any reported model result.
# Writes outputs/stage3_v2/lag_check.txt and outputs/stage3_v2/lag_check_verdict.txt.
# Usage (from model_prediction/): Rscript --vanilla src/v2_lag_check.R

suppressPackageStartupMessages(library(mgcv))
a <- commandArgs(trailingOnly = FALSE)
MP <- normalizePath(file.path(dirname(normalizePath(sub("^--file=", "", a[grep("^--file=", a)]))), ".."))
OUTD <- file.path(MP, "outputs", "stage3_v2")
dir.create(OUTD, showWarnings = FALSE, recursive = TRUE)
OUTF <- file.path(OUTD, "lag_check.txt")
VERF <- file.path(OUTD, "lag_check_verdict.txt")
ORIGF <- file.path(MP, "outputs", "stage3", "shared_lag_check.txt")
lines <- character(0); partA <- character(0)
out <- function(...) { s <- paste0(...); cat(s, "\n"); lines <<- c(lines, s) }
outA <- function(...) { s <- paste0(...); partA <<- c(partA, s); out(s) }
t_start <- Sys.time()

# =================================================================== Part A (original, unchanged)
# ---- simulated data shaped like the project data: 58 counties x 19 seasons x 23 weeks,
# three weather matrices with lags 0-16. Only the precipitation-like variable (zero-heavy,
# entered third, as in SW) has an effect, and it changes sign across lags.
set.seed(11)
nc <- 58; n <- nc * 19 * 23
g <- expand.grid(week = 22:44, year = 1:19, county = sprintf("c%02d", 1:nc))
Tm <- matrix(rnorm(n * 17, 20, 4), n, 17)
Hm <- matrix(rgamma(n * 17, 4, 0.6), n, 17)
Pm <- matrix(log1p(rexp(n * 17, 0.2) * rbinom(n * 17, 1, 0.4)), n, 17)    # 60% zeros
Lm <- matrix(0:16, n, 17, byrow = TRUE)
beta <- function(L) 0.06 * (L - 8) / 8
truth <- rowSums(beta(Lm) * Pm)
d <- list(county = factor(g$county), week = g$week, year = g$year, logpop = rep(log(1e5), n),
          Tm = Tm, Hm = Hm, Pm = Pm, Lm = Lm, LmT = Lm, LmH = Lm, LmP = Lm)
d$cases <- rnbinom(n, size = 0.5, mu = exp(-10 + log(1e5) - 0.003 * (g$week - 36)^2 + truth))

F <- list(
  S = cases ~ offset(logpop) + s(county, bs = "re") + s(week, bs = "cr", k = 10),
  shared = cases ~ offset(logpop) + s(county, bs = "re") + s(week, bs = "cr", k = 10) +
    te(Tm, Lm, bs = "cr", k = c(5, 5)) + te(Hm, Lm, bs = "cr", k = c(5, 5)) +
    te(Pm, Lm, bs = "cr", k = c(5, 5)),
  separate = cases ~ offset(logpop) + s(county, bs = "re") + s(week, bs = "cr", k = 10) +
    te(Tm, LmT, bs = "cr", k = c(5, 5)) + te(Hm, LmH, bs = "cr", k = c(5, 5)) +
    te(Pm, LmP, bs = "cr", k = c(5, 5)))
fitb <- function(form, data) bam(form, family = nb(), method = "fREML", discrete = TRUE,
                                 nthreads = 4, data = data)
sub <- function(rows) lapply(d, function(z) if (is.matrix(z)) z[rows, , drop = FALSE] else z[rows])

outA("Shared vs separate lag matrices in bam(discrete = TRUE): simulated data only")
outA("mgcv ", as.character(packageVersion("mgcv")), ", R ", R.version$major, ".", R.version$minor,
     "; ", n, " rows; true effect only in the 3rd surface (zero-heavy 'precipitation')")

x <- 2.8
for (nm in c("shared", "separate")) {
  f <- fitb(F[[nm]], d)
  labs <- vapply(f$smooth, function(s) s$label, "")
  sm <- f$smooth[[grep("te(Pm", labs, fixed = TRUE)]]
  ii <- sm$first.para:sm$last.para
  M <- matrix(0, 18, 17); for (l in 1:17) M[l + 1, l] <- x
  nd <- sub(rep(1, 18)); nd$Pm <- M
  Xd <- predict(f, newdata = nd, type = "lpmatrix")[, ii]
  dd <- list(Pm = M, L = matrix(0:16, 18, 17, byrow = TRUE)); names(dd)[2] <- sm$term[2]
  Xe <- PredictMat(sm, dd, n = 18)
  cd <- drop(sweep(Xd[-1, ], 2, Xd[1, ]) %*% coef(f)[ii])
  ce <- drop(sweep(Xe[-1, ], 2, Xe[1, ]) %*% coef(f)[ii])
  rs <- 1:3000; nd2 <- sub(rs)
  lpd <- predict(f, newdata = nd2, type = "lpmatrix")
  lpe <- predict(f, newdata = nd2, type = "lpmatrix", discrete = FALSE)
  outA("")
  outA(sprintf("[%s lag matrix] fit's own in-sample log mean vs discrete prediction: max |diff| %.4f; vs exact prediction: %.4f",
               nm, max(abs(drop(lpd %*% coef(f)) + nd2$logpop - f$linear.predictors[rs])),
               max(abs(drop(lpe %*% coef(f)) + nd2$logpop - f$linear.predictors[rs]))))
  outA(sprintf("  lag-response of the 3rd surface at x = %.1f (log rate ratio), lags 0-16:", x))
  outA("  truth:    ", paste(sprintf("%+.3f", beta(0:16) * x), collapse = " "))
  outA("  discrete: ", paste(sprintf("%+.3f", cd), collapse = " "))
  outA("  exact:    ", paste(sprintf("%+.3f", ce), collapse = " "))
  outA(sprintf("  max |error| vs truth: discrete %.3f, exact %.3f", max(abs(cd - beta(0:16) * x)),
               max(abs(ce - beta(0:16) * x))))
}
outA("")
outA("Held-out mean log score per county-week (higher = better):")
res <- NULL
for (ho in 17:19) {
  tr <- sub(which(d$year != ho)); te <- sub(which(d$year == ho))
  for (nm in names(F)) {
    f <- fitb(F[[nm]], tr)
    mu <- predict(f, newdata = te, type = "response")
    res <- rbind(res, data.frame(season = ho, model = nm,
                                 logscore = mean(dnbinom(te$cases, size = f$family$getTheta(TRUE),
                                                         mu = mu, log = TRUE))))
  }
}
w <- reshape(res, idvar = "season", timevar = "model", direction = "wide")
for (i in seq_len(nrow(w)))
  outA(sprintf("  season %d: S %.4f; SW shared %.4f; SW separate %.4f", w$season[i],
               w$logscore.S[i], w$logscore.shared[i], w$logscore.separate[i]))
outA(sprintf("  mean gain over S: SW with shared lag matrix %+.4f; SW with separate copies %+.4f",
             mean(w$logscore.shared - w$logscore.S), mean(w$logscore.separate - w$logscore.S)))

orig <- readLines(ORIGF)
nsame <- sum(partA[seq_len(min(length(partA), length(orig)))] == orig[seq_len(min(length(partA), length(orig)))])
partA_identical <- length(orig) == length(partA) && nsame == length(orig)
lines <- c(paste0("== PART A: the original check (src/stage3_shared_lag_check.R), rerun; ",
                  if (partA_identical) "IDENTICAL to" else "DIFFERENT from",
                  " the saved original output (", nsame, " of ", length(orig), " lines identical) =="),
           lines)
if (!partA_identical) {
  out("Lines that differ from outputs/stage3/shared_lag_check.txt:")
  for (i in seq_len(max(length(orig), length(partA))))
    if (!identical(orig[i], partA[i])) out("  line ", i, " original: ", orig[i], " | rerun: ", partA[i])
}

# =================================================================== Part B (all three variables)
out("")
out("== PART B: known lag-dependent effects in all three weather variables (simulated data only) ==")
set.seed(12)
Tm <- matrix(rnorm(n * 17, 20, 4), n, 17)
Hm <- matrix(rgamma(n * 17, 4, 0.6), n, 17)
Pm <- matrix(log1p(rexp(n * 17, 0.2) * rbinom(n * 17, 1, 0.4)), n, 17)
fT <- function(x, L) 0.025 * (x - 20) * exp(-((L - 6) / 3)^2)
fH <- function(x, L) -0.02 * (x - 6) * (1 - L / 16)
fP <- function(x, L) 0.06 * x * (L - 5) / 8
TRUTH <- list(Tm = fT, Hm = fH, Pm = fP)
REF <- c(Tm = 20, Hm = 6, Pm = 0); HI <- c(Tm = 24, Hm = 9, Pm = 2.8)
eta_w <- rowSums(fT(Tm, Lm)) + rowSums(fH(Hm, Lm)) + rowSums(fP(Pm, Lm))
eta_w <- eta_w - mean(eta_w)
d <- list(county = factor(g$county), week = g$week, year = g$year, logpop = rep(log(1e5), n),
          Tm = Tm, Hm = Hm, Pm = Pm, Lm = Lm, LmT = Lm, LmH = Lm, LmP = Lm)
d$cases <- rnbinom(n, size = 0.5, mu = exp(-10 + log(1e5) - 0.003 * (g$week - 36)^2 + eta_w))
out("truth (log rate ratio contribution of value x at lag L):")
out("  temperature-like  0.025 (x - 20) exp(-((L - 6)/3)^2)   reference 20, high value 24")
out("  humidity-like    -0.02 (x - 6) (1 - L/16)              reference 6,  high value 9")
out("  precip-like       0.06 x (L - 5)/8  (60% zeros)         reference 0,  high value 2.8")

curves <- function(f, v) {
  labs <- vapply(f$smooth, function(s) s$label, "")
  sm <- f$smooth[[which(vapply(f$smooth, function(s) s$term[1] == v, TRUE))]]
  ii <- sm$first.para:sm$last.para
  ref <- REF[[v]]; hi <- HI[[v]]
  vals <- as.vector(d[[v]])
  xg <- seq(quantile(vals, 0.05), quantile(vals, 0.95), length.out = 25)
  Mlag <- matrix(ref, 17, 17); diag(Mlag) <- hi
  Mcum <- matrix(xg, length(xg), 17)
  route <- function(M, how) {
    M <- rbind(rep(ref, 17), M)
    if (how == "exact") {
      dd <- list(M, matrix(0:16, nrow(M), 17, byrow = TRUE)); names(dd) <- sm$term
      X <- PredictMat(sm, dd, n = nrow(M))
    } else {
      nd <- sub(rep(1, nrow(M))); nd[[v]] <- M
      X <- predict(f, newdata = nd, type = "lpmatrix")[, ii, drop = FALSE]
    }
    drop(sweep(X[-1, , drop = FALSE], 2, X[1, ]) %*% coef(f)[ii])
  }
  tl <- TRUTH[[v]](hi, 0:16) - TRUTH[[v]](ref, 0:16)
  tc <- vapply(xg, function(x) sum(TRUTH[[v]](x, 0:16) - TRUTH[[v]](ref, 0:16)), 0)
  list(label = sm$label, xg = xg, truth_lag = tl, truth_cum = tc,
       lag = list(discrete = route(Mlag, "discrete"), exact = route(Mlag, "exact")),
       cum = list(discrete = route(Mcum, "discrete"), exact = route(Mcum, "exact")))
}

fitsB <- list(); verdict <- list()
for (nm in c("shared", "separate")) {
  f <- fitb(F[[nm]], d); fitsB[[nm]] <- f
  rs <- 1:3000; nd2 <- sub(rs)
  lpd <- drop(predict(f, newdata = nd2, type = "lpmatrix") %*% coef(f)) + nd2$logpop
  lpe <- drop(predict(f, newdata = nd2, type = "lpmatrix", discrete = FALSE) %*% coef(f)) + nd2$logpop
  cons_d <- max(abs(lpd - f$linear.predictors[rs])); cons_e <- max(abs(lpe - f$linear.predictors[rs]))
  out("")
  out(sprintf("[%s lag matrix] converged %s; fit's own in-sample log mean vs discrete prediction: max |diff| %.4f; vs exact: %.4f",
              nm, f$converged, cons_d, cons_e))
  for (v in c("Tm", "Hm", "Pm")) {
    cv <- curves(f, v)
    sl <- max(abs(cv$truth_lag)); sc <- max(abs(cv$truth_cum))
    el <- sapply(cv$lag, function(z) max(abs(z - cv$truth_lag)))
    ec <- sapply(cv$cum, function(z) max(abs(z - cv$truth_cum)))
    ok <- cons_d <= 0.01 && cons_e <= 0.01 && all(el <= 0.25 * sl) && all(ec <= 0.25 * sc)
    verdict[[paste(nm, v)]] <- ok
    out(sprintf("  %s (%s): lag-response at %.1f vs %.1f, lags 0-16:", v, cv$label, HI[[v]], REF[[v]]))
    out("    truth:    ", paste(sprintf("%+.3f", cv$truth_lag), collapse = " "))
    out("    discrete: ", paste(sprintf("%+.3f", cv$lag$discrete), collapse = " "))
    out("    exact:    ", paste(sprintf("%+.3f", cv$lag$exact), collapse = " "))
    out(sprintf("    max |error| lag-response: discrete %.3f, exact %.3f (limit 25%% of %.3f = %.3f)",
                el[["discrete"]], el[["exact"]], sl, 0.25 * sl))
    out(sprintf("    cumulative over x = %.2f..%.2f: truth %+.3f..%+.3f; max |error| discrete %.3f, exact %.3f (limit %.3f)",
                min(cv$xg), max(cv$xg), min(cv$truth_cum), max(cv$truth_cum),
                ec[["discrete"]], ec[["exact"]], 0.25 * sc))
    out(sprintf("    -> %s", if (ok) "RECOVERED (passes the D21 rule)" else "NOT recovered (fails the D21 rule)"))
  }
}

# =================================================================== Part C (diagnostics)
out("")
out("== PART C: redundant columns (D14), concurvity (D14) and discrete = FALSE (D15), Part B data ==")
for (nm in c("shared", "separate")) {
  f <- fitsB[[nm]]
  X <- model.matrix(f)
  out(sprintf("[%s lag matrix]", nm))
  for (sm in f$smooth) if (startsWith(sm$label, "te(")) {
    Xi <- X[, sm$first.para:sm$last.para, drop = FALSE]
    out(sprintf("  %s: %d columns, rank %d (redundant: %d)", sm$label, ncol(Xi),
                qr(Xi, tol = 1e-7)$rank, ncol(Xi) - qr(Xi, tol = 1e-7)$rank))
  }
  cc <- tryCatch(concurvity(f, full = FALSE), error = function(e) e)
  if (inherits(cc, "error")) {
    out("  mgcv::concurvity(full = FALSE): ERROR: ", conditionMessage(cc))
  } else {
    out("  mgcv::concurvity(full = FALSE): runs. 'estimate', s(week) row (weather explained by season):")
    est <- cc$estimate
    out("    ", paste(sprintf("%s %.3f", colnames(est)[startsWith(colnames(est), "te(")],
                          est["s(week)", startsWith(colnames(est), "te(")]), collapse = "; "))
  }
  fe <- tryCatch(bam(F[[nm]], family = nb(), method = "fREML", discrete = FALSE, nthreads = 4,
                     data = d), error = function(e) e)
  if (inherits(fe, "error")) {
    out("  bam(discrete = FALSE): ERROR: ", conditionMessage(fe))
  } else {
    out(sprintf("  bam(discrete = FALSE): runs, converged %s; max |log mean difference| vs the discrete fit %.4f",
                fe$converged, max(abs(fe$linear.predictors - f$linear.predictors))))
  }
}

# =================================================================== verdict
sep_ok <- all(unlist(verdict[paste("separate", c("Tm", "Hm", "Pm"))]))
out("")
out("== VERDICT (pass rule fixed in DEVIATIONS.md D21 before running) ==")
for (k in names(verdict)) out(sprintf("  %-14s %s", k, if (verdict[[k]]) "recovered" else "NOT recovered"))
out(sprintf("  The separate-copy fix %s on test data.", if (sep_ok) "WORKS" else "DOES NOT WORK"))
out(sprintf("  (run time %.1f min)", as.numeric(difftime(Sys.time(), t_start, units = "mins"))))
writeLines(lines, OUTF)
writeLines(if (sep_ok) "FIX WORKS" else "FIX FAILS", VERF)
