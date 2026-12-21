"""Derpish gap speedrun (Will, 2026-12-19): predict the asks people will bring a few hops out, seal what we expect
Derpish to keep and lose, then let models of several families find out.

Three legs per model family, each blind to the others:
  forward  the model writes an ask as Derpish steps (core + High words only), with `missing: ...` lines for what it
           can't say. It never sees the categories or the predictions.
  back     a model of ANOTHER family reads only the steps (missing lines stripped) and writes the ask back in English.
           What it can't recover is what got lost going through Derpish.
  judge    a third reader marks each meaning element of the original ask kept or lost in the back-reading.

  python3 gaps.py seal                         # pins rows/categories.csv, tree.csv, elements.csv (rows/seals.csv)
  python3 gaps.py forward > runs/forward-prompts.csv
  python3 gaps.py back runs/<fam>/forward.csv > runs/<fam>/back-prompts.csv   # model,node,reply in; read by other family
  python3 gaps.py judge runs/<fam>/back.csv > runs/<fam>/judge-prompts.csv
  python3 gaps.py score runs/<fam>                                            # forward.csv + judge.csv -> results
Reply files are CSV: model,node,reply (judge replies: one line per element, "e<n>: kept|lost").
"""

import csv
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.environ.get("GAPS_ROWS") or os.path.join(HERE, "rows")  # GAPS_ROWS: a fresh sealed ask set, e.g. asks/codex-beast/rows
sys.path.insert(0, os.environ.get("DERPISH_DIR") or os.path.join(HERE, "..", "..", "derpish"))  # DERPISH_DIR: test another branch's words
import derpish as dl  # noqa: E402

SEALED = ("categories.csv", "tree.csv", "elements.csv")


def _csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def rows(name):
    return _csv(os.path.join(ROWS, name))


