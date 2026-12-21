# SPDX-License-Identifier: Apache-2.0
"""Synthetic patient journeys for the dot-flow viz.

    python make_journeys.py            # writes journeys.json next to this file

Everything here is SYNTHETIC. No row comes from a real person, and no row is a stage-A store row.
What is borrowed from the Pinwheel store, so the picture stays consistent with Studio:
  - payers BB / HW / EC, their plans or aid categories, and their age mix (the three eligibility files);
  - facility, clinician and nursing-home names (providers.csv);
  - diagnosis codes and descriptions (codes_dx.csv);
  - allowed rates per charge code (codes_charge.csv: 00761 ED, 00712 inpatient day, 00745 observation, 00730 skilled nursing);
  - each payer's paid-to-allowed ratio, measured on the store's claim lines for those charge codes.
Everything else (arrival rhythm, triage mix, waits, lengths of stay, step-downs, returns) is a seeded model below.
The answer key (data/stage-a/planted/) is never opened.

The ER part is a small discrete-event simulation (priority queue for treatment bays, so waits grow when the
department is busy). What happens after the ER is sampled per patient. Returns re-enter the ER with sampled times,
not through the queue (a simplification, said in the output's notes).
"""
import csv, glob, heapq, json, math, os, random, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, '..', '..', '..', 'data', 'stage-a', 'inputs')
SEED = 20261202
DAYS = 7                    # arrivals over one synthetic week, Monday 00:00 to Sunday 24:00
LEAD = 7                    # plus a lead-in week before it, so the calendar week opens on a hospital and ER already in use
HORIZON = 30 * 1440         # follow everyone for 30 days after their first ER arrival
BAYS, FAST = 16, 4          # treatment bays, fast-track chairs (ESI 4-5)
R = random.Random(SEED)

def rows(name):
    with open(os.path.join(INPUTS, name), newline='') as f:
        return list(csv.DictReader(f))

def money(s):
    s = (s or '').replace('$', '').replace(',', '').strip()
    try: return float(s)
    except ValueError: return None

# ---------------------------------------------------------------- borrowed from the store
CHG = {r['code']: (r['description'], float(r['reference_price'])) for r in rows('codes_charge.csv')}
DX = {r['code']: r['description'] for r in rows('codes_dx.csv')}
PRV = {r['provider_id']: r for r in rows('providers.csv')}
def prv(name): return next(p['name'] for p in PRV.values() if p['name'] == name)

def paid_ratio():
    """Median paid / allowed per payer over the store's positive raw lines for the charge codes this viz prices.
    Raw lines, not settled claim chains: reversals (negative lines) are skipped, which is good enough for a synthetic picture."""
    cols = {'bb': ('code', 'allowed_amt', ('paid_amt', 'paid_amount')), 'hw': ('code', 'allowed_delta', ('paid_delta',)),
            'ec': ('code', 'allowed', ('paid',))}
    out, n = {}, {}
    want = {'761', '712', '745', '730'}          # R-CODE-CLEAN: charge codes may arrive without their leading zeros
    for p, (cc, ac, pcs) in cols.items():
        rs = []
        for f in sorted(glob.glob(os.path.join(INPUTS, f'{p}_claims_lines_*.csv'))):
            for r in csv.DictReader(open(f, newline='')):
                if (r.get(cc) or '').strip().lstrip('0') not in want: continue
                al = money(r.get(ac)); pv = next((money(r.get(k)) for k in pcs if r.get(k) not in (None, '')), None)
                if al and pv is not None and al > 0 and pv >= 0: rs.append(pv / al)
        out[p.upper()] = round(statistics.median(rs), 3) if rs else None; n[p.upper()] = len(rs)
    return out, n
RATIO, RATIO_N = paid_ratio()
RATIO_SRC = {k: (f'store lines (median of {RATIO_N[k]} positive raw lines)' if v else 'no matching store lines: assumed 0.33') for k, v in RATIO.items()}
RATIO = {k: (v or 0.33) for k, v in RATIO.items()}
RATIO['NONE'] = 0.0     # self-pay: allowed is shown, expected paid by a payer is zero

def plan_mix():
    bb = [r['plan_code'] for r in rows('bb_eligibility.csv') if r['plan_code'].strip()]
    hw = [r['plan_code'] for r in rows('hw_eligibility.csv') if r['plan_code'].strip()]
    ec = [r['aid_category'] for r in rows('ec_eligibility.csv') if r['aid_category'].strip() not in ('', 'N/A', 'NULL', 'UNK')]
    return {'BB': bb, 'HW': hw, 'EC': ec}
PLANS = plan_mix()

