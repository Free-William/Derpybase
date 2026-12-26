# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Groovy: how its first rows were made (run once; the rows are edited by hand and by the page after that).

    python3 modules/groovy/loft/seed.py            -> modules/groovy/loft/rows/*.csv

It reads Groovy's own rows (../rows) and writes the studio's tables beside them: two more channels played by sampler
instruments, two more patterns, a 32-bar arrangement of clips, a mixer of strips with group and send buses joined by
route rows, insert effects, instruments whose samples are recipes of partials, a tall table of every dial's value and
the control rows the panels are drawn from. Running it again overwrites hand edits, so it refuses unless --force.
Since 2026-12-16 the studio's rows live in rows/objects.csv (team/proposals/groovy-objects/convert.py); this is history.
"""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(os.path.dirname(HERE), 'rows')
OUT = os.path.join(HERE, 'rows')


def base(name):
    with open(os.path.join(BASE, name + '.csv'), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write(name, cols, rows):
    with open(os.path.join(OUT, name + '.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(cols)
        for r in rows:
            w.writerow([r[c] if isinstance(r, dict) else r[i] for i, c in enumerate(cols)])
    print('  %-12s %d rows' % (name, len(rows)))


def main():
    if os.path.exists(os.path.join(OUT, 'clips.csv')) and '--force' not in sys.argv:
        raise SystemExit('rows/ already holds the studio\'s rows; --force overwrites them (and any edits made by hand)')
    os.makedirs(OUT, exist_ok=True)
    notes, mixer = base('notes'), {r['channel']: r for r in base('mixer')}
    chan = base('channels')

    # ---- two more channels, played by sampler instruments (no feel.js voice, so sound is blank)
    write('channels', ['channel', 'name', 'kind', 'sound', 'color', 'poly', 'root', 'low', 'high', 'order', 'swing'], [
        ['keys', 'Keys', 'chords', '', '#0f7a8c', 1, 'A4', 'C3', 'C6', 10, 1],
        ['pad', 'Pad', 'chords', '', '#6a5a2c', 1, 'A3', 'C3', 'C5', 11, 0]])

    # ---- two more patterns, and notes for the new channels in every pattern
    write('patterns', ['pattern', 'name', 'steps', 'color'], [['drop', 'Drop', 16, '#bd2f63'], ['outro', 'Outro', 16, '#22689e']])
    N = []
    def take(src, dst, chans):
        for r in notes:
            if r['pattern'] == src and r['channel'] in chans:
                N.append(dict(r, pattern=dst))
    take('groove', 'drop', {'kick', 'snare', 'hat', 'bass', 'chords'})
    take('lift', 'drop', {'clap', 'ohat'})
    take('break', 'drop', {'shaker'})
    take('intro', 'outro', {'kick', 'hat', 'shaker', 'bass', 'chords'})
    def note(p, c, step, pitch, vel, gate=1, chance=1, ratchet=1):
        N.append({'pattern': p, 'channel': c, 'step': step, 'pitch': pitch, 'velocity': vel, 'semi': 0, 'gate': gate, 'chance': chance, 'ratchet': ratchet})
    for s, p in [(0, 'E5'), (2, 'G5'), (3, 'A5'), (6, 'E5'), (8, 'C5'), (10, 'D5'), (11, 'E5'), (14, 'A4'), (15, 'C5')]:
        note('drop', 'lead', s, p, .8 if s % 4 == 0 else .62, 1.5)
    for s in (13, 14, 15):
        note('drop', 'snare', s, '', .45 + .1 * (s - 12), 1, 1, 2 if s == 15 else 1)
    AM, F, C, G = ['A', 'C', 'E'], ['F', 'A', 'C'], ['C', 'E', 'G'], ['G', 'B', 'D']
    HARM = {'intro': (AM, F), 'groove': (AM, F), 'drop': (AM, F), 'outro': (AM, F), 'break': (AM, F), 'lift': (C, G)}
    def voiced(tri, octv):  # a triad as rising notes from the given octave
        out, o, last = [], octv, -1
        for n in tri:
            i = 'CDEFGAB'.index(n)
            if i < last:
                o += 1
            last = i
            out.append('%s%d' % (n, o))
        return out
    for p, (h1, h2) in HARM.items():
        # pad: the chord held for half a bar, twice
        if p != 'groove':
            for half, tri in ((0, h1), (8, h2)):
                for n in voiced(tri, 3):
                    note(p, 'pad', half, n, .5, 7.5)
        # keys: an arpeggio in eighths; sparser at the edges of the song, and a chance on the off notes
        if p in ('groove', 'lift', 'drop', 'outro'):
            for half, tri in ((0, h1), (8, h2)):
                v = voiced(tri, 4)
                order = [v[0], v[1], v[2], v[1]]
                for k in range(4):
                    if p == 'outro' and k % 2:
                        continue
                    note(p, 'keys', half + 2 * k, order[k], .72 if k == 0 else .55, 1.6, 1 if k % 2 == 0 else .85)
            if p == 'drop':
                for s in (3, 7, 11, 15):
                    note(p, 'keys', s, voiced(h1 if s < 8 else h2, 5)[0], .4, 1, .6)
    write('notes', ['pattern', 'channel', 'step', 'pitch', 'velocity', 'semi', 'gate', 'chance', 'ratchet'], N)

    # ---- the arrangement: a clip is one track playing one pattern for some bars
    SECT = [('intro', 1, 4), ('groove', 5, 8), ('lift', 13, 4), ('break', 17, 4), ('drop', 21, 8), ('outro', 29, 4)]
    PLAN = {  # which sections each track plays (x = plays its section's pattern)
        'kick': 'xxx.xx', 'snare': '.xx.x.', 'clap': '.hxxx.', 'hat': 'xxx.xx', 'ohat': '..x.x.', 'shaker': 'x..xxx',
        'bass': 'xxxxxx', 'chords': 'xxxxxx', 'lead': '..xxx.', 'keys': '.xx.xx', 'pad': 'x.xxxx'}
    clips = []
    order = [c['channel'] for c in sorted(chan, key=lambda r: int(r['order']))] + ['keys', 'pad']
    for t in order:
        for (p, bar, bars), flag in zip(SECT, PLAN[t]):
            if flag == '.':
                continue
            if flag == 'h':  # the second half of the section only
                bar, bars = bar + bars // 2, bars // 2
            clips.append(['c%02d' % (len(clips) + 1), t, p, bar, bars, 0])
    write('clips', ['clip', 'track', 'pattern', 'bar', 'bars', 'mute'], clips)
    GROUP = {'bass': 'master'}
    drums = [c['channel'] for c in chan if c['kind'] == 'drum']
    write('tracks', ['track', 'group', 'height', 'order'], [[t, 'drums' if t in drums else GROUP.get(t, 'music'), 1, i + 1] for i, t in enumerate(order)])

    # ---- the mixer: one strip per channel and per bus, joined by route rows
    strips, routes = [], []
    lvl = dict({c: mixer[c] for c in mixer}, keys={'level': .62, 'pan': .25, 'echo': .3, 'reverb': .3}, pad={'level': .5, 'pan': -.15, 'echo': 0, 'reverb': .5})
    names = {c['channel']: (c['name'], c['color']) for c in chan}
    names.update(keys=('Keys', '#0f7a8c'), pad=('Pad', '#6a5a2c'))
    for i, t in enumerate(order):
        m = lvl[t]
        strips.append([t, names[t][0], 'channel', names[t][1], i + 1, m['level'], m['pan'], 0, 0, 0, 0, 0])
        routes.append([t, 'drums' if t in drums else GROUP.get(t, 'music'), 'main', 1])
        for bus, col in (('echo', 'echo'), ('room', 'reverb')):
            if float(m[col]) > 0:
                routes.append([t, bus, 'send', m[col]])
    for j, (b, n, k, col, level) in enumerate([('drums', 'Drums', 'group', '#8a4a1c', .9), ('music', 'Music', 'group', '#5b45c9', .85),
                                               ('echo', 'Echo', 'send', '#1d7468', .7), ('room', 'Room', 'send', '#22689e', .7), ('master', 'Master', 'master', '#33333c', .85)]):
        strips.append([b, n, k, col, 20 + j, level, 0, 0, 0, 0, 0, 0])
        if b != 'master':
            routes.append([b, 'master', 'main', 1])
    write('strips', ['strip', 'name', 'kind', 'color', 'order', 'level', 'pan', 'mute', 'solo', 'low', 'mid', 'high'], strips)
    write('routes', ['from', 'to', 'kind', 'amount'], routes)

    # ---- insert effects: a strip's chain is rows; what each unit can do is the units table
    write('units', ['unit', 'name', 'about'], [
        ['drive', 'Drive', 'Pushes the sound into a soft curve: denser and hotter'],
        ['filter', 'Filter', 'Lets the lows, the highs or a band through'],
        ['chorus', 'Chorus', 'A second, slowly wandering copy that thickens the sound'],
        ['delay', 'Echo', 'Repeats that follow the tempo, each one darker'],
        ['reverb', 'Room', 'The ring of a room'],
        ['limit', 'Limiter', 'Holds the loudest peaks down']])
    ins = [('drums', 1, 'drive', 1), ('bass', 1, 'filter', 1), ('keys', 1, 'chorus', 1), ('keys', 2, 'delay', 1), ('pad', 1, 'chorus', 1),
           ('pad', 2, 'reverb', 0), ('echo', 1, 'delay', 1), ('room', 1, 'reverb', 1), ('master', 1, 'limit', 1)]
    write('inserts', ['strip', 'slot', 'unit', 'on'], ins)
    UNITP = {'drive': {'amount': .18, 'tone': 9000}, 'filter': {'type': 0, 'cutoff': 1900, 'res': .9},
             'chorus': {'rate': .6, 'depth': .35, 'mix': .4}, 'delay': {'steps': 3, 'feedback': .38, 'tone': 3200, 'mix': .3},
             'reverb': {'seconds': 1.8, 'mix': .35}, 'limit': {'threshold': -14, 'release': .25}}
    P = [['song', 'bpm', 100], ['song', 'swing', 56], ['song', 'bars', 32], ['song', 'loop', 0], ['song', 'loop_from', 21], ['song', 'loop_to', 28],
         ['song', 'humanize', .25], ['song', 'seed', 2026], ['song', 'volume', .85]]
    for s, slot, u, _on in ins:
        for k, v in UNITP[u].items():
            if s in ('echo', 'room') and k == 'mix':
                v = 1  # a send bus is all effect
            P.append(['%s#%d' % (s, slot), k, v])

    # ---- instruments: a sampler whose samples are recipes of partials, mapped to keys by zone rows
    write('instruments', ['instrument', 'name', 'kind', 'channel'], [['keys', 'Tine keys', 'sampler', 'keys'], ['pad', 'Glass pad', 'sampler', 'pad']])
    write('samples', ['sample', 'name', 'seconds', 'root', 'about'], [
        ['tine_low', 'Tine, low', 2.6, 'C3', 'A struck bar: a round tone, a soft octave and a quick bright ping'],
        ['tine_high', 'Tine, high', 2.2, 'C5', 'The same bar higher up, with less ping'],
        ['glass', 'Glass', 4, 'C4', 'Five slow partials, each with a twin a little sharp, so it shimmers'],
        ['breath', 'Breath', 4, 'C4', 'A band of noise around the note with a slow swell']])
    part = []
    for s, rows in {
        'tine_low': [('sine', 1, 1, .9, .002), ('sine', 2, .32, .55, .002), ('sine', 3, .1, .3, .002), ('sine', 7.03, .16, .07, .001), ('sine', 14.1, .1, .04, .001), ('noise', 9, .05, .015, .001)],
        'tine_high': [('sine', 1, 1, .7, .002), ('sine', 2, .22, .4, .002), ('sine', 4.02, .08, .12, .001), ('sine', 9.1, .05, .03, .001)],
        'glass': [('sine', 1, .7, 3.2, .5), ('sine', 1.004, .7, 3.2, .7), ('sine', 2, .3, 2.6, .6), ('sine', 2.007, .3, 2.6, .9), ('sine', 3, .16, 2, .8), ('sine', 4.01, .08, 1.6, 1), ('sine', 5, .05, 1.2, 1.1)],
        'breath': [('noise', 1, .5, 3, 1.2), ('noise', 2, .22, 2.4, 1.4), ('sine', 1, .12, 3, 1)],
    }.items():
        for i, (kind, ratio, amp, decay, attack) in enumerate(rows):
            part.append([s, i + 1, kind, ratio, amp, decay, attack])
    write('partials', ['sample', 'partial', 'kind', 'ratio', 'amp', 'decay', 'attack'], part)
    write('zones', ['instrument', 'zone', 'sample', 'low', 'high', 'start', 'end', 'gain'], [
        ['keys', 1, 'tine_low', 'C1', 'B3', 0, 1, 1], ['keys', 2, 'tine_high', 'C4', 'C8', 0, 1, 1],
        ['pad', 1, 'glass', 'C1', 'C8', 0, 1, 1], ['pad', 2, 'breath', 'C1', 'C8', 0, 1, .5]])
    SAMP = {'keys': dict(transpose=0, tune=0, p_env=0, p_a=.001, p_d=.08, p_s=0, p_r=.1, p_lfo=0, f_type=0, cutoff=5200, res=1.2, f_env=1.2, f_a=.001, f_d=.35, f_s=.2, f_r=.4,
                         f_vel=.5, f_lfo=0, f_key=.4, drive=.1, gain=.9, a_a=.002, a_d=.9, a_s=.35, a_r=.5, a_vel=.7, a_lfo=.12, l_wave=0, l_rate=5.2, l_delay=.25, voices=8),
            'pad': dict(transpose=0, tune=6, p_env=0, p_a=.001, p_d=.2, p_s=0, p_r=.1, p_lfo=.08, f_type=0, cutoff=2400, res=.8, f_env=.8, f_a=.9, f_d=1.5, f_s=.6, f_r=1.2,
                        f_vel=.2, f_lfo=.5, f_key=.2, drive=0, gain=.8, a_a=.6, a_d=1, a_s=.85, a_r=1.6, a_vel=.3, a_lfo=0, l_wave=1, l_rate=.35, l_delay=0, voices=8)}
    for inst, d in SAMP.items():
        for k, v in d.items():
            P.append([inst, k, v])
    write('params', ['owner', 'param', 'value'], P)

    # ---- controls: every dial on every panel is a row (kind, range, curve, words); the panels are drawn from these
    C = []
    def ctl(panel, section, param, kind, label, lo, hi, step, unit, curve, tip, options=''):
        C.append([panel, section, param, kind, label, lo, hi, step, unit, curve, options, tip, len(C) + 1])
    adsr = lambda sec, pre, what: [ctl('sampler', sec, pre + k, 'fader', k[-1].upper(), lo, hi, .001, 's' if k[-1] != 's' else '', 'log' if k[-1] != 's' else 'lin',
                                       '%s %s' % (what, {'a': 'attack: how long it takes to arrive', 'd': 'decay: how long it takes to settle', 's': 'sustain: where it settles while the key is held', 'r': 'release: how long it takes to leave'}[k[-1]]))
                                   for k, lo, hi in (('_a', .001, 4), ('_d', .01, 4), ('_s', 0, 1), ('_r', .01, 6))]
    ctl('sampler', 'pitch', 'transpose', 'knob', 'Transpose', -24, 24, 1, 'st', 'lin', 'Moves every key up or down by semitones')
    ctl('sampler', 'pitch', 'tune', 'knob', 'Tune', -100, 100, 1, 'ct', 'lin', 'Fine tuning, in hundredths of a semitone')
    adsr('pitch', 'p', 'Pitch')
    ctl('sampler', 'pitch', 'p_env', 'knob', 'Env', -24, 24, .5, 'st', 'lin', 'How far the pitch envelope bends each note')
    ctl('sampler', 'pitch', 'p_lfo', 'knob', 'LFO', 0, 12, .01, 'st', 'lin', 'How far the wobble moves the pitch')
    ctl('sampler', 'filter', 'f_type', 'select', 'Shape', 0, 2, 1, '', 'lin', 'Which part of the sound the filter lets through', 'Low pass|High pass|Band pass')
    ctl('sampler', 'filter', 'cutoff', 'knob', 'Cutoff', 40, 16000, 1, 'Hz', 'log', 'Where the filter starts to close')
    ctl('sampler', 'filter', 'res', 'knob', 'Res', .5, 15, .1, '', 'log', 'A ringing peak at the cutoff')
    adsr('filter', 'f', 'Filter')
    ctl('sampler', 'filter', 'f_env', 'knob', 'Env', -5, 5, .1, 'oct', 'lin', 'How many octaves the filter envelope opens (or closes) the cutoff')
    ctl('sampler', 'filter', 'f_vel', 'knob', 'Vel', 0, 1, .01, '', 'lin', 'Harder notes open the filter more')
    ctl('sampler', 'filter', 'f_lfo', 'knob', 'LFO', 0, 3, .01, 'oct', 'lin', 'How far the wobble moves the cutoff')
    ctl('sampler', 'filter', 'f_key', 'knob', 'Key', 0, 1, .01, '', 'lin', 'Higher keys open the filter more')
    ctl('sampler', 'filter', 'drive', 'knob', 'Drive', 0, 1, .01, '', 'lin', 'Pushes the note into a soft curve before the filter')
    ctl('sampler', 'amp', 'gain', 'knob', 'Gain', 0, 1.5, .01, '', 'lin', 'How loud the instrument is before its mixer strip')
    adsr('amp', 'a', 'Loudness')
    ctl('sampler', 'amp', 'a_vel', 'knob', 'Vel', 0, 1, .01, '', 'lin', 'How much a harder note is louder')
    ctl('sampler', 'amp', 'a_lfo', 'knob', 'LFO', 0, 1, .01, '', 'lin', 'How deep the wobble moves the loudness')
    ctl('sampler', 'lfo', 'l_wave', 'select', 'Wave', 0, 3, 1, '', 'lin', 'The shape of the wobble', 'Sine|Triangle|Square|Saw')
    ctl('sampler', 'lfo', 'l_rate', 'knob', 'Rate', .05, 20, .01, 'Hz', 'log', 'How fast the wobble goes')
    ctl('sampler', 'lfo', 'l_delay', 'knob', 'Delay', 0, 2, .01, 's', 'lin', 'How long a note is held before the wobble fades in')
    ctl('sampler', 'master', 'voices', 'knob', 'Voices', 1, 16, 1, '', 'lin', 'How many notes can sound at once; the oldest gives way')
    ctl('unit:drive', '', 'amount', 'knob', 'Amount', 0, 1, .01, '', 'lin', 'How hard the sound is pushed')
    ctl('unit:drive', '', 'tone', 'knob', 'Tone', 500, 16000, 1, 'Hz', 'log', 'A low-pass after the drive')
    ctl('unit:filter', '', 'type', 'select', 'Shape', 0, 2, 1, '', 'lin', 'Which part of the sound the filter lets through', 'Low pass|High pass|Band pass')
    ctl('unit:filter', '', 'cutoff', 'knob', 'Cutoff', 40, 16000, 1, 'Hz', 'log', 'Where the filter starts to close')
    ctl('unit:filter', '', 'res', 'knob', 'Res', .5, 15, .1, '', 'log', 'A ringing peak at the cutoff')
    ctl('unit:chorus', '', 'rate', 'knob', 'Speed', .05, 5, .01, 'Hz', 'log', 'How fast the copy wanders')
    ctl('unit:chorus', '', 'depth', 'knob', 'Depth', 0, 1, .01, '', 'lin', 'How far the copy wanders')
    ctl('unit:chorus', '', 'mix', 'knob', 'Mix', 0, 1, .01, '', 'lin', 'How much of the copy you hear')
    ctl('unit:delay', '', 'steps', 'knob', 'Time', 1, 8, 1, 'steps', 'lin', 'Echo time in sixteenth steps, so it follows the tempo')
    ctl('unit:delay', '', 'feedback', 'knob', 'Repeats', 0, .85, .01, '', 'lin', 'How much of each echo comes back')
    ctl('unit:delay', '', 'tone', 'knob', 'Tone', 300, 12000, 1, 'Hz', 'log', 'Each repeat gets darker below this')
    ctl('unit:delay', '', 'mix', 'knob', 'Mix', 0, 1, .01, '', 'lin', 'How much echo you hear beside the sound')
    ctl('unit:reverb', '', 'seconds', 'knob', 'Size', .2, 5, .1, 's', 'lin', 'How long the room rings')
    ctl('unit:reverb', '', 'mix', 'knob', 'Mix', 0, 1, .01, '', 'lin', 'How much room you hear beside the sound')
    ctl('unit:limit', '', 'threshold', 'knob', 'Ceiling', -40, 0, .5, 'dB', 'lin', 'Peaks above this are held down')
    ctl('unit:limit', '', 'release', 'knob', 'Let go', .02, 1, .01, 's', 'log', 'How quickly it lets go again')
    for k, label, lo, hi, unit, tip in (('level', 'Level', 0, 1, '', 'How loud this strip is'), ('pan', 'Pan', -1, 1, '', 'Left to right'),
                                        ('low', 'Low', -12, 12, 'dB', 'Lifts or cuts the lows (below 200 Hz)'), ('mid', 'Mid', -12, 12, 'dB', 'Lifts or cuts the middle (around 1 kHz)'),
                                        ('high', 'High', -12, 12, 'dB', 'Lifts or cuts the highs (above 5 kHz)')):
        ctl('strip', '', k, 'fader' if k == 'level' else 'knob', label, lo, hi, .01 if hi == 1 else .5, unit, 'lin', tip)
    ctl('route', '', 'amount', 'knob', 'Send', 0, 1, .01, '', 'lin', 'How much of this strip goes down this route')
    ctl('song', '', 'bpm', 'number', 'Tempo', 40, 240, 1, 'bpm', 'lin', 'Beats a minute; a step is a sixteenth note')
    ctl('song', '', 'swing', 'knob', 'Swing', 50, 75, 1, '%', 'lin', 'Delays every second sixteenth, from 50% (straight) to 75%')
    ctl('song', '', 'humanize', 'knob', 'Humanize', 0, 1, .05, '', 'lin', 'A small, seeded wobble in timing and velocity')
    ctl('song', '', 'volume', 'knob', 'Volume', 0, 1, .01, '', 'lin', 'The whole mix. Above 1 it lifts a quiet mix')
    write('controls', ['panel', 'section', 'param', 'kind', 'label', 'lo', 'hi', 'step', 'unit', 'curve', 'options', 'tip', 'order'], C)

    # ---- automation: a dial that moves with the song is points on a line
    write('automation', ['owner', 'param', 'bar', 'value'], [
        ['bass#1', 'cutoff', 1, 500], ['bass#1', 'cutoff', 5, 1900], ['bass#1', 'cutoff', 17, 700], ['bass#1', 'cutoff', 21, 4200], ['bass#1', 'cutoff', 29, 1900], ['bass#1', 'cutoff', 33, 400],
        ['strip:pad', 'level', 1, .2], ['strip:pad', 'level', 4.99, .5], ['strip:pad', 'level', 17, .62], ['strip:pad', 'level', 21, .45], ['strip:pad', 'level', 33, .15]])


if __name__ == '__main__':
    main()
