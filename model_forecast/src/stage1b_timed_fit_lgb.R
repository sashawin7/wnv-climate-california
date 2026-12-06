# Stage 1b timed test fit, LightGBM family. TIME AND CONVERGENCE ONLY.
# Runs the full L+W training procedure at h = 1 (the slowest L: 4 recent-case inputs + 48
# weather lag columns) once on training seasons 2007-2025, weeks 22-44: 5-fold inner CV over
# whole seasons (<= 2,000 rounds), round choice, theta by ML on out-of-fold means, final refit
# (STAGE1_PROPOSAL.md §3.4). Inner-CV quantities are used only inside the procedure and are
# discarded; nothing is predicted for any held-out season and no score is saved or printed.
# Writes: outputs/stage1b/timed_fit_lgb.txt
src <- function() { a <- commandArgs(FALSE); dirname(sub("^--file=", "", a[grep("^--file=", a)])) }
source(file.path(src(), "stage1b_common.R"))
P <- mf_paths(); dir.create(P$OUT, showWarnings = FALSE, recursive = TRUE)
suppressPackageStartupMessages(library(lightgbm))
WEATHER <- !identical(Sys.getenv("LGB_WEATHER"), "0")
H <- 1L; SEED <- 20261128L
NTHREAD <- as.integer(Sys.getenv("LGB_NTHREAD", "12"))   # second PC: thread-count trials (D8)
set.seed(SEED)

t0 <- proc.time()[["elapsed"]]
d <- load_weekly(P$ROOT)
A <- adjacency_matrix(P$MF, sort(unique(d$county)))
t_read <- proc.time()[["elapsed"]] - t0

t1 <- proc.time()[["elapsed"]]
d <- add_recent_cases(d, A, H)
W <- weather_lags(d, H)
keep <- d$mmwr_year %in% 2007:2025 & d$mmwr_week >= 22 & d$mmwr_week <= 44
tr <- d[keep]
X <- cbind(county = as.integer(factor(tr$county)) - 1L, week = tr$mmwr_week,
           own1 = log1p(tr$own1_h), own4 = log1p(tr$own4_h), nb4 = log1p(tr$nb4_h),
           std = log1p(tr$std_h))
if (WEATHER) {
  X <- cbind(X, W$T[keep, ], W$H[keep, ], W$P[keep, ])
  colnames(X)[-(1:6)] <- c(paste0("T", H:16), paste0("H", H:16), paste0("P", H:16))
}
stopifnot(!anyNA(X), !anyNA(tr$wnv_cases))
y <- tr$wnv_cases
base <- function(i) log(tr$population[i]) + log(sum(y[i]) / sum(tr$population[i]))
params <- list(objective = "poisson", learning_rate = 0.02, num_leaves = 15L,
               min_data_in_leaf = 100L, feature_fraction = 0.8, bagging_fraction = 0.8,
               bagging_freq = 1L, lambda_l2 = 1, min_data_per_group = 100L, cat_smooth = 10,
               seed = SEED, deterministic = TRUE, force_row_wise = TRUE,
               num_threads = NTHREAD, verbosity = -1L, metric = "poisson")
seasons <- sort(unique(tr$mmwr_year))
grp <- setNames(cut(seq_along(seasons), 5, labels = FALSE), seasons)[as.character(tr$mmwr_year)]
t_prep <- proc.time()[["elapsed"]] - t1

nw <- 0L
quiet <- function(expr) withCallingHandlers(expr, warning = function(w) {
  nw <<- nw + 1L; invokeRestart("muffleWarning") })
t2 <- proc.time()[["elapsed"]]
dev <- matrix(NA_real_, 2000L, 5L); oof_raw <- vector("list", 5L)
for (k in 1:5) {
  i_tr <- grp != k; i_va <- grp == k
  dtr <- lgb.Dataset(X[i_tr, ], label = y[i_tr], init_score = base(which(i_tr)),
                     categorical_feature = "county", free_raw_data = FALSE)
  dva <- lgb.Dataset.create.valid(dtr, X[i_va, ], label = y[i_va],
                                  init_score = base(which(i_va)))
  m <- quiet(lgb.train(params, dtr, nrounds = 2000L, valids = list(va = dva), record = TRUE))
  dev[, k] <- unlist(m$record_evals$va$poisson$eval) * sum(i_va)
  oof_raw[[k]] <- list(m = m, i = which(i_va))
}
best <- which.min(rowSums(dev))                              # chosen inside training seasons
mu_oof <- numeric(length(y))
for (f in oof_raw) mu_oof[f$i] <- exp(predict(f$m, X[f$i, ], num_iteration = best,
                                             type = "raw") + base(f$i))
theta <- optimize(function(th) -sum(dnbinom(y, size = th, mu = mu_oof, log = TRUE)),
                  c(0.01, 100))$minimum
t_cv <- proc.time()[["elapsed"]] - t2

t3 <- proc.time()[["elapsed"]]
dall <- lgb.Dataset(X, label = y, init_score = base(seq_along(y)), categorical_feature = "county")
fin <- quiet(lgb.train(params, dall, nrounds = best))
t_fin <- proc.time()[["elapsed"]] - t3
ok <- inherits(fin, "lgb.Booster") && fin$current_iter() == best && is.finite(theta)
rm(fin, oof_raw, mu_oof, dev, theta)                         # nothing from the fit is kept

out <- file.path(P$OUT, if (WEATHER) "timed_fit_lgb.txt" else "timed_fit_lgb_noweather.txt")
writeLines(c(
  "Stage 1b timed test fit, LightGBM family. Time and completion only: no predictions for",
  "any held-out season, no scores, no chosen round count or theta were saved or printed.",
  sprintf("date: %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S %Z")),
  if (WEATHER) "model: L+W at h = 1 (slowest L): county, week, own1, own4, nb4, std + T/H/P lags 1-16" else
    "model: L at h = 1 (no weather): county, week, own1, own4, nb4, std",
  "procedure: 5-fold inner CV by whole seasons (<= 2,000 rounds), round choice, theta ML on",
  "           out-of-fold means, final refit (STAGE1_PROPOSAL.md §3.4)",
  "training seasons: 2007-2025 (19 seasons), weeks 22-44; adjacency: 100 m rule (D5)",
  sprintf("rows: %d; inputs: %d", nrow(X), ncol(X)),
  sprintf("read CSV, elapsed seconds: %.1f", t_read),
  sprintf("build features, elapsed seconds: %.1f", t_prep),
  sprintf("inner CV (5 trainings x 2,000 rounds) + theta, elapsed seconds: %.1f", t_cv),
  sprintf("final refit, elapsed seconds: %.1f", t_fin),
  sprintf("completed with a valid booster and finite theta: %s; warnings: %d", ok, nw),
  sprintf("R: %s; lightgbm %s; threads: %d of %d", R.version.string,
          packageVersion("lightgbm"), NTHREAD, parallel::detectCores())), out)
cat(readLines(out), sep = "\n")
