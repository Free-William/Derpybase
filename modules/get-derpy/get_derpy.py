#!/usr/bin/env python3
"""Get Derpy: the page an agent follows when its person says "read this and get Derpy for me".

Everything that matters is a row (rows/):
  steps.csv     the page itself, step by step, with {placeholders} for the tables below
  now.csv       the habits an agent turns on in the session, with no install
  agents.csv    the kinds of agent, and which options each can reach
  plans.csv     the kinds of cloud AI plan, and which options each makes worth leaning on
  promises.csv  what AI was first promised to be, kept sincerely: what each means for the person, how you keep it
  explore.csv   things to try and help make better (Groovy, Studio's rooms, row apps...), each with a link
  probes.csv    read-only commands that find memory, graphics, disk and what's installed, per OS
  options.csv   every way to get more Derpy: what it's good for, what it needs, what it asks, its status
  hardware.csv  memory bands -> local models and the options that fit

The code only folds rows into GET-DERPY.md and runs the probe rows; it holds no advice of its own.

  python get_derpy.py build             write GET-DERPY.md at the top of the repository
  python get_derpy.py check             links resolve, ids match, bands are contiguous, the page is fresh
  python get_derpy.py detect [--json]   run this OS's probes and print the band and options that fit

Stdlib only.
"""
import argparse
import csv
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
REPO = os.path.dirname(os.path.dirname(HERE))
PAGE = os.path.join(REPO, "GET-DERPY.md")
NEEDS = {"any", "chat", "shell"}
GATES = os.path.join(REPO, "modules", "process-log", "rows", "gates.csv")  # one source for the team and Get Derpy


def gate_rows(folder=None):
    """The gate items any agent can use (for=anyone), from the process log's gates.csv (or a test folder's copy)."""
    path = os.path.join(folder, "gates.csv") if folder and os.path.exists(os.path.join(folder, "gates.csv")) else GATES
    with open(path, encoding="utf-8", newline="") as fh:
        return [g for g in csv.DictReader(fh) if g.get("for") == "anyone"]


def rows(name, folder=None):
    with open(os.path.join(folder or ROWS, name + ".csv"), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def cell(text):
    return (text or "").replace("|", "\\|").replace("\n", " ")


def table(head, body):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(cell(c) for c in r) + " |" for r in body]
    return "\n".join(out)


def link(target):
    if not target:
        return ""
    if target.startswith("http"):
        return "<%s>" % target
    return "[`%s`](%s)" % (target.split("#")[0], target)


def render(folder=None):
    get = lambda n: rows(n, folder)
    now, agents, plans, probes, options, hardware, steps, promises, explore = (
        get(n) for n in ("now", "agents", "plans", "probes", "options", "hardware", "steps", "promises", "explore"))
    names = {o["id"]: o["option"] for o in options}
    gates = gate_rows(folder)
    parts = {
        "gates": "\n".join(
            ["**Before you begin:**"] + ["- %s" % g["item"] for g in gates if g["gate"] == "begin"]
            + ["", "**After each step, before the next** (in your own notes):"]
            + ["- %s" % g["item"] for g in gates if g["gate"] == "step"]
            + ["", "**Before you call it done** (in your own notes; only the result and anything skipped, changed or held go in your reply):"]
            + ["- %s" % g["item"] for g in gates if g["gate"] == "finish"]),
        "now": table(["", "Habit", "What you do", "What your person gets"],
                     [[r["id"], "**%s**" % r["habit"], r["what_you_do"], r["what_the_person_gets"]] for r in now]),
        "agents": table(["", "You are", "Looks like", "You can", "Options you can reach", "Say to your person"],
                        [[r["id"], "**%s**" % r["kind"], r["looks_like"], r["can"], r["can_reach"],
                          r["say_to_the_person"]] for r in agents]),
        "promises": table(["", "The promise", "What it means for them", "How you keep it"],
                          [[r["id"], "**%s**" % r["promise"], r["what_it_means_for_them"], r["how_you_keep_it"]]
                           for r in promises]),
        "explore": table(["", "Try", "What it is", "Try this", "Help make it better"],
                         [[r["id"], "**[%s](%s)**" % (r["thing"], r["link"]), r["what_it_is"], r["try_this"],
                           r["help_make_it_better"]] for r in explore]),
        "plans": table(["", "Their plan", "What it changes", "Lean on"],
                       [[r["id"], "**%s**" % r["plan"], r["what_it_changes"],
                         ", ".join("%s %s" % (i, names.get(i, "?")) for i in split(r["lean_on"]))] for r in plans]),
        "probes": table(["", "Finds", "Windows", "Mac", "Linux", "Read it as"],
                        [[r["id"], r["finds"], "`%s`" % r["windows"], "`%s`" % r["mac"], "`%s`" % r["linux"],
                          r["read_it_as"]] for r in probes]),
        "options_table": table(["", "Option", "Needs", "Costs", "Status"],
                               [[o["id"], "**%s**" % o["option"],
                                 {"any": "any AI", "chat": "a chat app", "shell": "an agent with a shell"}[o["needs_agent"]]
                                 + ("" if o["needs_hardware"] == "none" else "; " + o["needs_hardware"]),
                                 o["cost"], o["status"]] for o in options]),
        "options": "\n\n".join(
            "**%s. %s.** %s\n\n- *Good for:* %s\n- *Asks them:* %s\n- *How:* %s\n- *More:* %s"
            % (o["id"], o["option"], o["what_it_is"], o["good_for"], o["the_ask"], o["how"], link(o["more"]))
            for o in options),
        "hardware": table(["", "Memory", "Local models", "What to expect", "Options that fit"],
                          [[h["id"], band(h), h["local_models"], h["what_to_expect"],
                            ", ".join("%s %s" % (i, names.get(i, "?")) for i in split(h["suggest"]))]
                           for h in hardware]),
    }
    out = ["# Get Derpy", "",
           "<!-- Drawn from modules/get-derpy/rows by get_derpy.py build. Change the rows and rerun; "
           "don't edit this file. -->", ""]
    for s in steps:
        body = s["body"].format(**parts)
        out += ([body, ""] if s["n"] == "0" else ["## %s. %s" % (s["n"], s["title"]), "", body, ""])
    return "\n".join(out).rstrip() + "\n"


