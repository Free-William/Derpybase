# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The RPG demo (Will, 2026-12-17/18): a rules helper and a companion who talks, on human-made work we can credit.

Rules: the Ironsworn SRD by Shawn Tomkin (CC BY 4.0, https://www.ironswornrpg.com). World: The Wind in the
Willows by Kenneth Grahame (1908, public domain, https://www.gutenberg.org/ebooks/289). Both are packs that load only
when an ask needs them. Writes findings/rpg-demo.md. Deterministic: the dice are in the ask, no model is called."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import derpish as dl  # noqa: E402
import compile as cc  # noqa: E402
import clauses  # noqa: E402

RULES, WORLD = "games/ironsworn", "games/river bank"
ASKS = [
    ("Ratty, I want to row across the river tonight to find Badger's house in the Wild Wood. "
     "I rolled a 5 on the action die, my edge is 2, and the challenge dice show 3 and 8.",
     "the Wild Wood", {"action die": 5, "stat": 2, "adds": 0, "challenge one": 3, "challenge two": 8}),
    ("Ratty, let's take the boat down the River to Toad Hall for lunch.", "Toad Hall", None),
    ("I try again with Ratty helping, he adds 1. Action die 4, edge 2, challenge dice 7 and 7.",
     "the Wild Wood", {"action die": 4, "stat": 2, "adds": 1, "challenge one": 7, "challenge two": 7}),
]


def demo():
    base = dl.Language()
    L = ["# The RPG demo: a rules helper and a riverbank companion", "",
         "**Rules:** the [Ironsworn SRD](https://www.ironswornrpg.com) by **Shawn Tomkin**, the free game of perilous "
         "quests (CC BY 4.0). Every rule here is his, put into Derpish rows. This demo is not affiliated with or endorsed by him.",
         "**World:** *[The Wind in the Willows](https://www.gutenberg.org/ebooks/289)* by **Kenneth Grahame** (1908, "
         "public domain): the River Bank, the Wild Wood, Ratty, Mole, Badger and Toad.", "",
         "Two helpers, one table: the **rules helper** reads the dice in plain Derpish, and **Ratty**, a companion who "
         "talks, says the same rows in his own voice. Neither pack is loaded until an ask needs it.", ""]
    T = base
    for n, (ask, place, roll) in enumerate(ASKS, 1):
        T, added, _ = dl.pull_in(T, ask)
        L += ["## %d. \"%s\"" % (n, ask), ""]
        L += ["**Packs pulled in:** %s" % (", ".join(added) if added else "none new (already loaded)"), ""]
        L += ["**The ask, in pieces:** " + " / ".join("[%d] %s" % (i, p) for i, p in enumerate(clauses.pieces(ask), 1)), ""]
        risky = dl.run(T, "is risky", WORLD, {"place": place})
        L += ["**In the world:** is %s risky? %s." % (place, "yes, so it means facing danger" if risky else "no: no roll needed"), ""]
        if risky:
            L += ["**Ratty, before the roll:** %s" % dl.skin(T, "ratty", ["*answer* is yes: %s is risky." % place])[0], ""]
        if not risky:
            said = dl.skin(T, "ratty", ["*answer* is no: %s is safe, no dice." % place])[0]
            L += ["**Ratty says:** %s" % said, ""]
            continue
        steps = dl.render_steps(T, "action roll", RULES, "little")
        trace = []
        out = dl.run(T, "face danger", RULES, {"roll": roll}, trace)
        rolled = dl.run(T, "action roll", RULES, {"roll": roll})
        match = dl.run(T, "is a match", RULES, {"roll": roll})
        L += ["**The rules helper thinks** (`action roll`, in Derpish):", "", "```"] + steps + ["```", ""]
        L += ["**It works out:** " + "; ".join("*%s* = %s" % (s, {True: "yes", False: "no"}.get(v, v)) for p, s, v in trace if p == "action roll"), ""]
        L += ["**Rules helper:** *answer* is \"%s\"%s. Face Danger says: %s." % (
            rolled, ", and the challenge dice match, so a twist is coming" if match else "", out), ""]
        said = dl.skin(T, "ratty", ["*answer* is \"%s\"%s: %s." % (rolled, " and a twist" if match else "", out)])[0]
        L += ["**Ratty says:** %s" % said, ""]
    L += ["## The code the words write", "", "The rules helper's `action roll`, written out from the same rows:", "",
          "```python", cc.to_python(T, "action roll", RULES).rstrip(), "```", "",
          "## Credits", "",
          "- **Shawn Tomkin**, *Ironsworn* (Tomkin Press). The SRD is CC BY 4.0: [ironswornrpg.com](https://www.ironswornrpg.com). "
          "Rules used: the action roll, matches, Face Danger, companions.",
          "- **Kenneth Grahame**, *The Wind in the Willows* (1908), public domain: [Project Gutenberg](https://www.gutenberg.org/ebooks/289).",
          "- The Rat's voice here is ours, written to be warm and plain. His words in the book are Grahame's.",
          "- No pictures yet: E. H. Shepard's 1931 drawings for the book are not public domain everywhere, so we left them "
          "out rather than guess. A thumbnail goes here once we find one that is free to share.",
          "- Checked before use: no controversy found for either creator that fails the Mister Rogers test."]
    open(os.path.join(HERE, "rpg-demo.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    return L


if __name__ == "__main__":
    print("\n".join(demo()))
