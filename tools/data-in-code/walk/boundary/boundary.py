"""Where Derpish ends: our repo sets the boundary, other people's repos test it.

Will (12-20 22:01Z): our whole repo, and if possible everyone else's, should be writable in Derpish except for things
that can't be, for easy-to-say reasons; that defines Derpish's boundaries. 22:02Z: code may still be kept as not-Derpish
for any reason; the Derpish option just has to exist.

So, all from rows (rows/):
  repos.csv   which repos, pinned by commit, which folders are their product source, in which domain; set dev (used to choose) or sealed (held out)
  seal.csv    the hash of the sealed rows: the script refuses to run if they change without a new seal row
  word_map.csv  missing words the Derpish thread already has under another name (not new words)
  rules.csv   the thresholds: when a domain needs a word, how many domains make a word core, what sealed may show

It walks each repo with ../walk.py (same rows as ours), then writes out/:
  repos.csv   per repo: product lines and the share in rows / needs a word / card / host / wiring / unread calls
  words.csv   per missing word: lines in our repo, which development domains need it, and its scope:
              core (ours + enough unrelated domains), pack (ours, too few domains), watch (others only)
  hosts.csv   host lines per kind across all repos, with the plain reason row and the Derpish option
The sealed repos only ever add totals to repos.csv until seal.csv names the frozen word batch that unseals them.

    python boundary.py            fetch (git, shallow, by commit) into ~/.cache/derpish/repos and walk
    python boundary.py --offline  walk only what is already fetched
"""
import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
WALK = os.path.dirname(HERE)
CACHE = os.path.expanduser(os.environ.get("DERPISH_REPOS", "~/.cache/derpish/repos"))
GROUPS = {"rows": ["rows:data", "rows:style", "rows:logic"], "needs word": ["rows:needs-word"],
          "card": ["card:proven", "card:template", "card:markup"], "host": ["host"], "wiring": ["wiring"]}