def band(h):
    a, b = h["memory_gb_from"], h["memory_gb_to"]
    return "%s GB or more" % a if not b else ("under %s GB" % b if a == "0" else "%s to %s GB" % (a, b))


def split(text):
    return [t.strip().split(" ")[0] for t in (text or "").split(",") if t.strip()]


def problems(folder=None, page=PAGE):
    get = lambda n: rows(n, folder)
    errs = []
    options = get("options")
    ids = {o["id"] for o in options}
    for o in options:
        if o["needs_agent"] not in NEEDS:
            errs.append("%s: needs_agent %r is not one of %s" % (o["id"], o["needs_agent"], sorted(NEEDS)))
        for col in ("what_it_is", "good_for", "the_ask", "how", "status"):
            if not o[col].strip():
                errs.append("%s: %s is empty; every option says what it's good for, what it asks and its status"
                            % (o["id"], col))
    for name, col in (("hardware", "suggest"), ("agents", "can_reach"), ("plans", "lean_on")):
        for r in get(name):
            if r[col].strip() == "all":
                continue
            for i in split(r[col]):
                if i not in ids:
                    errs.append("%s.csv %s: %s names option %s, which options.csv doesn't have" % (name, r["id"], col, i))
    hw = get("hardware")
    for prev, nxt in zip(hw, hw[1:]):
        if prev["memory_gb_to"] != nxt["memory_gb_from"]:
            errs.append("hardware.csv: %s ends at %s but %s starts at %s" % (prev["id"], prev["memory_gb_to"],
                                                                             nxt["id"], nxt["memory_gb_from"]))
    if hw and (hw[0]["memory_gb_from"] != "0" or hw[-1]["memory_gb_to"]):
        errs.append("hardware.csv: the bands must start at 0 and the last must be open-ended")
    paths = [(o["id"], o["more"]) for o in options] + [(n["id"], n["source"]) for n in get("now")]
    paths += [(e["id"], e["link"]) for e in get("explore")]
    paths += [(o["id"], o["how"]) for o in options if re.match(r"^[\w./-]+\.(md|csv|py)$", o["how"])]
    for rid, p in paths:
        if p and not p.startswith("http") and not os.path.exists(os.path.join(REPO, p.split("#")[0])):
            errs.append("%s: %s isn't in the repository" % (rid, p))
    for pr in get("probes"):
        for key in ("windows", "mac", "linux"):
            try:
                argv_of(pr[key])
            except ValueError:
                errs.append("probes.csv %s: the %s probe needs a shell (; & | < >); probes run as argv lists" % (pr["id"], key))
    for s in get("steps"):
        try:
            s["body"].format(gates="", now="", agents="", plans="", promises="", explore="", probes="", options_table="", options="", hardware="")
        except (KeyError, IndexError) as e:
            errs.append("steps.csv %s: unknown placeholder %s" % (s["n"], e))
    if page and folder is None:
        have = open(page, encoding="utf-8").read() if os.path.exists(page) else ""
        if have != render():
            errs.append("GET-DERPY.md is stale or hand-edited: run python modules/get-derpy/get_derpy.py build")
    return errs


