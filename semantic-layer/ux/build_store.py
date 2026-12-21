#!/usr/bin/env python3
"""DERPYBase Studio draft: build a small semantic-layer model from the stage-A flagship inputs.

DRAFT. A simplified prototype computation for the UX, NOT a flagship build and NOT checked
against the sealed answer key. Rules implemented are listed in model['build']['rules_applied'];
everything else is listed in model['build']['not_built'].

Output: one JSON file shaped like the architecture thread's export_model():
  sem_fields, sem_display_paths, sem_context, sem_pairings, sem_relationships,
  hold_counts, plus facts (member_month rows, claim_event rows per cutoff) for the static app.
"""
import csv, glob, json, os, re, sys, hashlib, datetime as dt
from collections import defaultdict, Counter

IN = sys.argv[1]
OUT = sys.argv[2]
D = dt.date
WIN_START, WIN_END = D(2024, 1, 1), D(2025, 6, 30)

def rd(name):
    with open(os.path.join(IN, name), newline='') as f:
        return list(csv.DictReader(f))

def iso(s):
    # R-DATEFMT-BB: ISO; fallback US M/D/YYYY; M/D/YY means 20YY (applied to every ISO source here)
    if '/' in s:
        m, d, y = s.split('/')
        y = int(y); y = 2000 + y if y < 100 else y
        return D(y, int(m), int(d))
    return D.fromisoformat(s)

def us(s):
    m, d, y = s.split('/')
    return D(int(y), int(m), int(d))

def month(d):
    return f"{d.year:04d}-{d.month:02d}"

def months_between(a, b):
    out, y, m = [], a.year, a.month
    while (y, m) <= (b.year, b.month):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out

ALL_MONTHS = months_between(WIN_START, WIN_END)

def cents(s):
    s = (s or '').strip().replace('$', '').replace(',', '')
    if s == '':
        return 0
    if '.' in s and len(s.split('.')[1]) > 2:
        raise ValueError('over-precise')
    return int(round(float(s) * 100))

receipts = []          # what each step read, wrote, checked
def receipt(step, read, wrote, check):
    receipts.append({'step': step, 'read': read, 'wrote': wrote, 'check': check})

# ---------------------------------------------------------------- reference tables
manifest = {r['batch_id']: r for r in rd('load_manifest.csv')}
cutoffs = rd('report_cutoffs.csv')
xwalk = {(r['source'], r['payer_member_id']): r['member_key'] for r in rd('member_crosswalk.csv')}
providers = {r['npi']: r for r in rd('providers.csv')}
dx_codes = {r['code']: r['description'] for r in rd('codes_dx.csv')}
px_codes = {r['code']: r['description'] for r in rd('codes_procedure.csv')}
px_codes.update({r['code']: r['description'] for r in rd('codes_charge.csv')})
status_dom = rd('status_domains.csv')
rules = rd('rules.csv')
receipt(1, 'load_manifest, report_cutoffs, member_crosswalk, providers, codes_*, status_domains, rules',
        f'{len(xwalk)} crosswalk links, {len(providers)} providers, {len(dx_codes)} dx codes',
        'reference tables have load rows (F-D1)')

# ---------------------------------------------------------------- eligibility -> coverage, member months
holds = []  # {code, payer, entity, field, detail, learned}
member_attr = defaultdict(lambda: defaultdict(dict))  # mk -> attr -> source -> value
spans = defaultdict(list)       # (mk, payer) -> [(start, end_incl, plan)]
unmatched_ids = []

def add_span(src, pmid, start, end_incl, plan, row):
    mk = xwalk.get((src, pmid))
    if not mk:
        unmatched_ids.append((src, pmid))
        holds.append({'code': 'UNMATCHED-ID', 'payer': src, 'entity': pmid, 'field': 'member_key',
                      'detail': 'payer id matches no crosswalk row; a new key waits for curation, never guessed (spec 3)'})
        return None
    if end_incl < start:
        holds.append({'code': 'HOLD-REVERSED-SPAN', 'payer': src, 'entity': mk, 'field': 'coverage_span',
                      'detail': f'{row["source_row_id"]}: start {start} after end {end_incl}; confers no coverage'})
        return mk
    spans[(mk, src)].append((start, end_incl, plan))
    return mk

