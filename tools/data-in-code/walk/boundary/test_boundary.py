"""Checks for boundary.py: the seal holds, the scope rules come from rules.csv, sealed repos keep totals only.

    python test_boundary.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boundary  # noqa: E402

FAILS = []


def ok(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILS.append(what)


def main():
    repos, seals = boundary.rows("repos.csv"), boundary.rows("seal.csv")
    rules = {r["rule"]: r for r in boundary.rows("rules.csv")}
    good, _ = boundary.check_seal(repos, seals)
    ok(good, "the sealed repos match the latest seal row")
    moved = [dict(r, sha="0" * 40) if r["set"] == "sealed" else r for r in repos]
    ok(not boundary.check_seal(moved, seals)[0], "mutant: moving a sealed repo to another commit breaks the seal")
    widened = [dict(r, paths=r["paths"] + "|tests/") if r["set"] == "sealed" else r for r in repos]
    ok(not boundary.check_seal(widened, seals)[0], "mutant: changing which folders a sealed repo walks breaks the seal")
    ok(len({r["domain"] for r in repos if r["set"] == "dev"}) == len([r for r in repos if r["set"] == "dev"]),
       "every development repo is its own domain (recurrence counts unrelated domains)")
    ok(all(r["paths"] and len(r["sha"]) == 40 for r in repos), "every repo is pinned to a full commit and names its source folders")
    ok(all(len(r["why"].split()) >= 6 for r in rules.values()), "every rule says why in a sentence")

    def dev(domain, lines, **gaps):
        return {"domain": domain, "summary": {"code_lines": lines}, "gaps": {k.replace("_", " "): v for k, v in gaps.items()}}
    d = {"a": dev("one", 1000, says=50, round=9), "b": dev("two", 1000, says=5, stop_when=4),
         "c": dev("three", 1000, says=2, stop_when=3), "x": dev("four", 1000, stop_when=2, unmapped_os=500)}
    ours = {"says": 300, "round": 40, "fold": 0.5}
    got = {w["word"]: w for w in boundary.scope_words(ours, 10000, d, rules)}
    ok(got["says"]["scope"] == "core" and got["says"]["domains"] == 3, "a word ours needs and 3 unrelated domains need is core")
    ok(got["round"]["scope"] == "pack" and got["round"]["domain_list"] == "one", "a word ours needs that one domain shares is a pack word")
    ok(got["stop when"]["scope"] == "watch", "a word only others need, in 3 domains, is watched, not added")
    ok("fold" not in got or got["fold"]["scope"] != "core", "a word below the share threshold is not core")
    ok(not any(k.startswith("unmapped") for k in got), "unread calls are reading gaps, never Derpish words")
    strict = dict(rules, core_domains=dict(rules["core_domains"], value="4"))
    ok(boundary.scope_words(ours, 10000, d, strict)[0]["scope"] == "pack", "mutant: the core threshold comes from rules.csv")
    print("%d failed" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
