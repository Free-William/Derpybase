"""A second, independent reading of the formula language (the Python twin of semantic.js's row functions).

Data first, code last, never code alone (U6): the formula language lives as rows (rows/functions.csv, where about a
hundred functions are nothing but a `body` formula), and the primitives a body can't say are code in semantic.js.
This file reads the same rows and answers the same known-answer rows (checks/formula_checks.csv) with its own
primitives, so the JavaScript and the Python must agree on every answer. It covers the row-level language on
constants; totals, table calculations and CALCULATE are checked in the browser (test_formulas.js).

    python checks/formula_twin.py            # every known answer, both ways: exit code = failures
"""
import calendar
import csv
import datetime as dtm
import json
import math
import os
import re
import sys
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, '..', 'rows', 'functions.csv')
CHECKS = os.path.join(HERE, 'formula_checks.csv')
FN = {r['name']: r for r in csv.DictReader(open(ROWS, encoding='utf-8'))}
KW = set('AND OR NOT IF THEN ELSEIF ELSE END CASE WHEN TRUE FALSE NULL FIXED INCLUDE EXCLUDE IN'.split())


class Oops(Exception):
    pass


def lex(s):
    out, i = [], 0
    while i < len(s):
        r = s[i:]
        if r[0].isspace():
            i += 1
            continue
        if r.startswith('//'):
            j = s.find('\n', i)
            i = len(s) if j < 0 else j
            continue
        if r.startswith('/*'):
            i = s.index('*/', i + 2) + 2
            continue
        m = re.match(r'\$(\d+)', r)
        if m:
            out.append(('arg', int(m.group(1)))); i += len(m.group(0)); continue
        if r[0] == '[':
            j = s.index(']', i); out.append(('ref', s[i + 1:j].strip())); i = j + 1; continue
        if r[0] in '"\'':
            j = s.index(r[0], i + 1); out.append(('str', s[i + 1:j])); i = j + 1; continue
        m = re.match(r'\d+(\.\d+)?', r)
        if m:
            out.append(('num', float(m.group(0)))); i += len(m.group(0)); continue
        m = re.match(r'[A-Za-z_][A-Za-z_0-9]*(\.[A-Za-z][A-Za-z_0-9]*)*', r)
        if m:
            u = m.group(0).upper()
            out.append(('kw', u) if u in KW else ('id', m.group(0))); i += len(m.group(0)); continue
        m = re.match(r'(<=|>=|<>|!=|==|&&|\|\||[-+*/%^=<>(),{}:&])', r)
        if m:
            out.append(('op', m.group(0))); i += len(m.group(0)); continue
        raise Oops('I don\'t know what %r means here' % r[0])
    out.append(('eof', ''))
    return out


