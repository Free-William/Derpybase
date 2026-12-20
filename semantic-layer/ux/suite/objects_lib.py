"""One object concept for the suite (objects-spec fork). Every object is an entity with rows of one shape,
entity,attr,value,origin (spec merge 5, section 1: header, values, relationships and dictionary are views of one tall
table). An attribute is a relationship when the pack declares it with a rel: object (C5); its value is another
entity's id. A kind is an entity too (kind:calc), with isa rows to its parents, and behaviours attach to kinds with on
rows, so an object gets its kind's behaviours by inheritance (spec 2, standing rules and scoped overrides).

Wide tables are spin-offs (C4): a spinoff: object says how to draw one from the objects and, read backwards, how to
take one in (an intake recipe). The same rows run both ways, here and in objects.js, so the old per-feature tables the
suite's code reads are generated, never kept.

    python objects_lib.py --selftest     known-bad inputs the gate must refuse (spec 13.3: a check that can't fail is decoration)
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COLS = ('entity', 'attr', 'value', 'origin')
ORIGINS = ('observed', 'inferred', 'inherited', 'supplied')
SEED = ('meaning', 'type', 'unit', 'allowed', 'blank_meaning', 'owner', 'grain', 'period_anchor')   # the kernel's fixed meta-keys (spec 4.1)


def read_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def read_tall(path):
    return [[r['entity'], r['attr'], r['value'], r.get('origin') or ''] for r in read_csv(path)]


def write_tall(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(COLS)
        for r in rows:
            w.writerow([r[0], r[1], r[2], r[3] if len(r) > 3 else ''])


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("kind_of()", "code/fork/semantic-layer/ux/suite/objects_lib")
def kind_of(e):
    """Keys are namespaced by entity kind (spec 3), like the kernel's own term: and edge: entities."""
    return 'kind:' + e.split(':', 1)[0]


class Objects:
    """An index over tall rows. Order is kept: an entity's place is where it first appears."""

    def __init__(self, rows):
        rows = [list(r) + [''] if len(r) == 3 else r for r in rows]   # [e, a, v] reads as origin unstated (Antigravity AG3-07a)
        self.malformed = [r for r in rows if len(r) not in (4, 5)]   # a row of any other length is a reason at the gate, never a crash (AG4-07a); 5 is readback's shape (+ approval)
        self.rows = rows = [r for r in rows if len(r) in (4, 5)]
        self.by = {}
        self.order = []
        for r in rows:
            if r[0] not in self.by:
                self.by[r[0]] = []
                self.order.append(r[0])
            self.by[r[0]].append(r)
        self.rels = {e[4:]: self.one(e, 'many') == '1' for e in self.order if e.startswith('rel:')}

    def one(self, e, a):
        for r in self.by.get(e, ()):
            if r[1] == a:
                return r[2]
        return ''

    def all(self, e, a):
        return [r[2] for r in self.by.get(e, ()) if r[1] == a]

    def parents(self, k):
        return self.all(k, 'isa')

    def ancestors(self, k, seen=None):
        seen = seen if seen is not None else []
        for p in self.parents(k):
            if p not in seen:
                seen.append(p)
                self.ancestors(p, seen)
        return seen

    def children(self, k):
        return [e for e in self.order if e.startswith('kind:') and k in self.parents(e)]

    def container(self, e):
        return self.one(e, 'in')

    def up(self, e, kind):
        seen = set()
        c = self.container(e)
        while c and c not in seen:
            if kind_of(c) == 'kind:' + kind:
                return c
            seen.add(c)
            c = self.container(c)
        return ''


# ---- spin-offs: one spec, read both ways ----------------------------------------------------------------------
@_dfork.said("tpl_vars()", "code/fork/semantic-layer/ux/suite/objects_lib")
def tpl_vars(t):
    return re.findall(r'\{([^}]*)\}', t)


