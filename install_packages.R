# Run once only if a package is missing. The optional online refresh uses curl.
packages <- c("data.table", "yyjsonr", "digest", "sf", "base64enc", "ragg", "curl")
needed <- packages[!vapply(packages, requireNamespace, logical(1), quietly = TRUE)]
if (length(needed)) install.packages(needed, repos = "https://cloud.r-project.org")
stopifnot(all(vapply(packages, requireNamespace, logical(1), quietly = TRUE)))
