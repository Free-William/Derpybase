# SPDX-License-Identifier: Apache-2.0
"""Doc truth: keep the stable docs in step with the decisions that replaced older approaches.

Everything this checks is rows in tools/doc-truth/rows:
  truths.csv    the current truth for each topic, what it replaced, when and who decided it
  scope.csv     which docs are checked; frozen.csv which records are left exactly as written
  patterns.csv  wording that states a replaced approach (enforced fails the run; watch only reports)
  ties.csv      claims tied to the rows that hold the truth, so a doc and its rows can't drift apart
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


def inside(root, rel):
    """The real path of rel under root, or None when it leaves root (../, an absolute path, a link out)."""
    base = os.path.realpath(root)
    full = os.path.realpath(os.path.join(base, rel))
    return full if full == base or full.startswith(base + os.sep) else None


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
    files = [f.replace("\\", "/") for f in files]
    return sorted(f for f in files if any(k.match(f) for k in keep) and not any(s.match(f) for s in skip))


BLOCK_START = re.compile(r"^\s*([-*+]\s|[0-9]+[.)]\s|#|\||>|`{3}|~{3}|<)")


def paragraphs(lines):
    """Yield (text, [(line number, offset in text)]) for each paragraph: lines joined by one space, broken at
    blank lines and before a list item, heading, table row, quote, fence or HTML line."""
    text, starts = "", []
    for n, line in enumerate(lines, 1):
        if not line.strip() or BLOCK_START.match(line):
            if starts:
                yield text, starts
            text, starts = "", []
            if not line.strip():
                continue
        if starts:
            text += " "
        starts.append((n, len(text)))
        text += line.strip()
    if starts:
        yield text, starts


def pattern_hits(paths, patterns, allowed_prs, root=ROOT):
    """Yield (pattern row, path, line number, matched text) for every hit. A claim wrapped onto the next line
    of the same paragraph is caught too, reported on the line where it starts."""
    compiled = [(p, re.compile(p["pattern"])) for p in patterns]
    for path in paths:
        full = inside(root, path)
        try:
            with open(full or "", encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for text, starts in paragraphs(lines):
            for p, rx in compiled:
                for m in rx.finditer(text):
                    if p["truth"] == "DT14" and m.lastindex and m.group(1) in allowed_prs:
                        continue
                    n = max(i for i, (_, at) in enumerate(starts) if at <= m.start())
                    yield p, path, starts[n][0], m.group(0)


def _match(row, cond):
    if not cond:
        return True
    col, val = cond.split("=", 1)
    return row.get(col.strip(), "") == val


def _dupes(items, what="id"):
    seen, out = set(), []
    for r in items:
        if r[what] in seen:
            out.append((r[what], "duplicate %s" % what))
        seen.add(r[what])
    return out


EXPECT = re.compile(r"^([^=~!]+?)(!~|~|=)(.*)$")


def tie_problems(ties, root=ROOT, truths=None):
    """Each tie names a rows file, an optional row selector (col=value) and an expectation:
    col=value, col~text (contains) or col!~text (doesn't contain). Every selected row must meet it."""
    out = _dupes(ties)
    ids = {t["id"] for t in truths} if truths is not None else None
    for t in ties:
        if ids is not None and t.get("truth") not in ids:
            out.append((t["id"], "unknown truth %s" % t.get("truth")))
        path = inside(root, t["rows"])
        if path is None:
            out.append((t["id"], "%s is outside the repository" % t["rows"]))
            continue
        if not os.path.exists(path):
            out.append((t["id"], "%s is missing" % t["rows"]))
            continue
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            data = list(reader)
            header = set(reader.fieldnames or [])
        if t["where"] and "=" not in t["where"]:
            out.append((t["id"], "selector %r is not col=value" % t["where"]))
            continue
        if t["where"] and t["where"].split("=", 1)[0].strip() not in header:
            out.append((t["id"], "%s has no column %s" % (t["rows"], t["where"].split("=", 1)[0].strip())))
            continue
        exp = t["expect"]
        parsed = EXPECT.match(exp)
        if not parsed:
            out.append((t["id"], "expectation %r is not col=value, col~text or col!~text" % exp))
            continue
        col, op, text = parsed.groups()
        if col not in header:
            out.append((t["id"], "%s has no column %s" % (t["rows"], col)))
            continue
        picked = [r for r in data if _match(r, t["where"])]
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
        if inside(root, r["file"]) is None:
            out.append((r["id"], "%s is outside the repository" % r["file"]))
            continue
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
    out = _dupes(patterns)
    for p in patterns:
        if p["truth"] not in ids:
            out.append((p["id"], "unknown truth %s" % p["truth"]))
        if p["status"] not in ("enforced", "watch"):
            out.append((p["id"], "status must be enforced or watch"))
        try:
            rx = re.compile(p["pattern"])
        except re.error as e:
            out.append((p["id"], "pattern doesn't compile: %s" % e))
            continue
        if p["truth"] == "DT14" and rx.groups < 1:
            out.append((p["id"], "a pull-link pattern needs a group around the number (allowed links are by number)"))
    return out


def truth_problems(truths):
    out = _dupes(truths)
    for t in truths:
        for col in ("id", "topic", "truth", "decided", "source"):
            if not t[col].strip():
                out.append((t["id"] or "?", "truth row needs %s" % col))
    return out


_PR = r"https?://github\.com/Free-William/Derpybase/pull/([0-9]+)(?:/[\w-]+)*(?:#[\w-]+)?"
PR_LINK = re.compile(r"\[([^\]]*)\]\(" + _PR + r"\)", re.I)
PR_BARE = re.compile(_PR, re.I)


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


FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")


def fenced(lines):
    """Yield (line number, line, inside a fence) with GitHub's rules: ``` or ~~~, closed by the same mark
    at least as long."""
    open_mark = None
    for n, line in enumerate(lines, 1):
        m = FENCE.match(line)
        if open_mark is None and m:
            open_mark = m.group(1)
            yield n, line, True
        elif open_mark is not None:
            if m and m.group(1)[0] == open_mark[0] and len(m.group(1)) >= len(open_mark) and not line.strip()[len(m.group(1)):].strip():
                open_mark = None
            yield n, line, True
        else:
            yield n, line, False


def anchors(path):
    """Every anchor a markdown file offers, with GitHub's -1, -2 suffixes for repeated headings."""
    seen, out = {}, set()
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    for _, line, in_fence in fenced(lines):
        if in_fence:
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
            with open(inside(root, path) or "", encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for n, line, in_fence in fenced(lines):
            if in_fence:
                continue
            for m in LINK.finditer(CODE_SPAN.sub("", line)):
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
                full = inside(root, dest)
                if full is None:
                    out.append((path, n, "%s#%s (outside the repository)" % (dest, frag)))
                    continue
                if not os.path.exists(full):
                    out.append((path, n, "%s#%s (no such file)" % (dest, frag)))
                    continue
                if dest not in cache:
                    cache[dest] = anchors(full)
                if frag.lower() not in cache[dest] and frag not in cache[dest]:
                    out.append((path, n, "%s#%s" % (dest, frag)))
    return out


NUMBER = re.compile(r"\[0-9|\\d")


def _digit_class(cls):
    """A positive character class that matches any digit, however it is spelled ([0-9], [\\d,], [0123456789],
    [1-9]). A negated class ([^)]) is ordinary punctuation handling and doesn't count."""
    if cls.startswith("[^"):
        return False
    try:
        rx = re.compile(cls)
    except re.error:
        return True
    return any(rx.fullmatch(d) for d in "0123456789")


def uncaptured(pattern):
    """How many number classes ([0-9...] or \\d) in a pattern sit outside every capturing group."""
    depth, stack, count, i = 0, [], 0, 0
    while i < len(pattern):
        c = pattern[i]
        if c == "\\":
            if pattern[i + 1:i + 2] == "d" and depth == 0:
                count += 1
            i += 2
            continue
        if c == "(":
            cap = not pattern.startswith("(?", i) or pattern.startswith("(?P<", i)
            stack.append(cap)
            depth += cap
        elif c == ")" and stack:
            depth -= stack.pop()
        elif c == "[":
            end = pattern.find("]", i + 2)
            cls = pattern[i:end + 1] if end > 0 else pattern[i:]
            if depth == 0 and _digit_class(cls):
                count += 1
            i = end + 1 if end > 0 else len(pattern)
            continue
        i += 1
    return count


def _source_row(q, root):
    src = inside(root, q["source"])
    if src is None or not os.path.exists(src):
        return None, None
    with open(src, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return next(reader, {}), set(reader.fieldnames or [])


def quote_problems(quotes, root=ROOT):
    """A number a doc quotes from measured rows must equal the row: file, a pattern whose groups are the
    numbers, and the source columns they come from (first row of the source file). Every number in the
    pattern is captured, so 'N of M' can't keep a stale M."""
    out = _dupes(quotes)
    for q in quotes:
        doc = inside(root, q["file"])
        if doc is None or inside(root, q["source"]) is None:
            out.append((q["id"], "%s or %s is outside the repository" % (q["file"], q["source"])))
            continue
        row, header = _source_row(q, root)
        if row is None or not os.path.exists(doc):
            out.append((q["id"], "%s or %s is missing" % (q["file"], q["source"])))
            continue
        cols = q["columns"].split("|")
        unknown = [c for c in cols if c not in header]
        if unknown:
            out.append((q["id"], "%s has no column %s" % (q["source"], ", ".join(unknown))))
            continue
        if uncaptured(q["pattern"]):
            out.append((q["id"], "a number in the pattern is not captured, so it can't be checked or synced"))
            continue
        with open(doc, encoding="utf-8") as f:
            text = f.read()
        hits = list(re.finditer(q["pattern"], text))
        if not hits:
            out.append((q["id"], "%s no longer quotes %s" % (q["file"], q["pattern"])))
        for m in hits:
            if len(m.groups()) != len(cols):
                out.append((q["id"], "pattern has %d numbers but columns name %d" % (len(m.groups()), len(cols))))
                continue
            for col, got in zip(q["columns"].split("|"), m.groups()):
                if got.replace(",", "") != row.get(col, "").replace(",", ""):
                    out.append((q["id"], "%s says %s %s; %s has %s (run truth.py --sync)" % (q["file"], col, got, q["source"], row.get(col))))
    return out


def sync_quotes(quotes, root=ROOT):
    """Rewrite each quoted number to its row's value, written with thousands commas. Returns the files changed.
    Refuses (ValueError, nothing written) when any quote row can't be synced safely: a file outside the
    repository, a column the source doesn't have or leaves blank, or a number the pattern doesn't capture."""
    plans, refuse = [], []
    for q in quotes:
        doc = inside(root, q["file"])
        row, header = _source_row(q, root) if inside(root, q["source"]) else (None, None)
        if doc is None or row is None or not os.path.exists(doc):
            refuse.append("%s: %s or %s is missing or outside the repository" % (q["id"], q["file"], q["source"]))
            continue
        cols = q["columns"].split("|")
        bad = [c for c in cols if c not in header or not row.get(c, "").replace(",", "").isdigit()]
        if bad:
            refuse.append("%s: %s has no whole number in %s" % (q["id"], q["source"], ", ".join(bad)))
            continue
        rx = re.compile(q["pattern"])
        if uncaptured(q["pattern"]) or rx.groups != len(cols):
            refuse.append("%s: the pattern's groups don't match its columns one for one" % q["id"])
            continue
        plans.append((q, doc, rx, ["{:,}".format(int(row[c].replace(",", ""))) for c in cols]))
    if refuse:
        raise ValueError("not synced: " + "; ".join(refuse))
    changed = []
    for q, doc, rx, wants in plans:
        with open(doc, encoding="utf-8") as f:
            text = f.read()

        def fix(m):
            out, last = [], m.start()
            for i, want in enumerate(wants, 1):
                out.append(text[last:m.start(i)] + want)
                last = m.end(i)
            return "".join(out) + text[last:m.end()]
        new = rx.sub(fix, text)
        if new != text:
            with open(doc, "w", encoding="utf-8") as f:
                f.write(new)
            changed.append(q["file"])
    return sorted(set(changed))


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
    for tid, why in tie_problems(rows("ties.csv", rows_dir), root, truths):
        bad += 1
        print("TIE %s %s" % (tid, why))
    found = quote_problems(rows("quotes.csv", rows_dir), root) + register_problems(rows("register.csv", rows_dir), truths, root) + truth_problems(truths)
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
        try:
            changed = sync_quotes(rows("quotes.csv"))
        except ValueError as e:
            print(e)
            return 1
        for path in changed:
            print("synced", path)
        return 0
    return 1 if check(show_watch="--watch" in argv) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