def tpl_regex(t):
    """calc:{dataset}/{id} -> (regex, names). A leading * is any kind; the last variable takes the rest of the id."""
    parts, names, i = [], [], 0
    toks = list(re.finditer(r'\{([^}]*)\}|^\*', t))
    for j, m in enumerate(toks):
        parts.append(re.escape(t[i:m.start()]))
        if m.group(0) == '*':
            parts.append(r'[^:]+')
        else:
            names.append(m.group(1))
            parts.append('(%s)' % ('.*' if j == len(toks) - 1 else '[^/]*'))
        i = m.end()
    parts.append(re.escape(t[i:]))
    return re.compile('^' + ''.join(parts) + '$'), names


def tpl_parse(t, e):
    rx, names = tpl_regex(t)
    m = rx.match(e)
    return dict(zip(names, m.groups())) if m else None


def tpl_fill(t, vals):
    return re.sub(r'\{([^}]*)\}', lambda m: str(vals.get(m.group(1), '')), t)


def parse_cols(spec):
    """'dataset|id|kind=role|levels=>level=*:{dataset}/{}|about=^about!first' -> column descriptors."""
    out = []
    for c in spec.split('|') if spec else []:
        name, _, src = c.partition('=')
        d = {'col': name, 'parent': False, 'first': False, 'id_var': False, 'ref': None, 'attr': name}
        if src:
            if src.startswith('^'):
                d['parent'], src = True, src[1:]
            if src.endswith('!first'):
                d['first'], src = True, src[:-6]
            if src.endswith('!id'):
                d['id_var'], src = True, src[:-3]
            if src.startswith('>'):
                attr, _, tpl = src[1:].partition('=')
                d['attr'], d['ref'] = attr, tpl or '*'
            else:
                d['attr'] = src
        out.append(d)
    return out


