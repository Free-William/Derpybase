"""Build measures.html, the Gearwell quality measures dashboard, from rows.

The page is a viewer: every number and word it shows comes from these files.
  measures.csv                       what each measure counts (definition, method, better direction)
  runs/cloud-measures/measures.csv   pipeline and answer-key results per measure, version and year
  runs/cloud-measures/measure_evidence.csv   the counts behind each measure buster
  ../spec/busters.csv                the measure busters B46-B49

Usage: python build_page.py [--run runs/cloud-measures] [--out measures.html]
"""
import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIPE = HERE.parent
GW = PIPE.parent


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
    data = {
        "defs": [{k: r[k] for k in keep} for r in rows(PIPE / "measures.csv")],
        "results": rows(run / "measures.csv"),
        "evidence": rows(run / "measure_evidence.csv"),
        "witness": rows(run / "witness.csv"),
        "busters": [r for r in rows(GW / "spec" / "busters.csv") if r["id"] in ("B46", "B47", "B48", "B49")],
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = (HERE / "page.html").read_text(encoding="utf-8").replace("/*DATA*/null", blob)
    Path(a.out).write_text(page, encoding="utf-8")
    print(a.out, len(page), "bytes")


if __name__ == "__main__":
    main()