for r in rd('bb_eligibility.csv'):
    end = iso(r['span_end']) if r['span_end'] and r['span_end'] != '9999-12-31' else WIN_END
    mk = add_span('BB', r['payer_member_id'], iso(r['span_start']), end, r['plan_code'], r)
    if mk:
        member_attr[mk]['dob']['BB'] = r['dob']; member_attr[mk]['sex']['BB'] = r['sex']; member_attr[mk]['zip']['BB'] = r['zip']
for r in rd('hw_eligibility.csv'):
    ex = r['span_end_exclusive']
    end = WIN_END if ex == '9999-12-31' else iso(ex) - dt.timedelta(days=1)
    mk = add_span('HW', r['hw_member_id'], iso(r['span_start']), end, r['plan_code'], r)
    if mk:
        member_attr[mk]['dob']['HW'] = r['dob']; member_attr[mk]['sex']['HW'] = r['sex']; member_attr[mk]['zip']['HW'] = r['zip']
for r in rd('ec_eligibility.csv'):
    if r['status'] == 'S':   # suspended: not covered (status_domains)
        continue
    end = WIN_END if r['span_end'] == '12/31/2099' else us(r['span_end'])
    aid = r['aid_category']
    plan = aid if aid.strip() and aid not in ('NULL', 'N/A', 'UNK') else '(not supplied)'
    mk = add_span('EC', r['recipient_id'], us(r['span_start']), end, plan, r)
    if mk:
        member_attr[mk]['dob']['EC'] = us(r['dob']).isoformat(); member_attr[mk]['sex']['EC'] = r['sex']; member_attr[mk]['zip']['EC'] = r['zip']
receipt(2, 'bb/hw/ec_eligibility',
        f'{sum(len(v) for v in spans.values())} normalized spans for {len({k[0] for k in spans})} members',
        'end dates by R-ENDDATE-BB/HW/EC, open ends by R-OPEN-END, reversed spans held')

def zip5(v):
    """A five-digit ZIP, or None. EC's export drops the leading zero (1625 for 01625), so digits are zero-padded
    back to five; anything that still isn't five digits is not a ZIP and is not used."""
    v = (v or '').strip()
    if v.isdigit():
        v = v.zfill(5)
    return v if re.fullmatch(r'\d{5}', v) else None

def zip3_of(attrs):
    """ZIP3 from every source's ZIP. Never picked: sources that disagree are held, and a member with no usable ZIP in
    any source is '(not recorded)'."""
    z = {z5[:3] for z5 in (zip5(v) for v in attrs['zip'].values()) if z5}
    return z.pop() if len(z) == 1 else '(held: sources disagree)' if z else '(not recorded)'

bad_zip = sorted({v for a in member_attr.values() for v in a['zip'].values() if v and not zip5(v)})
padded_zip = sorted({v for a in member_attr.values() for v in a['zip'].values() if v and zip5(v) and zip5(v) != v.strip()})
receipt(2, 'bb/hw/ec_eligibility zip', f'ZIP3 for {len(member_attr)} members; {len(padded_zip)} ZIPs zero-padded to five digits, '
        f'{len(bad_zip)} not five digits and not used', 'a ZIP is five digits; disagreeing sources are held, never picked')

members = {}
for mk, attrs in member_attr.items():
    dobs = set(attrs['dob'].values())
    rec = {'member_key': mk, 'sex': sorted(set(attrs['sex'].values()))[0], 'zip3': zip3_of(attrs)}
    if len(dobs) > 1:
        rec['dob'] = None
        holds.append({'code': 'HOLD-DOB-CONFLICT', 'payer': '+'.join(sorted(attrs['dob'])), 'entity': mk, 'field': 'dob',
                      'detail': 'sources disagree: ' + ', '.join(f'{s} {v}' for s, v in sorted(attrs['dob'].items()))})
    else:
        rec['dob'] = dobs.pop()
    members[mk] = rec

def age_on(dob, on):
    b = iso(dob)
    # F-C3: age attained the day before the anniversary
    a = on.year - b.year - ((on.month, on.day) < (b.month, b.day))
    # day-before rule: if tomorrow is the birthday, the age is already attained
    nxt = on + dt.timedelta(days=1)
    if (nxt.month, nxt.day) == (b.month, b.day):
        a += 1
    return a