class Spinoff:
    def __init__(self, O, e):
        self.id = e
        self.name = e.split(':', 1)[1]
        self.tpl = O.one(e, 'id')
        self.in_tpl = O.one(e, 'in_tpl')
        self.each = O.one(e, 'each_id')
        self.pairs = O.one(e, 'pairs')
        self.cols = parse_cols(O.one(e, 'columns'))
        self.only = [a for a in O.one(e, 'only_with').split('|') if a]
        self.kinds = ['kind:' + k for k in O.one(e, 'kinds').split('|') if k]
        self.ordered = O.one(e, 'ordered') != '0'
        self.vars = set(tpl_vars(self.tpl)) | set(tpl_vars(self.each))

    def is_var(self, d):
        return d['col'] in self.vars and d['attr'] == d['col'] and not d['ref'] and not d['parent']

    def key_of(self, target, tpl, ctx):
        """A target's local key, read through the column's own template ({} is the key)."""
        t = tpl_fill(tpl.replace('{}', '\x00'), ctx).replace('\x00', '{key}')
        got = tpl_parse(t, target)
        return got['key'] if got and 'key' in got else target.split(':', 1)[-1].split('/')[-1]

    def matches(self, O, e):
        if tpl_parse(self.tpl, e) is None:
            return False
        if self.kinds and kind_of(e) not in self.kinds:
            return False
        return not self.only or any(O.one(e, a) for a in self.only)

    def project(self, O):
        """Objects -> the wide table the old code reads."""
        out = []
        for e in O.order:
            if not self.matches(O, e):
                continue
            base = tpl_parse(self.tpl, e)
            if self.in_tpl == '*:{dataset}/{field}' and self.tpl.endswith('/{value}'):
                # The container preserves the field boundary even in legacy unescaped ids.
                parent = tpl_parse(self.in_tpl, O.container(e) or '')
                if parent:
                    for prefix in (tpl_fill(self.tpl, dict(parent, value='')),
                                   self.entity(dict(parent, value=''), None)):
                        if e.startswith(prefix):
                            base = dict(parent, value=e[len(prefix):])
                            break
            if self.each:
                kids = [c for c in O.order if O.container(c) == e and tpl_parse(self.each, c) is not None]
                for i, c in enumerate(kids):
                    vals = dict(base)
                    vals.update(tpl_parse(self.each, c))
                    out.append(self._row(O, e, c, vals, i == 0))
            elif self.pairs:
                xs = O.all(e, self.pairs)
                for i in range(len(xs) - 1):
                    out.append(self._row(O, e, None, base, i == 0, (xs[i], xs[i + 1])))
            else:
                out.append(self._row(O, e, None, base, True))
        return out

    def _row(self, O, e, child, vals, first, pair=None):
        row = {}
        pair_i = 0
        for d in self.cols:
            src = e if (d['parent'] or not child) else child
            if self.is_var(d) or d['id_var']:
                row[d['col']] = vals.get(d['col'], '')
            elif d['first'] and not first:
                row[d['col']] = ''
            elif pair is not None and d['ref'] and d['attr'] == self.pairs:
                row[d['col']] = self.key_of(pair[pair_i], d['ref'], vals) if pair_i < len(pair) else ''
                pair_i += 1
            elif d['ref']:
                row[d['col']] = '|'.join(self.key_of(t, d['ref'], vals) for t in O.all(src, d['attr']))
            else:
                row[d['col']] = O.one(src, d['attr'])
        return row

    def entity(self, w, resolve):
        if self.tpl.startswith('*:'):
            ds, _, key = tpl_fill(self.tpl[2:], w).partition('/')
            return resolve(ds, key)
        if self.in_tpl == '*:{dataset}/{field}' and self.tpl.endswith('/{value}'):
            w = dict(w, field=str(w.get('field') or '').replace('%', '%25').replace('/', '%2F'))   # a missing field is blank, not a crash (AG4-07b)
        return tpl_fill(self.tpl, w)

    def transpose(self, wide, origin, resolve):
        """A wide table -> tall rows (an intake recipe is a spin-off read backwards)."""
        rows, seen, seen_row, counts = [], set(), set(), {}
        def add(r):
            k = tuple(r[:3])
            if k not in seen_row:
                seen_row.add(k)
                rows.append(r)
        paths = {}
        pair_cols = [d['col'] for d in self.cols if self.pairs and d['ref'] and d['attr'] == self.pairs]
        for w0 in wide:
            start = len(rows)
            w = dict(w0)
            if '{#}' in self.tpl:
                k = tpl_fill(self.tpl.replace('{#}', ''), w)
                counts[k] = counts.get(k, 0) + 1
                w['#'] = counts[k]
            ent = self.entity(w, resolve)
            child = tpl_fill(self.each, w) if self.each else None
            if self.pairs:
                # A flat list projects every neighbour as an edge. Never invent one.
                a, b = (w.get(col) for col in pair_cols)
                path = paths.setdefault(ent, [])
                if not all(isinstance(x, str) and x and '|' not in x for x in (a, b)):
                    raise ValueError(f'{ent}: expected two single {self.pairs} references')
                if (a, b) not in zip(path, path[1:]):
                    if (path and path[-1] != a) or a == b or b in path:
                        raise ValueError(f'{ent}: expected one continuous {self.pairs} path in order')
                    if not path:
                        path.append(a)
                    path.append(b)
            new_parent = ent not in seen
            seen.add(ent)
            if new_parent and self.in_tpl:
                add([ent, 'in', self._in(w, resolve), origin])
            if child:
                add([child, 'in', ent, origin])
            for d in self.cols:
                if self.is_var(d):
                    continue
                v = w.get(d['col']) or ''
                if v == '':
                    continue
                to_parent = d['parent'] or not child
                tgt = ent if to_parent else child
                if d['ref']:   # every distinct value reaches the gate (Codex BEAST AG-13); the same fact twice is written once (Antigravity AG-11)
                    for x in v.split('|'):
                        if x:
                            add([tgt, d['attr'], self._target(d['ref'], w, x, resolve), origin])
                else:
                    add([tgt, d['attr'], v, origin])
            if len(rows) == start and 'edited' in self.only:
                rows.append([ent, 'edited', '1', origin])
        return rows

    def _in(self, w, resolve):
        if self.in_tpl.startswith('*:'):
            ds, _, key = tpl_fill(self.in_tpl[2:], w).partition('/')
            return resolve(ds, key)
        return tpl_fill(self.in_tpl, w)

    def _target(self, tpl, w, x, resolve):
        if tpl.startswith('*:'):
            return resolve(w.get('dataset', ''), x)
        return tpl_fill(tpl.replace('{}', '\x00'), w).replace('\x00', x)


