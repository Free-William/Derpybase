"""Replay B18 against a wide, synthetic claims feed using SQLite."""
import csv
from contextlib import closing
from pathlib import Path
import sqlite3
import unittest

HERE = Path(__file__).parent
QUESTION = """
    SELECT claim_id, paid_cents
    FROM claims
    WHERE EXISTS (
        SELECT 1 FROM diagnoses
        WHERE diagnoses.claim_id = claims.claim_id
          AND concept = 'diagnosis'
          AND code = :code
          AND (:position IS NULL OR position = :position)
    )
    ORDER BY claim_id
"""
QUESTIONS = {"any": None, "primary": 1}


def replay(snapshot):
    with (HERE / "diagnosis-fields.csv").open(newline="") as file:
        mappings = list(csv.DictReader(file))
    with (HERE / f"claims-{snapshot}.csv").open(newline="") as file:
        claims = csv.DictReader(file)
        active = [row for row in mappings if row["column"] in claims.fieldnames]
        claims = list(claims)

    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE claims (claim_id TEXT PRIMARY KEY, paid_cents INTEGER NOT NULL);
            CREATE TABLE diagnoses (
                claim_id TEXT NOT NULL,
                concept TEXT NOT NULL,
                position INTEGER NOT NULL,
                code TEXT NOT NULL,
                PRIMARY KEY (claim_id, concept, position)
            );
        """)
        db.executemany(
            "INSERT INTO claims VALUES (?, ?)",
            [(row["claim_id"], int(row["paid_cents"])) for row in claims],
        )
        db.executemany(
            "INSERT INTO diagnoses VALUES (?, ?, ?, ?)",
            [
                (claim["claim_id"], field["concept"], int(field["position"]), claim[field["column"]])
                for claim in claims
                for field in active
                if claim[field["column"]]
            ],
        )
        results = {
            name: db.execute(QUESTION, {"code": "TARGET", "position": position}).fetchall()
            for name, position in QUESTIONS.items()
        }
        matches = db.execute(
            "SELECT claim_id, position FROM diagnoses WHERE code = 'TARGET' ORDER BY claim_id, position"
        ).fetchall()
    return results, matches


class DiagnosisSlotsTest(unittest.TestCase):
    def test_new_slot_changes_only_any_position_membership_and_payment(self):
        before, before_matches = replay(26)
        after, after_matches = replay(27)
        self.assertEqual(before_matches, [("C1", 1), ("C1", 26), ("C2", 26)])
        self.assertEqual(
            after_matches, before_matches[:2] + [("C1", 27), ("C2", 26), ("C2", 27), ("C3", 27)]
        )
        self.assertEqual(before["any"], [("C1", 5000), ("C2", 2000)])
        self.assertEqual(after["any"], [("C1", 5000), ("C2", 2000), ("C3", 5000)])
        self.assertEqual(before["primary"], [("C1", 5000)])
        self.assertEqual(after["primary"], before["primary"])
        self.assertEqual(
            [sum(paid for _, paid in rows) for results in (before, after) for rows in results.values()],
            [7000, 5000, 12000, 5000],
        )


if __name__ == "__main__":
    unittest.main()
