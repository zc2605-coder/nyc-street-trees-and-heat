# Recreate all outlines from the same full-resolution city polygons used for analysis.
map_svg <- function(boundaries, study) {
  poly <- sf::st_simplify(boundaries$geometry, preserveTopology = TRUE, dTolerance = 0.000055)
  extent <- unname(sf::st_bbox(poly))
  sx <- 880 / (extent[3] - extent[1])
  sy <- sx / cos(40.7 * pi / 180)
  height <- ceiling((extent[4] - extent[2]) * sy) + 12L
  ring_path <- function(xy) {
    coords <- sprintf("%.1f,%.1f", (xy[, 1] - extent[1]) * sx + 6,
                       (extent[4] - xy[, 2]) * sy + 6)
    paste0("M", paste(coords, collapse = " "), "Z")
  }
  polygon_path <- function(rings) paste0(vapply(rings, ring_path, ""), collapse = "")
  paths <- vapply(seq_along(poly), function(k) {
    parts <- poly[[k]]
    if (inherits(parts, "POLYGON")) parts <- list(parts)
    path <- paste0(vapply(parts, polygon_path, ""), collapse = "")
    z <- boundaries$codes[k]
    i <- match(z, study$codes)
    attrs <- if (is.na(i)) 'class="excluded"' else
      sprintf('data-i="%d" data-z="%s" class="h%d"', i - 1L, z, study$hvi[i])
    sprintf('<path %s d="%s"/>', attrs, path)
  }, "")
  paste0('<svg class="geography" viewBox="0 0 892 ', height,
         '" fill-rule="evenodd" aria-label="Map of New York City ZIP Code Tabulation Areas" role="img">',
         paste0(paths, collapse = ""), "</svg>")
}

read_text <- function(file) rawToChar(readBin(file, what = "raw", n = file.size(file)))

build_final <- function(boundaries, study) {
  out <- file.path("output", "EDAV-Trees")
  dir.create(out, recursive = TRUE, showWarnings = FALSE)
  src <- function(file) file.path("final_src", file)
  content <- list(MAP = map_svg(boundaries, study),
                  CHARTS = read_text(src("charts.js")), STYLES = read_text(src("charts.css")),
                  DATA = yyjsonr::write_json_str(study, auto_unbox = TRUE))
  for (kind in c("Report", "Slides")) {
    page <- read_text(src(paste0(tolower(kind), ".html")))
    for (key in names(content)) {
      page <- gsub(paste0("{{", key, "}}"), content[[key]], page, fixed = TRUE)
    }
    if (kind == "Slides") {
      photos <- c(PHOTO = "concrete-jungle.jpg",
                  METHOD_PHOTO = "brooklyn-heights.jpg",
                  CONCLUSION_PHOTO = "tree-planting-crew.jpg",
                  DISCLOSURE_PHOTO = "low-library.jpg")
      for (key in names(photos)) {
        photo <- base64enc::base64encode(src(photos[[key]]))
        page <- gsub(paste0("{{", key, "}}"), photo, page, fixed = TRUE)
      }
    }
    stopifnot(!grepl("[{][{](DATA|MAP|STYLES|CHARTS|PHOTO|METHOD_PHOTO|CONCLUSION_PHOTO|DISCLOSURE_PHOTO)[}][}]", page))
    target <- file.path(out, paste0("NYC-Trees-", kind, ".html"))
    writeBin(charToRaw(enc2utf8(page)), target)
  }
}