import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("band()", "code/fork/semantic-layer/ux/build_store")
def band(a):
    if a is None: return '(held: DOB conflict)'
    if a < 1: return '0'
    if a < 18: return '1-17'
    if a < 45: return '18-44'
    if a < 65: return '45-64'
    return '65+'

mm_rows = []
for (mk, src), ss in spans.items():
    days = {}
    for (a, b, plan) in ss:
        d = max(a, WIN_START)
        while d <= min(b, WIN_END):
            days.setdefault(d, plan)   # F-E1 union: overlapping days counted once
            d += dt.timedelta(days=1)
    bym = defaultdict(list)
    for d in days:
        bym[month(d)].append(d)
    for m, ds in bym.items():
        y, mo = map(int, m.split('-'))
        first = D(y, mo, 1)
        dob = members[mk]['dob']
        mm_rows.append({'member_key': mk, 'payer': src, 'month': m, 'plan': days[min(ds)],
                        'mm_any': 1, 'mm_mid': 1 if D(y, mo, 15) in days else 0, 'member_days': len(ds),
                        'age_band': band(age_on(dob, first) if dob else None),
                        'sex': members[mk]['sex']})
# dual coverage
payers_in = defaultdict(set)
for r in mm_rows:
    payers_in[(r['member_key'], r['month'])].add(r['payer'])
for r in mm_rows:
    r['dual'] = 'multiple payers' if len(payers_in[(r['member_key'], r['month'])]) > 1 else 'single payer'
receipt(3, 'normalized spans', f'{len(mm_rows)} member-month rows', 'R-MM-ANY, R-MM-MID, R-MD with F-E1 union; F-C3 age rule')

# ---------------------------------------------------------------- claims
def load(pattern):
    rows = []
    for f in sorted(glob.glob(os.path.join(IN, pattern))):
        rows.extend(csv.DictReader(open(f, newline='')))
    return rows

dup_removed = 0
def dedupe(rows):
    global dup_removed
    seen, out = set(), []
    for r in rows:
        k = tuple(r.items())
        if k in seen:
            dup_removed += 1
            continue
        seen.add(k); out.append(r)
    return out

def learned(batch):
    return manifest[batch]['learned_at_utc']

H = {s: dedupe(load(f'{s.lower()}_claims_header_*.csv')) for s in ('BB', 'HW', 'EC')}
L = {s: dedupe(load(f'{s.lower()}_claims_lines_*.csv')) for s in ('BB', 'HW', 'EC')}
receipt(4, 'claims headers and lines, 7 loads per payer', f'{sum(map(len, H.values()))} headers, {sum(map(len, L.values()))} lines; {dup_removed} exact duplicates dropped',
        'R-DUP-EXACT before sequencing (F-D5); R-COLMAP-BB-PAID maps paid_amount to paid_amt')

counts_as = {(r['source'], r['value']): r['counts_as'] for r in status_dom if r['field'] in ('line_status', 'status')}

def line_paid(src, l):
    if src == 'BB': return cents(l.get('paid_amt') or l.get('paid_amount'))
    if src == 'HW': return cents(l['paid_delta'])
    return cents(l['paid'])

def line_allowed(src, l):
    return cents(l['allowed_amt'] if src == 'BB' else l['allowed_delta'] if src == 'HW' else l['allowed'])

