"""One-time conversion: Groovy studio's per-table rows (modules/groovy/loft/rows/*.csv) become objects in
modules/groovy/loft/rows/objects.csv, the same one shape as the suite (entity, attr, value, origin) and the same pack
head: kinds, relationship kinds that name their backward reading (inverse), a dictionary entry per attribute, and a
spin-off per table that draws the table back. The toy's own tables (modules/groovy/rows) stay where they are and are
taken in at every build through intake recipes. Checks that every spin-off read forwards gives back exactly the table
it came from before writing. Kept as the record of how the objects were made.

    python3 team/proposals/groovy-objects/convert.py
"""
import csv, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
LOFT = os.path.join(ROOT, 'modules', 'groovy', 'loft')
sys.path.insert(0, os.path.join(ROOT, 'semantic-layer', 'ux', 'suite'))
import objects_lib as L  # noqa: E402

# kind: (label, glyph, isa, about)
KINDS = [
    ('kind', 'Kind', '◇', '', 'What sort of thing an object is. A kind is an object too; its isa rows name its parents'),
    ('term', 'Dictionary entry', '≡', '', 'What an attribute means and its type: every attribute any object uses has one, or the gate refuses it'),
    ('rel', 'Relationship kind', '⇢', '', 'An attribute whose value is another object. It names its backward reading too, so either end can follow it'),
    ('spinoff', 'Spin-off', '⧉', '', 'A table drawn from the objects for code that reads tables; read backwards it takes a table in'),
    ('recipe', 'Intake recipe', '⤓', '', 'A table another module keeps, taken in through a spin-off at every build'),
    ('pack', 'Pack', '▣', '', 'A module made of rows'),
    ('songpart', 'Part of the song', '♪', '', 'What the music is: sounds, channels, patterns, notes, tracks and clips'),
    ('mixpart', 'Part of the mixer', '⊶', '', 'Where the sound goes: strips, routes, effects'),
    ('instpart', 'Part of an instrument', '♫', '', 'The sampler: instruments, samples, their partials and key zones'),
    ('studiopart', 'Part of the studio', '▤', '', 'The studio itself: panels, controls, settings, rules, findings and looks'),
    ('sound', 'Sound', '◉', 'songpart', 'A voice from Studio\'s feel layer with its settings: what a channel sounds like'),
    ('tone', 'Tone setting', '◐', 'songpart', 'One turn of a channel\'s sound dials. Every turn is a new revision, so the history is kept'),
    ('channel', 'Channel', '≋', 'songpart', 'One line of the song: a drum, the bass, chords or a lead'),
    ('pattern', 'Pattern', '▦', 'songpart', 'A loop of steps that holds notes'),
    ('note', 'Note', '•', 'songpart', 'One hit or note: a channel, a step, a pitch and how it is played'),
    ('track', 'Track', '☰', 'songpart', 'A lane of the arrangement that plays one channel'),
    ('clip', 'Clip', '▭', 'songpart', 'A track playing a pattern for some bars'),
    ('auto', 'Automation point', '╱', 'songpart', 'A dial\'s value at a bar: a dial that moves with the song is points on a line'),
    ('strip', 'Mixer strip', '▮', 'mixpart', 'A channel, group, send or the master, with level, pan and tone'),
    ('route', 'Route', '→', 'mixpart', 'Sound going from one strip to another, as much as its amount'),
    ('unit', 'Effect', '⚙', 'mixpart', 'A kind of effect a strip can hold'),
    ('insert', 'Effect slot', '⊡', 'mixpart', 'An effect in one slot of a strip'),
    ('instrument', 'Instrument', '♫', 'instpart', 'A sampler that plays a channel'),
    ('sample', 'Sample', '∿', 'instpart', 'A sound made of partials, rendered in the browser: no recorded audio'),
    ('partial', 'Partial', '〜', 'instpart', 'A sine or a band of noise inside a sample'),
    ('zone', 'Key zone', '⌨', 'instpart', 'The keys of an instrument that play one sample'),
    ('param', 'Setting', '⚲', 'studiopart', 'One setting of the song, a strip or an instrument'),
    ('control', 'Control', '◔', 'studiopart', 'A dial, fader or box on a panel, bound to a setting'),
    ('panel', 'Panel', '▤', 'studiopart', 'A part of the studio\'s screen'),
    ('rule', 'Rule', '⚖', 'studiopart', 'A rule a table\'s rows are held to: a key, a reference, a range or allowed values'),
    ('finding', 'Finding', '⚑', 'studiopart', 'What building the studio asked of DERPYBase and did not get'),
    ('balllook', 'Ball look', '◌', 'studiopart', 'One way of drawing the song as balls'),
]
# name: (target, many, inverse, meaning)
RELS = [
    ('isa', 'kind', '1', 'subkinds', 'a parent kind'),
    ('in', '*', '', 'contains', 'the object this one sits inside: a note in its pattern, a clip on its track, a partial in its sample, a rule in the table it holds'),
    ('through', 'spinoff', '', 'recipes', 'the spin-off a recipe takes its table in through'),
    ('on_channel', 'channel', '', 'notes', 'the channel a note is played on'),
    ('sounds_as', 'sound', '', 'channels', 'the sound a channel plays'),
    ('plays_channel', 'channel', '', 'tracks', 'the channel a track plays'),
    ('in_group', 'strip', '', 'group_tracks', 'the mixer group a track is sent through'),
    ('plays', 'pattern', '', 'clips', 'the pattern a clip plays'),
    ('route_from', 'strip', '', 'routes_out', 'the strip a route starts at'),
    ('route_to', 'strip', '', 'routes_in', 'the strip a route ends at'),
    ('uses_unit', 'unit', '', 'inserted_in', 'the effect in a slot'),
    ('instrument_on', 'channel', '', 'instruments', 'the channel an instrument plays'),
    ('zone_sample', 'sample', '', 'zones', 'the sample a key zone plays'),
]
# table: (id template, in template, columns)   columns: col | col=>rel=tpl{} | col (var when it is in the id)
SPIN = [
    ('sounds', 'sound:{sound}', '', 'sound|name|kind|voice|hz|transpose|gain|decay|wave|about'),
    ('tones', 'tone:{channel}/{rev}', 'channel:{channel}', 'channel|rev|tune|decay|cutoff|resonance|drive|attack|release'),
    ('channels', 'channel:{channel}', '', 'channel|name|kind|sound=>sounds_as=sound:{}|color|poly|root|low|high|order|swing'),
    ('patterns', 'pattern:{pattern}', '', 'pattern|name|steps|color'),
    ('notes', 'note:{pattern}/{channel}/{step}/{pitch}', 'pattern:{pattern}', 'pattern|channel=>on_channel=channel:{}|step|pitch|velocity|semi|gate|chance|ratchet'),
    ('tracks', 'track:{track}', '', 'track=>plays_channel=channel:{}|group=>in_group=strip:{}|height|order'),
    ('clips', 'clip:{clip}', '', 'clip|track=>in=track:{}|pattern=>plays=pattern:{}|bar|bars|mute'),
    ('strips', 'strip:{strip}', '', 'strip|name|kind|color|order|level|pan|mute|solo|low|mid|high'),
    ('routes', 'route:{from}/{to}', '', 'from=>route_from=strip:{}|to=>route_to=strip:{}|kind|amount'),
    ('units', 'unit:{unit}', '', 'unit|name|about'),
    ('inserts', 'insert:{strip}/{slot}', 'strip:{strip}', 'strip|slot|unit=>uses_unit=unit:{}|on'),
    ('instruments', 'instrument:{instrument}', '', 'instrument|name|kind|channel=>instrument_on=channel:{}'),
    ('samples', 'sample:{sample}', '', 'sample|name|seconds|root|about'),
    ('partials', 'partial:{sample}/{partial}', 'sample:{sample}', 'sample|partial|kind|ratio|amp|decay|attack'),
    ('zones', 'zone:{instrument}/{zone}', 'instrument:{instrument}', 'instrument|zone|sample=>zone_sample=sample:{}|low|high|start|end|gain'),
    ('params', 'param:{owner}/{param}', '', 'owner|param|value'),
    ('controls', 'control:{panel}/{param}', '', 'panel|section|param|kind|label|lo|hi|step|unit|curve|options|tip|order'),
    ('automation', 'auto:{owner}/{param}/{bar}', '', 'owner|param|bar|value'),
    ('panels', 'panel:{panel}', '', 'panel|title|area|order|key|tables|about'),
    ('rules', 'rule:{table}/{col}/{rule}', 'spinoff:{table}', 'table|col|rule|arg|says'),
    ('findings', 'finding:{finding}', '', 'finding|piece|asked|got|severity|workaround'),
    ('balls', 'balllook:{look}', '', 'look|title|layout|lane_by|color_by|shape_by|size_by|y_by|trail|order|about'),
]
BASE = ['sounds', 'tones', 'channels', 'patterns', 'notes']   # the toy's tables, taken in at every build
# what each plain attribute means (an AI drafted these; origin inferred, so a person can review them)
TERMS = {
 'label': 'the name a person sees', 'glyph': 'a small sign that says what it is at a glance', 'about': 'what it is, in a sentence a person reads on hover',
 'meaning': 'what an attribute or relationship kind means', 'type': 'the type of an attribute\'s values', 'many': '1 when the relationship may repeat',
 'target': 'the kind a relationship points at (* for any)', 'inverse': 'the name of a relationship read backwards, from its target: a pattern contains notes, a channel has notes. follow() walks either name',
 'id': 'a spin-off\'s id template: how an object\'s id is made from a table row', 'in_tpl': 'a spin-off\'s container template', 'columns': 'a spin-off\'s columns in order; col=>rel=template for a relationship',
 'file': 'the file a recipe reads, from the repository root', 'kept_as': 'intake: another module keeps the file and it is taken in at every build',
 'name': 'the name a person sees', 'kind': 'what sort it is within its table (a drum or a bass, a channel strip or a send...)', 'voice': 'the feel layer voice that makes the sound',
 'hz': 'the base pitch in hertz', 'transpose': 'semitones up or down', 'gain': 'how loud, as a multiplier', 'decay': 'how long it rings, in seconds or as a multiplier', 'wave': 'the oscillator shape',
 'rev': 'which turn of the dials this is (each turn is a new revision)', 'tune': 'semitones up or down', 'cutoff': 'the filter\'s cutoff in hertz', 'resonance': 'how much the filter rings at its cutoff',
 'drive': 'how hard the sound is pushed into a soft curve', 'attack': 'how long it takes to arrive, in seconds', 'release': 'how long it takes to fade after the key lets go, in seconds',
 'color': 'its colour on screen', 'poly': '1 when it can play several notes at once', 'root': 'the note it sounds at without transposing', 'low': 'the lowest note, or the low tone band in dB',
 'high': 'the highest note, or the high tone band in dB', 'order': 'where it sits among its kind', 'swing': '1 when it follows the song\'s swing', 'steps': 'how many steps a pattern loops over',
 'step': 'the step a note sits on, from 0', 'pitch': 'the note\'s pitch name (blank for a drum)', 'velocity': 'how hard a note is hit, 0 to 1', 'semi': 'the step\'s pitch dial in semitones',
 'gate': 'how long a note holds, in steps', 'chance': 'the chance a note plays, 0 to 1', 'ratchet': 'how many quick hits a step makes', 'height': 'how tall the lane is', 'bar': 'the bar it starts on, from 1',
 'bars': 'how many bars it lasts', 'mute': '1 when it is silenced', 'level': 'its fader level, 0 to 1', 'pan': 'left (-1) to right (1)', 'solo': '1 when only soloed things play', 'mid': 'the mid tone band in dB',
 'amount': 'how much of the sound the route carries, 0 to 1', 'slot': 'the effect slot on a strip, from 1', 'on': '1 when the effect is switched on', 'seconds': 'how long the sample lasts',
 'partial': 'the partial\'s number in its sample', 'ratio': 'its pitch as a multiple of the note', 'amp': 'its loudness, 0 to 1', 'start': 'where in the sample a zone starts, 0 to 1', 'end': 'where in the sample a zone ends, 0 to 1',
 'zone': 'the key zone\'s number in its instrument', 'owner': 'what a setting belongs to: the song, a strip, a channel or an instrument', 'param': 'which setting it is', 'value': 'the setting\'s value',
 'panel': 'the panel a control sits on', 'section': 'the group of controls it sits in', 'lo': 'the smallest value a control allows', 'hi': 'the largest value a control allows', 'unit': 'the unit a control\'s value is in',
 'curve': 'lin or log: how a dial maps to its value', 'options': 'the choices a select offers', 'tip': 'the hint a control shows', 'title': 'the heading a person sees', 'area': 'where on screen a panel sits',
 'key': 'the key that opens it', 'tables': 'the tables a panel shows', 'table': 'the table a rule holds', 'col': 'the column a rule holds', 'rule': 'key, ref, range or in', 'arg': 'what the rule compares with',
 'says': 'the rule in a sentence', 'piece': 'the DERPYBase piece a finding is about', 'asked': 'what the studio asked of it', 'got': 'what it got', 'severity': 'how much it hurt', 'workaround': 'what the studio did instead',
 'layout': 'how the balls are laid out', 'lane_by': 'what the lanes are', 'color_by': 'what colour shows', 'shape_by': 'what shape shows', 'size_by': 'what size shows', 'y_by': 'what height shows', 'trail': 'what trails behind a ball',
}


