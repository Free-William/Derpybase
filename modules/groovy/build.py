# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Groovy: build the one-file page from the rows.

    python3 modules/groovy/build.py            -> modules/groovy/groovy.html

Reads rows/*.csv (sounds, channels, tones, mixer, effects, patterns, notes, song), checks them and stops at the first
table with a problem, then writes groovy.html with everything inside it: the rows, Studio's feel layer
(semantic-layer/ux/feel/feel.js and feel.css, unchanged, with the theme rows it reads), FlowCore
(semantic-layer/ux/flow/core.js, unchanged, for the balls that travel through the beats) and Groovy's own script and
style. Groovy's sounds are feel.js's own voices: the voice section of feel.js is copied into the page verbatim and
wrapped so Groovy can route each voice through its mixer. If that section can't be found the build stops.

GROOVY_ROWS and GROOVY_OUT (environment) point the build at another rows folder or output file; the test uses them to
check that bad rows are refused.
"""
import csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FEEL = os.path.join(REPO, 'semantic-layer', 'ux', 'feel')
sys.path.insert(0, os.path.join(REPO, 'semantic-layer', 'ux', 'pagekit'))
import pagekit  # noqa: E402
sys.path.insert(0, FEEL)
import feel_rows as feel  # noqa: E402  (the feel tables and each look's CSS, shared with Studio)
ROWS = os.environ.get('GROOVY_ROWS') or os.path.join(HERE, 'rows')
OUT = os.environ.get('GROOVY_OUT') or os.path.join(HERE, 'groovy.html')

COLS = {
    'sounds': ['sound', 'name', 'kind', 'voice', 'hz', 'transpose', 'gain', 'decay', 'wave', 'about'],
    'channels': ['channel', 'name', 'kind', 'sound', 'color', 'poly', 'root', 'low', 'high', 'order', 'swing'],
    'tones': ['channel', 'rev', 'tune', 'decay', 'cutoff', 'resonance', 'drive', 'attack', 'release'],
    'mixer': ['channel', 'level', 'pan', 'mute', 'solo', 'echo', 'reverb'],
    'effects': ['unit', 'param', 'value', 'about'],
    'patterns': ['pattern', 'name', 'steps', 'color', 'div'],
    'notes': ['pattern', 'channel', 'step', 'pitch', 'velocity', 'semi', 'gate', 'chance', 'ratchet'],
    'song': ['order', 'pattern', 'bars', 'label', 'bpm'],
}
KINDS = {'drum', 'bass', 'chords', 'lead'}
WAVES = {'', 'sine', 'triangle', 'square', 'sawtooth'}
STEPS = {6, 8, 9, 12, 16, 18, 20, 24, 32, 36, 48}
DIVS = {3, 4, 5, 6, 8, 12}
EFFECTS = {('transport', 'bpm'): (40, 240), ('transport', 'swing'): (50, 75), ('echo', 'steps'): (1, 8),
           ('echo', 'feedback'): (0, .85), ('echo', 'tone'): (0, 1), ('reverb', 'seconds'): (.2, 5),
           ('groove', 'humanize'): (0, 1), ('groove', 'seed'): (1, 999999),
           ('song', 'loop'): (0, 1), ('song', 'from'): (1, 999), ('song', 'to'): (1, 999),
           ('master', 'level'): (0, 1), ('master', 'tone'): (0, 1), ('master', 'limit'): (-40, 0)}
# a channel's sound dials (tones.csv): tune in semitones, decay as a multiple of the voice's own, the tone filter's
# cutoff (Hz) and resonance (Q), drive 0..1, and attack and release in seconds for the melodic channels
TONES = {'tune': (-24, 24), 'decay': (.25, 4), 'cutoff': (60, 16000), 'resonance': (.5, 15), 'drive': (0, 1),
         'attack': (.001, .5), 'release': (.02, 3)}
# a step's dials besides velocity (notes.csv): pitch in semitones, gate length in steps (up to one bar of the pattern, at least 16), chance 0..1, ratchet 1..4
STEPDIALS = {'semi': (-12, 12, True), 'gate': (.1, 48, False), 'chance': (0, 1, False), 'ratchet': (1, 4, True)}
NOTE = re.compile(r'^([A-G])(#|b)?(-?\d)$')
SEMI = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def midi(name):
    m = NOTE.match(name or '')
    if not m:
        return None
    return 12 * (int(m.group(3)) + 1) + SEMI[m.group(1)] + {'#': 1, 'b': -1}.get(m.group(2) or '', 0)


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def read(name):
    path = os.path.join(ROWS, name + '.csv')
    with open(path, newline='', encoding='utf-8') as f:
        r = csv.DictReader(f)
        missing = [c for c in COLS[name] if c not in (r.fieldnames or [])]
        if missing:
            raise SystemExit('rows/%s.csv: missing column(s) %s' % (name, ', '.join(missing)))
        return [{c: (row.get(c) or '').strip() for c in COLS[name]} for row in r]


def voice_section(src):
    """feel.js's voices, copied verbatim, wrapped so Groovy gets VOICES and a way to set MOD (transpose, gain, decay,
    wave) around each call."""
    a, b = src.find('const noiseOf = new WeakMap();'), src.find('FEEL.voices = Object.keys(VOICES);')
    if a < 0 or b < a:
        raise SystemExit('feel.js: could not find its voice section (noiseOf ... FEEL.voices); Groovy reuses it as it is')
    code = src[a:b]
    if 'FEEL' in code or 'document' in code:
        raise SystemExit('feel.js: the voice section now reaches outside itself (FEEL or document); check the extract')
    return code


def check(T, voices):
    """Every problem in the rows, as plain sentences. Empty means the rows make a song."""
    bad = []
    def uniq(t, key):
        seen = set()
        for i, r in enumerate(T[t]):
            k = tuple(r[c] for c in key)
            if not all(k):
                bad.append('%s row %d: %s is empty' % (t, i + 2, '/'.join(key)))
            if k in seen:
                bad.append('%s row %d: %s %s appears twice' % (t, i + 2, '/'.join(key), '/'.join(k)))
            seen.add(k)
    for t, key in [('sounds', ['sound']), ('channels', ['channel']), ('mixer', ['channel']), ('effects', ['unit', 'param']),
                   ('patterns', ['pattern']), ('song', ['order'])]:
        uniq(t, key)
    snd = {r['sound']: r for r in T['sounds']}
    chan = {r['channel']: r for r in T['channels']}
    pats = {r['pattern']: r for r in T['patterns']}
    for r in T['sounds']:
        if r['voice'] not in voices:
            bad.append('sound %s: voice %r is not one of feel.js\'s voices' % (r['sound'], r['voice']))
        if r['kind'] not in KINDS:
            bad.append('sound %s: kind %r is not drum, bass, chords or lead' % (r['sound'], r['kind']))
        if r['wave'] not in WAVES:
            bad.append('sound %s: wave %r is not a Web Audio wave' % (r['sound'], r['wave']))
        if r['kind'] == 'drum' and not (num(r['hz']) or 0) > 0:
            bad.append('sound %s: a drum needs its pitch in hz' % r['sound'])
        for c in ('transpose', 'gain', 'decay'):
            if num(r[c]) is None:
                bad.append('sound %s: %s is not a number' % (r['sound'], c))
    for r in T['channels']:
        if r['sound'] not in snd:
            bad.append('channel %s: sound %r is not in sounds.csv' % (r['channel'], r['sound']))
        elif snd[r['sound']]['kind'] != r['kind']:
            bad.append('channel %s: is %s but its sound %s is %s' % (r['channel'], r['kind'], r['sound'], snd[r['sound']]['kind']))
        if r['swing'] not in ('0', '1'):
            bad.append('channel %s: swing must be 1 (follows the swing) or 0 (stays straight)' % r['channel'])
        if not re.match(r'^#[0-9a-fA-F]{6}$', r['color']):
            bad.append('channel %s: colour %r is not #rrggbb' % (r['channel'], r['color']))
        if r['kind'] != 'drum':
            lo, hi, root = midi(r['low']), midi(r['high']), midi(r['root'])
            if None in (lo, hi, root) or not lo <= root <= hi:
                bad.append('channel %s: root, low and high must be notes like A2 with low <= root <= high' % r['channel'])
    for r in T['mixer']:
        if r['channel'] not in chan:
            bad.append('mixer: channel %r is not in channels.csv' % r['channel'])
        for c, lo, hi in [('level', 0, 1), ('pan', -1, 1), ('mute', 0, 1), ('solo', 0, 1), ('echo', 0, 1), ('reverb', 0, 1)]:
            v = num(r[c])
            if v is None or not lo <= v <= hi:
                bad.append('mixer %s: %s must be between %g and %g' % (r['channel'], c, lo, hi))
    for c in chan:
        if c not in {r['channel'] for r in T['mixer']}:
            bad.append('channel %s has no mixer row' % c)
    revs = set()
    for i, r in enumerate(T['tones']):
        where = 'tones row %d' % (i + 2)
        c = chan.get(r['channel'])
        if not c:
            bad.append('%s: channel %r is not in channels.csv' % (where, r['channel'])); continue
        rv = num(r['rev'])
        if rv is None or rv != int(rv) or rv < 1 or (r['channel'], rv) in revs:
            bad.append('%s: rev must be a whole number from 1, once per channel' % where)
        revs.add((r['channel'], rv))
        for k, (lo, hi) in TONES.items():
            if k in ('attack', 'release') and c['kind'] == 'drum':
                if r[k]:
                    bad.append('%s: %s is a drum, so it has no %s' % (where, c['channel'], k))
                continue
            v = num(r[k])
            if v is None or not lo <= v <= hi:
                bad.append('%s: %s must be between %g and %g' % (where, k, lo, hi))
    for c in chan:
        if c not in {r['channel'] for r in T['tones']}:
            bad.append('channel %s has no tones row' % c)
    for r in T['effects']:
        k = (r['unit'], r['param'])
        if k not in EFFECTS:
            bad.append('effects: %s %s is not a setting Groovy knows' % k)
        else:
            v, (lo, hi) = num(r['value']), EFFECTS[k]
            if v is None or not lo <= v <= hi or (k == ('groove', 'seed') and v != int(v)):
                bad.append('effects: %s %s must be between %g and %g' % (k + (lo, hi)))
    for k in EFFECTS:
        if k not in {(r['unit'], r['param']) for r in T['effects']}:
            bad.append('effects: no row for %s %s' % k)
    for r in T['patterns']:
        if num(r['steps']) not in STEPS:
            bad.append('pattern %s: steps must be one of %s' % (r['pattern'], ', '.join(map(str, sorted(STEPS)))))
        dv = num(r.get('div') or '4')
        if dv not in DIVS:
            bad.append('pattern %s: div must be one of %s' % (r['pattern'], ', '.join(map(str, sorted(DIVS)))))
        if not re.match(r'^#[0-9a-fA-F]{6}$', r['color']):
            bad.append('pattern %s: colour %r is not #rrggbb' % (r['pattern'], r['color']))
    seen = set()
    for i, r in enumerate(T['notes']):
        where = 'notes row %d' % (i + 2)
        p, c = pats.get(r['pattern']), chan.get(r['channel'])
        if not p:
            bad.append('%s: pattern %r is not in patterns.csv' % (where, r['pattern'])); continue
        if not c:
            bad.append('%s: channel %r is not in channels.csv' % (where, r['channel'])); continue
        s = num(r['step'])
        if s is None or s != int(s) or not 0 <= s < num(p['steps']):
            bad.append('%s: step %r is outside pattern %s (0 to %d)' % (where, r['step'], p['pattern'], num(p['steps']) - 1))
        v = num(r['velocity'])
        if v is None or not 0 < v <= 1:
            bad.append('%s: velocity must be above 0 and at most 1' % where)
        for k, (lo, hi, whole) in STEPDIALS.items():
            hi = max(16, num(p['steps']) or 16) if k == 'gate' else hi
            v = num(r[k])
            if v is None or not lo <= v <= hi or (whole and v != int(v)):
                bad.append('%s: %s must be %s from %g to %g' % (where, k, 'a whole number' if whole else 'a number', lo, hi))
        if c['kind'] == 'drum':
            if r['pitch']:
                bad.append('%s: %s is a drum, so its notes have no pitch' % (where, c['channel']))
        else:
            m = midi(r['pitch'])
            if m is None or not midi(c['low']) <= m <= midi(c['high']):
                bad.append('%s: pitch %r is not a note between %s and %s' % (where, r['pitch'], c['low'], c['high']))
        k = (r['pattern'], r['channel'], r['step'], r['pitch'] if c['poly'] == '1' else '')
        if k in seen:
            bad.append('%s: %s already has a note at step %s in %s' % (where, c['channel'], r['step'], r['pattern']))
        seen.add(k)
    for r in T['song']:
        if r['pattern'] not in pats:
            bad.append('song section %s: pattern %r is not in patterns.csv' % (r['order'], r['pattern']))
        n = num(r['bars'])
        if n is None or n != int(n) or not 1 <= n <= 64:
            bad.append('song section %s: bars must be a whole number from 1 to 64' % r['order'])
        if r.get('bpm', '') != '':
            bv = num(r['bpm'])
            if bv is None or not 40 <= bv <= 240:
                bad.append('song section %s: bpm must be empty or between 40 and 240' % r['order'])
    fx = {(r['unit'], r['param']): num(r['value']) for r in T['effects']}
    lf, lt = fx.get(('song', 'from')), fx.get(('song', 'to'))
    if lf is not None and lt is not None and (lf != int(lf) or lt != int(lt) or lf > lt):
        bad.append('effects: the song loop runs from bar %s to bar %s; they must be whole bars with from <= to' % (lf, lt))
    if not T['song']:
        bad.append('song: it needs at least one section')
    if not T['patterns']:
        bad.append('patterns: it needs at least one pattern')
    return bad


def main():
    T = {t: read(t) for t in COLS}
    feel_js = open(os.path.join(FEEL, 'feel.js'), encoding='utf-8').read()
    vcode = voice_section(feel_js)
    voices = re.findall(r'^\s{2}([a-z]+):\s*\(C, o, t', vcode, flags=re.M)
    bad = check(T, set(voices))
    if bad:
        print('Groovy: the rows have %d problem(s); nothing was written.' % len(bad))
        for b in bad:
            print('  - ' + b)
        sys.exit(1)
    feel_rows = feel.tables()
    look_css = feel.look_css(feel_rows['looks'])
    js = lambda o: pagekit.js(o, ensure_ascii=False)
    safe = pagekit.script
    page = open(os.path.join(HERE, 'page.html'), encoding='utf-8').read()
    parts = {
        '/*FEELCSS*/': open(os.path.join(FEEL, 'feel.css'), encoding='utf-8').read().replace('/*FEELLOOKS*/', look_css),
        '/*GROOVYCSS*/': open(os.path.join(HERE, 'groovy.css'), encoding='utf-8').read(),
        '/*FEELJS*/': 'window.FEEL_ROWS=' + js(feel_rows) + ';\n' + safe(feel_js),
        '/*VOICES*/': '// feel.js\'s voice section, copied verbatim by build.py\nwindow.GROOVY_VOICES=(function(){\n' + safe(vcode)
                      + '\nreturn {voices: VOICES, names: Object.keys(VOICES), mod: m => { MOD = m; }};\n})();',
        '/*FLOWCORE*/': '// FlowCore (semantic-layer/ux/flow/core.js), unchanged: the balls in motion ride its whereAt\n' + safe(open(os.path.join(REPO, 'semantic-layer', 'ux', 'flow', 'core.js'), encoding='utf-8').read()),
        '/*ROWS*/': 'window.GROOVY_COLS=' + js(COLS) + ';\nwindow.GROOVY_ROWS=' + js(T) + ';',
        '/*MXL*/': '// musicxml.js: sheet music and MIDI files in, MusicXML out\n' + safe(open(os.path.join(HERE, 'musicxml.js'), encoding='utf-8').read()),
        '/*GROOVYJS*/': safe(open(os.path.join(HERE, 'groovy.js'), encoding='utf-8').read()),
    }
    page = pagekit.fill(page, parts, 'page.html')
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    # ToyView: the portable player (toyview.src.js) with the voices and the shipped rows inside, one file for the
    # Tableau and Power BI plugins. It is written only for the real rows, not for the test's bad-row builds.
    if not os.environ.get('GROOVY_OUT'):
        tv = ('// SPDX-License-Identifier: Apache-2.0\n// Built by modules/groovy/build.py from toyview.src.js, feel.js\'s voice section '
              'and rows/*.csv. Do not edit; edit those.\n(function(root){\n"use strict";\nconst VX=(function(){\n' + vcode
              + '\nreturn {voices: VOICES, names: Object.keys(VOICES), mod: m => { MOD = m; }};\n})();\nconst SHIPPED=' + js(T)
              + ';\nconst ToyView=(function(){\n' + open(os.path.join(HERE, 'toyview.src.js'), encoding='utf-8').read()
              + '\n})();\nif (typeof module === "object" && module.exports) module.exports = ToyView; else root.ToyView = ToyView;\n'
              '})(typeof window !== "undefined" ? window : this);\n')
        assert 'innerHTML' not in tv and 'outerHTML' not in tv and 'insertAdjacentHTML' not in tv, 'toyview.js must not use innerHTML'
        with open(os.path.join(HERE, 'toyview.js'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(tv)
    print('Groovy: wrote %s (%d KB) from %s' % (os.path.relpath(OUT, REPO) if OUT.startswith(REPO) else OUT, len(page) // 1024,
          ', '.join('%d %s' % (len(T[t]), t) for t in COLS)))


if __name__ == '__main__':
    main()
