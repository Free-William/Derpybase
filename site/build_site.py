#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build the DERPYBase Studio launch site into _site/ (served by GitHub Pages).

Nothing on the landing page is typed twice:
  - the Tableau / Power BI / DERPYBase table is read from DViz.NATIVE in semantic-layer/ux/viz/viz.js,
    the same list Studio's view picker reads;
  - the evidence figures come from site/evidence.json, which `python3 site/evidence.py` writes by running
    the suites and recording what they printed, with the commit they ran on.
    The build refuses figures measured on an older tree: anything under semantic-layer/ or kernel/ that changed
    since that commit makes them stale, except the paths in site/evidence_scope.csv, which nothing under test
    loads (site/test_evidence_scope.py checks that).
The Studio pages themselves are copied as committed (they are rebuilt from the store by their bridges).

Run from the repository root:   python3 site/build_site.py [out_dir]     (needs node on PATH)
"""
import csv
import html
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UX = os.path.join(ROOT, "semantic-layer", "ux")
PAGES = ["studio.html", "pipeline.html", "explain.html", "architecture.html", "tall_table.html"]
GROOVY = "groovy.html"
IMAGES = ["card-snap.png", "card-states.png", "card-export.png", "tall-table-tower.gif"]
GROUPS = [("view", "Views"), ("calc", "Calculations"), ("feature", "Features")]
LEVEL_WORD = {"native": "built in", "extension": "add-on or extra file", "drawn": "drawn by us"}


def native():
    js = ("const D=require(process.argv[1]);"
          "const lab={};try{for(const m of D.options({dims:[],fields:{},cells:[]},{}))lab[m.id]=m.label}catch(e){}"
          "console.log(JSON.stringify({N:D.NATIVE,labels:lab}))")
    out = subprocess.run(["node", "-e", js, os.path.join(UX, "viz", "viz.js")], check=True, capture_output=True, text=True)
    return json.loads(out.stdout)


LABELS = {"table": "Table", "line": "Line", "area": "Area", "bar": "Bars", "combo": "Combo (two axes)", "point": "Scatter and bubble",
          "heat": "Heatmap", "kpi": "KPI cards", "box": "Box and strip", "hist": "Histogram", "treemap": "Treemap",
          "waterfall": "Waterfall", "pie": "Donut", "tree": "Tree blocks", "sankey": "Sankey", "graph": "Network",
          "belief": "Belief over time", "crosstab": "Crosstab (matrix)", "map": "ZIP3 filled map",
          "pct_total": "Percent of total", "running": "Running total", "pop": "Change vs previous",
          "pop_pct": "% change vs previous", "sply": "Same period last year", "ytd": "Year to date",
          "rolling3": "Rolling 3 periods", "rolling12": "Rolling 12 periods", "rank": "Rank",
          "ref_avg": "Average line", "ref_median": "Median line", "ref_target": "Target line",
          "ref_iqr": "Middle-half band", "ghost": "Ghost at a prior cutoff", "nest": "Nested axis",
          "facet": "Small multiples", "top_n": "Top N with Other", "labels": "Data labels",
          "replay": "Replay the build", "states": "Result states on every mark",
          "slicer": "Slicers", "slicer_range": "Range slicer on a date", "cross_filter": "Click a chart to cross-filter", "cross_highlight": "Cross-highlight", "slicer_reach": "Says when a slicer can't reach a tile, and why", "param": "Parameters",
          "hier_drill": "Drill down a hierarchy", "hier_reach": "Hierarchy levels that reach other facts",
          "suppress": "Small-cell suppression"}


def level_cell(level, note):
    word = LEVEL_WORD.get(level, level)
    title = f' title="{html.escape(note)}"' if note else ""
    return f'<td class="lv lv-{html.escape(level)}"{title}>{html.escape(word)}</td>'


def native_table(data):
    N, labs = data["N"], dict(LABELS, **{k: v for k, v in data.get("labels", {}).items() if k not in LABELS})
    rows = ['<table><thead><tr><th scope="col">What Studio draws</th><th scope="col">Tableau</th><th scope="col">Power BI</th>'
            '</tr></thead><tbody>']
    for g, gname in GROUPS:
        entries = N.get(g, {})
        if not entries:
            continue
        rows.append(f'<tr class="grp"><td colspan="3">{gname} ({len(entries)})</td></tr>')
        for k, e in entries.items():
            note = e.get("note") or {}
            same = ' class="same"' if e.get("tableau") == e.get("powerbi") == "native" else ""
            rows.append(f'<tr{same}><td>{html.escape(e.get("label") or labs.get(k, k))}</td>{level_cell(e.get("tableau"), note.get("tableau", ""))}'
                        f'{level_cell(e.get("powerbi"), note.get("powerbi", ""))}</tr>')
    rows.append("</tbody></table>")
    total = sum(len(N.get(g, {})) for g, _ in GROUPS)
    same = sum(1 for g, _ in GROUPS for e in N.get(g, {}).values() if e.get("tableau") == e.get("powerbi") == "native")
    rows.insert(0, f'<p class="cap" style="margin:10px 12px">Showing the {total - same} where Tableau or Power BI needs help; {same} more are built into both.</p>')
    return "\n".join(rows), total


def evidence_html(ev):
    figs = "".join(f'<div><b>{html.escape(str(f["value"]))}</b><span>{html.escape(f["label"])}</span></div>' for f in ev["figures"])
    when = html.escape(f'Measured by running the suites at commit {ev["commit"][:7]} on {ev["date"]}.')
    return f'<div class="figs">{figs}</div><p class="cap" style="margin:-14px 0 22px">{when} <a href="https://github.com/Free-William/Derpybase/tree/master/site/evidence">Every suite, its command and its full output</a>.</p>'


def hero_html():
    if os.path.exists(os.path.join(ROOT, "docs", "images", "studio-hero.mp4")):
        return ('<video src="images/studio-hero.mp4" poster="images/studio-hero.png" autoplay muted loop playsinline '
                'aria-label="A walk through DERPYBase Studio"></video>'
                '<img class="still" src="images/studio-hero.png" alt="DERPYBase Studio">')
    return '<img src="images/semantic-motion-ai-builds.gif" alt="An AI pointer builds a dashboard tile in Studio from a typed request.">'


def scope():
    """Paths under semantic-layer/ and kernel/ that no suite and no page builder loads (site/evidence_scope.csv).
    A change to one of them cannot change a suite's result, so it does not make the figures stale.
    site/test_evidence_scope.py fails if anything under test starts loading one."""
    with open(os.path.join(ROOT, "site", "evidence_scope.csv"), encoding="utf-8", newline="") as f:
        return [r["path"] for r in csv.DictReader(f)]


def stale(ev):
    """The figures describe the page only if nothing they tested changed since the commit they ran on."""
    spec = ["semantic-layer", "kernel"] + [":(exclude,glob)" + p for p in scope()]
    p = subprocess.run(["git", "diff", "--quiet", ev["commit"], "HEAD", "--"] + spec, cwd=ROOT)
    return p.returncode != 0


def main(out):
    src = open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read()
    ev = json.load(open(os.path.join(ROOT, "site", "evidence.json"), encoding="utf-8"))
    if stale(ev) and "--allow-stale" not in sys.argv:
        sys.exit(f"site/evidence.json was measured at {ev['commit'][:7]}, and semantic-layer/ or kernel/ changed since "
                 "outside site/evidence_scope.csv (or that commit isn't in this checkout): re-run python3 site/evidence.py")
    page = (src.replace("<!--NATIVE-->", (nt := native_table(native()))[0]).replace('>Show all</button>', f' data-all="Show all {nt[1]}">Show all {nt[1]}</button>').replace("<!--EVIDENCE-->", evidence_html(ev)).replace("<!--HERO-->", hero_html()))
    for marker in ("<!--NATIVE-->", "<!--EVIDENCE-->", "<!--HERO-->"):
        assert marker not in page, marker
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "images"))
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page)
    for p in PAGES:
        shutil.copy(os.path.join(UX, p), os.path.join(out, p))
    # Groovy inside Studio: the same Studio page with the Groovy workspace added, built here so it is never stale.
    # It sits beside studio.html, so Studio's own relative links keep working. groovy.html?groovy opens on the workspace.
    subprocess.run([sys.executable, os.path.join(ROOT, "modules", "groovy", "loft", "build.py"), "--studio"], cwd=ROOT, check=True,
                   env=dict(os.environ, LOFT_STUDIO_OUT=os.path.join(os.path.abspath(out), GROOVY)), stdout=subprocess.DEVNULL)
    assert os.path.getsize(os.path.join(out, GROOVY)) > 1_000_000, "groovy.html was not built"
    # The recordings Groovy's "hear it, then rebuild it by ear" shelf plays: short excerpts, each under its artist's
    # licence (modules/groovy/loft/songs/credits.csv), copied beside groovy.html at the path the credits rows give.
    audio = os.path.join(ROOT, "modules", "groovy", "loft", "songs", "audio")
    if os.path.isdir(audio):
        shutil.copytree(audio, os.path.join(out, "songs", "audio"), dirs_exist_ok=True)
        print("songs/audio: %d recordings beside %s" % (len(os.listdir(audio)), GROOVY))
    # Pieces for Groovy's "From the library" picker: the Bach chorales of the music21 corpus, fetched now from the
    # archive the dataset library points at (sha256 pinned on its row) and written beside groovy.html. Nothing from the
    # corpus is in the repository. If the fetch fails the site deploys without the folder and Groovy hides the button.
    try:
        subprocess.run([sys.executable, os.path.join(ROOT, "modules", "library", "music.py"), "extract",
                        os.path.join(os.path.abspath(out), "pieces"), "m21-bach"], cwd=ROOT, check=True, timeout=300, stdout=subprocess.DEVNULL)
        n = len(os.listdir(os.path.join(out, "pieces", "m21-bach")))
        print("pieces: %d Bach chorales beside %s" % (n, GROOVY))
    except Exception as e:  # network, a changed archive, a missing library: the site still deploys
        shutil.rmtree(os.path.join(out, "pieces"), ignore_errors=True)
        print("pieces: not fetched (%s); deploying without them, Groovy hides the library button" % type(e).__name__)
    imgs = set(IMAGES) | {"semantic-motion-ai-builds.gif"}
    for extra in ("studio-hero.mp4", "studio-hero.png", "og-card.png"):
        if os.path.exists(os.path.join(ROOT, "docs", "images", extra)):
            imgs.add(extra)
    for i in sorted(imgs):
        shutil.copy(os.path.join(ROOT, "docs", "images", i), os.path.join(out, "images", i))
    # The approach map, inlined so its boxes are real links (a README shows it as an image, where links can't fire).
    # pages/build.py draws it from pages/diagrams/rows; every box links to its part on GitHub.
    svg = open(os.path.join(ROOT, "pages", "diagrams", "map.svg"), encoding="utf-8").read()
    open(os.path.join(out, "map.html"), "w", encoding="utf-8").write(
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>DERPYBase: how the parts tie together</title><style>body{margin:0;padding:24px;background:#fff;font-family:system-ui,sans-serif}'
        '@media (prefers-color-scheme: dark){body{background:#141414;color:#efefef}} svg{max-width:100%;height:auto} a:focus-visible rect{outline:2px solid #257de0}'
        'a{cursor:pointer} a:hover rect{filter:brightness(1.08)} p{max-width:760px} a.back{color:inherit}</style></head><body>'
        + svg + '<p>Each box opens its part on GitHub. Drawn from <a class="back" href="https://github.com/Free-William/Derpybase/tree/master/pages/diagrams/rows">'
        'pages/diagrams/rows</a>. <a class="back" href="./">Back to Studio</a>.</p></body></html>\n')
    open(os.path.join(out, ".nojekyll"), "w").close()
    print(f"wrote {out}: index.html, {len(PAGES)} pages, {GROOVY}, {len(imgs)} images")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0] if args else os.path.join(ROOT, "_site"))