FIELDLIKE = ('field', 'calc', 'set', 'bin', 'group', 'param')


def resolver(known):
    """A name in a dataset means whichever field-like object of that dataset has it (fields first)."""
    def r(ds, name):
        for k in FIELDLIKE:
            e = '%s:%s/%s' % (k, ds, name)
            if e in known:
                return e
        return 'field:%s/%s' % (ds, name)
    return r


def spinoffs(O):
    return {e.split(':', 1)[1]: Spinoff(O, e) for e in O.order if e.startswith('spinoff:')}


def effective_behaviors(O, e):
    """Every behaviour an object (or a kind) has, and where it comes from: its own kind, or a parent kind."""
    k = e if e.startswith('kind:') else kind_of(e)
    chain = [k] + O.ancestors(k)
    on = {}
    for b in O.order:
        if b.startswith('behavior:'):
            for kk in O.all(b, 'on'):
                on.setdefault(kk, []).append(b)
    out = []
    for i, kk in enumerate(chain):
        for b in on.get(kk, []):
            out.append((b, kk, 'supplied' if i == 0 else 'inherited'))
    return out


# ---- the gate ---------------------------------------------------------------------------------------------------
def gate(O, allow_dangling=()):
    """C3 and C5 checks on the objects, before the kernel sees them. Returns a list of refusals (empty = pass)."""
    bad = []
    terms = {e[5:] for e in O.order if e.startswith('term:')}
    kinds = {e for e in O.order if e.startswith('kind:')}
    seen_row = set()
    for r in O.rows:
        e, a, v, o = r[:4]
        if not all(isinstance(x, str) for x in (e, a, v)):
            bad.append('%r: entity, attribute and value must all be text' % (r,))
            continue
        if ':' not in e or not e.split(':', 1)[0] or not e.split(':', 1)[1]:
            bad.append('%r is not an object id (kind:name, both parts filled)' % e)
            continue
        if e == 'kind:edge' or e.startswith('edge:'):
            bad.append('%s: the edge: namespace is reserved for kernel relationship records' % e)
        if (e, a, v) in seen_row:   # the same fact twice would be held twice (a duplicate edge, a None in readback); 12-17 break-it AG2-07
            bad.append('%s.%s = %r is written twice' % (e, a, v))
        seen_row.add((e, a, v))
        if kind_of(e) not in kinds:
            bad.append('%s: its kind %s is not declared' % (e, kind_of(e)))
        if a not in terms and a not in O.rels and not (e.startswith('term:') and a in SEED):
            bad.append('%s.%s: no dictionary entry (term:%s or rel:%s) (C3)' % (e, a, a, a))
        if o and o not in ORIGINS:
            bad.append('%s.%s: origin %r is not one of %s' % (e, a, o, ORIGINS))
        if a in O.rels and v not in O.by and not any(v.startswith(p) for p in allow_dangling):
            bad.append('%s.%s -> %s: the target is not an object (C5)' % (e, a, v))
        if a in O.rels and v:   # a relationship's target row names the kind its value must be (rel:isa target kind); 12-17 B157-04
            want = O.one('rel:' + a, 'target')
            if want and want != '*':
                k = kind_of(v)
                if k != 'kind:' + want and 'kind:' + want not in O.ancestors(k):
                    bad.append('%s.%s -> %s: rel:%s takes a %s, not a %s' % (e, a, v, a, want, k[5:]))
        if a == 'isa' and (not e.startswith('kind:') or not v.startswith('kind:')):
            bad.append('%s.isa -> %s: isa only connects kind: objects' % (e, v))
    for a, many in O.rels.items():
        if not many:
            for e in O.order:
                vs = O.all(e, a)
                if len(vs) > 1:
                    bad.append('%s.%s has %d values but rel:%s allows one' % (e, a, len(vs), a))
    many_terms = {t for t in terms if O.one('term:' + t, 'many') == '1'}
    seen_ea = {}
    for e, a, v, o in (r[:4] for r in O.rows):   # a word (term) holds one value on an object unless its term says many: two labels would be read as whichever came first
        if (a in terms and a not in O.rels and a not in many_terms) or (e.startswith('term:') and a in SEED):
            k = (e, a)
            if k in seen_ea and seen_ea[k] != v:
                bad.append('%s.%s has two values (%r and %r) but term:%s holds one' % (e, a, seen_ea[k], v, a))
            seen_ea.setdefault(k, v)
    for r in getattr(O, 'malformed', []):
        bad.append('%r is not [entity, attribute, value, origin]' % (r,))
    for t in sorted(terms & set(O.rels)):   # one name, two meanings: a word and a relationship (Antigravity AG3-07b)
        bad.append('term:%s and rel:%s both exist: %s is either a word or a relationship' % (t, t, t))
    for e in O.order:   # every relationship names a meaning and a backward reading (inverse), and inverse cannot collide with an attribute
        if e.startswith('rel:'):
            if not O.one(e, 'meaning').strip():
                bad.append('%s: missing meaning (every relationship needs a dictionary meaning)' % e)
            n = O.one(e, 'inverse').strip()
            if not n:
                bad.append('%s: missing inverse (every relationship is named both ways)' % e)
            elif n in O.rels or n in terms:
                bad.append('%s.inverse %r is already a relationship or a dictionary entry: follow() could not tell them apart' % (e, n))
    for k in kinds:   # spec 2: refuse cycles before admission
        if k in O.ancestors(k):
            bad.append('%s: isa cycle %s' % (k, ' -> '.join([k] + O.ancestors(k))))
    for e in O.order:   # containment is a tree: no object inside itself
        seen, c = set(), O.container(e)
        while c:
            if c == e or c in seen:
                bad.append('%s: containment loop' % e)
                break
            seen.add(c)
            c = O.container(c)
    for s in spinoffs(O).values():   # a spin-off's column names the kind of object its slot takes (band=>in=band:{}): a zone in a zone is refused; 12-17 B157-04
        if not s.tpl:
            continue
        if s.in_tpl and not s.in_tpl.startswith('*'):   # the container template names where a spin-off object sits (Antigravity AG3-03d)
            for e in O.order:
                if s.matches(O, e):
                    want = tpl_fill(s.in_tpl, tpl_parse(s.tpl, e) or {})
                    for v in O.all(e, 'in'):
                        if v != want and ('{' in want or tpl_parse(s.in_tpl, v) is None):   # filled from the object's own id: calc:world/x sits in dataset:world, not dataset:school (AG4-06a)
                            bad.append('%s.in -> %s: spinoff:%s puts it in %s' % (e, v, s.name, s.in_tpl))
        if s.each:
            continue
        for d in s.cols:
            if not d['ref'] or d['ref'] == '*' or d['ref'].startswith('*') or d['parent']:
                continue
            for e in O.order:
                if not s.matches(O, e):
                    continue
                t = tpl_fill(d['ref'].replace('{}', '\x00'), tpl_parse(s.tpl, e)).replace('\x00', '{key}')
                for v in O.all(e, d['attr']):
                    if tpl_parse(t, v) is None:
                        bad.append('%s.%s -> %s: the %s column of spinoff:%s takes %s' % (e, d['attr'], v, d['col'], s.name, d['ref']))
    return sorted(set(bad))


