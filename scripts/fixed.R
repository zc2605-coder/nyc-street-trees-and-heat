# One plan per budget and rule. A coordinate change affects the DPR check only.
budgets <- c(500L,1000L,2000L)
methods_geo <- c(original="dpr_only",fallback="fallback_dpr")
export_csv <- function(name,x) write.csv(x,file.path("reports",paste0(name,".csv")),
                                        row.names=FALSE,na="",fileEncoding="UTF-8")
fixed_study <- function(d, scenarios) {
  r <- d$regions
  high <- r$hvi==5
  by_basis <- list()
  for (s in scenarios) {
    id <- paste(s$slots,s$rule,sep="_")
    by_basis[[s$basis]][[id]] <- s$by_zcta
  }
  rows <- totals <- list()
  for (n in budgets) for (rule in rules) {
    id <- paste(n,rule,sep="_")
    target <- by_basis$original[[id]]
    stopifnot(sum(target)==n,all(target<=r$original))
    for (method in names(methods_geo)) {
      parks <- r[[methods_geo[[method]]]]
      matched <- pmin(target,parks)
      gap <- target-matched
      key <- paste(id,method,sep="_")
      rows[[key]] <- data.frame(budget=n,strategy=rule,evaluation_coordinate_method=method,
        zcta=r$zcta,borough=d$borough,hvi=r$hvi,population=r$pop2020,
        planning_inventory=r$original,target=target,parks_records=parks,supported=matched,
        unmatched=gap,unused_inventory=parks-matched,unmatched_fraction=ifelse(target>0,gap/target,NA),
        reallocated=by_basis[[methods_geo[[method]]]][[id]])
      T5 <- sum(target[high])
      C5 <- sum(parks[high])
      M5 <- sum(matched[high])
      # Diagnostic only: change planning coordinates, leaving evaluation unchanged.
      alt <- pmin(by_basis$fallback[[id]],parks)
      v <- rows[[key]]$reallocated
      totals[[key]] <- data.frame(budget=n,strategy=rule,evaluation_coordinate_method=method,
        target=sum(target),parks_records=sum(parks),supported=sum(matched),coverage=sum(matched)/n,
        unmatched=sum(gap),unused_inventory=sum(parks-matched),
        hvi5_target=T5,hvi5_parks=C5,hvi5_supported=M5,hvi5_mismatch=min(T5,C5)-M5,
        hvi5_shortfall=max(T5-C5,0),hvi5_reallocated=sum(v[high]),hvi4_reallocated=sum(v[r$hvi==4]),
        total_reallocated=sum(v),unallocated=n-sum(v),
        alt_plan_hvi5_supported=sum(alt[high]),alt_plan_supported=sum(alt))
    }
  }
  detail <- do.call(rbind,unname(rows))
  summary <- do.call(rbind,unname(totals))
  audit <- rows[["1000_priority_fallback"]][high,]
  audit$population_share <- audit$population/sum(audit$population)
  audit$parks_original <- r$dpr_only[high]
  audit$parks_fallback <- audit$parks_records
  audit$gap_rank <- rank(-audit$unmatched,ties.method="min")
  export_csv("verify_418",audit)
  export_csv("fixed_targets",detail)
  export_csv("fixed_summary",summary)
  composition <- do.call(rbind,lapply(names(methods_geo),function(method) {
    group <- function(v) as.numeric(tapply(v,r$hvi,sum))
    pop <- group(r$pop2020)
    broad <- group(r[[method]])
    parks <- group(r[[methods_geo[[method]]]])
    data.frame(method=method,hvi=1:5,areas=as.integer(table(r$hvi)),population=pop,
      population_share=pop/sum(pop),broad=broad,broad_share=broad/sum(broad),parks=parks,
      parks_share=parks/sum(parks),identification=parks/broad)
  }))
  export_csv("inventory_by_hvi",composition)
  list(plans=by_basis,summary=summary,composition=composition,
       fixed=lapply(rows,function(df) as.list(df[c("target","supported","unmatched","unused_inventory")])))
}
