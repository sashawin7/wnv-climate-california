# Stage 3 software check, SIMULATED DATA ONLY (DEVIATIONS.md D19, D20).
#
# Question: in mgcv 1.9.4, does bam(discrete = TRUE) represent a weather lag surface
# correctly when one lag matrix (Lm) is shared by several te(X, Lm) terms, as in the approved
# SW formula? Compared with the same model on paper where each surface gets its own,
# identical copy of the lag matrix.
#
# No project data are read and nothing here feeds any reported result. Writes
# outputs/stage3/shared_lag_check.txt.
# Usage (from model_prediction/): Rscript --vanilla src/stage3_shared_lag_check.R

suppressPackageStartupMessages(library(mgcv))
a <- commandArgs(trailingOnly = FALSE)
MP <- normalizePath(file.path(dirname(normalizePath(sub("^--file=", "", a[grep("^--file=", a)]))), ".."))
OUTF <- file.path(MP, "outputs", "stage3", "shared_lag_check.txt")
lines <- character(0)
out <- function(...) { s <- paste0(...); cat(s, "\n"); lines <<- c(lines, s) }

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

out("Shared vs separate lag matrices in bam(discrete = TRUE): simulated data only")
out("mgcv ", as.character(packageVersion("mgcv")), ", R ", R.version$major, ".", R.version$minor,
    "; ", n, " rows; true effect only in the 3rd surface (zero-heavy 'precipitation')")

# ---- 1. in-sample consistency and recovery of the true lag curve (x = 2.8 vs 0)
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
  out("")
  out(sprintf("[%s lag matrix] fit's own in-sample log mean vs discrete prediction: max |diff| %.4f; vs exact prediction: %.4f",
              nm, max(abs(drop(lpd %*% coef(f)) + nd2$logpop - f$linear.predictors[rs])),
              max(abs(drop(lpe %*% coef(f)) + nd2$logpop - f$linear.predictors[rs]))))
  out(sprintf("  lag-response of the 3rd surface at x = %.1f (log rate ratio), lags 0-16:", x))
  out("  truth:    ", paste(sprintf("%+.3f", beta(0:16) * x), collapse = " "))
  out("  discrete: ", paste(sprintf("%+.3f", cd), collapse = " "))
  out("  exact:    ", paste(sprintf("%+.3f", ce), collapse = " "))
  out(sprintf("  max |error| vs truth: discrete %.3f, exact %.3f", max(abs(cd - beta(0:16) * x)),
              max(abs(ce - beta(0:16) * x))))
}

# ---- 2. held-out skill: hold out each of seasons 17-19, log score vs S
out("")
out("Held-out mean log score per county-week (higher = better):")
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
  out(sprintf("  season %d: S %.4f; SW shared %.4f; SW separate %.4f", w$season[i],
              w$logscore.S[i], w$logscore.shared[i], w$logscore.separate[i]))
out(sprintf("  mean gain over S: SW with shared lag matrix %+.4f; SW with separate copies %+.4f",
            mean(w$logscore.shared - w$logscore.S), mean(w$logscore.separate - w$logscore.S)))
writeLines(lines, OUTF)
