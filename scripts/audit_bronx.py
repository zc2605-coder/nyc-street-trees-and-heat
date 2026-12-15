"""Audit candidate locations and jurisdiction in the three Bronx ZCTAs in the study."""
import json
from collections import Counter, defaultdict

import numpy as np

from analyze_capacity import OUT, PREP, read, spatial_matches


FOCUS = ("10453", "10456", "10462")


def rate(sites, population):
    return sites * 10_000 / population


def main():
    regions = read(OUT / "capacity_analysis.json")["regions"]
    with (PREP / "space_assignments.jsonl").open() as stream:
        candidates = [
            row for line in stream
            if (row := json.loads(line))["recorded_candidate"] and row["management_in_main_scenario"]
        ]
    alternate, _ = spatial_matches(candidates)
    scopes = {name: Counter() for name in ("original", "fallback", "dpr_only", "fallback_dpr")}
    detail = {z: Counter() for z in FOCUS}
    added_points = {z: defaultdict(list) for z in FOCUS}
    for row, alt in zip(candidates, alternate, strict=True):
        original = row["zcta_spatial"]
        zcta = original or alt
        dpr = row.get("jurisdiction") == "DPR"
        scopes["original"][original] += 1
        scopes["fallback"][zcta] += 1
        scopes["dpr_only"][original] += dpr
        scopes["fallback_dpr"][zcta] += dpr
        if zcta not in detail:
            continue
        stats = detail[zcta]
        if not original:
            stats["added"] += 1
            stats["invalid_original"] += row["spatial_match"] == "invalid_or_missing_coordinates"
            coord = (row["supplemental_latitude"], row["supplemental_longitude"])
            added_points[zcta][coord].append(int(row["objectid"]))
        stats["blank"] += not bool(row.get("jurisdiction"))
        stats["unknown"] += row.get("jurisdiction") == "Unknown"

    # Reconcile all 179 areas with the citywide analysis before interpreting the three cases.
    assert all(scopes[b][r["zcta"]] == r[b] for r in regions for b in ("original", "fallback", "dpr_only"))
    area = {r["zcta"]: r for r in regions}
    rates = {b: {z: rate(counts[z], r["pop2020"]) for z, r in area.items()} for b, counts in scopes.items()}
    cutoffs = {b: float(np.quantile(list(values.values()), 0.25)) for b, values in rates.items()}
    rank = {b: {z: 1 + sum(x < values[z] for x in values.values()) for z in FOCUS} for b, values in rates.items()}
    both_low = {z for z, r in area.items() if r["hvi"] == 5 and all(rates[b][z] <= cutoffs[b] for b in ("original", "fallback"))}
    assert both_low == set(FOCUS)

    # Keep the modal coordinate and sample record IDs for local verification.
    results = {}
    for z in FOCUS:
        stats = detail[z]
        original, expanded = scopes["original"][z], scopes["fallback"][z]
        assert original + stats["added"] == expanded
        assert stats["invalid_original"] == stats["added"]
        assert expanded == scopes["fallback_dpr"][z] + stats["blank"] + stats["unknown"]
        coord, ids = min(added_points[z].items(), key=lambda item: (-len(item[1]), item[0]))
        results[z] = {
            "population_2020": area[z]["pop2020"],
            "hvi": area[z]["hvi"],
            "records": {b: values[z] for b, values in scopes.items()},
            "per_10000": {b: values[z] for b, values in rates.items()},
            "rank_from_fewest": {b: values[z] for b, values in rank.items()},
            "added_by_fallback": stats["added"],
            "share_added": stats["added"] / expanded,
            "blank_manager": stats["blank"],
            "unknown_manager": stats["unknown"],
            "most_repeated_fallback_pair": {
                "latitude": coord[0], "longitude": coord[1],
                "count": len(ids), "example_objectids": sorted(ids)[:2],
            },
        }
    assert all(rates[b][z] > cutoffs[b] for b in ("dpr_only", "fallback_dpr") for z in FOCUS)
    assert sum(r["blank_manager"] for r in results.values()) == 1723
    audit = {"quartile_cutoffs": cutoffs, "areas": results}
    (OUT / "bronx_site_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print("Verified the three Bronx areas and audited their fallback locations.")


if __name__ == "__main__":
    main()