# ---- the kernel: the objects cross the real gate --------------------------------------------------------------
TYPE_FOR = {'text': 'text', 'integer': 'integer', 'decimal': 'decimal', 'code': 'code', 'name': 'name'}


def kernel_admit(O, at='2026-12-16T00:00Z'):
    """Stage every object row through kernel/derpybase_mini.py: dictionary rows (term:) as one admission unit, then
    every other row as another, relationships as edge: entities (C5) with a seq qualifier. Returns (conn, receipt)."""
    sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'kernel'))
    import derpybase_mini as k
    conn = k.connect()
    terms, data = [], []
    n = 0
    for e in O.order:
        if not e.startswith('term:'):
            continue
        has_type = False
        for _, a, v, o in O.by[e]:
            if a in SEED and a not in O.rels:
                if a == 'type':
                    has_type = True
                n += 1
                terms.append({'source_row': 't%d' % n, 'entity': e, 'attr': a, 'value': v, 'source': 'suite objects.csv dictionary',
                              'origin': o or 'supplied'})
        if not has_type:
            n += 1
            terms.append({'source_row': 't%d' % n, 'entity': e, 'attr': 'type', 'value': 'text', 'source': 'suite objects.csv dictionary',
                          'origin': 'inferred'})
    for a in O.rels:   # a relationship kind has its own dictionary entry (C5); the kernel holds it as a term too
        if 'term:' + a not in O.by:
            n += 1
            terms.append({'source_row': 't%d' % n, 'entity': 'term:' + a, 'attr': 'meaning', 'value': O.one('rel:' + a, 'meaning'),
                          'source': 'suite objects.csv rel:' + a, 'origin': 'inferred'})
            n += 1
            terms.append({'source_row': 't%d' % n, 'entity': 'term:' + a, 'attr': 'type', 'value': 'text', 'source': 'suite objects.csv rel:' + a, 'origin': 'inferred'})
    for t in terms:
        t['origin'] = t['origin'] or 'inferred'
    k.stage(conn, 'suite-dictionary', terms)
    r1 = k.admit(conn, 'suite-dictionary', at, policy={'name': 'suite-objects-draft-v1 (an AI drafted these meanings; a person still needs to review them)',
                                                        'auto_approve': ('inferred', 'supplied', 'inherited', 'observed')})
    seq = {}
    for i, (e, a, v, o) in enumerate(r[:4] for r in O.rows):
        if e.startswith('term:') and a in SEED and a not in O.rels:
            continue
        src = 'r%d' % i
        if a in O.rels:
            s = seq[(e, a)] = seq.get((e, a), 0) + 1
            g = 'edge:%s|%s|%d' % (e, a, s)
            for aa, vv in (('from', e), ('kind', a), ('to', v), ('seq', str(s))):
                data.append({'source_row': src, 'entity': g, 'attr': aa, 'value': vv, 'source': 'suite objects', 'origin': o or 'supplied'})
        else:
            data.append({'source_row': src, 'entity': e, 'attr': a, 'value': v, 'source': 'suite objects', 'origin': o or 'supplied'})
    if not any(t['entity'] == 'term:seq' for t in terms):
        k.stage(conn, 'suite-seq', [{'source_row': 's1', 'entity': 'term:seq', 'attr': 'meaning', 'value': 'the order of a repeatable relationship among its siblings (C5 qualifier)', 'source': 'objects_lib', 'origin': 'inferred'},
                                    {'source_row': 's2', 'entity': 'term:seq', 'attr': 'type', 'value': 'integer', 'source': 'objects_lib', 'origin': 'inferred'}])
        k.admit(conn, 'suite-seq', at, policy={'name': 'suite-objects-draft-v1', 'auto_approve': ('inferred',)})
    k.stage(conn, 'suite-objects', data)
    r2 = k.admit(conn, 'suite-objects', at, policy={'name': 'suite-pack-v1 (the pack\'s own and inherited rows; inferred ones stay proposed)',
                                                     'auto_approve': ('supplied', 'inherited', 'observed')})
    return conn, {'dictionary': r1, 'objects': r2}