def settle(cutoff_iso):
    """Fold each chain over versions learned by the cutoff. Returns (events, held_chains)."""
    events, held = [], []
    # ---- Bluebonnet: replacement (F-A1)
    lines_by = defaultdict(list)
    for l in L['BB']:
        lines_by[(l['batch_id'], l['claim_id'], l['version_no'])].append(l)
    chains = defaultdict(list)
    for h in H['BB']:
        if learned(h['batch_id']) <= cutoff_iso:
            chains[h['claim_id']].append(h)
    for cid, vs in chains.items():
        vs.sort(key=lambda h: (learned(h['batch_id']), int(h['source_seq'])))
        nos = [int(v['version_no']) for v in vs]
        code = None
        if sorted(nos) != list(range(1, len(nos) + 1)): code = 'HOLD-VERSION-SEQ'
        void_at = next((i for i, v in enumerate(vs) if v['freq'] == '8'), None)
        if void_at is not None and void_at < len(vs) - 1: code = 'HOLD-AFTER-VOID'
        last = vs[-1]
        ls = lines_by[(last['batch_id'], cid, last['version_no'])]
        if not code and last['freq'] != '8' and sum(line_paid('BB', l) for l in ls) != cents(last['total_paid']):
            code = 'HOLD-HDR-LINE'
        base = dict(payer='BB', chain=cid, member_key=xwalk.get(('BB', last['payer_member_id'])),
                    svc=last['statement_from'], paid_dt=last['paid_date'], npi=last['billing_npi'],
                    bill_kind=last['bill_kind'], form=last['claim_form'], versions=len(vs),
                    dx=(ls[0]['dx1'] if ls else ''), code=(ls[0]['code'] if ls else ''),
                    learned=learned(last['batch_id']), rule='F-A1 replacement fold')
        if code:
            held.append(dict(base, hold=code, held_source_amount=sum(cents(v['total_paid']) for v in vs)))
            continue
        voided = last['freq'] == '8'
        st = Counter(counts_as.get(('BB', l['line_status']), 'unknown') for l in ls)
        events.append(dict(base, paid=0 if voided else cents(last['total_paid']),
                           allowed=0 if voided else sum(line_allowed('BB', l) for l in ls),
                           billed=0 if voided else cents(last['total_billed']),
                           status='void' if voided else st.most_common(1)[0][0] if st else 'unknown'))
    # ---- Heronwood: deltas (F-A2)
    hl = defaultdict(list)
    for l in L['HW']:
        hl[(l['hw_claim_id'], l['adj_seq'])].append(l)
    chains = defaultdict(list)
    for h in H['HW']:
        if learned(h['batch_id']) <= cutoff_iso:
            chains[h['hw_claim_id']].append(h)
    for cid, rs in chains.items():
        rs.sort(key=lambda h: (learned(h['batch_id']), int(h['source_seq'])))
        seqs = {r['adj_seq']: r for r in rs}
        code = None
        rev_targets = Counter(r['prior_adj_seq'] for r in rs if r['adj_type'] == 'REV')
        if any(c > 1 for c in rev_targets.values()): code = 'HOLD-DUP-REVERSAL'
        for r in rs:
            if r['adj_type'] == 'REV':
                tgt = seqs.get(r['prior_adj_seq'])
                if tgt is None: code = code or 'HOLD-ORPHAN'
                elif tgt['adj_type'] == 'REV': code = code or 'HOLD-REV-OF-REV'
                else:
                    a = {l['line_no']: cents(l['paid_delta']) for l in hl[(cid, tgt['adj_seq'])]}
                    b = {l['line_no']: cents(l['paid_delta']) for l in hl[(cid, r['adj_seq'])]}
                    if any(b.get(k, 0) != -v for k, v in a.items()): code = code or 'HOLD-REV-MISMATCH'
        first = rs[0]
        first_lines = hl[(cid, first['adj_seq'])]
        base = dict(payer='HW', chain=cid, member_key=xwalk.get(('HW', first['hw_member_id'])),
                    svc=first['from_dt'], paid_dt=rs[-1]['paid_dt'], npi=first['billing_npi'],
                    bill_kind=first['bill_kind'], form=first['claim_form'], versions=len(rs),
                    dx=(first_lines[0]['dx1'] if first_lines else ''), code=(first_lines[0]['code'] if first_lines else ''),
                    learned=learned(rs[-1]['batch_id']), rule='F-A2 delta fold')
        if code:
            held.append(dict(base, hold=code, held_source_amount=sum(cents(r['paid_delta']) for r in rs)))
            continue
        all_lines = [l for r in rs for l in hl[(cid, r['adj_seq'])]]
        st = Counter(counts_as.get(('HW', l['line_status']), 'unknown') for l in first_lines)
        events.append(dict(base, paid=sum(cents(r['paid_delta']) for r in rs),
                           allowed=sum(line_allowed('HW', l) for l in all_lines),
                           billed=sum(cents(r['billed_delta']) for r in rs),
                           status=st.most_common(1)[0][0] if st else 'unknown'))
    # ---- East Calder: void and rebill (F-A3)
    el = defaultdict(list)
    for l in L['EC']:
        el[(l['batch_id'], l['source_seq'], l['icn'])].append(l)
    hs = [h for h in H['EC'] if learned(h['batch_id']) <= cutoff_iso]
    by_icn = defaultdict(list)
    for h in hs:
        by_icn[h['icn']].append(h)
    voided = {h['icn'] for h in hs if h['icn_type'] == 'VOID'}
    rebill_of = {}
    for h in hs:
        if h['icn_type'] != 'REBILL': continue
        if h['related_icn']:
            rebill_of[h['icn']] = (h['related_icn'], 'linked by related_icn')
        else:
            n = len(el[(h['batch_id'], h['source_seq'], h['icn'])])
            cands = [o for o in voided for oh in by_icn[o] if oh['icn_type'] == 'ORIG'
                     and oh['recipient_id'] == h['recipient_id'] and oh['billing_npi'] == h['billing_npi']
                     and oh['svc_from'] == h['svc_from'] and oh['svc_to'] == h['svc_to']
                     and len(el[(oh['batch_id'], oh['source_seq'], o)]) == n]
            rebill_of[h['icn']] = (cands[0], 'R-REBILL-LINK policy (one candidate)') if len(cands) == 1 else (None, f'{len(cands)} candidates')
    for icn, rs in by_icn.items():
        rs.sort(key=lambda h: (learned(h['batch_id']), int(h['source_seq'])))
        o = rs[0]
        ls = el[(o['batch_id'], o['source_seq'], icn)]
        base = dict(payer='EC', chain=icn, member_key=xwalk.get(('EC', o['recipient_id'])),
                    svc=us(o['svc_from']).isoformat(), paid_dt=us(rs[-1]['paid']).isoformat() if rs[-1]['paid'] else '',
                    npi=o['billing_npi'], bill_kind=o['bill_kind'], form=o['claim_form'], versions=len(rs),
                    dx=(ls[0]['dx1'] if ls else ''), code=(ls[0]['code'] if ls else ''),
                    learned=learned(rs[-1]['batch_id']), rule='F-A3 void and rebill')
        try:
            hdr_paid = [cents(r['paid_amt']) for r in rs]
        except ValueError:
            held.append(dict(base, hold='HOLD-MONEY-FORMAT', held_source_amount=None)); continue
        if o['icn_type'] == 'VOID':
            held.append(dict(base, hold='HOLD-ORPHAN', held_source_amount=sum(hdr_paid))); continue
        if o['icn_type'] == 'REBILL' and rebill_of.get(icn, (None,))[0] is None:
            held.append(dict(base, hold='HOLD-REBILL-LINK', held_source_amount=sum(hdr_paid),
                             detail=rebill_of.get(icn, (None, ''))[1])); continue
        if sum(cents(l['paid']) for l in ls) != hdr_paid[0]:
            held.append(dict(base, hold='HOLD-HDR-LINE', held_source_amount=sum(hdr_paid))); continue
        is_void = any(r['icn_type'] == 'VOID' for r in rs)
        st = Counter(counts_as.get(('EC', l['status']), 'unknown') for l in ls)
        ev = dict(base, paid=0 if is_void else hdr_paid[0],
                  allowed=0 if is_void else sum(cents(l['allowed']) for l in ls),
                  billed=0 if is_void else cents(o['billed']),
                  status='void' if is_void else st.most_common(1)[0][0] if st else 'unknown')
        if o['icn_type'] == 'REBILL':
            ev['rebill_of'] = rebill_of[icn][0]; ev['rebill_link'] = rebill_of[icn][1]
        events.append(ev)
    for e in events + held:
        e['svc_month'] = e['svc'][:7]
        e['paid_month'] = e['paid_dt'][:7] if e['paid_dt'] else ''
        p = providers.get(e['npi'], {})
        e['provider'] = p.get('name', e['npi']); e['specialty'] = p.get('specialty', '(unknown)'); e['practice'] = p.get('practice') or p.get('name', '')
        e['dx_desc'] = dx_codes.get(e['dx'], '')
        e['paid_usd'] = e.get('paid', 0)
    return events, held

