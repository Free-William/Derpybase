# SPDX-License-Identifier: Apache-2.0
"""Doc truth: keep the stable docs in step with the decisions that replaced older approaches.

Everything this checks is rows in tools/doc-truth/rows:
  truths.csv    the current truth for each topic, what it replaced, when and who decided it
  scope.csv     which docs are checked; frozen.csv which records are left exactly as written
  patterns.csv  wording that states a replaced approach (enforced fails the run; watch only reports)
  ties.csv      claims tied to the rows that hold the truth, so a doc and its rows can't drift apart
  headlines.csv underclaim headlines: a floor the measured receipt beats (P73); headline-rules.csv the gap bounds
  register.csv  every stale claim found, by whom, and what became of it
  pr-links.csv  pull request links that are allowed (by number)

  python tools/doc-truth/truth.py            # check; exit 1 on any enforced hit, broken tie or bad register row
  python tools/doc-truth/truth.py --watch    # also list the watch hits
  python tools/doc-truth/truth.py --sync    # rewrite quoted numbers (rows/quotes.csv) to their rows
  python tools/doc-truth/truth.py --unlink FILE...   # turn old pull request links into plain "PR N" text

Standard library only.
"""
import csv
import fnmatch
import os
import posixpath
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ROWS = os.path.join(HERE, "rows")