def digest():
    h = hashlib.sha256()
    for n in SEALED:
        with open(os.path.join(ROWS, n), "rb") as f:
            h.update(n.encode() + b"\0" + f.read().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


def check_seal():
    s = rows("seals.csv")
    if not s:
        raise SystemExit("not sealed yet: run gaps.py seal before any model sees a prompt")
    if s[-1]["sha256"] != digest():
        raise SystemExit("sealed rows changed after sealing (seal %s); predictions must not move" % s[-1]["sha256"][:12])
    return s[-1]


def seal(at):
    p = os.path.join(ROWS, "seals.csv")
    new = not os.path.exists(p)
    with open(p, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["at", "files", "sha256"])
        w.writerow([at, "|".join(SEALED), digest()])


def words():
    """(word, line) for the prompt. GAPS_REGISTER=butler (PR 619) shows each word's butler line plus its example."""
    T = dl.Language()
    rows = dl._csv("words.csv", T.rows)
    drop = os.environ.get("GAPS_DROP", "")  # GAPS_DROP: a file of words (one per line) to leave out, for shrink runs
    if drop:
        cut = {l.strip() for l in open(drop, encoding="utf-8") if l.strip() and not l.startswith("#")}
        rows = [r for r in rows if r["word"] not in cut]
    if os.environ.get("GAPS_REGISTER") == "butler":
        v = getattr(T, "voices", {})
        return [(r["word"], "%s  e.g. %s" % (v.get(("butler", r["word"]), r)["says"], r["example"])) for r in rows]
    return [(r["word"], r["says"]) for r in rows]


def habit_lines():
    """GAPS_HABITS=all or a comma list (reason,doer,...): writer habit lines from rows/habits.csv (PR 611), one arm per
    habit so each line keeps earning its place."""
    want = os.environ.get("GAPS_HABITS", "").strip()
    if not want:
        return ""
    rows = dl.habits()
    keep = [r for r in rows if want == "all" or r["habit"] in [w.strip() for w in want.split(",")]]
    if want != "all" and len(keep) != len([w for w in want.split(",") if w.strip()]):
        raise SystemExit("unknown habit in GAPS_HABITS=%s (have: %s)" % (want, ", ".join(r["habit"] for r in rows)))
    return "\n\nHow to write it:\n" + "\n".join("- " + r["says"] for r in keep)


def forward_prompt(ask, wl):
    return ("You write Derpish: a plain-English language of steps. Write the request below as Derpish steps, one per "
            "line, as word(input; input). Use ONLY the words in this list. An input is a name, a quoted value, a "
            "number, or an earlier step written #1, #2 ... Never invent a word. If any part of the request can't be "
            "said with these words, add a line `missing: <that part, in plain English>` for it.\n\nWords:\n%s\n\n"
            "Request: %s" % ("\n".join("- %s: %s" % w for w in wl), ask)).replace("\n\nRequest: ", habit_lines() + "\n\nRequest: ", 1)


def back_prompt(steps):
    return ("Someone wrote a request as these steps. Using ONLY what the steps say, write the request back as one or "
            "two plain English sentences, the way the person probably said it. Don't add anything the steps don't "
            "say.\n\nSteps:\n%s" % steps)


def judge_prompt(ask, back, els):
    return ("Original request: %s\n\nA reader saw only a rewritten version and restated it as:\n%s\n\nFor each point "
            "of the original below, answer kept if the restatement carries that point (same meaning, any wording) or "
            "lost if it is missing or changed. One line each, as e1: kept\n\n%s"
            % (ask, back, "\n".join("e%s: %s" % (e["e"], e["element"]) for e in els)))


STEP = re.compile(r"^\s*(?:\d+[.)]\s*)?(?:#\d+\s*[:=]?\s*)?([a-z][a-z ]*?)\s*\((.*)\)\s*$")


def split_reply(text):
    """(steps, missing, other) lines of a forward reply."""
    steps, missing, other = [], [], []
    for l in text.replace("`", "").splitlines():
        s = l.strip().lstrip("-* ").strip()
        if not s:
            continue
        if s.lower().startswith("missing"):
            missing.append(s.split(":", 1)[-1].strip())
        elif STEP.match(s.lower()):
            steps.append(s)
        else:
            other.append(s)
    return steps, missing, other


def invented(steps, known):
    return [m.group(1) for m in (STEP.match(s.lower()) for s in steps) if m and m.group(1).strip() not in known]


def _write(out):
    if out:
        w = csv.DictWriter(sys.stdout, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)


def main(argv):
    cmd = argv[1]
    if cmd == "seal":
        import datetime
        seal(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        print(digest())
        return
    check_seal()
    tree = {r["node"]: r for r in rows("tree.csv")}
    els = {}
    for e in rows("elements.csv"):
        els.setdefault(e["node"], []).append(e)
    if cmd == "forward":
        wl = words()
        _write([{"node": n, "prompt": forward_prompt(t["ask"], wl)} for n, t in tree.items()])
    elif cmd == "back":
        out = []
        for r in _csv(argv[2]):
            steps, _, other = split_reply(r["reply"])
            # a model that writes steps in its own shape (word: filled says line) is still read; only missing lines are cut
            out.append({"from_model": r["model"], "node": r["node"],
                        "prompt": back_prompt("\n".join(steps or other) or "(no steps)")})
        _write(out)
    elif cmd == "judge":
        _write([{"from_model": r["model"], "node": r["node"],
                 "prompt": judge_prompt(tree[r["node"]]["ask"], r["reply"], els[r["node"]])} for r in _csv(argv[2])])
    elif cmd == "batch":
        # one file for a whole leg, so a big ask set fits one reader: python3 gaps.py batch forward|back|judge [csv]
        leg = argv[2]
        if leg == "forward":
            wl = words()
            body = forward_prompt("(see the numbered list below)", wl).rsplit("Request:", 1)[0]
            items = ["[%s] %s" % (n, t["ask"]) for n, t in tree.items()]
            print(body + "Answer EACH numbered request below on its own, as if it were the only one.\n\n" + "\n".join(items))
        else:
            for r in _csv(argv[3]):
                if leg == "back":
                    steps, _, other = split_reply(r["reply"])
                    print("### %s | %s\n%s\n" % (r["model"], r["node"], "\n".join(steps or other) or "(no steps)"))
                else:
                    print("### %s | %s\nOriginal: %s\nRestated: %s\nPoints:\n%s\n" % (
                        r["model"], r["node"], tree[r["node"]]["ask"], r["reply"],
                        "\n".join("e%s: %s" % (e["e"], e["element"]) for e in els[r["node"]])))
    elif cmd == "score":
        score(argv[2], tree, els)


def score(d, tree, els):
    known = {w for w, _ in words()}
    cats = {c["cat"]: c for c in rows("categories.csv")}
    fwd = {(r["model"], r["node"]): r["reply"] for r in _csv(os.path.join(d, "forward.csv"))}
    judged = {}
    for r in _csv(os.path.join(d, "judge.csv")):
        for m in re.finditer(r"e(\d+)\s*[:=-]\s*(kept|lost)", r["reply"].lower()):
            judged[(r["model"], r["node"], m.group(1))] = m.group(2)
    out = []
    for (model, node), reply in sorted(fwd.items()):
        steps, missing, other = split_reply(reply)
        inv = invented(steps, known)
        for e in els[node]:
            got = judged.get((model, node, e["e"]))
            if not got:
                continue
            obs = "K" if got == "kept" else "L"
            flagged = any(_overlap(e["element"], m) for m in missing)
            out.append({"model": model, "node": node, "e": e["e"], "cat": e["cat"],
                        "category": cats[e["cat"]]["category"], "element": e["element"], "predict": e["predict"],
                        "observed": obs, "mismatch": "yes" if obs != e["predict"] else "",
                        "loss": "" if obs == "K" else ("flagged" if flagged or (missing and not steps) else "silent"),
                        "steps": len(steps), "missing_lines": len(missing), "invented": "|".join(inv)})
    w = csv.DictWriter(open(os.path.join(d, "results.csv"), "w", encoding="utf-8", newline=""),
                       fieldnames=list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(out)
    by = {}
    for r in out:
        t = by.setdefault(r["cat"], [0, 0, 0, 0])
        t[0] += 1
        t[1] += r["observed"] == "L"
        t[2] += r["loss"] == "silent"
        t[3] += bool(r["mismatch"])
    print("cat  category                         n  lost silent mismatch")
    for c, (n, lost, silent, mm) in sorted(by.items()):
        print("%-4s %-32s %3d %4d %6d %8d" % (c, cats[c]["category"][:32], n, lost, silent, mm))


def _overlap(a, b):
    stop = {"the", "a", "an", "is", "it", "of", "to", "and", "or", "in", "on", "for", "each", "be", "are", "when", "that"}
    wa = {w for w in re.findall(r"[a-z0-9]+", a.lower()) if w not in stop and len(w) > 2}
    wb = {w for w in re.findall(r"[a-z0-9]+", b.lower()) if w not in stop and len(w) > 2}
    return len(wa & wb) >= 2 or (len(wa & wb) == 1 and len(wa) <= 3)


if __name__ == "__main__":
    main(sys.argv)
