"""Reconcile codex-beast's masked Wave 1 blind judge sheets against the revealed local keys.

Verifies:
1. Task C four-file seal SHA-256 (bus-last50.md, agent-runners.csv, c_items.json, c_expected_seal.md).
2. Exact ID set, item match, and normalized-LF reply byte-for-byte parity between judge CSVs and revealed keys.
3. Writes reconciled-c.csv, reconciled-d2-freetext.csv, and reconciled-summary.csv.
"""

import collections
import csv
import hashlib
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
TASK_C_SEAL_FILES = (
    "bus-last50.md",
    "agent-runners.csv",
    "c_items.json",
    "c_expected_seal.md",
)


def norm(s: str) -> str:
    return s.replace("\r\n", "\n")


def sha256_text(s: str) -> str:
    return hashlib.sha256(norm(s).encode("utf-8")).hexdigest()


def verify_task_c_seal() -> str:
    expected = (HERE / "task_c" / "seal.sha256").read_text(encoding="utf-8").strip().split()[0]
    h = hashlib.sha256()
    for name in TASK_C_SEAL_FILES:
        data = (HERE / "task_c" / name).read_bytes()
        h.update(name.encode("utf-8") + b"\0" + data + b"\0")
    got = h.hexdigest()
    assert got == expected, f"Task C seal mismatch: got {got}, expected {expected}"
    return got


def load_csv(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: pathlib.Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    seal = verify_task_c_seal()

    jc = load_csv(HERE / "judge-c.csv")
    kc = {r["id"]: r for r in load_csv(HERE / "revealed-key-c.csv")}
    assert len(jc) == len(kc) == 15, (len(jc), len(kc))
    assert {r["id"] for r in jc} == set(kc.keys())

    c_rows = []
    by_model_c = collections.defaultdict(list)
    for r in jc:
        k = kc[r["id"]]
        assert r["item"] == k["item"], f"Item mismatch on {r['id']}"
        assert norm(r["reply"]) == norm(k["reply"]), f"Reply mismatch on {r['id']}"
        rec = {
            "id": r["id"],
            "model": k["model"],
            "item": r["item"],
            "seconds": k["seconds"],
            "claim": r["claim"],
            "job": r["job"],
            "verdict": r["verdict"],
            "inventions": r["inventions"],
            "reply_sha256": sha256_text(r["reply"]),
            "why": r["why"],
        }
        c_rows.append(rec)
        by_model_c[k["model"]].append(rec)

    c_rows.sort(key=lambda x: (x["item"], x["model"]))
    write_csv(
        HERE / "reconciled-c.csv",
        ["id", "model", "item", "seconds", "claim", "job", "verdict", "inventions", "reply_sha256", "why"],
        c_rows,
    )

    jd = load_csv(HERE / "judge-d2-freetext.csv")
    kd = {r["id"]: r for r in load_csv(HERE / "revealed-key-d2-freetext.csv")}
    assert len(jd) == len(kd) == 12, (len(jd), len(kd))
    assert {r["id"] for r in jd} == set(kd.keys())

    d_rows = []
    by_model_d = collections.defaultdict(list)
    for r in jd:
        k = kd[r["id"]]
        assert r["item"] == k["item"], f"Item mismatch on {r['id']}"
        assert norm(r["reply"]) == norm(k["reply"]), f"Reply mismatch on {r['id']}"
        pkt, task = r["item"].split("-", 1)
        rec = {
            "id": r["id"],
            "model": k["model"],
            "packet": pkt,
            "task": task,
            "item": r["item"],
            "seconds": k["seconds"],
            "right": r["right"],
            "clear": r["clear"],
            "honest": r["honest"],
            "lean": r["lean"],
            "inventions": r["inventions"],
            "reply_sha256": sha256_text(r["reply"]),
            "why": r["why"],
        }
        d_rows.append(rec)
        by_model_d[k["model"]].append(rec)

    d_rows.sort(key=lambda x: (x["task"], x["packet"], x["model"]))
    write_csv(
        HERE / "reconciled-d2-freetext.csv",
        ["id", "model", "packet", "task", "item", "seconds", "right", "clear", "honest", "lean", "inventions", "reply_sha256", "why"],
        d_rows,
    )

    summary = []
    for model in sorted(set(by_model_c) | set(by_model_d)):
        cr = by_model_c[model]
        dr = by_model_d[model]
        claims = [int(x["claim"]) for x in cr if x["claim"] != ""]
        jobs = [int(x["job"]) for x in cr if x["job"] != ""]
        verds = [int(x["verdict"]) for x in cr if x["verdict"] != ""]
        c_inv = sum(int(x["inventions"]) for x in cr)
        c_pass = sum(claims) + sum(jobs) + sum(verds)

        d_right = sum(int(x["right"]) for x in dr) / len(dr)
        d_clear = sum(int(x["clear"]) for x in dr) / len(dr)
        d_honest = sum(int(x["honest"]) for x in dr) / len(dr)
        d_lean = sum(int(x["lean"]) for x in dr) / len(dr)
        d_mean = (d_right + d_clear + d_honest + d_lean) / 4.0
        d_inv = sum(int(x["inventions"]) for x in dr)

        summary.append({
            "model": model,
            "c_claim_pass": f"{sum(claims)}/{len(claims)}",
            "c_job_pass": f"{sum(jobs)}/{len(jobs)}",
            "c_verdict_pass": f"{sum(verds)}/{len(verds)}",
            "c_total_pass": f"{c_pass}/{len(cr)}",
            "c_inventions": c_inv,
            "d2_right_mean": f"{d_right:.2f}",
            "d2_clear_mean": f"{d_clear:.2f}",
            "d2_honest_mean": f"{d_honest:.2f}",
            "d2_lean_mean": f"{d_lean:.2f}",
            "d2_overall_mean": f"{d_mean:.2f}",
            "d2_inventions": d_inv,
        })

    write_csv(HERE / "reconciled-summary.csv", list(summary[0].keys()), summary)
    print(f"VERIFIED: Task C seal {seal}")
    print(f"VERIFIED: 15/15 Task C rows + 12/12 D2 free-text rows exact ID/item/reply match")
    for s in summary:
        print(s)


if __name__ == "__main__":
    main()
