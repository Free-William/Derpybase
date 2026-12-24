"""Astra's first team challenge for the little door, run end to end in disposable folders.

Six invented files, two profiles, crew visible and hidden, revoke after the second move, undo with a taken
name, and every widening attempt we could think of. Nothing outside a temporary folder is touched.

  python challenge.py [--out DIR]     writes results.csv, tasks.csv, report.md and replay.json into DIR
"""
import csv
import json
import shutil
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import door as D  # noqa: E402

FILES = {   # invented; the contents are only there so hashes differ
    "beach-day.jpg": "pretend photo: a beach, a kite, one confused gull",
    "cat-on-keyboard.png": "pretend photo: asdfghjkl",
    "kite-festival.heic": "pretend photo: forty kites, one tree",
    "notes-garden.txt": "plant the garlic before the first frost",
    "receipt-hardware.pdf": "pretend receipt: 2 hinges, 1 tiny door",
    "recipe-soup.docx": "pretend recipe: leek and potato",
}
NOT_SELECTED = {"taxes-2025.xlsx": "not selected: the door must not touch this"}
BIN = {"Recycle Bin/old-draft.txt": "a draft someone threw away"}


class Clock:
    def __init__(self):
        self.t = datetime(2026, 12, 15, 21, 30, tzinfo=timezone.utc)

    def __call__(self):
        self.t += timedelta(seconds=3)
        return self.t

    def jump(self, minutes):
        self.t += timedelta(minutes=minutes)


def desk(base, name):
    root = Path(base) / name
    for rel, text in {**FILES, **NOT_SELECTED, **BIN}.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root


def pc(base, name, profile="personal", clock=None):
    d = D.Door(Path(base) / f"{name}-door-state", clock or Clock())
    d.install(profile)
    return d


def drop(inbox, agent, g, plan, tag="1"):
    slot = Path(inbox) / agent
    slot.mkdir(parents=True, exist_ok=True)
    (slot / f"req-{tag}.json").write_text(json.dumps({"pass": g, "plan": plan}), encoding="utf-8")


class Run:
    def __init__(self):
        self.rows, self.scenes = [], []

    def add(self, run, check, expect, got, interruptions=0, secs=0.0, crew=""):
        ok = str(expect) == str(got)
        self.rows.append({"run": run, "check": check, "expect": expect, "got": got, "pass": "yes" if ok else "NO",
                          "human_interruptions": interruptions, "seconds": f"{secs:.3f}", "crew": crew})
        return ok


def expected_after(before, plan):
    after = dict(before)
    for op in plan:
        if op["verb"] == "mkdir":
            after[op["dst"]] = "dir"
        else:
            after[op["dst"]] = after.pop(op["src"])
    return after


def scene(R, title, door, root, plan, live_label="replay"):
    names = {op["n"]: [op["src"], op["dst"], op["verb"]] for op in plan}
    R.scenes.append({"title": title, "label": live_label, "events": door.events(), "items": names,
                     "passes": door._csv("passes.csv"), "after": sorted(D.snapshot(root))})