claims_by_cutoff, held_by_cutoff = {}, {}
for c in cutoffs:
    ev, hd = settle(c['as_of_utc'])
    lo, hi = c['service_window_start'][:7], c['service_window_end'][:7]
    claims_by_cutoff[c['cutoff_id']] = [e for e in ev if lo <= e['svc_month'] <= hi]
    held_by_cutoff[c['cutoff_id']] = [e for e in hd if lo <= e['svc_month'] <= hi]
    receipt(5, f'claims learned by {c["as_of_utc"]}', f'{len(claims_by_cutoff[c["cutoff_id"]])} settled events, {len(held_by_cutoff[c["cutoff_id"]])} held chains',
            f'{c["cutoff_id"]}: F-A1/F-A2/F-A3 folds, F-A4 holds excluded from totals')

def maturity(cut):
    k = D.fromisoformat(cut['as_of_utc'][:10])
    out = {}
    for m in ALL_MONTHS:
        y, mo = map(int, m.split('-'))
        nxt = D(y + (mo == 12), mo % 12 + 1, 1)
        end = nxt - dt.timedelta(days=1)
        out[m] = 'mature' if (k - end).days >= 90 else 'incomplete'
    return out

cut_meta = {c['cutoff_id']: dict(c, maturity=maturity(c),
            window=[c['service_window_start'][:7], c['service_window_end'][:7]]) for c in cutoffs}

