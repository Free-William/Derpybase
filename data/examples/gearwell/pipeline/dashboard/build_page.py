"""Build measures.html, the Gearwell quality measures dashboard, from rows.

The page is a viewer: every number and word it shows comes from these files.
  measures.csv                       what each measure counts (definition, method, better direction)
  runs/cloud-measures/measures.csv   pipeline and answer-key results per measure, version and year
  runs/cloud-measures/measure_evidence.csv   the counts behind each measure buster
  ../spec/busters.csv                the busters the evidence rows speak for (B46-B49, plus B11 and B12)

Usage: python build_page.py [--run runs/cloud-measures] [--out measures.html]
"""
import argparse
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPE = HERE.parent
GW = PIPE.parent
sys.path.insert(0, str(GW.parent.parent.parent / "semantic-layer" / "ux" / "pagekit"))
import pagekit  # noqa: E402


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(PIPE / "runs" / "cloud-measures"))
    ap.add_argument("--out", default=str(HERE / "measures.html"))
    a = ap.parse_args()
    run = Path(a.run)
    keep = ("measure", "variant", "method", "name", "better", "kind", "per", "years", "about")
    evidence = rows(run / "measure_evidence.csv")
    shown = {e["buster"] for e in evidence}        # every buster an evidence row speaks for, in busters.csv order
    data = {
        "defs": [{k: r[k] for k in keep} for r in rows(PIPE / "measures.csv")],
        "results": rows(run / "measures.csv"),
        "evidence": evidence,
        "witness": rows(run / "witness.csv"),
        "busters": [r for r in rows(GW / "spec" / "busters.csv") if r["id"] in shown],
    }
    page = pagekit.write_data(str(HERE / "page.html"), a.out, data, ensure_ascii=False)
    print(a.out, len(page), "bytes")


if __name__ == "__main__":
    main()
