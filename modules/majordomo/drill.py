"""B25. Run from a checkout. All state and roles are disposable."""
import csv
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from time import perf_counter_ns

import majordomo
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "installer"))
import connect


def check(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def run(root):
    now = 1_800_000_000
    path = root / "drill.db"
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow("event state holder cp gen db_us list_us banner_us file_us".split())
    with closing(majordomo.Majordomo(path, "derpy", lambda: now)) as writer, \
            closing(majordomo.Majordomo(path, "derpy")) as reader:
        def step(actor, event, state, holder, expected_cp, phrase, **fields):
            role = {"owner": "owner", "monitor:derpy": "monitor"}.get(actor, "worker")
            cmd = dict(sender=actor, event=event, duty="drill", cmd_id=event, **fields)
            receipt = writer.apply(cmd, role, "SIMULATED")
            start = perf_counter_ns()
            times = []

            def sample(valid):
                times.append((perf_counter_ns() - start) // 1000)
                check(valid, (event, times))

            def matches(row):
                return (row["state"], row["holder"], row["cp"], row["gen"]) == (
                    state, holder, expected_cp, receipt["gen"])

            check(matches(receipt), receipt)
            sample(matches(reader.duty("drill")))
            sample(matches(list(reader.duties())[0]))
            lines = reader.banner()
            sample(len(lines) == 1 and phrase in lines[0] if phrase else not lines)
            if event == "handback":
                old = (root / "majordomo-banner.md").read_text("utf-8")
                check("codex finishes" in old, "expected previous snapshot before refresh")
            connect.majordomo_banner(reader, root)
            saved = (root / "majordomo-banner.md").read_text("utf-8")
            sample((phrase or "every duty is with its designated lead.") in saved)
            output.writerow([event, state, holder, expected_cp, receipt["gen"], *times])
            return str(receipt["gen"]), cmd

        lead, _ = step("owner", "appoint", "active", "claude", 0, "", lead="claude", task_class="review")
        step("claude", "checkpoint", "active", "claude", 3, "", ticket=lead, cp="3")
        monitor = "monitor:derpy"
        step(monitor, "lost", "waiting", "", 3, "claude stopped", reason="exhausted", allowance="claude-weekly")
        cover, _ = step(monitor, "offer", "offered", "codex", 3, "to codex", to="codex")
        step("codex", "accept", "accepted", "codex", 3, "codex accepted", ticket=cover)
        step("codex", "load", "loaded", "codex", 3, "codex loaded", ticket=cover)
        _, finish = step("codex", "progress", "covering", "codex", 4, "codex resumed", ticket=cover, cp="4")
        now += 1201
        step(monitor, "available", "returning", "codex", 4, "codex finishes")
        step("claude", "handback", "active", "claude", 4, "", ticket=cover)
        check(writer.apply(finish, "worker", "SIMULATED")["duplicate"], "lost receipt")
        for actor, ticket in [("claude", lead), ("codex", cover)]:
            try:
                writer.apply(dict(finish, sender=actor, ticket=ticket, cmd_id="late"), "worker", "SIMULATED")
            except majordomo.Refused as exc:
                check(exc.code == "stale_generation", exc.code)
            else:
                raise RuntimeError("accepted old ticket")
        events = reader.db.execute("select sender from event where event='progress'").fetchall()
        check([r[0] for r in events] == ["codex"], "completion count")
        check(reader.duty("drill")["cp"] == 4 and reader.duty("drill")["holder"] == "claude", "return")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
        run(Path(tmp))
