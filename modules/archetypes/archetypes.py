"""Archetypes: self pools any model can wear. Rows are the source; this file only reads them.

    python archetypes.py check          # rules in rows/checks.csv
    python archetypes.py card ARCHETYPE # S0 card any host loads (stdout)
    python archetypes.py default        # the default-voice card used as a trial baseline
    python archetypes.py duos SET       # ordered duos of a set in rows/sets.csv (lead,second)
    python archetypes.py duo LEAD SECOND TASKFILE  # one-agent duo packet (lead turn then second turn)
"""
import csv, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows"
HOMES = HERE.parent / "switchboard" / "communities" / "rows" / "homes.csv"
# Words that would bind an archetype to a host. Kept here and in checks.csv A5's text.
HOST_WORDS = re.compile(r"\b(claude|gpt|chatgpt|codex|gemini|antigravity|llama|qwen|mistral|gemma|deepseek|"
                        r"opus|sonnet|haiku|fable|ollama|beast|anthropic|openai|google)\b", re.I)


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
    for b in bad:
        print("FAIL", b)
    print(f"{len(arch)} archetypes, {len(rows('checks.csv'))} checks, {len(bad)} failures")
    return 1 if bad else 0


def card(name):
    a = {r["archetype"]: r for r in rows("archetypes.csv")}[name]
    return (f"You are wearing the archetype {a['archetype'].title()} ({a['human_archetype']}).\n"
            f"Character people know: {a['human_basis']}.\n"
            f"Role people staff: {a['role']}. {a['role_basis']}.\n"
            f"Your question: {a['question']}\n"
            f"When the work is outside your field, ask: {a['off_field_move']}\n"
            f"Your blind spot: {a['blind_spot']}. Your one refusal: {a['refusal']}.\n"
            f"Answer as this archetype: give the points your lens sees, most important first.")


def duos(set_name):
    members = {r["set"]: r["members"].split() for r in rows("sets.csv")}[set_name]
    return [(a, b) for a in members for b in members if a != b]


def duo_packet(lead, second, task):
    proto = {r["step"]: r["does"] for r in rows("duo-protocol.csv")}
    return (f"You will play two archetypes in turn on one task.\n\nTURN 1 (lead). {card(lead)}\nDo: {proto['1']}.\n\n"
            f"TURN 2 (second). {card(second)}\nDo: {proto['2']}.\n\n"
            "Write TURN 1 under a heading 'Lead', then TURN 2 under 'Final'. Only 'Final' is scored, at most 4 points, one line each.\n\n"
            f"TASK:\n{task}")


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
    elif cmd == "default":
        print(DEFAULT)