def readback(conn, O):
    """The objects as the kernel holds them, in the source's order: [entity, attr, value, origin, approval]."""
    vals = {}
    for e, a, v, ap, o in conn.execute("SELECT entity, attr, value, approval, origin FROM current WHERE NOT entity GLOB 'edge:*'"):
        vals.setdefault((e, a), []).append((v if v is not None else '', o, ap))
    edges = {}
    for g, frm, kd, to, _rule, ap, o in conn.execute("SELECT edge, from_entity, kind, to_entity, rule, approval, origin FROM relationships"):
        s = int(g.rsplit('|', 1)[1])
        edges.setdefault((frm, kd), []).append((s, to, o, ap))
    out, used = [], {}
    for e, a, v, o in (r[:4] for r in O.rows):
        if a in O.rels:
            i = used[(e, a)] = used.get((e, a), 0) + 1
            got = sorted(edges.get((e, a), []))
            s, to, oo, ap = got[i - 1] if i - 1 < len(got) else (0, None, None, None)
            out.append([e, a, to, oo, ap])
        else:
            got = vals.get((e, a), [])
            i = used[(e, a)] = used.get((e, a), 0) + 1
            v2, oo, ap = got[i - 1] if i - 1 < len(got) else (None, None, None)
            out.append([e, a, v2, oo, ap])
    return out


