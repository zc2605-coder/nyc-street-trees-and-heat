# Open the .Rproj and source this file, or run Rscript run_all.R from a terminal.
run_study <- function() {
  args <- grep("^--file=", commandArgs(FALSE), value = TRUE)
  if (length(args) && basename(sub("^--file=", "", args[1])) == "run_all.R") {
    previous <- setwd(dirname(normalizePath(sub("^--file=", "", args[1]))))
    on.exit(setwd(previous), add = TRUE)
  }
  packages <- c("data.table", "yyjsonr", "digest", "sf", "base64enc", "ragg")
  missing <- packages[!vapply(packages, requireNamespace, logical(1), quietly = TRUE)]
  if (length(missing)) stop("Install missing packages using install_packages.R: ", paste(missing, collapse = ", "))
  if (!file.exists("data/manifest.json")) stop("Open the project root before sourcing run_all.R.")
  for (module in c("audit_data", "analyze_capacity", "fixed", "audit_bronx", "plot_capacity", "build_final")) {
    source(file.path("scripts", paste0(module, ".R")), local = TRUE, encoding = "UTF-8")
  }
  dir.create("reports", showWarnings = FALSE)
  message("[1/5] Checking source hashes and matching street records to census areas")
  input <- prepare_study()
  message("[2/5] Comparing rates and allocating slots")
  study <- analyze_capacity(input)
  message("[3/5] Checking the three Bronx areas")
  audit_bronx(input, study)
  study$bronx <- read_nested("reports/bronx_site_audit.json")$areas
  write_result("final_results.json",study)
  message("[4/5] Drawing the two supplementary plots")
  plot_capacity(study)
  message("[5/5] Building the interactive report and slides")
  build_final(input$boundaries, study)
  message("Built all fixed plans and reallocation scenarios. Open output/EDAV-Trees/NYC-Trees-Report.html.")
  invisible(study)
}
run_study()