# ---------------------------------------------------------------- dictionary (sem_*), drafted
# Context below is AI-drafted from the repo's rules and decisions: origin 'inferred', approval 'proposed',
# each with came_from naming its source. Rule text itself is inherited from approved rules (revision 1.2).
model = json.load(open(os.path.join(os.path.dirname(__file__), 'dictionary.json')))

# value pages for dims, from status_domains and data
hold_codes = {r['value']: r['meaning'] for r in status_dom if r['field'] == 'hold_code'}

# hold counts per field per cutoff (hold_counts(recorded_cutoff, valid_on))
hc = []
for cid in cut_meta:
    hd = held_by_cutoff[cid]
    bycode = Counter(h['hold'] for h in hd)
    for fid in ('paid', 'allowed', 'billed', 'claim_events', 'pmpm'):
        hc.append({'field': fid, 'recorded_cutoff': cid, 'count': len(hd), 'by_code': bycode,
                   'held_source_amount': sum(h['held_source_amount'] or 0 for h in hd),
                   'unavailable': sum(1 for h in hd if h['held_source_amount'] is None)})
    elig = [h for h in holds]
    for fid, codes in (('dob', {'HOLD-DOB-CONFLICT'}), ('age_band', {'HOLD-DOB-CONFLICT'}),
                       ('mm_any', {'HOLD-REVERSED-SPAN', 'UNMATCHED-ID'}), ('mm_mid', {'HOLD-REVERSED-SPAN', 'UNMATCHED-ID'}),
                       ('member_days', {'HOLD-REVERSED-SPAN', 'UNMATCHED-ID'}), ('member_key', {'UNMATCHED-ID'})):
        sel = [h for h in elig if h['code'] in codes]
        if sel:
            hc.append({'field': fid, 'recorded_cutoff': cid, 'count': len(sel), 'by_code': Counter(h['code'] for h in sel)})
model['hold_counts'] = hc
model['holds_detail'] = {'eligibility': holds, 'claims': held_by_cutoff}
model['hold_code_meanings'] = hold_codes

# dimension value observed counts (for value wiki pages)
vc = defaultdict(Counter)
for e in claims_by_cutoff['CUT-FINAL']:
    vc['claim_status'][e['status']] += 1; vc['bill_kind'][e['bill_kind']] += 1; vc['specialty'][e['specialty']] += 1
for r in mm_rows:
    vc['plan'][r['plan']] += 1; vc['age_band'][r['age_band']] += 1
model['value_counts'] = vc
model['status_domains'] = status_dom
model['rules'] = [{'rule_id': r['rule_id'], 'version': r['version'], 'kind': r['kind'], 'statement': r['statement'], 'status': r['status']} for r in rules]

