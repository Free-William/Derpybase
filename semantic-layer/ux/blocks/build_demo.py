# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Blocks: build the demo page from its rows.

    python3 semantic-layer/ux/blocks/build_demo.py        -> semantic-layer/ux/blocks/blocks_demo.html

The demo is a house's heating held as rows (demo/rooms.csv, hours.csv, controls.csv, rules.csv). The page is one
file that opens from disk: the rows, blocks.js, blocks.css and demo/demo.js inside. BLOCKS_OUT points it elsewhere.
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('BLOCKS_OUT') or os.path.join(HERE, 'blocks_demo.html')


def main():
    rd = lambda *p: open(os.path.join(HERE, *p), encoding='utf-8').read()
    rows = {n: list(csv.DictReader(open(os.path.join(HERE, 'demo', n + '.csv'), newline='', encoding='utf-8'))) for n in ('rooms', 'hours', 'controls', 'rules')}
    safe = lambda s: s.replace('</script', '<\\/script')
    page = rd('demo', 'page.html')
    for k, v in {'/*BLOCKSCSS*/': rd('blocks.css'), '/*ROWS*/': 'window.DEMO_ROWS=' + json.dumps(rows, ensure_ascii=False).replace('</', '<\\/') + ';',
                 '/*BLOCKSJS*/': safe(rd('blocks.js')), '/*DEMOJS*/': safe(rd('demo', 'demo.js'))}.items():
        if page.count(k) != 1:
            raise SystemExit('demo/page.html: placeholder %s must appear exactly once' % k)
        page = page.replace(k, v)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(page)
    print('Blocks demo: wrote %s (%d KB) from %d rows' % (os.path.basename(OUT), len(page) // 1024, sum(len(v) for v in rows.values())))


if __name__ == '__main__':
    main()
