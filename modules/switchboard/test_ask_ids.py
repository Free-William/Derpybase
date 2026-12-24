# SPDX-License-Identifier: Apache-2.0
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from ask_ids import Journal


class AskIdsTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "asks.sqlite"
        self.journal = Journal(self.path)
        self.key = ("replay/one", "codex-derpy")

    def test_outage_recovery_and_duplicate_contenders(self):
        result = self.path.with_name("result.txt")
        worker = [sys.executable, "-c",
                  "import sys; from pathlib import Path; Path(sys.argv[1]).open('x').close()",
                  str(result)]
        self.journal.move(*self.key, "wait")
        self.assertIsNone(self.journal.run(*self.key, 1, worker, str(result)))
        self.assertEqual(Journal(self.path).history()[0][3], "awaiting-source")
        self.assertFalse(result.exists())

        def deliver(_):
            journal = Journal(self.path)
            journal.move(*self.key, "ready")
            return journal.run(*self.key, 1, worker, str(result))

        with ThreadPoolExecutor(max_workers=8) as workers:
            outcomes = list(workers.map(deliver, range(8)))
        self.assertEqual(sum(outcome is not None for outcome in outcomes), 1)
        history = Journal(self.path).history()
        self.assertEqual([row[3] for row in history], ["awaiting-source", "staged", "claimed", "done"])
        self.assertEqual([row[2] for row in history], [1] * 4)
        self.assertEqual(history[-1][-1], str(result))
        self.assertTrue(result.is_file())

    def test_retry_requires_explicit_transition_and_fences_old_attempt(self):
        journal = self.journal
        journal.move(*self.key, "ready")
        row = journal.run(*self.key, 1, [str(self.path.with_name("missing-worker"))], "fixture")
        self.assertEqual(row["state"], "failed")
        self.assertIsNone(journal.move(*self.key, "ready"))
        self.assertIsNone(journal.move(*self.key, "retry", attempt=0))
        self.assertEqual(journal.move(*self.key, "retry", attempt=1)["attempt"], 2)
        journal.move(*self.key, "ready")
        self.assertIsNone(journal.run(*self.key, 1, [sys.executable, "-c", "pass"], "fixture"))
        journal.move(*self.key, "claim", attempt=2)
        self.assertIsNone(journal.move(*self.key, "finish", attempt=1, result_ref="old"))
        self.assertEqual(journal.move(*self.key, "finish", attempt=2, result_ref="new")["state"], "done")

    def test_cli_readiness_events_require_the_current_attempt(self):
        def cli(event, *args):
            return subprocess.run(
                [sys.executable, str(Path(__file__).with_name("ask_ids.py")), str(self.path),
                 event, *self.key, *args],
                capture_output=True, text=True, check=False,
            ).returncode

        self.assertEqual(cli("ready", "0"), 0)
        self.journal.move(*self.key, "claim", attempt=1)
        self.journal.move(*self.key, "fail", attempt=1, result_ref="failed worker")
        self.assertEqual(cli("retry", "1"), 0)

        for args in ((), ("1",)):
            self.assertEqual(cli("ready", *args), 2)
        self.assertEqual(self.journal.history()[-1][2:4], (2, "awaiting-source"))

        self.assertEqual(cli("ready", "2"), 0)
        for args in ((), ("1",)):
            self.assertEqual(cli("wait", *args), 2)
        self.assertEqual(self.journal.history()[-1][2:4], (2, "staged"))
        self.assertEqual(cli("wait", "2"), 0)
        self.assertEqual(self.journal.history()[-1][2:4], (2, "awaiting-source"))

    def test_interrupted_claim_stays_visible_until_receipt(self):
        self.journal.move(*self.key, "ready")
        self.journal.move(*self.key, "claim", attempt=1)
        reopened = Journal(self.path)
        for event in ("wait", "ready", "claim", "retry"):
            self.assertIsNone(reopened.move(*self.key, event))
        with self.assertRaises(ValueError):
            reopened.move(*self.key, "finish", attempt=1)
        self.assertEqual(reopened.history()[-1][3], "claimed")
        self.assertEqual(reopened.move(*self.key, "finish", attempt=1, result_ref="receipt")["state"], "done")

    def test_one_ask_can_have_two_recipients(self):
        for recipient in (self.key[1], "codex-beast"):
            self.journal.move(self.key[0], recipient, "ready")
            self.assertIsNotNone(self.journal.move(self.key[0], recipient, "claim", attempt=1))


if __name__ == "__main__":
    unittest.main()