def rows(name, root=ROWS):
    with open(os.path.join(root, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _glob(pattern):
    """fnmatch with ** spanning folders and a leading **/ matching the top level too."""
    rx = re.escape(pattern).replace(r"\*\*/", "(?:.*/)?").replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
    return re.compile(rx + r"\Z")


def tracked(root=ROOT):
    out = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout
    return out.splitlines()


def in_scope(files, scope, frozen):
    keep = [_glob(r["glob"]) for r in scope]
    skip = [_glob(r["glob"]) for r in frozen]
    return sorted(f for f in files if any(k.match(f) for k in keep) and not any(s.match(f) for s in skip))


def pattern_hits(paths, patterns, allowed_prs, root=ROOT):
    """Yield (pattern row, path, line number, matched text) for every hit."""
    compiled = [(p, re.compile(p["pattern"])) for p in patterns]
    for path in paths:
        try:
            with open(os.path.join(root, path), encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for n, line in enumerate(lines, 1):
            for p, rx in compiled:
                for m in rx.finditer(line):
                    if p["truth"] == "DT14" and m.group(1) in allowed_prs:
                        continue
                    yield p, path, n, m.group(0)


def _match(row, cond):
    if not cond:
        return True
    col, val = cond.split("=", 1)
    return row.get(col.strip(), "") == val


EXPECT = re.compile(r"^([^=~!]+?)(!~|~|=)(.*)$")


def tie_problems(ties, root=ROOT):
    """Each tie names a rows file, an optional row selector (col=value) and an expectation:
    col=value, col~text (contains) or col!~text (doesn't contain). Every selected row must meet it."""
    out = []
    for t in ties:
        path = os.path.join(root, t["rows"])
        if not os.path.exists(path):
            out.append((t["id"], "%s is missing" % t["rows"]))
            continue
        with open(path, newline="", encoding="utf-8") as f:
            data = list(csv.DictReader(f))
        picked = [r for r in data if _match(r, t["where"])]
        exp = t["expect"]
        parsed = EXPECT.match(exp)
        if not parsed:
            out.append((t["id"], "expectation %r is not col=value, col~text or col!~text" % exp))
            continue
        col, op, text = parsed.groups()
        if op == "!~":
            good = lambda r: text not in r.get(col, "")  # noqa: E731
        elif op == "~":
            good = lambda r: text in r.get(col, "")  # noqa: E731
        else:
            good = lambda r: r.get(col, "") == text  # noqa: E731
        if not picked:
            out.append((t["id"], "no row in %s where %s" % (t["rows"], t["where"] or "(any)")))
        elif (t["where"] or op == "!~") and not all(good(r) for r in picked):
            out.append((t["id"], "%s: %s is not %s" % (t["rows"], t["where"], exp)))
        elif not t["where"] and not any(good(r) for r in picked):
            out.append((t["id"], "%s: no row has %s" % (t["rows"], exp)))
    return out


STATUSES = {"fixed", "rows-fixed", "frozen", "kept", "routed", "open"}


def register_problems(register, truths, root=ROOT):
    ids = {t["id"] for t in truths}
    out, seen = [], set()
    for r in register:
        if r["id"] in seen:
            out.append((r["id"], "duplicate id"))
        seen.add(r["id"])
        if r["truth"] not in ids:
            out.append((r["id"], "unknown truth %s" % r["truth"]))
        if r["status"] not in STATUSES:
            out.append((r["id"], "status must be one of %s" % ", ".join(sorted(STATUSES))))
        if not r["found_by"]:
            out.append((r["id"], "every find names who found it"))
        if r["status"] in ("routed", "open", "kept", "frozen") and not r["note"]:
            out.append((r["id"], "a %s row says why or where it went" % r["status"]))
        if not os.path.exists(os.path.join(root, r["file"])) and r["status"] != "fixed":
            out.append((r["id"], "%s doesn't exist" % r["file"]))
    return out


def pattern_problems(patterns, truths):
    ids = {t["id"] for t in truths}
    out = []
    for p in patterns:
        if p["truth"] not in ids:
            out.append((p["id"], "unknown truth %s" % p["truth"]))
        if p["status"] not in ("enforced", "watch"):
            out.append((p["id"], "status must be enforced or watch"))
        try:
            re.compile(p["pattern"])
        except re.error as e:
            out.append((p["id"], "pattern doesn't compile: %s" % e))
    return out


def truth_problems(truths):
    out = []
    for t in truths:
        for col in ("id", "topic", "truth", "decided", "source"):
            if not t[col].strip():
                out.append((t["id"] or "?", "truth row needs %s" % col))
    return out


PR_LINK = re.compile(r"\[([^\]]*)\]\(https://github\.com/Free-William/Derpybase/pull/([0-9]+)\)", re.I)
PR_BARE = re.compile(r"https://github\.com/Free-William/Derpybase/pull/([0-9]+)", re.I)


def unlink(text, allowed=()):
    """Old pull request links become plain text: [Binary](.../pull/511) -> Binary (PR 511); a link whose text
    already names the PR keeps just its text; a bare URL becomes PR N."""
    def link(m):
        label, n = m.group(1), m.group(2)
        if n in allowed:
            return m.group(0)
        if re.search(r"\b%s\b" % n, label):
            return label
        return "%s (PR %s)" % (label, n)
    text = PR_LINK.sub(link, text)
    return PR_BARE.sub(lambda m: m.group(0) if m.group(1) in allowed else "PR %s" % m.group(1), text)


LINK = re.compile(r"\]\(([^)\s]*)\)|href=\"([^\"]+)\"")
BLOB = re.compile(r"^https://github\.com/Free-William/Derpybase/blob/[^/]+/(.*)$", re.I)
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
EXPLICIT = re.compile(r"<a\s+(?:id|name)=\"([^\"]+)\"")


def slug(text):
    """GitHub's heading anchor: lower case, markup and punctuation dropped, spaces to hyphens."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text).replace("`", "").lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors(path):
    """Every anchor a markdown file offers, with GitHub's -1, -2 suffixes for repeated headings."""
    seen, out, fence = {}, set(), False
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.lstrip().startswith("```"):
                fence = not fence
            if fence:
                continue
            out.update(EXPLICIT.findall(line))
            m = HEADING.match(line)
            if m:
                s = slug(m.group(2))
                n = seen.get(s, 0)
                out.add(s if n == 0 else "%s-%d" % (s, n))
                seen[s] = n + 1
    return out


def anchor_problems(paths, root=ROOT):
    """Links to a heading in this repository's markdown must land on a heading that exists."""
    cache, out = {}, []
    for path in paths:
        try:
            with open(os.path.join(root, path), encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        fence = False
        for n, line in enumerate(lines, 1):
            if line.lstrip().startswith("```"):
                fence = not fence
            if fence:
                continue
            for m in LINK.finditer(line):
                target = m.group(1) or m.group(2) or ""
                if "#" not in target:
                    continue
                file_part, frag = target.split("#", 1)
                blob = BLOB.match(file_part)
                if blob:
                    dest = blob.group(1)
                elif file_part.startswith(("http://", "https://", "mailto:")):
                    continue
                elif file_part.startswith("/"):
                    dest = posixpath.normpath(file_part.lstrip("/"))
                elif file_part:
                    dest = posixpath.normpath(posixpath.join(posixpath.dirname(path), file_part))
                else:
                    dest = path
                if not dest.endswith(".md") or not frag:
                    continue
                full = os.path.join(root, *dest.split("/"))
                if not os.path.exists(full):
                    out.append((path, n, "%s#%s (no such file)" % (dest, frag)))
                    continue
                if dest not in cache:
                    cache[dest] = anchors(full)
                if frag.lower() not in cache[dest] and frag not in cache[dest]:
                    out.append((path, n, "%s#%s" % (dest, frag)))
    return out


def quote_problems(quotes, root=ROOT):
    """A number a doc quotes from measured rows must equal the row: file, a pattern whose groups are the
    numbers, and the source columns they come from (first row of the source file)."""
    out = []
    for q in quotes:
        src = os.path.join(root, q["source"])
        doc = os.path.join(root, q["file"])
        if not (os.path.exists(src) and os.path.exists(doc)):
            out.append((q["id"], "%s or %s is missing" % (q["file"], q["source"])))
            continue
        with open(src, newline="", encoding="utf-8") as f:
            row = next(csv.DictReader(f), {})
        with open(doc, encoding="utf-8") as f:
            text = f.read()
        hits = list(re.finditer(q["pattern"], text))
        if not hits:
            out.append((q["id"], "%s no longer quotes %s" % (q["file"], q["pattern"])))
        cols = q["columns"].split("|")
        for m in hits:
            if len(m.groups()) != len(cols):
                out.append((q["id"], "pattern has %d numbers but columns name %d" % (len(m.groups()), len(cols))))
                continue
            for col, got in zip(q["columns"].split("|"), m.groups()):
                if got.replace(",", "") != row.get(col, "").replace(",", ""):
                    out.append((q["id"], "%s says %s %s; %s has %s (run truth.py --sync)" % (q["file"], col, got, q["source"], row.get(col))))
    return out


def sync_quotes(quotes, root=ROOT):
    """Rewrite each quoted number to its row's value, written with thousands commas. Returns the files changed."""
    changed = []
    for q in quotes:
        src, doc = os.path.join(root, q["source"]), os.path.join(root, q["file"])
        with open(src, newline="", encoding="utf-8") as f:
            row = next(csv.DictReader(f), {})
        with open(doc, encoding="utf-8") as f:
            text = f.read()
        cols = q["columns"].split("|")

        def fix(m):
            if len(m.groups()) != len(cols):
                return m.group(0)
            out, last = [], m.start()
            for i, col in enumerate(cols, 1):
                want = row.get(col, "")
                if want.isdigit():
                    want = "{:,}".format(int(want))
                out.append(text[last:m.start(i)] + want)
                last = m.end(i)
            return "".join(out) + text[last:m.end()]
        new = re.sub(q["pattern"], fix, text)
        if new != text:
            with open(doc, "w", encoding="utf-8") as f:
                f.write(new)
            changed.append(q["file"])
    return sorted(set(changed))


def headline_problems(headlines, rules_rows, root=ROOT):
    """Underclaim headlines (P73): each headline states a floor that its measured figure beats every time, by at
    least min_gap and at most max_gap times; the headline never quotes the measured figure (the receipt owns it);
    and the receipt file still says measured_text, under the named heading."""
    cfg = {r["key"]: float(r["value"]) for r in rules_rows}
    lo, hi = cfg.get("min_gap", 2.0), cfg.get("max_gap", 1000.0)
    out = []
    for h in headlines:
        try:
            floor, got = float(h["floor"]), float(h["measured"])
        except ValueError:
            out.append((h["id"], "floor and measured must be numbers"))
            continue
        if h["direction"] not in ("higher", "lower") or floor <= 0 or got <= 0:
            out.append((h["id"], "direction must be higher or lower, floor and measured above zero"))
            continue
        gap = got / floor if h["direction"] == "higher" else floor / got
        if gap < 1:
            out.append((h["id"], "overclaims: the headline floor %s is not beaten by the measured %s" % (h["floor"], h["measured"])))
        elif gap < lo:
            out.append((h["id"], "gap %.2fx is under min_gap %gx: say less, or it isn't an underclaim" % (gap, lo)))
        elif gap > hi:
            out.append((h["id"], "gap %.0fx is over max_gap %gx: the headline no longer describes the work" % (gap, hi)))
        figure = h["measured_text"]
        nums = re.findall(r"\d[\d,.]*", h["headline"])
        if any(n.replace(",", "").rstrip(".") == h["measured"] for n in nums):
            out.append((h["id"], "the headline quotes the measured figure; keep it in the receipt"))
        path, _, frag = h["receipt"].partition("#")
        full = os.path.join(root, path)
        if not os.path.exists(full):
            out.append((h["id"], "receipt %s is missing" % path))
            continue
        with open(full, encoding="utf-8") as f:
            text = f.read()
        if figure not in text:
            out.append((h["id"], "receipt %s no longer says %r" % (path, figure)))
        if frag and frag not in anchors(full):
            out.append((h["id"], "receipt %s has no heading #%s" % (path, frag)))
    return out


def check(show_watch=False, root=ROOT, rows_dir=ROWS):
    truths = rows("truths.csv", rows_dir)
    patterns = rows("patterns.csv", rows_dir)
    allowed = {r["number"] for r in rows("pr-links.csv", rows_dir)}
    paths = in_scope(tracked(root), rows("scope.csv", rows_dir), rows("frozen.csv", rows_dir))
    bad = 0
    for p, path, n, text in pattern_hits(paths, patterns, allowed, root):
        if p["status"] == "enforced":
            bad += 1
            print("STALE %s %s:%d %s (%s: %s)" % (p["id"], path, n, text[:80], p["truth"], p["why"]))
        elif show_watch:
            print("watch %s %s:%d %s (%s)" % (p["id"], path, n, text[:80], p["truth"]))
    for path, n, target in anchor_problems(sorted(set(paths) | {p for p in tracked(root) if p.startswith("site/") and p.endswith(".html")}), root):
        bad += 1
        print("ANCHOR %s:%d %s has no such heading" % (path, n, target))
    for tid, why in tie_problems(rows("ties.csv", rows_dir), root):
        bad += 1
        print("TIE %s %s" % (tid, why))
    found = quote_problems(rows("quotes.csv", rows_dir), root) + register_problems(rows("register.csv", rows_dir), truths, root) + truth_problems(truths)
    found += headline_problems(rows("headlines.csv", rows_dir), rows("headline-rules.csv", rows_dir), root)
    for rid, why in found + pattern_problems(patterns, truths):
        bad += 1
        print("ROW %s %s" % (rid, why))
    print("%d docs checked against %d truths and %d patterns: %s" % (
        len(paths), len(truths), len(patterns), "ok" if not bad else "%d problems" % bad))
    return bad


def main(argv):
    if argv[:1] == ["--unlink"]:
        allowed = {r["number"] for r in rows("pr-links.csv")}
        for path in argv[1:]:
            with open(path, encoding="utf-8") as f:
                old = f.read()
            new = unlink(old, allowed)
            if new != old:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new)
                print("unlinked", path)
        return 0
    if argv[:1] == ["--sync"]:
        for path in sync_quotes(rows("quotes.csv")):
            print("synced", path)
        return 0
    return 1 if check(show_watch="--watch" in argv) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
