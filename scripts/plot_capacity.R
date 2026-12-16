# Supplementary static charts. The HTML charts use the same pooled rates and counts.
plot_capacity <- function(study) {
  dir.create("reports/figures", recursive = TRUE, showWarnings = FALSE)
  ink <- "#162e35"
  muted <- "#495f64"
  grid <- "#dce4e2"
  teal <- "#236f66"
  terracotta <- "#a94b30"
  start_plot <- function(name, title, subtitle) {
    ragg::agg_png(file.path("reports/figures", name), width = 1620, height = 1062,
                  res = 180, pointsize = 11, background = "#faf9f2")
    par(mar = c(0,0,0,0), xaxs = "i", yaxs = "i", family = "sans", col = ink)
    plot.new()
    plot.window(xlim = c(0,1620), ylim = c(1062,0))
    text(113, 83, title, adj = c(0,0.5), cex = 1.74, font = 2)
    text(113, 157, subtitle, adj = c(0,0.5), col = muted)
  }
  axes <- function(x, lab, top, caption) {
    segments(x, top, x, 754, col = grid, lwd = .9)
    segments(min(x), 754, max(x), 754, col = grid)
    text(x, 776, lab, col = muted)
    text(mean(range(x)), 814, caption)
  }
  footer <- function(a,b) {
    text(113, c(978,1006), c(a,b), adj = c(0,0.5), cex = .83, col = muted)
  }
  start_plot("registered-capacity.png", "Which areas have fewer recorded tree spaces?",
             "Candidate spaces per 10,000 residents, pooling 179 NYC statistical areas by heat vulnerability")
  first <- rev(study$model$original$pooled)
  second <- rev(study$model$fallback$pooled)
  x <- function(v) 340 + v * (1522 - 340) / 200
  y <- seq(331,699,by=92)
  axes(x(seq(0,200,40)),seq(0,200,40),276,"Recorded candidate spaces per 10,000 residents")
  text(130, 515, "Heat vulnerability level", srt = 90)
  text(329, y, c("5   Highest", "4", "3", "2", "1   Lowest"), adj = c(1,0.5), col = muted)
  segments(x(first), y, x(second), y, col = "#bac8c7", lwd = 3.2)
  points(x(first), y, pch = 16, col = teal, cex = 1.36)
  points(x(second), y, pch = 18, col = terracotta, cex = 1.7)
  text(x(first) - 23, y, sprintf("%.1f",first), adj = c(1,0.5), font = 2, col = teal)
  text(x(second) + 23, y, sprintf("%.1f",second), adj = c(0,0.5), font = 2, col = terracotta)
  points(c(145,550), c(922,922), pch = c(16,18), col = c(teal,terracotta), cex = c(.98,1.25))
  text(c(178,583), 922, c("Original tree coordinates",
       "With latitude and longitude for unmatched points"), adj = c(0,0.5), cex = .91)
  footer("Sources: NYC Parks (Oct 2026 inventory), NYC Health HVI, 2020 Census population via CDC PLACES.",
         "Includes spaces with unspecified management. Availability requires site verification.")
  dev.off()
  start_plot("allocation-rules.png", "How many fixed targets match in HVI 5?",
             "Local matches in HVI 5 under three 1,000-slot plans and two DPR mapping methods")
  x <- function(v) 429 + v * (1517 - 429) / 500
  axes(x(seq(0,500,100)), seq(0,500,100), 297, "Local matches in level 5 areas")
  y <- c(374,526,678)
  text(419, y, c("Heat priority", "Population", "Listed spaces"),
       adj = c(1,0.5), col = muted)
  for (key in c("original", "fallback")) {
    color <- if (key == "original") teal else terracotta
    pos <- y + if (key == "original") -24 else 24
    v <- with(study$summary, hvi5_supported[budget==1000 & evaluation_coordinate_method==key])
    v <- v[match(c("priority","population","capacity"), study$summary$strategy[study$summary$budget==1000 & study$summary$evaluation_coordinate_method==key])]
    rect(x(0), pos - 20, x(v), pos + 20, col = color, border = NA)
    for (i in seq_along(v)) {
      inset <- v[i] >= 470
      text(x(v[i]) + if (inset) -10 else 10, pos[i], format(v[i], big.mark = ","),
           adj = c(as.integer(inset),0.5), font = 2, cex = .91, col = if (inset) "white" else color)
    }
  }
  rect(c(111,605),913,c(159,653),931,col=c(teal,terracotta),border=NA)
  text(c(170,664),922,c("DPR original points","DPR with fallback"),
       adj = c(0,0.5), cex = .91)
  footer("The three plans use broad original coordinates. Only the local DPR check changes.",
         "Within each priority level, slots are apportioned by population. Sources are listed in the analysis report.")
  invisible(dev.off())
}
