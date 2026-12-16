# Five-minute presentation notes

[Open the slides](../output/EDAV-Trees/NYC-Trees-Slides.html) · [Explore the report](../output/EDAV-Trees/NYC-Trees-Report.html) · [Project overview](../README.md)

Aim for 4 minutes 40 seconds, leaving 20 seconds for handoffs and pauses. Every team member should speak and be ready to explain any graph.

| Time | Slide | What to explain |
| --- | --- | --- |
| 0:00–1:10 | 1 · Why location matters | A tree across town cannot shade your bus stop. NYC Parks prioritizes places where people face the greatest risk of heat-related death. Of 179 ZIP areas in the study, 37 have the highest Heat Vulnerability Index rating, HVI 5. We simulated 1,000 trees allocated by population, listed spaces or heat priority. If an area gets ten targets and has four empty spaces explicitly under Parks jurisdiction, four targets match. |
| 1:10–2:15 | 2 · The trade-off | Read the two panels separately. In the highest-risk areas, matches rise from 188 under population allocation to 418 under heat priority. Citywide, they fall from 726 to 418. The right panel already includes the left. The highest-risk areas hold 32.3% of the Parks records and receive all 1,000 heat-priority targets. |
| 2:15–3:00 | 3 · Plan size | Follow the heat-priority line. The three points represent 500, 1,000 and 2,000 trees. Matches increase from 302 to 539, but the plan quadruples. The share with a match drops from 60.4% to 27.0%. |
| 3:00–3:55 | 4 · Local gaps | The bars show the ten largest gaps among the 37 highest-risk areas. In Brooklyn’s 11226, 48 targets and four local Parks records leave 44 unmatched. This area has the largest gap at each of the three plan sizes. |
| 3:55–4:40 | 5 · Where to check first | Start field checks in 11226. Verify who manages each space, check the coordinates and inspect the sidewalk. Incomplete documentation can explain a gap. Even a matched record cannot tell us whether planting is feasible or how much cooling a tree would provide. |

## Questions to rehearse

**Why are there only 418 matches if the highest-risk areas have 683 Parks records?** We summed the smaller of each area’s target and its Parks record count. Shifting targets among those areas could match another 265. Even after that shift, the group would lack records for 317 of the 1,000 trees.

**Why does allocating by listed spaces yield fewer citywide matches than allocating by population?** The planning list includes empty spaces with unknown management. A match requires explicit Parks jurisdiction. An area can have many listed spaces and few records that meet that stricter condition.

**Where do the backup coordinates come from?** We tried latitude and longitude on the same Forestry Planting Spaces record only when its original map point failed to identify a single area. Holding the heat-priority plan fixed, the match count rose from 270 to 418. We can locate more records this way, but we cannot tell which coordinates are more accurate.

**Why these graphs?** The bars compare matches with targets, the lines show how rates change across three plan sizes, and the sorted gaps show where field checks could start. The horizontal axis shows the number of trees in each simulated plan.
