# Independently recount the three focus areas using record-level locations.
audit_bronx <- function(d, data) {
  a <- d$sites
  result <- setNames(lapply(data$focus, function(z) {
    i <- match(z, data$codes)
    idx <- which(a$joined == z)
    newly_located <- a[idx[is.na(a$orig[idx])], ]
    stopifnot(all(newly_located$status == "invalid_or_missing_coordinates"))
    pts <- data.table::as.data.table(newly_located)
    clusters <- pts[, .(n = .N), by = .(latitude, longitude)]
    top <- clusters[order(-n, latitude, longitude)][1L]
    sample_ids <- sort(pts$objectid[pts$latitude == top$latitude &
                                    pts$longitude == top$longitude])[1:2]
    counts <- lapply(data$model, function(m) m$count[i])
    ranks <- lapply(data$model, function(m) m$rank[i])
    n_blank <- sum(a$manager[idx] == "Unspecified")
    n_unknown <- sum(a$manager[idx] == "Unknown")
    stopifnot(counts$original + nrow(pts) == length(idx), counts$fallback == length(idx),
              counts$fallback_dpr + n_blank + n_unknown == length(idx),
              ranks$original <= 45, ranks$fallback <= 45, ranks$dpr_only > 45,
              ranks$fallback_dpr > 45)
    list(population_2020 = data$pop[i], hvi = data$hvi[i], records = counts,
         per_10000 = lapply(counts, function(v) v * 10000 / data$pop[i]),
         rank_from_fewest = ranks, added_by_fallback = nrow(pts),
         share_added = nrow(pts) / length(idx), blank_manager = n_blank,
         unknown_manager = n_unknown,
         most_repeated_fallback_pair = list(latitude = top$latitude, longitude = top$longitude,
                                           count = top$n, example_objectids = sample_ids))
  }), data$focus)
  stopifnot(sum(vapply(result, function(x) x$blank_manager, 0)) == 1723,
            result[["10456"]]$most_repeated_fallback_pair$count == 30)
  write_result("bronx_site_audit.json", list(
    quartile_cutoffs = lapply(data$model, function(m) m$cutoff), areas = result))
}
