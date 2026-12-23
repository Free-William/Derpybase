# SPDX-License-Identifier: Apache-2.0
"""Drive Studio's BI dashboard in a real browser on this machine's GPU and write captures.

For each engine and move it makes five runs from the opening state, with real mouse input
(Playwright's input events), and writes one capture JSON per move in the shape BI.md asks
for. bi_score.py turns each capture into a results.csv row.

Usage: python drive.py DATASET_DIR OUT_DIR [--engines studio-live,studio-rolled] [--moves I1,...]
       [--channel msedge] [--port 8790] [--scale N] [--dataset NAME]
"""
import argparse
import datetime
import json
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
GPU_ARGS = ['--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--disable-renderer-backgrounding',
            '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows',
            '--force_high_performance_gpu', '--window-size=1400,900']
TIMEOUT_S = 120


def call(port, path):
    with urllib.request.urlopen(f'http://127.0.0.1:{port}{path}', timeout=TIMEOUT_S) as r:
        return json.loads(r.read())


def wait_for(page, expr, timeout_s=TIMEOUT_S):
    page.wait_for_function(expr, timeout=timeout_s * 1000)


def fresh(page, port, engine):
    call(port, '/restore')
    page.goto(f'http://127.0.0.1:{port}/?engine={engine.split("-")[1]}')
    wait_for(page, "window.H && (H.errors.length || (H.log.length && H.log[0].move==='I1'))")
    errs = page.evaluate('H.errors')
    if errs:
        raise RuntimeError(errs[0])
    page.mouse.move(5, 5)


def last(page, move, n):
    wait_for(page, f"H.log.filter(x=>x.move==='{move}').length>={n} || H.errors.length")
    return page.evaluate(f"H.log.filter(x=>x.move==='{move}')[{n - 1}]")


def run_move(page, port, engine, move):
    fresh(page, port, engine)
    if move == 'I1':
        r = page.evaluate("H.log[0]")
        return dict(ms=r['ms'], first_ms=r['first_ms'], answer=r['answer'])
    area = page.evaluate('H.pickArea()')
    if move == 'I2':
        page.mouse.click(*page.evaluate(f'H.filterButton({area})'))
    elif move == 'I3':
        page.mouse.click(*page.evaluate(f'H.barCenter({area})'))
    elif move == 'I4':
        period = page.evaluate('H.pickPeriod()')
        page.mouse.click(*page.evaluate(f'H.pointAt({period})'))
        r = last(page, 'I4', 1)
        page.mouse.click(*page.evaluate("H.center('back')"))
        page.wait_for_function("H.log.filter(x=>x.move==='I4')[0].answer.back !== null", timeout=TIMEOUT_S * 1000)
        r = page.evaluate("H.log.filter(x=>x.move==='I4')[0]")
        return dict(ms=r['ms'], back_ms=page.evaluate('H.back_ms'), answer=r['answer'])
    elif move == 'I5':
        page.mouse.click(*page.evaluate("H.center('swap')"))
    elif move == 'I6':
        x, y = page.evaluate(f'H.barCenter({area})')
        page.mouse.move(x, y + 1)
    elif move == 'I7':
        frames = []
        pos = [page.evaluate(f'H.slider({i})') for i in range(5)]
        page.mouse.move(*pos[0])
        page.mouse.down()
        wait_for(page, 'H.frames && H.frames.length>=1')
        x, y = pos[0]
        for i in range(1, 5):
            # walk right a few pixels at a time until the slider takes the next value
            while page.evaluate("+document.getElementById('asof').value") < i and x < pos[4][0] + 20:
                x += 3
                page.mouse.move(x, y)
            wait_for(page, f'H.frames.length>={i + 1}')
        page.mouse.up()
        frames = page.evaluate('H.frames')
        return dict(ms=statistics.median(f['ms'] for f in frames[:5]),
                    frames_ms=[f['ms'] for f in frames[:5]], answer=[f['frame'] for f in frames[:5]])
    elif move == 'I8':
        time.sleep(0.5)   # the page's long poll is waiting
        call(port, '/land')
        r = last(page, 'I8', 1)
        return dict(ms=r['ms'], answer=r['answer'])
    r = last(page, move, 1)
    return dict(ms=r['ms'], answer=r['answer'])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--engines', default='studio-live,studio-rolled')
    ap.add_argument('--moves', default='I1,I2,I3,I4,I5,I6,I7,I8')
    ap.add_argument('--channel', default='msedge')
    ap.add_argument('--port', type=int, default=8790)
    ap.add_argument('--scale', required=True)
    ap.add_argument('--dataset', required=True)
    ap.add_argument('--reps', type=int, default=5)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    bridge = subprocess.Popen([sys.executable, str(HERE / 'bridge.py'), str(a.folder), '--port', str(a.port)])
    try:
        for _ in range(60):
            try:
                call(a.port, '/meta'); break
            except Exception:
                time.sleep(0.5)
        with sync_playwright() as p:
            browser = p.chromium.launch(channel=a.channel, headless=False, args=GPU_ARGS)
            page = browser.new_page(viewport={'width': 1360, 'height': 820})
            for engine in a.engines.split(','):
                fresh(page, a.port, engine)
                adapter = page.evaluate('H.adapter')
                print(json.dumps(dict(engine=engine, adapter=adapter)), flush=True)
                for move in a.moves.split(','):
                    cap = dict(at=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
                               machine='beast', dataset=a.dataset, scale=a.scale, move=move, engine=engine,
                               source=f'studio page log: input event to second animation frame after draw, '
                                      f'{a.channel} on {adapter.get("renderer", "?")} webgpu={adapter.get("webgpu")}',
                               adapter=adapter, runs=[], errors=[])
                    if engine == 'studio-rolled' and move in ('I4', 'I7'):
                        cap['fallback'] = 'detail: the month-by-area aggregate has no days or history, so this move asks the bridge'
                    for rep in range(a.reps):
                        try:
                            cap['runs'].append(run_move(page, a.port, engine, move))
                        except Exception as e:
                            cap['errors'].append(f'rep {rep + 1}: {str(e)[:300]}')
                            break
                    f = a.out / f'{a.dataset}-{a.scale}-{engine}-{move}.json'
                    f.write_text(json.dumps(cap), encoding='utf8')
                    ms = [round(r['ms'], 1) for r in cap['runs']]
                    print(f'{engine} {move} runs={ms} errors={cap["errors"][:1]}', flush=True)
            browser.close()
    finally:
        bridge.terminate()


if __name__ == '__main__':
    main()
