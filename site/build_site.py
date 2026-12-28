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

The other apps (site/apps.csv) are built where a row says how (clang + wasm-ld, DuckDB, numpy) and staged in _apps/.

Run from the repository root:   python3 site/build_site.py [out_dir]     (needs node on PATH)
                                python3 site/build_site.py --apps-only [--no-build]   (stage _apps/ only, for the Space)
Pages passes --allow-stale to publish a status message without figures when verification fails, and prints a
GitHub warning annotation saying so, so the stale page is visible in the run as well as on the site.
"""
import csv
import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import evidence

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UX = os.path.join(ROOT, "semantic-layer", "ux")
PAGES = ["studio.html", "pipeline.html", "explain.html", "architecture.html", "tall_table.html"]
GROOVY = "groovy.html"
# Apps that are folders of files rather than one page (site/apps.csv). Rows with a `build` are made first (into their
# `dir`, usually _build/<key>/); then every folder is staged into _apps/<as or folder name>/, minus tests, recorders,
# build scripts and the row's own `leave` patterns. The site and the Hugging Face Space both ship _apps/ as staged, so
# relative links between apps (../feel/, ../voice/) keep working in both. A build that fails drops only its own row.
APPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "apps.csv")
STAGE = os.path.join(ROOT, "_apps")
SKIP = ("test_*", "record_*", "smoke_*", "*.py", "*.sh", "__pycache__", "proposals", "clips", "mutants.csv", "mutate.csv",
        "*.mp4", "*.gif", ".cache", "out", "runs")


def apps():
    with open(APPS, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def folder(a):
    """The name an app's folder is served under: its `as`, else the folder's own name."""
    return a.get("as") or os.path.basename(a["dir"])


def run_build(a):
    """Run a row's build commands (separated by ';') from the repository root. True when every one succeeded."""
    os.makedirs(os.path.join(ROOT, a["dir"]), exist_ok=True)
    for cmd in filter(None, (c.strip() for c in a["build"].split(";"))):
        argv = cmd.split()
        if argv[0] in ("python", "python3"):
            argv[0] = sys.executable
        try:
            subprocess.run(argv, cwd=ROOT, check=True, stdout=subprocess.DEVNULL, timeout=600)
        except (subprocess.SubprocessError, OSError) as e:
            print("app %s: build failed at `%s` (%s); the site deploys without it" % (a["key"], cmd, type(e).__name__))
            return False
    return True


def stage_apps(build=True):
    """Build and stage every app folder into _apps/. Returns the rows that are there (code rows always are)."""
    shutil.rmtree(STAGE, ignore_errors=True)
    os.makedirs(STAGE)
    ok = []
    for a in apps():
        if a["dir"]:
            if a["build"] and build and not run_build(a):
                continue
            src = os.path.join(ROOT, a["dir"])
            if not os.path.isdir(src):
                print("app %s: %s is missing; skipped" % (a["key"], a["dir"]))
                continue
            leave = [p for p in a.get("leave", "").split("|") if p]
            shutil.copytree(src, os.path.join(STAGE, folder(a)), ignore=shutil.ignore_patterns(*SKIP, *leave))
        if a["link"] and not a["link"].startswith("https://"):
            if not os.path.exists(os.path.join(STAGE, a["link"].split("?")[0].split("#")[0])):
                print("app %s: page %s missing after staging; skipped" % (a["key"], a["link"]))
                if a["dir"]:
                    shutil.rmtree(os.path.join(STAGE, folder(a)), ignore_errors=True)
                continue
        ok.append(a)
    return ok


def apps_html(rows):
    """The hero line (a jump to the list) and the list itself: apps running on this site, then new parts in the code."""
    live = [a for a in rows if a["title"] and a["kind"] == "app"]
    code = [a for a in rows if a["title"] and a["kind"] == "code"]
    line = '<p class="codelink">Also running here: <a href="#more">%s</a></p>' % (
        "%d more apps and demos" % len(live) if len(live) != 1 else "one more app")

    def card(a, ext):
        return ('<a class="app" href="%s"%s><b>%s</b><span>%s</span></a>'
                % (html.escape(a["link"]), ' rel="noopener"' if ext else "", html.escape(a["title"]), html.escape(a["what"])))
    more = ('<div class="apps">%s</div>' % "".join(card(a, False) for a in live))
    if code:
        more += ('<h3 style="margin-top:28px">In the code</h3><div class="apps code">%s</div>'
                 % "".join(card(a, True) for a in code))
    return line, more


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


PYTHON = re.compile(r"python(\d+(\.\d+)?)?(\.exe)?|py(\.exe)?", re.I)


def same_program(recorded, expected):
    """The program a log names is the one the suite runs. The suites' Python is whatever ran evidence.py, so any
    Python name stands for any other (python3, python3.12, python.exe); other programs must match exactly
    (audit3 AG-P0-12c: a Windows or python3.12 run failed to verify on a python3 build)."""
    a, b = os.path.basename(recorded.replace("\\", "/")), os.path.basename(expected.replace("\\", "/"))
    return a == b or (expected == sys.executable and bool(PYTHON.fullmatch(a)) and bool(PYTHON.fullmatch(b)))


