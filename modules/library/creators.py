#!/usr/bin/env python3
"""Creators behind artistic sources, as rows: who made it, how they want to be credited (name, thumbnail, links,
support), whether they welcome use, and whether they welcome AI projects. Two passes rank them for the library and
Studio: what people demonstrably love and share, and a lift-up pass for lesser-known creators who welcome it.

rows/creators.csv   one creator: credit fields, welcome + evidence (a URL and their words), ai_ok + evidence, status
rows/signals.csv    one love or reach signal: what it counts and the count at which it reads as "loved"
rows/observations.csv one counted value: creator, signal, value, the page it came from, when
rows/settings.csv   loved_love_min, loved_reach_min, lift_love_min, lift_reach_max, art_kinds
rows/creator_rules.csv the general rule in words: include who already put themselves out there in a way that fits (C1),
                    leave out who fails the Mister Rogers test (C2) or said no to AI (C3)
rows/neighbour_checks.csv one quick controversy check per creator against C2: result, what was searched, sources
rows/tracks.csv     the playlist and sample kits: one track or kit, its creator (who must be featured), set, genre, mood

A creator is featured only when they said yes (their own words or the open licence they chose), haven't said no to AI
projects, passed a neighbour check (nothing that demeans people), and a person approved the row. Everyone else is listed with the reason and how to ask.
Run: python3 modules/library/creators.py   (prints both passes)
"""
import datetime, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as L

FIELDS = ['creator', 'name', 'kind', 'size', 'homepage', 'links', 'thumbnail', 'thumbnail_from', 'licence', 'credit_line',
          'welcome', 'welcome_evidence', 'ai_ok', 'ai_evidence', 'support', 'contact', 'status', 'found_by', 'checked_at']
WELCOME = {'own-words', 'open-licence', 'reserved', 'unknown'}
AI_OK = {'yes', 'no', 'unasked', 'concerned'}   # concerned: they spoke up about AI; we wait until we know we're welcome
RESULTS = {'clear', 'fail', 'unclear'}
SIZES = {'solo', 'studio', 'org'}


class Book:
    def __init__(self, base=None, lib=None):
        self.lib = lib or L.Lib(base)
        b = base or L.ROWS
        self.creators, self.signals, self.obs = L.rows('creators', b), L.rows('signals', b), L.rows('observations', b)
        self.rules, self.checks = L.rows('creator_rules', b), L.rows('neighbour_checks', b)
        self.tracks = L.rows('tracks', b)
        self.composers = L.rows('historical_composers', b)
        self.set = {s['key']: s['value'] for s in self.lib.t['settings']}

    def num(self, k): return float(self.set[k])


def valid_day(value):
    try:
        return datetime.date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False


def gate(book, c):
    """'' or why the creator row is refused."""
    miss = [k for k in ('creator', 'name', 'kind', 'size', 'homepage', 'licence', 'welcome', 'welcome_evidence', 'ai_ok', 'found_by', 'checked_at') if not (c.get(k) or '').strip()]
    if miss: return f'missing {", ".join(miss)}'
    if not valid_day(c['checked_at']): return 'checked_at must be a date'
    if c['kind'] not in book.set.get('art_kinds', '').split('|'): return f'kind {c["kind"]!r} is not one of art_kinds'
    if c['size'] not in SIZES: return f'size must be one of {sorted(SIZES)}'
    urls = [c['homepage'], c['thumbnail'], c['support']] + [u for u in c['links'].split('|') if u]
    if any(u and not L.valid_https(u) for u in urls): return 'every link and the thumbnail must be https'
    if c['welcome'] not in WELCOME: return f'welcome must be one of {sorted(WELCOME)}'
    if c['ai_ok'] not in AI_OK: return f'ai_ok must be one of {sorted(AI_OK)}'
    if c['welcome'] != 'unknown' and not re.search(r'https://[^/\s]+', c['welcome_evidence']): return 'welcome evidence must cite the page it came from'
    if c['ai_ok'] in ('yes', 'no', 'concerned') and not re.search(r'https://[^/\s]+', c['ai_evidence']): return 'an AI yes or no must cite the page it came from'
    if c['licence'] not in {l['licence'] for l in book.lib.t['licences']}: return f'licence {c["licence"]!r} has no row in licences.csv'
    if c['thumbnail'] and not c['thumbnail_from'].strip(): return 'a thumbnail must say where it comes from'
    if c.get('status') not in L.STATUSES: return f'status must be one of {sorted(L.STATUSES)}'
    if sum(x['creator'] == c['creator'] for x in book.creators) > 1: return f'creator {c["creator"]!r} appears twice'
    return ''


