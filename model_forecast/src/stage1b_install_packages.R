# Stage 1b: install the approved packages (STAGE1_PROPOSAL.md Q1) into model_forecast/.rlib/.
# Nothing outside model_forecast/ is changed. Run from model_forecast/.
lib <- normalizePath(".rlib", mustWork = TRUE)
.libPaths(c(lib, .libPaths()))
options(repos = c(CRAN = "https://cloud.r-project.org"))
install.packages(c("surveillance", "lightgbm"), lib = lib, type = "binary")
for (p in c("surveillance", "lightgbm")) {
  v <- tryCatch(as.character(packageVersion(p, lib.loc = lib)), error = function(e) "MISSING")
  cat(p, v, "\n")
}
cat("in .rlib:", paste(list.files(lib), collapse = ", "), "\n")
