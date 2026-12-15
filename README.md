# Where could NYC plant its next 1,000 street trees?

New York City aims to increase tree canopy from **23.4% of its land in 2021 to 30% by 2040**. A person waiting for a bus in July benefits from a tree that shades that particular stop. The city’s [Urban Forest Plan](https://www.nyc.gov/assets/climate/downloads/pdfs/NYC-Urban-Forest-Plan-2026.pdf#page=9) also finds that [high-need neighborhoods often have fewer straightforward planting opportunities](https://www.nyc.gov/assets/climate/downloads/pdfs/NYC-Urban-Forest-Plan-2026.pdf#page=10).

NYC Parks [planted 18,261 trees in fiscal year 2026](https://www.nyc.gov/mayors-office/news/2026/09/mayor-mamdani-announces-most-trees-planted-in-a-decade), prioritizing heat-vulnerable neighborhoods. **If planners distribute trees according to recorded vacancies, which high-risk areas might receive fewer trees?** We tested three ways to distribute 1,000 hypothetical street-tree slots. The city’s policy target measures canopy coverage. This exercise measures where slots go.

**Explore the project** · [Interactive report](output/EDAV-Trees/NYC-Trees-Report.html) · [Five slides](output/EDAV-Trees/NYC-Trees-Slides.html) · [Data sources](DATA-SOURCES.html) · [All 12 scenarios](reports/scenario_summary.json) · [Run the analysis](#reproduce-the-report-and-slides)

To use the interactive map, download the report file and open it in a browser. On GitHub, use **Download raw file** on the file page. The map and charts work offline. The images below preview the results directly on this page.

## How the planting rules change the outcome

Across 37 areas in the highest heat-risk category, the first two rules allocate similar totals. In three of those areas in the Bronx, using listed spaces instead of population reduces the allocation by **70%**, from 30 to 9.

| Allocation rule | All 37 highest-risk areas | Three Bronx areas within that group |
| --- | ---: | ---: |
| In proportion to population | 243 | 30 |
| In proportion to listed spaces | 252 | 9 |
| Highest risk first, then population within each tier | 1,000 | 122 |

These results use the original map points and include records managed by NYC Parks or with blank or unknown management. Each record can receive at most one slot. With only records explicitly naming NYC Parks, the risk-first total falls to 326 across the highest-risk areas and 35 in the three Bronx areas. A missing manager leaves eligibility uncertain.

![The three Bronx areas receive 30, 9 or 122 slots under the broader filter and 35, 32 or 35 with explicit Parks management.](previews/allocation.png)

## Where heat vulnerability and recorded vacancies overlap

The [NYC Heat Vulnerability Index](https://a816-dohbesp.nyc.gov/IndicatorPublic/data-features/hvi/) ranks areas by relative risk of heat-related death. We matched empty street-tree records to census ZIP Code Tabulation Areas (ZCTAs) and compared listed spaces per 10,000 residents across 179 areas. The darkest shade on this map marks the highest risk category. Select an area in the downloaded report to compare all three rules.

![Map of NYC heat vulnerability with Bronx area 10453 selected.](previews/map.png)

### Why the location fields matter

The supplemental coordinates are the `Latitude` and `Longitude` fields on the **same row** of [NYC Parks’ Forestry Planting Spaces](https://data.cityofnewyork.us/Environment/Forestry-Planting-Spaces/82zj-84is). We used the original `Geometry` point first. Only when it failed to identify a single area did we try the coordinate pair. We accepted a fallback only when it matched exactly one study area.

The fallback located 52,203 more existing entries, taking the total from 82,656 to 134,859. The lowest-risk group gained more per resident than the highest-risk group, reversing their pooled comparison. NYC Parks’ documentation does not establish how the additional coordinates were generated. Thirty extra records in 10456 share one point, so the second method may trade precision for coverage.

![With map points alone the highest-risk group has 99.2 listed spaces per 10,000 people versus 77.4 in the lowest-risk group. With fallback the rates are 158.5 and 168.1.](previews/locations.png)

### Which areas should planners check first?

Three Bronx areas, **10453, 10456 and 10462**, have the highest heat vulnerability rating and remain in the lowest quarter of listed spaces per resident under both location methods. Restricting records to those with explicit NYC Parks management changes the rankings. Field checks could clarify how many locations are usable.

![The three areas rank between 1 and 45 out of 179 under both mapping methods.](previews/ranks.png)

Keeping each area's risk-first target fixed gives another check. After the fallback, 115 records list NYC Parks across the three areas, close to their combined target of 122. Only 60 can match the planned locations. The remaining 55 records in 10462 cannot fill a gap in a different area. This leaves **62 slots without a local Parks-listed record**. Check managers in 10453 and repeated coordinates in 10456 before promising trees.

![Local targets of 38, 44 and 40 slots compared with 4, 16 and 95 records naming NYC Parks.](previews/gaps.png)

The analysis counts potential sites. It cannot measure cooling, costs or survival without data on species, canopy growth, exposure and maintenance. HVI combines historical social and environmental conditions, so a high score does not imply a larger cooling effect per tree.

## Source links

Open [DATA-SOURCES.html](DATA-SOURCES.html) for clickable references, field definitions and the two additional Census checks. The four primary datasets are listed below.

- [NYC Open Data · Forestry Planting Spaces](https://data.cityofnewyork.us/Environment/Forestry-Planting-Spaces/82zj-84is)
- [NYC Open Data · Heat Vulnerability Index Rankings](https://data.cityofnewyork.us/Health/Heat-Vulnerability-Index-Rankings/4mhf-duep)
- [NYC Open Data · ZIP Code Tabulation Areas](https://data.cityofnewyork.us/City-Government/ZIP-Code-Tabulation-Areas/35j5-n34v)
- [CDC PLACES · 2020 Census population in the 2025 release](https://data.cdc.gov/500-Cities-Places/PLACES-ZCTA-Data-GIS-Friendly-Format-2025-release/kee5-23sr)

We used the [2020 Census ZCTA-to-county relationships](https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.2020.html) to exclude areas that extend outside NYC and [ACS B01003](https://data.census.gov/table/ACSDT5Y2024.B01003) to test an alternative population denominator.

The archive includes the November 17, 2026 extracts. The [manifest](data/manifest.json) records the 20 inputs, including metadata, documentation, query URLs, retrieval times, byte counts and SHA-256 digests. The dated extracts allow a rerun even if a live source changes.

## Reproduce the report and slides

The full analysis runs in R. Download and extract the ZIP, then open [NYC-Trees.Rproj](NYC-Trees.Rproj) in RStudio. Run the following commands in the R console. The first installs missing packages only.

```r
source("install_packages.R")
source("run_all.R")
```

From a terminal in the project directory, the equivalent commands are `Rscript install_packages.R` and `Rscript run_all.R`. The included data support an offline run once the packages are installed. Both HTML files also work directly in a browser without installing R.

R handles input validation, spatial joins, all allocations, the two supplementary PNGs, map geometry and report generation. The HTML templates retain browser-side JavaScript and CSS for the charts, filters, CSV download and slide controls. No server is required.

Run `Rscript tests/check_results.R` to verify the allocations and check the original HTML checksums. The tested environment used R 4.6.1, GEOS 3.13.0, sf 1.1-3, data.table 1.18.6.1, yyjsonr 0.1.22, digest 0.6.39, base64enc 0.1-6 and ragg 1.5.2. The optional source refresh uses curl 8.0.0. Other rendering libraries or versions can change the bytes of figures or map paths.

Open `output/EDAV-Trees/NYC-Trees-Report.html` in a browser for the map, figures and downloadable area-level results. Open `output/EDAV-Trees/NYC-Trees-Slides.html` for the five-slide presentation. The build writes new copies under this extracted directory. Any later edits made in a browser-saved slide copy remain separate.

## Where to find the work

The generated [report and slide files](output/EDAV-Trees/) are ready to open. The [results](reports/) include the area-level estimates, checks and two additional plots. The [previews](previews/) capture the report as it appears in a browser.

| File | What it does |
| --- | --- |
| [run_all.R](run_all.R) | Runs the five processing steps in order, including validation of all 12 map scenarios. |
| [scripts/fetch_data.R](scripts/fetch_data.R) | Documents the original API queries and downloads. For a separate, current snapshot only. The standard run skips this step. |
| [scripts/audit_data.R](scripts/audit_data.R) | Checks input hashes, record IDs and counts. Joins the two tree extracts by OBJECTID and assigns map points to ZIP Code Tabulation Areas (ZCTAs). |
| [scripts/analyze_capacity.R](scripts/analyze_capacity.R) | Computes pooled rates, medians, location checks, integer allocations and fixed local target gaps. Tests 500, 1,000 and 2,000 slots and alternative population counts. |
| [scripts/audit_bronx.R](scripts/audit_bronx.R) | Checks local ranks, missing managers and shared coordinates for areas 10453, 10456 and 10462. |
| [scripts/plot_capacity.R](scripts/plot_capacity.R) | Creates two additional PNG figures for the grouped rates and the citywide simulation. |
| [scripts/build_final.R](scripts/build_final.R) | Simplifies full-resolution outlines for display and embeds the computed data into the offline report and slides. |
| [final_src/charts.js](final_src/charts.js) and [charts.css](final_src/charts.css) | Render the paired bars and rank comparisons used in the presentation and report. |
| [Report template](final_src/report.html) and [slide template](final_src/slides.html) | Contain the map controls, data download, layouts and slide navigation. Open the generated files under `output/` to see the complete figures. |

## How to interpret the outputs

- **Study area.** The analysis retains 179 of 184 areas with heat vulnerability scores. Three lack population data and two extend beyond the city boundary. Rates use 2020 population. A rating of 5 indicates the highest historical vulnerability to heat-related death. It does not estimate the temperature change from planting.
- **Locations.** Both methods keep a unique match from the original Geometry field. The fallback method tries Latitude and Longitude from the same record only if the point fails to match uniquely. The count increases from 82,656 to 134,859 under the wider manager filter.
- **Manager filters.** The wider inventory includes NYC Parks and blank or unknown managers. The narrower inventory requires a Parks designation (DPR). Both exclude records marked Do Not Plant and other known managers.
- **Allocation.** Each record has a one-slot cap. When a quota exceeds local capacity, shares are recalculated for areas with space remaining. Whole slots use largest remainders, breaking ties by ascending ZCTA code. Risk-first allocation starts with HVI 5 and weights areas by population within each tier.
- **Fixed local targets.** For each area, the unmatched count is the greater of zero and the risk-first target minus Parks-listed records. With fallback locations, targets of 38, 44 and 40 face 4, 16 and 95 documented records. The three gaps sum to 62 because one area's surplus cannot cover another area's target.

After a run, check `reports/scenario_summary.json` for 12 rows and `reports/final_results.json` for the data embedded in the visualizations. The arrays in each model follow the same order as `codes`. Keys `original` and `fallback` use the wider filter. Keys `dpr_only` and `fallback_dpr` require a Parks manager. The files `reports/data_audit.json`, `reports/capacity_analysis.json` and `reports/bronx_site_audit.json` provide intermediate checks. Additional figures are in `reports/figures/`.

To collect current public sources in a separate directory, run `Rscript scripts/fetch_data.R fresh-snapshot` from this project. The script creates a new folder and leaves the archived inputs untouched. The study checks refer to the archived snapshot. New data may change the results.

Cover photograph by Diegonzalezochoa, [Brooklyn Heights](https://commons.wikimedia.org/wiki/File:Brooklyn_Heights.jpg), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The slide crops the image for display.