def gate_obs(book, o):
    if o['creator'] not in {c['creator'] for c in book.creators}: return f'no creator {o["creator"]!r}'
    if o['signal'] not in {s['signal'] for s in book.signals}: return f'no signal {o["signal"]!r}'
    try:
        if not math.isfinite(float(o['value'])) or float(o['value']) < 0: return 'a count cannot be negative'
    except ValueError: return f'value {o["value"]!r} is not a number'
    if not L.valid_https(o['source']): return 'every count cites the https page it came from'
    if not valid_day(o['observed_at']): return 'observed_at must be a date'
    return ''


def gate_check(book, k):
    """A neighbour check: a known creator, a result, what was searched; a fail names the lens it fails and cites a page."""
    if k['creator'] not in {c['creator'] for c in book.creators}: return f'no creator {k["creator"]!r}'
    if k['result'] not in RESULTS: return f'result must be one of {sorted(RESULTS)}'
    if not k['searched'].strip(): return 'say what was searched, even when nothing was found'
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', k['checked_at']): return 'checked_at must be a date'
    srcs = [u for u in k['sources'].split('|') if u]
    if any(not L.valid_https(u) for u in srcs): return 'every source must be https'
    if k['result'] == 'fail':
        if not srcs: return 'a fail must cite the page that shows it'
        lens = {x for r in book.rules if r['rule'] == 'C2' for x in r['lens'].split('|')}
        if not k['lens'] or any(x not in lens for x in k['lens'].split('|')): return f'a fail must name the lens it fails, from {sorted(lens)}'
    if sum(x['creator'] == k['creator'] for x in book.checks) > 1: return f'two checks for {k["creator"]!r}: keep the latest'
    return ''


def check(book):
    bad = [(c['creator'], gate(book, c)) for c in book.creators] + [(f"{o['creator']}:{o['signal']}", gate_obs(book, o)) for o in book.obs]
    bad += [(f"check:{k['creator']}", gate_check(book, k)) for k in book.checks]
    bad += [(f"track:{t['track']}", gate_track(book, t)) for t in book.tracks]
    return [b for b in bad if b[1]]


def featured(book, c):
    """'' when the creator can be featured, else the reason (in their words where we have them)."""
    reason = gate(book, c)
    if reason: return reason
    if c['status'] != 'approved': return 'waiting for a person to approve the row'
    if c['ai_ok'] == 'no': return c['ai_evidence']
    if c['ai_ok'] == 'concerned': return 'spoke up about AI, so we wait until we know we are welcome (Will, 2026-12-07): ' + c['ai_evidence']
    if c['welcome'] == 'reserved': return c['welcome_evidence']
    if c['welcome'] == 'unknown': return 'no word yet on whether they want this; ask first'
    use = {l['licence']: l['use'] for l in book.lib.t['licences']}.get(c['licence'])
    if use not in ('derive', 'derive-share'): return f'licence {c["licence"]} is refused'
    k = next((k for k in book.checks if k['creator'] == c['creator']), None)
    if not k: return 'no neighbour check yet (rule C2): search for anything that demeans people, and record what was found'
    if k['result'] == 'fail': return 'fails the Mister Rogers test (rule C2): ' + k['finding']
    if k['result'] == 'unclear': return 'neighbour check unclear, a person decides: ' + k['finding']
    return ''


