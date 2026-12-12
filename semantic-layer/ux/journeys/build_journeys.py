# SPDX-License-Identifier: Apache-2.0
"""Builds journeys.html (standalone) from journeys_app.html, dotflow.js, triage.js and journeys.json.

    python make_journeys.py && python build_journeys.py

bundle() is also used by ../embed.py to put the same viz into Studio's "Patient journeys" tab.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pagekit'))
import pagekit  # noqa: E402

def read(name):
    with open(os.path.join(HERE, name), encoding='utf-8') as f:
        return f.read()

def safe(js):
    return js.replace('</', '<\\/')

def bundle():
    """The three pieces Studio needs: engine, healthcare config, data (all script-safe)."""
    return safe(read('dotflow.js')), safe(read('triage.js')), safe(read('journeys.json'))

def main():
    eng, cfg, data = bundle()
    page = pagekit.fill(read('journeys_app.html'), {
        '/*UICOREJS*/': pagekit.ui_core(),
        '/*DOTFLOW*/': eng,
        '/*TRIAGE*/': cfg,
        '/*DATA*/': data,
    }, 'journeys_app.html')
    pagekit.write(os.path.join(HERE, 'journeys.html'), page)
    print('journeys.html', len(page), 'bytes')

if __name__ == '__main__':
    main()
