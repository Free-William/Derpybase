# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The minions build Groovy: every model follows the same talk script, through the same gate.

Each model gets the same studio (talk/empty), the same harness (HARNESS.md) and the same asks (script.csv), one at a
time, each on top of its own earlier answers. Its rows go through the page's own gate (../apply.js). A refusal is sent
back with the page's reasons, up to --tries times. When an accepted answer misses what the person meant (checks.csv),
the person says so once in the check's own words ("No, I mean ...") and the model answers again. Ask 13 is only asked
when its `when` check holds (the routing panel is on screen). Everything is kept: every try, every refusal, the
studio after each edit, and screenshots of the finished studio (shoot.js).

  python3 run.py --models savant --levels slim+recipe
  python3 run.py --models qwen3.5:4b,gemma3:4b --levels full,slim,slim+recipe --base http://localhost:11434 --api ollama
  python3 run.py --models replay:talk            # Claude's own talk run, replayed: checks the harness and the checks

Results: runs/<model>__<level>/ (steps/, state/, log.csv, shots/), runs/summary.csv (one row per model x level) and
runs/receipt.json. Stdlib only.
"""
import argparse, csv, glob, hashlib, json, os, re, shutil, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RECEIPT = os.path.dirname(HERE)
STOP = set('a an and the to of in it is i me my can you could be some it\'s that this with for on at so just but or '
           'there what where how do does not no yes like bit kind sort any one up out all its make let get'.split())


def rows(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def table_text(path):
    with open(path, encoding='utf-8') as f:
        return f.read().strip()


def load_state(state_dir):
    """{table: [row dicts]} for every table the gate wrote."""
    out = {}
    for p in sorted(glob.glob(os.path.join(state_dir, '*.csv'))):
        out[os.path.basename(p)[:-4]] = rows(p)
    return out


def headers(state_dir):
    out = {}
    for p in sorted(glob.glob(os.path.join(state_dir, '*.csv'))):
        with open(p, newline='', encoding='utf-8') as f:
            out[os.path.basename(p)[:-4]] = next(csv.reader(f), [])
    return out


# ---------------------------------------------------------------- what the model sees

def notes_summary(state_dir):
    """One line per loop and channel instead of every note: what the slim level gives."""
    groups = {}
    for r in rows(os.path.join(state_dir, 'notes.csv')):
        k = (r.get('pattern', ''), r.get('channel', ''))
        g = groups.setdefault(k, {'n': 0, 'steps': [], 'pitches': []})
        g['n'] += 1
        try:
            g['steps'].append(int(float(r.get('step') or 0)))
        except ValueError:
            pass
        if r.get('pitch'):
            g['pitches'].append(r['pitch'])
    with open(os.path.join(state_dir, 'notes.csv'), newline='', encoding='utf-8') as f:
        head = next(csv.reader(f), [])
    lines = ['notes (summed up: one line per loop and channel; the header is the table\'s real columns)', ','.join(head)]
    for (pat, ch), g in sorted(groups.items()):
        p = sorted(set(g['pitches']))
        lines.append('- loop %s, channel %s: %d notes on steps %s to %s%s' % (
            pat, ch, g['n'], min(g['steps'], default=0), max(g['steps'], default=0),
            (', pitches ' + ' '.join(p[:12]) + (' ...' if len(p) > 12 else '')) if p else ''))
    return '\n'.join(lines)


def state_block(state_dir, how):
    parts = []
    for p in sorted(glob.glob(os.path.join(state_dir, '*.csv'))):
        name = os.path.basename(p)[:-4]
        if how == 'slim' and name in ('rules', 'findings'):
            continue
        if how == 'slim' and name == 'notes':
            parts.append(notes_summary(state_dir))
            continue
        parts.append('%s\n%s' % (name, table_text(p)))
    return '\n\n'.join(parts)


def words(text):
    out = set()
    for w in re.findall(r"[a-z']+", text.lower()):
        if w in STOP or len(w) < 3:
            continue
        out.add(w[:-1] if w.endswith('s') and len(w) > 4 else w)
    return out


def recipe_pool():
    """Every accepted step of Groovy's other runs, with the words of the prompt that asked for it. The talk run is
    left out: it answered these same asks."""
    pool = []
    for pm in [os.path.join(RECEIPT, 'prompts.md')] + sorted(glob.glob(os.path.join(RECEIPT, 'songs', '*', 'prompts.md'))):
        run = os.path.dirname(pm)
        text = open(pm, encoding='utf-8').read()
        for n, title, body in re.findall(r'^(\d+)\. \*\*(.+?)\*\* (.+?)(?=\n\d+\. \*\*|\n\n|\Z)', text, re.M | re.S):
            f = os.path.join(run, 'steps', '%02d.json' % int(n))
            if not os.path.exists(f):
                continue
            s = json.load(open(f, encoding='utf-8'))
            if not s.get('ops'):
                continue
            pool.append({'from': os.path.relpath(f, RECEIPT), 'prompt': ' '.join((title + ' ' + body).split()),
                         'words': words(title + ' ' + body), 'ops': s['ops']})
    return pool


def nearest(pool, ask):
    w = words(ask)
    best, score = None, 0.0
    for r in pool:
        s = len(w & r['words']) / (len(w | r['words']) or 1)
        if s > score:
            best, score = r, s
    return best, score


def trim_ops(ops, n=40):
    """At most n rows of a recipe, so the example fits a small model's window; says how many were cut."""
    out, cut = {}, 0
    left = n
    for k in ('add', 'set', 'remove'):
        items = ops.get(k) or []
        out[k] = items[:max(left, 0)]
        cut += len(items) - len(out[k])
        left -= len(out[k])
    return out, cut


