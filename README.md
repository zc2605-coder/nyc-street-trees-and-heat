# Can NYC’s street-tree records support heat-priority planting?

[NYC Parks prioritizes heat-vulnerable neighborhoods](https://portal.311.nyc.gov/article/?kanumber=KA-01895). How many planned trees can be matched to an empty street-tree record under Parks jurisdiction in the same area? We compare three ways to divide 1,000 hypothetical slots, then test smaller and larger plans.

**Explore the project** · [Interactive report](output/EDAV-Trees/NYC-Trees-Report.html) · [Five slides](output/EDAV-Trees/NYC-Trees-Slides.html) · [Data sources](DATA-SOURCES.html) · [Simulation results](#reading-the-numbers) · [Run the analysis](#reproduce-the-report-and-slides)

Download the HTML files and open them in a browser. The charts and map work offline. Use the arrow keys or swipe to change slides.

## How the planting rules change the outcome

Heat priority matches more targets in the most vulnerable areas, while fewer targets find a match citywide. We freeze each plan before checking the records. A surplus in one area cannot fill another area’s gap.

![Local matches and gaps for the three planting rules](previews/allocation.png)

## Where are the gaps?

Explore the [interactive map](output/EDAV-Trees/NYC-Trees-Report.html) to change the rule, plan size or coordinate method. The panel shows the fixed targets separately from a new allocation constrained by the selected inventory.

![Map of unmatched targets with a neighborhood selected](previews/map.png)

## Reproduce the report and slides

Keep the entire extracted folder together. From its root, use a recent R installation and run

```sh
Rscript install_packages.R
Rscript run_all.R
```

The installer uses CRAN only for missing packages. After installation, the analysis is offline. In RStudio open the project and use `source("run_all.R")`. The single entry point regenerates both HTML files, the CSV and JSON data and the supplemental plots. It needs only `data/`, `scripts/`, `final_src/` and `run_all.R`. Do not refresh live data to reproduce this snapshot.

Tested with R 4.6.1, sf 1.1-3 (GEOS 3.13.0, GDAL 3.8.5, PROJ 9.5.1), yyjsonr 0.1.22, data.table 1.18.6.1, ragg 1.5.2, digest 0.6.39 and base64enc 0.1-6. curl 8.0.0 is only used to refresh sources. Use R binaries when available. Building sf or ragg from source may require system geospatial and font libraries. The installer does not pin versions. Platform, GEOS, fonts or package changes may affect rendering bytes.

## Inputs and checks

[Data sources](DATA-SOURCES.html) provides clickable sources. The [manifest](data/manifest.json) contains queries, retrieval dates, sizes and SHA-256 hashes for all 20 archived inputs from November 17, 2026, including reference documentation. The snapshot is included. Source websites and the policy background links are unnecessary for execution. The slide cover is [Brooklyn Heights by Diegonzalezochoa](https://commons.wikimedia.org/wiki/File:Brooklyn_Heights.jpg), cropped under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

1. `scripts/audit_data.R` verifies the archive, joins Forestry Planting Spaces attributes and geometry by unique OBJECTID, and intersects full Census ZIP area polygons. A failed unique match can use the same row’s latitude and longitude. An original match outside the study remains excluded. Missing population and cross-city areas are excluded. Census 2020 population via CDC PLACES supplies weights. ACS is a secondary check only.
2. `scripts/analyze_capacity.R` allocates by population, listed space count (strategy `capacity`), or HVI tiers from 5 to 1 with population weights within tiers (`priority`). Caps bind before integer rounding. Largest remainders win with ascending area code breaking ties. Replanning can leave slots unassigned when capacity runs out.
3. `scripts/fixed.R` freezes broad original-coordinate plans. Broad means Empty street records under DPR, unknown or blank jurisdiction. Strict requires DPR. Empty - DNP and known other jurisdictions are excluded. Original and fallback strict checks use the same targets. Each record can support one target in its own area. Uncertain jurisdiction and co-located records limit interpretation. No planting success or cooling is measured.
4. `scripts/audit_bronx.R` checks the earlier Bronx examples. `scripts/plot_capacity.R` draws supplementary PNGs. `scripts/build_final.R` embeds the data, map, CSS, JavaScript and photo from `final_src/` into offline HTML. Edit sources and rerun.

## Project colors

Use the same palette in the report, slides and supplementary figures.

| Color | Role |
| --- | --- |
| Forest teal `#236F66` | Primary data and controls. Use tonal shades for sequential values. |
| Terracotta `#A94B30` | Heat-first emphasis, unmet targets and highlighted cases. Use lighter shades for lower intensities. |
| Warm ivory `#FAF9F2` | Page and chart backgrounds. |

Use gray for secondary comparisons, gridlines and areas outside the study. Use direct labels and legends to identify the quantities. Color tokens for HTML live in `final_src/charts.css`.

## Five-minute presentation

Rehearse to 4:50 and leave ten seconds for handoffs. Every team member presents.

| Time | What to explain |
| --- | --- |
| 0:00–0:50 | NYC prioritizes places vulnerable to extreme heat. The study compares three ways to assign 1,000 hypothetical tree slots. Ten targets and four local Parks records mean four slots have record support. |
| 0:50–2:05 | Read the two panels separately. Heat first covers 418 targets in the highest tier, compared with 188 by population. Across all 179 areas, the comparison is 418 versus 726. The highest tier holds about 32% of Parks-listed records and receives every heat-first target. |
| 2:05–3:00 | At 500 slots, about six in ten heat-first targets have a matching record. At 2,000, fewer than three in ten do. The count of matched records grows more slowly than the plan. |
| 3:00–4:10 | Each bar is one of 37 HVI 5 areas. Brooklyn’s 11226 has the largest fallback gap. Its 48 targets and four local records leave 44 targets to verify. |
| 4:10–4:50 | Explain what planners should verify in areas with persistent gaps. Check management, current vacancy and site conditions. The study measures record support for simulated targets. Actual planting and cooling require separate evidence. |

## Reading the numbers

Running `Rscript run_all.R` creates four local CSV files in `reports/` from the archived inputs.

`fixed_summary.csv` has one row per plan size, strategy and evaluation method. The main comparison uses 1,000 slots and fallback. Coverage is citywide supported divided by budget. HVI 5 matches are included in citywide matches. The final two columns are diagnostic runs changing the planning coordinates. Rows in `fixed_targets.csv` use those three keys plus ZCTA. A missing unmatched fraction means no local target. `reallocated` describes a new plan directly constrained by strict inventory. `inventory_by_hvi.csv` uses consistent coordinates for both sides of each DPR identification rate.

Use `verify_418.csv` to check the HVI 5 total for the 1,000-slot heat-priority plan in base R.

```r
x <- read.csv("reports/verify_418.csv")
m <- pmin(x$target, x$parks_fallback)
stopifnot(all(m == x$supported), all(x$target - m == x$unmatched))
sum(m)
```

The strategy comparison uses the fixed summary and the neighborhood rows. The decomposition uses sums of targets T, strict records C and matches M in HVI 5. Within-tier mismatch equals min(T,C) − M. Tier shortage equals max(T − C,0). Size curves vary the budget. The ranking uses the fixed heat plan. The map separates the original plan from new allocations using the selected inventory. Its export includes both sets of fields.

`reports/final_results.json` is the browser data. `scenario_summary.json` retains the original 12 capacity-aware 1,000-slot comparisons for compatibility. `capacity_analysis.json` includes the full set of allocation runs. To capture a different snapshot separately use `Rscript scripts/fetch_data.R fresh-snapshot`. The findings refer to the included archive.
