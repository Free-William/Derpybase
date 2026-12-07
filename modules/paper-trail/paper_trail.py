# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Paper Trail: any document loaded as quoted, located statements, kept as sourced rows in a folder of your own.

The app is the pack beside this file (CSV only), drawn by the shared row-app engine (apps/rowapp), and every change
goes through the shared door (apps/rowapp/door.py). This file is the small part that isn't rows: cutting a text
file into passages a reader can find again, and naming the commands. Nothing here talks to a network or a model.

  python paper_trail.py read FILE --doc ID [--rev ID] [--name ...] [--type policy] [--owner ...] [--saved DATE]
                                             a document's copy becomes a revision and its passages, each with where
                                             it sits; nothing is interpreted. Markdown, plain text and .sql today
  python paper_trail.py brief [NAME]         what to hand any assistant: the rules, the only shape an answer may
                                             take, and the passages with their ids. NAME is read (the default) or
                                             a brief an extending pack adds, such as map, prove or design
  python paper_trail.py take FILE.csv [--ai] rows of entity,attr,value (a link is one row: entity,->kind,target).
                                             --ai marks them inferred, so they stay proposed until you approve them
  python paper_trail.py approve ENTITY ...   make what is proposed about each entity yours
  python paper_trail.py set ENTITY field=value ...   change something; the rules decide whether it holds
  python paper_trail.py link FROM KIND TO    e.g. link statement:notes-1 confirms statement:req-05
  python paper_trail.py build                rebuild the page from your rows

