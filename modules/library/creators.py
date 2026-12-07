#!/usr/bin/env python3
"""Creators behind artistic sources, as rows: who made it, how they want to be credited (name, thumbnail, links,
support), whether they welcome use, and whether they welcome AI projects. Two passes rank them for the library and
Studio: what people demonstrably love and share, and a lift-up pass for lesser-known creators who welcome it.

rows/creators.csv   one creator: credit fields, welcome + evidence (a URL and their words), ai_ok + evidence, status
rows/signals.csv    one love or reach signal: what it counts and the count at which it reads as "loved"
rows/observations.csv one counted value: creator, signal, value, the page it came from, when
rows/settings.csv   loved_love_min, loved_reach_min, lift_love_min, lift_reach_max, art_kinds

A creator is featured only when they said yes (their own words or the open licence they chose), haven't said no to AI
projects, and a person approved the row. Everyone else is listed with the reason and how to ask.
Run: python3 modules/library/creators.py   (prints both passes)
"""
import datetime, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import library as L

FIELDS = ['creator', 'name', 'kind', 'size', 'homepage', 'links', 'thumbnail', 'thumbnail_from', 'licence', 'credit_line',
          'welcome', 'welcome_evidence', 'ai_ok', 'ai_evidence', 'support', 'contact', 'status', 'found_by', 'checked_at']
WELCOME = {'own-words', 'open-licence', 'reserved', 'unknown'}
AI_OK = {'yes', 'no', 'unasked'}
SIZES = {'solo', 'studio', 'org'}


class Book:
    def __init__(self, base=None, lib=None):
        self.lib = lib or L.Lib(base)
        b = base or L.ROWS
        self.creators, self.signals, self.obs = L.rows('creators', b), L.rows('signals', b), L.rows('observations', b)
        self.set = {s['key']: s['value'] for s in self.lib.t['settings']}

    def num(self, k): return float(self.set[k])


def gate(book, c):
    """'' or why the creator row is refused."""
    miss = [k for k in ('creator', 'name', 'kind', 'size', 'homepage', 'licence', 'welcome', 'welcome_evidence', 'ai_ok', 'found_by', 'checked_at') if not (c.get(k) or '').strip()]
    if miss: return f'missing {", ".join(miss)}'
    if c['kind'] not in book.set.get('art_kinds', '').split('|'): return f'kind {c["kind"]!r} is not one of art_kinds'
    if c['size'] not in SIZES: return f'size must be one of {sorted(SIZES)}'
    urls = [c['homepage'], c['thumbnail'], c['support']] + [u for u in c['links'].split('|') if u]
    if any(u and not u.startswith('https://') for u in urls): return 'every link and the thumbnail must be https'
    if c['welcome'] not in WELCOME: return f'welcome must be one of {sorted(WELCOME)}'
    if c['ai_ok'] not in AI_OK: return f'ai_ok must be one of {sorted(AI_OK)}'
    if c['welcome'] != 'unknown' and 'https://' not in c['welcome_evidence']: return 'welcome evidence must cite the page it came from'
    if c['ai_ok'] in ('yes', 'no') and 'https://' not in c['ai_evidence']: return 'an AI yes or no must cite the page it came from'
    if c['licence'] not in {l['licence'] for l in book.lib.t['licences']}: return f'licence {c["licence"]!r} has no row in licences.csv'
    if c['thumbnail'] and not c['thumbnail_from'].strip(): return 'a thumbnail must say where it comes from'
    if c.get('status') not in L.STATUSES: return f'status must be one of {sorted(L.STATUSES)}'
    if sum(x['creator'] == c['creator'] for x in book.creators) > 1: return f'creator {c["creator"]!r} appears twice'
    return ''


def gate_obs(book, o):
    if o['creator'] not in {c['creator'] for c in book.creators}: return f'no creator {o["creator"]!r}'
    if o['signal'] not in {s['signal'] for s in book.signals}: return f'no signal {o["signal"]!r}'
    try:
        if float(o['value']) < 0: return 'a count cannot be negative'
    except ValueError: return f'value {o["value"]!r} is not a number'
    if not o['source'].startswith('https://'): return 'every count cites the https page it came from'
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', o['observed_at']): return 'observed_at must be a date'
    return ''