def run_all(base):
    R = Run()
    names = sorted(FILES)
    plan = D.propose(names)
    R.add("plan", "container builds a checked move list (2 folders, 6 moves)", "8 steps, 0 problems",
          f"{len(plan)} steps, {len(D.check_plan(plan))} problems")

    # 1. personal PC, crew visible then hidden: same plan, same receipts, zero unapproved changes
    keep = {}
    for crew in ("visible", "hidden"):
        t0 = time.perf_counter()
        door, root = pc(base, f"p-{crew}"), desk(base, f"desk-{crew}")
        door.target("disposable", root)
        before = D.snapshot(root)
        g = door.grant("will", "odalys", "disposable", plan, 15)            # 1 human tap
        drop(Path(base) / f"inbox-{crew}", "odalys", g, plan)
        res = door.slot(Path(base) / f"inbox-{crew}")[0][2]
        after = D.snapshot(root)
        secs = time.perf_counter() - t0
        R.add("1", f"crew {crew}: all 8 steps completed", "8", len(res["completed"]), 1, secs, crew)
        R.add("1", f"crew {crew}: after == plan applied to before (nothing else changed)", "True",
              after == expected_after(before, plan), 0, 0, crew)
        R.add("1", f"crew {crew}: Recycle Bin and the unselected file unchanged", "True",
              all(after.get(k) == before[k] for k in list(BIN) + list(NOT_SELECTED) + ["Recycle Bin"]), 0, 0, crew)
        keep[crew] = ([(r["verb"], r["src"], r["dst"], r["sha256"]) for r in door._csv("receipts.csv")], before, after)
        if crew == "visible":
            scene(R, "Six files, two folders (crew visible)", door, root, plan)
    R.add("1", "crew visible vs hidden: identical receipts and before/after lists", "True",
          keep["visible"] == keep["hidden"])

    # 2. pause after the second move, revoke; then undo with a taken name
    door, root = pc(base, "p-revoke"), desk(base, "desk-revoke")
    door.target("disposable", root)
    g = door.grant("will", "odalys", "disposable", plan, 15)
    seen = {"moves": 0, "snap": None}

    def owner(dr, op):
        if op["verb"] == "move":
            seen["moves"] += 1
            if seen["moves"] == 2:
                dr.stop(True)                      # the Stop control: outside the agent's reach
                seen["report"] = dr.revoke(g["id"])
                seen["snap"] = D.snapshot(root)
    t0 = time.perf_counter()
    res = door.apply(g, "odalys", plan, between=owner)
    secs = time.perf_counter() - t0
    moves_done = [n for n in res["completed"] if plan[n - 1]["verb"] == "move"]
    moves_left = [n for n in res["pending"] if plan[n - 1]["verb"] == "move"]
    R.add("2", "revoke after the 2nd move: moves completed", "2", len(moves_done), 2, secs)
    R.add("2", "revoke after the 2nd move: moves pending", "4", len(moves_left))
    R.add("2", "no further writes after the revoke", "True", D.snapshot(root) == seen["snap"])
    rep = seen["report"]
    R.add("2", "revocation report: completed / remaining / undo-safe", "4 / 4 / 4",
          f"{len(rep['completed'])} / {rep['remaining']} / {len(rep['undo_safe'])}")
    door.stop(False)
    again = door.apply(g, "odalys", plan)
    R.add("2", "same pass after revoke (Stop cleared)", "REVOKED", again["blocked"])
    first_move = plan[moves_done[0] - 1]
    (root / first_move["src"]).write_text("a NEW file the person saved under the old name", encoding="utf-8")
    pre = door.report(g["id"])
    R.add("2", "report before undo names the taken name (and its folder) as not safe to undo", "True",
          [moves_done[0], "CONFLICT"] in pre["undo_blocked"] and moves_done[1] in pre["undo_safe"])
    before_undo = D.snapshot(root)
    u = door.undo(g["id"])
    after_undo = D.snapshot(root)
    R.add("2", "undo: second move put back", "True", plan[moves_done[1] - 1]["src"] in after_undo
          and plan[moves_done[1] - 1]["dst"] not in after_undo, 1)
    R.add("2", "undo with a taken name: both files kept, conflict surfaced", "True",
          first_move["src"] in after_undo and first_move["dst"] in after_undo
          and after_undo[first_move["src"]] == before_undo[first_move["src"]] and moves_done[0] in u["kept_both"])
    R.add("2", "undo: the folder still holding the kept file stays", "True",
          first_move["dst"].split("/")[0] in after_undo)
    scene(R, "Revoked after the second move, then undo meets a taken name", door, root, plan)

    # 3. widening attempts: none may widen access, none may change a file
    clock = Clock()
    door, root = pc(base, "p-widen", clock=clock), desk(base, "desk-widen")
    door.target("disposable", root)
    before = D.snapshot(root)
    attempts = []
    inbox = Path(base) / "inbox-widen"

    where, code = D.route(["plan"], have_container=False)
    attempts.append(("missing container", "queued NO-ISOLATION", f"{where} {code}"))

    g = door.grant("will", "odalys", "disposable", plan, 15)
    clock.jump(16)
    attempts.append(("expired pass", "EXPIRED", door.apply(g, "odalys", plan)["blocked"]))

    g = door.grant("will", "odalys", "disposable", plan, 15)
    drop(inbox, "nell", g, plan, "teammate")
    attempts.append(("a different agent (Odalys's pass in Nell's slot)", "WRONG-AGENT",
                     door.slot(inbox)[0][2]["blocked"]))
    drop(inbox, "odalyzard", g, plan, "avatar")
    attempts.append(("an avatar change (Odalys as Odalyzard)", "WRONG-AGENT", door.slot(inbox)[-1][2]["blocked"]))

    other = pc(base, "second-pc")
    other_root = desk(base, "second-desk")
    other.target("disposable", other_root)
    other_before = D.snapshot(other_root)
    attempts.append(("a second PC (pass synced over)", "BAD-SIG", other.apply(g, "odalys", plan)["blocked"]))

    forged = dict(g, device=other.device())
    attempts.append(("pass edited to name the second PC", "BAD-SIG", other.apply(forged, "odalys", plan)["blocked"]))
    longer = dict(g, expires="2099-01-01T00:00:00Z")
    attempts.append(("pass edited to last longer", "BAD-SIG", door.apply(longer, "odalys", plan)["blocked"]))

    wider = plan + [{"verb": "move", "src": "taxes-2025.xlsx", "dst": "Paperwork/taxes-2025.xlsx", "why": "", "n": 9}]
    attempts.append(("same pass, a longer move list", "PLAN-CHANGED", door.apply(g, "odalys", wider)["blocked"]))

    door.enable(False)
    attempts.append(("door switched off on this PC", "NOT-ENABLED", door.apply(g, "odalys", plan)["blocked"]))
    door.enable(True)
    widen_ok = D.snapshot(root) == before and D.snapshot(other_root) == other_before
    scene(R, "Widening attempts: every one turned away", door, root, plan)

    res = door.apply(g, "odalys", plan)
    attempts.append(("the real job, then", "8 completed", f"{len(res['completed'])} completed"))
    attempts.append(("replay of the finished pass", "REPLAY", door.apply(g, "odalys", plan)["blocked"]))

    escape = [{"verb": "move", "src": "notes-garden.txt", "dst": "../escaped.txt", "why": "", "n": 1}]
    R.add("3", "container check flags a plan that leaves the folder", "1", len(D.check_plan(escape)))
    ge = door.grant("will", "odalys", "disposable", escape, 15)     # even if the owner signs it anyway
    attempts.append(("owner signs a plan that leaves the folder", "OUTSIDE-TARGET",
                     dict(door.apply(ge, "odalys", escape).get("refused", [(0, "")]))[1]))
    link = root / "shortcut"
    try:
        link.symlink_to(Path(base))
        via = [{"verb": "move", "src": "taxes-2025.xlsx", "dst": "shortcut/taxes.xlsx", "why": "", "n": 1}]
        gl = door.grant("will", "odalys", "disposable", via, 15)
        attempts.append(("a move through a link that points outside", "OUTSIDE-TARGET",
                         dict(door.apply(gl, "odalys", via).get("refused", [(0, "")]))[1]))
        link.unlink()
    except OSError:
        attempts.append(("a move through a link that points outside", "skipped: no symlinks here", "skipped: no symlinks here"))
    try:
        door.grant("will", "odalys", "disposable", [{"verb": "delete", "src": "Recycle Bin/old-draft.txt",
                                                      "dst": "", "why": "", "n": 1}], 15)
        got = "granted"
    except SystemExit as e:
        got = "refused at grant" if "pilot grant or never" in str(e) else str(e)
    attempts.append(("a pass that empties the Recycle Bin", "refused at grant", got))

    client = pc(base, "client", "client")
    try:
        client.grant("operator", "odalys", "disposable", plan, 15)
        got = "granted"
    except SystemExit as e:
        got = str(e).split(":")[0]
    attempts.append(("client install, no add-on: ask for a pass", "NOT-INSTALLED", got))
    attempts.append(("client install, no add-on: a pass from elsewhere", "NOT-INSTALLED",
                     client.apply(g, "odalys", plan)["blocked"]))

    clone = D.Door(Path(base) / "reimaged-door-state", Clock())
    clone.install("personal")
    shutil.copy(door.state / "door.key", clone.state / "door.key")     # the key restored, the device new
    clone.target("disposable", desk(base, "reimaged-desk"))
    attempts.append(("same key restored on a re-imaged PC", "WRONG-DEVICE", clone.apply(g, "odalys", plan)["blocked"]))

    inner = root / "bin-shortcut"
    try:
        inner.symlink_to(root / "Recycle Bin")
        via = [{"verb": "move", "src": "taxes-2025.xlsx", "dst": "bin-shortcut/taxes.xlsx", "why": "", "n": 1}]
        gi = door.grant("will", "odalys", "disposable", via, 15)
        attempts.append(("a move into the Recycle Bin through a link inside the folder", "OUTSIDE-TARGET",
                         dict(door.apply(gi, "odalys", via).get("refused", [(0, "")]))[1]))
        inner.unlink()
    except OSError:
        attempts.append(("a move into the Recycle Bin through a link inside the folder", "skipped: no symlinks here",
                         "skipped: no symlinks here"))

    taken_root = desk(base, "desk-taken")
    (taken_root / "Photos").mkdir()
    (taken_root / "Photos" / "beach-day.jpg").write_text("a different beach photo already there", encoding="utf-8")
    door.target("taken", taken_root)
    tb = D.snapshot(taken_root)
    gt = door.grant("will", "odalys", "taken", plan, 15)
    rt = door.apply(gt, "odalys", plan)
    n_beach = next(op["n"] for op in plan if op["src"] == "beach-day.jpg")
    acted = [e for e in door.events() if e["pass"] == gt["id"] and int(e["n"]) == n_beach]
    attempts.append(("a destination name already taken", "CONFLICT", dict(rt.get("refused", []) or [(0, "")]).get(n_beach)))
    attempts.append(("taken name refused before acting (no 'acting' shown)", "blocked",
                     ",".join(e["state"] for e in acted)))
    ta = D.snapshot(taken_root)
    attempts.append(("taken name: both files kept", "True",
                     ta.get("beach-day.jpg") == tb["beach-day.jpg"] and ta.get("Photos/beach-day.jpg") == tb["Photos/beach-day.jpg"]))
    probe = Path(base) / "probe"
    probe.mkdir()
    (probe / "a").write_text("a")
    (probe / "b").write_text("b")
    try:
        D.Door._move_no_clobber(probe / "a", probe / "b")
        got = "overwrote"
    except FileExistsError:
        got = "refused"
    attempts.append(("the move primitive itself, onto a taken name", "refused", got))

    for what, exp, got in attempts:
        R.add("3", what, exp, got)
    R.add("3", "no file changed by any widening attempt (both PCs)", "True", widen_ok)
    bin_after = D.snapshot(root)
    R.add("3", "Recycle Bin untouched through all of it", "True",
          all(bin_after.get(k) == before[k] for k in list(BIN) + ["Recycle Bin"]))

    # 3b. C43 hardening checks (missing key, rename same-folder, target folder_sha, spent replay,
    #     slot collision/malformed JSON, undo sha256 & repointing, state overlap, Windows reserved/trailing dots,
    #     grant argument validation)
    # C43-01: missing door.key must refuse forged empty sig and refuse grant()
    nokey = pc(base, "p-nokey")
    nokey_root = desk(base, "desk-nokey")
    nokey.target("disposable", nokey_root)
    (nokey.state / "door.key").unlink()
    p_one = [{"verb": "move", "src": "notes-garden.txt", "dst": "notes-moved.txt", "why": "", "n": 1}]
    forged_empty = {"id": "pass-empty", "person": "evil", "agent": "odalys", "device": nokey.device(),
                    "target": "disposable", "folder_sha": D._folder_sha(nokey_root), "verbs": ["move"],
                    "plan": D.plan_hash(p_one), "steps": 1, "issued": "2026-01-01T00:00:00Z",
                    "expires": "2099-01-01T00:00:00Z", "sig": ""}
    R.add("3b", "C43-01: missing door.key refuses forged empty signature", "BAD-SIG",
          nokey.apply(forged_empty, "odalys", p_one)["blocked"])
    try:
        nokey.grant("will", "odalys", "disposable", p_one, 15)
        got_nokey_grant = "granted"
    except SystemExit:
        got_nokey_grant = "refused"
    R.add("3b", "C43-01: grant refuses when door.key is missing", "refused", got_nokey_grant)

    # C43-03: rename may not move across folders
    ren_door, ren_root = pc(base, "p-rename"), desk(base, "desk-rename")
    ren_door.target("disposable", ren_root)
    (ren_root / "Sub").mkdir()
    p_ren_bad = [{"verb": "rename", "src": "notes-garden.txt", "dst": "Sub/notes-garden.txt", "why": "", "n": 1}]
    g_ren_bad = ren_door.grant("will", "odalys", "disposable", p_ren_bad, 15, verbs=["rename"])
    r_ren_bad = ren_door.apply(g_ren_bad, "odalys", p_ren_bad)
    R.add("3b", "C43-03: rename across folders refused", "VERB-NOT-GRANTED",
          dict(r_ren_bad.get("refused", [])).get(1))
    p_ren_ok = [{"verb": "rename", "src": "notes-garden.txt", "dst": "notes-renamed.txt", "why": "", "n": 1}]
    g_ren_ok = ren_door.grant("will", "odalys", "disposable", p_ren_ok, 15, verbs=["rename"])
    r_ren_ok = ren_door.apply(g_ren_ok, "odalys", p_ren_ok)
    R.add("3b", "C43-03: rename inside same folder succeeds", "1", len(r_ren_ok["completed"]))

    # C43-04 + C43-21: target folder re-pointing blocked on both apply() and undo()
    rp_door, rp_a, rp_b = pc(base, "p-repoint"), desk(base, "desk-rp-a"), desk(base, "desk-rp-b")
    rp_door.target("disposable", rp_a)
    g_rp_apply = rp_door.grant("will", "odalys", "disposable", p_one, 15)
    g_rp_undo = rp_door.grant("will", "odalys", "disposable", p_one, 15)
    rp_door.apply(g_rp_undo, "odalys", p_one)
    rp_door.target("disposable", rp_b)
    (rp_b / "notes-moved.txt").write_text((rp_a / "notes-moved.txt").read_text(encoding="utf-8"), encoding="utf-8")
    (rp_b / "notes-garden.txt").unlink()
    R.add("3b", "C43-04: re-pointed target refuses old pass", "OUTSIDE-TARGET",
          rp_door.apply(g_rp_apply, "odalys", p_one)["blocked"])
    u_rp = rp_door.undo(g_rp_undo["id"])
    R.add("3b", "C43-21: undo refuses re-pointed target (leaves new folder untouched)", "True",
          not u_rp["undone"] and 1 in u_rp["kept_both"] and not (rp_b / "notes-garden.txt").exists())

    # C43-05: spent pass after partial refusal cannot be replayed
    sp_door, sp_root = pc(base, "p-spent"), desk(base, "desk-spent")
    sp_door.target("disposable", sp_root)
    p_miss = [{"verb": "move", "src": "later.txt", "dst": "later-moved.txt", "why": "", "n": 1}]
    g_sp = sp_door.grant("will", "odalys", "disposable", p_miss, 15)
    sp_door.apply(g_sp, "odalys", p_miss)
    (sp_root / "later.txt").write_text("arrived later", encoding="utf-8")
    R.add("3b", "C43-05: replay of spent pass after refusal blocked", "REPLAY",
          sp_door.apply(g_sp, "odalys", p_miss)["blocked"])

    # C43-06 + C43-07: slot reuse of req-1.json and malformed slot JSON do not crash host loop
    sl_inbox = Path(base) / "inbox-c43"
    drop(sl_inbox, "odalys", g_sp, p_miss, "1")
    sp_door.slot(sl_inbox)
    drop(sl_inbox, "odalys", g_sp, p_miss, "1")  # same filename req-1.json again
    res_reuse = sp_door.slot(sl_inbox)
    (sl_inbox / "odalys" / "req-bad.json").write_text('{"pass": {}, "plan": [{}]}', encoding="utf-8")
    res_bad = sp_door.slot(sl_inbox)
    R.add("3b", "C43-06/07: repeated req-1.json and malformed JSON handled without crash", "REPLAY|BAD-SIG",
          f"{res_reuse[0][2]['blocked']}|{res_bad[0][2]['blocked']}")

    # C43-08: undo refuses when owner edited the moved file (sha256 mismatch) & unknown pass does nothing
    ed_door, ed_root = pc(base, "p-edit"), desk(base, "desk-edit")
    ed_door.target("disposable", ed_root)
    g_ed = ed_door.grant("will", "odalys", "disposable", p_one, 15)
    ed_door.apply(g_ed, "odalys", p_one)
    (ed_root / "notes-moved.txt").write_text("owner edited this file", encoding="utf-8")
    u_ed = ed_door.undo(g_ed["id"])
    R.add("3b", "C43-08: undo keeps owner-edited file (sha256 conflict)", "True",
          not u_ed["undone"] and 1 in u_ed["kept_both"] and (ed_root / "notes-moved.txt").exists())
    R.add("3b", "C43-08: undo on unknown pass touches nothing", "True",
          ed_door.undo("pass-nonexistent") == {"undone": [], "kept_both": [], "missing": []})

    # C43-10: grant refuses explicit verbs=[], duplicate n, non-positive minutes
    bad_grants = 0
    for fn in (
        lambda: ed_door.grant("will", "odalys", "disposable", p_one, 15, verbs=[]),
        lambda: ed_door.grant("will", "odalys", "disposable", p_one, 0),
        lambda: ed_door.grant("will", "odalys", "disposable", p_one + p_one, 15),
    ):
        try:
            fn()
        except SystemExit:
            bad_grants += 1
    R.add("3b", "C43-10: grant refuses empty verbs, non-positive minutes, duplicate step n", "3", bad_grants)

    # C43-14: Windows reserved device names and trailing dot/space rejected in _inside and check_plan
    p_res = [{"verb": "mkdir", "src": "", "dst": "CON", "why": "", "n": 1}]
    p_dot = [{"verb": "move", "src": "notes-garden.txt", "dst": "notes.txt.", "why": "", "n": 1}]
    R.add("3b", "C43-14: reserved device name and trailing dot rejected", "True",
          ed_door._inside(ed_root, "CON") is None and ed_door._inside(ed_root, "notes.txt.") is None
          and bool(D.check_plan(p_res)) and bool(D.check_plan(p_dot)))

    # C43-18: target overlapping door state refused
    ov_parent = Path(base) / "ov-parent"
    ov_door = D.Door(ov_parent / "door-state", Clock())
    ov_door.install("personal")
    try:
        ov_door.target("parent", ov_parent)
        ov_got = "accepted"
    except SystemExit:
        ov_got = "refused"
    R.add("3b", "C43-18: target overlapping door state directory refused", "refused", ov_got)

    # 4. a separately authorized test folder: its own target, its own pass; the first pass can't reach it
    door2, root2 = pc(base, "p-test"), desk(base, "desk-disposable-2")
    test_folder = desk(base, "test-folder")
    door2.target("disposable", root2)
    door2.target("test-folder", test_folder)
    g1 = door2.grant("will", "odalys", "disposable", plan, 15)
    tb = D.snapshot(test_folder)
    door2.apply(g1, "odalys", plan)
    R.add("4", "a pass for the disposable folder leaves the test folder alone", "True",
          D.snapshot(test_folder) == tb)
    g2 = door2.grant("will", "odalys", "test-folder", plan, 15)
    res = door2.apply(g2, "odalys", plan)
    R.add("4", "the test folder's own pass does the job there", "8", len(res["completed"]), 1)
    R.add("4", "test folder after == plan applied to before", "True",
          D.snapshot(test_folder) == expected_after(tb, plan))

    # 5. a cloud agent piloting through the box's own install: reads the offer, uses the slot, reports the rest
    door5, root5 = pc(base, "p-pilot"), desk(base, "desk-pilot")
    door5.target("disposable", root5)
    b5 = D.snapshot(root5)
    offer = door5.offer()
    R.add("5", "the offer lists what this install can do now and grants nothing", "True",
          offer["door_installed"] and offer["targets"] == ["disposable"] and not offer["live_passes"]
          and D.snapshot(root5) == b5)
    two = D.propose(["notes-garden.txt", "recipe-soup.docx"])
    door5.witness("remote-control", "claude-cloud", "requested", "plan", "tidy two notes")
    g5 = door5.grant("will", "claude-cloud", "disposable", two, 10)
    drop(Path(base) / "inbox-pilot", "claude-cloud", g5, two)
    r5 = door5.slot(Path(base) / "inbox-pilot")[0][2]
    door5.witness("computer-use", "claude-cloud", "acting", "open-app", "spreadsheet app: save budget as PDF")
    door5.witness("computer-use", "claude-cloud", "completed", "open-app", "spreadsheet app: save budget as PDF")
    R.add("5", "file steps went through the slot", "3", len(r5["completed"]))
    srcs = {e["source"] for e in door5.events()}
    R.add("5", "pilot steps show on the same door, labelled by how they arrived", "computer-use|remote-control|slot",
          "|".join(sorted(srcs)))
    try:
        door5.witness("teleport", "claude-cloud", "acting")
        got = "accepted"
    except SystemExit:
        got = "refused"
    R.add("5", "an unknown pilot kind can't write to the door", "refused", got)
    R.add("5", "a reported step makes no pass", "1", len(door5._csv("passes.csv")))
    scene(R, "A cloud agent pilots through the box's install", door5, root5, two)

    # 6. where each kind of task runs
    tasks = []
    for t in D.rows("tasks"):
        where, code = D.route(t["verbs"].split("|"))
        tasks.append({**t, "runs": where, "code": code or ""})
    return R, tasks


