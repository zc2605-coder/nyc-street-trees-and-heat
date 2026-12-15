# Caps are individual records. Area codes are sorted before any ties are resolved.
rules <- c("population", "capacity", "priority")
inventories <- c("original", "fallback", "dpr_only", "fallback_dpr")
q25 <- function(x) unname(quantile(x, .25, type = 7))

apportion <- function(weight, limits, slots) {
  out <- integer(length(limits))
  left <- min(slots, sum(limits[weight > 0]))
  while (left > 0) {
    active <- which(out < limits & weight > 0)
    w <- as.double(weight[active])
    room <- limits[active] - out[active]
    # All products are integer-valued and smaller than 2^53.
    numer <- w * left
    denom <- sum(w)
    full <- numer >= room * denom
    if (any(full)) {
      out[active[full]] <- limits[active[full]]
      left <- left - sum(room[full])
      next
    }
    whole <- as.integer(floor(numer / denom))
    out[active] <- out[active] + whole
    left <- left - sum(whole)
    # Largest remainders first. Earlier row = lower area code.
    winners <- active[order(-(numer - whole * denom), active)[seq_len(left)]]
    out[winners] <- out[winners] + 1L
    left <- 0L
  }
  out
}
allocate <- function(rule, slots, hvi, pop, capacity) {
  stopifnot(rule %in% rules, all(capacity >= 0), all(pop > 0), slots >= 0)
  if (rule == "priority") {
    out <- integer(length(capacity))
    for (k in 5:1) {
      ii <- which(hvi == k)
      out[ii] <- apportion(pop[ii], capacity[ii], slots - sum(out))
    }
  } else {
    weight <- if (rule == "population") pop else capacity
    out <- apportion(weight, capacity, slots)
  }
  stopifnot(all(out >= 0 & out <= capacity), sum(out) == min(slots, sum(capacity)))
  out
}

analyze_capacity <- function(d) {
  r <- d$regions
  stopifnot(!is.unsorted(r$zcta), !anyDuplicated(r$zcta))
  fields <- c("original", "supplemental", "fallback", "unique_points", "agree",
              "dpr_only", "acs_population", "all_managers")
  grouped <- setNames(lapply(fields, function(key) {
    alt <- key == "acs_population"
    sites <- if (alt) r$original else r[[key]]
    people <- if (alt) r$pop_acs else r$pop2020
    lapply(1:5, function(level) {
      ii <- r$hvi == level
      rate <- sites[ii] / people[ii] * 10000
      list(hvi = level, n = sum(ii), sites = sum(sites[ii]), population = sum(people[ii]),
        pooled = sum(sites[ii]) / sum(people[ii]) * 10000, median = median(rate),
        q25 = q25(rate), q75 = unname(quantile(rate, .75, type = 7)))
    })
  }), fields)
  # Keep all 27 sensitivity runs as well as the 12 combinations in the map.
  scenarios <- list()
  for (basis in c("original", "fallback", "dpr_only")) {
    cap <- r[[basis]]
    for (slots in c(500L, 1000L, 2000L)) for (rule in rules) {
      v <- allocate(rule, slots, r$hvi, r$pop2020, cap)
      free <- if (rule != "capacity") allocate(rule, slots, r$hvi, r$pop2020, rep(slots, nrow(r)))
      scenarios[[length(scenarios) + 1L]] <- list(
        basis = basis, slots = slots, rule = rule,
        by_hvi = vapply(1:5, function(k) sum(v[r$hvi == k]), 0L),
        unused = slots - sum(v), reached = sum(v > 0),
        over_capacity_without_caps = if (!is.null(free)) sum(free > cap),
        slots_over_capacity_without_caps = if (!is.null(free)) sum(pmax(free - cap, 0L)),
        by_zcta = v)
    }
  }
  rate <- r$original / r$pop2020 * 10000
  results <- list(regions = r[, names(r) != "fallback_dpr"],
    grouped = grouped, county_scope = sprintf("%d eligible ZCTAs", nrow(r)),
    coordinates = d$coordinates, scenarios = scenarios, bottom_quartile_cutoff = q25(rate),
    primary_high_hvi_low_capacity = I(r$zcta[r$hvi == 5 & rate <= q25(rate)]), acs_source = d$acs_source)
  write_result("capacity_analysis.json", results)
  # This is the data object consumed directly by the browser's view controls.
  high <- r$hvi == 5
  model <- setNames(lapply(inventories, function(basis) {
    cap <- r[[basis]]
    rates <- cap / r$pop2020 * 10000
    cutoff <- q25(rates)
    sims <- setNames(lapply(rules, function(rule) {
      v <- allocate(rule, 1000L, r$hvi, r$pop2020, cap)
      list(slots = v, high = sum(v[high]))
    }), rules)
    list(count = cap, rank = as.integer(rank(rates, ties.method = "min")),
         cutoff = cutoff, total = sum(cap), high_sites = sum(cap[high]),
         pooled = vapply(1:5, function(k) {
           ii <- r$hvi == k
           10000 * sum(cap[ii]) / sum(r$pop2020[ii])
         }, 0), low = I(r$zcta[high & rates <= cutoff]), rules = sims)
  }), inventories)
  focus <- sort(intersect(as.character(model$original$low), as.character(model$fallback$low)))
  stopifnot(identical(focus, c("10453", "10456", "10462")))
  local <- match(focus, r$zcta)
  target <- model$original$rules$priority$slots
  stopifnot(identical(target, model$fallback$rules$priority$slots), all(target[local] == c(38,44,40)))
  for (key in c("dpr_only", "fallback_dpr")) {
    # A surplus in one ZCTA cannot cover a fixed target in a different ZCTA.
    model[[key]]$unmatched <- pmax(0L, target - model[[key]]$count)
  }
  summary <- list()
  for (k in inventories) for (rule in rules) {
    result <- model[[k]]$rules[[rule]]
    summary[[length(summary) + 1L]] <- list(inventory = k, rule = rule,
      total = sum(result$slots), highest_risk = result$high,
      three_bronx_areas = sum(result$slots[local]))
  }
  stopifnot(length(summary) == 12, all(vapply(summary, function(row) row$total, 0) == 1000),
    all(vapply(summary, function(row) row$three_bronx_areas, 0) ==
        c(30, 9, 122, 30, 13, 122, 35, 32, 35, 36, 55, 115)),
    sum(model$dpr_only$unmatched) == 730, sum(model$fallback_dpr$unmatched) == 582,
    all(model$fallback_dpr$unmatched[local] == c(34, 28, 0)))
  data <- list(codes = r$zcta, pop = r$pop2020, hvi = r$hvi, borough = d$borough,
               model = model, focus = focus)
  write_result("scenario_summary.json", summary)
  write_result("final_results.json", data)
  data
}
