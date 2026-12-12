# SPDX-License-Identifier: Apache-2.0
"""Deliberate breaks of swatch.py; test_swatch.py must catch every one.

Run from anywhere: python modules/swatch/mutate.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

MUTANTS = [
    ("contrast check skipped", "if r < min_text:", "if False:"),
    ("tell-apart check skipped", "if d < min_de:", "if False:"),
    ("deutan matrix identity", '"deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),', '"deutan": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),'),
    ("duplicate colours collapsed", '                d = delta_e(labs[i], labs[j])\n                if d < min_de:', '                if norm_hex(items[i][0]) == norm_hex(items[j][0]):\n                    continue\n                d = delta_e(labs[i], labs[j])\n                if d < min_de:'),
    ("bad hex accepted", 'if len(h) != 6 or any(c not in "0123456789abcdefABCDEF" for c in h):', "if False:"),
    ("source sync ignored", 'if live is not None and [norm_hex(c) for c in live] != [norm_hex(c) for c in p["colours"]]:', "if False:"),
    ("sync error swallowed", '        except (OSError, ValueError) as exc:\n            sync_error = str(exc)', '        except (OSError, ValueError):\n            sync_error = ""'),
    ("strict ignores flag", 'baseline = {} if strict else load_baseline(base_path)', 'baseline = load_baseline(base_path)'),
    ("stale baseline dropped", 'stale = [dict(row) for key, row in baseline.items() if key not in seen_baseline]', "stale = []"),
    ("duplicate id accepted", 'if pid in seen_ids:\n            raise ValueError("palettes.csv:%d: duplicate id %r" % (idx, pid))', "if False:\n            pass"),
    ("zero min_de accepted", 'if not (math.isfinite(min_d) and min_d > 0):', "if False:"),
    ("gate exit always zero", 'if res["new_findings"] or (a.fail_on_stale and res["stale_baseline"]):', "if False:"),
    ("check exit always zero", "return 1 if found else 0", "return 0"),
    ("js-unique keeps duplicates", "if unique:", "if False:"),
]


def main():
    with open(os.path.join(HERE, "swatch.py"), encoding="utf-8") as fh:
        src = fh.read()
    caught = 0
    for name, old, new in [("baseline (unchanged)", "", "")] + MUTANTS:
        assert not old or src.count(old) == 1, "mutant no longer applies exactly once: " + name
        with tempfile.TemporaryDirectory(prefix="swatch-mut-") as tmp:
            shutil.copy(os.path.join(HERE, "test_swatch.py"), tmp)
            with open(os.path.join(tmp, "swatch.py"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(src.replace(old, new, 1) if old else src)
            r = subprocess.run([sys.executable, "-m", "unittest", "-q", "test_swatch"], cwd=tmp,
                               capture_output=True, text=True)
        if not old:
            if r.returncode != 0:
                print("baseline FAILS; fix the tests first\n" + r.stderr[-2000:])
                return 1
            print("%-28s passes" % name)
            continue
        ok = r.returncode != 0
        caught += ok
        print("%-28s %s" % (name, "caught" if ok else "MISSED"))
    print("%d/%d caught" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