ED = prv('Copperbeech Regional Hospital'); OTHER_HOSP = prv('Thistledown Medical Center')
SNFS = [prv('Halyard Point Skilled Nursing'), prv('Tamarind Rehabilitation and Care')]
ED_DOC = prv('Dr. Ivo Brandt'); HOSPITALIST = prv('Dr. Nadia Orme')
CARDIO = prv('Dr. Selma Corrigan'); ORTHO = prv('Dr. Wes Garrow'); PSYCH = prv('Dr. Lena Moravec'); NEPH = prv('Dr. Rafael Imre')

# ---------------------------------------------------------------- the model (synthetic)
# dx: group, ESI weights (1..5), age weights (0, 1-17, 18-44, 45-64, 65+), dispo weights (home, obs, ward, icu, xfer),
# expected inpatient days, specialist
C = [
 ('R07.9',    'Chest pain',      (0, 30, 60, 10, 0),  (0, 0, 3, 5, 4),  (55, 35, 9, 0.5, 0.5), 1.5, CARDIO),
 ('I21.4',    'Heart',           (12, 80, 8, 0, 0),   (0, 0, 0.3, 3, 5), (0, 3, 60, 35, 2),     3.8, CARDIO),
 ('I50.9',    'Heart',           (4, 46, 50, 0, 0),   (0, 0, 0.2, 2, 6), (18, 14, 60, 7, 1),    4.5, CARDIO),
 ('J44.9',    'Breathing',       (3, 37, 60, 0, 0),   (0, 0, 0.5, 4, 5), (40, 12, 42, 5, 1),    4.0, HOSPITALIST),
 ('J18.9',    'Breathing',       (5, 35, 60, 0, 0),   (0.3, 1, 2, 3, 5), (40, 8, 45, 6, 1),     4.2, HOSPITALIST),
 ('J45.909',  'Breathing',       (1, 24, 60, 15, 0),  (0.2, 4, 4, 2, 1), (82, 10, 7, 1, 0),     2.0, HOSPITALIST),
 ('J06.9',    'Minor illness',   (0, 0, 10, 55, 35),  (1, 6, 5, 2, 1),   (99, 1, 0, 0, 0),      1.0, HOSPITALIST),
 ('H66.90',   'Minor illness',   (0, 0, 5, 55, 40),   (1.5, 7, 1, 0.3, 0.2), (99.5, 0.5, 0, 0, 0), 1.0, HOSPITALIST),
 ('S93.401A', 'Injury',          (0, 0, 15, 75, 10),  (0, 3, 5, 3, 1),   (99, 1, 0, 0, 0),      1.0, ORTHO),
 ('S61.411A', 'Injury',          (0, 0, 25, 70, 5),   (0, 2, 5, 3, 1),   (99, 1, 0, 0, 0),      1.0, ORTHO),
 ('S82.201A', 'Injury',          (0, 15, 70, 15, 0),  (0, 2, 4, 3, 2),   (60, 8, 30, 0, 2),     3.0, ORTHO),
 ('S72.001A', 'Injury',          (3, 47, 50, 0, 0),   (0, 0, 0.1, 1, 6), (4, 2, 88, 4, 2),      5.5, ORTHO),
 ('S06.0X0A', 'Injury',          (2, 25, 60, 13, 0),  (0.3, 4, 4, 2, 2), (72, 22, 4, 1, 1),     1.5, HOSPITALIST),
 ('N39.0',    'Infection',       (0, 10, 60, 30, 0),  (0.3, 1, 3, 2, 4), (68, 8, 23, 0.5, 0.5), 3.2, HOSPITALIST),
 ('L03.115',  'Infection',       (0, 5, 70, 25, 0),   (0, 1, 3, 3, 3),   (62, 8, 29, 0.5, 0.5), 3.5, HOSPITALIST),
 ('M54.50',   'Pain',            (0, 0, 20, 70, 10),  (0, 0.5, 5, 4, 2), (96, 3, 1, 0, 0),      1.0, HOSPITALIST),
 ('G43.909',  'Pain',            (0, 5, 55, 35, 5),   (0, 1, 6, 3, 0.5), (93, 6, 1, 0, 0),      1.0, HOSPITALIST),
 ('F41.1',    'Mental health',   (0, 5, 50, 40, 5),   (0, 1, 6, 3, 1),   (88, 6, 1, 0, 5),      1.0, PSYCH),
 ('F32.A',    'Mental health',   (0, 30, 60, 10, 0),  (0, 1.5, 5, 3, 1), (55, 8, 7, 0, 30),     3.0, PSYCH),
 ('E11.9',    'Chronic',         (0, 15, 70, 15, 0),  (0, 0.5, 2, 5, 4), (70, 10, 19, 1, 0),    2.8, HOSPITALIST),
 ('N18.6',    'Chronic',         (8, 52, 40, 0, 0),   (0, 0, 1, 4, 4),   (35, 10, 45, 9, 1),    3.5, NEPH),
]
ESI_TARGET = {1: 5, 2: 10, 3: 30, 4: 60, 5: 120}      # door-to-provider targets in minutes (synthetic rule rows)
TREAT_MED = {1: 200, 2: 210, 3: 180, 4: 75, 5: 50}    # median minutes in a bay
AGE_BANDS = ['0', '1-17', '18-44', '45-64', '65+']
AGE_RANGE = {'0': (0, 0), '1-17': (1, 17), '18-44': (18, 44), '45-64': (45, 64), '65+': (65, 96)}
HOURLY = [3, 2.4, 2, 1.7, 1.6, 1.8, 2.6, 3.8, 5.2, 6.3, 6.9, 7, 6.9, 6.7, 6.6, 6.6, 6.7, 6.8, 6.6, 6.1, 5.4, 4.7, 4, 3.4]
UC_HOURS = [0] * 8 + [4, 6, 7, 7, 6, 6, 6, 6, 7, 7, 6, 5, 3] + [0] * 3          # urgent care open 08:00-21:00
CLINIC_HOURS = [0] * 8 + [6, 8, 8, 6, 3, 6, 8, 7, 5] + [0] * 7                   # clinic acute slots 08:00-17:00
# first contacts per day by intake channel (synthetic)
CHANNELS = {'Walk-in': (92, HOURLY), 'Ambulance': (24, HOURLY), 'Urgent care': (46, UC_HOURS),
            'Clinic appointment': (30, CLINIC_HOURS), 'Nursing facility': (6, HOURLY)}
WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
# weekday rhythm per way in: clinics are closed at the weekend, urgent care picks up the slack, Monday walk-ins run high
DAY_F = {'Walk-in': (1.15, 1.04, 1, 1, .98, .92, .9), 'Ambulance': (1, 1, 1, 1, 1.04, 1.08, 1.04),
         'Urgent care': (.92, .9, .9, .9, 1, 1.35, 1.3), 'Clinic appointment': (1.1, 1, 1, 1, .95, 0, 0), 'Nursing facility': (1,) * 7}
# condition-group multipliers per channel: who tends to come in which door
MULT = {
 'Walk-in': {},
 'Ambulance': {'Heart': 3, 'Injury': 1.6, 'Breathing': 2, 'Minor illness': .12, 'Pain': .5, 'Mental health': 1.6, 'Chronic': 1.5},
 'Nursing facility': {'Heart': 2.5, 'Breathing': 2.5, 'Infection': 2.5, 'Injury': 1.5, 'Minor illness': .1, 'Pain': .3, 'Mental health': .3, 'Chronic': 1.5},
 'Urgent care': {'Minor illness': 2, 'Injury': 1.3, 'Infection': 1.3, 'Heart': .15, 'Chronic': .3, 'Mental health': .4},
 'Clinic appointment': {'Chronic': 4, 'Heart': 2, 'Breathing': 1.6, 'Infection': 1.2, 'Minor illness': .6, 'Injury': .25, 'Mental health': 1.5},
}
BASE_W = [6, 1.2, 2.2, 2.6, 2.6, 2.8, 9, 4, 6, 5, 2, 1.4, 3, 4, 3, 5, 3, 2.5, 1.6, 2, 1.2]
PCPS = [p['name'] for p in PRV.values() if p['kind'] == 'PCP']

def pick(weights, items=None):
    items = items if items is not None else list(range(len(weights)))
    return R.choices(items, weights=weights)[0]
def logn(med, sig): return med * math.exp(R.gauss(0, sig))

