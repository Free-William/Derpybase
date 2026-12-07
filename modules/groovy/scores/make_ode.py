#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Write ode-to-joy.musicxml: the "Ode to Joy" theme (Beethoven, Symphony No. 9, 1824; public domain), encoded here
from the tune itself, not copied from any edition, so the file is ours (Apache-2.0) and the music is public domain.
Melody, bass and chords in D major, 4/4; bars 1-4 repeat with first and second endings, then the middle section and
the last phrase. Words (Schiller, 1785, public domain) on the first bar, which Groovy lists as not carried.

    python3 modules/groovy/scores/make_ode.py
"""
import os

STEP = {'q': 4, 'h': 8, 'w': 16, 'e': 2, 'q.': 6}
TYPE = {'q': ('quarter', 0), 'h': ('half', 0), 'w': ('whole', 0), 'e': ('eighth', 0), 'q.': ('quarter', 1)}


def note(pitch, d, chord=False, lyric=None, dyn=None):
    t, dot = TYPE[d]
    if pitch == 'r':
        return '<note><rest/><duration>%d</duration><voice>1</voice><type>%s</type></note>' % (STEP[d], t)
    step, rest = pitch[0], pitch[1:]
    alt = 1 if rest.startswith('#') else 0
    octv = rest.lstrip('#')
    return ('<note%s>%s<pitch><step>%s</step>%s<octave>%s</octave></pitch><duration>%d</duration><voice>1</voice><type>%s</type>%s%s</note>'
            % (' dynamics="%d"' % dyn if dyn else '', '<chord/>' if chord else '', step, '<alter>1</alter>' if alt else '', octv, STEP[d], t,
               '<dot/>' if dot else '', '<lyric><syllabic>single</syllabic><text>%s</text></lyric>' % lyric if lyric else ''))


A1 = [('F#4', 'q'), ('F#4', 'q'), ('G4', 'q'), ('A4', 'q')]
A2 = [('A4', 'q'), ('G4', 'q'), ('F#4', 'q'), ('E4', 'q')]
A3 = [('D4', 'q'), ('D4', 'q'), ('E4', 'q'), ('F#4', 'q')]
E1 = [('F#4', 'q.'), ('E4', 'e'), ('E4', 'h')]
E2 = [('E4', 'q.'), ('D4', 'e'), ('D4', 'h')]
B1 = [('E4', 'q'), ('E4', 'q'), ('F#4', 'q'), ('D4', 'q')]
B2 = [('E4', 'q'), ('F#4', 'e'), ('G4', 'e'), ('F#4', 'q'), ('D4', 'q')]
B3 = [('E4', 'q'), ('F#4', 'e'), ('G4', 'e'), ('F#4', 'q'), ('E4', 'q')]
B4 = [('D4', 'q'), ('E4', 'q'), ('A3', 'h')]
MEL = [A1, A2, A3, E1, E2, B1, B2, B3, B4, A1, A2, A3, E2]
BASS = [[('D3', 'h'), ('D3', 'h')], [('A2', 'h'), ('A2', 'h')], [('B2', 'h'), ('G2', 'h')], [('A2', 'h'), ('A2', 'h')], [('A2', 'h'), ('D3', 'h')],
        [('A2', 'h'), ('D3', 'h')], [('A2', 'h'), ('D3', 'h')], [('A2', 'h'), ('E3', 'h')], [('A2', 'w')],
        [('D3', 'h'), ('D3', 'h')], [('A2', 'h'), ('A2', 'h')], [('B2', 'h'), ('G2', 'h')], [('A2', 'h'), ('D3', 'h')]]
CH = {'D': ['D4', 'F#4', 'A4'], 'A': ['C#4', 'E4', 'A4'], 'G': ['D4', 'G4', 'B4'], 'Bm': ['D4', 'F#4', 'B4']}
CHORDS = [['D'], ['A'], ['Bm', 'G'], ['A'], ['A', 'D'], ['A', 'D'], ['A', 'D'], ['A', 'A'], ['A'], ['D'], ['A'], ['Bm', 'G'], ['A', 'D']]
WORDS = ['Freu-', 'de,', 'schö-', 'ner']


def measure(i, part, notes_xml):
    n = i + 1
    left = right = ''
    if n == 1:
        left = '<barline location="left"><bar-style>heavy-light</bar-style><repeat direction="forward"/></barline>'
    if n == 4:
        left = '<barline location="left"><ending number="1" type="start">1.</ending></barline>'
        right = '<barline location="right"><bar-style>light-heavy</bar-style><ending number="1" type="stop"/><repeat direction="backward"/></barline>'
    if n == 5:
        left = '<barline location="left"><ending number="2" type="start">2.</ending></barline>'
        right = '<barline location="right"><ending number="2" type="discontinue"/></barline>'
    attrs = ''
    if n == 1:
        clef = '<clef><sign>F</sign><line>4</line></clef>' if part == 'P2' else '<clef><sign>G</sign><line>2</line></clef>'
        attrs = '<attributes><divisions>4</divisions><key><fifths>2</fifths></key><time><beats>4</beats><beat-type>4</beat-type></time>%s</attributes>' % clef
        if part == 'P1':
            attrs += ('<direction placement="above"><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>104</per-minute></metronome></direction-type>'
                      '<sound tempo="104"/></direction><direction placement="below"><direction-type><dynamics><mf/></dynamics></direction-type></direction>')
    if n == 6 and part == 'P1':
        attrs += '<direction placement="below"><direction-type><dynamics><f/></dynamics></direction-type></direction>'
    return '    <measure number="%d">%s%s%s%s</measure>\n' % (n, left, attrs, notes_xml, right)


def main():
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">\n',
           '<score-partwise version="4.0">\n  <work><work-title>Ode to Joy (theme)</work-title></work>\n',
           '  <identification><creator type="composer">Ludwig van Beethoven</creator><rights>Music: public domain. This encoding: DERPYBase, Apache-2.0.</rights></identification>\n',
           '  <part-list><score-part id="P1"><part-name>Melody</part-name></score-part><score-part id="P2"><part-name>Bass</part-name></score-part><score-part id="P3"><part-name>Chords</part-name></score-part></part-list>\n']
    out.append('  <part id="P1">\n')
    for i, bar in enumerate(MEL):
        out.append(measure(i, 'P1', ''.join(note(p, d, lyric=WORDS[k] if i == 0 else None) for k, (p, d) in enumerate(bar))))
    out.append('  </part>\n  <part id="P2">\n')
    for i, bar in enumerate(BASS):
        out.append(measure(i, 'P2', ''.join(note(p, d) for p, d in bar)))
    out.append('  </part>\n  <part id="P3">\n')
    for i, bar in enumerate(CHORDS):
        d = 'w' if len(bar) == 1 else 'h'
        out.append(measure(i, 'P3', ''.join(''.join(note(p, d, chord=k > 0) for k, p in enumerate(CH[c])) for c in bar)))
    out.append('  </part>\n</score-partwise>\n')
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ode-to-joy.musicxml')
    open(path, 'w', encoding='utf-8').write(''.join(out))
    print(path)


if __name__ == '__main__':
    main()
