"""Checks for the little door: the challenge must pass whole, and every deliberate break in mutants.csv
must make it fail. python test_door.py [--no-mutants]"""
import csv
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def challenge(where):
    out = Path(tempfile.mkdtemp(prefix="door-out-"))
    try:
        r = subprocess.run([sys.executable, "-I", str(where / "challenge.py"), "--out", str(out)],
                           capture_output=True, text=True, timeout=120)
        return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:]
    finally:
        shutil.rmtree(out, ignore_errors=True)


def breakins(where):
    """The C43 break-in checks (test_breakins.py) run in WHERE: nonzero when any of them fails."""
    r = subprocess.run([sys.executable, "-I", str(where / "test_breakins.py")], capture_output=True, text=True,
                       timeout=300)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:]


def main():
    # Check the actual embedded helper here, outside the isolated mutation directories.
    sys.path.insert(0, str(HERE))
    import door
    page = door.build_page(None, None, live=True)
    helper = next(line for line in page.splitlines() if line.startswith("const esc ="))
    for entity in ("&amp;", "&lt;", "&gt;", "&quot;", "&#39;"):
        if entity not in helper:
            raise AssertionError("missing HTML escape " + entity)
    code, last = challenge(HERE)
    print("challenge:", "ok" if code == 0 else "FAILED", *last)
    if code != 0:
        return 1
    code, last = breakins(HERE)
    print("break-ins (C43):", "ok" if code == 0 else "FAILED", *last)
    if code != 0:
        return 1
    if "--no-mutants" in sys.argv:
        return 0
    caught = missed = skipped = 0
    probe = Path(tempfile.mkdtemp(prefix="door-link-"))
    try:
        (probe / "l").symlink_to(probe)
        can_link = True
    except OSError:
        can_link = False
    shutil.rmtree(probe, ignore_errors=True)
    for m in csv.DictReader(open(HERE / "mutants.csv", newline="", encoding="utf-8")):
        if m.get("needs") == "symlinks" and not can_link:
            print(f"{m['id']}: skipped here (this machine can't make links) - {m['what_breaks']}")
            skipped += 1
            continue
        tmp = Path(tempfile.mkdtemp(prefix="door-mut-"))
        try:
            shutil.copytree(HERE / "rows", tmp / "rows")
            for f in ("challenge.py", "test_breakins.py", "page.html"):
                shutil.copy(HERE / f, tmp)
            src = (HERE / m["file"]).read_text(encoding="utf-8")
            if src.count(m["find"]) != 1:
                print(f"{m['id']}: find text not unique/found ({src.count(m['find'])})")
                missed += 1
                continue
            (tmp / m["file"]).write_text(src.replace(m["find"], m["replace"]), encoding="utf-8")
            if m["file"] != "door.py":
                shutil.copy(HERE / "door.py", tmp)
            c, last = breakins(tmp) if m.get("caught_by") == "breakins" else challenge(tmp)
            ok = c != 0
            caught += ok
            missed += not ok
            print(f"{m['id']}: {'caught' if ok else 'MISSED'} - {m['what_breaks']}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"{caught}/{caught + missed} deliberate breaks caught" + (f", {skipped} skipped" if skipped else ""))
    return 0 if missed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
