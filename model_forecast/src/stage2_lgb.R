# Stage 2 LightGBM family: L, L+W (STAGE1_PROPOSAL.md §3.4, §3.7), check C1 (round count below
# the cap) and C6 (theta out of fold vs in sample). Sourced after stage2_common.R.
# Every starting value (init_score) uses log(population) + log(cases / population-weeks) of the
# rows the booster is TRAINED on: the inner-CV validation seasons and the held-out season never
# supply their own rate.
suppressPackageStartupMessages(library(lightgbm))

LGB_MAX_ROUNDS <- 2000L
LGB_PARAMS <- list(objective = "poisson", learning_rate = 0.02, num_leaves = 15L,
                   min_data_in_leaf = 100L, feature_fraction = 0.8, bagging_fraction = 0.8,
                   bagging_freq = 1L, lambda_l2 = 1, min_data_per_group = 100L, cat_smooth = 10,
                   seed = SEED, deterministic = TRUE, force_row_wise = TRUE,
                   num_threads = LGB_THREADS, verbosity = -1L, metric = "poisson")

lgb_frame <- function(P, rows, weather) {
  f <- P$d[rows]
  X <- cbind(county = as.integer(factor(f$county, levels = P$counties)) - 1L,
             week = f$mmwr_week, own1 = log1p(f$own1_h), own4 = log1p(f$own4_h),
             nb4 = log1p(f$nb4_h), std = log1p(f$std_h))
  if (weather) {
    lg <- P$h:MAXLAG
    W <- cbind(P$W$T[rows, , drop = FALSE], P$W$H[rows, , drop = FALSE], P$W$P[rows, , drop = FALSE])
    colnames(W) <- c(paste0("T", lg), paste0("H", lg), paste0("P", lg))
    X <- cbind(X, W)
  }
  list(X = X, y = f$wnv_cases, pop = f$population, season = f$mmwr_year, week = f$mmwr_week)
}

ml_theta <- function(y, mu) {
  o <- optimize(function(lt) -sum(dnbinom(y, size = exp(lt), mu = mu, log = TRUE)), c(-7, 7))
  exp(o$minimum)
}

# Training procedure (§3.4): 5 groups of whole training seasons (in year order); for each, train
# on the other 4 and record the validation Poisson deviance for every round up to the cap;
# choose the round count with the lowest total; theta by ML on the out-of-fold means; refit on
# all training seasons with the chosen round count.
lgb_fit <- function(tr) {
  nw <- 0L
  quiet <- function(expr) withCallingHandlers(expr, warning = function(w) {
    nw <<- nw + 1L; invokeRestart("muffleWarning") })
  t0 <- proc.time()[["elapsed"]]
  init <- function(i, j) log(tr$pop[i]) + log(sum(tr$y[j]) / sum(tr$pop[j]))  # rate of rows j
  seasons <- sort(unique(tr$season))
  grp <- setNames(cut(seq_along(seasons), 5, labels = FALSE), seasons)[as.character(tr$season)]
  dev <- matrix(NA_real_, LGB_MAX_ROUNDS, 5L)
  oof <- vector("list", 5L)
  for (k in 1:5) {
    i_tr <- which(grp != k); i_va <- which(grp == k)
    dtr <- lgb.Dataset(tr$X[i_tr, , drop = FALSE], label = tr$y[i_tr], init_score = init(i_tr, i_tr),
                       categorical_feature = "county", free_raw_data = FALSE)
    dva <- lgb.Dataset.create.valid(dtr, tr$X[i_va, , drop = FALSE], label = tr$y[i_va],
                                    init_score = init(i_va, i_tr))
    m <- quiet(lgb.train(LGB_PARAMS, dtr, nrounds = LGB_MAX_ROUNDS, valids = list(va = dva),
                         record = TRUE))
    dev[, k] <- unlist(m$record_evals$va$poisson$eval) * length(i_va)
    oof[[k]] <- list(m = m, i = i_va, i_tr = i_tr)
  }
  best <- which.min(rowSums(dev))
  mu_oof <- numeric(length(tr$y))
  for (o in oof) mu_oof[o$i] <- exp(predict(o$m, tr$X[o$i, , drop = FALSE], num_iteration = best,
                                            type = "raw") + init(o$i, o$i_tr))
  theta <- ml_theta(tr$y, mu_oof)
  all <- seq_along(tr$y)
  dall <- lgb.Dataset(tr$X, label = tr$y, init_score = init(all, all), categorical_feature = "county")
  fin <- quiet(lgb.train(LGB_PARAMS, dall, nrounds = best))
  mu_in <- exp(predict(fin, tr$X, type = "raw") + init(all, all))
  list(model = fin, best = best, theta = theta, theta_in = ml_theta(tr$y, mu_in),
       rate = sum(tr$y) / sum(tr$pop), ok = best < LGB_MAX_ROUNDS && is.finite(theta),
       warnings = nw, seconds = proc.time()[["elapsed"]] - t0)
}

lgb_forecast <- function(r, te) {
  mu <- exp(predict(r$model, te$X, num_iteration = r$best, type = "raw") + log(te$pop) + log(r$rate))
  sc <- nb_scores(te$y, mu, r$theta)
  set.seed(SEED)                       # no parameter uncertainty for L (Q14): NB draws at L's means
  Ys <- matrix(rnbinom(length(mu) * NSIM, size = r$theta, mu = rep(mu, NSIM)), nrow = length(mu))
  list(scores = sc, draws = statewide_draws(te$week, Ys))
}

# One fold: model in {L, LW}; one fit per horizon.
run_lgb_fold <- function(P, win, model, fold) {
  ff <- fold_files(win, model, P$h, fold$scheme, fold$season)
  tag <- sprintf("%s %s h=%d %s %d", win, model, P$h, fold$scheme, fold$season)
  if (fold_done(ff)) { say(tag, ": already done, skipped"); return(invisible("skipped")) }
  t0 <- proc.time()[["elapsed"]]
  r_tr <- window_rows(P, win, fold$train); r_te <- window_rows(P, win, fold$season)
  stopifnot(!any(P$d$mmwr_year[r_tr] == fold$season))
  weather <- model == "LW"
  tr <- lgb_frame(P, r_tr, weather); te <- lgb_frame(P, r_te, weather)
  r <- lgb_fit(tr)
  if (!r$ok) {
    record_failure(ff, tag, sprintf("chosen rounds = %d (cap %d); theta = %s", r$best,
                                    LGB_MAX_ROUNDS, format(r$theta)))
    return(invisible("failed"))
  }
  fc <- lgb_forecast(r, te)
  write_atomic(fold_rows(P$d[r_te], fc$scores), ff[["rows"]])
  write_atomic(fc$draws, ff[["draws"]])
  write_atomic(data.table(window = win, model = model, h = P$h, scheme = fold$scheme,
                          season = fold$season, n_train = length(r_tr), n_test = length(r_te),
                          n_inputs = ncol(tr$X), rounds = r$best, converged = r$ok,
                          theta = r$theta, theta_in_sample = r$theta_in, n_warnings = r$warnings,
                          threads = LGB_THREADS, fit_seconds = round(r$seconds, 1),
                          fold_seconds = round(proc.time()[["elapsed"]] - t0, 1),
                          finished_at = format(Sys.time(), "%Y-%m-%d %H:%M:%S")), ff[["fit"]])
  say(tag, ": done in ", round(proc.time()[["elapsed"]] - t0, 1), " s; rounds = ", r$best,
      "; warnings = ", r$warnings)
  invisible("done")
}