# ---- known-bad inputs the gate must refuse --------------------------------------------------------------------
def selftest():
    base = [['kind:kind', 'label', 'Kind', ''], ['kind:term', 'label', 'Term', ''], ['kind:rel', 'label', 'Relationship', ''],
            ['kind:thing', 'label', 'Thing', ''], ['term:label', 'meaning', 'the name a person sees', ''], ['term:meaning', 'meaning', 'what it means', ''],
            ['term:inverse', 'meaning', 'the backward name of a relationship', ''],
            ['rel:isa', 'meaning', 'a parent kind', ''], ['rel:isa', 'inverse', 'subkinds', ''], ['rel:isa', 'many', '1', ''], ['term:many', 'meaning', 'may repeat', ''],
            ['rel:in', 'meaning', 'the container', ''], ['rel:in', 'inverse', 'contains', ''], ['thing:a', 'label', 'A', '']]
    cases = [
        ('an attribute with no dictionary entry', base + [['thing:a', 'colour', 'red', '']], 'no dictionary entry'),
        ('a kind nobody declared', base + [['gadget:x', 'label', 'X', '']], 'is not declared'),
        ('a relationship to nothing', base + [['thing:a', 'in', 'thing:nowhere', '']], 'target is not an object'),
        ('an isa cycle', base + [['kind:thing', 'isa', 'kind:kind', ''], ['kind:kind', 'isa', 'kind:thing', '']], 'isa cycle'),
        ('two containers where one is allowed', base + [['thing:b', 'label', 'B', ''], ['thing:c', 'label', 'C', ''], ['thing:a', 'in', 'thing:b', ''], ['thing:a', 'in', 'thing:c', '']], 'allows one'),
        ('a containment loop', base + [['thing:b', 'label', 'B', ''], ['thing:a', 'in', 'thing:b', ''], ['thing:b', 'in', 'thing:a', '']], 'containment loop'),
        ('an origin outside the spec', base + [['thing:b', 'label', 'B', 'guessed']], 'origin'),
        ('two values for a word that holds one (found in the 12-17 break-it round)', base + [['thing:a', 'label', 'A again', '']], 'holds one'),
        ('an object id with no name after the colon (Antigravity AG-07)', base + [['thing:', 'label', 'Empty', '']], 'not an object id'),
        ('the same fact written twice (Antigravity AG2-07)', base + [['thing:a', 'label', 'A', '']], 'written twice'),
        ('two types on one word (Antigravity AG2-07)', base + [['term:label', 'type', 'text', ''], ['term:label', 'type', 'integer', '']], 'holds one'),
        ('a relationship to the wrong kind (Codex BEAST B157-04, Antigravity AG-09)', base + [['rel:isa', 'target', 'kind', ''], ['term:target', 'meaning', 'the kind a value must be', ''], ['kind:thing', 'isa', 'thing:a', '']], 'takes a kind'),
        ('an un-namespaced entity id (Antigravity AG-07, PR 419)', base + [['thing', 'label', 'Bare', '']], 'not an object id'),
        ('a non-kind using isa (Antigravity AG-09, PR 419)', base + [['thing:a', 'isa', 'kind:thing', '']], 'isa only connects kind:'),
        ('a relationship missing meaning (Antigravity AG-10)', base + [['rel:nomean', 'inverse', 'rev_nomean', '']], 'missing meaning'),
        ('a relationship missing inverse (Antigravity AG-10)', base + [['rel:oneway', 'meaning', 'one way', '']], 'missing inverse'),
        ('a row with two values only (Antigravity AG4-07a)', base + [['thing:a', 'label']], 'is not [entity, attribute, value, origin]'),
        ('one name as both a word and a relationship (Antigravity AG3-07b)', base + [['term:in', 'meaning', 'a word called in', '']], 'either a word or a relationship'),
        ('a duplicate relationship row (Antigravity AG-10)', base + [['kind:thing', 'isa', 'kind:kind', ''], ['kind:thing', 'isa', 'kind:kind', '']], 'written twice'),
        ('a user edge: namespace collision (Antigravity AG-10)', base + [['kind:edge', 'label', 'Edge', ''], ['edge:fake', 'label', 'Fake', '']], 'reserved'),
        ('a dangling field: target under default gate() args (Antigravity AG-10)', base + [['thing:a', 'in', 'field:ghost/x', '']], 'target is not an object'),
    ]
    fails = 0
    ok_base = gate(Objects(base))
    print(('PASS' if not ok_base else 'FAIL') + ' the clean base passes the gate %s' % (ok_base or ''))
    fails += bool(ok_base)
    for name, rows, want in cases:
        got = gate(Objects(rows))
        hit = any(want in g for g in got)
        print(('PASS' if hit else 'FAIL') + ' refuses %s (%s)' % (name, got[0] if got else 'nothing refused'))
        fails += not hit
    # AG-08 / CD154-1: every term: row crosses the kernel gate and reads back from SQLite (never fabricated as approved)
    t_owner = Objects(base + [['term:label', 'owner', 'Example', 'inferred']])
    c1, _ = kernel_admit(t_owner)
    cur_owner = list(c1.execute("SELECT value, origin, approval FROM current WHERE entity='term:label' AND attr='owner'"))
    rb_owner = readback(c1, t_owner)[-1]
    ok1 = cur_owner == [('Example', 'inferred', 'approved')] and rb_owner == ['term:label', 'owner', 'Example', 'inferred', 'approved']
    print(('PASS' if ok1 else 'FAIL') + ' kernel persists term:owner in current and reads it back honestly (%r)' % (rb_owner,))
    fails += not ok1
    t_bad_int = Objects(base + [['term:num', 'meaning', 'a count', ''], ['term:num', 'type', 'integer', ''],
                                ['term:label', 'num', 'not-an-integer', '']])
    try:
        kernel_admit(t_bad_int)
        ok2, detail2 = False, 'admitted bad integer'
    except Exception as ex:
        ok2, detail2 = 'integer' in str(ex), str(ex)
    print(('PASS' if ok2 else 'FAIL') + ' kernel refuses wrong-typed non-seed attr on term: (%s)' % detail2)
    fails += not ok2
    t_ext = Objects(base + [['term:note', 'meaning', 'a note', ''], ['term:note', 'type', 'text', ''],
                            ['term:label', 'note', 'draft note', 'inferred'], ['term:label', 'in', 'thing:a', 'inferred']])
    c3, _ = kernel_admit(t_ext)
    rb_ext = readback(c3, t_ext)[-2:]
    cur_note = list(c3.execute("SELECT value, origin, approval FROM current WHERE entity='term:label' AND attr='note'"))
    rel_in = list(c3.execute("SELECT from_entity, kind, to_entity, origin, approval FROM relationships WHERE from_entity='term:label'"))
    ok3 = (cur_note == [('draft note', 'inferred', 'proposed')]
           and rel_in == [('term:label', 'in', 'thing:a', 'inferred', 'proposed')]
           and rb_ext == [['term:label', 'note', 'draft note', 'inferred', 'proposed'],
                          ['term:label', 'in', 'thing:a', 'inferred', 'proposed']])
    print(('PASS' if ok3 else 'FAIL') + ' kernel keeps inferred non-seed term attr and term rel proposed in SQLite (%r)' % (rb_ext,))
    fails += not ok3
    return fails


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        sys.exit(selftest())
