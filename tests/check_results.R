# Check internal consistency, then optionally compare with a baseline project.
source("scripts/analyze_capacity.R", encoding = "UTF-8")
stopifnot(identical(apportion(c(1, 1, 1), c(9L,9L,9L), 2L), c(1L,1L,0L)))
stopifnot(identical(apportion(c(100,10,10), c(1L,9L,9L), 7L), c(1L,3L,3L)))
stopifnot(all(allocate("priority", 9L, c(5,4,3), c(1,2,3), c(1L,2L,3L)) == c(1,2,3)))
read_output <- function(n) yyjsonr::read_json_file(file.path("reports", n))
d <- read_output("final_results.json")
summary <- read_output("scenario_summary.json")
stopifnot(length(d$codes) == 179, sum(d$pop) == 8777317, sum(d$hvi == 5) == 37,
          nrow(summary) == 12, identical(d$focus, c("10453", "10456", "10462")))
ix <- match(d$focus, d$codes)
for (i in seq_len(nrow(summary))) {
  row <- summary[i, ]
  m <- d$model[[row$inventory]]
  v <- m$rules[[row$rule]]$slots
  stopifnot(length(v) == 179, sum(v) == 1000, all(v >= 0 & v <= m$count),
            sum(v[ix]) == row$three_bronx_areas, sum(v[d$hvi == 5]) == row$highest_risk)
}
stopifnot(sum(d$model$fallback_dpr$unmatched[ix]) == 62)
cat("All 12 allocations and the three fixed local targets passed.\n")
pages <- file.path("output", "EDAV-Trees", paste0("NYC-Trees-", c("Report", "Slides"), ".html"))
expected <- c("469e7b9e2f3b33e4e17a5d4e8e7114cb626580d95558633ea12923f3c87db411",
              "d58a08bdfd5600e1185356202b1e8bc926b0fbdac7f2d28df2df6baa7c342b79")
hash <- function(path) digest::digest(file = path, algo = "sha256")
stopifnot(all(file.exists(pages)))
if (all(vapply(pages, hash, "") == expected)) {
  cat("Both HTML files exactly match the reference checksums.\n")
} else message("HTML bytes differ. Check for edits or a change of GEOS or JSON writer version.")
args <- commandArgs(trailingOnly = TRUE)
if (length(args)) {
  # Order of fields in an object is irrelevant. Order of array elements matters.
  canonical <- function(x) {
    if (!is.list(x)) return(x)
    if (!is.null(names(x))) x <- x[order(names(x))]
    lapply(x, canonical)
  }
  read_check <- function(p) canonical(yyjsonr::read_json_file(
    p, arr_of_objs_to_df = FALSE, arr_of_arrs_to_matrix = FALSE, obj_of_arrs_to_df = FALSE))
  for (p in file.path("reports", paste0(c("data_audit","capacity_analysis","bronx_site_audit",
                                          "final_results","scenario_summary"), ".json"))) {
    result <- all.equal(read_check(p), read_check(file.path(args[1],p)), tolerance = 1e-12)
    if (!isTRUE(result)) stop(p, ": ", paste(head(result), collapse = ", "))
    cat("Matched",p,"\n")
  }
  for (p in pages) stopifnot(hash(p) == hash(file.path(args[1],p)))
}