intake = []
for src in ('BB', 'HW', 'EC'):
    for h in H[src]:
        if src == 'BB': svc, amt = h['statement_from'], h['total_paid']
        elif src == 'HW': svc, amt = h['from_dt'], h['paid_delta']
        else: svc, amt = us(h['svc_from']).isoformat(), h['paid_amt']
        try: c = cents(amt)
        except ValueError: c = 0
        intake.append({'payer': src, 'svc_month': svc[:7], 'raw_paid': c, 'learned': learned(h['batch_id'])})
model['facts'] = {
    'intake_claim_header': intake,
    'member_month': mm_rows,
    'claim_event': claims_by_cutoff,
    'claim_held': held_by_cutoff,
}
model['members'] = len(members)
# ZIP3 per member, for the map. Restricted in the dictionary: Studio's read layer masks it in tables, and only the
# map and crosstab read it, as areas suppressed below k members. Sources that disagree are held, never picked.
model['member_zip3'] = {mk: rec['zip3'] for mk, rec in members.items()}
model['cutoffs'] = cut_meta
model['months'] = ALL_MONTHS
src_digest = hashlib.sha256()
for f in sorted(glob.glob(os.path.join(IN, '*.csv'))):
    src_digest.update(open(f, 'rb').read())
def _built_at():
    """A reproducible build time, so re-running the documented command leaves the tree clean.
    SOURCE_DATE_EPOCH wins (the reproducible-builds convention); otherwise the time of the last
    commit that touched the inputs or this builder; otherwise now."""
    if os.environ.get('SOURCE_DATE_EPOCH'):
        return dt.datetime.fromtimestamp(int(os.environ['SOURCE_DATE_EPOCH']), dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    try:
        import subprocess
        out = subprocess.run(['git', 'log', '-1', '--format=%ct', '--', IN, os.path.abspath(__file__)],
                             cwd=os.path.dirname(os.path.abspath(__file__)), capture_output=True, text=True, timeout=10).stdout.strip()
        if out:
            return dt.datetime.fromtimestamp(int(out), dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    except Exception:
        pass
    return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
model['build'] = {
    'status': 'Invented data, computed in this page by a simplified build (not the flagship build); not compared with the sealed answer key.',
    'built_at': _built_at(),
    'inputs_sha256': src_digest.hexdigest(),
    'receipts': receipts,
    'rules_applied': ['R-DATEFMT-BB/EC/HW', 'R-ENDDATE-BB', 'R-ENDDATE-HW', 'R-ENDDATE-EC', 'R-OPEN-END', 'R-MM-ANY', 'R-MM-MID', 'R-MD', 'F-E1 (union)',
                      'F-C3 (age)', 'R-DUP-EXACT', 'R-COLMAP-BB-PAID', 'F-A1', 'F-A2 (incl. REV checks)', 'F-A3 + R-REBILL-LINK',
                      'F-A4 (held excluded, diagnostic shown)', 'R-HDR-LINE', 'R-LAG-90 (maturity only)', 'F-D4 cutoffs'],
    'not_built': ['stay events, nights and SNF days (R-EVENT-*, R-STAY-NIGHTS, R-SNF-*)', 'payer precedence (F-B*)',
                  'near-duplicates (R-DUP-NEAR), resubmission links (R-RESUB-BB)', 'R-EXPECTED-LOADS completeness',
                  'HOLD-EQUAL-SEQ, HOLD-BRANCH, HOLD-CYCLE, date and code validity holds', 'line-level settlement (claim-level only)',
                  'unduplicated member months across payers'],
}
json.dump(model, open(OUT, 'w'), separators=(',', ':'), default=lambda o: dict(o) if isinstance(o, Counter) else str(o))
print('members', len(members), 'mm rows', len(mm_rows), 'elig holds', Counter(h['code'] for h in holds))
for cid in cut_meta:
    ev = claims_by_cutoff[cid]
    print(cid, 'events', len(ev), 'held', Counter(h['hold'] for h in held_by_cutoff[cid]), 'paid $', sum(e['paid'] for e in ev) / 100)
print('dups removed', dup_removed)
