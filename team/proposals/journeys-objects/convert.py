"""One-time conversion: the patient journeys' healthcare config, hard-coded in semantic-layer/ux/journeys/triage.js
until 2026-12-16, becomes objects in semantic-layer/ux/journeys/rows/objects.csv, the same one shape as the Studio
suite and the Groovy studio (entity, attr, value, origin) and the same pack head: kinds (with isa), relationship kinds
that name their backward reading (inverse), a dictionary entry for every attribute, and a spin-off per table that
draws the table back for the code that reads tables (triage.js, through window.SUITE_OBJ). Checks that every spin-off
read forwards gives back exactly the table it came from before writing. Kept as the record of how the objects were
made; from now on the objects file is the source and this script is not run again (it would overwrite edits).

    python3 team/proposals/journeys-objects/convert.py

Everything here describes a SYNTHETIC scenario (make_journeys.py): no real patient, no stage-A store row.
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
J = os.path.join(ROOT, 'semantic-layer', 'ux', 'journeys')
sys.path.insert(0, os.path.join(ROOT, 'semantic-layer', 'ux', 'suite'))
import objects_lib as L  # noqa: E402

# kind: (label, glyph, isa, about)
KINDS = [
    ('kind', 'Kind', '◇', '', 'What sort of thing an object is. A kind is an object too; its isa rows name its parents'),
    ('term', 'Dictionary entry', '≡', '', 'What an attribute means and its type: every attribute any object uses has one, or the gate refuses it'),
    ('rel', 'Relationship kind', '⇢', '', 'An attribute whose value is another object. It names its backward reading too, so either end can follow it'),
    ('spinoff', 'Spin-off', '⧉', '', 'A table drawn from the objects for code that reads tables; read backwards it takes a table in'),
    ('recipe', 'Intake recipe', '⤓', '', 'A file another thread or module keeps, taken in at every build (through a spin-off, or as tall rows)'),
    ('pack', 'Pack', '▣', '', 'A module made of rows'),
    ('mappart', 'Part of the map', '⌗', '', 'Where the dots go: the bands, the zones inside them and the swim-lane stages'),
    ('recordpart', 'Part of the patient record', '⚕', '', 'What each synthetic patient carries: the fields, their meaning and their semantic layer'),
    ('encpart', 'Part of an encoding', '◑', '', 'What colour, size and Show can mean: the modes, their values and colours'),
    ('storypart', 'Part of the story', '✎', '', 'The clocks, captions, KPIs, clues, day-30 outcomes and words on the page'),
    ('band', 'Band', '▥', 'mappart', 'A column of the map, left to right: community, ways in, the ER, the hospital, lower care'),
    ('zone', 'Zone', '◎', 'mappart', 'A place a dot can be: home, a way in, a part of the ER or the hospital, elsewhere'),
    ('stage', 'Swim-lane stage', '⫼', 'mappart', 'A column of the Lanes layout: the zones it holds share one column, one row per way in'),
    ('layer', 'Semantic layer', '☰', 'recordpart', 'Care or Finance, as in Studio: who owns a field, and the colour its rows carry'),
    ('field', 'Field', '▪', 'recordpart', 'An attribute or time series each synthetic patient carries'),
    ('cardrow', 'Card row', '≣', 'recordpart', 'A row of the patient card: its words, its layer and the field it shows'),
    ('colormode', 'Colour mode', '◐', 'encpart', 'A choice under Colour by: the field it reads and the layer it belongs to'),
    ('cat', 'Value', '●', 'encpart', 'One value a colour mode shows, with its colour. The ways in are the values of Way in'),
    ('sizemode', 'Size mode', '⬤', 'encpart', 'A choice under Size by'),
    ('focus', 'Show', '◉', 'encpart', 'A choice under Show: who stays lit'),
    ('clock', 'Clock', '◷', 'storypart', 'A way to run time: from each patient\'s first contact, or the calendar week'),
    ('tick', 'Tick', '╷', 'storypart', 'A labelled moment on a clock\'s strip'),
    ('beat', 'Caption', '❝', 'storypart', 'A caption shown while the clock is between two times'),
    ('kpi', 'KPI tile', '#', 'storypart', 'A number above the map; some open a Show view'),
    ('clue', 'Clue', '?', 'storypart', 'A sentence computed from the data under Compare the ways in; the numbers fill its blanks'),
    ('outcome', 'Day-30 outcome', '⚑', 'storypart', 'One outcome per patient on the day-30 card, the most serious first'),
    ('text', 'Words', '¶', 'storypart', 'Words the page shows: headings, notes and templates whose {blanks} the code fills'),
    ('setting', 'Setting', '⚙', 'storypart', 'One setting of the viz: a size, a default, a colour'),
]
# name: (target, many, inverse, meaning)
RELS = [
    ('isa', 'kind', '1', 'subkinds', 'a parent kind'),
    ('in', '*', '', 'contains', 'the object this one sits inside: a zone in its band, a value in its colour mode, a caption or tick on its clock'),
    ('through', 'spinoff', '', 'recipes', 'the spin-off a recipe takes its table in through'),
    ('at_stage', 'stage', '', 'stage_zones', 'the swim-lane stage a zone is drawn in on the Lanes layout'),
    ('in_layer', 'layer', '1', 'layer_members', 'the semantic layer a field, mode, card row or KPI belongs to (payer is in both: a conformed dimension)'),
    ('colors_by', 'field', '', 'color_modes', 'the field a colour mode reads'),
    ('sizes_by', 'field', '', 'size_modes', 'the field a size mode reads'),
    ('enters_at', 'zone', '', 'ways_in', 'the map zone where patients who first came in this way enter'),
    ('opens', 'focus', '', 'opened_by', 'the Show view a KPI tile opens when clicked'),
    ('shows', 'focus', '', 'shown_in_beats', 'the Show view a caption switches to while it plays'),
    ('shows_field', 'field', '', 'card_rows', 'the field a card row shows'),
    ('rings_by', 'colormode', '', 'ringed_in', 'the colour mode whose values the thin ring around every crowd shows'),
]
# table: (id template, in template, columns, numbers)
SPIN = [
    ('bands', 'band:{band}', '', 'band|label|short|x0|x1|lane_x0|lane_x1|tint|fill', 'x0|x1|lane_x0|lane_x1'),
    ('stages', 'stage:{stage}', '', 'stage|label|short|x|ax|ay|gap|fade|shrink|min_r', 'x|ax|ay|gap|fade|shrink|min_r'),
    ('zones', 'zone:{zone}', '', 'zone|label|short|band=>in=band:{}|stage=>at_stage=stage:{}|x|y|ax|ay|gap|fade|shrink|min_r|label_below|return_door|p_y|p_ax|p_ay|note',
     'x|y|ax|ay|gap|fade|shrink|min_r|p_y|p_ax|p_ay'),
    ('layers', 'layer:{layer}', '', 'layer|label|color', ''),
    ('fields', 'field:{field}', '', 'field|label|about|layer=>in_layer=layer:{}|type|role|series|unit|derived|flag|rare|source', ''),
    ('colormodes', 'colormode:{mode}', '', 'mode|label|layer=>in_layer=layer:{}|field=>colors_by=field:{}|why|ramp|ramp_max|ramp_labels', 'ramp_max'),
    ('cats', 'cat:{mode}/{key}', 'colormode:{mode}', 'mode|key|value|label|short|color|ring|hollow|lane_weight|lane_order|enters_at=>enters_at=zone:{}', 'lane_weight|lane_order'),
    ('sizemodes', 'sizemode:{mode}', '', 'mode|label|layer=>in_layer=layer:{}|field=>sizes_by=field:{}|note', ''),
    ('focuses', 'focus:{focus}', '', 'focus|label|why', ''),
    ('kpis', 'kpi:{kpi}', '', 'kpi|label|label_wall|title|title_wall|color|layer=>in_layer=layer:{}|focus=>opens=focus:{}', ''),
    ('clues', 'clue:{clue}', '', 'clue|say|about', ''),
    ('outcomes', 'outcome:{outcome}', '', 'outcome|label|color|rule', ''),
    ('clocks', 'clock:{clock}', '', 'clock|label|title|toast|why|loop_seconds|hold_end|pre|pre_minutes|tau|knee_t|knee_u|knee_label|finale_at|strip_height|census_label|census_label_short',
     'loop_seconds|hold_end|pre|pre_minutes|tau|knee_t|knee_u|finale_at|strip_height'),
    ('ticks', 'tick:{clock}/{t}', 'clock:{clock}', 'clock|t|label|on_ribbon', 't'),
    ('beats', 'beat:{clock}/{n}', 'clock:{clock}', 'clock|n|t0|t1|text|lanes|focus=>shows=focus:{}', 'n|t0|t1'),
    ('cardrows', 'cardrow:{card}/{row}', '', 'card|row|label|layer=>in_layer=layer:{}|field=>shows_field=field:{}', ''),
    ('texts', 'text:{key}', '', 'key|text', ''),
    ('settings', 'setting:{key}', '', 'key|value|about|mode=>rings_by=colormode:{}', ''),
]
# what each plain attribute means (an AI drafted these; origin inferred, so a person can review them)
TERMS = {
    'label': 'the name a person sees', 'glyph': 'a small sign that says what it is at a glance', 'about': 'what it is, in a sentence a person reads on hover',
    'meaning': 'what an attribute or relationship kind means', 'type': 'the type of an attribute\'s values', 'many': '1 when the relationship may repeat',
    'target': 'the kind a relationship points at (* for any)', 'inverse': 'the name of a relationship read backwards, from its target: a band contains zones, a stage has stage_zones. follow() walks either name',
    'id': 'a spin-off\'s id template: how an object\'s id is made from a table row', 'in_tpl': 'a spin-off\'s container template', 'columns': 'a spin-off\'s columns in order; col=>rel=template for a relationship',
    'numbers': 'a spin-off\'s columns the page reads as numbers', 'file': 'the file a recipe reads, from the repository root',
    'kept_as': 'intake: another thread keeps a wide file, taken in through a spin-off; tall: a file of object rows in this same shape, taken in as they are',
    'gives_origin': 'the origin a recipe\'s rows get when taken in',
    'short': 'a shorter name, where room is tight (the phone map, the swim-lanes, the compare table)',
    'x0': 'where a band starts on the map, left to right, in map units (1000 wide)', 'x1': 'where a band ends on the map, in map units',
    'lane_x0': 'where a band starts on the Lanes layout, in map units', 'lane_x1': 'where a band ends on the Lanes layout, in map units',
    'tint': 'the band\'s background colour on the map', 'fill': 'the band\'s colour in the census strip and the patient ribbon',
    'x': 'the centre of a zone or stage, left to right, in map units', 'y': 'the centre of a zone, top to bottom, in map units (560 high)',
    'ax': 'how wide a crowd spreads, as a multiple of a round crowd', 'ay': 'how tall a crowd spreads, as a multiple of a round crowd',
    'gap': 'the space between dots in a crowd, as a share of a dot', 'fade': 'how light the dots of a crowd are drawn (1 full, lower lighter)',
    'shrink': 'how small the dots of a crowd are drawn (1 full size)', 'min_r': 'the smallest radius a crowd keeps, in map units',
    'label_below': '1 when the zone\'s label sits under its crowd', 'return_door': '1 when arriving here after being home counts as coming back',
    'p_y': 'the phone (portrait) map: this zone\'s place top to bottom, where it differs from its map x', 'p_ax': 'the phone map: this crowd\'s width spread, where it differs', 'p_ay': 'the phone map: this crowd\'s height spread, where it differs',
    'note': 'what a person reads about it on hover', 'color': 'its colour on screen', 'role': 'how a chart uses the field: dim, measure, time or label',
    'series': 'step or linear when the field is a time series that changes along the patient\'s path; blank for a fixed attribute',
    'unit': 'the unit a value is in', 'derived': 'how the field is worked out from other fields or the path, when it is not observed directly',
    'flag': '1 when the field is a yes or no flag', 'rare': '1 when only some patients have a value (most are blank)', 'source': 'where the field\'s values come from',
    'why': 'why a person would pick it, shown on hover', 'ramp': 'colour stops of a continuous colour mode, low to high, as r,g,b', 'ramp_max': 'the value the top of the ramp stands for (log scale)',
    'ramp_labels': 'the words at the low and high ends of a ramp\'s legend', 'value': 'the value as the data holds it, or a setting\'s value',
    'ring': '1 when a dot of this value also gets a ring, so colour is not the only cue', 'hollow': '1 when a dot of this value is drawn hollow',
    'lane_weight': 'how tall this way in\'s swim-lane is, relative to the others', 'lane_order': 'where this way in\'s swim-lane sits, top to bottom',
    'label_wall': 'the KPI\'s words on the calendar clock', 'title': 'the heading or hover words a person sees', 'title_wall': 'the KPI\'s hover words on the calendar clock',
    'say': 'the sentence, with {blanks} the code fills from the data', 'rule': 'which patients get this outcome, in words',
    'toast': 'what the page says when you switch to this clock', 'loop_seconds': 'how long one loop of the clock plays', 'hold_end': 'the share of the loop the last frame holds',
    'pre': 'the share of the loop shown before time 0', 'pre_minutes': 'how many minutes before time 0 the clock starts', 'tau': 'the log clock\'s stretch: larger plays the first minutes slower',
    'knee_t': 'the minute where the clock changes pace', 'knee_u': 'the share of the loop at which the clock changes pace', 'knee_label': 'the words at the pace change on the strip',
    'finale_at': 'the share of the loop at which the end card shows', 'strip_height': 'the height of the census strip under the map, in pixels',
    'census_label': 'the words over the census strip', 'census_label_short': 'the census strip\'s words where room is tight',
    'on_ribbon': '1 when the tick is also drawn on the patient card\'s journey ribbon', 't0': 'when the caption starts, in clock minutes', 't1': 'when the caption ends, in clock minutes',
    'text': 'the words', 'lanes': 'the caption\'s words on the Lanes layout, where they differ',
}

FIN, CARE, RET = '#4b3fd1', '#e76f51', '#e76f51'
BANDS = [
    dict(band='community', short='Home', label='Community', x0='12', x1='166', lane_x0='12', lane_x1='120', tint='#f4f3ef', fill='#e2e0d8'),
    dict(band='ways', short='Ways in', label='Ways in', x0='174', x1='302', lane_x0='126', lane_x1='212', tint='#f3f2fb', fill='#cfcaf2'),
    dict(band='er', short='ER', label='Emergency department', x0='310', x1='646', lane_x0='218', lane_x1='574', tint='#fdf3ef', fill='#f2b8a6'),
    dict(band='hosp', short='Hospital', label='Hospital', x0='654', x1='812', lane_x0='580', lane_x1='752', tint='#f2f1fb', fill='#a9a2e8'),
    dict(band='lower', short='Lower care', label='Lower care and elsewhere', x0='820', x1='988', lane_x0='758', lane_x1='988', tint='#f6f4ec', fill='#d9cfae'),
]
STAGES = [
    dict(stage='home', x='66', label='Home', ax='1.45', ay='.6', shrink='.36', gap='.2', fade='.5', min_r='12'),
    dict(stage='in', x='170', label='Way in'),
    dict(stage='door', x='252', label='Triage'),
    dict(stage='wait', x='330', label='Waiting'),
    dict(stage='treat', x='430', label='Treatment', short='Treat', ax='1.15', ay='1'),
    dict(stage='board', x='530', label='Boarding', short='Board'),
    dict(stage='obs', x='612', label='Observation', short='Obs.'),
    dict(stage='ward', x='700', label='Ward or ICU', short='Ward', ax='1.2'),
    dict(stage='snf', x='815', label='Nursing facility', short='Nursing', ax='1.2'),
    dict(stage='xfer', x='925', label='Other hospital', short='Transfer'),
]
for s in STAGES:   # the old code's defaults for a stage's crowd, written out so the rows say everything
    s.setdefault('ax', '.85'); s.setdefault('ay', '1.1'); s.setdefault('gap', '.45'); s.setdefault('shrink', '.66'); s.setdefault('min_r', '8')
Z = [
    dict(zone='home', label='Home', x='88', y='300', band='community', stage='home', ax='.6', ay='1.45', gap='.2', fade='.5', shrink='.45', min_r='34', p_y='96', p_ax='1.75', p_ay='.48', note='Back in the community. Dots here are drawn smaller and lighter so the crowd fits.'),
    dict(zone='amb', label='Ambulance', x='238', y='108', band='ways', stage='in', return_door='1', note='Arriving by ambulance, from home or from a nursing facility, so it counts more people than the 115 whose first way in was an ambulance from home.'),
    dict(zone='walk', label='Walk-in', x='238', y='212', band='ways', stage='in', return_door='1', note='Arriving at the ER on foot or by car, including people sent by urgent care or a clinic.'),
    dict(zone='uc', short='Urgent care', label='Urgent care', x='238', y='345', band='ways', stage='in', note='Most are treated here and go home. Some are sent on to the ER.'),
    dict(zone='clinic', short='Clinic', label='Clinic appointment', x='238', y='470', band='ways', stage='in', note='Same-day appointments with a primary care doctor. A few are admitted straight to a ward.'),
    dict(zone='door', short='Triage', label='Door and triage', x='362', y='200', band='er', stage='door', return_door='1', note='Through the ER door (ambulances arrive 12-28 minutes after the call). Registered and triaged: an acuity level (ESI 1 most urgent to 5) sets the target time to see a provider.'),
    dict(zone='wait', short='Waiting', label='Waiting room', x='420', y='405', band='er', stage='wait', label_below='1', note='Waiting for a treatment bay. Timed from the door: amber past the acuity target, red at twice it. ESI 1 is red at once.'),
    dict(zone='treat', short='Treatment', label='Treatment bays', x='512', y='222', band='er', stage='treat', note='Seen by the ER team (16 bays and 4 fast-track chairs in the simulation). On the first-contact clock a week of arrivals shares one clock here, so the map shows more dots than bays. On the calendar clock it is the crowd at that hour, which can still pass the bays: returns skip the queue.'),
    dict(zone='tests', short='Tests', label='Imaging and labs', x='592', y='96', band='er', stage='treat', note='A side trip during treatment.'),
    dict(zone='board', label='Boarding', x='596', y='410', band='er', stage='board', label_below='1', note='Admitted but still in the ER, waiting for a bed. Amber after 2 hours, red after 6.'),
    dict(zone='icu', label='ICU', x='732', y='124', band='hosp', stage='ward', note='Intensive care. Priced at twice the general inpatient day: a synthetic uplift.'),
    dict(zone='ward', label='Ward', x='732', y='275', band='hosp', stage='ward', note='An inpatient bed. Its expected length of stay depends on the condition.'),
    dict(zone='obs', short='Obs.', label='Observation', x='732', y='455', band='hosp', stage='obs', note='About a day of watching before deciding: home or admit.'),
    dict(zone='xfer', short='Transfer', label='Another hospital', x='905', y='118', band='lower', stage='xfer', note='Transferred out, for example for psychiatric care.'),
    dict(zone='snf', short='Nursing', label='Nursing facility', x='905', y='330', band='lower', stage='snf', note='A lower level of care after a hospital stay, or where someone lives.'),
]
LAYERS = [dict(layer='care', label='Care layer', color=CARE), dict(layer='fin', label='Finance layer', color=FIN)]
SRC_GEN, SRC_STORE = 'make_journeys.py (synthetic model)', 'make_journeys.py, borrowed from the Pinwheel stage-A inputs'
FIELDS = [   # field, label, layer, type, role, about, series, unit, derived, flag, rare, source
    ('channel', 'Way in', 'care', 'text', 'dim', 'How the patient first came in: walk-in, ambulance, urgent care, clinic appointment or from a nursing facility', '', '', '', '', '', SRC_GEN),
    ('referred', 'Referred on', 'care', 'text', 'dim', 'Who sent the patient on to the ER, when urgent care or a clinic did', '', '', '', '', '1', SRC_GEN),
    ('esi', 'Acuity (ESI)', 'care', 'integer', 'dim', 'Emergency Severity Index from triage, 1 most urgent to 5 least (urgent care and clinic patients get the same scale)', '', '', '', '', '', SRC_GEN),
    ('cond', 'Condition', 'care', 'text', 'dim', 'The condition group, from the diagnosis code', '', '', 'grouped from dx', '', '', SRC_GEN),
    ('dx', 'Diagnosis code', 'care', 'code', 'dim', 'The ICD-10 diagnosis code', '', '', '', '', '', SRC_STORE),
    ('dx_desc', 'Diagnosis', 'care', 'text', 'label', 'The diagnosis code\'s description', '', '', '', '', '', SRC_STORE),
    ('age', 'Age', 'fin', 'integer', 'measure', 'Age in years at first contact', '', 'years', '', '', '', SRC_GEN),
    ('age_band', 'Age band', 'fin', 'text', 'dim', 'Same bands as Studio\'s age_band: 0, 1-17, 18-44, 45-64, 65+', '', '', 'banded from age', '', '', SRC_GEN),
    ('sex', 'Sex', 'fin', 'text', 'dim', 'F or M, as on the eligibility files', '', '', '', '', '', SRC_GEN),
    ('payer', 'Payer', 'fin|care', 'text', 'dim', 'BB commercial, HW Medicare Advantage, EC Medicaid, or self-pay. A conformed dimension both layers share, as in Studio', '', '', '', '', '', SRC_STORE),
    ('plan', 'Plan', 'fin', 'text', 'dim', 'The payer\'s plan or aid category', '', '', '', '', '', SRC_STORE),
    ('weekday', 'Weekday', 'care', 'text', 'time', 'The day of the synthetic week of first contact', '', '', 'from start', '', '', SRC_GEN),
    ('hour', 'Hour', 'care', 'integer', 'time', 'The hour of first contact, 0 to 23', '', '', 'from start', '', '', SRC_GEN),
    ('facility', 'Facility', 'care', 'name', 'dim', 'The hospital whose ER this is', '', '', '', '', '', SRC_STORE),
    ('ed_doc', 'ER clinician', 'care', 'name', 'dim', 'The ER clinician, for patients seen in the ER', '', '', '', '', '1', SRC_STORE),
    ('pcp', 'Clinic doctor', 'care', 'name', 'dim', 'The primary care doctor, for clinic appointments', '', '', '', '', '1', SRC_STORE),
    ('attending', 'Attending', 'care', 'name', 'dim', 'The specialist or hospitalist, for patients who stayed in observation, a ward or the ICU', '', '', '', '', '1', SRC_STORE),
    ('seen_er', 'Reached the ER', 'care', 'flag', 'dim', '1 when the patient came through an ER door', '', '', 'from path', '1', '', SRC_GEN),
    ('door_to_provider', 'Door to provider', 'care', 'integer', 'measure', 'Minutes from the ER door to a treatment bay, on the first ER visit', '', 'minutes', 'from path', '', '1', SRC_GEN),
    ('er_hour', 'ER arrival hour', 'care', 'integer', 'time', 'The hour the patient reached the ER door', '', '', 'from path', '', '1', SRC_GEN),
    ('waited_until_left', 'Waited, then left', 'care', 'integer', 'measure', 'Minutes waited before leaving the ER without being seen', '', 'minutes', 'from path', '', '1', SRC_GEN),
    ('target', 'Target to a provider', 'care', 'integer', 'measure', 'The acuity\'s door-to-provider target (a synthetic rule row)', '', 'minutes', 'from esi', '', '', SRC_GEN),
    ('outcome', '30-day outcome', 'care', 'text', 'dim', 'What the first visit came to', '', '', '', '', '', SRC_GEN),
    ('ret', 'Came back?', 'care', 'text', 'dim', 'Whole-journey outcome within 30 days: no return, back within 72 hours, back after a stay, or stepped down early and back', '', '', 'from path', '', '', SRC_GEN),
    ('returns', 'Returns', 'care', 'integer', 'measure', 'How many times the patient came back to an ER door within 30 days', '', '', 'from path', '', '', SRC_GEN),
    ('early', 'Stepped down early', 'care', 'flag', 'dim', '1 when the first ward stay was shorter than 68% of the condition\'s expected stay. A label for this picture, not a DERPYBase rule', '', '', 'actual_days < 0.68 x exp_days', '1', '', SRC_GEN),
    ('exp_days', 'Expected ward days', 'care', 'decimal', 'measure', 'The condition\'s expected ward stay', '', 'days', '', '', '', SRC_GEN),
    ('actual_days', 'Ward days', 'care', 'decimal', 'measure', 'The first ward stay\'s length, for admitted patients', '', 'days', '', '', '1', SRC_GEN),
    ('snf_name', 'Nursing facility', 'care', 'name', 'dim', 'The nursing facility, for patients who stayed in one', '', '', '', '', '1', SRC_STORE),
    ('xfer_name', 'Other hospital', 'care', 'name', 'dim', 'The hospital a patient was transferred to', '', '', '', '', '1', SRC_STORE),
    ('allowed_total', 'Allowed by day 30', 'fin', 'decimal', 'measure', 'Allowed amount by day 30, at store reference rates', '', 'USD', 'sum of rates over the path', '', '', SRC_STORE),
    ('paid_total', 'Expected paid by day 30', 'fin', 'decimal', 'measure', 'Allowed by day 30 times the payer\'s paid ratio', '', 'USD', 'allowed_total x ratio', '', '', SRC_STORE),
    ('ratio', 'Paid ratio', 'fin', 'decimal', 'measure', 'The payer\'s median paid-to-allowed ratio on the store\'s claim lines (0 for self-pay)', '', '', '', '', '', SRC_STORE),
    ('status', 'Status now', 'care', 'text', 'dim', 'ok, watch, early or danger, changing as things happen along the path', 'step', '', 'from path and targets', '', '', SRC_GEN),
    ('allowed', 'Allowed so far', 'fin', 'decimal', 'measure', 'Allowed amount accrued so far at store reference rates, changing over time', 'linear', 'USD', 'rates over time in place', '', '', SRC_STORE),
]
COLOR = [   # mode, label, layers, field, why, (cats: key, value, label, colour, extra)
    ('status', 'Status now', 'care', 'status', 'Changes as things happen: green on track, amber delayed, a hollow dot for the week after an early step-down, red danger. Red dots also get a ring, so colour is not the only cue.', [
        ('ok', 'ok', 'On track', '#1f9d55', {}), ('watch', 'watch', 'Delayed: past a target, or left unseen', '#e3a008', {}),
        ('early', 'early', 'Stepped down early (first week after)', '#d9822b', {'hollow': '1'}),
        ('danger', 'danger', 'Danger: very sick, waiting far too long, or came back', '#d42a3c', {'ring': '1'})]),
    ('esi', 'Acuity (ESI)', 'care', 'esi', 'Emergency Severity Index from triage (urgent care and clinic patients get the same scale).',
     [(str(v), str(v), 'ESI %d%s' % (v, ['  most urgent', '', '', '', '  least urgent'][v - 1]), ['#8e0c25', '#d6452f', '#f19b4c', '#6aa5cf', '#2f6aa8'][v - 1], {}) for v in range(1, 6)]),
    ('channel', 'Way in', 'care', 'channel', 'How each patient first came in.', [
        ('walk-in', 'Walk-in', 'Walk-in', '#3a8fd6', {'lane_weight': '1.5', 'lane_order': '2', 'enters_at': 'walk'}),
        ('ambulance', 'Ambulance', 'Ambulance', '#d1495b', {'lane_weight': '1', 'lane_order': '1', 'enters_at': 'amb'}),
        ('urgent-care', 'Urgent care', 'Urgent care', '#2a9d8f', {'lane_weight': '1.1', 'lane_order': '3', 'enters_at': 'uc'}),
        ('clinic', 'Clinic appointment', 'Clinic appointment', '#8f6bd6', {'short': 'Clinic', 'lane_weight': '1', 'lane_order': '4', 'enters_at': 'clinic'}),
        ('nursing', 'Nursing facility', 'Nursing facility', '#d99a1e', {'short': 'Nursing fac.', 'lane_weight': '.72', 'lane_order': '5', 'enters_at': 'amb'})]),
    ('cond', 'Condition', 'care', 'cond', 'Grouped from the diagnosis code.',
     [(v.lower().replace(' ', '-'), v, v, c, {}) for v, c in zip(['Heart', 'Breathing', 'Injury', 'Infection', 'Chest pain', 'Chronic', 'Mental health', 'Pain', 'Minor illness'],
                                                                   ['#b8336a', '#3f88c5', '#e07a1f', '#7a9e3a', '#d64550', '#6d597a', '#2a9d8f', '#b58b00', '#9aa0a8'])]),
    ('ret', 'Came back?', 'care', 'ret', 'Whole-journey outcome within 30 days.', [
        ('none', 'No return', 'No return in 30 days', '#c3c3cb', {}), ('r72', 'Returned within 72 h', 'Back within 72 h of an ER visit', '#f4a261', {}),
        ('after-stay', 'Back to the ER after a stay', 'Back to the ER after a stay', '#e76f51', {}),
        ('bounce', 'Bounced back after early step-down', 'Stepped down early, then back', '#9b1d20', {'ring': '1'})]),
    ('payer', 'Payer', 'fin|care', 'payer', 'A conformed dimension both layers share, as in Studio.', [
        ('bb', 'BB', 'BB · commercial', '#0072B2', {}), ('hw', 'HW', 'HW · Medicare Advantage', '#009E73', {}), ('ec', 'EC', 'EC · Medicaid', '#D08C00', {}), ('none', 'NONE', 'Self-pay', '#9a9aa3', {})]),
    ('allowed', 'Allowed so far', 'fin', 'allowed', 'Allowed amount accrued so far at store reference rates. Changes over time.', []),
    ('age', 'Age band', 'fin', 'age_band', 'Same bands as Studio’s age_band.',
     [(('u1' if v == '0' else v), v, 'Under 1' if v == '0' else v, c, {}) for v, c in zip(['0', '1-17', '18-44', '45-64', '65+'], ['#c7e9b4', '#7fcdbb', '#41b6c4', '#2c7fb8', '#253494'])]),
]
RAMP = {'ramp': '236,235,255|140,128,235|75,63,209|29,22,96', 'ramp_max': '60000', 'ramp_labels': '$0|$60k+ (log scale)'}
SIZES = [
    dict(mode='none', label='Same size'),
    dict(mode='cost', label='Allowed so far', layer='fin', field='allowed', note='Dots grow as cost accrues: an ER visit, then every inpatient, ICU or nursing day.'),
    dict(mode='paid', label='Expected paid so far', layer='fin', field='allowed', note='Allowed × the payer’s paid ratio from the store’s lines. Self-pay stays small: no payer pays.'),
    dict(mode='age', label='Age', layer='fin', field='age'),
]
FOCUS = [
    dict(focus='all', label='Everyone'),
    dict(focus='returns', label='Came back', why='Anyone who returns to an ER door within 30 days.'),
    dict(focus='bounce', label='Stepped down early, then back', why='Discharged well before the expected stay, to a nursing facility or home, then back to the ER.'),
    dict(focus='waited', label='Waited past target', why='Door to provider longer than the acuity target.'),
    dict(focus='admitted', label='Admitted'),
    dict(focus='skipped', label='Not sent to the ER', why='Treated at urgent care or a clinic, or admitted directly from a clinic.'),
]
KPIS = [
    dict(kpi='er', label='in the ER*', label_wall='in the ER now', title='*A week of arrivals shares one clock, so this stacks seven days', title_wall='On the calendar clock this is the ER as it was at that hour', layer='care'),
    dict(kpi='hosp', label='in a hospital bed', layer='care'),
    dict(kpi='back', label='came back', label_wall='came back this week', color=RET, layer='care', focus='returns'),
    dict(kpi='bounce', label='early step-down, back', color='#9b1d20', layer='care', focus='bounce'),
    dict(kpi='cost', label='allowed so far', label_wall='allowed this week', color=FIN, layer='fin', title='Allowed so far for all {n} synthetic patients (Finance layer)',
         title_wall='Allowed from Monday 00:00 for everyone in view, including people from the week before (Finance layer)'),
]
CLUES = [
    dict(clue='amb_low', say='<b>{pct}%</b> of patients who first came by ambulance from home were acuity 4 or 5 ({n} of {of}).', about='Ambulance patients at acuity 4 or 5'),
    dict(clue='uc_home', say='Urgent care finished <b>{pct}%</b> of its patients without the ER.', about='Urgent care patients who never reached the ER'),
    dict(clue='direct', say='<b>{n}</b> clinic patients were admitted directly. ER admissions spent a median <b>{board}</b> boarding first.', about='Direct admissions against boarding in the ER'),
    dict(clue='early_back', say='Early step-downs came back <b>{pct}%</b> of the time ({n} of {of}), against <b>{pct2}%</b> after on-time discharges.', about='Returns after early and on-time discharges'),
    dict(clue='esi3_peak', say='ESI 3 patients reaching the ER 11:00–21:00 waited a median <b>{peak} min</b> for a provider, against <b>{off} min</b> at other hours (anyone who left unseen counts as waiting until they left).', about='ESI 3 waits at peak and off-peak hours'),
]
END = [
    dict(outcome='back', label='Came back to the ER', color=RET, rule='Came back to an ER door within 30 days'),
    dict(outcome='lower', label='Stepped down to a nursing facility, transferred, or still in', color='#d9b860', rule='Not back where they live by day 30, transferred, or stepped down to a nursing facility (a resident going back to their own facility is home)'),
    dict(outcome='adm', label='Admitted, then home', color='#a9a2e8', rule='A ward or ICU stay, then home'),
    dict(outcome='erhome', label='ER or observation, then home', color='#f2b8a6', rule='Seen in the ER (and maybe observation), then home'),
    dict(outcome='lwbs', label='Left the ER unseen', color='#c9c6bb', rule='Left the waiting room without being seen'),
    dict(outcome='noer', label='Not sent to the ER', color='#9fcfc6', rule='Treated at urgent care or a clinic, never at an ER door'),
]
CLOCKS = [
    dict(clock='aligned', label='From first contact', toast='From first contact: every patient’s clock starts at their own first contact', why='Every patient’s clock starts at their own first contact, so their journeys line up',
         loop_seconds='54', hold_end='.13', pre='.035', pre_minutes='60', tau='30', knee_t='14400', knee_u='.9', knee_label='even pace after day 10 →', finale_at='.9997'),
    dict(clock='wall', label='Calendar week', title='One week, hour by hour', toast='Calendar week: everyone on real time, so the daily tide shows', why='Everyone on real time, so the daily peaks and valleys show',
         loop_seconds='66', hold_end='.12', pre='.02', pre_minutes='60', finale_at='.9995', strip_height='96',
         census_label='People in the ER (line, its own scale, peak at right) · away from home by place (areas)', census_label_short='Areas: away from home · line: in the ER'),
]
TICKS = [('aligned', t, l, r) for t, l, r in [(0, 'start', '1'), (60, '1h', '1'), (240, '4h', ''), (720, '12h', ''), (1440, '1d', '1'), (4320, '3d', ''), (10080, '7d', '1'), (14400, '10d', ''), (43200, '30d', '1')]]
BEATS = [
    ('aligned', -60, 4, 'Everyone starts at home, or in a nursing facility', '', ''),
    ('aligned', 4, 50, 'Five ways in. The ring around each crowd shows its mix of ways in', 'Five ways in, one row each: compare them stage by stage', ''),
    ('aligned', 50, 420, 'Triage sorts by acuity. Waits turn amber past target, red at twice it', '', ''),
    ('aligned', 420, 2400, 'Admissions board, then go up. Dots grow as cost accrues', '', ''),
    ('aligned', 2400, 4300, 'Early step-downs go to nursing facilities or home: hollow dots', '', ''),
    ('aligned', 4300, 14400, 'Some come back: coral loops, and a dashed ring that stays', '', 'returns'),
    ('aligned', 14400, 43100, 'Days 10 to 30 run faster: the last returns, the last discharges', '', ''),
    ('aligned', 43100, 99999, 'Day 30: how each way in went', '', ''),
    # the calendar week's captions: the code fills {blanks} from the data (when arrivals peak, when the ER is fullest and emptiest)
    ('wall', -60, 330, 'Monday, small hours. Last week’s patients are still in the ER and the beds', '', ''),
    ('wall', 330, 2040, 'On an average day arrivals peak around {arr_peak}, and the ER is fullest in {crowd_part} ({crowd_peak})', '', ''),
    ('wall', 2040, 5760, 'The same tide every day: busiest around {crowd_peak}, quietest around {crowd_low}', '', ''),
    ('wall', 5760, 7200, 'Each night the map darkens; the line under it is the ER’s own tide', '', ''),
    ('wall', 7200, 10050, 'The weekend: clinics close and urgent care gets busier', '', ''),
    ('wall', 10050, 20160, 'The week, hour by hour', '', ''),
]
CARD = [   # the patient card, top to bottom: key, label, layer(s), field
    ('now', 'Now', 'care', 'status'), ('via', 'Came in via', 'care', 'channel'), ('acuity', 'Acuity', 'care', 'esi'), ('condition', 'Condition', 'care', 'dx'),
    ('d2p', 'Door to provider', 'care', 'door_to_provider'), ('outcome', '30-day outcome', 'care', 'outcome'), ('back', 'Came back by day 30?', 'care', 'ret'),
    ('clinicians', 'Clinicians', 'care', 'attending'), ('payer', 'Payer', 'fin|care', 'payer'), ('allowed', 'Allowed so far', 'fin', 'allowed'), ('paid', 'Expected paid', 'fin', 'paid_total'),
    ('zone_median', 'Median time here', 'care', ''), ('zone_accruing', 'Accruing', 'fin', 'allowed'),
]
TEXTS = [
    ('side_title', 'Compare the ways in'), ('side_click', 'Click a row to show only that way in.'),
    ('side_caveat', 'Clues in this synthetic data. The generator’s assumptions put these differences there: they show the kind of question this answers, not facts about care.'),
    ('finale_title', 'Day 30: how each way in went'), ('finale_sub', 'One outcome per patient, the most serious first. Numbers are patients.'),
    ('finale_note', '“Home” is where the patient lives: residents of a nursing facility go back to it. A median of {visit} is one ER visit at the store’s reference rates. Allowed by day 30: {total} for {n} synthetic patients. The generator’s assumptions put these differences there.'),
    ('week_title', 'The week, hour by hour'), ('week_sub', 'Darker is busier (from zero to each grid’s busiest hour). Each row is a day, each cell an hour; the bars above are an average day.'),
    ('week_arrivals', 'Arrivals at the ER door, returns included'), ('week_crowd', 'People in the ER, on the half hour'),
    ('week_note', 'Synthetic. The rhythms are the generator’s own: hour-of-day profiles per way in, and weekday factors (Monday walk-ins ×1.15 and clinic appointments ×1.1, clinics closed at the weekend, urgent care ×1.3 then). A lead-in week runs before Monday, so the ER and beds are already in use. This shows what the calendar view can surface, not facts about care.'),
    ('zone_wayin', 'Everyone who first came in this way, over 30 days'),
    ('footnote', '*In the ER, on the first-contact clock: a week of arrivals shares one clock, so ER counts stack seven days. The calendar clock shows the week as it happened. The thin ring around each crowd is its mix of ways in. A dashed coral ring marks anyone who has come back. Synthetic: {n} invented patients. Payers, facilities, clinicians, diagnosis codes, charge rates and paid ratios come from the Pinwheel stage-A inputs so the fields match Studio. Waits come from a small ER simulation. “Early step-down” and “came back” are labels for this picture, not DERPYBase rules (episodes of care are stage C).'),
    ('lanes_label', 'Lanes by way in'), ('lanes_why', 'One row per way in, so the intakes can be compared stage by stage'),
    ('search_hint', 'Find a patient, code, payer…'),
]
SETTINGS = [
    dict(key='width', value='1000', about='The map\'s width in map units'), dict(key='height', value='560', about='The map\'s height in map units'),
    dict(key='transit', value='.013', about='The share of the loop a dot takes to travel between zones'),
    dict(key='return_color', value=RET, about='The colour of a return: the dashed loop back to an ER door, and the ring that stays'),
    dict(key='default_color', value='status', about='The colour mode the page opens on'), dict(key='default_size', value='cost', about='The size mode the page opens on'),
    dict(key='zone_ring', value='channel', mode='channel', about='The thin ring around every crowd shows its mix of ways in, so the intakes stay visible all month'),
    dict(key='lane_top', value='66', about='Where the first swim-lane starts, in map units'), dict(key='lane_bottom', value='640', about='Where the last swim-lane ends'),
    dict(key='visit_allowed', value='2060', about='One ER visit at the store\'s reference rates (00761 plus PX-ED3), quoted on the day-30 card'),
]


def tables():
    T = {'bands': BANDS, 'stages': STAGES, 'zones': Z, 'layers': LAYERS, 'clocks': CLOCKS, 'focuses': FOCUS}
    T['fields'] = [dict(field=f, label=l, layer=ly, type=ty, role=ro, about=ab, series=se, unit=u, derived=de, flag=fl, rare=ra, source=so)
                   for f, l, ly, ty, ro, ab, se, u, de, fl, ra, so in FIELDS]
    T['colormodes'] = [dict(mode=m, label=l, layer=ly, field=f, why=w, **(RAMP if m == 'allowed' else {})) for m, l, ly, f, w, _ in COLOR]
    T['cats'] = [dict(mode=m, key=k, value=v, label=l, color=c, **x) for m, _, _, _, _, cs in COLOR for k, v, l, c, x in cs]
    T['sizemodes'] = SIZES
    T['kpis'] = KPIS
    T['clues'] = CLUES
    T['outcomes'] = END
    T['ticks'] = [dict(clock=c, t=str(t), label=l, on_ribbon=r) for c, t, l, r in TICKS]
    T['beats'] = [dict(clock=c, n=str(i + 1), t0=str(a), t1=str(b), text=tx, lanes=ln, focus=fo) for i, (c, a, b, tx, ln, fo) in enumerate(BEATS)]
    T['cardrows'] = [dict(card='patient', row=k, label=l, layer=ly, field=f) for k, l, ly, f in CARD]
    T['texts'] = [dict(key=k, text=t) for k, t in TEXTS]
    T['settings'] = SETTINGS
    for n, rows in T.items():   # every row has every column (blank where it has none), as a spin-off draws it back
        cols = [d['col'] for d in L.parse_cols(dict((s[0], s[3]) for s in SPIN)[n])]
        T[n] = [{c: r.get(c, '') for c in cols} for r in rows]
    return T


def head():
    H = [['pack:journeys', 'label', 'Patient journeys', ''],
         ['pack:journeys', 'about', 'The patient-journeys viz (a DotFlow config) as objects of one shape (entity, attr, value, origin), the same shape as the Studio suite\'s objects, through the same kernel gate. The patients are SYNTHETIC (make_journeys.py)', '']]
    for k, lab, g, isa, ab in KINDS:
        H += [['kind:' + k, 'label', lab, ''], ['kind:' + k, 'glyph', g, ''], ['kind:' + k, 'about', ab, '']] + ([['kind:' + k, 'isa', 'kind:' + isa, '']] if isa else [])
    for n, tg, many, inv, me in RELS:
        H += [['rel:' + n, 'meaning', me, 'inferred'], ['rel:' + n, 'target', tg, '']] + ([['rel:' + n, 'many', many, '']] if many else []) + [['rel:' + n, 'inverse', inv, '']]
    for t, tpl, intpl, cols, nums in SPIN:
        H += [['spinoff:' + t, 'id', tpl, '']] + ([['spinoff:' + t, 'in_tpl', intpl, '']] if intpl else []) + [['spinoff:' + t, 'columns', cols, '']] + ([['spinoff:' + t, 'numbers', nums, '']] if nums else [])
    # where the healthcare semantic layer's rows drop in (another thread keeps these files): fields through the fields
    # spin-off, anything else as tall object rows in this same shape. Both go through the gate with everything else.
    H += [['recipe:healthcare-fields', 'file', 'semantic-layer/ux/journeys/rows/healthcare-fields.csv', ''], ['recipe:healthcare-fields', 'through', 'spinoff:fields', ''],
          ['recipe:healthcare-fields', 'kept_as', 'intake', ''], ['recipe:healthcare-fields', 'gives_origin', 'inherited', ''],
          ['recipe:healthcare-fields', 'about', 'The healthcare semantic layer\'s fields (rare fields, biomarkers, derived fields, eligibility flags), one row a field, in the fields spin-off\'s columns', ''],
          ['recipe:healthcare-objects', 'file', 'semantic-layer/ux/journeys/rows/healthcare-objects.csv', ''], ['recipe:healthcare-objects', 'kept_as', 'tall', ''],
          ['recipe:healthcare-objects', 'gives_origin', 'inherited', ''],
          ['recipe:healthcare-objects', 'about', 'Any other healthcare semantic-layer objects (layers, kinds, terms, more fields) as rows of this same shape: entity, attr, value, origin', '']]
    for a, me in TERMS.items():
        H += [['term:' + a, 'meaning', me, 'inferred'], ['term:' + a, 'type', 'text', 'inferred']]
    return H


def main():
    H = head()
    O0 = L.Objects(H)
    sp = L.spinoffs(O0)
    res = L.resolver(set())
    T = tables()
    own = []
    for t, rows in T.items():
        own += sp[t].transpose(rows, '', res)
    O = L.Objects(H + own)
    bad = L.gate(O, allow_dangling=())
    for t, s in sp.items():
        got = s.project(O)
        if got != T[t]:
            bad.append('%s does not come back the same: %d rows vs %d; first difference %r' % (t, len(got), len(T[t]), next(((a, b) for a, b in zip(got, T[t]) if a != b), None)))
    if bad:
        raise SystemExit('\n'.join(bad[:30]))
    Ow = L.Objects(H + own)   # grouped by object, as the suite's file is
    L.write_tall(os.path.join(J, 'rows', 'objects.csv'), [r for e in Ow.order for r in Ow.by[e]])
    for name, cols in (('healthcare-fields.csv', [d['col'] for d in sp['fields'].cols]), ('healthcare-objects.csv', list(L.COLS))):
        p = os.path.join(J, 'rows', name)
        if not os.path.exists(p):
            with open(p, 'w', encoding='utf-8') as f:
                f.write(','.join(cols) + '\n')
    print('wrote rows/objects.csv:', len(H + own), 'rows;', len(Ow.order), 'objects')


if __name__ == '__main__':
    main()