def rd(p):
    with open(p, newline='', encoding='utf-8') as f:
        r = csv.DictReader(f)
        return list(r.fieldnames), [{c: (row.get(c) or '').strip() for c in r.fieldnames} for row in r]


def head():
    H = [['pack:groovy', 'label', 'Groovy studio', ''], ['pack:groovy', 'about', 'Every part of the Groovy studio as an object of one shape (entity, attr, value, origin), the same shape as the Studio suite\'s objects, through the same kernel gate', '']]
    for k, lab, g, isa, ab in KINDS:
        H += [['kind:' + k, 'label', lab, ''], ['kind:' + k, 'glyph', g, ''], ['kind:' + k, 'about', ab, '']] + ([['kind:' + k, 'isa', 'kind:' + isa, '']] if isa else [])
    for n, tg, many, inv, me in RELS:
        H += [['rel:' + n, 'meaning', me, 'inferred'], ['rel:' + n, 'target', tg, '']] + ([['rel:' + n, 'many', many, '']] if many else []) + [['rel:' + n, 'inverse', inv, '']]
    for t, tpl, intpl, cols in SPIN:
        H += [['spinoff:' + t, 'id', tpl, '']] + ([['spinoff:' + t, 'in_tpl', intpl, '']] if intpl else []) + [['spinoff:' + t, 'columns', cols, '']]
    for t in BASE:
        H += [['recipe:' + t, 'file', 'modules/groovy/rows/%s.csv' % t, ''], ['recipe:' + t, 'through', 'spinoff:' + t, ''], ['recipe:' + t, 'kept_as', 'intake', '']]
    for a, me in TERMS.items():
        H += [['term:' + a, 'meaning', me, 'inferred'], ['term:' + a, 'type', 'text', 'inferred']]
    return H