def recipe_block(rec, score):
    ops, cut = trim_ops(rec['ops'])
    return ('An accepted answer from another run of this studio, to the most similar ask the savant could find '
            '(word overlap %.2f). Its ids and tables may not fit this studio; use it as a pattern, not a copy.\n'
            'The ask: %s\nThe answer%s: %s' % (score, rec['prompt'],
                                               ' (first 40 rows; %d more cut)' % cut if cut else '',
                                               json.dumps(ops, separators=(',', ':'))))


def system_prompt(state_dir, level, harness, recipe=None):
    s = harness + '\n\n## The studio now\n\n' + state_block(state_dir, level['state'])
    if recipe:
        s += '\n\n## A hint from the savant\n\n' + recipe
    return s


# ---------------------------------------------------------------- models

THINK = {'off': False, 'false': False, 'no': False, '0': False, 'on': True, 'true': True, 'yes': True, '1': True,
         'low': 'low', 'medium': 'medium', 'high': 'high'}


def think_arg(v):
    """--think, read strictly: a word it doesn't know is refused, never read as off (audit3 CX-15)."""
    if str(v).lower() not in THINK:
        raise argparse.ArgumentTypeError('--think takes on, off, low, medium or high, not %r' % v)
    return THINK[str(v).lower()]


def json_format(args):
    """Ollama's format json, only with thinking off: grammar-constrained output and a thinking pass are not asked for
    together (AG-P2-1); with thinking on, parse_ops reads the first JSON object out of the reply."""
    return 'json' if args.api == 'ollama' and args.think is False else ''


def request_body(model, messages, args):
    if args.api == 'ollama':
        body = {'model': model, 'messages': messages, 'stream': False,
                'options': {'temperature': 0, 'num_ctx': args.num_ctx, 'num_predict': args.max_tokens}}
        if json_format(args):
            body['format'] = json_format(args)
        if args.think is not None:
            body['think'] = args.think
    else:
        body = {'model': model, 'messages': messages, 'temperature': 0, 'max_tokens': args.max_tokens}
        if args.reasoning_effort:
            body['reasoning_effort'] = args.reasoning_effort
    return body


def call_model(model, messages, args):
    """One reply's text, the seconds it took, and why it ended ({finish, tokens}: finish 'length' is cut off at
    --max-tokens)."""
    t = time.time()
    body = request_body(model, messages, args)
    url = args.base.rstrip('/') + ('/api/chat' if args.api == 'ollama' else '/chat/completions')
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    if args.key:
        req.add_header('Authorization', 'Bearer ' + args.key)
    with urllib.request.urlopen(req, timeout=args.timeout) as r:
        d = json.loads(r.read())
    if args.api == 'ollama':
        text, meta = d['message']['content'], {'finish': d.get('done_reason') or '', 'tokens': d.get('eval_count') or 0}
    else:
        ch = d['choices'][0]
        text, meta = ch['message']['content'], {'finish': ch.get('finish_reason') or '',
                                                'tokens': (d.get('usage') or {}).get('completion_tokens') or 0}
    return text or '', time.time() - t, meta