def scores(book, creator):
    """love: mean over love signals of log(v+1)/log(loved_at+1), capped at 1. reach: the largest reach count, or None."""
    S = {s['signal']: s for s in book.signals}; love, reach = [], None
    for o in (o for o in book.obs if o['creator'] == creator):
        if gate_obs(book, o): continue
        s, v = S[o['signal']], float(o['value'])
        if s['kind'] == 'love': love.append(min(1.0, math.log(v + 1) / math.log(float(s['loved_at']) + 1)))
        elif s['kind'] == 'reach': reach = max(reach or 0, v)
    return (sum(love) / len(love) if love else None), reach


def passes(book):
    """The two lists Studio and the library show, plus everyone left out and why."""
    loved, lift, welcome, ask = [], [], [], []
    for c in book.creators:
        why = featured(book, c); love, reach = scores(book, c['creator'])
        k = next((k for k in book.checks if k['creator'] == c['creator']), {})
        card = dict(c, love=love, reach=reach, why_not=why, check=k)
        if why: ask.append(card); continue
        small = (reach is not None and reach < book.num('lift_reach_max')) or (reach is None and c['size'] == 'solo')
        if love is not None and love >= book.num('lift_love_min') and small: card['pass'] = 'lift'; lift.append(card)
        elif (love or 0) >= book.num('loved_love_min') or (reach or 0) >= book.num('loved_reach_min'): card['pass'] = 'loved'; loved.append(card)
        else: card['pass'] = 'welcome'; welcome.append(card)   # they welcome it; we just haven't counted the love yet
    key = lambda c: (-(c['love'] or 0), -(c['reach'] or 0), c['name'].lower())
    loved.sort(key=lambda c: (-(c['reach'] or 0), -(c['love'] or 0), c['name'].lower())); lift.sort(key=key); welcome.sort(key=key)
    return {'loved': loved, 'lift': lift, 'welcome': welcome, 'ask': ask}


# ---- tracks: the playlist and sample kits built from featured creators (rows/tracks.csv)
TRACK_FIELDS = ['track', 'creator', 'credit', 'title', 'kind', 'page', 'licence', 'genre', 'mood', 'length', 'set', 'tags_by', 'note']
KINDS = {'song', 'kit', 'score'}


def gate_track(book, t):
    """'' or why a track row is refused. A track's creator must be featured; a creator with no row (a composer long out of
    copyright) needs a licence we may derive from and a credit line."""
    miss = [k for k in ('track', 'creator', 'credit', 'title', 'kind', 'page', 'licence', 'set') if not (t.get(k) or '').strip()]
    if miss: return f'missing {", ".join(miss)}'
    if t['kind'] not in KINDS: return f'kind must be one of {sorted(KINDS)}'
    if not L.valid_https(t['page']) and not t['page'].startswith('dataset:'): return 'page must be https, or dataset:<id> for a library dataset'
    if t['page'].startswith('dataset:') and t['page'][8:] not in {d['dataset'] for d in book.lib.t['datasets']}: return f'no library dataset {t["page"][8:]!r}'
    if t['length'] and not re.match(r'^\d{1,2}:\d{2}$', t['length']): return 'length must be m:ss'
    use = {l['licence']: l['use'] for l in book.lib.t['licences']}.get(t['licence'])
    if use not in ('derive', 'derive-share'): return f'licence {t["licence"]!r} does not let us use the track'
    c = next((c for c in book.creators if c['creator'].casefold() == t['creator'].strip().casefold()), None)
    if c:
        if c['creator'] != t['creator']: return 'use the exact creator id'
        why = featured(book, c)
        if why: return f'{c["name"]} is not featured: {why}'
        if t['licence'] != c['licence']: return f'licence {t["licence"]} differs from the creator row ({c["licence"]}): cite it in a creator row first'
    else:
        allowed = any(t['creator'] == row['creator'] and t['kind'] == row['kind']
                      and t['licence'] == row['licence'] and t['page'] == 'dataset:' + row['dataset']
                      for row in book.composers)
        if not allowed or book.lib.ds(t['page'][8:])['status'] != 'approved':
            return 'track needs a featured creator or an approved historical score'
    if sum(x['track'] == t['track'] for x in book.tracks) > 1: return f'track {t["track"]!r} appears twice'
    return ''