def check(book):
    bad = [(c['creator'], gate(book, c)) for c in book.creators] + [(f"{o['creator']}:{o['signal']}", gate_obs(book, o)) for o in book.obs]
    return [b for b in bad if b[1]]


def featured(book, c):
    """'' when the creator can be featured, else the reason (in their words where we have them)."""
    if c['status'] != 'approved': return 'waiting for a person to approve the row'
    if c['ai_ok'] == 'no': return c['ai_evidence']
    if c['welcome'] == 'reserved': return c['welcome_evidence']
    if c['welcome'] == 'unknown': return 'no word yet on whether they want this; ask first'
    use = {l['licence']: l['use'] for l in book.lib.t['licences']}.get(c['licence'])
    if use == 'refuse': return f'licence {c["licence"]} is refused'
    return ''


def scores(book, creator):
    """love: mean over love signals of log(v+1)/log(loved_at+1), capped at 1. reach: the largest reach count, or None."""
    S = {s['signal']: s for s in book.signals}; love, reach = [], None
    for o in (o for o in book.obs if o['creator'] == creator):
        s, v = S[o['signal']], float(o['value'])
        if s['kind'] == 'love': love.append(min(1.0, math.log(v + 1) / math.log(float(s['loved_at']) + 1)))
        elif s['kind'] == 'reach': reach = max(reach or 0, v)
    return (sum(love) / len(love) if love else None), reach


def passes(book):
    """The two lists Studio and the library show, plus everyone left out and why."""
    loved, lift, ask = [], [], []
    for c in book.creators:
        why = featured(book, c); love, reach = scores(book, c['creator'])
        card = dict(c, love=love, reach=reach, why_not=why)
        if why: ask.append(card); continue
        small = (reach is not None and reach < book.num('lift_reach_max')) or (reach is None and c['size'] == 'solo')
        if love is not None and love >= book.num('lift_love_min') and small: card['pass'] = 'lift'; lift.append(card)
        elif (love or 0) >= book.num('loved_love_min') or (reach or 0) >= book.num('loved_reach_min'): card['pass'] = 'loved'; loved.append(card)
        else: card['pass'] = ''; ask.append(dict(card, why_not='not enough counted love or reach yet: add an observation'))
    key = lambda c: (-(c['love'] or 0), -(c['reach'] or 0), c['name'].lower())
    loved.sort(key=lambda c: (-(c['reach'] or 0), -(c['love'] or 0), c['name'].lower())); lift.sort(key=key)
    return {'loved': loved, 'lift': lift, 'ask': ask}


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
    p = passes(book); keep = ['creator', 'name', 'kind', 'size', 'homepage', 'links', 'thumbnail', 'thumbnail_from', 'licence', 'credit_line', 'support', 'contact', 'love', 'reach', 'pass', 'why_not', 'welcome', 'ai_ok']
    S = {s['signal']: s for s in book.signals}
    ev = lambda c: [{'signal': o['signal'], 'unit': S[o['signal']]['unit'], 'kind': S[o['signal']]['kind'], 'value': float(o['value']), 'source': o['source'], 'note': o['note']} for o in book.obs if o['creator'] == c['creator']]
    return {k: [dict({x: c.get(x) for x in keep}, evidence=ev(c)) for c in v] for k, v in p.items()}


if __name__ == '__main__':
    b = Book(); bad = check(b)
    if bad: print('\n'.join(f'REFUSED {k}: {w}' for k, w in bad)); sys.exit(1)
    p = passes(b); f = lambda x: '–' if x is None else f'{x:.2f}' if x <= 1 else f'{x:,.0f}'
    for k, t in (('loved', 'Loved and shared'), ('lift', 'Lift-up pass'), ('ask', 'Not featured: ask first')):
        print(t); [print(f"  {c['name']:<48} love {f(c['love']):>5}  reach {f(c['reach']):>14}  {c['why_not'][:90]}") for c in p[k]]
