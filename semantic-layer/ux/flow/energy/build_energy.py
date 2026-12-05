#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""US primary energy as flow rows, one layer per year, from EIA's Monthly Energy Review Table 1.3.

Reads energy/eia-mer-table-1-3.csv (the EIA download, kept byte for byte; its sha256 is checked) and writes
energy/energy_rows.json: one row per band per year, {year, from, to, quads, msn}. Nothing is estimated:
every band is a published EIA series or a sum of them, except one remainder band (the total minus everything
drawn), which EIA's footnotes say is net imports of electricity and coal coke. The build fails if the published parts don't add up.

    python3 semantic-layer/ux/flow/energy/build_energy.py
"""
import csv, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'eia-mer-table-1-3.csv')
SHA = 'cdd863a7954933ba441d0946c6a06a32a91b6c193390eb65f53b46903179ed0e'
YEARS = list(range(2015, 2026))  # eleven layers; 2025 is EIA's first annual figure and may be revised

# Columns left to right. Order inside a column is top to bottom. Colours follow the fuel, never the rank.
NODES = [
    {'id': 'solar', 'label': 'Solar', 'col': 0, 'color': '#e09b00', 'msn': 'SOTCBUS', 'group': 'renew'},
    {'id': 'wind', 'label': 'Wind', 'col': 0, 'color': '#6a4ce2', 'msn': 'WYTCBUS', 'group': 'renew'},
    {'id': 'hydro', 'label': 'Hydro', 'col': 0, 'color': '#1f8fbf', 'msn': 'HVTCBUS', 'group': 'renew'},
    {'id': 'geo', 'label': 'Geothermal', 'col': 0, 'color': '#b65c3a', 'msn': 'GETCBUS', 'group': 'renew'},
    {'id': 'bio', 'label': 'Biomass', 'col': 0, 'color': '#2f8a3a', 'msn': 'BMTCBUS', 'group': 'renew'},
    {'id': 'nuclear', 'label': 'Nuclear', 'col': 0, 'color': '#d64545', 'msn': 'NUETBUS', 'group': 'nuke'},
    {'id': 'gas', 'label': 'Natural gas', 'col': 0, 'color': '#257de0', 'msn': 'NNTCBUS', 'group': 'fossil'},
    {'id': 'coal', 'label': 'Coal', 'col': 0, 'color': '#55595f', 'msn': 'CLTCBUS', 'group': 'fossil'},
    {'id': 'oil', 'label': 'Petroleum', 'col': 0, 'color': '#8a5a2b', 'msn': 'PMTCBUS', 'group': 'fossil'},
    {'id': 'imports', 'label': 'Net imports', 'col': 0, 'color': '#9aa0a6', 'msn': None, 'group': None,
     'note': 'What the total holds beyond the sources drawn: net imports of electricity and coal coke (EIA Table 1.3 footnotes)'},
    {'id': 'renew', 'label': 'Renewables', 'col': 1, 'color': '#1f9e74', 'msn': 'RETCBUS'},
    {'id': 'nuke', 'label': 'Nuclear power', 'col': 1, 'color': '#d64545', 'msn': 'NUETBUS'},
    {'id': 'fossil', 'label': 'Fossil fuels', 'col': 1, 'color': '#5d5f66', 'msn': 'CLTCBUS+NNTCBUS+PMTCBUS'},
    {'id': 'total', 'label': 'US primary energy', 'col': 2, 'color': '#3b3f46', 'msn': 'TETCBUS'},
]


def main():
    raw = open(SRC, 'rb').read()
    got = hashlib.sha256(raw).hexdigest()
    if got != SHA:
        sys.exit(f'{SRC}: sha256 {got} is not the archived EIA download {SHA}')
    val = {}
    for r in csv.DictReader(raw.decode('utf-8-sig').splitlines()):
        ym = r['YYYYMM']
        if ym.endswith('13') and int(ym[:4]) in YEARS:
            if r['Unit'] != 'Quadrillion Btu':
                sys.exit(f"{r['MSN']} is in {r['Unit']}, not quadrillion Btu")
            val[(r['MSN'], int(ym[:4]))] = float(r['Value'])
    rows, checks = [], []
    srcs = [n for n in NODES if n['col'] == 0 and n['msn']]
    for y in YEARS:
        for g in ('renew', 'fossil'):
            parts = sum(val[(n['msn'], y)] for n in srcs if n['group'] == g)
            whole = val[({'renew': 'RETCBUS', 'fossil': 'FFTCBUS'}[g], y)]
            # renewables: EIA rounds each series to six decimals, so the parts meet the published total.
            # fossil fuels: EIA's total also carries coal coke net imports (a few hundredths of a quad, often negative),
            # which has no source of its own here; it goes to the remainder band with net electricity imports.
            if abs(parts - whole) > (0.002 if g == 'renew' else 0.1):
                sys.exit(f'{y} {g}: the sources add to {parts:.6f}, EIA says {whole:.6f}')
            checks.append({'year': y, 'check': f'{g} sources = group total', 'parts': round(parts, 6), 'total': whole})
        for n in srcs:
            rows.append({'year': y, 'from': n['id'], 'to': n['group'], 'quads': val[(n['msn'], y)], 'msn': n['msn']})
        for g in ('renew', 'nuke'):
            m = next(n for n in NODES if n['id'] == g)['msn']
            rows.append({'year': y, 'from': g, 'to': 'total', 'quads': val[(m, y)], 'msn': m})
        fossil = round(sum(val[(n['msn'], y)] for n in srcs if n['group'] == 'fossil'), 6)
        rows.append({'year': y, 'from': 'fossil', 'to': 'total', 'quads': fossil, 'msn': 'CLTCBUS+NNTCBUS+PMTCBUS'})
        tot = val[('TETCBUS', y)]
        rest = round(tot - val[('RETCBUS', y)] - val[('NUETBUS', y)] - fossil, 6)
        if rest < -0.002:
            sys.exit(f'{y}: groups exceed the total by {-rest:.6f}')
        rows.append({'year': y, 'from': 'imports', 'to': 'total', 'quads': max(0.0, rest), 'msn': 'TETCBUS-RETCBUS-NUETBUS-(CLTCBUS+NNTCBUS+PMTCBUS)'})
        if abs(sum(r['quads'] for r in rows if r['year'] == y and r['to'] == 'total') - tot) > 0.000002:
            sys.exit(f'{y}: bands into the total do not add to TETCBUS')
        checks.append({'year': y, 'check': 'bands into the total = TETCBUS', 'parts': round(sum(r['quads'] for r in rows if r['year'] == y and r['to'] == 'total'), 6), 'total': tot})
    out = {
        'title': 'US primary energy consumption by source, 2015-2025',
        'unit': 'quadrillion Btu (quads)',
        'source': 'US Energy Information Administration, Monthly Energy Review (October 2026), Table 1.3 Primary Energy Consumption by Source',
        'source_url': 'https://www.eia.gov/totalenergy/data/browser/index.php?tbl=T01.03',
        'csv_url': 'https://www.eia.gov/totalenergy/data/browser/csv.php?tbl=T01.03',
        'sha256': SHA,
        'licence': 'US federal government work, public domain (https://www.eia.gov/about/copyrights_reuse.php)',
        'note': '2025 is EIA\'s first annual figure and may be revised. Biomass includes biofuels; petroleum excludes them, as EIA reports it.',
        'years': YEARS,
        'nodes': [{k: v for k, v in n.items() if k != 'group'} for n in NODES],
        'rows': rows,
        'checks': checks,
    }
    with open(os.path.join(HERE, 'energy_rows.json'), 'w') as f:
        json.dump(out, f, indent=1)
        f.write('\n')
    print(f'{len(rows)} rows, {len(YEARS)} years, {len(checks)} checks passed')


if __name__ == '__main__':
    main()