def parse_ops(text):
    """The first JSON object in a reply, as add/set/remove lists; None when there is none."""
    text = re.sub(r'(?is)<think>.*?</think>', '', text or '')
    text = re.split(r'(?i)<think>', re.split(r'(?i)</think>', text)[-1])[0]   # template-opened, or cut off unclosed
    start = text.find('{')
    while start >= 0:
        depth, quote, esc = 0, False, False
        for i in range(start, len(text)):
            c = text[i]
            if quote:
                esc = (c == '\\' and not esc)
                if c == '"' and not esc:
                    quote = False
                continue
            if c == '"':
                quote = True
            elif c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    try:
                        d = json.loads(text[start:i + 1])
                    except ValueError:
                        break
                    if isinstance(d, dict) and any(k in d for k in ('add', 'set', 'remove')):
                        return {k: d.get(k) if isinstance(d.get(k), list) else [] for k in ('add', 'set', 'remove')}
                    break
        start = text.find('{', start + 1)
    return None


KEYS = {'params': ('owner', 'param'), 'routes': ('from', 'to', 'kind'), 'automation': ('owner', 'param', 'bar'),
        'notes': ('pattern', 'channel', 'step', 'pitch'), 'zones': ('instrument', 'sample', 'low'),
        'partials': ('sample', 'kind', 'ratio'), 'inserts': ('strip', 'slot')}


def prune(ops, why):
    """The savant's second try: its last answer without every row the gate's reasons name ("clips row 2: ...",
    "no strips row matches {...}"). None when nothing named could be taken out, or nothing would be left."""
    named, wheres = set(), []
    for w in why:
        for t, k in re.findall(r'\b([a-z]+) row (\d+):', w):
            named.add((t, int(k)))
        for m in re.finditer(r'no ([a-z]+) row matches (\{.*?\})', w):
            try:
                wheres.append((m.group(1), json.loads(m.group(2))))
            except ValueError:
                pass
    if not named and not wheres:
        return None
    seen, add = {}, []
    for a in ops.get('add') or []:
        t = a.get('table')
        seen[t] = seen.get(t, 0) + 1
        if (t, seen[t]) not in named:
            add.append(a)
    keep = lambda o: not any(o.get('table') == t and o.get('where') == w for t, w in wheres)
    out = {'add': add, 'set': [o for o in ops.get('set') or [] if keep(o)], 'remove': [o for o in ops.get('remove') or [] if keep(o)]}
    if out == ops or not any(out.values()):
        return None
    return out


def savant_answer(state_dir, ask, pool):
    """The built-in recipe savant: no language model. Replays the nearest accepted answer, without rows whose key is
    already in the studio, and fills columns the old answer lacks with empty text."""
    rec, score = nearest(pool, ask)
    if not rec:
        return {'add': [], 'set': [], 'remove': []}, None, 0
    st, heads = load_state(state_dir), headers(state_dir)
    have = {}
    for t, rs in st.items():
        k = KEYS.get(t, (heads[t][0],) if heads.get(t) else ())
        have[t] = {tuple(r.get(c, '') for c in k) for r in rs}
    add = []
    for a in rec['ops'].get('add') or []:
        t, row = a.get('table'), dict(a.get('row') or {})
        if t not in heads:
            continue
        k = KEYS.get(t, (heads[t][0],))
        if tuple(row.get(c, '') for c in k) in have[t]:
            continue
        have[t].add(tuple(row.get(c, '') for c in k))
        add.append({'table': t, 'row': {c: str(row.get(c, '')) for c in heads[t]}})
    return {'add': add, 'set': list(rec['ops'].get('set') or []), 'remove': list(rec['ops'].get('remove') or [])}, rec, score


# ---------------------------------------------------------------- the gate and the checks

def gate(run_rel, n, title):
    p = subprocess.run(['node', os.path.join(RECEIPT, 'apply.js')] + ([str(n), title] if n else []),
                       env=dict(os.environ, LOFT_RUN=run_rel, PYTHON=os.environ.get('PYTHON') or sys.executable), capture_output=True, text=True, timeout=600)
    out = p.stdout + p.stderr
    if p.returncode == 0:
        return True, out, []
    why = [l.strip()[2:] for l in out.splitlines() if l.strip().startswith('- ')]
    return False, out, why or [out.strip()[-500:]]


