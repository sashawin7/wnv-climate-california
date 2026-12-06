# Shared data preparation for the Stage 1b timed fits (model_forecast).
# Reads the weekly table, drops 2026 case values, builds recent-case inputs (STAGE1_PROPOSAL.md
# §3.1: own1, own4, nb4, std) and weather lag matrices for a horizon h. No scores anywhere.
suppressPackageStartupMessages(library(data.table))

mf_paths <- function() {
  args <- commandArgs(trailingOnly = FALSE)
  mf <- normalizePath(file.path(dirname(sub("^--file=", "", args[grep("^--file=", args)])), ".."))
  .libPaths(c(file.path(mf, ".rlib"), .libPaths()))
  list(MF = mf, ROOT = dirname(mf), OUT = file.path(mf, "outputs", "stage1b"))
}

load_weekly <- function(ROOT) {
  d <- fread(file.path(ROOT, "data", "processed", "ca_wnv_weather_weekly.csv"),
             select = c("county", "mmwr_year", "mmwr_week", "week_start", "tavg", "sph",
                        "prcp_total", "population", "wnv_cases"))
  d <- d[mmwr_year <= 2025]                                  # 2026 never read past this line
  setorder(d, county, week_start)
  d[, t := seq_len(.N), by = county]
  d
}

adjacency_matrix <- function(MF, counties) {
  adj <- fread(file.path(MF, "outputs", "stage1b", "adjacency.csv"))   # 100 m rule (D5)
  A <- matrix(0, length(counties), length(counties), dimnames = list(counties, counties))
  A[cbind(adj$county, adj$neighbour)] <- 1
  A
}

add_recent_cases <- function(d, A, h, win = 4L) {
  d[, own4 := frollsum(wnv_cases, win, align = "right"), by = county]
  Y4 <- dcast(d, t ~ county, value.var = "own4")
  cn <- colnames(A)
  NB4 <- as.matrix(Y4[, ..cn]) %*% t(A)                      # sum of neighbours' own4
  d <- merge(d, data.table(t = rep(Y4$t, length(cn)), county = rep(cn, each = nrow(Y4)),
                           nb4 = as.vector(NB4)), by = c("t", "county"))
  setorder(d, county, t)
  d[, cum18 := cumsum(fifelse(mmwr_week >= 18, wnv_cases, 0L)), by = .(county, mmwr_year)]
  d[, `:=`(own1_h = shift(wnv_cases, h), own4_h = shift(own4, h), nb4_h = shift(nb4, h)),
    by = county]
  d[, std_h := shift(cum18, h), by = .(county, mmwr_year)]  # same season only, weeks 18..t-h
  d
}

weather_lags <- function(d, h, maxlag = 16L) {
  d[, sph_g := sph * 1000][, lprcp := log1p(prcp_total)]
  lagm <- function(v) sapply(h:maxlag, function(k) d[, shift(get(v), k), by = county]$V1)
  list(T = lagm("tavg"), H = lagm("sph_g"), P = lagm("lprcp"))
}