def verified_figures(ev):
    """Recount only known suites and logs. Never render arbitrary receipt text."""
    totals = {kind: [0, 0] for kind in ("checks", "mutations", "tests")}
    if len(ev["runs"]) != len(evidence.SUITES):
        return False
    for (kind, cwd, cmd), run in zip(evidence.SUITES, ev["runs"]):
        rel = os.path.relpath(cwd, evidence.ROOT).replace(os.sep, "/")
        name = re.sub(r"[^a-z0-9]+", "-", (rel + "-" + cmd[-1]).lower()).strip("-") + ".log"
        if (run["kind"] != kind or run["cwd"] != rel or run["exit"] != 0
                or run["log"] != "site/evidence/" + name
                or run["cmd"].partition(" ")[2] != " ".join(cmd[1:]) or not same_program(run["cmd"].partition(" ")[0], cmd[0])):
            return False
        log = (Path(ROOT) / "site" / "evidence" / name).read_text(encoding="utf-8")
        command, status, output = log.split("\n", 2)
        prefix = f"$ (cd {rel} && "
        if status != "# exit 0" or not command.startswith(prefix):
            return False
        executable, _, args = command[len(prefix):].partition(" ")
        if not same_program(executable, cmd[0]) or args != " ".join(cmd[1:]) + ")":
            return False
        n = run["passed"]
        if type(n) is not int or n <= 0 or n != run["of"] or evidence.count(kind, output) != (n, n):
            return False
        totals[kind][0] += n
        totals[kind][1] += n
    return ev["figures"] == evidence.figures(totals)


def evidence_html(ev):
    figs = "".join(f'<div><b>{html.escape(str(f["value"]))}</b><span>{html.escape(f["label"])}</span></div>' for f in ev["figures"])
    when = html.escape(f'Current evidence. Measured by running the suites at commit {ev["commit"][:7]} on {ev["date"]}.')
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


def evidence_diff(sha):
    spec = ["semantic-layer", "kernel"] + [":(exclude,glob)" + p for p in scope()]
    return subprocess.run(["git", "diff", "--quiet", sha, "HEAD", "--"] + spec, cwd=ROOT).returncode


def stale(ev):
    return evidence_diff(ev["commit"]) != 0


def flag(text):
    """--allow-stale ships the page with a stale or unavailable notice instead of figures; say so in the build log
    too, as a GitHub warning annotation, so a green deploy never hides it (audit3 AG-P0-12c)."""
    print("::warning title=Site evidence::%s" % text)
    return text


def evidence_panel(allow_stale=False):
    unavailable = '<p class="cap">Evidence unavailable. Verified test results could not be loaded.</p>'
    try:
        ev = json.loads((Path(ROOT) / "site" / "evidence.json").read_text(encoding="utf-8"))
        sha = ev["commit"]
        date = datetime.date.fromisoformat(ev["date"]).isoformat()
        if not re.fullmatch("[0-9a-f]{40}", sha) or date != ev["date"] or not verified_figures(ev):
            raise ValueError("invalid receipt")
        # Evidence may come from a side branch before a squash merge. Compare trees below.
        if subprocess.check_output(["git", "cat-file", "-t", sha], cwd=ROOT, stderr=subprocess.DEVNULL).strip() != b"commit":
            raise ValueError("unknown source commit")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError):
        if not allow_stale:
            raise SystemExit("Evidence unavailable. Re-run python3 site/evidence.py")
        flag("Evidence unavailable: site/evidence.json could not be verified; the page shows no figures. Re-run python3 site/evidence.py")
        return unavailable
    result = evidence_diff(sha)
    if result == 0:
        return evidence_html(ev)
    if not allow_stale:
        raise SystemExit("Evidence stale or unverifiable. Re-run python3 site/evidence.py")
    if result != 1:
        flag("Evidence unavailable: could not compare the evidence commit with HEAD; the page shows no figures")
        return unavailable
    flag(f"Evidence stale: semantic-layer/ or kernel/ changed after the run at {sha[:7]} on {date}; the page shows "
         "a stale notice instead of figures. Re-run python3 site/evidence.py")
    return (f'<p class="cap">Evidence stale. The code changed after the last run on {date} '
            f'at <a href="https://github.com/Free-William/Derpybase/commit/{sha}">{sha[:7]}</a>. '
            'Updated results are pending.</p>')


def main(out):
    src = open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8").read()
    panel = evidence_panel("--allow-stale" in sys.argv)
    rows = stage_apps()
    line, more = apps_html(rows)
    page = (src.replace("<!--NATIVE-->", (nt := native_table(native()))[0]).replace('>Show all</button>', f' data-all="Show all {nt[1]}">Show all {nt[1]}</button>').replace("<!--EVIDENCE-->", panel).replace("<!--HERO-->", hero_html()).replace("<!--APPS-->", line).replace("<!--MORE-->", more))
    for marker in ("<!--NATIVE-->", "<!--EVIDENCE-->", "<!--HERO-->", "<!--APPS-->", "<!--MORE-->"):
        assert marker not in page, marker
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "images"))
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page)
    for p in PAGES:
        shutil.copy(os.path.join(UX, p), os.path.join(out, p))
    for name in os.listdir(STAGE):
        shutil.copytree(os.path.join(STAGE, name), os.path.join(out, name))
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
        flag("pieces: not fetched (%s: %s); deploying without them, Groovy hides the library button" % (type(e).__name__, e))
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
    if "--apps-only" in sys.argv:   # the Space deploy: build and stage _apps/ only (the Dockerfile copies it)
        # --no-build stages only the rows that need no build (the sandbox check of what the Space upload holds)
        print("staged in _apps/:", ", ".join(a["key"] for a in stage_apps(build="--no-build" not in sys.argv) if a["dir"]))
        sys.exit(0)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0] if args else os.path.join(ROOT, "_site"))
