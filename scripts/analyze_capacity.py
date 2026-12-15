"""Compare risk groups and allocate slots after audit_data.py."""
from collections import Counter
import csv
import json
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
PREP = ROOT / 'data/prepared'
OUT = ROOT / 'reports'
ACS = 'https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-b01003.dat'
TYPES = ['population', 'capacity', 'priority']


def read(path):
    return json.loads(path.read_text())


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False))


def spatial_matches(rows):
    boundaries = read(ROOT / 'data/raw/zcta_boundaries.json')
    polys = [shape(r['the_geom']) for r in boundaries]
    tree = shapely.STRtree(polys)
    original = [r['zcta_spatial'] for r in rows]
    both = Counter()
    alternative = [None] * len(rows)
    x = np.array([r.get('supplemental_longitude') for r in rows], dtype=float)
    y = np.array([r.get('supplemental_latitude') for r in rows], dtype=float)
    valid = np.flatnonzero(np.isfinite(x) & np.isfinite(y))
    q, p = tree.query(shapely.points(x[valid], y[valid]), predicate='intersects')
    counts = np.bincount(q, minlength=len(valid))
    for point, polygon in zip(q, p):
        if counts[point] == 1:
            alternative[valid[point]] = boundaries[polygon]['zcta5']
    for a, b in zip(original, alternative):
        both[('same' if a == b else 'different') if a and b else 'only_original' if a else 'only_supplemental' if b else 'neither'] += 1
    return alternative, both


def apportion(weights, limits, slots):
    """Integer largest remainders, re-apportioning after any capacity binds."""
    out = np.zeros(len(limits), dtype=int)
    left = min(slots, int(limits[weights > 0].sum()))
    while left:
        active = np.flatnonzero((out < limits) & (weights > 0))
        w = weights[active]
        rem = limits[active] - out[active]
        # Use integer arithmetic for both remainder and deterministic tie order.
        numer = w * left
        denom = w.sum()
        binding = numer >= rem * denom
        if binding.any():
            out[active[binding]] += rem[binding]
            left -= int(rem[binding].sum())
            continue
        whole, fractions = np.divmod(numer, denom)
        out[active] += whole
        left -= int(whole.sum())
        order = np.argsort(-fractions, kind='stable')
        out[active[order[:left]]] += 1
        left = 0
    return out


def allocate(rule, slots, levels, population, capacity):
    allocated = np.zeros_like(capacity)
    if rule == 'priority':
        for level in range(5, 0, -1):
            pick = levels == level
            allocated[pick] = apportion(population[pick], capacity[pick], slots - int(allocated.sum()))
    else:
        weights = population if rule == 'population' else capacity
        allocated = apportion(weights, capacity, slots)
    assert np.all(allocated >= 0) and np.all(allocated <= capacity)
    assert int(allocated.sum()) == min(slots, int(capacity.sum()))
    return allocated


