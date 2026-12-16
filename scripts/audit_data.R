# Verify the source extracts, then match the two point representations separately.
# All spatial joins use the original polygons. Display paths never enter the joins.
raw_file <- function(x) file.path("data", "raw", x)
raw_json <- function(x) yyjsonr::read_json_file(raw_file(x))
read_nested <- function(file) yyjsonr::read_json_file(file, arr_of_objs_to_df = FALSE,
                                                      arr_of_arrs_to_matrix = FALSE,
                                                      obj_of_arrs_to_df = FALSE)
write_result <- function(name, x) {
  txt <- yyjsonr::write_json_str(x, pretty = TRUE, auto_unbox = TRUE)
  writeLines(txt, file.path("reports", name), useBytes = TRUE)
}
tally <- function(x) as.list(table(x))
borough_names <- c("36005" = "Bronx", "36047" = "Brooklyn", "36061" = "Manhattan",
                   "36081" = "Queens", "36085" = "Staten Island")
read_polygons <- function() {
  features <- read_nested(raw_file("zcta_boundaries.json"))
  ids <- vapply(features, function(row) row$zcta5, "")
  stopifnot(!anyDuplicated(ids))
  geom <- lapply(features, function(row) {
    stopifnot(row$the_geom$type == "MultiPolygon")
    parts <- lapply(row$the_geom$coordinates, function(poly)
      lapply(poly, function(ring) do.call(rbind, ring)))
    sf::st_multipolygon(parts)
  })
  # Use planar GEOS on identical longitude/latitude coordinates for both layers.
  bounds <- sf::st_sfc(geom)
  repair <- which(!sf::st_is_valid(bounds))
  if (length(repair)) bounds[repair] <- sf::st_make_valid(bounds[repair])
  stopifnot(all(sf::st_is_valid(bounds)), !any(sf::st_is_empty(bounds)))
  list(codes = ids, geometry = bounds, repaired = ids[repair])
}

in_nyc_box <- function(x, y) is.finite(x) & is.finite(y) &
  x >= -74.3 & x <= -73.65 & y >= 40.45 & y <= 40.95

locate <- function(x, y, boundaries) {
  valid <- in_nyc_box(x, y)
  points <- sf::st_as_sf(data.frame(x = x[valid], y = y[valid]), coords = c("x", "y"))
  hits <- sf::st_intersects(points, boundaries$geometry)
  n <- lengths(hits)
  one <- n == 1L
  z <- rep(NA_character_, length(x))
  z[which(valid)[one]] <- boundaries$codes[unlist(hits[one], use.names = FALSE)]
  state <- rep("invalid_or_missing_coordinates", length(x))
  state[valid] <- ifelse(n == 0, "outside_boundaries",
                         ifelse(one, "unique_boundary", "ambiguous_boundary"))
  list(code = z, state = state)
}

