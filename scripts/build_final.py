"""Build the report and slides from the study snapshot."""
import base64
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from shapely import coverage_is_valid, coverage_simplify
from shapely.geometry import shape

from analyze_capacity import OUT, PREP, ROOT, TYPES, allocate, read, spatial_matches

SOURCE = ROOT / "final_src"
DEST = ROOT / "output" / "EDAV-Trees"
BOROUGHS = {"36005": "Bronx", "36047": "Brooklyn", "36061": "Manhattan",
            "36081": "Queens", "36085": "Staten Island"}


def study():
    saved = read(OUT / "capacity_analysis.json")
    rows = saved["regions"]
    population = np.array([r["pop2020"] for r in rows])
    levels = np.array([r["hvi"] for r in rows])
    codes = [r["zcta"] for r in rows]
    jurisdictions = {r["zcta"]: ", ".join(BOROUGHS[b] for b in r["counties"])
                     for r in read(PREP / "zcta_capacity_inputs.json") if r["zcta"] in codes}
    with (PREP / "space_assignments.jsonl").open() as stream:
        candidates = [r for line in stream if (r := json.loads(line))["recorded_candidate"]
                      and r["management_in_main_scenario"]]
    alternative, check = spatial_matches(candidates)
    assert dict(check) == saved["coordinates"]
    confirmed = Counter()
    frequency = defaultdict(Counter)
    for r, fallback in zip(candidates, alternative, strict=True):
        original = r["zcta_spatial"]
        code = original or fallback
        if r.get("jurisdiction") == "DPR":
            confirmed[code] += 1
        if fallback and not original:
            frequency[code][(r["supplemental_latitude"], r["supplemental_longitude"])] += 1
    modes = ["original", "fallback", "dpr_only", "fallback_dpr"]
    for r in rows:
        r["fallback_dpr"] = confirmed[r["zcta"]]
    model = {}
    for mode in modes:
        count = np.array([r[mode] for r in rows])
        rates = count / population * 10000
        rank = [1 + int((rates < n).sum()) for n in rates]
        cutoff = float(np.quantile(rates, .25))
        pooled = [float(10000 * count[levels == h].sum() / population[levels == h].sum())
                  for h in range(1, 6)]
        simulation = {}
        for rule in TYPES:
            result = allocate(rule, 1000, levels, population, count)
            assert result.sum() == 1000
            known = [s for s in saved["scenarios"] if s["slots"] == 1000
                     and s["basis"] == mode and s["rule"] == rule]
            if known:
                assert known[0]["by_zcta"] == result.tolist()
            simulation[rule] = dict(slots=result.tolist(), high=int(result[levels == 5].sum()))
        model[mode] = dict(count=count.tolist(), rank=rank, cutoff=cutoff, total=int(count.sum()),
                           high_sites=int(count[levels == 5].sum()), pooled=pooled,
                           low=[code for i, code in enumerate(codes) if levels[i] == 5 and rates[i] <= cutoff],
                           rules=simulation)
    focus = sorted(set(model["original"]["low"]) & set(model["fallback"]["low"]))
    assert focus == ["10453", "10456", "10462"]
    assert frequency["10456"].most_common(1)[0][1] == 30
    assert sum(r["fallback"] for r in rows if r["zcta"] in focus) == 1838
    assert sum(confirmed[z] for z in focus) == 115
    assert sum(population) == 8777317 and len(rows) == 179 and (levels == 5).sum() == 37
    for m,expected in zip(model.values(),[[30,9,122],[30,13,122],[35,32,35],[36,55,115]],strict=True):
        sums = [sum(m["rules"][rule]["slots"][codes.index(z)] for z in focus) for rule in TYPES]
        assert sums == expected
        assert all(sum(r["slots"]) == 1000 and all(0 <= a <= b for a,b in zip(r["slots"],m["count"],strict=True)) for r in m["rules"].values())
    assert [m["rules"]["priority"]["high"] for m in model.values()] == [1000,1000,326,683]
    assert sum(population[codes.index(z)] for z in focus) == 260018
    # Freeze the broad risk-first targets. Do not let another area's surplus
    # cancel a local shortfall. This is separate from re-running allocation.
    target = np.array(model["original"]["rules"]["priority"]["slots"])
    assert target.tolist() == model["fallback"]["rules"]["priority"]["slots"]
    f = [codes.index(z) for z in focus]
    assert target[f].tolist() == [38,44,40]
    for key, local, total, n in [("dpr_only", [34,36,17],730,33),
                                 ("fallback_dpr",[34,28,0],582,31)]:
        uncovered = np.maximum(0, target - np.array(model[key]["count"]))
        assert uncovered[f].tolist() == local and uncovered.sum() == total
        assert int((uncovered > 0).sum()) == n
        model[key]["unmatched"] = uncovered.tolist()
    print([(mode, m["total"],m["high_sites"],round(m["cutoff"],3),
            [m["rules"][rule]["high"] for rule in TYPES]) for mode,m in model.items()])
    data = dict(codes=codes, pop=population.tolist(), hvi=levels.tolist(),
                borough=[jurisdictions[z] for z in codes], model=model, focus=focus)
    return data