def main():
    regions = sorted((r for r in read(PREP / 'zcta_capacity_inputs.json') if not r['exclude_from_population_analysis']), key=lambda r: r['zcta'])
    district = [r['zcta'] for r in regions]
    keys = set(district)
    pop = np.array([r['population_2020'] for r in regions])
    levels = np.array([r['hvi'] for r in regions])
    cap = np.array([r['candidate_empty_dpr_or_unspecified'] for r in regions])
    acs_meta = next(m for m in read(ROOT / "data/manifest.json")["files"] if m["url"] == ACS)
    alternate_pop = ROOT / acs_meta["file"]
    with alternate_pop.open() as f:
        acs = {r['GEO_ID'][-5:]: int(r['B01003_E001']) for r in csv.DictReader(f, delimiter='|') if r['GEO_ID'].startswith('860Z200US') and r['GEO_ID'][-5:] in keys}
    assert all(acs.get(z, 0) > 0 for z in district)
    recent_pop = np.array([acs[z] for z in district])
    with (PREP / 'space_assignments.jsonl').open() as f:
        candidates = [r for line in f if (r := json.loads(line))['recorded_candidate'] and r['management_in_main_scenario']]
    supplemental, coord_check = spatial_matches(candidates)
    counts = {name: Counter() for name in ['original', 'supplemental', 'fallback', 'unique_points','agree']}
    seen = set()
    for r, alt in zip(candidates, supplemental):
        original = r['zcta_spatial']
        counts['original'][original] += 1
        counts['supplemental'][alt] += 1
        counts['fallback'][original or alt] += 1
        if original and original == alt:
            counts['agree'][original] += 1
        coord = (r['latitude'], r['longitude'])
        if original and coord not in seen:
            seen.add(coord)
            counts['unique_points'][original] += 1
    arrays = {k: np.array([v[z] for z in district]) for k, v in counts.items()}
    assert np.array_equal(cap, arrays['original'])
    arrays['dpr_only'] = np.array([r['candidate_empty_confirmed_dpr'] for r in regions])
    arrays['acs_population'] = cap
    arrays['all_managers'] = np.array([r['candidate_empty_all_jurisdictions'] for r in regions])

    grouped = {}
    for name, capacities in arrays.items():
        denom = recent_pop if name == 'acs_population' else pop
        by_level = []
        for level in range(1, 6):
            mask = levels == level
            rates = capacities[mask] / denom[mask] * 10000
            n = int(capacities[mask].sum())
            people = int(denom[mask].sum())
            by_level.append(dict(hvi=level, n=int(mask.sum()), sites=n, population=people,
                                 pooled=n/people*10000, median=float(np.median(rates)),
                                 q25=float(np.quantile(rates,.25)), q75=float(np.quantile(rates,.75))))
        grouped[name] = by_level

    scenarios = []
    for basis in ['original', 'fallback', 'dpr_only']:
        capacities = arrays[basis]
        for slots in [500, 1000, 2000]:
            for rule in TYPES:
                v = allocate(rule, slots, levels, pop, capacities)
                unlimited = allocate(rule, slots, levels, pop, np.full(len(cap), slots)) if rule != 'capacity' else None
                scenarios.append(dict(basis=basis, slots=slots, rule=rule,
                    by_hvi=[int(v[levels==h].sum()) for h in range(1,6)],
                    unused=slots-int(v.sum()), reached=int((v>0).sum()),
                    over_capacity_without_caps=int((unlimited>capacities).sum()) if unlimited is not None else None,
                    slots_over_capacity_without_caps=int(np.maximum(unlimited-capacities,0).sum()) if unlimited is not None else None,
                    by_zcta=v.tolist()))
    rates = cap/pop*10000
    cutoff = float(np.quantile(rates,.25))
    regional = [dict(zcta=z, hvi=int(levels[i]), pop2020=int(pop[i]), pop_acs=int(recent_pop[i]),
                     **{k:int(a[i]) for k,a in arrays.items() if k!='acs_population'})
                for i,z in enumerate(district)]
    results = dict(regions=regional, grouped=grouped, county_scope='179 eligible ZCTAs', coordinates=coord_check,
                   scenarios=scenarios, bottom_quartile_cutoff=cutoff, primary_high_hvi_low_capacity=[z for i,z in enumerate(district) if levels[i]==5 and rates[i]<=cutoff],
                   acs_source=acs_meta)
    write('capacity_analysis.json',results)
    for k,v in grouped.items():
        print(k, 'n=',sum(g['sites'] for g in v), 'pooled', [round(x['pooled'],2) for x in v], 'medians', [round(x['median'],1) for x in v])
    for s in scenarios:
        if s['slots']==1000 or s['basis']=='original' and s['rule']=='population':
            print({k:v for k,v in s.items() if k!='by_zcta'})
    print('Bottom quartile and HVI 5', cutoff, results['primary_high_hvi_low_capacity'])
    print('Coordinates among candidate records before restricting regions:',dict(coord_check))


if __name__ == '__main__':
    main()
