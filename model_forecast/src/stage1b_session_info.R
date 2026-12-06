# Stage 1b (second PC): record the R session used for model_forecast, with the project-local
# library first, as later stages will load it. Writes outputs/environment/R_sessionInfo_pc2.txt.
# Run from anywhere: Rscript model_forecast/src/stage1b_session_info.R
src <- function() { a <- commandArgs(FALSE); dirname(sub("^--file=", "", a[grep("^--file=", a)])) }
source(file.path(src(), "stage1b_common.R"))
P <- mf_paths()
suppressPackageStartupMessages({
  library(mgcv); library(surveillance); library(lightgbm)
})
out <- file.path(P$MF, "outputs", "environment", "R_sessionInfo_pc2.txt")
writeLines(c(sprintf("library paths: %s", paste(.libPaths(), collapse = " ; ")),
             sprintf("cores (logical): %d", parallel::detectCores()),
             "", capture.output(sessionInfo())), out)
cat(readLines(out), sep = "\n")
