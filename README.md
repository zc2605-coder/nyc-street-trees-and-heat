# Can NYC’s street-tree records support heat-priority planting?

If New York City planned to plant 1,000 street trees, how many could planners match to an NYC Parks record for an empty space in the same ZIP code area?

In our simulation, prioritizing areas most vulnerable to heat produced **230 more matches in the highest-risk areas** and **308 fewer matches citywide** than allocating trees by population. Brooklyn’s **11226** had the largest gap at every plan size we tested.

[Interactive report and map](output/EDAV-Trees/NYC-Trees-Report.html) · [Slides](output/EDAV-Trees/NYC-Trees-Slides.html) · [Data sources](#data-sources) · [Run the analysis](#reproduce-the-report-and-slides)

Download either HTML file from GitHub and open it in a browser. Both work offline. Use the arrow keys or swipe to advance the slides.

## Why location matters

A tree across town cannot shade your bus stop. New York aims for [30% tree canopy by 2040](https://www.nyc.gov/assets/climate/downloads/pdfs/NYC-Urban-Forest-Plan-2026.pdf#page=18), and [NYC Parks prioritizes neighborhoods most vulnerable to extreme heat](https://portal.311.nyc.gov/article/?kanumber=KA-01895). Can the city’s inventory support that priority where people live?

We studied **179 Census ZIP Code Tabulation Areas (ZCTAs)**. NYC Health’s [Heat Vulnerability Index (HVI)](https://a816-dohbesp.nyc.gov/IndicatorPublic/data-features/hvi/) ranks the relative risk of heat-related death. **37 areas** have the highest rating, HVI 5. For a **match**, the record must name NYC Parks as the agency responsible for the space. Each record can count only once.

## Key findings

### 1. Heat priority more than doubles matches in the highest-risk areas

The number of matches in those 37 areas rises from **188 to 418**. Across all 179 areas, the share of the 1,000 planned trees with a match falls from **72.6% to 41.8%**. Citywide totals include the highest-risk areas.

![The population, listed-space and heat-priority plans match 188, 158 and 418 trees in HVI 5 areas, respectively. Citywide, they match 726, 617 and 418.](previews/allocation.png)

Why only 418? The heat-priority plan assigns all 1,000 trees to areas that hold **683 of the 2,112 Parks records** in the study. Shifting targets among those 37 areas could match 265 more trees. Even then, 317 targets would exceed the group’s total inventory. [See the breakdown](previews/gaps.png).

### 2. Larger plans match more trees but a smaller share

When the heat-priority plan grows from 500 to 2,000 trees, local matches rise from **302 to 539**. The match rate drops from **60.4% to 27.0%**. The population plan has the highest citywide match rate at all three sizes we tested. [Compare the three plans](previews/locations.png).

### 3. Brooklyn’s 11226 has the largest gap at all three sizes

Under heat priority, 11226 has **48 targets and 4 matching records**, leaving **44 unmatched** in the 1,000-tree plan. Its shortfall is 20 in the 500-tree plan and 91 in the 2,000-tree plan. [See all 37 areas ranked by gap](previews/ranks.png).

**Start field checks in 11226.** Some of the 44 unmatched targets may reflect incomplete records. Verify who manages the listed spaces, check repeated coordinates and inspect sidewalk space and underground utilities.

## Explore the map

Open the [interactive report](output/EDAV-Trees/NYC-Trees-Report.html) and select **Explore the map**. Start with 11226, then change the allocation rule or plan size. Switch the location method to see how the available evidence changes while each area’s target stays fixed. Download the selected scenario as a CSV for all 179 areas.

![The map shows local shortfalls for the 1,000-tree heat-priority plan. The selected Brooklyn area 11226 has 48 targets, four matches and a gap of 44.](previews/map.png)

## How the comparison works

We simulated three ways to allocate the same number of trees. The rules and plan sizes are hypothetical.

| Rule | How each area gets its target |
| --- | --- |
| Population | Give each resident equal weight using 2020 Census counts. |
| Listed spaces | Give each eligible empty street-tree record equal weight, including records with unknown management. |
| Heat priority | Start with HVI 5 and divide trees by population within that group. Move to the next level only if the group runs out of listed spaces. |

**Set the targets.** We used 82,656 empty street-tree records located by their original map points. We included Parks and unknown or blank jurisdictions. We excluded other known jurisdictions and entries marked “Do Not Plant.” Each area’s target was capped at its listed spaces.

**Check the same targets against Parks records.** We held the plan fixed and counted only spaces explicitly under NYC Parks jurisdiction. Each record can match one tree in its own area. Spare records elsewhere cannot fill a local shortfall.

**Check the coordinates.** When the original map point failed to identify exactly one area, we tried the latitude and longitude fields on the **same Forestry Planting Spaces record**. A point already assigned outside the study stayed outside. With original points alone, the 1,000-tree heat-priority plan had 270 matches. Using the backup coordinates raised that count to 418.

## Limitations

- The inventory measures documented matches. A forester must still confirm that a space is vacant, permitted and suitable for planting. Multiple records can share coordinates.
- With backup coordinates, only 2,112 of 134,859 eligible records explicitly identify Parks. Missing management information can affect the rankings.
- ZIP areas approximate neighborhoods. A record in the same area may be blocks away from the intended location.
- HVI describes vulnerability to heat-related death. The analysis does not estimate temperatures, cooling, tree survival, costs or canopy gains.

## Data sources

The first three datasets come from [NYC Open Data](https://data.cityofnewyork.us/). The archived snapshot dates to **November 17, 2026**. Live inventories can change.

| Source | Use in the study |
| --- | --- |
| [NYC Parks · Forestry Planting Spaces](https://data.cityofnewyork.us/Environment/Forestry-Planting-Spaces/82zj-84is) | Empty spaces, management, map points and backup coordinates |
| [NYC Health · Heat Vulnerability Index Rankings](https://data.cityofnewyork.us/Health/Heat-Vulnerability-Index-Rankings/4mhf-duep) | Relative heat vulnerability from 1 to 5 |
| [NYC · ZIP Code Tabulation Areas](https://data.cityofnewyork.us/City-Government/ZIP-Code-Tabulation-Areas/35j5-n34v) | Census boundaries for matching points to areas |
| [CDC PLACES · 2025 ZCTA release](https://data.cdc.gov/500-Cities-Places/PLACES-ZCTA-Data-GIS-Friendly-Format-2025-release/kee5-23sr) | 2020 Census population for allocating trees by population |

Of 184 areas with an HVI rating, three lacked population matches and two crossed the city boundary. The [source guide](DATA-SOURCES.html) includes the Census boundary checks, alternative population estimates and field definitions. The [manifest](data/manifest.json) records queries, retrieval dates, file sizes and SHA-256 hashes for all 20 archived inputs.

## Reproduce the report and slides

From the project root, run the following commands with R installed.

```sh
Rscript install_packages.R
Rscript run_all.R
```

The installer downloads missing packages from CRAN. The analysis then runs offline using the included snapshot. In RStudio, open [NYC-Trees.Rproj](NYC-Trees.Rproj) and run `source("run_all.R")` after installing dependencies.

### Reading the numbers

The build creates four local CSV files in `reports/`. To verify the 418 matches, run this in R after the build.

```r
x <- read.csv("reports/verify_418.csv")
m <- pmin(x$target, x$parks_fallback)
stopifnot(nrow(x) == 37, all(m == x$supported), all(x$target - m == x$unmatched))
sum(m)  # 418
```

<details>
<summary>Output fields, allocation details and tested software</summary>

- `fixed_summary.csv` summarizes each plan size, rule and location method. Use `budget == 1000` and `evaluation_coordinate_method == "fallback"` for the main comparison. Coverage equals total local matches divided by plan size.
- `fixed_targets.csv` contains one row per area for each scenario. A blank unmatched fraction indicates no target. The `reallocated` column describes a new plan constrained by the selected Parks inventory. It is separate from the fixed targets used to calculate gaps.
- `inventory_by_hvi.csv` compares the broad and Parks-only inventories using the same coordinates within each HVI level. `verify_418.csv` isolates the 37 highest-risk areas in the main heat-priority plan.
- The allocation code applies caps before rounding, awards the remaining trees to the largest fractional remainders and breaks ties by ascending area code. For group targets T, records C and matches M, the geographic mismatch is `min(T, C) - M` and the inventory shortage is `max(T - C, 0)`.
- Tested with R 4.6.1, sf 1.1-3, yyjsonr 0.1.22, data.table 1.18.6.1, ragg 1.5.2, digest 0.6.39 and base64enc 0.1-6. Package versions are unpinned. Fonts and geospatial libraries can affect rendering.
- To collect a separate live snapshot, run `Rscript scripts/fetch_data.R fresh-snapshot` with curl installed. The published results use the archived files.

</details>

## Repository guide

| Path | Contents |
| --- | --- |
| [data/](data/) | Archived inputs and source manifest |
| [scripts/](scripts/) | R code for spatial matching, allocation, checks, figures and HTML generation |
| [final_src/](final_src/) | Report and slide templates, shared chart code, styles and presentation images |
| [reports/](reports/) | Analysis outputs and supplementary figures. [final_results.json](reports/final_results.json) supplies the interactive report. |
| [output/EDAV-Trees/](output/EDAV-Trees/) | Standalone report and seven-slide presentation |
| [previews/](previews/) | Screenshots from the interactive report |
| [Presentation notes](docs/presentation-notes.md) | Five-minute rehearsal outline and questions for discussion |

Cover photograph by Henry Do, [*Concrete Jungle*](https://refocus-awards.com/entry/concrete-jungle), reFocus Awards.

The Methodology slide uses [*Brooklyn Heights* by Diegonzalezochoa](https://commons.wikimedia.org/wiki/File:Brooklyn_Heights.jpg), licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The AI use statement includes a [Low Library photo by Mbenzdabest](https://commons.wikimedia.org/wiki/File:Columbia_University,_Low_Library,_Manhattan,_Nov_2013.jpg), released under [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