def map_paths(data):
    # All joins use the full boundaries upstream. Simplify only the drawing for browser display.
    boundaries = read(ROOT / "data/raw/zcta_boundaries.json")
    geometry = [shape(r["the_geom"]) for r in boundaries]
    if coverage_is_valid(geometry):
        geometry = coverage_simplify(geometry, .00018)
    else:
        geometry = [g.simplify(.000055) for g in geometry]
    bounds = np.array([g.bounds for g in geometry])
    xmin, ymin = bounds[:, :2].min(axis=0)
    xmax, ymax = bounds[:, 2:].max(axis=0)
    sx = 880 / (xmax - xmin)
    sy = sx / math.cos(math.radians(40.7))
    height = int(math.ceil((ymax-ymin)*sy)) + 12
    paths = []
    for entry, multi in zip(boundaries, geometry, strict=True):
        code = entry["zcta5"]
        d = []
        for poly in multi.geoms if multi.geom_type == "MultiPolygon" else [multi]:
            for ring in [poly.exterior, *poly.interiors]:
                points = [f"{(x-xmin)*sx+6:.1f},{(ymax-y)*sy+6:.1f}" for x,y in ring.coords]
                d.append("M"+" ".join(points)+"Z")
        if code in data["codes"]:
            i = data["codes"].index(code)
            attr = f'data-i="{i}" data-z="{code}" class="h{data["hvi"][i]}"'
        else:
            attr = 'class="excluded"'
        paths.append(f'<path {attr} d="{"".join(d)}"/>')
    return f'<svg class="geography" viewBox="0 0 892 {height}" fill-rule="evenodd" aria-label="Map of New York City ZIP Code Tabulation Areas" role="img">'+"".join(paths)+"</svg>"


def build():
    data = study()
    (OUT / "final_results.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    geo = map_paths(data)
    photo = base64.b64encode((SOURCE/"brooklyn-heights.jpg").read_bytes()).decode()
    DEST.mkdir(parents=True, exist_ok=True)
    for name in ["Report", "Slides"]:
        template = (SOURCE / (name.lower()+".html")).read_text()
        values = {"MAP":geo,
                  "PHOTO":photo,"CHARTS":(SOURCE/"charts.js").read_text(),
                  "STYLES":(SOURCE/"charts.css").read_text(),
                  "DATA":json.dumps(data,separators=(",",":"))}
        for key,val in values.items():
            template = template.replace("{{"+key+"}}",val)
        assert "{{DATA}}" not in template and "{{MAP}}" not in template
        target = DEST / f"NYC-Trees-{name}.html"
        pending = target.with_suffix(".tmp")
        pending.write_text(template)
        pending.replace(target)



if __name__ == "__main__":
    build()