def matches(r, where):
    if not where:
        return True
    for part in where.split('&'):
        k, _, v = part.partition('=')
        if (r.get(k) or '') != v:
            return False
    return True


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def check(c, before, after):
    """One checks.csv row against the studio before and after an answer. True when the person got what they meant."""
    tables = c['table'].split('|')
    sel = lambda st: [r for t in tables for r in st.get(t, []) if matches(r, c['where'])]
    a, b, op = sel(after), sel(before), c['op']
    if op == '>=':
        return len(a) >= int(c['value'])
    if op == '=':
        return len(a) == int(c['value'])
    if op == 'delta>=':
        return len(a) - len(b) >= int(c['value'])
    if op == 'changed>=':
        sa = {json.dumps(r, sort_keys=True) for r in a}
        sb = {json.dumps(r, sort_keys=True) for r in b}
        return len(sa ^ sb) >= int(c['value'])
    # a value that isn't a number never meets a number check (it used to count as 0, so "loud" -> "0.5" went up)
    nums = lambda rs: [n for n in (num(r.get('value')) for r in rs) if n is not None]  # noqa: E731
    if op == 'value>=':
        return any(n >= float(c['value']) for n in nums(a))
    if op == 'up':
        return bool(nums(a)) and max(nums(a)) > max(nums(b), default=0)
    raise ValueError('unknown op ' + op)


# ---------------------------------------------------------------- one run

def fingerprint(state):
    """What makes this Groovy look and sound like itself: for comparing runs."""
    p = lambda k: next((r.get('value') for r in state.get('params', []) if r.get('owner') == 'song' and r.get('param') == k), '')
    panels = sorted('%s@%s' % (r['panel'], r.get('area', '')) for r in state.get('panels', []))
    return {'panels': '|'.join(panels), 'bpm': p('bpm'), 'bars': p('bars'),
            'tracks': len(state.get('tracks', [])), 'clips': len(state.get('clips', [])),
            'instruments': len(state.get('instruments', [])), 'inserts': len(state.get('inserts', [])),
            'automation': len(state.get('automation', [])), 'notes': len(state.get('notes', [])),
            'colors': hashlib.sha1('|'.join(sorted(r.get('color', '') for r in state.get('strips', []))).encode()).hexdigest()[:8]}