def playlist(book):
    """Tracks that pass, each with its creator's credit, grouped by set."""
    C = {c['creator']: c for c in book.creators}
    return [dict(t, homepage=C.get(t['creator'], {}).get('homepage', ''), support=C.get(t['creator'], {}).get('support', ''))
            for t in book.tracks if not gate_track(book, t)]


def propose(book, row, observations=()):
    """An AI-found creator: gated, written as proposed (a person approves), with a ledger line either way."""
    row = {k: (row.get(k) or '') for k in FIELDS}; row['status'] = 'proposed'; row['checked_at'] = row['checked_at'] or datetime.date.today().isoformat()
    book.creators.append(row); why = gate(book, row)
    obs = [dict(o, creator=row['creator']) for o in observations]
    if not why:
        for o in obs:
            book.obs.append(o); w = gate_obs(book, o)
            if w: why = 'observation: ' + w; break
    rec = {'proposal': f'P{len(book.lib.t["proposals"]) + 1}', 'dataset': 'creator:' + row['creator'], 'by': row['found_by'],
           'at': datetime.date.today().isoformat(), 'status': 'refused' if why else 'proposed', 'gate': 'creator' if why else '',
           'why': why or ('proposed; ' + (featured(book, row) or 'featured once approved'))}
    book.lib.t['proposals'].append(rec)
    if why:
        book.creators.remove(row); book.obs = [o for o in book.obs if o not in obs]
    return rec


def save(book):
    L.write_rows('creators', book.creators, FIELDS, book.lib.base)
    L.write_rows('observations', book.obs, ['creator', 'signal', 'value', 'source', 'observed_at', 'note'], book.lib.base)
    book.lib.save('proposals', ['proposal', 'dataset', 'by', 'at', 'status', 'gate', 'why'])


def card_json(book):
    p = passes(book); keep = ['creator', 'name', 'kind', 'size', 'homepage', 'links', 'thumbnail', 'thumbnail_from', 'licence', 'credit_line', 'support', 'contact', 'love', 'reach', 'pass', 'why_not', 'welcome', 'ai_ok', 'ai_evidence', 'check']
    S = {s['signal']: s for s in book.signals}
    ev = lambda c: [{'signal': o['signal'], 'unit': S[o['signal']]['unit'], 'kind': S[o['signal']]['kind'], 'value': float(o['value']), 'source': o['source'], 'note': o['note']} for o in book.obs if o['creator'] == c['creator']]
    out = {k: [dict({x: c.get(x) for x in keep}, evidence=ev(c)) for c in v] for k, v in p.items()}
    out['tracks'] = playlist(book)
    return out


if __name__ == '__main__':
    b = Book(); bad = check(b)
    if bad: print('\n'.join(f'REFUSED {k}: {w}' for k, w in bad)); sys.exit(1)
    p = passes(b); f = lambda x: '–' if x is None else f'{x:.2f}' if x <= 1 else f'{x:,.0f}'
    for k, t in (('loved', 'Loved and shared'), ('lift', 'Lift-up pass'), ('welcome', 'Welcome, love not counted yet'), ('ask', 'Not featured: ask first')):
        print(t); [print(f"  {c['name']:<48} love {f(c['love']):>5}  reach {f(c['reach']):>14}  {c['why_not'][:90]}") for c in p[k]]
    pl = playlist(b); print(f'Playlist and kits: {len(pl)} tracks'); [print(f"  {t['set']:<10} {t['title']:<36} {t['credit'][:40]}") for t in pl]
