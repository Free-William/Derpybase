#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""An LMMS project file (.mmp or .mmpz) as Groovy rows.

    python3 from_lmms.py <project.mmpz> <song id> [volume]

The notes are the author's: every note of every unmuted track, at its place. The sounds are not: Groovy plays each
track on one of its own sounds of the same kind, because the author's instruments are LMMS's. What could not be kept
(notes off the sixteenth grid, notes longer than a bar, automation, effects) is counted in held.csv, beside the rows.
The project file itself is never copied: only the rows made from it are written."""
import csv, os, re, sys, zlib, statistics
import xml.etree.ElementTree as ET

TICKS, STEP, CHUNK = 192, 12, 32          # LMMS ticks in a bar, ticks in a sixteenth, steps in a Groovy pattern
NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
COLORS = ['#b8401f', '#9a5a00', '#7d6a00', '#2e7a3c', '#1f7a70', '#2a6f9e', '#4b3fd1', '#5b45c9', '#93378a', '#bd2f63', '#8a6d1f', '#5a6b2a']
DRUMS = [(r'kick|bassdrum|bd', 'kick_round'), (r'clap', 'clap_triple'), (r'rim|sidestick|wood|stick', 'cowbell'), (r'snare|snr', 'snare_soft'),
         (r'open|hat_o|ohh', 'hat_open'), (r'hat|hh', 'hat_closed'), (r'shak', 'shaker'), (r'crash|cymbal', 'crash'), (r'ride', 'ride'),
         (r'tom0?[12]|tom_?lo', 'tom_low'), (r'tom0?[34]', 'tom_mid'), (r'tom', 'tom_high'), (r'cowbell|bell', 'cowbell'), (r'conga|bongo', 'conga'), (r'tamb', 'tambourine')]
SOUND_NAMES = {'kick_round': 'Kick', 'clap_triple': 'Clap', 'cowbell': 'Wood', 'snare_soft': 'Snare', 'hat_open': 'Open hat', 'hat_closed': 'Hat', 'shaker': 'Shaker', 'crash': 'Crash',
               'ride': 'Ride', 'tom_low': 'Low tom', 'tom_mid': 'Mid tom', 'tom_high': 'High tom', 'conga': 'Conga', 'tambourine': 'Tambourine'}
SOUNDS = {'bass': ['bass_pluck', 'bass_buzz', 'bass_squelch'], 'chords': ['chord_chime', 'chord_glass', 'chord_bell'], 'lead': ['lead_mallet', 'lead_boop', 'lead_blip']}
TONES = {'drum': ['1', '0', '1', '4800', '0.7', '0', '', ''], 'bass': ['1', '0', '1', '1900', '0.7', '0', '0.005', '0.3'],
         'chords': ['1', '0', '1', '3000', '0.7', '0', '0.005', '1.4'], 'lead': ['1', '0', '1', '4800', '0.7', '0', '0.005', '0.6']}
COLS = {'channels': 'channel,name,kind,sound,color,poly,root,low,high,order,swing', 'tones': 'channel,rev,tune,decay,cutoff,resonance,drive,attack,release',
        'patterns': 'pattern,name,steps,color', 'notes': 'pattern,channel,step,pitch,velocity,semi,gate,chance,ratchet', 'tracks': 'track,group,height,order',
        'clips': 'clip,track,pattern,bar,bars,mute', 'strips': 'strip,name,kind,color,order,level,pan,mute,solo,low,mid,high', 'routes': 'from,to,kind,amount',
        'params': 'owner,param,value', 'held': 'what,count,says'}
EMPTY = {'inserts': 'strip,slot,unit,on', 'instruments': 'instrument,name,kind,channel', 'samples': 'sample,name,seconds,root,about', 'partials': 'sample,partial,kind,ratio,amp,decay,attack',
         'zones': 'instrument,zone,sample,low,high,start,end,gain', 'automation': 'owner,param,bar,value'}

GENERIC = re.compile(r'default|tripleoscillator|^track|preset|^lb302|^sfxr|^zynaddsubfx', re.I)
PART = re.compile(r'\b(hi|high|lo|low|mid|left|right|bg|var|\d+)\b|\.(ogg|wav|ds|flac)', re.I)
SWEEP = re.compile(r'woosh|whoosh|noise|sidechain|fade|rev env|riser|sweep', re.I)
NICE = {'drum': 'Drum', 'bass': 'Bass', 'chords': 'Keys', 'lead': 'Lead'}
def family(name):
    k = re.sub(r'[\s_\-]+', ' ', PART.sub(' ', re.sub(r'(\D)(\d+)', r'\1 \2', name.lower()))).strip()
    return k or name.lower()
import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("name_of()", "code/fork/modules/groovy/loft/songs/from_lmms")
def name_of(m): return NAMES[m % 12] + str(m // 12 - 1)
def num(x, d=0.0):
    try: return float(x)
    except (TypeError, ValueError): return d

def read(path):
    b = open(path, 'rb').read()
    return ET.fromstring(zlib.decompress(b[4:]) if path.endswith('z') else b)

def events(root):
    """every unmuted instrument track as (name, source, level, pan, [(tick, key, length, volume)])"""
    tc, out, held = root.find('song/trackcontainer'), [], {'muted': 0, 'automation': 0}
    def inst(t):
        it = t.find('instrumenttrack'); ins = it.find('instrument') if it is not None else None
        src = ''
        if ins is not None:
            a = ins.find('audiofileprocessor'); src = (a.get('src') if a is not None else '') or ins.get('name', '')
        return t.get('name', 'Track'), src, num(it.get('vol'), 100) / 100 if it is not None else 1, num(it.get('pan')) / 100 if it is not None else 0, int(num(it.get('basenote'), BASE)) if it is not None else BASE
    def clips(t): return [p for p in t if p.tag in ('pattern', 'midiclip')]
    # which numbering the file's keys use: older files call A4 key 57, newer ones 69 (MIDI's own). A track's base note
    # moves its notes: a base note an octave above the default plays everything an octave down
    bases = [int(num(i.get('basenote'), 57)) for i in root.iter('instrumenttrack')]
    BASE = 57 if sum(1 for b in bases if b == 57) > sum(1 for b in bases if b == 69) else 69; UP = 69 - BASE
    def notes(p, at, loop=None, until=None, base=None):
        ev = []
        for n in p.findall('note'):
            pos, ln = int(n.get('pos')), int(n.get('len'))
            one = (pos, int(n.get('key')) + UP + BASE - (base or BASE), ln if ln > 0 else STEP, num(n.get('vol'), 100))
            if loop:
                k = 0
                while at + k * loop + pos < until: ev.append((at + k * loop + pos,) + one[1:]); k += 1
            else: ev.append((at + pos,) + one[1:])
        return ev
    beats = [t for t in tc.findall('track') if t.get('type') == '1']
    inner = beats[0].find('bbtrack/trackcontainer') if beats and beats[0].find('bbtrack/trackcontainer') is not None else None
    inner_tracks = [t for t in inner.findall('track') if t.get('type') == '0'] if inner is not None else []
    for t in tc.findall('track'):
        if t.get('type') == '0':
            if t.get('muted') == '1': held['muted'] += 1; continue
            ev = []
            for p in clips(t):
                if p.get('muted') != '1': ev += notes(p, int(p.get('pos')), base=inst(t)[4])
            if ev: out.append(inst(t)[:4] + (ev,))
        elif t.get('type') in ('5', '6'): held['automation'] += 1
    for bi, bt in enumerate(beats):          # a beat track loops its inner patterns for as long as each of its clips lasts
        if bt.get('muted') == '1': held['muted'] += 1; continue
        places = [(int(c.get('pos')), int(c.get('len'))) for c in bt if c.tag in ('bbtco', 'bbclip', 'patternclip') and c.get('muted') != '1']
        pats = [(t, clips(t)[bi]) for t in inner_tracks if len(clips(t)) > bi and t.get('muted') != '1']
        def length(p):
            ns = p.findall('note'); last = max([int(n.get('pos')) + max(int(n.get('len')), 1) for n in ns] or [0])
            return max(int(p.get('steps') or 16) * STEP if p.get('type') == '0' else 0, -(-last // TICKS) * TICKS, TICKS)
        loop = max([length(p) for _, p in pats] or [TICKS])
        for t, p in pats:
            ev = []
            for at, ln in places: ev += notes(p, at, loop, at + ln, inst(t)[4])
            if ev:
                got = next((o for o in out if o[0] == t.get('name') and o[1] == inst(t)[1]), None)
                if got: got[4].extend(ev)
                else: out.append(inst(t)[:4] + (ev,))
    return out, held

def convert(path, song, outdir, volume=1):
    root = read(path); head = root.find('head'); bpm = round(num(head.get('bpm'), 120)); tracks, held = events(root)
    every = [e for t in tracks for e in t[4]]
    late, straight = sum(1 for e in every if e[0] % 24 == 16), sum(1 for e in every if e[0] % 24 == 12)
    swung = late > 4 * max(straight, 1)       # off-beat sixteenths played a triplet late: Groovy's swing at 67 says the same thing
    def step(tick):
        if swung and tick % 24 in (15, 16, 17): tick = tick - tick % 24 + 12
        return int(tick / STEP + 0.5)
    count = {'moved': 0, 'long': 0, 'same': 0, 'sweeps': 0}
    voices, ids = {}, set()
    for name, src, level, pan, ev in tracks:          # tracks of one family (Chords hi, Chords low; a part doubled to thicken it) are one voice
        key = family(name) if not GENERIC.search(name) else f'{name} #{len(voices)}'
        v = voices.setdefault(key, {'name': name.strip() or 'Track', 'src': src, 'level': level, 'pan': pan, 'ev': []}); v['ev'] += ev
    T = {t: [] for t in COLS}; order = 0; last = 0
    for key, v in voices.items():
        tag = (v['src'] + ' ' + v['name']).lower(); is_sample = bool(re.search(r'\.(ogg|wav|ds|flac)\b', v['src'].lower()))
        drum = next((s for rx, s in DRUMS if re.search(rx, tag)), None) if is_sample else None
        if is_sample and not drum and len({e[1] for e in v['ev']}) <= 2: drum = 'conga'
        one = len({e[1] for e in v['ev']}) == 1          # a synth held on one pitch is a drum or a sweep, whatever it is built from
        if not is_sample and one and SWEEP.search(v['name']): count['sweeps'] += 1; continue
        if not is_sample and one: drum = next((s for rx, s in DRUMS[:6] if re.search(rx, v['name'].lower())), None)
        order += 1; color = COLORS[(order - 1) % len(COLORS)]
        seen, notes = set(), []
        for tick, k, ln, vol in v['ev']:
            s = step(tick); moved = abs(s * STEP - tick) > 0 and not (swung and tick % 24 in (15, 16, 17))
            pitch = '' if drum else name_of(k)
            if (s, pitch) in seen: count['same'] += 1; continue
            seen.add((s, pitch)); count['moved'] += moved; gate = ln / STEP
            if gate > 16: count['long'] += 1
            notes.append((s, pitch, k, min(1, max(0.05, vol / 127)), min(16, max(0.1, round(gate, 2)))))
        if not notes: continue
        if drum: kind, sound, poly, root_, low, high = 'drum', drum, '0', '', '', ''
        else:
            ms = [n[2] for n in notes]; per = {}
            for n in notes: per[n[0]] = per.get(n[0], 0) + 1
            poly = '1' if max(per.values()) > 1 else '0'; med = statistics.median(ms)
            kind = 'bass' if med < 50 else 'chords' if poly == '1' else 'lead'
            sound = SOUNDS[kind][sum(1 for c in T['channels'] if c[2] == kind) % 3]
            root_, low, high = name_of(int(med)), name_of(min(ms)), name_of(max(ms))
        label = v['name']
        if is_sample or GENERIC.search(label) or kind == 'drum':          # a file name or a default name says nothing: name the voice for what it plays
            base = SOUND_NAMES.get(sound, NICE[kind]) if kind == 'drum' else NICE[kind]
            if kind == 'drum' and not is_sample and not GENERIC.search(label): base = family(label).title()
            n = sum(1 for c in T['channels'] if c[1].split(' #')[0] == base)
            label = base if not n else f'{base} #{n + 1}'
        else: label = family(label).title() if family(label) != label.lower() else label
        v['name'] = label; cid = re.sub(r'[^a-z0-9]+', '_', label.lower()).strip('_')[:18] or 'track'
        while cid in ids or cid == 'master': cid += 'x'
        ids.add(cid)
        T['channels'].append([cid, v['name'][:28], kind, sound, color, poly, root_, low, high, order, '1' if swung else '0'])
        T['tones'].append([cid] + TONES[kind]); T['tracks'].append([cid, 'master', 1, order])
        T['strips'].append([cid, v['name'][:28], 'channel', color, order, round(min(1, max(0.05, v['level'] * 0.8)), 2), round(max(-1, min(1, v['pan'])), 2), 0, 0, 0, 0, 0])
        T['routes'].append([cid, 'master', 'main', 1])
        chunks = {}
        for s, pitch, m, vel, gate in notes: chunks.setdefault(s // CHUNK, []).append((s % CHUNK, pitch, round(vel, 2), gate))
        made, run = {}, None
        for ci in sorted(chunks):
            body = tuple(sorted(chunks[ci])); pid = made.get(body)
            if not pid:
                pid = made[body] = f'{cid}_{len(made) + 1}'; T['patterns'].append([pid, f"{v['name'][:20]} {len(made)}", CHUNK, color])
                for st, pitch, vel, gate in body: T['notes'].append([pid, cid, st, pitch, vel, 0, gate, 1, 1])
            bar = ci * 2 + 1; last = max(last, bar + 1)
            if run and run[2] == pid and run[3] + run[4] == bar and run[4] + 2 <= 64: run[4] += 2
            else: run = [f'c{len(T["clips"]) + 1}', cid, pid, bar, 2, 0]; T['clips'].append(run)
    T['strips'].append(['master', 'Master', 'master', '#33333c', order + 1, 1, 0, 0, 0, 0, 0, 0])
    for p, val in [('bpm', bpm), ('swing', 67 if swung else 50), ('bars', last), ('loop', 0), ('loop_from', 1), ('loop_to', 4), ('humanize', 0), ('seed', 2026), ('volume', volume)]:
        T['params'].append(['song', p, val])
    fx = len(root.findall('.//effect'))
    T['held'] = [r for r in [
        ['sounds', len(T['channels']), "every track plays one of Groovy's own sounds of its kind, not the author's instrument"],
        ['moved', count['moved'], 'notes that sat off the sixteenth grid were moved to the nearest sixteenth'],
        ['swing', late if swung else 0, 'off-beat sixteenths played a triplet late are kept as swing at 67'],
        ['long', count['long'], 'notes longer than a bar were cut to a bar'],
        ['same', count['same'], 'notes doubled at one step and pitch were kept once'],
        ['sweeps', count['sweeps'], 'one-pitch sweeps, noise beds and sidechain control tracks were left out'],
        ['octaves', sum(1 for i in root.iter('instrument') if i.get('name') == 'zynaddsubfx'), "instruments with an octave setting of their own inside the patch may sound an octave from where they are written"],
        ['automation', held['automation'], 'automation tracks (moving dials) were left out'],
        ['effects', fx, "the author's effects were left out"],
        ['muted', held['muted'], 'muted tracks were left out']] if r[1]]
    os.makedirs(outdir, exist_ok=True)
    for t, cols in list(COLS.items()) + list(EMPTY.items()):
        with open(os.path.join(outdir, t + '.csv'), 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f, lineterminator='\n'); w.writerow(cols.split(',')); w.writerows(T.get(t, []))
    return {'song': song, 'bpm': bpm, 'bars': last, 'voices': len(T['channels']), 'patterns': len(T['patterns']), 'notes': len(T['notes']), 'clips': len(T['clips']), 'swung': swung, 'held': {r[0]: r[1] for r in T['held']}}

if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    here = os.path.dirname(os.path.abspath(__file__))
    print(convert(sys.argv[1], sys.argv[2], os.path.join(here, sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 1))