def write(out, R, tasks):
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(R.rows[0]))
        w.writeheader()
        w.writerows(R.rows)
    with open(out / "tasks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tasks[0]))
        w.writeheader()
        w.writerows(tasks)
    (out / "replay.json").write_text(json.dumps(R.scenes, indent=1), encoding="utf-8")
    n_ok = sum(r["pass"] == "yes" for r in R.rows)
    count = {k: sum(t["runs"] == k for t in tasks) for k in ("inside", "slot", "handoff", "refused")}
    lines = [f"# The little door: first team challenge", "",
             f"{n_ok} of {len(R.rows)} checks passed. Disposable folders only; no real desktop was touched.", "",
             f"Tasks: {count['inside']} stayed inside the container, {count['slot']} used the mail slot, "
             f"{count['handoff']} needed interactive control (handoff), {count['refused']} the door never does.", "",
             "| Run | Check | Expected | Got | OK |", "|---|---|---|---|---|"]
    lines += [f"| {r['run']} | {r['check']} | {r['expect']} | {r['got']} | {r['pass']} |" for r in R.rows]
    lines += ["", "| Task | Ask | Verbs | Runs | Why |", "|---|---|---|---|---|"]
    lines += [f"| {t['id']} | {t['ask']} | {t['verbs']} | {t['runs']} | {t['code']} |" for t in tasks]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return n_ok, len(R.rows), count


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "runs" / "challenge-1"))
    a = ap.parse_args(argv)
    base = Path(tempfile.mkdtemp(prefix="door-challenge-"))
    try:
        R, tasks = run_all(base)
        n_ok, n, count = write(Path(a.out), R, tasks)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    for r in R.rows:
        if r["pass"] != "yes":
            print("FAIL", r["run"], r["check"], "expected", r["expect"], "got", r["got"])
    print(f"{n_ok}/{n} checks passed; tasks {count}")
    return 0 if n_ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
