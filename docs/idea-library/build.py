#!/usr/bin/env python3
"""Build the idea library page and README from its rows, and check the rows first.

    python docs/idea-library/build.py           # check, then write index.html and README.md
    python docs/idea-library/build.py --check   # check only

The rows are the source: ideas.csv (one technique per post), pairings.csv (a chart from one
site + a technique from the other + our flex), trend.csv (cues for the layered Sankey) and
shortlist.csv (the ten to build first). Nothing here copies either site's art, data or code:
each row links the post and describes the technique in our own words.
"""
import csv, html, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITES = {"FlowingData": "https://flowingdata.com/", "Information is Beautiful": "https://informationisbeautiful.net/"}
KINDS = {"new mark", "new piece", "upgrade", "cue", "cue + new mark", "new mark + cue", "mode"}
EFFORT = {"S", "M", "L"}
READ = {"read", "feed"}


def rows(name):
    with open(os.path.join(HERE, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check(ideas, pairs, trend, short):
    errs = []
    ids = set()
    for r in ideas:
        i = r["id"]
        if i in ids:
            errs.append(f"{i}: duplicate id")
        ids.add(i)
        if r["site"] not in SITES:
            errs.append(f"{i}: unknown site {r['site']!r}")
        elif not r["url"].startswith(SITES[r["site"]]):
            errs.append(f"{i}: url is not on {r['site']}")
        if (r["site"] == "FlowingData") != i.startswith("FD-"):
            errs.append(f"{i}: id prefix does not match site")
        if r["kind"] not in KINDS:
            errs.append(f"{i}: unknown kind {r['kind']!r}")
        if r["effort"] not in EFFORT:
            errs.append(f"{i}: effort must be S, M or L")
        if r["read"] not in READ:
            errs.append(f"{i}: read must be read or feed")
        if r["trend"] not in ("yes", "no"):
            errs.append(f"{i}: trend must be yes or no")
        if not (r["date"][:2] == "20" and len(r["date"]) == 10 and r["date"] >= "2023-10-01"):
            errs.append(f"{i}: date outside the window")
        for k in ("title", "technique", "studio"):
            if not r[k].strip():
                errs.append(f"{i}: empty {k}")
    site = {r["id"]: r["site"] for r in ideas}
    pids = set()
    for p in pairs:
        pids.add(p["id"])
        for k in ("chart", "technique"):
            if p[k] not in site:
                errs.append(f"{p['id']}: {k} {p[k]} is not an idea")
        if p["chart"] in site and p["technique"] in site and site[p["chart"]] == site[p["technique"]]:
            errs.append(f"{p['id']}: a pairing takes one idea from each site")
        if p["effort"] not in EFFORT:
            errs.append(f"{p['id']}: bad effort")
        if not p["flex"].strip():
            errs.append(f"{p['id']}: a pairing names its flex")
    tids = set()
    for t in trend:
        tids.add(t["id"])
        for ref in t["from"].split(","):
            if ref not in ids and ref not in pids:
                errs.append(f"{t['id']}: from {ref} is not an idea or pairing")
    ranks = [s["rank"] for s in short]
    if ranks != [str(n) for n in range(1, len(short) + 1)] or len(short) != 10:
        errs.append("shortlist: ranks must run 1 to 10")
    for s in short:
        if s["ref"] not in ids | pids | tids:
            errs.append(f"shortlist {s['rank']}: {s['ref']} is not in the library")
    return errs


def readme(ideas, pairs, trend, short):
    by = {r["id"]: r for r in ideas}
    pby = {p["id"]: p for p in pairs}
    tby = {t["id"]: t for t in trend}
    fd = sum(r["site"] == "FlowingData" for r in ideas)
    iib = len(ideas) - fd
    out = [
        "# Idea library: techniques from FlowingData and Information is Beautiful",
        "",
        f"{len(ideas)} techniques ({fd} from [FlowingData](https://flowingdata.com/) by Nathan Yau, {iib} from "
        f"[Information is Beautiful](https://informationisbeautiful.net/) by David McCandless and team), "
        f"{len(pairs)} pairings that combine a chart from one site with a technique from the other and one of our flexes, "
        f"and {len(trend)} cues for the layered Sankey's trend. Each row links the post it came from. We learn the technique "
        "and credit the author; we copy no art, data or code. This is a backlog of ideas, not built features.",
        "",
        "The rows are the source: [`ideas.csv`](ideas.csv), [`pairings.csv`](pairings.csv), [`trend.csv`](trend.csv) and "
        "[`shortlist.csv`](shortlist.csv). `python docs/idea-library/build.py` checks them (every link is on its site, every "
        "pairing takes one idea from each site and names a flex, every reference resolves) and writes this page and "
        "[`index.html`](index.html).",
        "",
        "**How far each row was read.** `read`: the post's own text was read on 2026-12-05 and the technique is described "
        "from it. Where the post describes its chart only in passing, the row says *inferred*. `feed`: only the site's feed "
        "excerpt could be read (the page refused the fetch), so the technique is a first guess to confirm before building. "
        "Some Information is Beautiful pieces render in the browser only; where a row gives a form from memory of the piece, "
        "it says so.",
        "",
        "## The ten to build first",
        "",
        "| # | Idea | Why |",
        "|---|---|---|",
    ]
    for s in short:
        out.append(f"| {s['rank']} | **{s['name']}** (`{s['ref']}`) | {s['why']} |")
    out += ["", "## For the layered Sankey's trend", "",
            "Will asked for the time-layered Sankey to show a proper trend. These cues come from the library; each says what it adds to the US energy board.", "",
            "| Cue | From | What it does | Effort |", "|---|---|---|---|"]
    for t in trend:
        out.append(f"| **{t['cue']}** | {', '.join(t['from'].split(','))} | {t['what it does for the layered Sankey']} | {t['effort']} |")
    out += ["", "## Pairings: a chart from one site, a technique from the other, and our flex", "",
            "| Pairing | Chart | Technique | Our flex | What it becomes | Effort |", "|---|---|---|---|---|---|"]
    for p in pairs:
        c, t = by[p["chart"]], by[p["technique"]]
        out.append(f"| **{p['title']}** | [{c['title']}]({c['url']}) | [{t['title']}]({t['url']}) | {p['flex']} | {p['what']} | {p['effort']} |")
    out += ["", "## Every technique", "", "| Id | Post | Technique | In Studio | Kind | Effort | Our flex | Trend | Read |",
            "|---|---|---|---|---|---|---|---|---|"]
    for r in ideas:
        out.append(f"| {r['id']} | [{r['title']}]({r['url']}) ({r['date'][:7]}) | {r['technique']} | {r['studio']} | {r['kind']} | {r['effort']} | {r['flex']} | {r['trend']} | {r['read']} |")
    out += ["", "Effort: S is about half a day for one agent, M about a day, L several days.", "",
            "## Work items", "",
            "Each shortlisted idea is posted as a claimable work item for the weekend: build the example as a flex, and make Studio's UX build it well (pieces, refusals with fixes, a prompt route), with the gamer check and reduced motion. Credit the post the idea came from on the built piece.", ""]
    return "\n".join(out)


def page(ideas, pairs, trend, short):
    data = json.dumps({"ideas": ideas, "pairs": pairs, "trend": trend, "short": short}, ensure_ascii=False)
    data = data.replace("</", "<\\/")
    with open(os.path.join(HERE, "page.html"), encoding="utf-8") as f:
        tpl = f.read()
    fd = sum(r["site"] == "FlowingData" for r in ideas)
    return (tpl.replace("__DATA__", data)
               .replace("__N__", str(len(ideas))).replace("__FD__", str(fd)).replace("__IIB__", str(len(ideas) - fd))
               .replace("__P__", str(len(pairs))).replace("__T__", str(len(trend))))


def main():
    ideas, pairs, trend, short = rows("ideas.csv"), rows("pairings.csv"), rows("trend.csv"), rows("shortlist.csv")
    errs = check(ideas, pairs, trend, short)
    for e in errs:
        print("FAIL", e)
    if errs:
        sys.exit(1)
    print(f"ok: {len(ideas)} ideas, {len(pairs)} pairings, {len(trend)} trend cues, shortlist of {len(short)}")
    if "--check" in sys.argv:
        return
    with open(os.path.join(HERE, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme(ideas, pairs, trend, short) + "\n")
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(page(ideas, pairs, trend, short))
    print("wrote README.md and index.html")


if __name__ == "__main__":
    main()