def run_one(model, level, args, script, checks, pool, harness, out_root):
    tag = re.sub(r'[^A-Za-z0-9._-]+', '-', model) + '__' + level['level']
    run_dir = os.path.join(out_root, tag)
    if os.path.exists(run_dir):
        shutil.rmtree(run_dir)
    os.makedirs(os.path.join(run_dir, 'steps'))
    shutil.copytree(os.path.join(RECEIPT, 'talk', 'empty'), os.path.join(run_dir, 'empty'))
    run_rel = os.path.relpath(run_dir, RECEIPT)
    ok, out, _ = gate(run_rel, 0, '')
    if not ok:
        raise SystemExit('The empty studio did not load:\n' + out)
    state_dir = os.path.join(run_dir, 'state')
    log, edit = [], 0
    replay = None
    if model.startswith('replay:'):
        rdir = os.path.join(RECEIPT, model.split(':', 1)[1], 'steps')
        replay = {int(f[:2]): json.load(open(os.path.join(rdir, f)))['ops'] for f in os.listdir(rdir) if re.match(r'^\d\d\.json$', f)}
    t_run = time.time()

    def answer(ask_step, ask_text, messages_extra, kind):
        """One edit: up to args.tries replies through the gate. Returns the log row."""
        nonlocal edit
        edit += 1
        before = load_state(state_dir)
        rec, score = nearest(pool, ask_text) if level['recipe'] == '1' else (None, 0)
        sysmsg = system_prompt(state_dir, level, harness, recipe_block(rec, score) if rec else None)
        messages = [{'role': 'system', 'content': sysmsg}] + messages_extra
        row = {'edit': edit, 'step': ask_step, 'kind': kind, 'tries': 0, 'accepted': 0, 'not_json': 0, 'cut': 0,
               'refusals': 0, 'endpoint_errors': 0, 'seconds': 0.0, 'prompt_chars': len(sysmsg) + sum(len(m['content']) for m in messages_extra),
               'recipe': rec['from'] if rec else '', 'why': ''}
        savant_ops = None
        for t in range(args.tries):
            row['tries'] += 1
            if model == 'savant':
                if savant_ops is None:
                    savant_ops, srec, _ = savant_answer(state_dir, ask_text, pool)
                    row['recipe'] = srec['from'] if srec else ''
                text, secs = json.dumps(savant_ops), 0.0
            elif replay is not None:
                ops = replay.get(ask_step) if kind == 'ask' else {'add': [], 'set': [], 'remove': []}
                text, secs = json.dumps(ops or {}), 0.0
            else:
                try:
                    text, secs, meta = call_model(model, messages, args)
                except Exception as e:  # an endpoint error is a try that produced nothing
                    row['endpoint_errors'] += 1
                    row['why'] = 'endpoint: %s' % e
                    continue
            row['seconds'] += secs
            ops = parse_ops(text)
            if ops is None and model not in ('savant',) and replay is None and meta['finish'] == 'length':
                row['cut'] += 1   # cut off at --max-tokens: counted apart from a reply that isn't JSON
                row['why'] = 'cut off at %s tokens' % (meta['tokens'] or args.max_tokens)
                with open(os.path.join(run_dir, 'steps', '%02d.reply-%d.txt' % (edit, row['tries'])), 'w', encoding='utf-8') as f:
                    f.write(text)
                continue
            with open(os.path.join(run_dir, 'steps', '%02d.reply-%d.txt' % (edit, row['tries'])), 'w', encoding='utf-8') as f:
                f.write(text)
            if ops is None:
                row['not_json'] += 1
                row['why'] = 'not JSON'
                messages = messages + [{'role': 'assistant', 'content': text[:4000]},
                                       {'role': 'user', 'content': 'That was not one JSON object with add, set and remove. Reply with only the JSON object.'}]
                continue
            with open(os.path.join(run_dir, 'steps', '%02d.try.json' % edit), 'w', encoding='utf-8') as f:
                json.dump(ops, f, indent=1)
            ok, out, why = gate(run_rel, edit, ('%s (correction)' % script_by[ask_step]['title']) if kind == 'correction' else script_by[ask_step]['title'])
            if ok:
                row['accepted'] = 1
                row['why'] = ''
                break
            row['refusals'] += 1
            row['why'] = '; '.join(why)[:600]
            messages = messages + [{'role': 'assistant', 'content': json.dumps(ops)[:6000]},
                                   {'role': 'user', 'content': 'The studio refused that, and nothing changed. It said:\n- ' + '\n- '.join(why) +
                                    '\nSend the whole corrected JSON again.'}]
            if replay is not None:
                break  # a replay gives the same answer every time
            if model == 'savant':
                savant_ops = prune(ops, why)  # the savant keeps what the gate did not name and tries again
                if savant_ops is None:
                    break
        if not row['accepted']:
            # a refused edit leaves no step behind: keep its record beside the steps, and the next edit reuses the number
            f = os.path.join(run_dir, 'steps', '%02d.json' % edit)
            if os.path.exists(f):
                os.replace(f, os.path.join(run_dir, 'steps', '%02d.refused-step%d-%s.json' % (edit, ask_step, kind)))
            tf = os.path.join(run_dir, 'steps', '%02d.try.json' % edit)
            if os.path.exists(tf):
                os.replace(tf, os.path.join(run_dir, 'steps', '%02d.refused-step%d-%s.try.json' % (edit, ask_step, kind)))
            for f in glob.glob(os.path.join(run_dir, 'steps', '%02d.reply-*.txt' % edit)):
                os.replace(f, f.replace('.reply-', '.refused-step%d-%s.reply-' % (ask_step, kind)))
            edit -= 1
        after = load_state(state_dir)
        return row, before, after

    script_by = {int(s['step']): s for s in script}
    for s in script:
        n = int(s['step'])
        mine = [c for c in checks if int(c['step']) == n]
        if s['when']:
            w = next(c for c in mine if c['id'] == s['when'])
            if not check(w, load_state(state_dir), load_state(state_dir)):
                log.append({'edit': '', 'step': n, 'kind': 'skipped', 'why': 'when %s did not hold' % s['when']})
                continue
        graded = [c for c in mine if c['id'] != s['when']]
        row, before, after = answer(n, s['ask'], [{'role': 'user', 'content': s['ask']}], 'ask')
        missed = [c for c in graded if not check(c, before, after)]
        row['checks'] = '%d/%d' % (len(graded) - len(missed), len(graded))
        row['missed'] = '|'.join(c['id'] for c in missed)
        log.append(row)
        if missed and args.corrections:
            said = ' '.join(c['correction'] for c in missed)
            msgs = [{'role': 'user', 'content': s['ask']},
                    {'role': 'assistant', 'content': '(My answer to that is in: the studio below is how it left things.)'},
                    {'role': 'user', 'content': said}]
            row2, b2, a2 = answer(n, s['ask'] + ' ' + said, msgs, 'correction')
            still = [c for c in missed if not check(c, before, a2)]
            row2['checks'] = '%d/%d' % (len(graded) - len(still), len(graded))
            row2['missed'] = '|'.join(c['id'] for c in still)
            row2['said'] = said
            log.append(row2)
    secs = time.time() - t_run
    cols = ['edit', 'step', 'kind', 'tries', 'accepted', 'not_json', 'cut', 'refusals', 'endpoint_errors', 'seconds', 'prompt_chars', 'checks', 'missed', 'recipe', 'said', 'why']
    with open(os.path.join(run_dir, 'log.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        for r in log:
            w.writerow({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
    final = load_state(state_dir)
    sound = gate(run_rel, 0, '')[1]
    m = re.search(r'The song plays (\d+) notes(?:; bar \d+ renders at rms ([\d.]+))?', sound)
    asks = [r for r in log if r['kind'] == 'ask']
    first = {r['step']: r for r in asks}
    corr = [r for r in log if r['kind'] == 'correction']
    done = sum(1 for r in asks if r['accepted'] and not r['missed'])
    done_after = sum(1 for r in asks if r['accepted'] and not r['missed']) + sum(1 for r in corr if r['accepted'] and not r['missed'])
    summary = {'model': model, 'level': level['level'], 'asked': len(asks),
               'skipped': sum(1 for r in log if r['kind'] == 'skipped'),
               'accepted': sum(r['accepted'] for r in asks),
               'first_try': sum(1 for r in asks if r['accepted'] and r['tries'] == 1),
               'met_first_answer': done, 'met_after_correction': done_after,
               'corrections': len(corr), 'corrections_that_fixed_it': sum(1 for r in corr if r['accepted'] and not r['missed']),
               'checks_met': sum(int(r['checks'].split('/')[0]) for r in (corr_last(log)) if r.get('checks')),
               'checks_of': sum(int(r['checks'].split('/')[1]) for r in asks if r.get('checks')),
               'refusals': sum(r['refusals'] for r in log if 'refusals' in r), 'not_json': sum(r['not_json'] for r in log if 'not_json' in r),
               'cut': sum(r['cut'] for r in log if 'cut' in r),
               'endpoint_errors': sum(r['endpoint_errors'] for r in log if 'endpoint_errors' in r),
               'model_seconds': round(sum(r['seconds'] for r in log if 'seconds' in r), 1), 'run_seconds': round(secs, 1),
               'max_prompt_chars': max((r['prompt_chars'] for r in log if 'prompt_chars' in r), default=0),
               'notes_played': int(m.group(1)) if m else 0, 'rms': float(m.group(2)) if m and m.group(2) else 0.0}
    summary.update(fingerprint(final))
    if args.shots:
        p = subprocess.run(['node', os.path.join(HERE, 'shoot.js'), run_rel, os.path.join(run_dir, 'shots')], env=dict(os.environ, PYTHON=os.environ.get('PYTHON') or sys.executable), capture_output=True, text=True, timeout=600)
        summary['shots'] = p.stdout.strip().splitlines()[-1] if p.returncode == 0 and p.stdout.strip() else 'failed: ' + (p.stdout + p.stderr)[-200:]
    return summary


def corr_last(log):
    """For each ask, its last word: the correction when there was one, else the ask."""
    last = {}
    for r in log:
        if r['kind'] in ('ask', 'correction'):
            last[r['step']] = r
    return list(last.values())


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()[:16]


def receipt_of(args, models, lv):
    """Every setting the run used, the cap included (audit3 CX-15: the receipt named neither cap nor format)."""
    rev = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=HERE, capture_output=True, text=True).stdout.strip()
    return {'source_revision': rev, 'hardware': args.hardware, 'api': args.api, 'base': args.base, 'num_ctx': args.num_ctx,
            'max_tokens': args.max_tokens, 'think': args.think, 'format': json_format(args), 'reasoning_effort': args.reasoning_effort,
            'timeout': args.timeout, 'tries': args.tries, 'corrections': args.corrections,
            'files': {f: sha(os.path.join(HERE, f)) for f in ('HARNESS.md', 'script.csv', 'checks.csv', 'support.csv', 'run.py')},
            'gate': sha(os.path.join(RECEIPT, 'apply.js')), 'models': models, 'levels': lv}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--models', default='savant', help='comma list: model tags, savant, replay:<run> (e.g. replay:talk), or tier:small etc. from models.csv')
    ap.add_argument('--levels', default='slim+recipe', help='comma list from support.csv, or all')
    ap.add_argument('--base', default='http://localhost:11434')
    ap.add_argument('--api', choices=['ollama', 'openai'], default='ollama')
    ap.add_argument('--key', default=os.environ.get('MINIONS_KEY', ''))
    ap.add_argument('--num-ctx', type=int, default=32768)
    ap.add_argument('--max-tokens', type=int, default=8192)
    ap.add_argument('--think', type=think_arg, default=False,
                    help='on, off (the default: an edit is one JSON object), or low/medium/high for a model that takes a level')
    ap.add_argument('--reasoning-effort', default='')
    ap.add_argument('--tries', type=int, default=3)
    ap.add_argument('--no-corrections', dest='corrections', action='store_false')
    ap.add_argument('--no-shots', dest='shots', action='store_false')
    ap.add_argument('--timeout', type=int, default=900)
    ap.add_argument('--out', default=os.path.join(HERE, 'runs'))
    ap.add_argument('--hardware', default='')
    args = ap.parse_args(argv)
    script = rows(os.path.join(HERE, 'script.csv'))
    checks = rows(os.path.join(HERE, 'checks.csv'))
    levels = {r['level']: r for r in rows(os.path.join(HERE, 'support.csv'))}
    known = rows(os.path.join(HERE, 'models.csv'))
    models = []
    for m in args.models.split(','):
        m = m.strip()
        if m.startswith('tier:'):
            models += [r['tag'] for r in known if r['tier'] == m[5:]]
        elif m:
            models.append(m)
    lv = list(levels) if args.levels == 'all' else [l.strip() for l in args.levels.split(',')]
    harness = open(os.path.join(HERE, 'HARNESS.md'), encoding='utf-8').read()
    pool = recipe_pool()
    os.makedirs(args.out, exist_ok=True)
    summaries = []
    sp = os.path.join(args.out, 'summary.csv')
    for m in models:
        for l in lv:
            print('==', m, l, flush=True)
            # the savant and replays have no language model: the level changes nothing for them, so they run once
            if (m == 'savant' or m.startswith('replay:')) and any(s['model'] == m for s in summaries):
                continue
            s = run_one(m, levels[l], args, script, checks, pool, harness, args.out)
            s['hardware'] = args.hardware
            summaries.append(s)
            print('   asked %(asked)d, accepted %(accepted)d (%(first_try)d first try), met %(met_first_answer)d then %(met_after_correction)d after corrections, '
                  'checks %(checks_met)d/%(checks_of)d, refusals %(refusals)d, not JSON %(not_json)d, cut off %(cut)d, plays %(notes_played)d notes, %(model_seconds)ss' % s, flush=True)
            old = rows(sp) if os.path.exists(sp) else []
            old = [r for r in old if not (r['model'] == s['model'] and r['level'] == s['level'])] + [s]
            keys = list(dict.fromkeys(k for r in old for k in r))
            with open(sp, 'w', newline='', encoding='utf-8') as f:
                w = csv.DictWriter(f, fieldnames=keys)
                w.writeheader()
                w.writerows(old)
    receipt = receipt_of(args, models, lv)
    if args.api == 'ollama' and any(m not in ('savant',) and not m.startswith('replay:') for m in models):
        try:
            with urllib.request.urlopen(args.base.rstrip('/') + '/api/tags', timeout=10) as r:
                tags = json.loads(r.read()).get('models', [])
            receipt['digests'] = {t['name']: t.get('digest', '') for t in tags if t['name'] in models or t['name'].split(':latest')[0] in models}
        except Exception as e:
            receipt['digests'] = 'unavailable: %s' % e
    with open(os.path.join(args.out, 'receipt.json'), 'w') as f:
        json.dump(receipt, f, indent=1)
    return summaries


if __name__ == '__main__':
    main()
