"""Archetypes: self pools any model can wear. Rows are the source; this file only reads them.

    python archetypes.py check          # rules in rows/checks.csv
    python archetypes.py card ARCHETYPE # S0 card any host loads (stdout)
    python archetypes.py default        # the default-voice card used as a trial baseline
    python archetypes.py duos SET       # ordered duos of a set in rows/sets.csv (lead,second)
    python archetypes.py duo LEAD SECOND TASKFILE  # one-agent duo packet (lead turn then second turn)
    python archetypes.py chain [--annotate] [--cap N] A B [C ...] TASKFILE  # any chain; the last writes the final
    python archetypes.py arms SET       # writes out/similarity-SET.csv and out/arms-SET.csv from rows
"""
import csv, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows"
HOMES = HERE.parent / "switchboard" / "communities" / "rows" / "homes.csv"
# Words that would bind an archetype to a host. Kept here and in checks.csv A5's text.
# Prefixes, no closing \b, so tags like gemma4:26b, qwen3.5 and gpt4o are caught too.
HOST_WORDS = re.compile(r"\b(claude|gpt|chatgpt|codex|gemini|antigravity|llama|qwen|mistral|gemma|deepseek|grok|copilot|"
                        r"opus|sonnet|haiku|fable|ollama|beast|anthropic|openai|google)", re.I)