def main():
    H = head()
    O0 = L.Objects(H)
    sp = L.spinoffs(O0)
    res = L.resolver(set())
    base, own, want = [], [], {}
    for t, *_ in SPIN:
        p = os.path.join(LOFT, 'rows', t + '.csv')
        rows = rd(p)[1] if os.path.exists(p) else []
        if t in BASE:
            bc, br = rd(os.path.join(LOFT, '..', 'rows', t + '.csv'))
            base += sp[t].transpose(br, 'observed', res)
            want[t] = br + rows
        else:
            want[t] = rows
        own += sp[t].transpose(rows, '', res)
    O = L.Objects(H + base + own)
    bad = L.gate(O, allow_dangling=())
    for t, s in sp.items():
        got = s.project(O)
        if got != want[t]:
            bad.append('%s does not come back the same: %d rows vs %d; first difference %r' % (t, len(got), len(want[t]), next(((a, b) for a, b in zip(got, want[t]) if a != b), None)))
    if bad:
        raise SystemExit('\n'.join(bad[:30]))
    out = os.path.join(LOFT, 'rows', 'objects.csv')
    Ow = L.Objects(H + own)   # grouped by object, as the suite's file is
    L.write_tall(out, [r for e in Ow.order for r in Ow.by[e]])
    print('wrote', out, len(H + own), 'rows;', len(Ow.order), 'objects; toy rows taken in at build:', len(base))


if __name__ == '__main__':
    main()
