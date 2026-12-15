# Optional collection of a new snapshot. The archived study is always kept intact.
# Call from the project directory: Rscript scripts/fetch_data.R fresh-snapshot
collect_sources <- function(destination, fetch = function(url, path) {
  curl::curl_download(url, destfile = path, quiet = TRUE, mode = "wb",
                      handle = curl::new_handle(timeout = 180, followlocation = TRUE))
}) {
  if (file.exists(destination)) stop("Choose a new output directory.")
  source_plan <- yyjsonr::read_json_file("data/manifest.json", arr_of_objs_to_df = FALSE)
  urls <- setNames(vapply(source_plan$files, function(x) x$url, ""),
                   vapply(source_plan$files, function(x) basename(x$file), ""))
  raw <- file.path(destination, "data", "raw")
  dir.create(raw, recursive = TRUE)
  records <- list()
  download <- function(name, url = urls[[name]]) {
    path <- file.path(raw, name)
    fetch(url, path)
    records[[name]] <<- list(file = paste0("data/raw/", name), url = url,
      retrieved_at_utc = format(Sys.time(), "%Y-%m-%dT%H:%M:%SZ", tz = "UTC"),
      bytes = file.size(path), sha256 = digest::digest(file = path, algo = "sha256"))
    if (endsWith(name, ".json")) yyjsonr::read_json_file(path) else invisible(NULL)
  }
  start <- download("trees_metadata.json")
  for (n in c("hvi_metadata.json", "zcta_metadata.json", "population_metadata.json",
              "zcta_county_relationship_2020.txt", "forms_user_guide.txt",
              "forestry_data_dictionary.xlsx", "acsdt5y2024-b01003.dat",
              "zcta_boundaries.json", "tree_status_counts.json")) download(n)
  hvi <- download("hvi.json")
  stopifnot(all(grepl("^[0-9]{5}$", hvi$zcta20)))
  codes <- paste(sprintf("'%s'", hvi$zcta20), collapse = ",")
  where <- utils::URLencode(paste0("zcta5 in (", codes, ")"), reserved = TRUE)
  population_url <- sub("%24where=[^&]+", paste0("%24where=",where), urls[["population_2020.json"]])
  download("population_2020.json", population_url)
  total <- as.integer(download("street_empty_count.json")$n[1])
  stopifnot(total > 0)
  for (type in c("empty", "positions")) {
    template <- urls[[sprintf("street_%s_000000.json", type)]]
    n <- 0L
    for (offset in seq.int(0L, total - 1L, by = 50000L)) {
      url <- sub("%24offset=[0-9]+", paste0("%24offset=", offset), template)
      batch <- download(sprintf("street_%s_%06d.json", type, offset), url)
      n <- n + nrow(batch)
    }
    stopifnot(n == total)
  }
  end <- download("trees_metadata_after_geometry.json")
  stopifnot(start$rowsUpdatedAt == end$rowsUpdatedAt)
  manifest <- list(study_snapshot_date = as.character(Sys.Date()), files = unname(records),
                   tree_selected_rows = total, tree_dataset_rows_updated_at = end$rowsUpdatedAt)
  writeLines(yyjsonr::write_json_str(manifest, auto_unbox = TRUE, pretty = TRUE),
             file.path(destination, "data", "manifest.json"))
  invisible(manifest)
}
if (sys.nframe() == 0L) {
  args <- commandArgs(trailingOnly = TRUE)
  if (length(args) != 1L) stop("Usage: Rscript scripts/fetch_data.R NEW_DIRECTORY")
  collect_sources(args[1])
}
