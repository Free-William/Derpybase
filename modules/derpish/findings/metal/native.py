# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Measured on the machine it runs on, no emulation: each program's C kernel (from the rows), built for this CPU,
checked row by row against the interpreter, then timed on a million rows. CI runs it on GitHub's x86 runner and
its native ARM64 runner (real ARM, NEON), so 'measured on ARM' stops meaning 'emulated'. Prints rows for
devices.csv / native.csv and writes native-<machine>.csv."""
import csv
import os
import platform
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lower  # noqa: E402
import metal  # noqa: E402


def cpu():
    try:
        for ln in open("/proc/cpuinfo"):
            if ln.lower().startswith(("model name", "cpu part", "hardware")):
                return ln.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def main(device):
    T = lower.dl.Language(packs=metal.bits.PACKS)
    cc = subprocess.run(["clang", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    out = []
    for program, scope, arg, mk in metal.CASES:
        _, r = metal.check(T, program, scope, arg, mk())
        out.append({"device": device, "machine": platform.machine(), "cpu": cpu(), "compiler": cc,
                    "program": program, "rows": r["rows"], "agree": r["agree"], "held": r["held"],
                    "ms per million rows": round(r["million rows ms"], 3)})
    path = os.path.join(HERE, "native-%s.csv" % platform.machine())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(r)
    bad = [r for r in out if r["agree"] != r["rows"]]
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else platform.node())
