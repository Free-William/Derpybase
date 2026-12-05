#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""US energy flow, one layer per year: sources -> electric power -> the four end-use sectors, with the electricity
system's losses, from EIA's Monthly Energy Review Tables 2.2-2.6 (consumption by sector).

Two steps, so the repository stays small and the build is reproducible:

  1. --raw DIR: reads the six EIA downloads (T02.02-T02.06, T07.06, as served, with MANIFEST.csv), checks each
     file's sha256 against the manifest, and keeps only the annual rows (YYYYMM month 13) for 2001-2025 of the
     series used here, byte-for-byte values, in energy/eia-mer-sectors-annual.csv (with the manifest's hashes in
     energy/eia-mer-sectors-manifest.csv).
  2. Always: reads that CSV and writes energy/sectors_rows.json (2015-2025, the Flows tab's layered board) and
     energy/sectors_long.json (every other year 2001-2025, the Build tab's time-layered Sankey sample), one row per
     band per year {year, from, to, quads, msn}.

Nothing is estimated: every band is a published EIA series. Checks that stop the build:
  - each sector's direct fuels add up to EIA's Total Primary Energy for that sector; plus electricity sales, its
    End-Use total; plus its share of the electricity system's losses, its Total Energy;
  - the electric power sector's fuels plus net imports add up to its Total Primary Energy, and that equals the
    electricity sold to the four sectors plus the losses.
One bookkeeping choice: the industrial coal band is EIA's industrial fossil total minus its gas and petroleum, so it
carries coal coke net trade (a few hundredths of a quad), the same remainder Table 1.3 has.

    python3 semantic-layer/ux/flow/energy/build_sectors.py [--raw /mnt/project-files/flows/energy/raw]
"""
import csv, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRIM = os.path.join(HERE, 'eia-mer-sectors-annual.csv')
MAN = os.path.join(HERE, 'eia-mer-sectors-manifest.csv')
YEARS = list(range(2015, 2026))
LONG = list(range(2001, 2026, 2))   # every other year from 2001: the Build tab's time-layered Sankey sample (sectors_long.json)
KEEP = range(min(LONG), max(YEARS) + 1)
SECTORS = {  # sector -> (id, label, colour, letter in EIA's MSN, {source: msn})
    'res': ('Residential', '#4a4e69', 'R', {'solar': 'SORCBUS', 'geo': 'GERCBUS', 'bio': 'BMRCBUS', 'gas': 'NNRCBUS', 'oil': 'PARCBUS', 'coal': 'CLRCBUS'}),
    'com': ('Commercial', '#22577a', 'C', {'solar': 'SOCCBUS', 'wind': 'WYCCBUS', 'hydro': 'HVCCBUS', 'geo': 'GECCBUS', 'bio': 'BMCCBUS', 'gas': 'NNCCBUS', 'oil': 'PMCCBUS', 'coal': 'CLCCBUS'}),
    'ind': ('Industrial', '#6b4f3a', 'I', {'solar': 'SOICBUS', 'wind': 'WYICBUS', 'hydro': 'HVICBUS', 'geo': 'GEICBUS', 'bio': 'BMICBUS', 'gas': 'NNICBUS', 'oil': 'PMICBUS', 'coal': 'FFICBUS-NNICBUS-PMICBUS'}),
    'tra': ('Transportation', '#386641', 'A', {'bio': 'REACBUS', 'gas': 'NGACBUS', 'oil': 'PMACBUS', 'coal': 'CLACBUS'}),
}
POWER = {'solar': 'SOEGBUS', 'wind': 'WYEGBUS', 'hydro': 'HVEGBUS', 'geo': 'GEEGBUS', 'bio': 'BMEIBUS', 'nuclear': 'NUEGBUS',
         'gas': 'NNEIBUS', 'coal': 'CLEIBUS', 'oil': 'PAEIBUS', 'imports': 'ELNIBUS'}
SOURCES = [  # the same fuels and colours as the Table 1.3 board
    ('solar', 'Solar', '#d6a600'), ('wind', 'Wind', '#6a4ce2'), ('hydro', 'Hydro', '#1f8fbf'), ('geo', 'Geothermal', '#b65c3a'),
    ('bio', 'Biomass', '#2f8a3a'), ('nuclear', 'Nuclear', '#d64545'), ('gas', 'Natural gas', '#257de0'), ('coal', 'Coal', '#55595f'),
    ('oil', 'Petroleum', '#8a5a2b'), ('imports', 'Electricity imports', '#9aa0a6')]
TOTALS = [f'{k}{s}CBUS' for s in 'RCIA' for k in ('TX', 'TN', 'TE', 'ES', 'LO', 'FF')] + ['TXEIBUS']


def needed():
    m = set(TOTALS) | set(POWER.values())
    for _, _, _, src in SECTORS.values():
        for v in src.values():
            m.update(v.split('-'))
    return m


def trim(raw):
    man = list(csv.DictReader(open(os.path.join(raw, 'MANIFEST.csv'), newline='')))
    want, out = needed(), []
    for f in man:
        b = open(os.path.join(raw, f['file']), 'rb').read()
        if hashlib.sha256(b).hexdigest() != f['sha256']:
            sys.exit(f"{f['file']}: sha256 does not match MANIFEST.csv")
        for r in csv.DictReader(b.decode('utf-8-sig').splitlines()):
            if r['MSN'] in want and r['YYYYMM'].endswith('13') and int(r['YYYYMM'][:4]) in KEEP:
                out.append({'table': f['table_id'], 'MSN': r['MSN'], 'YYYYMM': r['YYYYMM'], 'Value': r['Value'], 'Description': r['Description'], 'Unit': r['Unit']})
    with open(TRIM, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['table', 'MSN', 'YYYYMM', 'Value', 'Description', 'Unit']); w.writeheader(); w.writerows(out)
    with open(MAN, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['file', 'table_id', 'source_url', 'fetched_utc', 'sha256', 'units']); w.writeheader()
        w.writerows({k: f[k] for k in ['file', 'table_id', 'source_url', 'fetched_utc', 'sha256', 'units']} for f in man)
    print(f'kept {len(out)} annual rows of {len(want)} series in {os.path.basename(TRIM)}')


def main():
    if '--raw' in sys.argv:
        trim(sys.argv[sys.argv.index('--raw') + 1])
    val, units = {}, set()
    for r in csv.DictReader(open(TRIM, newline='')):
        units.add(r['Unit'])
        # "Not Available" (residential coal, which EIA stopped reporting) counts as zero
        val[(r['MSN'], int(r['YYYYMM'][:4]))] = float(r['Value']) if r['Value'].replace('.', '', 1).replace('-', '', 1).isdigit() else 0.0
    if units != {'Trillion Btu'}:
        sys.exit(f'units {units}, expected Trillion Btu')
    g = lambda m, y: val[(m, y)] if (m, y) in val else sys.exit(f'{m} {y} missing')
    def ev(expr, y):  # 'A-B-C'
        p = expr.split('-'); return g(p[0], y) - sum(g(x, y) for x in p[1:])
    rows, checks, T = [], [], 0.5   # half a trillion Btu: EIA's values have one decimal
    for y in KEEP:
        for sid, (lab, col, L, src) in SECTORS.items():
            direct = {s: ev(m, y) for s, m in src.items()}
            if min(direct.values()) < -T:
                sys.exit(f'{y} {lab}: a negative band {direct}')
            d, es, lo = sum(direct.values()), g(f'ES{L}CBUS', y), g(f'LO{L}CBUS', y)
            for name, got, want in [('direct fuels = Total Primary', d, g(f'TX{L}CBUS', y)), ('+ electricity sales = End-Use', d + es, g(f'TN{L}CBUS', y)),
                                    ('+ losses = Total Energy', d + es + lo, g(f'TE{L}CBUS', y))]:
                if abs(got - want) > T:
                    sys.exit(f'{y} {lab}: {name}: {got:.1f} vs EIA {want:.1f}')
                checks.append({'year': y, 'check': f'{lab}: {name}', 'parts': round(got, 1), 'total': want})
            for s, v in direct.items():
                rows.append({'year': y, 'from': s, 'to': sid, 'quads': round(max(0.0, v) / 1000, 6), 'msn': src[s]})
            rows.append({'year': y, 'from': 'power', 'to': sid, 'quads': round(es / 1000, 6), 'msn': f'ES{L}CBUS'})
        pin = sum(g(m, y) for m in POWER.values())
        es = sum(g(f'ES{L}CBUS', y) for _, _, L, _ in SECTORS.values()); lo = sum(g(f'LO{L}CBUS', y) for _, _, L, _ in SECTORS.values())
        for name, got, want in [('Electric power: fuels + net imports = Total Primary', pin, g('TXEIBUS', y)), ('Electric power: sales + losses = Total Primary', es + lo, g('TXEIBUS', y))]:
            if abs(got - want) > T * 2:
                sys.exit(f'{y} {name}: {got:.1f} vs EIA {want:.1f}')
            checks.append({'year': y, 'check': name, 'parts': round(got, 1), 'total': g('TXEIBUS', y)})
        for s, m in POWER.items():
            rows.append({'year': y, 'from': s, 'to': 'power', 'quads': round(g(m, y) / 1000, 6), 'msn': m})
        rows.append({'year': y, 'from': 'power', 'to': 'lost', 'quads': round(lo / 1000, 6), 'msn': '+'.join(f'LO{L}CBUS' for _, _, L, _ in SECTORS.values())})
    nodes = [{'id': i, 'label': l, 'col': 0, 'color': c} for i, l, c in SOURCES]
    nodes[-1]['note'] = 'Net imports of electricity into the electric power sector (EIA Table 2.6)'
    nodes.append({'id': 'power', 'label': 'Electric power', 'col': 1, 'color': '#c2185b', 'note': 'The electric power sector: fuels in, electricity sold to the four sectors out, the rest lost'})
    for sid, (lab, col, L, src) in SECTORS.items():
        nodes.append({'id': sid, 'label': lab, 'col': 2, 'color': col})
    nodes.append({'id': 'lost', 'label': 'Electricity losses', 'col': 2, 'color': '#b0b4ba', 'note': 'Conversion, plant use, transmission and distribution losses (EIA: electrical system energy losses)'})
    out = {
        'title': 'US energy flow: sources, electric power, end-use sectors, 2015-2025',
        'short': 'US energy flow', 'sub': 'sources → electric power → sectors',
        'heads': ['Sources', 'Electric power', 'Sectors'],
        'unit': 'quadrillion Btu (quads)',
        'source': 'US Energy Information Administration, Monthly Energy Review, Tables 2.2–2.6 Energy Consumption by Sector',
        'source_url': 'https://www.eia.gov/totalenergy/data/monthly/index.php#consumption',
        'licence': 'US federal government work, public domain (https://www.eia.gov/about/copyrights_reuse.php)',
        'note': "Fetched 2026-12-05; 2025 is EIA's first annual figure and may be revised. Every band is a published EIA series; electricity losses are EIA's electrical system energy losses. Industrial coal carries coal coke net trade.",
        'years': YEARS, 'nodes': nodes, 'rows': rows, 'checks': checks,
    }
    pick = lambda ys: {**out, 'years': ys, 'rows': [r for r in rows if r['year'] in ys], 'checks': [c for c in checks if c['year'] in ys]}
    for name, ys, title in [('sectors_rows.json', YEARS, out['title']), ('sectors_long.json', LONG, f'US energy flow: sources, electric power, end-use sectors, every other year {LONG[0]}-{LONG[-1]}')]:
        o = pick(ys); o['title'] = title
        json.dump(o, open(os.path.join(HERE, name), 'w'), indent=0)
        print(f"wrote {name}: {len(o['rows'])} rows, {len(o['checks'])} checks passed")


if __name__ == '__main__':
    main()
