# SPDX-License-Identifier: Apache-2.0
import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import caption_trial


class CaptionTrialTests(unittest.TestCase):
    def test_transfer_and_issue_scoring(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            metadata = output / "metadata.csv"
            subjects = {
                "column:train.shared_name": "Training caption",
                "column:test.shared_name": "Held-out caption",
                "column:test.new_field": "New Field",
            }
            caption_trial.write_rows(
                metadata, ["status", "subject", "attr", "value"],
                [("approved", subject, attr, value)
                 for subject, caption in subjects.items()
                 for attr, value in (("caption", caption), ("description", "A detailed example field."))],
            )
            local = {"column:test.shared_name": "Held-out caption", "column:test.new_field": "New Field"}
            receipt = {"prompt_eval_count": 20, "eval_count": 10}
            with patch.object(caption_trial, "ask_ollama", return_value=(local, receipt)):
                caption_trial.run(metadata, output, {"test"}, "http://example.test:11434", "mock-model")

            def read(name):
                with (output / f"caption-trial-{name}.csv").open(newline="", encoding="utf-8") as handle:
                    return list(csv.DictReader(handle))

            results = read("results")
            votes = {row["subject"]: (row["name_split"], row["prediction"], row["match"])
                     for row in results if row["method"] == "votes"}
            self.assertEqual(votes, {
                "column:test.shared_name": ("seen", "Training caption", "0"),
                "column:test.new_field": ("unseen", "New Field", "1"),
            })
            issue_rows = [row for row in results if row["task"] == "issues"]
            self.assertEqual(len(issue_rows), 4)
            self.assertEqual({row["match"] for row in issue_rows}, {"1"})
            priors = {(row["label"], row["positive"], row["votes"])
                      for row in read("weights") if row["model"] == "issue-prior"}
            self.assertIn(("no description", "true", "1"), priors)
            self.assertIn(("no description", "false", "1"), priors)
            self.assertEqual(read("compute")[0]["backend"], "Ollama (example.test)")
