#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""extras: which packages an install option adds, after a licence check.

  python extras.py everything postgres        prints the pip specs, one line; exit 1 if any row fails the check
  python extras.py --verify everything        each package imports (run after installing)
  python extras.py --table                    the table for installer/README.md
  python extras.py --scan                     every installed distribution's licence, transitive ones included;
                                              exit 1 on GPL, AGPL, ELv2, SSPL or BUSL anywhere in the environment

The check reuses data-io's rule (modules/data-io/io_core.py, PR 29): a package's licence decides how close it gets.
Every row in packages.csv must be allowed its `use` by its licence, and where it names a row of
modules/data-io/connectors.csv, both must agree on the licence. GPL and ELv2 tools (Sling, Airbyte connectors)
can never pass, because their licences don't allow `import`, and nothing here runs them.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "modules", "data-io"))


def rows(path=None):
    with open(path or os.path.join(HERE, "packages.csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def options():
    out = {}
    for r in rows():
        out.setdefault(r["option"], []).append(r)
    return out


def check(table=None):
    """Problems with packages.csv, as sentences. Empty means every row is cleared."""
    import io_core as ioc
    registry = {r["id"]: r for r in ioc.read_registry()}
    bad = []
    for r in table or rows():
        if not ioc.license_ok(r["license"], r["use"]):
            bad.append("%s: %s (%s) doesn't allow %r" % (r["pip"], r["license"], ioc.license_class(r["license"]), r["use"]))
        if ioc.license_class(r["license"]) in ("copyleft", "source-available", "proprietary", "unknown"):
            bad.append("%s: %s is never installed by DERPYBase" % (r["pip"], r["license"]))
        rid = r.get("registry_id")
        if rid:
            if rid not in registry:
                bad.append("%s: registry row %r is missing from connectors.csv" % (r["pip"], rid))
            elif registry[rid]["license"] != r["license"]:
                bad.append("%s: packages.csv says %s, connectors.csv says %s" % (r["pip"], r["license"],
                                                                                 registry[rid]["license"]))
    return bad


REFUSED = ("AGPL", "GNU AFFERO", "ELASTIC", "ELV2", "SSPL", "SERVER SIDE PUBLIC", "BUSL", "BUSINESS SOURCE",
           "PROPRIETARY", "COMMERCIAL")     # AG-P2-3: "Other/Proprietary License" used to read as ok


def classify(dist):
    """(verdict, licence text) for an installed distribution: ok, refused or unknown."""
    md = dist.metadata
    texts = [md.get("License-Expression") or ""]
    texts += [c.split("::")[-1].strip() for c in (md.get_all("Classifier") or []) if c.startswith("License ::")]
    lic = (md.get("License") or "").strip()
    if lic:
        texts.append(lic[:400])     # a full licence text starts with its name ("GNU GENERAL PUBLIC LICENSE ...")
    joined = " | ".join(t for t in texts if t)
    up = joined.upper()
    if any(x in up for x in REFUSED):
        return "refused", joined
    # GPL without the L (LGPL is weak copyleft and fine to import unmodified)
    for t in texts:
        u = t.upper().replace("LGPL", "").replace("LESSER GENERAL", "")
        if "GPL" in u or "GENERAL PUBLIC LICENSE" in u:
            if "WITH" in u and "EXCEPTION" in u:      # e.g. GPL with a linking exception
                continue
            return "refused", joined
    return ("ok" if joined else "unknown"), joined or "(no licence metadata)"


def scan():
    from importlib import metadata
    declared = {r["pip"].split("[")[0].lower(): r["license"] for r in rows()}   # packages.csv is checked by hand
    seen, bad, unknown = set(), [], []
    for d in sorted(metadata.distributions(), key=lambda d: (d.metadata.get("Name") or "").lower()):
        name = d.metadata.get("Name") or "?"
        if name.lower() in seen:
            continue
        seen.add(name.lower())
        verdict, text = classify(d)
        if verdict == "unknown" and name.lower() in declared:
            verdict, text = "ok", declared[name.lower()] + " (from packages.csv; its LICENSE file)"
        print("%-8s %-32s %s" % (verdict, name, " ".join(text.split())[:90]))
        (bad if verdict == "refused" else unknown if verdict == "unknown" else []).append(name)
    print("\n%d distributions: %d refused, %d with no licence metadata%s" % (
        len(seen), len(bad), len(unknown), (" (" + ", ".join(unknown) + ")") if unknown else ""))
    # No licence metadata and no hand-checked packages.csv row: nobody has read its licence, so it fails (AG-P2-3).
    return 1 if bad or unknown else 0


def main(argv):
    if argv[:1] == ["--scan"]:
        return scan()
    if argv[:1] == ["--table"]:
        print("| Option | Package | Licence | Why |\n|---|---|---|---|")
        for r in rows():
            print("| %s | `%s` | %s | %s |" % (r["option"], r["pip"], r["license"], r["why"]))
        return 0
    verify = argv[:1] == ["--verify"]
    wanted = [a for a in argv if not a.startswith("--")]
    opts = options()
    unknown = [w for w in wanted if w not in opts]
    if unknown:
        print("unknown option(s): %s (choose from %s)" % (", ".join(unknown), ", ".join(opts)), file=sys.stderr)
        return 2
    picked = [r for w in wanted for r in opts[w]]
    problems = check(picked)
    if problems:
        for p in problems:
            print("licence check: " + p, file=sys.stderr)
        return 1
    if verify:
        import importlib.util
        import warnings
        warnings.simplefilter("ignore")
        failed = []
        for r in picked:
            try:
                if r["module"] == "pgserver":          # importing it starts lock files; finding it is enough
                    if not importlib.util.find_spec("pgserver"):
                        raise ImportError("not installed")
                    continue
                __import__(r["module"])
            except Exception as e:  # noqa: BLE001 - report every failure
                failed.append("%s (%s)" % (r["module"], e))
        if failed:
            print("doesn't import: " + "; ".join(failed), file=sys.stderr)
            return 1
        return 0
    print(" ".join(r["pip"] for r in picked))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
