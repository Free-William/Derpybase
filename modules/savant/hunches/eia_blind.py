# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Blind test on real data (EXPERIMENT): two real EIA Monthly Energy Review tables already in the project (flows
module, fetched 2026-12-05, unedited), with defects planted by the same defects.csv rows, seed 2026, decided and
committed before the first run. Real data brings what the practice data doesn't: 'Not Available' values, annual totals
(month 13) sitting beside monthly values about 12 times bigger, series that span decades and units.

Also runs both proposers on the tables with nothing planted: every proposal there is either a real oddity or a
false alarm, so it is counted and listed for a person to judge, not scored.

  python hunches/eia_blind.py RAW_DIR OUT_DIR       RAW_DIR holds T07.06-*.csv and T02.02-*.csv
"""
import glob
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import hunches as H  # noqa: E402
import savant  # noqa: E402

SEED = 2026
TABLES = ["T07.06", "T02.02"]


def main(raw, out):
    os.makedirs(out, exist_ok=True)
    rnd = random.Random(SEED)
    defects = [d for d in H.load_defects() if d["kind"] != "future"]   # YYYYMM isn't a date column
    hz = H.Hunches()
    planted, clean = [], []
    for t in TABLES:
        path = glob.glob(os.path.join(raw, t + "-*.csv"))[0]
        table = H.read_table_csv(path, name=t)
        clean.append(table)
        planted.append(H.plant(table, rnd, defects))
    res = {"planted": {"rules": H.score(planted, H.rules), "hunches": H.score(planted, hz.propose)}}
    res["clean"] = {}
    for who, fn in (("rules", H.rules), ("hunches", hz.propose)):
        rows = [r for t in clean for r in fn(t)]
        res["clean"][who] = len(rows)
        savant.write_csv(os.path.join(out, "clean-%s.csv" % who), rows, savant.ROW_FIELDS)
    json.dump(res, open(os.path.join(out, "eia.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
