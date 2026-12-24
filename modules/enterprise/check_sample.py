# SPDX-License-Identifier: Apache-2.0
"""Replay all service deliveries and project the busiest month for each demo recipient."""
import csv
import gzip
import json
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import close


def check(root):
    with gzip.open(root / "answer_key/members.csv.gz", "rt", encoding="utf-8") as f:
        assert len(list(csv.DictReader(f))) == 400
    with gzip.open(root / "answer_key/busters_planted.csv.gz", "rt", encoding="utf-8") as f:
        ledger = Counter(r["delivery_month"] for r in csv.DictReader(f))
    counts, cases = Counter(), []
    for folder in sorted((root / "staging").glob("20*")):
        s = dict(root=root, month=folder.name, matched=[], holds=[], tickets=[])
        try:
            close.receive(s)
        except ValueError as exc:
            if folder.name == "2026-12" and "runout" in str(exc):
                continue
            raise
        close.roster(s)
        close.reconcile(s)
        assert sum(h[0] == "ledger" for h in s["holds"]) == ledger[""] + ledger[folder.name]
        counts.update(dict(months=1, files=len(s["files"]), matched=len(s["matched"]),
                           tickets=len(s["tickets"]), holds=len(s["holds"])))
        cases.append((len(s["tickets"]), folder.name))
    assert counts["months"] == 59 and counts["tickets"] > 0
    print(counts)
    for month in sorted({"2024-06", max(cases)[1]}):
        s = close.run(root, month)
        assert s["waiting"]["step"] == "sign"
        print(s["dashboard"], len(s["tickets"]), "tickets,", len(s["holds"]), "holds")
        for principal in close.policy().principals():
            with TemporaryDirectory() as tmp:
                page = close.tracker(s["tickets"], principal, tmp, s["dashboard"], s["holds"])
                data = json.loads((Path(tmp) / "store.json").read_text(encoding="utf-8"))
                actual = [r["value"] for r in data["store"] if r["attr"] == "requester"]
                expected = [t["member"] for t in s["tickets"]
                            if ["user:cog", "user:bolt"][sum(t["member"].encode()) % 2] == principal]
                if principal == "user:relay":
                    expected = ["•••"] * len(s["tickets"])
                assert sorted(actual) == sorted(expected)
                html = Path(page).read_text(encoding="utf-8")
                for ticket in s["tickets"]:
                    if ticket["member"] not in expected:
                        assert ticket["member"] not in html


if __name__ == "__main__":
    check(Path(sys.argv[1]))
