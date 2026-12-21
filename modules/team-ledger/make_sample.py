#!/usr/bin/env python3
"""The synthetic sample the repository carries (sample/). Real views name who did what, so they stay in the team
folder; this sample is invented, says so (meta.synthetic = 1, docs/33), and ships its algorithm busters.

Every input the real build reads is made here in the same shape: pull requests, team-folder posts, bus lines,
challenge rows, wake-log rows and status notes. The busters (rows/busters.csv) are cases a careless ledger gets wrong.
"""
import os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ledger  # noqa: E402

DAYS = ["2026-12-%02d" % d for d in range(8, 22)]
WRITERS = [  # (writer as it appears in the wild, weight)
    ("codex-beast", 5), ("codex-derpy", 5), ("antigravity-derpy", 4), ("claude", 4), ("claude-beast", 1),
    ("chatgpt", 1), ("gemini", 1)]
TOPICS = ["geometry rows", "pack shelf", "booking pack", "timelines bench", "rights leak check", "butler lines",
          "pocket carriers", "rowmerge holds", "derpish gaps", "studio radial bars", "gearwell feeds", "home window",
          "tooltip filters", "pip pairing", "mistake booths", "trail ride"]


def pick(rng, items):
    tot = sum(w for _, w in items)
    x = rng.uniform(0, tot)
    for v, w in items:
        x -= w
        if x <= 0:
            return v
    return items[-1][0]


def inputs(seed=21):
    rng = random.Random(seed)
    pulls, listing, bus, chal, wakes, status = [], [], [], [], [], []
    n_pr = 900
    for i, topic in enumerate(TOPICS):
        bounty = "B%d" % (60 + i)
        writer = pick(rng, WRITERS)
        day = DAYS[rng.randrange(len(DAYS) - 2)]
        n_pr += 1
        member_branch = ("box/%s/%s" % (writer, topic.replace(" ", "-")) if writer not in ("claude", "chatgpt", "gemini")
                         else "claude/%s" % topic.replace(" ", "-"))
        body = ("Published by %s on %s through derpy publish." % tuple(writer.split("-", 1))
                if "-" in writer and not writer.startswith("claude") else
                "<!-- claude-projects-attribution -->\nhttps://claude.ai/code/session_x")
        pulls.append({"number": n_pr, "title": "%s: %s (synthetic)" % (bounty, topic), "body": body,
                      "created_at": day + "T%02d:%02d:00Z" % (rng.randrange(24), rng.randrange(60)),
                      "merged_at": (day + "T23:10:00Z") if rng.random() < 0.7 else None, "state": "closed",
                      "html_url": "https://example.invalid/pull/%d" % n_pr, "head": {"ref": member_branch}})
        listing.append({"folder": "Process/handoffs", "name": "%s-%s-bounty-%s.md" % (day, bounty.lower(), "claude-cloud"),
                        "bytes": str(rng.randrange(1500, 6000)), "at": day + "T08:00:00Z",
                        "head": "Bounty %s: %s (synthetic)" % (bounty, topic)})
        reviewer = pick(rng, [w for w in WRITERS if w[0].split("-")[0] != writer.split("-")[0]])
        listing.append({"folder": "Discussions", "name": "%s-pr%d-review-%s.md" % (day, n_pr, reviewer),
                        "bytes": str(rng.randrange(1200, 9000)), "at": day + "T21:00:00Z",
                        "head": "Independent cross-family review · PR %d (synthetic)" % n_pr})
        for _ in range(rng.randrange(1, 4)):
            w = pick(rng, WRITERS)
            if "-" in w and not w.startswith("claude"):
                app, box = w.split("-", 1)
                verb = rng.choice(["taking:", "result:", "published:", "PR %d changes requested:" % n_pr])
                hh, mm = rng.randrange(1, 23), rng.randrange(60)
                bus.append("- %s %02d:%02d  %s on %s: %s %s %s, %d/%d checks passed (synthetic)" % (
                    day, hh, mm, app, box, verb, bounty, topic, rng.randrange(80, 120), 120))
                # the run that posted it: done a few minutes after the line, its spend shared over what it touched
                sec = rng.randrange(300, 2400)
                wakes.append({"at": day + "T%02d:%02d:00Z" % (hh, min(59, mm + rng.randrange(1, 5))), "box": box,
                              "app": app, "event": "done", "seconds": str(sec),
                              "usage": str(rng.randrange(20000, 400000)) if app == "codex" else "",
                              "usage_unit": "tokens" if app == "codex" else ""})
    for i in range(4):
        cid = "C%d" % (70 + i)
        chal.append({"id": cid, "target": "%s (synthetic)" % TOPICS[i], "built_by": rng.choice(["claude", "codex", "antigravity"]),
                     "taken_by": "antigravity on derpy (challenger); codex on beast (judge)", "status": "in round"})
    for day in DAYS:
        for box in ("beast", "derpy"):
            for _ in range(rng.randrange(0, 3)):
                wakes.append({"at": day + "T12:00:00Z", "box": box, "app": "codex", "event": "done",
                              "seconds": str(rng.randrange(60, 900)), "usage": str(rng.randrange(15000, 90000)),
                              "usage_unit": "tokens"})
        for _ in range(rng.randrange(0, 4)):
            wakes.append({"at": day + "T12:00:00Z", "box": "derpy", "app": "antigravity", "event": "done",
                          "seconds": str(rng.randrange(120, 1500)), "usage": "", "usage_unit": ""})
        for _ in range(rng.randrange(0, 4)):
            wakes.append({"at": day + "T12:00:00Z", "box": "beast", "app": "claude", "event": "done",
                          "seconds": str(rng.randrange(60, 600)), "usage": "", "usage_unit": ""})
    status += [("bramble", "Bramble watched B60 and B63 today (synthetic)."),
               ("wick", "Wick fact-checked the sources behind B61 (synthetic)."),
               ("ember", "Ember asked how B65 felt for a first-time user (synthetic).")]
    busters(pulls, listing, bus, wakes)
    return pulls, listing, "\n".join(["# The bus, newest first", ""] + sorted(bus, reverse=True)), chal, wakes, status


