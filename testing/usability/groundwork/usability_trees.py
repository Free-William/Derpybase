# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""P51 Usability Groundwork: catalogue + terrain-compatible exploratory trees, seals, checks, and viewer.

Everything lives in rows (*.csv). Code only seals, validates against checks.csv (T1-T5 + U1-U5),
runs deliberate-break self-tests, and draws an interactive HTML view from the rows.

  python testing/usability/groundwork/usability_trees.py seal SCOPE "note"
  python testing/usability/groundwork/usability_trees.py check
  python testing/usability/groundwork/usability_trees.py --self-test
  python testing/usability/groundwork/usability_trees.py build
"""
import csv
import datetime
import hashlib
import html
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REQ_FAMILIES = {
    'Nielsen', 'Fitts', 'Hick', 'Gestalt', 'WCAG 2.2 AA', 'Plain Language', 'Form Design'
}
REQ_PRINCIPLE_COLS = ('principle', 'source', 'what it says', 'how to check it', 'typical bends')


def rd(name, root=HERE):
    p = os.path.join(root, name + '.csv')
    if not os.path.exists(p):
        return []
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def prefix_bytes(name, n, root=HERE):
    with open(os.path.join(root, name + '.csv'), 'rb') as f:
        raw = f.read().replace(b'\r\n', b'\n')
    lines = raw.split(b'\n')
    return b'\n'.join(lines[:n + 1]) + b'\n'


def bundle_sha(n_nodes, n_decisions, n_principles, root=HERE):
    h = hashlib.sha256()
    for name, n in (('principles', n_principles), ('trees_nodes', n_nodes), ('decisions', n_decisions)):
        h.update(f'==={name}:{n}===\n'.encode('utf-8'))
        h.update(prefix_bytes(name, n, root=root))
    return h.hexdigest()


def valid_seals(root=HERE):
    out = {}
    for s in rd('seals', root):
        nn = int(s['nodes_rows'])
        nd = int(s['decisions_rows'])
        np_ = int(s['principles_rows'])
        ok = bundle_sha(nn, nd, np_, root=root) == s['sha256']
        out[s['seal_id']] = {'row': s, 'ok': ok, 'nodes_rows': nn}
    return out


def seal(scope, note, root=HERE):
    n_nodes = len(rd('trees_nodes', root))
    n_decisions = len(rd('decisions', root))
    n_principles = len(rd('principles', root))
    sha = bundle_sha(n_nodes, n_decisions, n_principles, root=root)
    existing = rd('seals', root)
    sid = f'S{len(existing) + 1:02d}'
    ts = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    with open(os.path.join(root, 'seals.csv'), 'a', newline='', encoding='utf-8') as f:
        csv.writer(f, lineterminator='\n').writerow(
            [sid, scope, n_nodes, n_decisions, n_principles, sha, ts, note]
        )
    print(f'Sealed {sid} ({scope}): principles={n_principles}, nodes={n_nodes}, decisions={n_decisions}')
    print(f'sha256={sha}')
    return sid, sha


def run_checks(root=HERE):
    principles = rd('principles', root)
    nodes = rd('trees_nodes', root)
    decisions = rd('decisions', root)
    walks = rd('walks', root)
    finds = rd('finds', root)
    seals = valid_seals(root)

    issues = []
    # U1: catalogue families + non-empty required columns + Nielsen 10 count
    fams = {r.get('family', '').strip() for r in principles}
    missing_fams = sorted(REQ_FAMILIES - fams)
    if missing_fams:
        issues.append(('U1', 'principles', f'missing families: {", ".join(missing_fams)}'))
    nielsen_n = sum(1 for r in principles if r.get('family', '').strip() == 'Nielsen')
    if nielsen_n < 10:
        issues.append(('U1', 'principles', f'expected >=10 Nielsen heuristics, got {nielsen_n}'))
    for i, r in enumerate(principles, 2):
        for col in REQ_PRINCIPLE_COLS:
            if not (r.get(col) or '').strip():
                issues.append(('U1', f'principles:{i}', f'empty column {col}'))

    pids = {r.get('id', '').strip() for r in principles if r.get('id')}
    nids = {r.get('id', '').strip() for r in nodes if r.get('id')}
    order = {r['id']: idx for idx, r in enumerate(nodes)}

    # U5: seal integrity
    for sid, info in seals.items():
        if not info['ok']:
            issues.append(('U5', sid, 'seal SHA-256 mismatch against CSV prefixes'))

    # T1 & T5: children count >= 2 and sibling p sum <= 1.0001
    kids = {}
    trees = {}
    for r in nodes:
        kids.setdefault(r['parent'], []).append(r)
        trees.setdefault(r['tree'], []).append(r)
    for r in nodes:
        ch = kids.get(r['id'], [])
        if ch and len(ch) < 2:
            issues.append(('T1', r['id'], f'expanded node has only {len(ch)} child'))
    for parent, ch in kids.items():
        if not parent:
            continue
        tot = sum(float(c['p'] or 0) for c in ch)
        if tot > 1.0001:
            issues.append(('T5', parent, f'children p sums to {tot:.3f} > 1.0'))

    # U3: each tree has an expected winner and a deliberate_bend
    for tname, tnodes in trees.items():
        if not any((n.get('expected_winner') or '').strip().lower() == 'yes' for n in tnodes):
            issues.append(('U3', tname, 'tree has no expected_winner=yes branch'))
        if not any((n.get('option_kind') or '').strip() == 'deliberate_bend' for n in tnodes):
            issues.append(('U3', tname, 'tree has no deliberate_bend branch'))

    # T2, T3, T4: walks and finds
    for w in walks:
        nid = w['node']
        if nid not in nids:
            issues.append(('T4', nid, 'walk names unknown node'))
            continue
        sinfo = seals.get(w.get('seal_id', ''))
        if not sinfo or not sinfo['ok'] or order[nid] >= sinfo['nodes_rows']:
            issues.append(('T2', nid, f'walked without valid pre-test seal ({w.get("seal_id")})'))
        if not any(f['node'] == nid for f in finds):
            issues.append(('T3', nid, 'walked node has no finds row'))

    for f in finds:
        if f['node'] not in nids:
            issues.append(('T4', f['node'], 'finds row names unknown node'))

    # U2, U4, T4: decisions
    for i, d in enumerate(decisions, 2):
        nid = d.get('node', '').strip()
        if nid not in nids:
            issues.append(('T4', f'decisions:{i}', f'unknown node {nid}'))
        pid = d.get('principle', '').strip()
        if pid not in pids:
            issues.append(('U2', f'decisions:{i}', f'unknown principle id {pid}'))
        fb = (d.get('follows|bends') or '').strip()
        if fb not in ('follows', 'bends'):
            issues.append(('U2', f'decisions:{i}', f'invalid follows|bends value {fb!r}'))
        why = (d.get('why') or '').strip()
        if not why:
            issues.append(('U2', f'decisions:{i}', 'empty why'))
        elif fb == 'bends' and len(why) < 25:
            issues.append(('U4', f'decisions:{i}', f'bends why too terse ({len(why)} chars)'))

    return issues


def self_test():
    """Deliberate-break tests (spec 15.1): mutate a copy for every check T1-T5 & U1-U5 and verify detection."""
    def clone():
        d = tempfile.mkdtemp(prefix='b41_mut_')
        for fn in ('principles.csv', 'trees_nodes.csv', 'decisions.csv', 'checks.csv', 'seals.csv', 'walks.csv', 'finds.csv'):
            src = os.path.join(HERE, fn)
            if os.path.exists(src):
                shutil.copy(src, os.path.join(d, fn))
        return d

    def append_row(root, fn, row):
        with open(os.path.join(root, fn), 'a', newline='', encoding='utf-8') as f:
            csv.writer(f, lineterminator='\n').writerow(row)

    def write_rows(root, fn, rows):
        with open(os.path.join(root, fn), 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator='\n')
            w.writeheader()
            w.writerows(rows)

    cases = []

    # T1: single child on an expanded node
    d = clone()
    append_row(d, 'trees_nodes.csv', ['W1.1', 'W1', 'suite-workspace', '2', 'Studio Suite Main Workspace',
               'layout', 'conventional', 'practitioner', 'add', '0.50', 'ask', 'prop', 'exp', 'no', 'test'])
    cases.append(('T1', d))

    # T2: walk without valid seal
    d = clone()
    append_row(d, 'walks.csv', ['W0', 'test', 'probe', 'S99', '1280x800', 'ran'])
    cases.append(('T2', d))

    # T3: walked node with valid seal but no finds row
    d = clone()
    sid, _ = seal('test', 'mut-t3', root=d)
    append_row(d, 'walks.csv', ['W1', 'test', 'probe', sid, '1280x800', 'ran'])
    cases.append(('T3', d))

    # T4: finds row pointing to unknown node
    d = clone()
    append_row(d, 'finds.csv', ['NO_SUCH_NODE', 'x', 'W03', 'P1', 'quirk', '0', 'm', 'e'])
    cases.append(('T4', d))

    # T5: sibling p sum > 1.0
    d = clone()
    rows = rd('trees_nodes', d)
    for r in rows:
        if r['id'] == 'W1':
            r['p'] = '0.90'
    write_rows(d, 'trees_nodes.csv', rows)
    cases.append(('T5', d))

    # U1: drop all Form Design rows
    d = clone()
    rows = [r for r in rd('principles', d) if r['family'] != 'Form Design']
    write_rows(d, 'principles.csv', rows)
    cases.append(('U1', d))

    # U2: unknown principle id in decisions.csv
    d = clone()
    append_row(d, 'decisions.csv', ['W0', 'Studio Suite Main Workspace', 'x', 'NOPE99', 'follows', 'reason here'])
    cases.append(('U2', d))

    # U3: remove expected_winner=yes from suite-workspace
    d = clone()
    rows = rd('trees_nodes', d)
    for r in rows:
        if r['tree'] == 'suite-workspace':
            r['expected_winner'] = 'no'
    write_rows(d, 'trees_nodes.csv', rows)
    cases.append(('U3', d))

    # U4: terse bends reason
    d = clone()
    append_row(d, 'decisions.csv', ['W0', 'Studio Suite Main Workspace', 'x', 'N08', 'bends', 'looks cool'])
    cases.append(('U4', d))

    # U5: seal tampered after sealing
    d = clone()
    seal('test', 'mut-u5', root=d)
    rows = rd('trees_nodes', d)
    rows[0]['expect'] = 'tampered after sealing'
    write_rows(d, 'trees_nodes.csv', rows)
    cases.append(('U5', d))

    passed = 0
    for expected_id, td in cases:
        try:
            got = [c[0] for c in run_checks(td)]
            ok = expected_id in got
            print(f'{"PASS" if ok else "FAIL"} deliberate break {expected_id}: detected={sorted(set(got))}')
            if ok:
                passed += 1
        finally:
            shutil.rmtree(td, ignore_errors=True)
    print(f'Self-test: {passed}/{len(cases)} deliberate breaks caught')
    return 0 if passed == len(cases) else 1


def build_html(root=HERE):
    principles = rd('principles', root)
    nodes = rd('trees_nodes', root)
    decisions = rd('decisions', root)
    seals = rd('seals', root)
    finds = rd('finds', root)

    esc = html.escape
    dec_by_node = {}
    for d in decisions:
        dec_by_node.setdefault(d['node'], []).append(d)
    find_by_node = {}
    for f in finds:
        find_by_node.setdefault(f['node'], []).append(f)

    trees = {}
    for n in nodes:
        trees.setdefault(n['tree'], []).append(n)

    tree_sections = []
    for tname, tnodes in trees.items():
        cards = []
        for n in tnodes:
            decs = dec_by_node.get(n['id'], [])
            fnds = find_by_node.get(n['id'], [])
            win = ' winner' if n['expected_winner'].lower() == 'yes' else ''
            dec_html = ''.join(
                f'<li><span class="tag {esc(d["follows|bends"])}">{esc(d["follows|bends"])}</span> '
                f'<code>{esc(d["principle"])}</code> <b>{esc(d["piece"])}</b>: {esc(d["why"])}</li>'
                for d in decs
            )
            fnd_html = ''
            if fnds:
                fnd_html = '<ul class="finds">' + ''.join(
                    f'<li><span class="tag kind-{esc(f["kind"])}">{esc(f["kind"])}'
                    f'{" · LATE" if f["late"] == "1" else ""}</span> '
                    f'<code>{esc(f["principle"])}</code> {esc(f["measured"])} '
                    f'<small>({esc(f["evidence"])})</small></li>'
                    for f in fnds
                ) + '</ul>'
            cards.append(
                f'<article class="node d{esc(n["depth"])}{win}" data-kind="{esc(n["option_kind"])}">'
                f'<header><span class="nid">{esc(n["id"])}</span>'
                f'<span class="meta">{esc(n["option_kind"])} · {esc(n["dimension"])} · p={esc(n["p"])}'
                f'{" · ★ EXPECTED WINNER" if win else ""}</span></header>'
                f'<p class="ask">“{esc(n["ask"])}”</p>'
                f'<p class="prop">{esc(n["proposal"])}</p>'
                f'<p class="exp"><b>Sealed expectation:</b> {esc(n["expect"])}</p>'
                f'<ul class="decs">{dec_html}</ul>{fnd_html}</article>'
            )
        tree_sections.append(
            f'<section class="tree" id="tree-{esc(tname)}"><h2>{esc(tnodes[0]["screen"])} '
            f'<small>({esc(tname)})</small></h2>{"".join(cards)}</section>'
        )

    cat_rows = ''.join(
        f'<tr data-fam="{esc(p["family"])}"><td><code>{esc(p["id"])}</code></td>'
        f'<td>{esc(p["family"])}</td><td><b>{esc(p["principle"])}</b><br><small>{esc(p["source"])}</small></td>'
        f'<td>{esc(p["what it says"])}</td><td>{esc(p["how to check it"])}</td>'
        f'<td>{esc(p["typical bends"])}</td></tr>'
        for p in principles
    )
    seal_rows = ''.join(
        f'<li><code>{esc(s["seal_id"])}</code> ({esc(s["sealed_at"])}) · '
        f'<code>{esc(s["sha256"][:16])}…</code> · {esc(s["note"])}</li>'
        for s in seals
    )
    fams = sorted({p['family'] for p in principles})
    fam_btns = '<button class="fbtn on" data-fam="all" aria-pressed="true">All (' + str(len(principles)) + ')</button>' + ''.join(
        f'<button class="fbtn" data-fam="{esc(fm)}" aria-pressed="false">{esc(fm)}</button>' for fm in fams
    )

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DERPYBase · P51 Usability Groundwork &amp; Exploratory Trees</title>
<style>
:root{{--bg:#fafaf8;--card:#ffffff;--ink:#14171f;--sub:#464e5e;--line:#d5dae3;--acc:#1756b8;--ok:#0a6b3e;--bend:#9a4400;--bad:#a81d17}}
@media (prefers-color-scheme:dark){{:root{{--bg:#12151c;--card:#1a1f2b;--ink:#eef1f7;--sub:#a7b1c4;--line:#2d3648;--acc:#7ab3ff;--ok:#5ad297;--bend:#f3b165;--bad:#ff8078}}}}
*{{box-sizing:border-box}}
body{{margin:0;font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--ink)}}
main{{max-width:1180px;margin:0 auto;padding:20px}}
h1{{margin:0 0 6px;font-size:24px}}
h2{{margin:28px 0 10px;border-bottom:2px solid var(--line);padding-bottom:6px}}
small{{color:var(--sub)}}
nav.jump{{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 18px}}
nav.jump a,.fbtn{{display:inline-flex;align-items:center;min-height:32px;padding:4px 12px;border:1px solid var(--line);border-radius:99px;background:var(--card);color:var(--ink);text-decoration:none;font:inherit;font-size:13px;cursor:pointer}}
.fbtn.on{{background:var(--acc);color:#fff;border-color:var(--acc)}}
:focus-visible{{outline:3px solid var(--acc);outline-offset:2px}}
.seals{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin:14px 0}}
.node{{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--line);border-radius:8px;padding:12px 14px;margin:10px 0}}
.node.d1{{margin-left:24px;border-left-color:var(--acc)}}
.node.d2{{margin-left:48px;border-left-color:var(--bend)}}
.node.winner{{border-color:var(--ok);border-left-width:6px}}
.node header{{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline;margin-bottom:6px}}
.nid{{font-weight:700;font-family:ui-monospace,monospace;font-size:14px}}
.meta{{color:var(--sub);font-size:13px}}
.ask{{font-style:italic;margin:4px 0}}
.prop,.exp{{margin:6px 0}}
.decs,.finds{{margin:8px 0 0;padding-left:20px;font-size:13.5px}}
.tag{{display:inline-block;padding:1px 7px;border-radius:99px;font-size:11.5px;font-weight:700;text-transform:uppercase}}
.tag.follows{{background:color-mix(in srgb,var(--ok) 16%,transparent);color:var(--ok)}}
.tag.bends{{background:color-mix(in srgb,var(--bend) 16%,transparent);color:var(--bend)}}
.tag.kind-confirmed,.tag.kind-held{{background:color-mix(in srgb,var(--ok) 16%,transparent);color:var(--ok)}}
.tag.kind-failure,.tag.kind-quirk{{background:color-mix(in srgb,var(--bad) 16%,transparent);color:var(--bad)}}
.controls{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}}
.controls label{{font-weight:600;font-size:13.5px}}
.controls input{{min-height:34px;padding:4px 10px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink);font:inherit}}
table{{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);font-size:13.5px}}
th,td{{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid var(--line)}}
th{{position:sticky;top:0;background:var(--card);border-bottom:2px solid var(--line)}}
@media (prefers-reduced-motion:reduce){{*{{transition:none!important;animation:none!important}}}}
</style>
</head>
<body>
<main>
<h1>P51 Usability Groundwork &amp; Exploratory Trees</h1>
<p>Drawn strictly from <code>principles.csv</code> ({len(principles)} rows), <code>trees_nodes.csv</code> ({len(nodes)} nodes across {len(trees)} Studio screens), <code>decisions.csv</code> ({len(decisions)} follows|bends rows), and <code>finds.csv</code> ({len(finds)} measured findings).</p>
<nav class="jump" aria-label="Jump to section">
  <a href="#catalogue">Principles catalogue</a>
  {''.join(f'<a href="#tree-{esc(t)}">{esc(t)}</a>' for t in trees)}
</nav>
<section class="seals" aria-label="Pre-test seals">
  <strong>Pre-test SHA-256 seals</strong>
  <ul>{seal_rows or '<li>Not yet sealed</li>'}</ul>
</section>
{''.join(tree_sections)}
<section id="catalogue">
<h2>Proven Usability Principles Catalogue ({len(principles)} rows)</h2>
<div class="controls">
  <label for="cat-q">Filter principles:</label>
  <input id="cat-q" type="search" placeholder="e.g. Fitts, contrast, label, 24x24">
  <div role="group" aria-label="Filter by family">{fam_btns}</div>
</div>
<table>
<thead><tr><th>ID</th><th>Family</th><th>Principle &amp; Source</th><th>What it says</th><th>How to check it</th><th>Typical bends</th></tr></thead>
<tbody id="cat-body">{cat_rows}</tbody>
</table>
</section>
</main>
<script>
(function(){{
  var fam='all', q=document.getElementById('cat-q'), rows=[].slice.call(document.querySelectorAll('#cat-body tr'));
  function apply(){{
    var s=(q.value||'').trim().toLowerCase();
    rows.forEach(function(tr){{
      var okFam=fam==='all'||tr.dataset.fam===fam;
      var okQ=!s||tr.textContent.toLowerCase().indexOf(s)>=0;
      tr.hidden=!(okFam&&okQ);
    }});
  }}
  q.addEventListener('input',apply);
  [].slice.call(document.querySelectorAll('.fbtn')).forEach(function(b){{
    b.addEventListener('click',function(){{
      fam=b.dataset.fam;
      [].slice.call(document.querySelectorAll('.fbtn')).forEach(function(x){{
        var on=x===b; x.classList.toggle('on',on); x.setAttribute('aria-pressed',on?'true':'false');
      }});
      apply();
    }});
  }});
}})();
</script>
</body>
</html>
"""
    out = os.path.join(root, 'usability_trees.html')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    print(f'Wrote {out}')


def main(argv):
    if len(argv) >= 2 and argv[1] == '--self-test':
        return self_test()
    if len(argv) >= 2 and argv[1] == 'seal':
        scope = argv[2] if len(argv) > 2 else 'b41-studio-trees'
        note = argv[3] if len(argv) > 3 else 'Pre-test blind seal'
        seal(scope, note)
        return 0
    if len(argv) >= 2 and argv[1] == 'build':
        build_html()
        return 0
    sev = {c['id']: c['severity'] for c in rd('checks')}
    issues = run_checks()
    errs = [x for x in issues if sev.get(x[0], 'error') == 'error']
    print(f'Checked principles={len(rd("principles"))}, nodes={len(rd("trees_nodes"))}, '
          f'decisions={len(rd("decisions"))}, walks={len(rd("walks"))}, finds={len(rd("finds"))}, '
          f'seals={len(rd("seals"))}')
    for cid, where, msg in issues:
        print(f'  [{sev.get(cid, "error")}] {cid} ({where}): {msg}')
    if not issues:
        print('ALL CHECKS CLEAN (0 errors, 0 warnings)')
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
