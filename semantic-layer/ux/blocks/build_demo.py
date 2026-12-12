# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Blocks: build the demo page from its rows.

    python3 semantic-layer/ux/blocks/build_demo.py        -> semantic-layer/ux/blocks/blocks_demo.html

The demo is a house's heating held as rows (demo/rooms.csv, hours.csv, controls.csv, rules.csv). The page is one
file that opens from disk: the rows, blocks.js, blocks.css and demo/demo.js inside. BLOCKS_OUT points it elsewhere.
"""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools', 'pagekit'))
import pagekit  # noqa: E402  (one filler: each marker exactly once, safe inside <script>)
OUT = os.environ.get('BLOCKS_OUT') or os.path.join(HERE, 'blocks_demo.html')


def main():
    rd = lambda *p: open(os.path.join(HERE, *p), encoding='utf-8').read()
    rows = {n: list(csv.DictReader(open(os.path.join(HERE, 'demo', n + '.csv'), newline='', encoding='utf-8'))) for n in ('rooms', 'hours', 'controls', 'rules')}
    page = pagekit.fill(rd('demo', 'page.html'), {
        '/*BLOCKSCSS*/': rd('blocks.css'), '/*ROWS*/': 'window.DEMO_ROWS=' + pagekit.js(rows, ensure_ascii=False) + ';',
        '/*BLOCKSJS*/': pagekit.script(rd('blocks.js')), '/*DEMOJS*/': pagekit.script(rd('demo', 'demo.js'))}, 'demo/page.html')
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(page)
    print('Blocks demo: wrote %s (%d KB) from %d rows' % (os.path.basename(OUT), len(page) // 1024, sum(len(v) for v in rows.values())))


if __name__ == '__main__':
    main()