def rows(name):
    with open(ROWS / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check():
    arch, axes, uses, tiers = rows("archetypes.csv"), rows("axes.csv"), rows("uses.csv"), rows("tiers.csv")
    with open(HOMES, newline="", encoding="utf-8") as f:
        homes = {r["home"] for r in csv.DictReader(f)}
    bad = []
    for a in arch:
        if a["home"] not in homes:
            bad.append(f"A1 {a['archetype']}: home {a['home']} not in homes.csv")
        if not a["off_field_move"].strip().endswith("?"):
            bad.append(f"A4 {a['archetype']}: off_field_move is not a question")
        for k, v in a.items():
            if HOST_WORDS.search(v or ""):
                bad.append(f"A5 {a['archetype']}.{k} names a host: {HOST_WORDS.search(v).group(0)}")
    for col in ("lens", "human_archetype", "role"):
        seen = [a[col] for a in arch]
        for v in {x for x in seen if seen.count(x) > 1}:
            bad.append(f"A2 two archetypes share {col}={v}")
    kinds = [a["friction_kind"] for a in arch]
    if set(kinds) - {"joker", "validator"} or min(kinds.count("joker"), kinds.count("validator")) < 2:
        bad.append("A3 friction kinds must be joker/validator, each at least twice")
    axis_ids = {x["axis"] for x in axes}
    for u in uses:
        if u["axis"] not in axis_ids:
            bad.append(f"A6 use {u['use']}: axis {u['axis']} unknown")
    budgets = [int(t["budget_kb"]) for t in tiers]
    if budgets != sorted(set(budgets)):
        bad.append("A7 tier budgets must strictly grow")
    for r in rows("sets.csv"):
        m = r["members"].split()
        if len(set(m)) != len(m):
            bad.append(f"A9 set {r['set']} repeats a member")
        if set(m) - {a["archetype"] for a in arch}:
            bad.append(f"A9 set {r['set']} names an unknown archetype")
    lock = rows("lock.csv")
    for name, ids in (("archetypes.csv", [a["archetype"] for a in arch]), ("lock.csv", [r["archetype"] for r in lock])):
        for v in sorted({x for x in ids if ids.count(x) > 1}):
            bad.append(f"A11 {name} lists {v} more than once")
    for r in lock:
        if r["status"] not in ("locked", "folded"):
            bad.append(f"A11 lock.csv {r['archetype']}: status {r['status']!r} is not locked or folded")
    for r in rows("folds.csv"):
        want = "chosen" if r["in_set"] == "six" else "not-chosen"
        if r["status"] != want:
            bad.append(f"A11 folds.csv {r['archetype']}/{r['in_set']}: status {r['status']!r}, want {want} after the six-lock")
    if sorted(r["archetype"] for r in lock) != sorted(a["archetype"] for a in arch):
        bad.append("A8 lock.csv must cover every archetype exactly once")
    six = {r["set"]: set(r["members"].split()) for r in rows("sets.csv")}.get("six", set())
    if {r["archetype"] for r in lock if r["status"] == "locked"} != six:
        bad.append("A8 locked archetypes must equal the six-set")
    for r in lock:
        if r["status"] == "folded" and "into" not in r["note"]:
            bad.append(f"A8 folded {r['archetype']} must say where it went")
    live = {r["archetype"] for r in lock if r["status"] == "locked"}
    for r in rows("idle.csv"):
        for col in ("in_field", "joker_off_field", "validator_off_field"):
            for n in (x.strip() for x in r[col].split(",") if x.strip()):
                if n not in live:
                    bad.append(f"A10 idle {r['task_kind']}.{col} names {n}, which is not a locked archetype")
    for b in bad:
        print("FAIL", b)
    print(f"{len(arch)} archetypes, {len(rows('checks.csv'))} checks, {len(bad)} failures")
    return 1 if bad else 0


def locked():
    """Live archetypes after the 2026-12-29 lock, in rows order."""
    live = {r["archetype"] for r in rows("lock.csv") if r["status"] == "locked"}
    return [a for a in rows("archetypes.csv") if a["archetype"] in live]


def card(name):
    a = {r["archetype"]: r for r in rows("archetypes.csv")}[name]
    return (f"You are wearing the archetype {a['archetype'].title()} ({a['human_archetype']}).\n"
            f"Character people know: {a['human_basis']}.\n"
            f"Role people staff: {a['role']}. {a['role_basis']}.\n"
            f"Your question: {a['question']}\n"
            f"When the work is outside your field, ask: {a['off_field_move']}\n"
            f"Your blind spot: {a['blind_spot']}. Your one refusal: {a['refusal']}.\n"
            f"Answer as this archetype: give the points your lens sees, most important first.")


def members_of(set_name):
    members = {r["set"]: r["members"].split() for r in rows("sets.csv")}[set_name]
    if len(set(members)) != len(members):
        raise ValueError(f"set {set_name} repeats a member: {members}")
    return members


def duos(set_name):
    members = members_of(set_name)
    return [(a, b) for a in members for b in members if a != b]


def duo_packet(lead, second, task):
    return chain_packet([lead, second], task)


def chain_packet(names, task, annotate=False, cap=4):
    """One agent plays each card in turn; the last writes the final (at most `cap` points).
    With annotate, no turn replaces or deletes: dropped points become saved options (P72)."""
    proto = {r["step"]: r["does"] for r in rows("duo-protocol.csv")}
    parts = [f"You will play {len(names)} archetypes in turn on one task."]
    for i, n in enumerate(names):
        last = i == len(names) - 1
        if i == 0:
            does = proto["1"].replace("up to 4", f"up to {cap}")
        elif annotate:
            does = proto["annotate-final" if last else "annotate-middle"]
        elif last:
            does = proto["2"].replace("the lead's points", "the points so far").replace("final 4", f"final {cap}")
        else:
            does = f"Wearing its own card, reads the points so far and adds or replaces up to {cap} points from its own lens"
        head = "Final" if last else ("Lead" if i == 0 else f"Turn {i + 1}")
        parts.append(f"TURN {i + 1} ({head}). {card(n)}\nDo: {does}.")
    parts.append(f"Write each turn under its heading (Lead, Turn 2, ..., Final). Only 'Final' is scored, "
                 f"at most {cap} points, one line each." + (" After the Final, list 'Saved options': every earlier point "
                 "not in the Final, one line each." if annotate else ""))
    parts.append(f"TASK: Review the pull request below.\n{task}" if task.startswith("# PR") else f"TASK:\n{task}")
    return "\n\n".join(parts)


def pass_packet(n, kin, task):
    """Packet for one pass of the three-pass chain, framed as ticket workflow
    (rows/three-pass.csv, rows/three-pass-frame.csv). kin 'plain' means no card."""
    r = {x["pass"]: x for x in rows("three-pass.csv")}[str(n)]
    frame = {x["part"]: x["text"] for x in rows("three-pass-frame.csv")}
    kinds = "; ".join(f"{k['step_kind']} ({k['form']})" for k in rows("human-side.csv") if k["gets_human_side"] == "yes")
    frame["human"] = frame["human"].format(kinds=kinds)
    who = (DEFAULT if n > 1 else "You are a careful, experienced analyst working this ticket.") if kin == "plain" else card(kin)
    return "\n\n".join([frame["opening"], f"TICKET STAGE {n} of 3: {r['name']}.", who,
                         f"Read: {r['reads']}.", f"Do: {r['does']}.", f"Log and deliver: {r['writes']}.",
                         frame["log"], frame["human"], frame["handoff"],
                         f"Why this stage exists: {r['why']}.", f"TICKET:\n{task}"])


WORD = re.compile(r"[a-z]+")
STOP = set("a an the and or of to in on it its is what who how does do can we this that with for from by as be at "
           "if one me you your their they them there people person thing things".split())


def _words(text):
    return {w for w in WORD.findall(text.lower()) if w not in STOP and len(w) > 2}


def similarity():
    arch = rows("archetypes.csv")
    feats = rows("similarity.csv")
    out = {}
    for a in arch:
        for b in arch:
            if a["archetype"] >= b["archetype"]:
                continue
            score = total = 0.0
            for f in feats:
                w = float(f["weight"]); total += w
                if f["how"].startswith("same"):
                    score += w * (a[f["column"]] == b[f["column"]])
                else:
                    x, y = _words(a[f["column"]]), _words(b[f["column"]])
                    score += w * (len(x & y) / len(x | y) if x | y else 0)
            out[(a["archetype"], b["archetype"])] = out[(b["archetype"], a["archetype"])] = round(score / total, 3)
    return out


def arms(set_name):
    members = members_of(set_name)
    sim = similarity()
    s = lambda a, b: sim[(a, b)]
    built = [("duo", a, b, "") for a, b in duos(set_name)]
    from itertools import combinations
    if len(members) >= 3:
        best = max(combinations(members, 3), key=lambda t: s(t[0], t[1]) + s(t[0], t[2]) + s(t[1], t[2]))
        built.append(("similar-triple", *sorted(best, key=lambda m: -sum(s(m, o) for o in best if o != m)), ))
        for p in (members if len(members) >= 4 else []):   # with three, every triple is the whole set
            near = sorted((o for o in members if o != p), key=lambda o: (-s(p, o), o))
            built.append(("similar-triple", p, near[0], near[1]))
            built.append(("different-triple", p, near[-2], near[-1]))
    if {"ember", "bramble"} <= set(members):   # the phased chain needs its framer and its returning joker
        phased = ["ember"] + [m for m in ("bramble", "skye", "chorus", "wick", "rivet", "patch") if m in members] + ["bramble"]
        built += [("phased", *phased), ("phased-annotate", *phased)]
    if "ember" in members:
        built += [("duo-plus-hearth", a, b, "ember") for a, b in duos(set_name) if "ember" not in (a, b)]
    seen, arm_rows = set(), []
    for arm, *names in built:
        key = (arm, tuple(n for n in names if n))
        if key not in seen:
            seen.add(key); arm_rows.append(key)
    return sim, members, arm_rows


DEFAULT = ("You are a careful, experienced reviewer. Give the points you see, most important first.")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        sys.exit(check())
    if cmd == "card":
        print(card(sys.argv[2]))
    elif cmd == "duos":
        for a, b in duos(sys.argv[2]):
            print(f"{a},{b}")
    elif cmd == "duo":
        print(duo_packet(sys.argv[2], sys.argv[3], Path(sys.argv[4]).read_text(encoding="utf-8")))
    elif cmd == "chain":
        args, cap, annotate = sys.argv[2:], 4, False
        if "--cap" in args:
            k = args.index("--cap"); cap = int(args[k + 1]); del args[k:k + 2]
        if "--annotate" in args:
            annotate = True; args = [x for x in args if x != "--annotate"]
        if len(args) < 2:
            sys.exit("usage: chain [--annotate] [--cap N] A [B ...] TASKFILE")
        print(chain_packet(args[:-1], Path(args[-1]).read_text(encoding="utf-8"), annotate, cap))
    elif cmd == "pass":
        if len(sys.argv) != 5:
            sys.exit("usage: pass N KIN|plain TASKFILE")
        print(pass_packet(int(sys.argv[2]), sys.argv[3], Path(sys.argv[4]).read_text(encoding="utf-8")))
    elif cmd == "arms":
        sim, members, arm_rows = arms(sys.argv[2])
        outd = HERE / "out"; outd.mkdir(exist_ok=True)
        with open(outd / f"similarity-{sys.argv[2]}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["a", "b", "similarity"])
            for a in sorted(members):
                for b in sorted(members):
                    if a < b:
                        w.writerow([a, b, sim[(a, b)]])
        with open(outd / f"arms-{sys.argv[2]}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["arm", "chain"])
            for arm, names in arm_rows:
                w.writerow([arm, " ".join(names)])
        from collections import Counter
        print(dict(Counter(a for a, _ in arm_rows)))
    elif cmd == "default":
        print(DEFAULT)
