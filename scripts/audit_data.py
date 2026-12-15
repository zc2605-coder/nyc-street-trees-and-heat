"""Verify the source snapshot and prepare spatial joins, without hypothesis testing."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import csv
import hashlib
import json
import math
import re

from shapely import Point, STRtree, make_valid, from_wkt
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
OUT = ROOT / 'data' / 'prepared'
REPORTS = ROOT / 'reports'
NYC_COUNTIES = {'36005', '36047', '36061', '36081', '36085'}


def read(name):
    return json.loads((RAW / name).read_text())


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def number(value):
    try:
        v = float(value)
        return v if math.isfinite(v) else None
    except (ValueError, TypeError):
        return None


def iso_epoch(value):
    return datetime.fromtimestamp(value, timezone.utc).date().isoformat() if value else 'unknown'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    manifest = json.loads((ROOT / 'data' / 'manifest.json').read_text())
    for item in manifest['files']:
        assert hashlib.sha256((ROOT / item['file']).read_bytes()).hexdigest() == item['sha256'], item['file']
    hvi = {x['zcta20']: int(x['hvi']) for x in read('hvi.json')}
    assert len(hvi) == len(read('hvi.json'))
    assert set(hvi.values()) <= {1, 2, 3, 4, 5}
    pop = {x['zcta5']: int(x['totalpopulation']) for x in read('population_2020.json')}
    assert len(pop) == len(read('population_2020.json'))
    boundaries = read('zcta_boundaries.json')
    assert len({x['zcta5'] for x in boundaries}) == len(boundaries)
    boundary_codes = [x['zcta5'] for x in boundaries]
    polygons, repaired = [], []
    for x in boundaries:
        geom = shape(x['the_geom'])
        if not geom.is_valid:
            repaired.append(x['zcta5'])
            geom = make_valid(geom)
        assert geom.is_valid and not geom.is_empty
        polygons.append(geom)
    index = STRtree(polygons)

    county_map = defaultdict(set)
    outside_area = defaultdict(int)
    total_area = defaultdict(int)
    with (RAW / 'zcta_county_relationship_2020.txt').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f, delimiter='|'):
            z = row['GEOID_ZCTA5_20']
            if z not in hvi:
                continue
            land = int(row['AREALAND_PART'] or 0)
            if land > 0:
                county_map[z].add(row['GEOID_COUNTY_20'])
                total_area[z] += land
                if row['GEOID_COUNTY_20'] not in NYC_COUNTIES:
                    outside_area[z] += land
    assert set(hvi) <= set(county_map), 'Missing Census county relationship'
    cross_city = {z for z in hvi if county_map[z] - NYC_COUNTIES}
    metrics = {z: {
        'zcta': z, 'hvi': score, 'population_2020': pop.get(z),
        'counties': sorted(county_map[z]),
        'outside_nyc_land_fraction': outside_area[z] / total_area[z],
        'has_boundary': z in boundary_codes,
        'candidate_empty_all_jurisdictions': 0,
        'candidate_empty_dpr_or_unspecified': 0,
        'candidate_empty_confirmed_dpr': 0,
        'candidate_empty_unspecified_jurisdiction': 0,
        'empty_dnp': 0,
        'exclude_from_population_analysis': (
            ['missing_population'] if z not in pop else ['nonpositive_population'] if pop[z] <= 0 else []
        ) + (['cross_city_boundary'] if z in cross_city else [])
          + (['missing_boundary'] if z not in boundary_codes else []),
    } for z, score in hvi.items()}
    rows = []
    for path in sorted(RAW.glob('street_empty_*.json')):
        if path.name != 'street_empty_count.json':
            rows.extend(json.loads(path.read_text()))
    assert len(rows) == manifest['tree_selected_rows']
    assert len({x['objectid'] for x in rows}) == len(rows), 'Duplicate OBJECTID'
    globalids = [x['globalid'] for x in rows if x.get('globalid')]
    duplicate_globalids = sum(v - 1 for v in Counter(globalids).values() if v > 1)
    assert duplicate_globalids == 0, 'Duplicate GlobalID needs investigation'
    source_selected = sum(int(x['n']) for x in read('tree_status_counts.json')
                          if x.get('pssite') == 'Street' and x['psstatus'] in {'Empty', 'Empty - DNP'})
    assert source_selected == len(rows), 'Server aggregate differs from downloaded rows'
    positions = {}
    for path in sorted(RAW.glob('street_positions_*.json')):
        for x in json.loads(path.read_text()):
            assert x['objectid'] not in positions
            positions[x['objectid']] = x
    assert set(positions) == {x['objectid'] for x in rows}

    outcomes = Counter()
    status_counts = Counter()
    jurisdiction_counts = Counter()
    dimension_quality = Counter()
    coordinate_frequency = Counter()
    zip_disagreements = 0
    zip_comparisons = 0
    issue_examples = defaultdict(list)
    updated_dates = []
    coordinate_source_differences = 0
    original_location_differences = 0
    supplemental_available_when_original_invalid = 0
    with (OUT / 'space_assignments.jsonl').open('w') as f:
        for row in rows:
            assert row['pssite'] == 'Street'
            status_counts[row['psstatus']] += 1
            jurisdiction = row.get('jurisdiction') or 'Unspecified'
            jurisdiction_counts[jurisdiction] += 1
            supplemental_latitude, supplemental_longitude = number(row.get('latitude')), number(row.get('longitude'))
            position = positions[row['objectid']]
            try:
                original = from_wkt(position.get('geometry', ''))
                longitude, latitude = (float(original.x), float(original.y)) if original.geom_type == 'Point' else (None, None)
            except Exception:
                longitude, latitude = None, None
            if latitude is not None and longitude is not None and supplemental_latitude is not None and supplemental_longitude is not None:
                coordinate_source_differences += abs(latitude-supplemental_latitude) > 1e-6 or abs(longitude-supplemental_longitude) > 1e-6
            if position.get('location') and latitude is not None and longitude is not None:
                loc = position['location']['coordinates']
                original_location_differences += abs(latitude-loc[1]) > 1e-7 or abs(longitude-loc[0]) > 1e-7
            w, length = number(row.get('width')), number(row.get('length'))
            dimension_quality['positive_width_and_length' if w and length and w > 0 and length > 0 else 'missing_nonpositive_or_nonnumeric'] += 1
            if row.get('updateddate'):
                updated_dates.append(row['updateddate'])
            matches = []
            if latitude is None or longitude is None or not (-74.3 <= longitude <= -73.65 and 40.45 <= latitude <= 40.95):
                outcome = 'invalid_or_missing_coordinates'
                supplemental_available_when_original_invalid += (
                    supplemental_latitude is not None and supplemental_longitude is not None
                    and -74.3 <= supplemental_longitude <= -73.65 and 40.45 <= supplemental_latitude <= 40.95
                )
            else:
                coordinate_frequency[(latitude, longitude)] += 1
                matches = [boundary_codes[int(i)] for i in index.query(Point(longitude, latitude), predicate='intersects')]
                outcome = 'outside_boundaries' if not matches else 'ambiguous_boundary' if len(matches) > 1 else 'unique_boundary'
            z = matches[0] if len(matches) == 1 else None
            if z and z not in hvi:
                outcome = 'boundary_without_hvi'
            outcomes[outcome] += 1
            if outcome != 'unique_boundary' and len(issue_examples[outcome]) < 10:
                issue_examples[outcome].append({'objectid': row['objectid'], 'zctas': matches, 'latitude': latitude, 'longitude': longitude})
            if z:
                zipcode = row.get('zipcode')
                if zipcode:
                    if re.fullmatch(r'\d{5}\.0+', zipcode):
                        zipcode = zipcode.split('.')[0]
                    zip_comparisons += 1
                    zip_disagreements += zipcode != z
            if z in metrics:
                m = metrics[z]
                if row['psstatus'] == 'Empty - DNP':
                    m['empty_dnp'] += 1
                else:
                    m['candidate_empty_all_jurisdictions'] += 1
                    if jurisdiction in {'DPR', 'Unknown', 'Unspecified'}:
                        m['candidate_empty_dpr_or_unspecified'] += 1
                    if jurisdiction == 'DPR':
                        m['candidate_empty_confirmed_dpr'] += 1
                    if jurisdiction in {'Unknown', 'Unspecified'}:
                        m['candidate_empty_unspecified_jurisdiction'] += 1
            record = dict(row)
            record.update({'latitude': latitude, 'longitude': longitude,
                           'supplemental_latitude': supplemental_latitude,
                           'supplemental_longitude': supplemental_longitude,
                           'coordinate_source': 'original_geometry',
                           'zcta_spatial': z, 'spatial_match': outcome,
                           'hvi': hvi.get(z),
                           'recorded_candidate': row['psstatus'] == 'Empty',
                           'management_in_main_scenario': jurisdiction in {'DPR', 'Unknown', 'Unspecified'}})
            f.write(json.dumps(record, ensure_ascii=False) + '\n')

    regions = sorted(metrics.values(), key=lambda x: x['zcta'])
    primary = [x for x in regions if not x['exclude_from_population_analysis']]
    summary = {
        'snapshot_date': manifest['study_snapshot_date'],
        'source_counts': {'hvi_regions': len(hvi), 'boundary_regions': len(boundaries),
                          'population_matches': len(pop), 'street_records': len(rows)},
        'status_counts': dict(status_counts), 'jurisdiction_counts': dict(jurisdiction_counts),
        'spatial_match_counts': dict(outcomes),
        'unique_objectids': len(rows), 'missing_globalid': len(rows) - len(globalids),
        'duplicate_globalids': duplicate_globalids,
        'shared_coordinate_locations': sum(1 for n in coordinate_frequency.values() if n > 1),
        'original_vs_supplemental_coordinate_differences': coordinate_source_differences,
        'original_wkt_vs_location_differences': original_location_differences,
        'valid_supplemental_when_original_invalid': supplemental_available_when_original_invalid,
        'extra_records_at_shared_coordinates': sum(n - 1 for n in coordinate_frequency.values() if n > 1),
        'postal_zip_comparisons': zip_comparisons, 'postal_zip_disagreements': zip_disagreements,
        'dimensions': dict(dimension_quality),
        'source_update_date': iso_epoch(read('trees_metadata.json').get('rowsUpdatedAt')),
        'hvi_data_update_date': iso_epoch(read('hvi_metadata.json').get('rowsUpdatedAt')),
        'record_updated_date_min': min(updated_dates) if updated_dates else None,
        'record_updated_date_max': max(updated_dates) if updated_dates else None,
        'missing_population_regions': sorted(set(hvi) - set(pop)),
        'nonpositive_population_regions': sorted(z for z in hvi if z in pop and pop[z] <= 0),
        'cross_city_regions': sorted(cross_city), 'repaired_boundary_regions': repaired,
        'primary_region_count': len(primary),
        'primary_population_2020': sum(x['population_2020'] for x in primary),
        'primary_candidates': sum(x['candidate_empty_dpr_or_unspecified'] for x in primary),
        'primary_confirmed_dpr_candidates': sum(x['candidate_empty_confirmed_dpr'] for x in primary),
        'hvi_levels_in_primary': sorted({x['hvi'] for x in primary}),
        'exclusion_rows': [x for x in regions if x['exclude_from_population_analysis']],
        'issue_examples': dict(issue_examples),
    }
    assert sum(outcomes.values()) == len(rows)
    assert sum(status_counts.values()) == len(rows)
    assert sum(x['candidate_empty_all_jurisdictions'] + x['empty_dnp'] for x in regions) == outcomes['unique_boundary']
    assert summary['primary_region_count'] > 100 and summary['hvi_levels_in_primary'] == [1, 2, 3, 4, 5]
    assert summary['primary_candidates'] >= 1000
    save(OUT / 'zcta_capacity_inputs.json', regions)
    save(REPORTS / 'data_audit.json', summary)
    print(f"Checked {len(rows):,} street records and retained {len(primary)} study areas.")


if __name__ == "__main__":
    main()