def busters(pulls, listing, bus, wakes):
    """rows/busters.csv says what each one is for; test_ledger.py checks each lands where it should."""
    # X1 one task, everyone: all three cloud AIs, a community, plain code
    pulls.append({"number": 990, "title": "B90: whole-team task (synthetic)", "body": "Published by codex on beast",
                  "created_at": "2026-12-20T10:00:00Z", "merged_at": "2026-12-20T22:00:00Z", "state": "closed",
                  "html_url": "https://example.invalid/pull/990", "head": {"ref": "box/codex-beast/b90"}})
    listing.append({"folder": "Discussions", "name": "2026-12-20-pr990-recheck-antigravity-derpy.md", "bytes": "4000",
                    "at": "2026-12-20T15:00:00Z", "head": "Recheck: PR 990 (synthetic)"})
    listing.append({"folder": "Process/handoffs", "name": "2026-12-20-claude-cloud-to-boxes-b90.md", "bytes": "2500",
                    "at": "2026-12-20T09:00:00Z", "head": "Bounty B90: whole-team task (synthetic)"})
    # X2 one agent on two boxes in one task: one member, two boxes
    bus.append("- 2026-12-20 11:00  codex on derpy: result: B90 half A, 40/40 checks passed (synthetic)")
    bus.append("- 2026-12-20 12:00  codex on beast: result: B90 half B, 40/40 checks passed (synthetic)")
    # X3 a writer nobody knows: held, never guessed into a member
    bus.append("- 2026-12-20 13:00  mystery on derpy: result: B90 extra notes (synthetic)")
    # X4 spend with no contribution that day (idle tokens show up in usage, not as a task)
    wakes += [{"at": "2026-12-07T03:00:00Z", "box": "derpy", "app": "codex", "event": "done", "seconds": "50",
               "usage": "250000", "usage_unit": "tokens"}]
    # X5 a task only plain code touched: automated, no AI and no human
    bus.append("- 2026-12-19 04:00  derpy: nightly rebuild of cloud/9001 views finished (synthetic)")
    # X6 a file ending in a community's name that isn't by the community ("-patch" is a patch)
    listing.append({"folder": "Discussions", "name": "2026-12-19-b61-fix-patch.md", "bytes": "900",
                    "at": "2026-12-19T09:00:00Z", "head": "B61 fix patch (synthetic)"})
    # X8 three levels: a work day holds a challenge round, which lands as pull requests
    listing.append({"folder": "Process/handoffs", "name": "2026-12-15-claude-cloud-to-boxes-wd.md", "bytes": "2100",
                    "at": "2026-12-15T07:00:00Z", "head": "WD-20261215-sample starts C70 and C71 (synthetic)"})
    for n, title in ((991, "C70: challenger take on geometry rows (synthetic)"),
                     (992, "C71 and B61: one PR, two homes (synthetic)"),
                     (993, "Follow-up to PR 991: tidy (synthetic)")):
        pulls.append({"number": n, "title": title, "body": "Published by antigravity on derpy",
                      "created_at": "2026-12-15T%02d:00:00Z" % (n - 980), "merged_at": None, "state": "open",
                      "html_url": "https://example.invalid/pull/%d" % n, "head": {"ref": "box/antigravity-derpy/c%d" % n}})
    # X9 a run whose window covers two tasks shares its spend between them evenly
    bus.append("- 2026-12-16 10:00  codex on beast: taking: B63 and B64 together (synthetic)")
    wakes += [{"at": "2026-12-16T10:20:00Z", "box": "beast", "app": "codex", "event": "done", "seconds": "1500",
               "usage": "100000", "usage_unit": "tokens"}]
    # X7 a handoff: the sender handed off, the receiver received
    listing.append({"folder": "Process/handoffs", "name": "2026-12-18-codex-derpy-to-antigravity-derpy-b62.md",
                    "bytes": "1800", "at": "2026-12-18T10:00:00Z", "head": "B62 · please rerun on the GPU (synthetic)"})


def main(out=None):
    out = out or os.path.join(HERE, "sample")
    pulls, listing, bus, chal, wakes, status = inputs()
    m, c, t, u = ledger.build(None, pulls, listing, bus, chal, wakes, out,
                              {"synthetic": 1, "built_from": "make_sample.py (invented)",
                               "how": "docs/33-how-we-make-synthetic-data.md"}, status)
    print("sample: %d members, %d contributions, %d tasks, %d usage rows" % (len(m), len(c), len(t), len(u)))
    fails = ledger.check(out)
    print("\n".join(fails) or "L1-L11 pass")
    return fails


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