prepare_study <- function() {
  manifest <- read_nested("data/manifest.json")
  paths <- vapply(manifest$files, function(x) x$file, "")
  stopifnot(length(paths)==20L, !anyDuplicated(paths),
            setequal(paths,list.files("data/raw",full.names=TRUE)))
  for (entry in manifest$files) {
    if (!file.exists(entry$file) || file.size(entry$file) != entry$bytes ||
        digest::digest(file = entry$file, algo = "sha256") != entry$sha256)
      stop("Missing or altered input: ", entry$file)
  }
  b <- read_polygons()
  h <- raw_json("hvi.json")
  p <- raw_json("population_2020.json")
  stopifnot(!anyDuplicated(h$zcta20), !anyDuplicated(p$zcta5), all(h$hvi %in% 1:5))
  ids <- sort(h$zcta20)
  pop <- as.integer(p$totalpopulation[match(ids, p$zcta5)])
  risk <- as.integer(h$hvi[match(ids, h$zcta20)])
  # Census county overlap prevents dividing city-only records by cross-city population.
  rel <- data.table::fread(raw_file("zcta_county_relationship_2020.txt"), sep = "|",
             select = c("GEOID_ZCTA5_20", "GEOID_COUNTY_20", "AREALAND_PART"),
             colClasses = "character", data.table = FALSE)
  land <- as.numeric(rel$AREALAND_PART)
  rel <- rel[which(rel$GEOID_ZCTA5_20 %in% ids & land > 0), ]
  pieces <- split(seq_len(nrow(rel)), rel$GEOID_ZCTA5_20)
  stopifnot(all(ids %in% names(pieces)))
  counties <- lapply(ids, function(id) sort(unique(rel$GEOID_COUNTY_20[pieces[[id]]])))
  outside <- vapply(ids, function(id) {
    a <- rel[pieces[[id]], ]
    size <- as.numeric(a$AREALAND_PART)
    sum(size[!a$GEOID_COUNTY_20 %in% names(borough_names)]) / sum(size)
  }, 0, USE.NAMES = FALSE)
  reasons <- lapply(seq_along(ids), function(i) {
    c(if (is.na(pop[i])) "missing_population" else if (pop[i] <= 0) "nonpositive_population",
      if (outside[i] > 0) "cross_city_boundary", if (!ids[i] %in% b$codes) "missing_boundary")
  })
  keep <- lengths(reasons) == 0
  # Join locations and attributes by record identity, not by their order in API pages.
  chunks <- function(kind) {
    files <- sort(list.files(raw_file(""), paste0("^street_", kind, "_[0-9]+[.]json$")))
    as.data.frame(data.table::rbindlist(lapply(files, raw_json), use.names = TRUE, fill = TRUE))
  }
  t <- chunks("empty")
  pts <- chunks("positions")
  status <- raw_json("tree_status_counts.json")
  total <- sum(as.numeric(status$n[which(status$pssite == "Street" &
                          status$psstatus %in% c("Empty", "Empty - DNP"))]))
  stopifnot(nrow(t) == manifest$tree_selected_rows, nrow(t) == total,
            !anyDuplicated(t$objectid), !anyDuplicated(pts$objectid),
            setequal(t$objectid, pts$objectid), all(t$pssite == "Street"),
            !anyDuplicated(na.omit(t$globalid)))
  pts <- pts[match(t$objectid, pts$objectid), ]
  # Geometry contains WKT points. Nonpoints are treated as missing.
  xy <- matrix(NA_real_, nrow(t), 2L)
  ok <- which(grepl("^POINT *[(]", pts$geometry))
  xy[ok, ] <- sf::st_coordinates(sf::st_as_sfc(pts$geometry[ok]))[, 1:2]
  lon <- xy[, 1]
  lat <- xy[, 2]
  other_lon <- as.numeric(t$longitude)
  other_lat <- as.numeric(t$latitude)
  original <- locate(lon, lat, b)
  extra <- locate(other_lon, other_lat, b)
  z <- original$code
  state <- original$state
  state[!is.na(z) & !z %in% ids] <- "boundary_without_hvi"
  # A match outside the study is retained and later excluded, never reassigned.
  fallback <- ifelse(is.na(z), extra$code, z)
  manager <- t$jurisdiction
  manager[is.na(manager) | manager == ""] <- "Unspecified"
  vacant <- t$psstatus == "Empty"
  main <- vacant & manager %in% c("DPR", "Unspecified", "Unknown")
  parks <- vacant & manager == "DPR"
  count <- function(keys, valid) tabulate(match(keys[valid], ids), nbins = length(ids))
  any_mgr <- count(z, vacant)
  broad <- count(z, main)
  confirmed <- count(z, parks)
  blocked <- count(z, !vacant)
  missing_mgr <- count(z, main & !parks)
  excluded <- lapply(which(!keep), function(i) list(
    zcta = ids[i], hvi = risk[i], population_2020 = pop[i], counties = I(counties[[i]]),
    outside_nyc_land_fraction = outside[i], has_boundary = ids[i] %in% b$codes,
    candidate_empty_all_jurisdictions = any_mgr[i], candidate_empty_dpr_or_unspecified = broad[i],
    candidate_empty_confirmed_dpr = confirmed[i], candidate_empty_unspecified_jurisdiction = missing_mgr[i],
    empty_dnp = blocked[i], exclude_from_population_analysis = I(reasons[[i]])))
  examples <- lapply(split(which(state != "unique_boundary"), state[state != "unique_boundary"]),
    function(ii) lapply(head(ii, 10), function(i) list(objectid = t$objectid[i],
      zctas = I(z[i][!is.na(z[i])]), latitude = lat[i], longitude = lon[i])))
  loc_xy <- t(vapply(pts$location, function(v)
    if (length(v$coordinates) == 2) v$coordinates else c(NA_real_, NA_real_), numeric(2)))
  paired <- which(!is.na(z) & !is.na(t$zipcode) & nzchar(t$zipcode))
  zips <- sub("[.]0+$", "", t$zipcode[paired])
  coord_key <- paste(sprintf("%.17g", lon), sprintf("%.17g", lat))
  freq <- table(coord_key[in_nyc_box(lon, lat)])
  good_dims <- as.numeric(t$width) > 0 & as.numeric(t$length) > 0
  dims <- ifelse(!is.na(good_dims) & good_dims, "positive_width_and_length",
                 "missing_nonpositive_or_nonnumeric")
  date_of <- function(f) format(as.POSIXct(as.numeric(raw_json(f)$rowsUpdatedAt),
                              origin = "1970-01-01", tz = "UTC"), "%Y-%m-%d", tz = "UTC")
  audit <- list(snapshot_date = manifest$study_snapshot_date,
    source_counts = list(hvi_regions = nrow(h), boundary_regions = length(b$codes),
                         population_matches = nrow(p), street_records = nrow(t)),
    status_counts = tally(t$psstatus), jurisdiction_counts = tally(manager),
    spatial_match_counts = tally(state), unique_objectids = nrow(t),
    missing_globalid = sum(is.na(t$globalid)), duplicate_globalids = sum(duplicated(na.omit(t$globalid))),
    shared_coordinate_locations = sum(freq > 1),
    original_vs_supplemental_coordinate_differences =
      sum(abs(lon - other_lon) > 1e-6 | abs(lat - other_lat) > 1e-6, na.rm = TRUE),
    original_wkt_vs_location_differences =
      sum(abs(lon - loc_xy[, 1]) > 1e-7 | abs(lat - loc_xy[, 2]) > 1e-7, na.rm = TRUE),
    valid_supplemental_when_original_invalid =
      sum(!in_nyc_box(lon, lat) & in_nyc_box(other_lon, other_lat)),
    extra_records_at_shared_coordinates = sum(freq - 1),
    postal_zip_comparisons = length(paired), postal_zip_disagreements = sum(zips != z[paired]),
    dimensions = tally(dims), source_update_date = date_of("trees_metadata.json"),
    hvi_data_update_date = date_of("hvi_metadata.json"),
    record_updated_date_min = min(t$updateddate, na.rm = TRUE),
    record_updated_date_max = max(t$updateddate, na.rm = TRUE),
    missing_population_regions = I(ids[is.na(pop)]),
    nonpositive_population_regions = I(ids[which(pop <= 0)]),
    cross_city_regions = I(ids[outside > 0]), repaired_boundary_regions = I(b$repaired),
    primary_region_count = sum(keep), primary_population_2020 = sum(pop[keep]),
    primary_candidates = sum(broad[keep]), primary_confirmed_dpr_candidates = sum(confirmed[keep]),
    hvi_levels_in_primary = sort(unique(risk[keep])), exclusion_rows = excluded,
    issue_examples = examples)
  stopifnot(sum(any_mgr + blocked) == sum(state == "unique_boundary"), sum(keep) == 179,
            sum(pop[keep]) == 8777317, sum(broad[keep]) == 82656, sum(confirmed[keep]) == 1103)
  write_result("data_audit.json", audit)
  asrc <- Filter(function(x) endsWith(x$file, "acsdt5y2024-b01003.dat"), manifest$files)[[1]]
  acs <- data.table::fread(asrc$file, sep = "|", select = c("GEO_ID","B01003_E001"),
                            data.table = FALSE)
  recent <- as.integer(acs$B01003_E001[match(paste0("860Z200US", ids), acs$GEO_ID)])
  stopifnot(all(recent[keep] > 0))
  fresh <- rep(FALSE, nrow(t))
  fresh[main] <- !duplicated(coord_key[main])
  r <- data.frame(zcta = ids, hvi = risk, pop2020 = pop, pop_acs = recent,
    original = broad, supplemental = count(extra$code, main), fallback = count(fallback, main),
    unique_points = count(z, fresh), agree = count(z, main & !is.na(z) & z %in% ids &
                                                   !is.na(extra$code) & z == extra$code),
    dpr_only = confirmed, all_managers = any_mgr, fallback_dpr = count(fallback, parks))
  stopifnot(all(r$fallback>=r$original),all(r$fallback_dpr>=r$dpr_only),
    sum(r$fallback[keep])==sum(main & fallback %in% ids[keep]),
    sum(r$fallback_dpr[keep])==sum(parks & fallback %in% ids[keep]),
    identical(fallback[!is.na(z)],z[!is.na(z)]))
  a <- z[main]
  e <- extra$code[main]
  comparison <- ifelse(is.na(a), ifelse(is.na(e), "neither", "only_supplemental"),
                  ifelse(is.na(e), "only_original", ifelse(a == e, "same", "different")))
  sites <- data.frame(objectid = as.integer(t$objectid[main]), orig = a,
    joined = fallback[main], status = state[main], latitude = other_lat[main],
    longitude = other_lon[main], manager = manager[main])
  borough <- vapply(counties[keep], function(cs) paste(borough_names[cs], collapse = ", "), "")
  list(regions = r[keep, ], sites = sites, coordinates = tally(comparison),
       boundaries = b, borough = borough, acs_source = asrc)
}
