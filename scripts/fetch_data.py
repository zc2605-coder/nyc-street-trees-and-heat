"""Source acquisition for a separate fresh snapshot. Not needed for the bundled analysis."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import subprocess
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
RAW.mkdir(parents=True, exist_ok=True)
NYC = 'https://data.cityofnewyork.us'
CDC = 'https://data.cdc.gov'
SOURCES = {
    'trees': (NYC, '82zj-84is'),
    'hvi': (NYC, '4mhf-duep'),
    'zcta': (NYC, '35j5-n34v'),
    'population': (CDC, 'kee5-23sr'),
}
manifest = {'study_snapshot_date': datetime.now(timezone.utc).date().isoformat(), 'files': []}


def fetch(url, filename):
    path = RAW / filename
    cached = path.exists()
    if not cached:
        temp = path.with_suffix(path.suffix + '.part')
        subprocess.run([
            'curl', '--fail', '--silent', '--show-error', '--location',
            '--compressed', '--retry', '2', '--connect-timeout', '15',
            '--max-time', '120', '--output', str(temp), url,
        ], check=True)
        temp.replace(path)
    content = path.read_bytes()
    return path, {
        'file': str(path.relative_to(ROOT)), 'url': url,
        'retrieved_at_utc': datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
        'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest(),
    }


def read(url, filename):
    path, info = fetch(url, filename)
    manifest['files'].append(info)
    return json.loads(path.read_text())


def endpoint(base, dataset, params):
    return base + '/resource/' + dataset + '.json?' + urllib.parse.urlencode(params)


def main():
    if (ROOT / 'data' / 'manifest.json').exists() or any(RAW.iterdir()):
        raise SystemExit('To collect a new snapshot, copy this script to a separate empty project under scripts/.')
    jobs = [(base + '/api/views/' + ds + '.json', name + '_metadata.json')
            for name, (base, ds) in SOURCES.items()]
    jobs += [
        ('https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-b01003.dat', 'acsdt5y2024-b01003.dat'),
        ('https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt', 'zcta_county_relationship_2020.txt'),
        ('https://docs.google.com/document/d/1PVPWFi-WExkG3rvnagQDoBbqfsGzxCKNmR6n678nUeU/export?format=txt', 'forms_user_guide.txt'),
        ('https://docs.google.com/spreadsheets/d/1yMfZgcsrvx9M0b3-ZdEQ3WCk2dFxgitCWytTrJSwEAs/export?format=xlsx', 'forestry_data_dictionary.xlsx'),
    ]
    with ThreadPoolExecutor(max_workers=4) as executor:
        for path, info in executor.map(lambda x: fetch(*x), jobs):
            manifest['files'].append(info)
            print('Saved', path.name, flush=True)
    hvi = read(endpoint(NYC, SOURCES['hvi'][1], {'$limit': 1000, '$order': 'zcta20'}), 'hvi.json')
    read(endpoint(NYC, SOURCES['zcta'][1], {'$limit': 1000, '$order': 'zcta5'}), 'zcta_boundaries.json')
    codes = ','.join("'" + x['zcta20'] + "'" for x in hvi)
    read(endpoint(CDC, SOURCES['population'][1], {
        '$select': 'zcta5,totalpopulation', '$where': 'zcta5 in (' + codes + ')',
        '$order': 'zcta5', '$limit': 1000,
    }), 'population_2020.json')
    read(endpoint(NYC, SOURCES['trees'][1], {
        '$select': 'psstatus,pssite,jurisdiction,count(*) AS n',
        '$group': 'psstatus,pssite,jurisdiction', '$limit': 1000,
        '$order': 'n DESC',
    }), 'tree_status_counts.json')
    where = "pssite = 'Street' AND psstatus in ('Empty','Empty - DNP')"
    expected = int(read(endpoint(NYC, SOURCES['trees'][1], {
        '$select': 'count(*) AS n', '$where': where,
    }), 'street_empty_count.json')[0]['n'])
    select = ','.join([
        'objectid','globalid','psstatus','pssite','jurisdiction',
        'latitude','longitude','zipcode','boroughcode','width','length',
        'overheadutilities','createddate','updateddate','physicalid',
    ])
    total = 0
    for offset in range(0, expected, 50000):
        batch = read(endpoint(NYC, SOURCES['trees'][1], {
            '$select': select, '$where': where, '$order': 'objectid',
            '$limit': 50000, '$offset': offset,
        }), f'street_empty_{offset:06d}.json')
        total += len(batch)
        print('Downloaded street empty records:', total, '/', expected, flush=True)
    if total != expected:
        raise RuntimeError(f'Incomplete download: {total} != {expected}')
    positions_total = 0
    for offset in range(0, expected, 50000):
        batch = read(endpoint(NYC, SOURCES['trees'][1], {
            '$select': 'objectid,geometry,location', '$where': where,
            '$order': 'objectid', '$limit': 50000, '$offset': offset,
        }), f'street_positions_{offset:06d}.json')
        positions_total += len(batch)
        print('Downloaded original geometries:', positions_total, '/', expected, flush=True)
    if positions_total != expected:
        raise RuntimeError('Incomplete original geometry download')
    meta_after = read(NYC + '/api/views/82zj-84is.json', 'trees_metadata_after_geometry.json')
    meta_before = json.loads((RAW / 'trees_metadata.json').read_text())
    if meta_after.get('rowsUpdatedAt') != meta_before.get('rowsUpdatedAt'):
        raise RuntimeError('Dataset changed during extraction; use a new snapshot folder.')
    manifest['tree_selected_rows'] = total
    manifest['tree_dataset_rows_updated_at'] = meta_after.get('rowsUpdatedAt')
    (ROOT / 'data' / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print('Snapshot complete.', flush=True)


if __name__ == '__main__':
    main()
