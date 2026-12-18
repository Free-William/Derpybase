# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Groovy: build the one-file page from the rows.

    python3 modules/groovy/loft/build.py            -> modules/groovy/loft/loft.html

The studio is Groovy grown into a studio. It reads Groovy's own rows (../rows: sounds, tones, channels, patterns, notes)
and lays its own on top (rows/*.csv: more channels, patterns and notes, then tracks, clips, strips, routes, inserts,
instruments, samples, partials, zones, params, controls, automation, panels, rules and findings). The rows are held to
rules.csv (keys, references, ranges, allowed values) and the build stops, naming every problem, if any row breaks one;
the page holds its own edits to the same rule rows. Then it writes loft.html with everything inside: the rows, Studio's
feel layer and its voices (as Groovy has them), Studio's chart engine (semantic-layer/ux/viz) and the studio's own script
and style (core.js, views/*.js, loft.css, views/*.css).

LOFT_ROWS and LOFT_OUT (environment) point the build at another rows folder or output file, for the tests.
"""
import csv, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
GROOVY = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(GROOVY))
UX = os.path.join(REPO, 'semantic-layer', 'ux')
ROWS = os.environ.get('LOFT_ROWS') or os.path.join(HERE, 'rows')
OUT = os.environ.get('LOFT_OUT') or os.path.join(HERE, 'loft.html')
BASE = ['sounds', 'tones', 'channels', 'patterns', 'notes']   # Groovy's tables the studio plays; its own rows are added to them
# Studio pieces a view may ask for by name in views/NEEDS (one path per line, relative to semantic-layer/ux)
sys.path.insert(0, GROOVY)
import build as groovy  # voice_section: feel.js's voices, copied verbatim


def table(path):
    with open(path, newline='', encoding='utf-8') as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), [{c: (row.get(c) or '').strip() for c in r.fieldnames} for row in r]


sys.path.insert(0, os.path.join(UX, 'suite'))
import objects_lib as OL  # the suite's one object concept: the same row shape, spin-offs and kernel gate


def objects_of(ROWS):
    """rows/objects.csv (the studio's own objects) plus the toy's tables taken in through their recipes. A table CSV
    beside objects.csv replaces that table's objects: it is taken in through the same spin-off (how the tests feed a
    bad row, and how a person can drop in a whole table)."""
    own = OL.read_tall(os.path.join(ROWS, 'objects.csv'))
    O0 = OL.Objects(own)
    sp = OL.spinoffs(O0)
    res = OL.resolver(set())
    loose = {os.path.basename(p)[:-4]: table(p)[1] for p in sorted(glob.glob(os.path.join(ROWS, '*.csv'))) if not p.endswith('objects.csv')}
    unknown = [n for n in loose if n not in sp]
    if unknown:
        raise SystemExit('rows: %s is not a table the studio knows (no spinoff:%s in objects.csv)' % (', '.join(unknown), unknown[0]))
    if loose:   # drop the replaced tables' own objects, then take the files in
        drop = {e for e in O0.order for n in loose if sp[n].matches(O0, e)}
        own = [r for r in own if r[0] not in drop] + [r for n in loose for r in sp[n].transpose(loose[n], '', res)]
    base = []
    for e in O0.order:
        if e.startswith('recipe:'):
            s = sp[O0.one(e, 'through').split(':', 1)[1]]
            if s.name in loose:   # a dropped-in table is the whole table: the toy's rows are in it already
                continue
            base += s.transpose(table(os.path.join(REPO, O0.one(e, 'file')))[1], 'observed', res)
    return OL.Objects(own[:0] + [r for r in own if r[0].split(':')[0] in ('pack', 'kind', 'rel', 'spinoff', 'recipe', 'term')] + base
                      + [r for r in own if r[0].split(':')[0] not in ('pack', 'kind', 'rel', 'spinoff', 'recipe', 'term')]), sp, loose


def load(ROWS=ROWS):
    if not os.path.exists(os.path.join(ROWS, 'objects.csv')):   # a folder of whole tables (the receipts keep theirs as they were run)
        return load_tables(ROWS)
    O, sp, loose = objects_of(ROWS)
    order = BASE + sorted(n for n in sp if n not in BASE)   # the order the tables always had: the toy's, then the studio's by name
    T = {n: sp[n].project(O) for n in order}
    for n, rows in loose.items():   # a dropped-in table is read as it is, so its own key and rule problems are named before objects merge them
        T[n] = rows
    COLS = {n: [d['col'] for d in sp[n].cols] for n in order}
    return T, COLS


def admit(ROWS=ROWS):
    """The objects through the suite's gate (every attribute in the dictionary, every relationship to an object that
    exists, no containment loops) and then the kernel: everything admitted, nothing held, read back equal."""
    O, sp, _ = objects_of(ROWS)
    O = OL.Objects([r for e in O.order for r in O.by[e]])
    bad = OL.gate(O, allow_dangling=())
    if bad:
        return None, bad
    conn, rec = OL.kernel_admit(O)
    back = OL.readback(conn, O)
    diff = [(a, b) for a, b in zip(O.rows, back) if [a[0], a[1], a[2], a[3] or 'supplied'] != b[:4]]
    held = rec['dictionary']['held'] + rec['objects']['held']
    if diff or held or len(back) != len(O.rows):
        return None, ['the kernel does not hold what was admitted (%d held): %r' % (held, diff[:3])]
    ENC = {('supplied', 'approved'): None, ('inherited', 'approved'): 'ia', ('observed', 'approved'): 'oa', ('inferred', 'approved'): 'na', ('inferred', 'proposed'): 'np', ('supplied', 'proposed'): 'sp'}
    rows = [r[:3] + ([ENC[(r[3], r[4])]] if ENC.get((r[3], r[4])) else []) for r in back]
    return {'rows': rows, 'codes': {v: list(k) for k, v in ENC.items() if v},
            'receipt': {'dictionary': '%d admitted, %d held' % (rec['dictionary']['admitted'], rec['dictionary']['held']),
                        'objects': '%d admitted, %d held' % (rec['objects']['admitted'], rec['objects']['held']), 'gate': [], 'readback': 'equal',
                        'rows': len(rows), 'objects_n': len(O.order)}}, []


def load_tables(ROWS):
    T, COLS = {}, {}
    for name in BASE:
        COLS[name], T[name] = table(os.path.join(GROOVY, 'rows', name + '.csv'))
    for path in sorted(glob.glob(os.path.join(ROWS, '*.csv'))):
        name = os.path.basename(path)[:-4]
        cols, rows = table(path)
        if name in T:
            if cols != COLS[name]:
                raise SystemExit('rows/%s.csv: its columns must match Groovy\'s %s.csv (%s)' % (name, name, ', '.join(COLS[name])))
            T[name] = T[name] + rows
        else:
            COLS[name], T[name] = cols, rows
    return T, COLS


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


CROSS_RULES = ('acyclic', 'no_overlap', 'send_target', 'control_range', 'order_lt', 'exact_one')


def check(T):
    """Every row that breaks a rule row (single-row key/ref/range/in and cross-row invariants), as sentences.
    The page's core.js (problems) reads the same rule rows for live edits."""
    bad = []
    for u in T.get('rules', []):
        rows = T.get(u['table'])
        if rows is None:
            bad.append('rules: no table called %s' % u['table']); continue
        if u['rule'] == 'key':
            cs, seen = u['col'].split('|'), set()
            for i, r in enumerate(rows):
                k = tuple(r.get(c, '') for c in cs)
                if k in seen:
                    bad.append('%s row %d: %s %s appears twice' % (u['table'], i + 2, ' + '.join(cs), '|'.join(k)))
                seen.add(k)
        elif u['rule'] == 'ref':
            t2, c2 = u['arg'].split('.')
            has = {r[c2] for r in T[t2]}
            for i, r in enumerate(rows):
                if r[u['col']] not in has:
                    bad.append('%s row %d: %s ("%s" is not in %s)' % (u['table'], i + 2, u['says'], r[u['col']], t2))
        elif u['rule'] == 'range':
            a = u['arg'].split('|')
            lo, hi, whole = float(a[0]), float(a[1]), len(a) > 2
            for i, r in enumerate(rows):
                v = num(r[u['col']])
                if v is None or not lo <= v <= hi or (whole and v != int(v)):
                    bad.append('%s row %d: %s (it is "%s")' % (u['table'], i + 2, u['says'], r[u['col']]))
        elif u['rule'] == 'in':
            ok = u['arg'].split('|')
            for i, r in enumerate(rows):
                if r[u['col']] not in ok:
                    bad.append('%s row %d: %s (it is "%s")' % (u['table'], i + 2, u['says'], r[u['col']]))
        elif u['rule'] not in CROSS_RULES:
            bad.append('rules: "%s" is not a kind of rule (key, ref, range, in, %s)' % (u['rule'], ', '.join(CROSS_RULES)))
    if bad:
        return bad
    # Cross-row invariant rows (folded in from B38 so build.py and core.js enforce the same declarative rows)
    for u in T.get('rules', []):
        if u['rule'] not in CROSS_RULES:
            continue
        rows = T.get(u['table']) or []
        if u['rule'] == 'acyclic':
            a_col, b_col = u['col'].split('|')
            nodes_t, nodes_c = u['arg'].split('.')
            out = {}
            for r in rows:
                out.setdefault(r[a_col], []).append(r[b_col])
            state = {}
            def walk(n):
                if state.get(n) == 1: return True
                if state.get(n) == 2: return False
                state[n] = 1
                loop = any(walk(nxt) for nxt in out.get(n, ()))
                state[n] = 2
                return loop
            nodes = [r[nodes_c] for r in T.get(nodes_t, [])] + [k for k in out if k not in {r[nodes_c] for r in T.get(nodes_t, [])}]
            if any(walk(n) for n in nodes):
                bad.append('%s: %s' % (u['table'], u['says']))
        elif u['rule'] == 'no_overlap':
            start_c, len_c = u['col'].split('|')
            grp_c, id_c = u['arg'].split('|')
            by_grp = {}
            for r in rows:
                by_grp.setdefault(r[grp_c], []).append(r)
            for g, cs in by_grp.items():
                cs = sorted(cs, key=lambda r: float(r[start_c]))
                for i in range(1, len(cs)):
                    if float(cs[i][start_c]) < float(cs[i - 1][start_c]) + float(cs[i - 1][len_c]):
                        bad.append('%s %s and %s overlap on %s; %s' % (u['table'], cs[i - 1][id_c], cs[i][id_c], g, u['says']))
        elif u['rule'] == 'send_target':
            src_cond, ref_spec, dst_cond = u['arg'].split('|')
            sk, sv = src_cond.split('=')
            dt, dc = ref_spec.split('.')
            dk, dv = dst_cond.split('=')
            tval = {r[dc]: r.get(dk, '') for r in T.get(dt, [])}
            for r in rows:
                if r.get(sk) == sv and tval.get(r[u['col']]) != dv:
                    bad.append('%s: %s (%s -> %s is a %s)' % (u['table'], u['says'], r.get('from', ''), r[u['col']], tval.get(r[u['col']], '')))
        elif u['rule'] == 'control_range':
            ctl = {c['panel'] + '|' + c['param']: c for c in T.get('controls', [])}
            ins_unit = {x['strip'] + '#' + x['slot']: x['unit'] for x in T.get('inserts', [])}
            inst_ids = {x['instrument'] for x in T.get('instruments', [])}
            for i, r in enumerate(rows):
                o = r['owner']
                p = 'song' if o == 'song' else ('unit:' + ins_unit.get(o, '?') if '#' in o else ('sampler' if o in inst_ids else None))
                if not p:
                    bad.append('%s row %d: nothing called "%s" owns a dial' % (u['table'], i + 2, o))
                    continue
                c = ctl.get(p + '|' + r['param'])
                if c:
                    v, lo, hi = num(r[u['col']]), float(c['lo']), float(c['hi'])
                    if v is None or v < lo - 1e-9 or v > hi + 1e-9:
                        bad.append('%s row %d: %s %s must be between %s and %s (it is "%s")' % (u['table'], i + 2, o, c['label'].lower(), c['lo'], c['hi'], r[u['col']]))
        elif u['rule'] == 'order_lt':
            lo_c, hi_c = u['col'].split('|')
            lbl_cs = [c for c in u['arg'].split('|') if c]
            for r in rows:
                a, b = num(r[lo_c]), num(r[hi_c])
                if a is None or b is None or a >= b:
                    lbl = ' '.join(str(r.get(c, '')) for c in lbl_cs)
                    bad.append('%s %s: %s' % (u['table'], lbl, u['says']))
        elif u['rule'] == 'exact_one':
            if rows or T.get('channels'):
                n = sum(1 for r in rows if r.get(u['col']) == u['arg'])
                if n != 1:
                    bad.append('%s: %s' % (u['table'], u['says']))
    return bad


def derpish():
    """Basic Derpish's words (modules/derpish/rows/lexicon.csv) and Groovy's stand-in music pack (learn/): the music pack brings its words
    and its kits, the UX collections (piano keyboard, step grid, mixer...) that come in when it is learned."""
    D = os.path.join(REPO, 'modules', 'derpish')
    out = {'core': [r['word'] for r in table(os.path.join(D, 'rows', 'lexicon.csv'))[1]], 'packs': {}}
    for d in sorted(glob.glob(os.path.join(HERE, 'learn'))):   # Groovy's stand-in pack (learn/: pack.csv, lexicon.csv, kits.csv); the Derpish module's own packs come through derpish-learn.js
        if not os.path.exists(os.path.join(d, 'kits.csv')):
            continue
        meta = {r['key']: r['value'] for r in table(os.path.join(d, 'pack.csv'))[1]}
        out['packs'][meta.get('name') or 'music'] = {'name': meta.get('name'), 'about': meta.get('about', ''), 'words': table(os.path.join(d, 'lexicon.csv'))[1], 'kits': table(os.path.join(d, 'kits.csv'))[1]}
    return out


def derpish_hook():
    """The Derpish module's own understand/learn (PR 407: modules/derpish/views/derpish-learn.js, generated from its rows);
    while it is absent, views/learn.js reads LOFT_DERPISH with a stand-in of the same shape."""
    p = os.path.join(REPO, 'modules', 'derpish', 'views', 'derpish-learn.js')
    return open(p, encoding='utf-8').read().replace('</script', '<\\/script') if os.path.exists(p) else ''


def main():
    T, COLS = load()
    bad = check(T)
    objs = None
    if not bad and os.path.exists(os.path.join(ROWS, 'objects.csv')):
        objs, bad = admit()
    if bad:
        print('Groovy: the rows have %d problem(s); nothing was written.' % len(bad))
        for b in bad:
            print('  - ' + b)
        sys.exit(1)
    feel = os.path.join(UX, 'feel')
    feel_js = open(os.path.join(feel, 'feel.js'), encoding='utf-8').read()
    vcode = groovy.voice_section(feel_js)
    feel_rows = groovy.feel.tables()
    look_css = groovy.feel.look_css(feel_rows['looks'])
    js = lambda o: groovy.pagekit.js(o, ensure_ascii=False)
    safe = groovy.pagekit.script
    rd = lambda p: open(p, encoding='utf-8').read()
    views = [p for p in sorted(glob.glob(os.path.join(HERE, 'views', '*.js'))) if not os.path.basename(p).startswith('test_')]
    if os.environ.get('LOFT_VIEWS'):  # build with only some views (a view under construction must not break the others)
        keep = set(os.environ['LOFT_VIEWS'].split(','))
        views = [p for p in views if os.path.basename(p)[:-3] in keep]
    sheets = [p for p in sorted(glob.glob(os.path.join(HERE, 'views', '*.css'))) if not os.environ.get('LOFT_VIEWS') or os.path.basename(p)[:-4] in os.environ['LOFT_VIEWS'].split(',')]
    needs_path = os.path.join(HERE, 'views', 'NEEDS')
    needs = [l.strip() for l in rd(needs_path).splitlines() if l.strip() and not l.startswith('#')] if os.path.exists(needs_path) else []
    extra_js = '\n'.join('// %s, unchanged\n%s' % (n, safe(rd(os.path.join(UX, n)))) for n in needs if n.endswith('.js'))
    extra_css = '\n'.join(rd(os.path.join(UX, n)) for n in needs if n.endswith('.css'))
    extra_js += '\n// Groovy\'s score reader (modules/groovy/musicxml.js), unchanged\n' + safe(rd(os.path.join(HERE, '..', 'musicxml.js')))
    # the build by prompts (receipt/): the empty studio, the prompts as they were written down, and each accepted step's rows
    rc, run = os.path.join(HERE, 'receipt', 'talk'), 'null'   # the second script, built by talking (the first, receipt/prompts.md, stays as it was run)
    if os.path.isdir(os.path.join(rc, 'steps')) and not os.environ.get('LOFT_ROWS'):
        words = {int(m.group(1)): (m.group(2), ' '.join(m.group(3).split())) for m in
                 re.finditer(r'^(\d+)\. \*\*(.+?)\.\*\* (.*?)(?=\n\n|\Z)', rd(os.path.join(rc, 'prompts.md')).split('## The prompts')[1], re.M | re.S)}
        steps = []
        for f in sorted(glob.glob(os.path.join(rc, 'steps', '[0-9][0-9].json'))):
            d = json.load(open(f, encoding='utf-8'))
            if 'ops' in d:
                steps.append({'n': d['n'], 'title': words[d['n']][0], 'prompt': words[d['n']][1], 'tries': len(d['tries']),
                              'refused': [t['refused'] for t in d['tries'] if t.get('refused')], 'rows': d['rows'], 'ops': d['ops']})
        empty = load(os.path.join(rc, 'empty'))[0]
        # before the kit: a plain studio. Two panels (the rows, in the main area, and the prompts) and no other row at all
        keep = {r['panel']: dict(r) for r in empty['panels'] if r['panel'] in ('rows', 'prompts')}
        keep['rows'].update(area='main', order='1')
        bare = {t: [] for t in empty}
        bare['panels'] = [keep['rows'], keep['prompts']]
        kit = {'remove': [{'table': 'panels', 'where': {'panel': 'rows'}}, {'table': 'panels', 'where': {'panel': 'prompts'}}],
               'add': [{'table': t, 'row': r} for t in empty for r in empty[t]]}
        run = js({'bare': bare, 'kit': kit, 'empty': empty, 'steps': steps})
    # more songs (receipt/songs/): the rows each song's run left, and the shipped song, for the Browser's list
    songs, sdir = 'null', os.path.join(HERE, 'receipt', 'songs')
    if os.path.exists(os.path.join(sdir, 'songs.csv')) and not os.environ.get('LOFT_ROWS'):
        import csv as _csv
        keep = ['channels', 'tones', 'patterns', 'notes', 'tracks', 'clips', 'routes', 'inserts', 'instruments', 'samples', 'partials', 'zones', 'automation', 'strips', 'params']
        out = []
        for s in _csv.DictReader(open(os.path.join(sdir, 'songs.csv'), encoding='utf-8')):
            st = os.path.join(sdir, s['song'], 'state')   # a run's state holds whole tables, so they are read as they are
            if not os.path.isdir(st): st = os.path.join(HERE, 'songs', s['song'])   # a song brought in from its author's project file (songs/from_lmms.py)
            src = T if s['song'] == 'first' else {t: table(os.path.join(st, t + '.csv'))[1] for t in keep} if os.path.isdir(st) else None
            if src: out.append({'song': s['song'], 'title': s['title'], 'about': s['about'], 'rows': {t: src[t] for t in keep}})
        songs = js(out)
    # who made each song (songs/credits.csv) and things worth knowing about them (songs/facts.csv, one source a fact)
    credits = 'null'
    if os.path.exists(os.path.join(HERE, 'songs', 'credits.csv')) and not os.environ.get('LOFT_ROWS'):
        credits = js({'credits': table(os.path.join(HERE, 'songs', 'credits.csv'))[1], 'facts': table(os.path.join(HERE, 'songs', 'facts.csv'))[1],
                      'quotes': table(os.path.join(HERE, 'songs', 'quotes.csv'))[1] if os.path.exists(os.path.join(HERE, 'songs', 'quotes.csv')) else []})
    page = rd(os.path.join(HERE, 'page.html'))
    parts = {
        '/*FEELCSS*/': rd(os.path.join(feel, 'feel.css')).replace('/*FEELLOOKS*/', look_css),
        '/*VIZCSS*/': rd(os.path.join(UX, 'viz', 'viz.css')) + '\n' + extra_css,
        '/*LOFTCSS*/': '\n'.join(rd(p) for p in [os.path.join(HERE, 'loft.css')] + sheets + ([os.path.join(UX, 'suite', 'objview.css')] if objs else [])),
        '/*FEELJS*/': 'window.FEEL_ROWS=' + js(feel_rows) + ';\n' + safe(feel_js),
        '/*VOICES*/': '// feel.js\'s voice section, copied verbatim by build.py\nwindow.GROOVY_VOICES=(function(){\n' + safe(vcode)
                      + '\nreturn {voices: VOICES, names: Object.keys(VOICES), mod: m => { MOD = m; }};\n})();',
        '/*BLOCKSCSS*/': rd(os.path.join(UX, 'blocks', 'blocks.css')),
        '/*BLOCKSJS*/': '// Studio\'s blocks (semantic-layer/ux/blocks/blocks.js), unchanged\n' + safe(rd(os.path.join(UX, 'blocks', 'blocks.js'))),
        '/*VIZJS*/': '// Studio\'s chart engine (semantic-layer/ux/viz/viz.js), unchanged\n' + safe(rd(os.path.join(UX, 'viz', 'viz.js'))),
        '/*EXTRA*/': extra_js,
        '/*ROWS*/': 'window.LOFT_WILD=' + js(table(os.path.join(HERE, 'wild', 'wild.csv'))[1] if os.path.exists(os.path.join(HERE, 'wild', 'wild.csv')) else []) + ';\nwindow.LOFT_DERPISH=' + js(derpish()) + ';\n' + derpish_hook() + '\nwindow.LOFT_CROSS=' + js(table(os.path.join(HERE, 'cross', 'cross.csv'))[1] if os.path.exists(os.path.join(HERE, 'cross', 'cross.csv')) else []) + ';\nwindow.SUITE_OBJECTS=' + (json.dumps(objs, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/') if objs else 'null') + ';\nwindow.LOFT_COLS=' + js(COLS) + ';\nwindow.LOFT_ROWS=' + js(T) + ';\nwindow.LOFT_BUILD=' + run + ';\nwindow.LOFT_SONGS=' + songs + ';\nwindow.LOFT_CREDITS=' + credits + ';',
        '/*LOFTJS*/': '\n'.join(safe(rd(p)) for p in [os.path.join(HERE, 'core.js')] + ([os.path.join(UX, 'suite', 'objects.js'), os.path.join(UX, 'suite', 'objview.js')] if objs else []) + views),   # the suite's objects and its objects view, unchanged
    }
    page = groovy.pagekit.fill(page, parts, 'page.html')
    groovy.pagekit.write(OUT, page)
    print('Groovy: wrote %s (%d KB) from %d tables, %d rows' % (os.path.relpath(OUT, REPO) if OUT.startswith(REPO) else OUT, len(page) // 1024, len(T), sum(len(v) for v in T.values())))


def studio_page():
    """Studio's own page with Groovy in it, as an installed module would be: semantic-layer/ux/studio.html plus Groovy's
    rows, styles, scripts and a hosted shell. Nothing of Studio's is changed. Written beside loft.html; not committed."""
    built = open(OUT, encoding='utf-8').read()
    studio = open(os.path.join(UX, 'studio.html'), encoding='utf-8').read()
    grab = lambda a, b, src=built: src[src.index(a) + len(a):src.index(b, src.index(a))]
    styles = re.findall(r'<style>(.*?)</style>', built, re.S)          # feel, viz, blocks, the studio's own
    scripts = re.findall(r'<script>(.*?)</script>', built, re.S)       # feel, voices, viz, extra, blocks, rows, the studio's own
    names = ['feel', 'voices', 'viz', 'blocks', 'extra', 'rows', 'loft']
    if len(scripts) != len(names):
        raise SystemExit('studio page: expected %d scripts in the built page, found %d' % (len(names), len(scripts)))
    S = dict(zip(names, scripts))
    shell = grab('<body>', '<script>').replace('<div class="lf-app">', '<div class="lf-app lf-hosted">', 1)
    add = ('\n<!-- Groovy, as a module in this page (modules/groovy/loft/build.py --studio) -->\n<style>' + styles[-2] + '\n' + styles[-1] + '</style>\n' + shell
           + '\n<script>' + S['voices'] + '</script>\n<script>if (!window.BLOCKS){' + S['blocks'] + '}</script>\n<script>' + open(os.path.join(HERE, '..', 'musicxml.js'), encoding='utf-8').read().replace('</script', '<\\/script') + '</script>\n<script>' + S['rows'] + '</script>\n<script>' + S['loft']
           + '\n' + open(os.path.join(HERE, 'host_studio.js'), encoding='utf-8').read().replace('</script', '<\\/script') + '</script>\n')
    i = studio.rindex('</body>')
    out = os.environ.get('LOFT_STUDIO_OUT') or os.path.join(os.path.dirname(OUT), 'groovy-in-studio.html')   # LOFT_STUDIO_OUT: write it elsewhere (the site build)
    groovy.pagekit.write(out, studio[:i] + add + studio[i:])
    print('Groovy in Studio: wrote %s (%d KB)' % (os.path.relpath(out, REPO) if out.startswith(REPO) else out, (len(studio) + len(add)) // 1024))


if __name__ == '__main__':
    if '--table' in sys.argv:   # one table as CSV, drawn from the objects (tests and people who want a table)
        n = sys.argv[sys.argv.index('--table') + 1]
        T, COLS = load()
        w = csv.DictWriter(sys.stdout, COLS[n], lineterminator='\n')
        w.writeheader(); w.writerows(T[n]); sys.exit(0)
    main()
    if '--studio' in sys.argv:
        studio_page()