def parse(src):
    T, p, VARS = lex(src), [0], []

    def pk(k=0):
        return T[p[0] + k]

    def nx():
        p[0] += 1
        return T[p[0] - 1]

    def is_(t, v=None):
        return pk()[0] == t and (v is None or pk()[1] == v)

    def want(t, v=None):
        if not is_(t, v):
            raise Oops('expected %s %s at %r' % (t, v, pk()))
        return nx()

    def binl(nxt, ops):
        def f():
            a = nxt()
            while any(is_(*o) for o in ops):
                o = nx()[1]
                a = ('bin', {'&&': 'AND', '||': 'OR', '==': '=', '<>': '!='}.get(o, o), a, nxt())
            return a
        return f

    def una():
        if is_('op', '-'):
            nx(); return ('un', '-', una())
        if is_('op', '+'):
            nx(); return una()
        return prim()

    def pw():
        a = una()
        if is_('op', '^'):
            nx(); a = ('bin', '^', a, pw())
        return a

    mul = binl(pw, [('op', '*'), ('op', '/'), ('op', '%')])
    add = binl(mul, [('op', '+'), ('op', '-')])
    cat = binl(add, [('op', '&')])
    cmp0 = binl(cat, [('op', x) for x in ['=', '==', '!=', '<>', '<', '<=', '>', '>=']])

    def cmp():
        a = cmp0()
        if not is_('kw', 'IN'):
            return a
        nx(); close = '}' if is_('op', '{') else ')'; nx()
        lst = [expr()]
        while is_('op', ','):
            nx(); lst.append(expr())
        want('op', close)
        return ('in', a, lst)

    def not_():
        if is_('kw', 'NOT'):
            nx(); return ('un', 'NOT', not_())
        return cmp()

    and_ = binl(not_, [('kw', 'AND'), ('op', '&&')])
    expr = binl(and_, [('kw', 'OR'), ('op', '||')])

    def call(name):
        nx()  # (
        args = []
        if not is_('op', ')'):
            args.append(expr())
            while is_('op', ','):
                nx(); args.append(expr())
        want('op', ')')
        return ('call', name.upper(), args)

    def prim():
        t, v = pk()
        if t == 'arg':
            nx(); return ('arg', v)
        if t in ('num', 'str'):
            nx(); return (t, v)
        if t == 'kw':
            if v in ('TRUE', 'FALSE'):
                nx()
                if is_('op', '(') and pk(1) == ('op', ')'):
                    p[0] += 2
                return ('val', v == 'TRUE')
            if v == 'NULL':
                nx(); return ('val', None)
            if v in ('IF', 'AND', 'OR') and pk(1) == ('op', '('):
                nx(); return call('IIF' if v == 'IF' else v)
            if v == 'IF':
                nx(); cs = [(expr(), None)]; want('kw', 'THEN'); cs[0] = (cs[0][0], expr()); el = None
                while is_('kw', 'ELSEIF'):
                    nx(); c = expr(); want('kw', 'THEN'); cs.append((c, expr()))
                if is_('kw', 'ELSE'):
                    nx(); el = expr()
                want('kw', 'END')
                return ('if', cs, el)
            if v == 'CASE':
                nx(); x = expr(); ws = []; el = None
                while is_('kw', 'WHEN'):
                    nx(); w = expr(); want('kw', 'THEN'); ws.append((w, expr()))
                if is_('kw', 'ELSE'):
                    nx(); el = expr()
                want('kw', 'END')
                return ('case', x, ws, el)
            raise Oops('%s can\'t start a value here' % v)
        if t == 'id' and v.upper() == 'VAR' and pk(1)[0] == 'id':
            scope = {}; VARS.append(scope)
            while is_('id') and pk()[1].upper() == 'VAR':
                nx(); name = want('id')[1]; want('op', '='); scope[name.lower()] = expr()
            if not (is_('id') and pk()[1].upper() == 'RETURN'):
                raise Oops('VAR needs RETURN')
            nx(); body = expr(); VARS.pop()
            return body
        if t == 'id':
            if pk(1) == ('op', '('):
                nx(); return call(v)
            nx()
            for sc in reversed(VARS):
                if v.lower() in sc:
                    return sc[v.lower()]
            return ('table', v)
        if is_('op', '('):
            nx(); e = expr(); want('op', ')'); return e
        raise Oops('I didn\'t expect %r here' % (pk(),))

    e = expr()
    if not is_('eof'):
        raise Oops('unexpected %r' % (pk(),))
    return e


# ---- values: the same conventions as semantic.js (null is None, dates are ISO text) ----
def num(v):
    if v is None or v == '' or isinstance(v, bool):
        return None if not isinstance(v, bool) else float(v)
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(v)
    except ValueError:
        return None


def truthy(v):
    return v is not None and v is not False and v != 0 and v != ''


def text(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def eq(a, b):
    return a == b or (a is not None and b is not None and text(a) == text(b))


def dt(v):
    if v is None or v == '':
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return dtm.datetime(int(v), 1, 1) if 1 <= v <= 9999 else None
    m = re.match(r'^(\d{4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?(?:[T ](\d{1,2}):(\d{2})(?::(\d{2}))?)?', str(v))
    if not m:
        return None
    return dtm.datetime(int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1), int(m.group(4) or 0), int(m.group(5) or 0), int(m.group(6) or 0))


def iso(d):
    return d.strftime('%Y-%m-%d') if d else None


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    y += d.year
    return d.replace(year=y, month=m + 1, day=min(d.day, calendar.monthrange(y, m + 1)[1]))


def add_to(p, n, d):
    p = p.lower(); n = int(n)
    if p == 'day':
        return d + dtm.timedelta(days=n)
    if p == 'week':
        return d + dtm.timedelta(days=7 * n)
    if p == 'month':
        return add_months(d, n)
    if p == 'quarter':
        return add_months(d, 3 * n)
    if p == 'year':
        return add_months(d, 12 * n)
    return None


