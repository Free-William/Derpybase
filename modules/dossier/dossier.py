# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""dossier: your working life and what you care about, kept as sourced rows on your own computer.

The app itself is the pack beside this file (CSV only), drawn by the shared row-app engine (apps/rowapp). This
file is the small part that isn't rows: it keeps YOUR rows in a folder of your own and gives every way of changing
them one door, save(), which appends a batch and rebuilds through the gate. Nothing here talks to a network.

  python dossier.py new [--example]          start a dossier (blank, or as the invented example person)
  python dossier.py build                    rebuild the page from your rows
  python dossier.py add KIND field=value ... a new application, skill, achievement, interest, idea ...
  python dossier.py set ENTITY field=value ...   change something; the rules decide whether it holds
  python dossier.py link FROM KIND TO        e.g. link application:acme must skill:sql
  python dossier.py tailor [APPLICATION]     resume and cover letter as text files, from approved rows
  python dossier.py scaffold IDEA            a starter app of your own from one of your ideas
  python dossier.py brief [APPLICATION]      (optional) a brief any AI can work from
  python dossier.py take FILE.csv [--ai]     load rows from a file (entity,attr,value); --ai marks them inferred, so
                                             they stay proposed; --mine marks them as typed by you
  python dossier.py approve ENTITY           make a proposed suggestion yours

Every command takes --dir FOLDER (default: the DOSSIER_DIR environment variable, or ./my-dossier)."""
import csv
import difflib
import datetime as dt
import os
import re
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, "pack")
sys.path.insert(0, os.path.join(HERE, "..", "..", "apps", "rowapp"))
import rowapp  # noqa: E402

TERMS = {t["attr"]: t for t in rowapp.read_csv(os.path.join(PACK, "dictionary.csv"))}
FIELDS = [a for a in TERMS if a != "kind"]
TRAITS = {r["entity"][6:]: r["value"].lower() for r in rowapp.read_csv(os.path.join(PACK, "catalog.csv"))
          if r["entity"].startswith("trait:") and r["attr"] == "name"}
COLS = ["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"]
ENTITY = re.compile(r"[a-z]+:[A-Za-z0-9_.:\- ]{1,160}")


def read(d):
    return rowapp.read_csv(os.path.join(d, "rows.csv"), required=False)


def build(d):
    if not read(d):
        raise ValueError("no dossier in %s yet: python dossier.py new" % d)
    conn, data = rowapp.build(PACK, d)
    return conn, data, rowapp.write_page(PACK, data, os.path.join(d, "out"))


def friendly(reason):
    """A kernel reason, said for a person: what was wrong and what would be right."""
    reason = re.sub(r"^\S+\.csv:\d+: ", "", reason)
    m = re.match(r"attribute '(.+)' has no complete dictionary entry", reason)
    if m:
        close = difflib.get_close_matches(m.group(1), FIELDS, 1)
        return "'%s' isn't a field a dossier keeps.%s Fields: %s" % (
            m.group(1), " Did you mean '%s'?" % close[0] if close else "", ", ".join(sorted(FIELDS)))
    m = re.match(r"'(.*)' is not a valid (\w+) for '(.+)'", reason)
    if m:
        how = {"date": "a date written YYYY-MM-DD, for example 2026-12-04", "decimal": "a plain number, for example 72000",
               "integer": "a whole number"}.get(m.group(2), "a " + m.group(2))
        return "'%s' isn't usable as %s: it needs %s" % (m.group(1), m.group(3).replace("_", " "), how)
    return reason


def explain(hold):
    """One line for a held change, with the choices when it was a value the dossier doesn't know."""
    why = hold["reason"]
    allowed = TERMS.get(hold["attr"], {}).get("allowed", "")
    if hold["code"] == "HOLD-UNKNOWN-CODE" and allowed:
        opts = allowed.split("|")
        close = difflib.get_close_matches(hold["value"], opts, 1, 0.5)
        why = "'%s' isn't one of the choices for %s.%s Choose one of: %s" % (
            hold["value"], hold["attr"].replace("_", " "), " Did you mean '%s'?" % close[0] if close else "", ", ".join(opts))
    return "%s %s: %s" % (hold["entity"], hold["attr"].replace("_", " "), why)