def make_patient(t, channel):
    # condition first (each door sees a different mix), then an age that fits it, then a payer that fits the age
    w = [bw * MULT[channel].get(c[1], 1) * (0.3 if channel == 'Clinic appointment' and c[0] == 'I21.4' else 1)
         * (0.4 if channel == 'Urgent care' and c[0] in ('S72.001A', 'S82.201A') else 1) for bw, c in zip(BASE_W, C)]
    cond = R.choices(C, weights=w)[0]
    dx, grp, esiw, agew, dispo, exp_days, spec = cond
    if channel == 'Nursing facility': agew = (0, 0, 0, 0.3, 6)
    band = pick(agew, AGE_BANDS)
    lo, hi = AGE_RANGE[band]; age = R.randint(max(lo, 70) if channel == 'Nursing facility' and band == '65+' else lo, hi)
    if band == '65+': payer = pick((85, 6, 4, 5), ['HW', 'BB', 'EC', 'NONE'])
    elif band in ('0', '1-17'): payer = pick((40, 56, 4), ['BB', 'EC', 'NONE'])
    else: payer = pick((52, 32, 16), ['BB', 'EC', 'NONE'])
    if channel == 'Clinic appointment' and payer == 'NONE': payer = pick((60, 40), ['BB', 'EC'])
    if payer == 'EC':
        kids = [p for p in PLANS['EC'] if p.startswith('CHIP')]; adults = [p for p in PLANS['EC'] if not p.startswith('CHIP')]
        plan = R.choice(kids if age < 19 and kids else adults or PLANS['EC'])
    elif payer == 'NONE': plan = 'Self-pay'
    else: plan = R.choice(PLANS[payer])
    esi = pick(esiw, [1, 2, 3, 4, 5])
    if age >= 75 and esi > 2 and R.random() < 0.25: esi -= 1
    if channel in ('Ambulance', 'Nursing facility') and esi > 2 and R.random() < 0.3: esi -= 1
    if channel in ('Urgent care', 'Clinic appointment') and esi <= 2 and R.random() < 0.55: esi += 1
    return {'start': t, 'channel': channel, 'dx': dx, 'dx_desc': DX.get(dx, dx), 'cond': grp, 'esi': esi, 'age': age,
            'age_band': band, 'sex': R.choice('FM'), 'payer': payer, 'plan': plan, 'dispo_w': dispo,
            'exp_days': exp_days, 'spec': spec, 'weekday': WEEKDAYS[int(t // 1440) % 7],
            'hour': int(t % 1440 // 60), 'pcp': R.choice(PCPS) if channel == 'Clinic appointment' else ''}

# ---------------------------------------------------------------- first contacts, and what happens before the ER door
pts = []
for d in range(-LEAD, DAYS):
    for ch, (per_day, prof) in CHANNELS.items():
        for h in range(24):
            lam = per_day * DAY_F[ch][d % 7] * prof[h] / sum(prof)
            n = sum(1 for _ in range(int(lam * 4) + 1) if R.random() < lam / (int(lam * 4) + 1))   # binomial, mean lam
            for _ in range(n): pts.append(make_patient(d * 1440 + h * 60 + R.random() * 60, ch))
pts.sort(key=lambda p: p['start'])
week_pts = [p for p in pts if p['start'] >= 0]
for i, p in enumerate(week_pts): p['id'] = f'SYN-{i+1:04d}'
for i, p in enumerate(p for p in pts if p['start'] < 0): p['id'] = f'SYN-L{i+1:04d}'   # lead-in week: background on the calendar clock

for p in pts:
    ch, t = p['channel'], p['start']; pre = []
    p['origin'] = 'snf' if ch == 'Nursing facility' else 'home'
    if ch == 'Walk-in':
        pre = [('walk', t)]; p['arrive'] = t + R.uniform(2, 6)
    elif ch in ('Ambulance', 'Nursing facility'):
        pre = [('amb', t)]; p['arrive'] = t + R.uniform(12, 28)
    elif ch == 'Urgent care':
        pre = [('uc', t)]; t += logn(50, 0.35)
        refer = {1: .95, 2: .85, 3: .33, 4: .05, 5: .02}[p['esi']]
        if R.random() < refer:
            p['referred'] = 'Sent to the ER by urgent care'
            if p['esi'] <= 2: pre.append(('amb', t)); p['arrive'] = t + R.uniform(12, 25)
            else: pre.append(('walk', t + R.uniform(15, 35))); p['arrive'] = pre[-1][1] + R.uniform(2, 6)
        else: p['done_pre'] = ('home', t, 'Treated at urgent care')
    elif ch == 'Clinic appointment':
        pre = [('clinic', t)]; t += logn(38, 0.3)
        r = R.random()
        da, er = {1: (.4, .6), 2: (.45, .5), 3: (.12, .12), 4: (.01, .02), 5: (0, .01)}[p['esi']]
        if r < da: p['direct'] = t                                   # direct admission: skips the ER
        elif r < da + er:
            p['referred'] = 'Sent to the ER by the clinic'
            pre.append(('walk', t + R.uniform(20, 45))); p['arrive'] = pre[-1][1] + R.uniform(2, 6)
        else: p['done_pre'] = ('home', t, 'Seen at the clinic')
    p['pre'] = pre

er = [p for p in pts if 'arrive' in p]

# ---------------------------------------------------------------- the ER: door, triage, wait for a bay (priority), treatment
for p in er:
    p['triaged'] = p['arrive'] + (0.5 if p['esi'] == 1 else R.uniform(2, 9))
    p['triage_done'] = p['triaged'] + (0.5 if p['esi'] == 1 else R.uniform(3, 9))
    p['patience'] = R.uniform(70, 260) if p['esi'] >= 4 else (R.uniform(180, 420) if p['esi'] == 3 else 1e9)
free = {'main': BAYS, 'fast': FAST}
queue = {'main': [], 'fast': []}
ev = [(p['triage_done'], 0, 'queue', i) for i, p in enumerate(er)]
heapq.heapify(ev)
import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("lane()", "code/fork/semantic-layer/ux/journeys/make_journeys")
def lane(p): return 'fast' if p['esi'] >= 4 else 'main'
def start(i, now):
    p = er[i]; p['bay'] = now
    dur = max(20, logn(TREAT_MED[p['esi']], 0.45))
    p['bay_end'] = now + dur
    if p['esi'] <= 3 and R.random() < 0.8:          # imaging or labs, a side trip inside the stay
        a = now + R.uniform(0.15, 0.35) * dur; p['tests'] = (a, min(p['bay_end'] - 5, a + R.uniform(25, 70)))
    heapq.heappush(ev, (p['bay_end'], 1, 'free', i))
while ev:
    now, _, kind, i = heapq.heappop(ev); p = er[i]
    if kind == 'queue':
        L = lane(p)
        if L == 'fast' and free['fast'] == 0 and free['main'] > 3: L = 'main'   # spill to the main side when it is quiet
        if free[L] > 0: free[L] -= 1; p['lane_used'] = L; start(i, now)
        else:
            heapq.heappush(queue[L], (p['esi'], p['arrive'], i)); p['lane_used'] = L
            heapq.heappush(ev, (now + p['patience'], 2, 'leave', i))
    elif kind == 'leave':
        if 'bay' not in p and not p.get('lwbs'):
            p['lwbs'] = now
            for L in queue: queue[L] = [q for q in queue[L] if q[2] != i]; heapq.heapify(queue[L])
    elif kind == 'free':
        L = p['lane_used']; free[L] += 1
        while queue[L] and free[L] > 0:
            _, _, j = heapq.heappop(queue[L])
            if 'bay' in er[j] or er[j].get('lwbs'): continue
            free[L] -= 1; er[j]['lane_used'] = L; start(j, now)

# ---------------------------------------------------------------- one path per patient, with returns
def seg_list(p):
    """The patient's path as [[zone, t_enter], ...] in minutes since their own first contact, plus flags."""
    t0 = p['start']; P = []; flags = {'early': False, 'returns': 0, 'bounce_early': False, 'r72': False, 'readmit': False}
    def add(z, t):
        t = round(t - t0, 1)
        if t > HORIZON: return False
        if P and P[-1][0] == z: return True
        P.append([z, max(t, P[-1][1] + 0.1 if P else t)]); return True
    origin = p['origin']
    P.append([origin, -60.0])
    for z, t in p['pre']: add(z, t)
    if 'done_pre' in p:
        z, t, outcome = p['done_pre']; add(z, t); p['outcome'] = outcome; return P, flags
    if 'direct' in p:
        p['outcome'] = 'Direct admission from the clinic'
        return after_er(p, P, flags, 'direct', p['direct'], t0, origin, origin, add, first=True)
    add('door', p['arrive'])
    if p.get('lwbs'):
        add('wait', p['triage_done']); add(origin, p['lwbs']); p['outcome'] = 'Left the ER without being seen'
        return P, flags
    if p['bay'] - p['triage_done'] > 1: add('wait', p['triage_done'])
    add('treat', p['bay'])
    if 'tests' in p: add('tests', p['tests'][0]); add('treat', p['tests'][1])
    t = p['bay_end']
    home, obs, ward, icu, xfer = p['dispo_w']
    esi_adj = {1: (0, 0, .3, 3, .3), 2: (.6, 1, 1.2, 1.5, 1), 3: (1, 1, 1, .7, 1), 4: (1.6, .5, .2, 0, .5), 5: (2, .2, .05, 0, .2)}[p['esi']]
    age_adj = (0.7, 1, 1.4, 1.5, 1) if p['age'] >= 75 else (1, 1, 1, 1, 1)
    w = [a * b * c for a, b, c in zip((home, obs, ward, icu, xfer), esi_adj, age_adj)]
    d = pick(w, ['home', 'obs', 'ward', 'icu', 'xfer'])
    p['ed_dispo'] = d
    return after_er(p, P, flags, d, t, t0, origin, origin, add, first=True)

def after_er(p, P, flags, d, t, t0, res, frm, add, first):
    """res: where the patient lives (home or a nursing facility); frm: where they came in from this time."""
    exp = p['exp_days']
    back = 'snf' if frm == 'snf' else res                 # a treat-and-release goes back where they came from
    def settle(where, t):
        # someone who lives at home but is staying in a nursing facility goes home after the stay
        if where == 'snf' and res != 'snf': add('home', t + R.uniform(8, 21) * 1440)
    if d == 'home':
        add(back, t)
        p.setdefault('outcome', 'Treated in the ER and released')
        if first and p['esi'] <= 3 and R.random() < 0.05:        # 72-hour return
            flags['r72'] = True
            return bounce(p, P, flags, t + R.uniform(10, 70) * 60, t0, res, back, add)
        settle(back, t); return P, flags
    if d == 'xfer':
        add('board', t); t += logn(150, 0.4); add('xfer', t)
        p.setdefault('outcome', 'Transferred to another hospital')
        t += logn(4, 0.4) * 1440; add(res, t); return P, flags
    if d in ('ward', 'icu'):
        add('board', t); t += max(30, logn(200, 0.6))     # waiting in the ER for a bed
    if d == 'direct':
        t += logn(150, 0.4); d = 'ward'                   # waiting at the clinic for a bed, then straight up
    if d == 'obs':
        add('obs', t); t += logn(22, 0.25) * 60
        if R.random() < 0.15: d = 'ward'
        else:
            add(back, t); p.setdefault('outcome', 'Observation, then home'); settle(back, t); return P, flags
    if d == 'icu':
        add('icu', t); t += logn(2.2, 0.35) * 1440        # early is judged on the ward stay against the ward expectation
    add('ward', t)
    pressure = R.random() < 0.25                          # a full-hospital day: pushed out early
    actual = exp * (R.uniform(0.38, 0.62) if pressure else max(0.7, math.exp(R.gauss(0, 0.28))))
    t_out = t + actual * 1440
    early = actual < 0.68 * exp
    snf_p = (0.55 if p['cond'] in ('Injury', 'Heart', 'Breathing') else 0.2) if p['age'] >= 70 else 0.05
    to = 'snf' if (res == 'snf' or R.random() < snf_p) else 'home'
    if first:
        if not p.get('outcome', '').startswith('Direct'): p['outcome'] = 'Admitted, then ' + ('nursing facility' if to == 'snf' else 'home')
        p['early'] = early; p['actual_days'] = round(actual, 1); p['to'] = to
        flags['early'] = flags['early'] or early
    if not add(to, t_out): return P, flags
    if early: p.setdefault('early_out', []).append(round(t_out - t0, 1))
    back_p = (0.42 if to == 'snf' else 0.26) if early else (0.1 if to == 'snf' else 0.09)
    if flags['returns'] < 2 and R.random() < back_p:
        gap = (R.uniform(0.6, 6) if early else R.uniform(3, 24)) * 1440
        if t_out + gap - t0 < HORIZON - 60:
            if early and first: flags['bounce_early'] = True
            flags['readmit'] = True
            return bounce(p, P, flags, t_out + gap, t0, res, to, add)
    settle(to, t_out)
    return P, flags

def bounce(p, P, flags, t, t0, res, frm, add):
    """A return to the ER: by ambulance from a nursing facility, either way from home; quicker triage, usually admitted."""
    via = 'amb' if frm == 'snf' or R.random() < 0.4 else 'walk'
    if not add(via, t): return P, flags
    flags['returns'] += 1
    t += R.uniform(12, 25) if via == 'amb' else R.uniform(2, 6)
    if not add('door', t): return P, flags
    t += R.uniform(4, 12); add('wait', t); t += R.uniform(8, 60); add('treat', t)
    t += logn(180, 0.4)
    d = pick((22, 10, 58, 10), ['home', 'obs', 'ward', 'icu'])
    return after_er(p, P, flags, d, t, t0, res, frm, add, first=False)

# ---------------------------------------------------------------- per-patient time series: status, allowed so far
PX = {r['code']: (r['description'], float(r['reference_price'])) for r in rows('codes_procedure.csv')}
DAY = 1440
RATE = {  # allowed per minute while in a place (reference prices from codes_charge.csv and codes_procedure.csv)
    'board': (CHG['00712'][1] + PX['PX-IPD'][1]) / DAY, 'ward': (CHG['00712'][1] + PX['PX-IPD'][1]) / DAY,
    'icu': (2 * CHG['00712'][1] + PX['PX-IPD'][1]) / DAY,          # ICU uplift (2x the general day) is synthetic
    'obs': CHG['00745'][1] / DAY, 'snf': CHG['00730'][1] / DAY, 'home': 0, 'xfer': 0, 'amb': 0, 'walk': 0}
# a visit's case rate is spread over the time spent in that visit's places
VISITS = {'door': (('door', 'wait', 'treat', 'tests'), CHG['00761'][1] + PX['PX-ED3'][1]),
          'uc': (('uc',), PX['PX-OV5'][1]), 'clinic': (('clinic',), PX['PX-OV3'][1])}
ZONE_VISIT = {z: k for k, (zs, _) in VISITS.items() for z in zs}
ACUTE = ('amb', 'walk', 'door', 'wait', 'treat', 'tests', 'board')

def series(p, P, flags):
    status, allowed = [], [[P[0][1], 0.0]]
    def st(t, s):
        if not status or status[-1][1] != s: status.append([round(max(0, t), 1), s] if t >= 0 else [round(t, 1), s])
    total = 0.0; left_once = False; span = None; door = None
    early_out = set(p.get('early_out', []))
    for k, (z, t) in enumerate(P):
        nxt = min(P[k + 1][1] if k + 1 < len(P) else HORIZON, HORIZON)
        t_acc = max(t, 0)                                         # nothing accrues before the first contact
        if z == 'door': door = t
        if z in ZONE_VISIT:
            key = ZONE_VISIT[z]; zs, price = VISITS[key]
            if z == zs[0] or span is None or span[0] != key:     # a new visit starts: find where it ends
                j = k
                while j + 1 < len(P) and P[j + 1][0] in zs and P[j + 1][0] != zs[0]: j += 1
                end = P[j + 1][1] if j + 1 < len(P) else min(t + 240, HORIZON)
                if key == 'door' and not any(P[i][0] == 'treat' for i in range(k, j + 1)): price = 0   # left without being seen: not billed
                span = (key, t, end, price)
            _, a, b, price = span
            total += price * max(0, min(nxt, b) - t_acc) / max(1, b - a) if nxt > t_acc else 0
        else:
            span = None
            rate = 0 if (z == 'snf' and p['origin'] == 'snf') else RATE[z]   # a resident's own nursing home is not episode cost
            total += rate * max(0, nxt - t_acc)
        allowed.append([round(nxt, 1), round(total, 2)])
        # status: ok (on track), watch (delayed), early (stepped down early: watch for a return), danger
        if t < 0: st(t, 'ok'); continue
        if z in ('home', 'snf'):
            if P[k - 1][0] == 'wait': st(t, 'watch')                        # left without being seen
            elif t in early_out:
                st(t, 'early')
                if t + 7 * 1440 < nxt: st(t + 7 * 1440, 'ok')                 # a week later, no longer "just stepped down"
            else: st(t, 'ok')
            left_once = True; continue
        if left_once and z in ACUTE: st(t, 'danger'); continue           # came back
        if z == 'wait':
            tgt = ESI_TARGET[p['esi']]; d0 = door if door is not None else t   # targets run from the door, as on the card
            if p['esi'] == 1: st(t, 'danger'); continue
            st(t, 'ok' if d0 + tgt > t else 'watch')
            if d0 + tgt > t and d0 + tgt < nxt: st(d0 + tgt, 'watch')
            if d0 + 2 * tgt < nxt: st(max(t, d0 + 2 * tgt), 'danger')
        elif z == 'board':
            st(t, 'ok')
            if t + 120 < nxt: st(t + 120, 'watch')
            if t + 360 < nxt: st(t + 360, 'danger')
        elif z == 'icu': st(t, 'danger')
        elif z in ('amb', 'door', 'treat', 'tests'): st(t, 'danger' if p['esi'] == 1 else 'ok')
        else: st(t, 'ok')
    return status, allowed

def where_snf(P): return R.choice(SNFS) if any(z == 'snf' for z, _ in P) else ''

items = []
for p in pts:
    P, flags = seg_list(p)
    status, allowed = series(p, P, flags)
    total_allowed = allowed[-1][1]
    ret = ('Bounced back after early step-down' if flags['bounce_early'] else
           'Back to the ER after a stay' if flags['readmit'] else 'Returned within 72 h' if flags['r72'] else 'No return')
    door = next((t for z, t in P if z == 'door'), None)
    first_treat = next((t for z, t in P if z == 'treat'), None)
    seen_er = door is not None
    items.append({
        'id': p['id'], 'lead': p['start'] < 0, 'path': P, 'start': math.floor(p['start'] * 10) / 10,   # minutes from Monday 00:00 of the synthetic week (rounded down: stays in its hour)
        'a': {
            'channel': p['channel'], 'referred': p.get('referred', ''), 'esi': p['esi'], 'cond': p['cond'],
            'dx': p['dx'], 'dx_desc': p['dx_desc'], 'age': p['age'], 'age_band': p['age_band'], 'sex': p['sex'],
            'payer': p['payer'], 'plan': p['plan'], 'weekday': p['weekday'], 'hour': p['hour'],
            'facility': ED, 'ed_doc': ED_DOC if seen_er else '', 'pcp': p['pcp'],
            'attending': p['spec'] if any(z in ('ward', 'icu', 'obs') for z, _ in P) else '',
            'seen_er': seen_er,
            'door_to_provider': round(first_treat - door) if (seen_er and first_treat is not None and first_treat > door) else None,
            'er_hour': int(p['arrive'] % 1440 // 60) if 'arrive' in p else None,
            'waited_until_left': round(p['lwbs'] - p['arrive']) if p.get('lwbs') else None,
            'target': ESI_TARGET[p['esi']], 'outcome': p.get('outcome', ''), 'ret': ret, 'returns': flags['returns'],
            'early': bool(p.get('early')), 'exp_days': p['exp_days'], 'actual_days': p.get('actual_days'),
            'snf_name': where_snf(P), 'xfer_name': OTHER_HOSP if any(z == 'xfer' for z, _ in P) else '',
            'allowed_total': round(total_allowed), 'paid_total': round(total_allowed * RATIO[p['payer']]),
            'ratio': RATIO[p['payer']],
        },
        's': {'status': status, 'allowed': allowed},
    })

@_dfork.said("pct()", "code/fork/semantic-layer/ux/journeys/make_journeys")
def pct(n, d): return round(100 * n / d, 1) if d else 0
all_items, items = items, [i for i in items if not i['lead']]   # the summary is the week's patients
summary = {'patients': len(items), 'lead_in': len(all_items) - len(items), 'by_channel': {}}
for ch in CHANNELS:
    I = [i for i in items if i['a']['channel'] == ch]
    summary['by_channel'][ch] = {'n': len(I), 'to_er': sum(i['a']['seen_er'] for i in I),
                                 'admitted': sum(any(z in ('ward', 'icu') for z, _ in i['path']) for i in I),
                                 'returns': sum(i['a']['returns'] > 0 for i in I)}
for k, f in (('lwbs', lambda i: i['a']['outcome'].startswith('Left')), ('early', lambda i: i['a']['early']),
             ('bounce_early', lambda i: i['a']['ret'].startswith('Bounced')),
             ('readmit', lambda i: i['a']['ret'] in ('Back to the ER after a stay', 'Bounced back after early step-down')),
             ('r72', lambda i: i['a']['ret'] == 'Returned within 72 h')):
    summary[k] = sum(1 for i in items if f(i))
out = {
    'synthetic': True,
    'title': 'Thirty days from first contact',
    'subtitle': f"{len(items)} synthetic patients from one week of first contacts around {ED}, each followed for 30 days. Watch them on one clock from each patient's first contact, or on the calendar week as it happened (with a lead-in week of {len(all_items) - len(items)} more in the background).",
    'seed': SEED, 'horizon': HORIZON, 'week': {'days': DAYS, 'names': WEEKDAYS, 'starts': 'Monday 00:00'}, 'summary': summary,
    'rates': {k: {'desc': d, 'allowed': v} for k, (d, v) in list(CHG.items()) + list(PX.items())
              if k in ('00761', '00712', '00745', '00730', 'PX-ED3', 'PX-IPD', 'PX-OV5', 'PX-OV3')},
    'paid_ratio': RATIO, 'paid_ratio_source': RATIO_SRC, 'targets': ESI_TARGET,
    'notes': [
        'Synthetic: no real person and no stage-A store row. Names of payers, facilities and clinicians, diagnosis codes, charge rates and paid ratios come from the Pinwheel inputs so it reads like Studio.',
        'Not stage-C episode logic: "early step-down", "bounce-back" and the status colours are labels for this picture, not DERPYBase rules.',
        'Urgent care is priced as a complex office visit (PX-OV5) and a clinic visit as a standard one (PX-OV3), because the store has no urgent-care code. Ambulance rides are not priced: the store has no ambulance code.',
        'The ER is a small simulation (16 bays, 4 fast-track chairs, priority by acuity), so waits grow on busy afternoons. Returns skip the queue and use sampled times, so the treatment area can hold more people than it has bays.',
        'A lead-in week of synthetic patients (ids SYN-L...) runs before Monday 00:00, so the calendar week opens on an ER and hospital already in use. They appear only on the calendar clock, as background; every count, table and clue is about the week\'s patients.',
        'Arrival rhythms are invented: hour-of-day profiles per way in, and weekday factors (Monday walk-ins x1.15 and clinic appointments x1.1, clinics closed at the weekend, urgent care x1.3 then).',
        'ICU days are priced at twice the general inpatient day (00712). That uplift is invented for this picture.',
        'Boarding in the ER is priced as an inpatient day on top of the ER visit. Leaving without being seen is not billed. A nursing-home resident\'s own facility days are not counted; a stay after a hospital discharge is. Transfers are billed by the other hospital and not counted here.',
        'Allowed accrues over time in each place (a visit\'s case rate is spread over the visit); expected paid = allowed x the payer\'s paid ratio on the store\'s lines for these charge codes. Self-pay shows allowed with no payer paid.',
    ],
    'items': all_items,
}
with open(os.environ.get('JOURNEYS_OUT') or os.path.join(HERE, 'journeys.json'), 'w') as f:
    json.dump(out, f, separators=(',', ':'))
print(json.dumps(summary), 'paid ratios', RATIO, RATIO_SRC)