def part(p, d):
    p = p.lower()
    if p == 'year':
        return d.year
    if p == 'quarter':
        return (d.month - 1) // 3 + 1
    if p == 'month':
        return d.month
    if p == 'day':
        return d.day
    if p == 'weekday':
        return (d.isoweekday() % 7) + 1
    if p == 'dayofyear':
        return d.timetuple().tm_yday
    if p == 'week':
        return (d.timetuple().tm_yday - 1) // 7 + 1
    return None


def trunc(p, d):
    p = p.lower()
    if p == 'year':
        return d.replace(month=1, day=1)
    if p == 'quarter':
        return d.replace(month=d.month - (d.month - 1) % 3, day=1)
    if p == 'month':
        return d.replace(day=1)
    if p == 'week':
        return d - dtm.timedelta(days=d.isoweekday() % 7)
    return d


def diff(p, a, b):
    p = p.lower(); mo = (b.year - a.year) * 12 + b.month - a.month
    return {'day': (b - a).days, 'week': (b - a).days // 7, 'month': mo, 'quarter': mo // 3, 'year': b.year - a.year}.get(p)


MONTHS = list(calendar.month_name)[1:]


def proper(s):
    return re.sub(r"(^|[^A-Za-z\u00C0-\u024F'])([a-z\u00E0-\u024F])", lambda m: m.group(1) + m.group(2).upper(), s.lower())


def fmt(v, f):
    d0 = dt(v)
    if re.search(r'y{2,4}|mmm|dd', f, re.I) and not isinstance(v, (int, float)) and d0:
        out = re.sub('yyyy', str(d0.year), f, flags=re.I)
        out = re.sub('mmmm', MONTHS[d0.month - 1], out, flags=re.I)
        out = re.sub('mmm', MONTHS[d0.month - 1][:3], out, flags=re.I)
        out = re.sub('mm', '%02d' % d0.month, out, flags=re.I)
        return re.sub('dd', '%02d' % d0.day, out, flags=re.I)
    x = num(v)
    pct = f.endswith('%')
    if pct:
        x *= 100
    m = re.search(r'\.(0+)', f)
    dec = len(m.group(1)) if m else 0
    t = '%.*f' % (dec, abs(x))
    if re.search(r'#,|0,0', f):
        a, _, b = t.partition('.')
        t = '{:,}'.format(int(a)) + ('.' + b if b else '')
    return ('-' if x < 0 else '') + t + ('%' if pct else '')


def dateparse(f, s):
    toks = [('yyyy', r'(\d{4})', 'y'), ('MMMM', '([A-Za-z]+)', 'M3'), ('MMM', '([A-Za-z]{3})', 'M3'), ('MM', r'(\d{1,2})', 'M'), ('dd', r'(\d{1,2})', 'd'),
            ('HH', r'(\d{1,2})', 'H'), ('mm', r'(\d{1,2})', 'm'), ('ss', r'(\d{1,2})', 's'), ('yy', r'(\d{2})', 'y2'), ('M', r'(\d{1,2})', 'M'), ('d', r'(\d{1,2})', 'd')]
    rx, names, i = '', [], 0
    while i < len(f):
        hit = next((t for t in toks if f.startswith(t[0], i)), None)
        if hit:
            rx += hit[1]; names.append(hit[2]); i += len(hit[0])
        else:
            rx += re.escape(f[i]); i += 1
    m = re.match('^' + rx + '$', s.strip())
    if not m:
        return None
    P = dict(zip(names, m.groups()))
    mon = int(P['M']) if 'M' in P else ([x[:3].lower() for x in MONTHS].index(P['M3'][:3].lower()) + 1 if 'M3' in P else 1)
    d = dtm.datetime(int(P['y']) if 'y' in P else 2000 + int(P.get('y2', 0)) if 'y2' in P else 1900, mon, int(P.get('d', 1)), int(P.get('H', 0)), int(P.get('m', 0)), int(P.get('s', 0)))
    return d.strftime('%Y-%m-%d %H:%M:%S') if any(k in P for k in 'Hms') else iso(d)


def isoq(d):
    return min(4, (d.isocalendar()[1] - 1) // 13 + 1)


def json_get(j, path):
    o = json.loads(j)
    for k in [x for x in re.split(r'\.|\[|\]', re.sub(r'^\$\.?', '', path)) if x]:
        o = None if o is None else o.get(k) if isinstance(o, dict) else o[int(k)]
    return None if o is None else json.dumps(o) if isinstance(o, (dict, list)) else o


def url_part(u, p):
    x = urlparse(u); p = p.upper()
    return {'HOST': x.hostname, 'PATH': x.path, 'QUERY': x.query, 'REF': x.fragment, 'PROTOCOL': x.scheme, 'FILE': x.path + ('?' + x.query if x.query else '')}.get(p)


def roundup(x, d=0):
    k = 10 ** (d or 0)
    return math.copysign(math.ceil(abs(x) * k - 1e-9) / k, x)


def replace(s, a, b, c=None):
    if c is not None:
        s = text(s); a = int(a); b = int(b)
        return s[:a - 1] + text(c) + s[a - 1 + b:]
    return text(s).replace(text(a), text(b))


def hround(x, d=0):
    k = 10 ** int(d or 0)
    return math.floor(x * k + 0.5) / k   # as JavaScript's Math.round: halves go up


def networkdays(a, b):
    x, y = dt(a), dt(b)
    sg = 1 if x <= y else -1
    lo, hi = (x, y) if sg > 0 else (y, x)
    n, d = 0, lo
    while d <= hi:
        if d.isoweekday() < 6:
            n += 1
        d += dtm.timedelta(days=1)
    return sg * n


FX = {   # the primitives: a missing value gives a missing answer
    'ABS': abs, 'FLOOR': lambda x, s=None: math.floor(x / s) * s if s else math.floor(x), 'CEILING': lambda x, s=None: math.ceil(x / s) * s if s else math.ceil(x),
    'SQRT': math.sqrt, 'LN': math.log, 'EXP': math.exp, 'POWER': lambda a, b: a ** b, 'ROUND': hround, 'LOG': lambda x, b=10: math.log(x) / math.log(b),
    'SIN': math.sin, 'COS': math.cos, 'TAN': math.tan, 'ASIN': math.asin, 'ACOS': math.acos, 'ATAN': math.atan, 'ATAN2': math.atan2, 'COT': lambda x: 1 / math.tan(x),
    'SINH': math.sinh, 'COSH': math.cosh, 'TANH': math.tanh, 'ASINH': math.asinh, 'ACOSH': math.acosh, 'ATANH': math.atanh,
    'PI': lambda: math.pi, 'RADIANS': math.radians, 'DEGREES': math.degrees, 'SIGN': lambda x: (x > 0) - (x < 0), 'DIV': lambda a, b: math.trunc(a / b) if b else None,
    'SQUARE': lambda x: x * x, 'TRUNC': lambda x, d=0: math.trunc(x * 10 ** d) / 10 ** d, 'MOD': lambda a, b: a - b * math.floor(a / b) if b else None,
    'ROUNDUP': roundup, 'ROUNDDOWN': lambda x, d=0: math.trunc(x * 10 ** (d or 0)) / 10 ** (d or 0), 'MROUND': lambda x, m: hround(x / m) * m if m else None,
    'FACT': lambda n: float(math.factorial(int(n))) if n >= 0 else None, 'GCD': lambda a, b: float(math.gcd(int(a), int(b))),
    'BITAND': lambda a, b: int(a) & int(b), 'BITOR': lambda a, b: int(a) | int(b), 'BITXOR': lambda a, b: int(a) ^ int(b), 'BITLSHIFT': lambda a, n: int(a) << int(n), 'BITRSHIFT': lambda a, n: int(a) >> int(n),
    'MIN': lambda a, b: a if (num(a) if num(a) is not None and num(b) is not None else text(a)) <= (num(b) if num(a) is not None and num(b) is not None else text(b)) else b,
    'MAX': lambda a, b: a if (num(a) if num(a) is not None and num(b) is not None else text(a)) >= (num(b) if num(a) is not None and num(b) is not None else text(b)) else b,
    'LEFT': lambda s, n: text(s)[:int(n)], 'RIGHT': lambda s, n: text(s)[-int(n):], 'MID': lambda s, a, n=None: text(s)[int(a) - 1:] if n is None else text(s)[int(a) - 1:int(a) - 1 + int(n)],
    'LEN': lambda s: len(text(s)), 'UPPER': lambda s: text(s).upper(), 'LOWER': lambda s: text(s).lower(), 'TRIM': lambda s: text(s).strip(),
    'CONTAINS': lambda s, t: text(t) in text(s), 'STARTSWITH': lambda s, t: text(s).startswith(text(t)), 'ENDSWITH': lambda s, t: text(s).endswith(text(t)),
    'REPLACE': replace, 'STR': text, 'FLOAT': num, 'INT': lambda v: None if num(v) is None else float(math.trunc(num(v))),
    'FIND': lambda s, t, st=None: text(s).find(text(t), int(st) - 1 if st else 0) + 1,
    'FINDNTH': lambda s, t, n: _findnth(text(s), text(t), int(n)),
    'SEARCH': lambda t, s, st=None, nf=None: (lambda k: nf if k < 0 else k + 1)(text(s).lower().find(text(t).lower(), int(st) - 1 if st else 0)),
    'SPLIT': lambda s, d, n: (lambda a, i: a[i] if 0 <= i < len(a) else '')(text(s).split(text(d)), len(text(s).split(text(d))) + int(n) if n < 0 else int(n) - 1),
    'SPACE': lambda n: ' ' * int(n), 'REPT': lambda s, n: text(s) * int(n), 'ASCII': lambda s: ord(text(s)[0]) if text(s) else None, 'CHAR': lambda n: chr(int(n)),
    'LTRIM': lambda s: text(s).lstrip(), 'RTRIM': lambda s: text(s).rstrip(), 'LTRIM_THIS': lambda s, t: _trim(text(s), text(t), True), 'RTRIM_THIS': lambda s, t: _trim(text(s), text(t), False),
    'PROPER': lambda s: proper(text(s)), 'EXACT': lambda a, b: text(a) == text(b),
    'REGEXP_MATCH': lambda s, p: re.search(p, text(s)) is not None,
    'REGEXP_EXTRACT': lambda s, p: (lambda m: None if not m else (m.group(1) if m.groups() else m.group(0)))(re.search(p, text(s))),
    'REGEXP_EXTRACT_NTH': lambda s, p, n: (lambda m: m.group(int(n)) if m and int(n) <= len(m.groups()) else None)(re.search(p, text(s))),
    'REGEXP_REPLACE': lambda s, p, t: re.sub(p, text(t), text(s)),
    'PARSE_URL': lambda u, p: url_part(text(u), text(p)), 'PARSE_URL_QUERY': lambda u, k: (parse_qs(urlparse(text(u)).query).get(text(k)) or [None])[0], 'HOST': lambda u: urlparse(text(u)).hostname,
    'GET_JSON_OBJECT': lambda j, p: json_get(text(j), text(p)),
    'YEAR': lambda v: part('year', dt(v)), 'MONTH': lambda v: part('month', dt(v)), 'DAY': lambda v: part('day', dt(v)),
    'DATEPART': lambda p, v: part(p, dt(v)), 'DATETRUNC': lambda p, v: iso(trunc(p, dt(v))), 'DATEDIFF': lambda p, a, b: diff(p, dt(a), dt(b)),
    'DATEADD': lambda p, n, v: iso(add_to(p, n, dt(v))), 'MAKEDATE': lambda y, m, d: iso(dtm.datetime(int(y), int(m), int(d))),
    'DATENAME': lambda p, v: (lambda x: MONTHS[x - 1] if p.lower() == 'month' else calendar.day_name[(x - 2) % 7] if p.lower() == 'weekday' else str(x))(part(p, dt(v))),
    'DATE': lambda a, m=None, d=None: iso(dt(a)) if m is None else iso(dtm.datetime(int(a), int(m), int(d or 1))),
    'DATETIME': lambda v: (lambda d: d.strftime('%Y-%m-%d %H:%M:%S') if d else None)(dt(v)), 'DATEPARSE': lambda f, s: dateparse(text(f), text(s)),
    'ISDATE': lambda v: dt(v) is not None and re.match(r'^\d{4}(-\d{1,2}(-\d{1,2})?)?', text(v)) is not None,
    'MAKEDATETIME': lambda d, t: iso(dt(d)) + ' ' + text(t)[:8], 'MAKETIME': lambda h, m, s: '%02d:%02d:%02d' % (h, m, s),
    'ISOYEAR': lambda v: dt(v).isocalendar()[0], 'ISOWEEK': lambda v: dt(v).isocalendar()[1], 'ISOWEEKDAY': lambda v: dt(v).isocalendar()[2], 'ISOQUARTER': lambda v: isoq(dt(v)),
    'EOMONTH': lambda v, n=0: (lambda d: iso(d.replace(day=calendar.monthrange(d.year, d.month)[1])))(add_months(dt(v).replace(day=1), int(n or 0))),
    'HOUR': lambda v: dt(v).hour, 'MINUTE': lambda v: dt(v).minute, 'SECOND': lambda v: dt(v).second,
    'FORMAT': lambda v, f: fmt(v, text(f)), 'NETWORKDAYS': networkdays,
    'USEC_TO_TIMESTAMP': lambda u: (dtm.datetime(1970, 1, 1) + dtm.timedelta(microseconds=u)).strftime('%Y-%m-%d %H:%M:%S'),
    'TIMESTAMP_TO_USEC': lambda v: (dt(v) - dtm.datetime(1970, 1, 1)).total_seconds() * 1e6,
}


def _findnth(s, t, n):
    k = -1
    for _ in range(n):
        k = s.find(t, k + 1)
        if k < 0:
            return 0
    return k + 1


def _trim(s, t, left):
    while t and (s.startswith(t) if left else s.endswith(t)):
        s = s[len(t):] if left else s[:-len(t)]
    return s


def _switch(*a):
    v = a[0]
    for i in range(1, len(a) - 1, 2):
        if eq(v, a[i]):
            return a[i + 1]
    return a[-1] if len(a) % 2 == 0 else None


NULLOK = {
    'ZN': lambda v: 0.0 if v is None else v, 'IFNULL': lambda a, b: b if a is None else a, 'ISNULL': lambda a: a is None,
    'IIF': lambda c, a, b=None, u=None: u if c is None and u is not None else a if truthy(c) else b,
    'COALESCE': lambda *a: next((x for x in a if x is not None and x != ''), None), 'SWITCH': _switch,
    'CONCAT': lambda *a: ''.join('' if x is None else text(x) for x in a), 'COMBINEVALUES': lambda d, *a: text(d).join('' if x is None else text(x) for x in a),
    'ISBLANK': lambda a: a is None or a == '', 'ISNUMBER': lambda a: isinstance(a, (int, float)) and not isinstance(a, bool), 'ISTEXT': lambda a: isinstance(a, str),
    'ISLOGICAL': lambda a: isinstance(a, bool), 'IFERROR': lambda a, b: b if a is None else a,
}


def binop(op, a, b):
    if op == 'AND':
        return truthy(a) and truthy(b)
    if op == 'OR':
        return truthy(a) or truthy(b)
    if op == '&':
        return ('' if a is None else text(a)) + ('' if b is None else text(b))
    if op in ('=', '!='):
        a = None if a == '' else a; b = None if b == '' else b
    if a is None or b is None:
        return (a is None and b is None) if op == '=' else (not (a is None and b is None)) if op == '!=' else None
    if op == '=':
        return eq(a, b)
    if op == '!=':
        return not eq(a, b)
    if op == '+' and (isinstance(a, str) and num(a) is None or isinstance(b, str) and num(b) is None):
        return text(a) + text(b)
    x, y = num(a), num(b)
    if op in ('<', '<=', '>', '>='):
        l, r = (x, y) if x is not None and y is not None else (text(a), text(b))
        return {'<': l < r, '<=': l <= r, '>': l > r, '>=': l >= r}[op]
    if x is None or y is None:
        return None
    if op == '/':
        return x / y if y else None
    if op == '%':
        return math.fmod(x, y) if y else None
    return {'+': x + y, '-': x - y, '*': x * y, '^': x ** y}[op]


BODY = {}


def body_of(name, args):
    b = BODY.get(name) or BODY.setdefault(name, parse(FN[name]['body']))

    def sub(k):
        if not isinstance(k, tuple):
            return k
        if k[0] == 'arg':
            a = args[k[1] - 1] if k[1] <= len(args) else ('val', None)
            return ('val', True) if a[0] == 'table' else a
        return tuple(sub(x) if isinstance(x, tuple) else [sub(y) if isinstance(y, tuple) else tuple(sub(z) for z in y) for y in x] if isinstance(x, list) else x for x in k)
    return sub(b)


def ev(n):
    t = n[0]
    if t in ('num', 'str', 'val'):
        return n[1]
    if t == 'un':
        a = ev(n[2])
        return (not truthy(a)) if n[1] == 'NOT' else (None if a is None else -num(a))
    if t == 'bin':
        return binop(n[1], ev(n[2]), ev(n[3]))
    if t == 'in':
        v = ev(n[1])
        return None if v is None else any(eq(v, ev(k)) for k in n[2])
    if t == 'if':
        for c, v in n[1]:
            if truthy(ev(c)):
                return ev(v)
        return ev(n[2]) if n[2] else None
    if t == 'case':
        v = ev(n[1])
        for w, r in n[2]:
            if eq(v, ev(w)):
                return ev(r)
        return ev(n[3]) if n[3] else None
    if t == 'call':
        name, args = n[1], n[2]
        row = FN.get(name)
        if row is None:
            raise Oops('no function %s' % name)
        if row.get('body') and row['level'] != 'syntax':
            return ev(body_of(name, args))
        if name in ('DATEDIFF', 'DATEADD') and len(args) == 3 and args[2][0] == 'table':
            iv = ('str', args[2][1].lower())
            args = [iv, args[0], args[1]] if name == 'DATEDIFF' else [iv, args[1], args[0]]
        vals = [ev(a) for a in args]
        if name in NULLOK:
            return NULLOK[name](*vals)
        if any(v is None for v in vals):
            return None
        vals = [num(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v for v in vals]
        try:
            out = FX[name](*vals)
        except (ValueError, ZeroDivisionError, OverflowError):
            return None
        if isinstance(out, bool):
            return out
        if isinstance(out, int):
            out = float(out)
        return None if isinstance(out, float) and not math.isfinite(out) else out
    raise Oops('%s is not a value here' % t)


def expect(e):
    if len(e) > 1 and e[0] == '"' and e[-1] == '"':
        return e[1:-1]
    if e in ('true', 'false'):
        return e == 'true'
    if e == 'null':
        return None
    if re.match(r'^-?\d+(\.\d+)?$', e) and not re.match(r'^0\d', e):
        return float(e)
    return e


def parity():
    """checks/formula_parity.csv: every Tableau and DAX function with its status here. A row that says we have it must
    name a function row that exists; the counts are printed for the README."""
    from collections import Counter
    rows = list(csv.DictReader(open(os.path.join(HERE, 'formula_parity.csv'), encoding='utf-8')))
    syntax = {n for n, r in FN.items() if r['level'] == 'syntax'} | {'AND', 'OR', 'NOT', 'IF', 'THEN', 'ELSE', 'ELSEIF', 'END', 'WHEN', 'TRUE', 'FALSE', 'IIF'}
    bad = 0
    for r in rows:
        if r['status'] not in ('have', 'same name', 'partly', 'not yet', 'by design', 'not here'):
            bad += 1; print('FAIL %s %s: status %r' % (r['vendor'], r['function'], r['status']))
        if r['status'] in ('have', 'same name') and r['ours'] not in FN and r['ours'] not in syntax:
            bad += 1; print('FAIL %s %s: says have, but %r is not in rows/functions.csv' % (r['vendor'], r['function'], r['ours']))
        if r['status'] == 'partly' and r['ours'] and r['ours'] not in FN and r['ours'] not in syntax:
            bad += 1; print('FAIL %s %s: points to %r, which is not in rows/functions.csv' % (r['vendor'], r['function'], r['ours']))
        if r['status'] in ('partly', 'not yet', 'by design', 'not here') and not r['note'] and r['status'] != 'not yet':
            bad += 1; print('FAIL %s %s: a %s row says why' % (r['vendor'], r['function'], r['status']))
    for v in ('Tableau', 'DAX'):
        c = Counter(r['status'] for r in rows if r['vendor'] == v)
        print('%s: %d functions; have %d, same name with both meanings %d, partly %d, not yet %d, by design %d, not here %d' % (
            v, sum(c.values()), c['have'], c['same name'], c['partly'], c['not yet'], c['by design'], c['not here']))
    print('%d functions in rows/functions.csv, %d of them defined as formula rows (body)' % (len(FN), sum(1 for r in FN.values() if r.get('body'))))
    return bad


def main():
    bad = parity()
    rows = list(csv.DictReader(open(CHECKS, encoding='utf-8')))
    for k in rows:
        want = expect(k['expect'])
        try:
            got = ev(parse(k['expr']))
        except Oops as e:
            got = 'ERR ' + str(e)
        ok = abs(got - want) < 1e-9 if isinstance(want, float) and isinstance(got, (int, float)) and not isinstance(got, bool) else got == want
        if not ok:
            bad += 1
            print('FAIL %s %s: got %r, want %r' % (k['id'], k['expr'], got, want))
    print('%d of %d known answers agree in the Python twin' % (len(rows) - bad, len(rows)))
    return bad


if __name__ == '__main__':
    sys.exit(main())