class Lock:
    """One save at a time per dossier, across processes (Derpy Home and a terminal, or a double click)."""
    def __init__(self, d):
        self.path = os.path.join(d, ".saving")

    def __enter__(self):
        for _ in range(300):
            try:
                os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.path) > 120:   # left by a save that died
                        os.remove(self.path)
                        continue
                except OSError:
                    pass
                time.sleep(0.1)
        raise ValueError("another save to this dossier is still running; try again in a moment")

    def __exit__(self, *exc):
        try:
            os.remove(self.path)
        except OSError:
            pass


def save(d, facts, source="typed by me", origin="supplied"):
    """The one door. facts: (entity, attr, value) triples. Appends them as one batch, rebuilds, and returns
    (page, the holds this batch earned). A held row stays in rows.csv as a record; it never reached the store.
    The new store is built in a scratch folder first. Only if the gate accepts the batch (holds are fine, a refusal
    isn't) does rows.csv change, in one atomic replace; a crash at any point leaves the old file or the new one."""
    facts = [(str(e), str(a), str(v)) for e, a, v in facts]
    bad = [f for f in facts if not ENTITY.fullmatch(f[0]) or not re.fullmatch(r"[a-z_]{1,40}", f[1]) or len(f[2]) > 4000]
    if bad or not facts or len(facts) > 2000:
        raise ValueError("can't save: %s" % ("nothing to save" if not facts else "too many rows" if not bad
                                             else "not a row this dossier understands: %r" % (bad[0][:2],)))
    os.makedirs(d, exist_ok=True)
    with Lock(d):
        old = read(d)
        latest = max((r["learned_at"] for r in old), default="")
        now = max(dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M"), latest.rstrip("Z"))
        batch = "%04d-%s" % (max((int(r["batch"].split("-")[0]) for r in old if r["batch"].split("-")[0].isdigit()), default=0) + 1, re.sub(r"[^a-z0-9]+", "-", source.lower()).strip("-"))
        scratch = tempfile.mkdtemp(prefix=".save-", dir=d)
        try:
            with open(os.path.join(scratch, "rows.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(COLS)
                w.writerows([r[c] for c in COLS] for r in old)
                w.writerows([batch, now, e, a, v, source, origin, ""] for e, a, v in facts)
            if os.path.exists(os.path.join(d, "app.csv")):
                shutil.copy(os.path.join(d, "app.csv"), scratch)
            try:
                _, data = rowapp.build(PACK, scratch)
            except rowapp.k.Refusal as e:
                raise ValueError("refused, nothing saved: " + "; ".join(friendly(x) for x in e.reasons))
            page = rowapp.write_page(PACK, data, os.path.join(scratch, "out"))
            os.replace(os.path.join(scratch, "rows.csv"), os.path.join(d, "rows.csv"))   # the moment it's saved
            os.makedirs(os.path.join(d, "out"), exist_ok=True)
            for name in os.listdir(os.path.dirname(page)):
                os.replace(os.path.join(os.path.dirname(page), name), os.path.join(d, "out", name))
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    return os.path.join(d, "out", "app.html"), [h for h in data["holds"] if h["batch"] == batch]


def link_facts(frm, kind, to, why="typed by me"):
    return [("edge:%s:%s:%s" % (frm, kind, to), a, v) for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + why))]


def catalog():
    return [(r["entity"], r["attr"], r["value"]) for r in rowapp.read_csv(os.path.join(PACK, "catalog.csv"))]


def new(d, example=False):
    """A blank dossier knows only what DERPYBase ships (the examples an idea can be modelled on) and that you exist.
    --example copies the invented person instead, minus her pinned date, so 'today' is really today."""
    if read(d):
        raise ValueError("there's already a dossier in %s" % d)
    os.makedirs(d, exist_ok=True)
    if example:
        with open(os.path.join(HERE, "sample", "rows.csv"), encoding="utf-8") as src, \
                open(os.path.join(d, "rows.csv"), "w", encoding="utf-8", newline="") as out:
            out.write(src.read())
        with open(os.path.join(d, "app.csv"), "w", encoding="utf-8") as f:
            f.write("key,value\ntitle,Tamsin Okoro's dossier (the example)\n")
        return build(d)[2]
    save(d, catalog(), "DERPYBase examples")
    return save(d, [("person:me", "kind", "person")])[0]


def proposed(data, entity):
    """What is still only proposed about an entity: its own values. Each link requires its own decision."""
    cur = [r for r in data["store"] if not r["superseded_at"] and r["approval"] == "proposed"]
    return [(r["entity"], r["attr"], r["value"]) for r in cur if r["entity"] == entity]


def to_text(lines):
    mark = {"h1": "# %s\n", "h2": "\n## %s\n", "h3": "\n### %s", "li": "- %s", "p": "\n%s", "small": "_%s_"}
    return "\n".join(mark[x["block"]] % x["text"] for x in lines).strip() + "\n"


def missing_profile(conn):
    """What a resume can't do without, said as the command that adds it. Empty when it's all there."""
    ents = rowapp.state(conn, approved=True)[0]
    me, need = ents.get("person:me", {}), []
    need += ["%s=..." % a for a in ("name", "email", "summary") if not me.get(a)]
    out = ["set person:me " + " ".join(need)] if need else []
    if not any(e.get("kind") == "role" for e in ents.values()):
        out.append('add role title="..." org="..." start=YYYY-MM-DD')
    if not any(e.get("kind") == "achievement" for e in ents.values()):
        out.append('add achievement text="What you did, with a number if you have one"  (then: link achievement:... at role:...)')
    return out


def inside(d, *parts):
    path = os.path.join(d, *parts)
    root = os.path.realpath(d)
    if os.path.commonpath([root, os.path.realpath(path)]) != root or os.path.realpath(path) == root:
        raise ValueError("output must be inside this dossier")
    return path


def output_id(entity, kind):
    prefix, sep, name = entity.partition(":")
    if prefix != kind or not sep or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", name) or name.endswith("."):
        raise ValueError("invalid output identifier: " + entity)
    return name


def tailor(d, application=None):
    """A resume and a cover letter per open application (or the one named), as Markdown files."""
    conn, data, _ = build(d)
    need = missing_profile(conn)
    if need:
        raise ValueError("a resume from this dossier would be mostly blank. First:\n  " + "\n  ".join(need))
    ents = rowapp.state(conn, approved=True)[0]
    rowapp.compute(ents, {"today": data["today"], "ents": ents, "incoming": {}, "outgoing": {}},
                   [c for c in data["computed"] if c["name"] == "open"])
    out = inside(d, "out", "documents")
    os.makedirs(out, exist_ok=True)
    wrote = []
    for name in ("resume", "letter"):
        for subject, lines in data["docs"][name]["subjects"].items():
            if application == subject or application is None and ents.get(subject, {}).get("open"):
                wrote.append(inside(out, "%s-%s.md" % (output_id(subject, "application"), name)))
                with open(wrote[-1], "w", encoding="utf-8") as f:
                    f.write(to_text(lines))
    if not wrote:
        raise ValueError("no application called %s" % application if application else
                         "no open applications to write for (add one: add application title=... org=... status=Saved)")
    return wrote


def brief(d, application=None):
    """The optional layer. A plain file a person can hand to any AI, saying what is known, what is wanted, and the
    only shape an answer may take. Whatever comes back is loaded as inferred, so the gate keeps it proposed."""
    conn, data, _ = build(d)
    ents, _, outgoing = rowapp.state(conn, approved=True)
    if application is not None and ents.get(application, {}).get("kind") != "application":
        raise ValueError("no approved application called %s" % application)
    mine = [e for e in ents.values() if e.get("kind") not in ("example", "trait", None)
            and (e["kind"] != "application" or application in (None, e["id"]))]
    out = ["# A brief for an AI helper", "",
           "You're helping the person below with their job search, from their own record. Rules:", "",
           "1. Use only what is in this file. Don't invent employers, dates, numbers or skills.",
           "2. You may reword a bullet or the summary, suggest which skills a bullet shows, and suggest ideas for small "
           "apps they could build from their interests.",
           "3. Answer with CSV only, three columns: entity,attr,value. One fact per line. To link two things use four "
           "lines on an entity named edge:FROM:KIND:TO, with attrs from, kind, to and rule.",
           "4. Everything you return is loaded as a suggestion. The person approves each one or it's never used.", "",
           "Fields you may use: " + ", ".join("%s (%s)" % (t["attr"], t["allowed"] or t["type"]) for t in data["dictionary"]), "",
           "## What's on record", "", "entity,attr,value"]
    for e in sorted(mine, key=lambda e: e["id"]):
        out += ['%s,%s,"%s"' % (e["id"], a, str(v).replace('"', '""')) for a, v in e.items() if a not in ("id", "_since")]
        out += ["%s,link:%s,%s" % (e["id"], ed["kind"], ed["to"]) for ed in outgoing.get(e["id"], [])]
    path = inside(d, "out", "brief%s.md" % ("-" + output_id(application, "application") if application else ""))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    return path


# what each part of an idea adds to its starter app: dictionary rows, rules, views, and a value per sample item
PARTS = {
    "states": (["status,Where it stands,code,,To do|Doing|Done,,you"],
               ["status,To do,Doing,,", "status,Doing,Done,,", "status,Doing,To do,,"],
               ["board,Board,board,item,status,name|~status,,,", "flow,Where things went,flow,item,status,,,,"], ("status", "To do")),
    "dates": (["start,The day it began,date,,,,you", "end,The day it ended,date,,,still going,you"], [],
              ["timeline,Timeline,lanes,item,,,,,start=start;end=end"], ("start", None)),
    "amounts": (["amount,How much,decimal,,,not counted yet,you"], [],
                ["totals,Totals,bars,item,name,,,,measure=amount"], ("amount", "1")),
    "links": ([], [], ["groups,Groups,tree,group,,,,,link=in"], None),   # plus a group to belong to: see scaffold()
}


def scaffold(d, idea):
    """Top tier: turn one of your ideas into a small working app on the same engine, with exactly the parts the idea
    is made of. The other parts (sources that disagree, suggestions, history) need no files: the engine has them."""
    conn, data, _ = build(d)
    ents, _, outgoing = rowapp.state(conn, approved=True)
    if ents.get(idea, {}).get("kind") != "idea":
        raise ValueError("no approved idea called %s (ideas: %s)" % (
            idea, ", ".join(sorted(e["id"] for e in ents.values() if e.get("kind") == "idea")) or "none yet"))
    parts = [ed["to"].split(":")[1] for ed in outgoing.get(idea, []) if ed["kind"] == "has"]
    out = inside(d, "solutions", output_id(idea, "idea"))
    os.makedirs(out, exist_ok=True)
    today = dt.date.today().isoformat()
    files = {"app.csv": ["key,value", 'title,"%s"' % ents[idea]["name"].replace('"', '""'),
                         'subtitle,"%s"' % ents[idea].get("text", "").replace('"', '""')],
             "dictionary.csv": ["attr,meaning,type,unit,allowed,blank_meaning,owner", "kind,What sort of thing this is,code,,item,,you",
                                "name,What you call it,text,,,,you"],
             "rules.csv": ["attr,from,to,requires,message"], "computed.csv": ["kind,name,label,expr"],
             "views.csv": ["id,label,kind,entity_kind,group_by,columns,filter,sort,extra"],
             "rows.csv": [",".join(COLS)]}
    cols, sample = ["name"], [("kind", "item")]
    for p in [p for p in PARTS if p in parts]:
        terms, rules, views, value = PARTS[p]
        files["dictionary.csv"] += terms
        files["rules.csv"] += rules
        files["views.csv"] += views
        cols += [t.split(",")[0] for t in terms]
        sample += [(value[0], value[1] or today)] if value else []
    files["views.csv"].append("all,Everything,table,item,,%s,,name," % "|".join(c for c in cols if c != "end"))
    for n in (1, 2, 3):
        files["rows.csv"] += ["01-start,%sT09:00,item:%d,%s,%s,starter,supplied," % (today, n, a, v)
                              for a, v in sample + [("name", "Example %d (rename me)" % n)]]
    if "links" in parts:
        files["dictionary.csv"][1] = files["dictionary.csv"][1].replace(",item,", ",item|group,")
        files["rows.csv"] += ["01-start,%sT09:00,%s,starter,supplied," % (today, x) for x in
                              ["group:1,kind,group", "group:1,name,Example group"] + [
                                  "edge:item:%d:in:group:1,%s" % (n, av) for n in (1, 2, 3)
                                  for av in ("from,item:%d" % n, "kind,in", "to,group:1", "rule,starter")]]
    has = [TRAITS.get(p, p) for p in parts]
    files["README.md"] = [
        "# %s" % ents[idea]["name"], "", ents[idea].get("text", ""), "",
        "A starter app on DERPYBase's row-app engine, written from your idea in your dossier. It's made of "
        + (", ".join(has) or "a plain list") + ".", "",
        "**Open it:** `out/app.html` in any browser. It runs from the file, offline.", "",
        "**What's here:** every file is a CSV you can open in a spreadsheet.", "",
        "- `rows.csv`: your items, one fact per line, with where it came from. The three examples are there so the "
        "pictures have something to draw; replace them with your own.",
        "- `dictionary.csv`: the fields. A value for a field that isn't here is refused.",
        "- `rules.csv`: which status changes are allowed. A change that breaks one is held with its reason.",
        "- `views.csv`: the pages in the left-hand list.", "",
        "**Change it:** edit the CSVs (add a field to `dictionary.csv`, then use it in `rows.csv`), then rebuild with",
        "", "    python apps/rowapp/rowapp.py %s" % out, "",
        "from your DERPYBase folder. The closest worked examples are in your dossier's *Blueprint for an idea* view."]
    for name, lines in files.items():
        with open(inside(out, name), "w", encoding="utf-8", newline="") as f:
            f.write("\n".join(lines) + "\n")
    _, built = rowapp.build(out)
    page = rowapp.write_page(out, built)
    if ents[idea].get("stage") == "Spark":
        save(d, [(idea, "stage", "Sketched")], "dossier scaffold")
    return page, parts


def main(argv):
    argv = list(argv)
    d = os.environ.get("DOSSIER_DIR", "my-dossier")
    if "--dir" in argv:
        i = argv.index("--dir")
        d = argv[i + 1]
        del argv[i:i + 2]
    flags = {a for a in argv if a.startswith("--")}
    args = [a for a in argv if not a.startswith("--")]
    cmd = args.pop(0) if args else ""
    held = []

    def pairs(xs):
        if any("=" not in x for x in xs) or not xs:
            raise ValueError("give fields as field=value, for example status=Applied applied_on=2026-12-01")
        return [tuple(x.split("=", 1)) for x in xs]

    if cmd == "new":
        page = new(d, "--example" in flags)
    elif cmd == "build":
        page = build(d)[2]
    elif cmd == "add" and args:
        kind, fields = args[0], pairs(args[1:])
        kinds = TERMS["kind"]["allowed"].split("|")
        if kind not in kinds or kind in ("trait", "example"):
            close = difflib.get_close_matches(kind, kinds, 1)
            raise ValueError("a dossier has no '%s'.%s It keeps: %s" % (kind, " Did you mean '%s'?" % close[0] if close else "",
                                                                       ", ".join(k for k in kinds if k not in ("example", "trait"))))
        slug = re.sub(r"[^a-z0-9]+", "-", fields[0][1].lower()).strip("-")[:28] or "item"
        have = {r["entity"] for r in read(d)}
        same = [e for e, v in rowapp.state(build(d)[0])[0].items()
                if v.get("kind") == kind and fields[0][1].strip().lower() in (v.get("name", "").lower(), v.get("title", "").lower())]
        if same and "--again" not in flags:
            raise ValueError("you already have %s called '%s' (%s). Change it with: set %s field=value  (or add --again for a second one)"
                             % (kind, fields[0][1], same[0], same[0]))
        ent = next(e for e in ["%s:%s" % (kind, slug)] + ["%s:%s-%d" % (kind, slug, n) for n in range(2, 999)] if e not in have)
        page, held = save(d, [(ent, "kind", kind)] + [(ent, a, v) for a, v in fields])
        print("added %s" % ent)
    elif cmd == "set" and args:
        page, held = save(d, [(args[0], a, v) for a, v in pairs(args[1:])])
    elif cmd == "link" and len(args) == 3:
        page, held = save(d, link_facts(*args))
    elif cmd == "take" and args:
        if not os.path.isfile(args[0]):
            raise ValueError("no file %s" % args[0])
        if "--mine" in flags and "--ai" in flags:
            raise ValueError("choose only one source for these rows")
        ai, name = "--ai" in flags, os.path.basename(args[0])
        rows = [r for r in rowapp.read_csv(args[0]) if (r.get("entity") or "").strip()]
        page, held = save(d, [(r["entity"].strip(), r["attr"].strip(), r["value"]) for r in rows],
                          *(("typed by me", "supplied") if "--mine" in flags else
                            ("AI helper (%s)" % name, "inferred") if ai else (name, "observed")))
        print("%d rows taken%s" % (len(rows), ": all proposed until you approve them" if ai else ""))
    elif cmd == "approve" and args:
        facts = proposed(build(d)[1], args[0])
        if not facts:
            raise ValueError("nothing is proposed about %s" % args[0])
        page, held = save(d, facts, "approved by me")
        print("approved %d rows about %s" % (len(facts), args[0]))
    elif cmd == "tailor":
        wrote = tailor(d, args[0] if args else None)
        print("%d documents in %s" % (len(wrote), os.path.dirname(wrote[0])))
        return 0
    elif cmd == "brief":
        print("brief written: %s\nGive it to any AI, save its CSV answer, then: dossier.py take ANSWER.csv --ai" %
              brief(d, args[0] if args else None))
        return 0
    elif cmd == "scaffold" and args:
        page, parts = scaffold(d, args[0])
        print("A starter app with these parts: %s.\nIts folder holds a README with what you got and what to do next: %s" % (
            ", ".join(parts) or "a plain list", os.path.join(os.path.dirname(os.path.dirname(page)), "README.md")))
    else:
        print(__doc__)
        return 0 if cmd in ("", "help") else 2
    for h in held:
        print("HELD  " + explain(h))
    print("page: %s" % page)
    return 1 if held else 0


if __name__ == "__main__":
    try:
        rc = main(sys.argv[1:])
    except ValueError as e:
        print("dossier: %s" % e, file=sys.stderr)
        sys.exit(2)   # 0 saved; 1 saved with something held; 2 nothing happened, and why
    except (Exception, SystemExit) as e:   # anything else is a failure too, never mistaken for "saved"
        print("dossier: something went wrong and nothing was saved: %s" % (e if isinstance(e, SystemExit) else
                                                                           "%s: %s" % (type(e).__name__, e)), file=sys.stderr)
        sys.exit(3)
    sys.exit(rc)