Every command takes --dir FOLDER (default: the PAPER_TRAIL_DIR environment variable, or ./my-trail), --pack FOLDER
(a pack that extends this one, such as the Report Workshop; default: this pack) and --at YYYY-MM-DDTHH:MM (the
recorded time to stamp, for a sample that must rebuild the same; default: now)."""
import datetime as dt
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, "pack")
sys.path.insert(0, os.path.join(HERE, "..", "..", "apps", "rowapp"))
import rowapp  # noqa: E402
import door  # noqa: E402


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "item"


def passages(name, text):
    """Cut a file into (where, words) pairs. Markdown and plain text: one passage per paragraph, list item and table
    row, each placed under its nearest heading. SQL: one passage per statement, comments above it included.
    Nothing is reworded: a passage is the file's own characters with line ends folded to spaces (SQL keeps its lines)."""
    lines = text.replace("\r\n", "\n").split("\n")
    out = []
    if name.lower().endswith(".sql"):
        start, block = 1, []
        for i, line in enumerate(lines, 1):
            if not block and not line.strip():
                start = i + 1
                continue
            block.append(line)
            if line.rstrip().endswith(";"):
                first = next((x.strip() for x in block if x.strip() and not x.strip().startswith("--")), "")
                out.append(("statement %d (%s), lines %d to %d" % (len(out) + 1, " ".join(first.split()[:3]), start, i),
                            "\n".join(block)))
                start, block = i + 1, []
        if any(x.strip() for x in block):
            out.append(("statement %d, lines %d to %d" % (len(out) + 1, start, len(lines)), "\n".join(block)))
        return out
    section, counts, para, in_table = "the opening", {}, [], False

    def put(what, words):
        counts[(section, what)] = n = counts.get((section, what), 0) + 1
        out.append(("%s, %s %d" % (section, what, n), words))

    def flush():
        if para:
            put("paragraph", " ".join(para))
            para.clear()

    for line in lines + [""]:
        s = line.strip()
        row = s.startswith("|") and s.endswith("|") and len(s) > 1
        if not row:
            in_table = False
        if not s:
            flush()
        elif re.match(r"#{1,6} ", s):
            flush()
            section = "section “%s”" % s.lstrip("#").strip()
        elif row:
            flush()
            cells = [c.strip() for c in s[1:-1].split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                continue
            if not in_table:   # the first row of a table is its header: where the columns are named, not a passage
                in_table = True
                continue
            put("table row", " | ".join(cells))
        elif re.match(r"([-*+]|\d+[.)]) ", s):
            flush()
            put("item", re.sub(r"^([-*+]|\d+[.)]) ", "", s))
        else:
            para.append(s)
    return out


def read_facts(path, doc, rev=None, name=None, doc_type="other", owner="", saved="", received=None):
    """The rows for one received copy: the document (if new), the revision with its fingerprint, and its passages."""
    with open(path, "rb") as f:
        raw = f.read()
    base = os.path.basename(path)
    rev = slug(rev or saved or dt.date.today().isoformat())
    d, r = "document:" + slug(doc), "revision:%s.%s" % (slug(doc), rev)
    facts = [(d, "kind", "document"), (d, "name", name or doc), (d, "doc_type", doc_type), (d, "owner", owner),
             (r, "kind", "revision"), (r, "name", "%s, revision %s" % (name or doc, rev)), (r, "file", base),
             (r, "fingerprint", hashlib.sha256(raw).hexdigest()), (r, "saved", saved),
             (r, "received", received or dt.date.today().isoformat())] + door.link_facts(r, "revision_of", d, "the loader")
    for i, (where, words) in enumerate(passages(base, raw.decode("utf-8")), 1):
        p = "passage:%s.%s.%03d" % (slug(doc), rev, i)
        facts += [(p, "kind", "passage"), (p, "where", where), (p, "text", words)] + door.link_facts(p, "part_of", r, "the loader")
    return facts


def brief(pack, d, name="read"):
    """A plain file a person can hand to any assistant. Whatever comes back is loaded as inferred, so it stays proposed."""
    stack, p = [], os.path.abspath(pack)
    while p not in stack:   # this pack and every pack it extends, the lowest first, so each adds to the brief below it
        stack.insert(0, p)
        below = {r["key"]: r["value"] for r in rowapp.read_csv(os.path.join(p, "app.csv"))}.get("extends")
        if not below:
            break
        p = os.path.abspath(os.path.join(p, below))
    lines = [r["text"] for p in stack for r in sorted((r for r in rowapp.read_csv(os.path.join(p, "briefs.csv"), required=False)
                                                      if r["brief"] == name), key=lambda r: int(r["line"]))]
    if not lines:
        names = sorted({r["brief"] for p in stack for r in rowapp.read_csv(os.path.join(p, "briefs.csv"), required=False)})
        raise ValueError("no brief called %r: this pack has %s" % (name, ", ".join(names) or "none"))
    conn, _ = rowapp.build(pack, d)
    ents = rowapp.state(conn)[0]
    if name != "read":   # a later brief works from what is already in the store: each thing's id and its words
        lines += ["", "IN THE STORE"]
        for e in sorted((e for e in ents.values() if e.get("kind") not in (None, "passage", "document", "revision")), key=lambda e: e["id"]):
            lines.append("[%s] %s" % (e["id"], e.get("quote") or e.get("name") or e.get("asks") or ""))
    lines += ["", "PASSAGES"]
    for e in sorted((e for e in ents.values() if e.get("kind") == "passage"), key=lambda e: e["id"]):
        lines += ["", "[%s] %s" % (e["id"], e.get("where", "")), e.get("text", "")]
    out = os.path.join(d, "out", "brief-%s.md" % name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return out


def main(argv):
    argv, opt = list(argv), {}
    for flag in ("dir", "pack", "at", "doc", "rev", "name", "type", "owner", "saved", "received", "source"):
        if "--" + flag in argv:
            i = argv.index("--" + flag)
            opt[flag] = argv[i + 1]
            del argv[i:i + 2]
    flags = {a for a in argv if a.startswith("--")}
    args = [a for a in argv if not a.startswith("--")]
    cmd = args.pop(0) if args else ""
    d = opt.get("dir") or os.environ.get("PAPER_TRAIL_DIR", "my-trail")
    pack = opt.get("pack", PACK)

    def save(facts, source, origin="supplied"):
        return door.save(pack, d, facts, source, origin, what="paper trail", now=opt.get("at"), limit=20000)

    held = []
    if cmd == "read" and args and opt.get("doc"):
        for path in args:
            facts = read_facts(path, opt["doc"], opt.get("rev"), opt.get("name"), opt.get("type", "other"),
                               opt.get("owner", ""), opt.get("saved", ""), opt.get("received"))
            rev, mark = facts[4][0], next(f[2] for f in facts if f[1] == "fingerprint")
            was = [r["value"] for r in door.read(d) if r["entity"] == rev and r["attr"] == "fingerprint"]
            if was:   # a revision is one received copy: the same file again is nothing new, a changed one is a new revision
                raise ValueError("%s was already read as %s%s" % (os.path.basename(path), rev, "" if was[-1] == mark else
                                 ", and this copy is different: read it as a new revision (--rev)"))
            page, more = save(facts, "the loader (%s)" % os.path.basename(path), "observed")
            held += more
            print("read %s: %d passages" % (os.path.basename(path), sum(1 for f in facts if f[1] == "where")))
    elif cmd == "take" and args:
        ai, name = "--ai" in flags, os.path.basename(args[0])
        who = opt.get("source") or ("assistant (%s)" % name if ai else name)
        facts = door.facts_from_csv(args[0], who)
        page, held = save(facts, who, "inferred" if ai else "supplied")
        links = sum(1 for f in facts if f[0].startswith("edge:")) // 4
        print("%d values and %d links taken%s" % (len(facts) - links * 4, links, ": all proposed until you approve them" if ai else ""))
    elif cmd == "approve" and args:
        data = rowapp.build(pack, d)[1]
        facts = [f for e in args for f in door.proposed(data, e)]
        if not facts:
            raise ValueError("nothing is proposed about %s" % ", ".join(args))
        page, held = save(facts, opt.get("source", "approved at the desk"))
        print("approved %d rows about %d things" % (len(facts), len(args)))
    elif cmd == "set" and len(args) > 1 and all("=" in a for a in args[1:]):
        page, held = save([(args[0],) + tuple(a.split("=", 1)) for a in args[1:]], opt.get("source", "typed at the desk"))
    elif cmd == "link" and len(args) == 3:
        page, held = save(door.link_facts(*args, why=opt.get("source", "the desk")), opt.get("source", "typed at the desk"))
    elif cmd == "brief":
        print("brief written: %s\nGive it to any assistant, save its CSV answer, then: paper_trail.py take ANSWER.csv --ai"
              % brief(pack, d, args[0] if args else "read"))
        return 0
    elif cmd == "build":
        page = rowapp.write_page(pack, rowapp.build(pack, d)[1], os.path.join(d, "out"))
    else:
        print(__doc__)
        return 2
    for h in held:
        print("HELD %s %s: %s" % (h["entity"], h["attr"], h["reason"]))
    print("page: %s" % page)
    return 1 if held else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError, OSError) as e:
        print("not done: %s" % e)
        sys.exit(3)
