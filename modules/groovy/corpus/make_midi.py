#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Write the hard MIDI files Groovy's import is tested on (corpus/midi/*.mid). Each one is small and made here, so it
is ours to ship; each stresses one thing real beat makers and notation programs put in Standard MIDI Files.

    python3 modules/groovy/corpus/make_midi.py
"""
import os, struct

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'midi')
PPQ = 96
S = PPQ // 4  # a sixteenth


def vlq(n):
    b = [n & 127]
    n >>= 7
    while n:
        b.insert(0, (n & 127) | 128)
        n >>= 7
    return bytes(b)


def track(events, running=False):
    """events: (tick, bytes). With running, repeated status bytes are left out (running status)."""
    events = sorted(events, key=lambda e: (e[0], e[2] if len(e) > 2 else 0))
    out, last, st = b'', 0, None
    for e in events:
        t, data = e[0], e[1]
        if running and data[0] < 0xF0 and data[0] == st:
            data = data[1:]
        elif data[0] < 0xF0:
            st = data[0]
        out += vlq(t - last) + data
        last = t
    out += b'\x00\xff\x2f\x00'
    return b'MTrk' + struct.pack('>I', len(out)) + out


def smf(tracks, fmt=1, div=PPQ):
    return b'MThd' + struct.pack('>IHHH', 6, fmt, len(tracks), div) + b''.join(tracks)


def tempo(bpm, t=0):
    us = round(60e6 / bpm)
    return (t, b'\xff\x51\x03' + us.to_bytes(3, 'big'))


def meter(n, d, t=0):
    return (t, bytes([0xFF, 0x58, 4, n, {2: 1, 4: 2, 8: 3, 16: 4}[d], 24, 8]))


def name(s, t=0):
    b = s.encode()
    return (t, b'\xff\x03' + vlq(len(b)) + b)


def note(ch, key, on, length, vel=100, off_as_zero=False):
    off = bytes([0x90 | ch, key, 0]) if off_as_zero else bytes([0x80 | ch, key, 0])
    return [(on, bytes([0x90 | ch, key, vel]), 1), (on + length, off, 0)]


def beat(ch=9, bars=2, kick=36, snare=38, hat=42):
    ev = []
    for b in range(bars):
        o = b * 16 * S
        for s in (0, 8):
            ev += note(ch, kick, o + s * S, S)
        for s in (4, 12):
            ev += note(ch, snare, o + s * S, S)
        for s in range(0, 16, 2):
            ev += note(ch, hat, o + s * S, S // 2, 70)
    return ev


FILES = {}

# 1. type 0, everything on one track, running status, note-off as note-on with velocity 0
ev = [tempo(128), meter(4, 4), name('All in one')] + beat(bars=2) + [e for k in range(8) for e in note(0, 45 + (k % 2) * 7, k * 4 * S, 3 * S, 90, True)]
FILES['type0-running-status.mid'] = smf([track(ev, running=True)], fmt=0)

# 2. tempo changes mid-song (only the first is kept; the rest are a finding)
FILES['tempo-changes.mid'] = smf([track([tempo(90), meter(4, 4), tempo(120, 16 * S * 2), tempo(160, 16 * S * 4)]), track([name('Drums')] + beat(bars=6))])

# 3. a meter change 4/4 -> 3/4 -> 7/8
ev = [meter(4, 4), meter(3, 4, 16 * S), meter(7, 8, 16 * S + 12 * S)]
FILES['meter-changes.mid'] = smf([track([tempo(100)] + ev), track([name('Lead')] + [e for k in range(16) for e in note(0, 60 + k % 12, k * 3 * S, 2 * S)])])

# 4. pitch bend, mod wheel, sustain pedal, volume and pan automation
ev = [name('Expressive lead')]
for k in range(8):
    ev += note(0, 64 + k, k * 4 * S, 4 * S)
    ev.append((k * 4 * S + S, bytes([0xE0, 0, 64 + k * 6]), 2))  # pitch bend
    ev.append((k * 4 * S, bytes([0xB0, 1, k * 16]), 2))  # mod wheel
    ev.append((k * 4 * S, bytes([0xB0, 7, 127 - k * 10]), 2))  # volume
    ev.append((k * 4 * S, bytes([0xB0, 10, k * 16]), 2))  # pan
ev += [(0, bytes([0xB0, 64, 127]), 2), (16 * S, bytes([0xB0, 64, 0]), 2)]  # sustain pedal
FILES['bends-and-automation.mid'] = smf([track([tempo(110), meter(4, 4)]), track(ev)])

# 5. triplets and 32nds against straight sixteenths
ev = [name('Triplets')]
for k in range(12):
    ev += note(0, 67, round(k * PPQ / 3), PPQ // 3)  # eighth-note triplets
for k in range(8):
    ev += note(0, 72, 16 * S * 1 + k * S // 2, S // 2)  # 32nds
FILES['triplets-and-32nds.mid'] = smf([track([tempo(96), meter(4, 4)]), track(ev)])

# 6. the whole General MIDI kit: toms, crash, ride, cowbell, congas beside kick, snare, hats
ev = [name('Full kit')]
for i, k in enumerate([35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 53, 54, 56, 57, 62, 63, 64, 69, 70, 75, 76, 82]):
    ev += note(9, k, i * S, S)
FILES['gm-full-kit.mid'] = smf([track([tempo(120), meter(4, 4)]), track(ev)])

# 7. swing: every second sixteenth late by 0.2, 0.33 and 0.45 of a step in three bars
ev = [name('Swung hats')]
for b, late in enumerate([.2, .33, .45]):
    for s in range(16):
        ev += note(9, 42, b * 16 * S + s * S + (round(late * S) if s % 2 else 0), S // 2, 80)
FILES['swing-amounts.mid'] = smf([track([tempo(100), meter(4, 4)]), track(ev)])

# 8. sixteen channels on ten tracks, program changes, two channels sharing a track
tr = [track([tempo(120), meter(4, 4), name('Conductor')])]
for t in range(10):
    ev = [name('Track %d' % (t + 1))]
    for c in ([t, t + 10] if t < 6 else [t]):
        if c == 9:
            ev += beat(bars=1)
            continue
        ev.append((0, bytes([0xC0 | c, (c * 8) % 128]), 2))
        ev += [e for k in range(4) for e in note(c, 48 + c * 2 + k, k * 4 * S, 2 * S)]
    tr.append(track(ev))
FILES['many-tracks-channels.mid'] = smf(tr)

# 9. a long song: 200 bars of a beat with a bass that changes every 4 bars
ev = [name('Bass')] + [e for b in range(200) for s in (0, 6, 10) for e in note(1, 36 + (b // 4) % 7, b * 16 * S + s * S, 2 * S)]
FILES['long-song-200-bars.mid'] = smf([track([tempo(124), meter(4, 4)]), track([name('Drums')] + beat(bars=200)), track(ev)])

# 10. overlapping notes of one key, a zero-length note, notes far out of range, chords on a melodic channel
ev = [name('Odd notes')] + note(0, 60, 0, 8 * S) + note(0, 60, 2 * S, 2 * S) + note(0, 62, 4 * S, 0) + note(0, 2, 6 * S, S) + note(0, 125, 7 * S, S)
for k in (60, 64, 67, 71):
    ev += note(0, k, 8 * S, 8 * S)
FILES['odd-notes.mid'] = smf([track([tempo(100), meter(4, 4)]), track(ev)])

# 11. sysex and other meta events (lyrics, markers, key signature, copyright) that a reader must step over
ev = [(0, b'\xf0\x05\x7e\x7f\x09\x01\xf7'), (0, b'\xff\x02\x05(c) x'), (0, b'\xff\x59\x02\x02\x00'), (0, b'\xff\x06\x05Verse'), (4 * S, b'\xff\x05\x02la')] + beat(bars=1)
FILES['sysex-and-meta.mid'] = smf([track([tempo(100), meter(4, 4)] + ev)])

# 12. refused on purpose: type 2, and time in SMPTE frames
FILES['refuse-type2.mid'] = smf([track(beat(bars=1)), track(beat(bars=1))], fmt=2)
FILES['refuse-smpte.mid'] = smf([track(beat(bars=1))], div=0xE728)

if __name__ == '__main__':
    os.makedirs(HERE, exist_ok=True)
    for f, b in FILES.items():
        open(os.path.join(HERE, f), 'wb').write(b)
    print('%d files in %s' % (len(FILES), HERE))