def os_key():
    s = platform.system()
    return {"Windows": "windows", "Darwin": "mac"}.get(s, "linux")


SHELL_OPS = set(";&|<>")
CMD_META = set('"&|<>^%!;()\r\n\x00\x1a')   # what cmd.exe acts on, even inside a quoted argument (CG-05)
CTRL_FORBID = set("\r\n\x00")


def _is_cmd_wrapper(exe):
    """True when exe (or its symlink target, ignoring NTFS :stream suffixes and trailing dots/spaces) is .cmd/.bat."""
    candidates = [exe]
    try:
        real = os.path.realpath(exe)
        if real and real != exe:
            candidates.append(real)
    except OSError:
        pass
    for c in candidates:
        base = os.path.basename(c)
        streamless = base.split(":", 1)[0]
        if streamless.rstrip(" .").lower().endswith((".cmd", ".bat")):
            return True
    return False


def argv_of(cmd):
    """A probe row as an argv list: words split like a POSIX shell would (quotes kept together, ~ expanded), but no
    shell ever runs it, so a row may not use ; && || | < > or embedded CR/LF/NUL (AG-P0-9d, CG-05)."""
    if any(ch in CTRL_FORBID for ch in (cmd or "")):
        raise ValueError("holds a line break or NUL (%r)" % cmd)
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|<>")
    lex.whitespace_split = True
    words = list(lex)
    if not words or any(w and set(w) <= SHELL_OPS for w in words):
        raise ValueError("needs a shell (%s)" % cmd)
    return [os.path.expanduser(w) if w.startswith("~") else w for w in words]


def run(cmd, timeout=20):
    try:
        argv = argv_of(cmd)
    except ValueError as e:
        return "refused: %s" % e
    exe = shutil.which(argv[0])   # Windows: finds derpy.cmd / wsl.exe on PATH without cmd.exe
    if not exe:
        # never hand an unresolved name to CreateProcess: Windows drops trailing dots and spaces ("x.cmd.") and
        # would then start a .cmd through cmd.exe with arguments the check below never saw (PR 178 review)
        return "not found (%s)" % argv[0]
    if _is_cmd_wrapper(exe) and any(set(w) & CMD_META for w in [exe] + argv[1:]):
        # Windows starts a .cmd/.bat through cmd.exe even without shell=True, and cmd.exe reads these inside quotes
        return "refused: an argument to %s holds a character cmd.exe would act on" % os.path.basename(exe)
    try:
        p = subprocess.run([exe] + argv[1:], capture_output=True, text=True, timeout=timeout)
        return (p.stdout or p.stderr or "").strip()
    except (OSError, subprocess.SubprocessError) as e:
        return "not found (%s)" % e.__class__.__name__


def memory_gb(text, key):
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text or "")]
    if not nums:
        return None
    n = nums[0]
    return round(n / 2 ** 30) if key == "mac" else round(n / 2 ** 20) if key == "linux" else round(n)


def fits(gb, hardware):
    for h in hardware:
        lo, hi = float(h["memory_gb_from"]), h["memory_gb_to"]
        if gb >= lo and (not hi or gb < float(hi)):
            return h
    return None


def detect():
    key = os_key()
    found = {p["id"]: {"finds": p["finds"], "ran": p[key], "printed": run(p[key])[:400]} for p in rows("probes")}
    gb = memory_gb(found.get("P1", {}).get("printed"), key)
    h = fits(gb, rows("hardware")) if gb is not None else None
    return {"os": key, "memory_gb": gb, "band": h and h["id"], "local_models": h and h["local_models"],
            "options": split(h["suggest"]) if h else [], "probes": found}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    sub.add_parser("check")
    d = sub.add_parser("detect")
    d.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        with open(PAGE, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(render())
        print("wrote", os.path.relpath(PAGE, REPO))
    elif a.cmd == "check":
        errs = problems()
        for e in errs:
            print("FAIL", e)
        print("get-derpy check:", "all good" if not errs else "%d problem(s)" % len(errs))
        return 1 if errs else 0
    else:
        r = detect()
        if a.json:
            print(json.dumps(r, indent=2))
        else:
            for p in r["probes"].values():
                print("%-34s %s" % (p["finds"], p["printed"].splitlines()[-1] if p["printed"] else "(nothing)"))
            print()
            print("memory band:", r["band"] or "unknown", "| local models:", r["local_models"] or "see hardware.csv")
            print("options that fit this computer: O1-O4 (no install) always;", ", ".join(r["options"]) or "nothing more until memory is known")
    return 0


if __name__ == "__main__":
    sys.exit(main())