def rows(name, folder=None):
    with open(os.path.join(folder or os.path.join(HERE, "rows"), name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def seal_hash(repos):
    sealed = [r for r in repos if r["set"] == "sealed"]
    return hashlib.sha256("\n".join(r["repo"] + "@" + r["sha"] + ":" + r["paths"] for r in sealed).encode()).hexdigest()


def check_seal(repos, seals):
    """The sealed set may not drift: its rows hash to the latest seal row."""
    latest = seals[-1]
    return latest["sha256"] == seal_hash(repos), latest


def fetch(repo, sha, offline=False):
    d = os.path.join(CACHE, repo.replace("/", "_"))
    def head():
        p = subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True)
        return p.stdout.strip() if p.returncode == 0 else ""
    if os.path.isdir(d) and head() == sha:
        return d
    if offline:
        return None
    os.makedirs(d, exist_ok=True)
    for cmd in (["git", "-C", d, "init", "-q"], ["git", "-C", d, "fetch", "-q", "--depth", "1", "https://github.com/%s" % repo, sha],
                ["git", "-C", d, "checkout", "-q", "FETCH_HEAD"]):
        if subprocess.run(cmd, capture_output=True).returncode != 0:
            return None
    return d if head() == sha else None


def walk_repo(path, out, only=""):
    p = subprocess.run([sys.executable, os.path.join(WALK, "walk.py"), "--root", path, "--out", out, "--json", "--only", only],
                       capture_output=True, text=True)
    if p.returncode != 0:
        return None
    return json.loads(p.stdout)


def totals(summary, gaps):
    tot = summary["code_lines"] or 1
    b = summary["buckets"]
    row = {"lines": summary["code_lines"]}
    for g, ks in GROUPS.items():
        row[g] = round(100 * sum(b[k] for k in ks) / tot, 1)
    row["unread calls"] = round(100 * sum(v for k, v in gaps.items() if k.startswith("unmapped ")) / tot, 1)
    return row


def read_gaps(out):
    return {r["missing"]: float(r["lines_freed"]) for r in rows("gaps.csv", out)}


def ours():
    """Our repo from the committed walk (../out): lines per bucket and per missing word."""
    out = os.path.join(WALK, "out")
    lay = rows("layers.csv", out)
    buckets = Counter()
    for r in lay:
        for k in r:
            if k.startswith(("rows:", "card:")) or k in ("host", "wiring", "prose"):
                buckets[k] += int(r[k])
    lines = sum(v for k, v in buckets.items() if k != "prose")
    hosts = Counter()
    for r in rows("host.csv", out):
        hosts[r["kind"]] += int(r["lines"])
    return {"code_lines": lines, "buckets": buckets}, read_gaps(out), [{"kind": k, "lines": v} for k, v in hosts.items()]


def scope_words(our_gaps, our_lines, dev, rules):
    share = float(rules["domain_share"]["value"])
    core_n = int(rules["core_domains"]["value"])
    watch_n = int(rules["watch"]["value"])
    need = defaultdict(dict)   # word -> domain -> lines
    for name, info in dev.items():
        for w, v in info["gaps"].items():
            if not w.startswith("unmapped ") and v >= share * max(1, info["summary"]["code_lines"]):
                need[w][info["domain"]] = v
    out = []
    for w in sorted(set(our_gaps) | set(need), key=lambda x: (-our_gaps.get(x, 0), x)):
        if w.startswith("unmapped "):
            continue
        mine = our_gaps.get(w, 0)
        doms = need.get(w, {})
        ours_needs = mine >= share * our_lines
        if ours_needs and len(doms) >= core_n:
            scope = "core"
        elif ours_needs:
            scope = "pack"
        elif len(doms) >= watch_n:
            scope = "watch"
        else:
            scope = "pack (not ours)" if doms else "pack"
        out.append({"word": w, "ours_lines": round(mine), "ours_share": round(100 * mine / our_lines, 2),
                    "domains": len(doms), "domain_list": "|".join(sorted(doms, key=lambda d: -doms[d])),
                    "scope": scope})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    a = ap.parse_args()
    repos, seals = rows("repos.csv"), rows("seal.csv")
    rules = {r["rule"]: r for r in rows("rules.csv")}
    good, seal = check_seal(repos, seals)
    if not good:
        sys.exit("sealed repos changed without a new seal row (rows/seal.csv); refusing to read them")
    unsealed = bool(seal["unsealed_by"].strip())
    os.makedirs(a.out, exist_ok=True)
    work = os.path.join(a.out, ".walks")
    summary, our_gaps, our_hosts = ours()
    table = [{"set": "ours", "repo": "Free-William/Derpybase", "domain": "data curation (ours)", **totals(summary, our_gaps)}]
    dev, missing = {}, []
    host_lines = defaultdict(Counter)
    for h in our_hosts:
        host_lines[h["kind"]]["ours"] += int(h["lines"])
    for r in repos:
        path = fetch(r["repo"], r["sha"], a.offline)
        if not path:
            missing.append(r["repo"])
            continue
        o = os.path.join(work, r["repo"].replace("/", "_"))
        s = walk_repo(path, o, r["paths"])
        if not s:
            missing.append(r["repo"])
            continue
        g = read_gaps(o)
        table.append({"set": r["set"], "repo": r["repo"], "domain": r["domain"], **totals(s, g)})
        for h in rows("host-reasons.csv", o):
            host_lines[h["kind"]][r["set"]] += int(h["lines"])
        if r["set"] == "dev":
            dev[r["repo"]] = {"domain": r["domain"], "summary": s, "gaps": g}
        elif not unsealed:
            for f in os.listdir(o):   # held out: keep the totals, drop the per-word detail
                if f != "host-reasons.csv" and os.path.isfile(os.path.join(o, f)):
                    os.remove(os.path.join(o, f))
    with open(os.path.join(a.out, "repos.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["set", "repo", "domain", "lines"] + list(GROUPS) + ["unread calls"])
        w.writeheader()
        w.writerows(table)
    words = scope_words(our_gaps, summary["code_lines"], dev, rules)
    known = {r["need"]: r for r in rows("word_map.csv")}   # words the Derpish thread already has under a name
    for w_ in words:
        k = known.get(w_["word"])
        w_["exists_as"] = "%s (%s)" % (k["exists_as"], k["where"]) if k else ""
    with open(os.path.join(a.out, "words.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["word", "ours_lines", "ours_share", "domains", "domain_list", "scope", "exists_as"])
        w.writeheader()
        w.writerows(words)
    reasons = {r["kind"]: r for r in rows("host_reasons.csv", os.path.join(WALK, "rows"))}
    with open(os.path.join(a.out, "hosts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kind", "ours", "dev", "sealed", "outside", "reason", "derpish_option"])
        for k, c in sorted(host_lines.items(), key=lambda x: -sum(x[1].values())):
            r = reasons.get(k, {})
            w.writerow([k, c["ours"], c["dev"], c["sealed"], r.get("outside", ""),
                        r.get("reason", "gap: no plain reason row"), r.get("derpish_option", "")])
    print("%-26s %-24s %8s %6s %6s %6s %6s %6s %7s" % ("repo", "domain", "lines", "rows", "word", "card", "host", "wiring", "unread"))
    for t in table:
        print("%-26s %-24s %8d %5.1f%% %5.1f%% %5.1f%% %5.1f%% %5.1f%% %6.1f%%" % (
            t["repo"][:26], t["domain"][:24], t["lines"], t["rows"], t["needs word"], t["card"], t["host"], t["wiring"], t["unread calls"]))
    sc = Counter(w_["scope"] for w_ in words)
    print("\nwords:", ", ".join("%s %d" % kv for kv in sc.most_common()))
    print("core:", ", ".join(w_["word"] for w_ in words if w_["scope"] == "core"))
    if missing:
        print("not fetched or walked:", ", ".join(missing))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
