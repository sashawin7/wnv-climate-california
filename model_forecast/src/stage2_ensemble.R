# Stage 2 ensembles E (1/2 G + 1/2 L) and E3 (1/3 each of G, L, H): STAGE1_PROPOSAL.md §3.5, §5.3.
# One NB per county-week centred on the equal-weight average of the members' means; theta is the
# geometric mean of the members' dispersions from the same training fold. Nothing is fitted.
# Statewide draw k averages the members' county means in their draw k, then NB(theta_E) noise.
# Members' draw-k means are regenerated from their recipes (G: prediction matrix, coefficients,
# covariance, seed; H: refit, reproducible by D10, then the same parameter-draw paths). Each
# regeneration is checked against the member's own stored statewide draws, which must match
# exactly. Sourced after stage2_common.R, stage2_gam.R and stage2_hhh4.R.

ens_member <- function(win, model, h, fold) {
  ff <- fold_files(win, model, h, fold$scheme, fold$season)
  if (file.exists(ff[["failed"]])) return(list(failed = TRUE))
  if (!file.exists(ff[["fit"]]))
    stop(sprintf("%s %s h=%d %s %d has not been run: run the member fits before the ensembles",
                 win, model, h, fold$scheme, fold$season))
  list(failed = FALSE, ff = ff, rows = read_gz(ff[["rows"]]), fit = fread(ff[["fit"]]),
       draws = as.matrix(read_gz(ff[["draws"]])))
}

same_draws <- function(dt, stored) {
  m <- as.matrix(dt)
  identical(dim(m), dim(stored)) && all(m == stored)
}

# G's county-mean draws, exactly as gam_forecast() made them.
ens_G_draws <- function(g) {
  rec <- readRDS(g$ff[["means"]])
  set.seed(rec$seed)
  B <- rmvn(rec$nsim, rec$beta, rec$V)
  MU <- exp(rec$X %*% t(B) + rec$off)
  Ys <- matrix(rnbinom(length(MU), size = rec$theta, mu = as.vector(MU)), nrow = nrow(MU))
  if (!same_draws(statewide_draws(g$rows$week, Ys), g$draws))
    stop("G draws regenerated from the recipe do not match G's stored draws: ", g$ff[["means"]])
  MU
}

# H's parameter-draw path means at week t, from a refit (cached per window x fold x lag; D14:
# the direct h-week fits have lag h).
ens_H_draws <- function(hm, S, win, h, fold, cache) {
  rec <- readRDS(hm$ff[["means"]])
  lag <- if (is.null(rec$lag)) 1L else rec$lag
  direct <- isTRUE(rec$direct)
  key <- paste(win, fold$scheme, fold$season, lag)
  if (is.null(cache[[key]])) {
    fr <- hhh4_fit_checked(S, hhh4_subset(S, win, fold$train), NULL, lag)
    if (!fr$ok) stop("H refit for E3 failed C1, although the original fit passed: ", key)
    cache[[key]] <- fr
  }
  fr <- cache[[key]]
  if (!identical(rec$coef, fr$fit$coefficients)) stop("H refit differs from the stored fit: ", key)
  pp <- hhh4_param_paths(fr, S, hhh4_test_weeks(S, win, fold$season), h, rec$nsim, rec$seed,
                         direct = direct)
  if (!same_draws(pp$draws, hm$draws))
    stop("H draws regenerated from the refit do not match H's stored draws: ", hm$ff[["means"]])
  pp$means
}

run_ensemble_fold <- function(S, win, h, fold, cache) {
  ffs <- list(E = fold_files(win, "E", h, fold$scheme, fold$season),
              E3 = fold_files(win, "E3", h, fold$scheme, fold$season))
  todo <- names(ffs)[!vapply(ffs, fold_done, TRUE)]
  for (m in setdiff(names(ffs), todo))
    say(sprintf("%s %s h=%d %s %d: already done, skipped", win, m, h, fold$scheme, fold$season))
  if (!length(todo)) return(invisible("skipped"))
  t0 <- proc.time()[["elapsed"]]
  g <- ens_member(win, "G", h, fold); l <- ens_member(win, "L", h, fold)
  hm <- if ("E3" %in% todo) ens_member(win, "H", h, fold) else NULL
  MU_G <- if (!g$failed) ens_G_draws(g) else NULL
  for (m in todo) {
    ff <- ffs[[m]]
    tag <- sprintf("%s %s h=%d %s %d", win, m, h, fold$scheme, fold$season)
    mem <- if (m == "E") list(G = g, L = l) else list(G = g, L = l, H = hm)
    bad <- names(mem)[vapply(mem, `[[`, TRUE, "failed")]
    if (length(bad)) { record_failure(ff, tag, paste("member failed:", paste(bad, collapse = ", "))); next }
    key <- c("county", "season", "week", "observed")
    for (x in mem) stopifnot(identical(as.list(x$rows[, ..key]), as.list(g$rows[, ..key])))
    th <- c(G = g$fit$theta, L = l$fit$theta, H = if (m == "E3") hm$fit$size)
    theta_e <- exp(mean(log(th)))
    mu_e <- Reduce(`+`, lapply(mem, function(x) x$rows$mu)) / length(mem)
    sc <- nb_scores(g$rows$observed, mu_e, theta_e)
    MU <- MU_G + l$rows$mu                                     # L: no parameter uncertainty (Q14)
    if (m == "E3") MU <- MU + ens_H_draws(hm, S, win, h, fold, cache)
    MU <- MU / length(mem)
    set.seed(SEED)
    Ys <- matrix(rnbinom(length(MU), size = theta_e, mu = as.vector(MU)), nrow = nrow(MU))
    write_atomic(cbind(g$rows[, .(county, season, week, population, observed)], sc), ff[["rows"]])
    write_atomic(statewide_draws(g$rows$week, Ys), ff[["draws"]])
    write_atomic(data.table(window = win, model = m, h = h, scheme = fold$scheme,
                            season = fold$season, n_test = nrow(g$rows),
                            theta_G = th[["G"]], theta_L = th[["L"]],
                            theta_H = if (m == "E3") th[["H"]] else NA_real_, theta = theta_e,
                            members_regenerated_and_checked = TRUE,
                            fold_seconds = round(proc.time()[["elapsed"]] - t0, 1),
                            finished_at = format(Sys.time(), "%Y-%m-%d %H:%M:%S")), ff[["fit"]])
    say(tag, ": done in ", round(proc.time()[["elapsed"]] - t0, 1), " s; theta = ", signif(theta_e, 4))
  }
  invisible("done")
}
