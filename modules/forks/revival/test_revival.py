#!/usr/bin/env python3
"""Tests for B29 Fork Revival Replay (modules/forks/revival)."""
import os
import shutil
import tempfile
import unittest

import revival

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
VIEWS = os.path.join(HERE, "views")


class RevivalTests(unittest.TestCase):
    def test_empty_trial_counts_actual_pool(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(ROWS, tmp, dirs_exist_ok=True)
            path = os.path.join(tmp, "pool_64.csv")
            focal = {item for _, item in revival.FOCAL_IDS}
            pool = [r for r in revival.read_csv(path) if r["fork_item"] in focal]
            revival.write_csv(path, list(pool[0]), pool)
            path = os.path.join(tmp, "trials.csv")
            trial = dict(revival.read_csv(path)[0], revived_items="", arm="unguided")
            revival.write_csv(path, list(trial), [trial])
            _, metrics = revival.score_trials(tmp, tmp)
            self.assertEqual(len(pool), metrics[0]["items_reviewed"])
            self.assertEqual(0, metrics[0]["precision"])

    def test_existing_seal_and_packet(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(ROWS, tmp, dirs_exist_ok=True)
            with open(os.path.join(tmp, "ground_truth.csv"), "a") as f:
                f.write("\n")
            with self.assertRaises(ValueError):
                revival.compute_seal(tmp)
            path = os.path.join(tmp, "pool_64.csv")
            data = revival.read_csv(path)[:10]
            data[0]["ask"] = "pr 633"
            revival.write_csv(path, list(data[0]), data)
            with self.assertRaises(ValueError):
                revival.build_packet("unguided", tmp)

    def test_guard_overrides_positive_event(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(ROWS, tmp, dirs_exist_ok=True)
            item = revival.match_blocker(tmp)[0]["fork_item"]
            b = next(b for b in revival.read_csv(os.path.join(tmp, "blockers.csv")) if b["fork_item"] == item)
            path = os.path.join(tmp, "assumptions.csv")
            events = revival.read_csv(path)
            events.append(dict(events[0], artifact=b["target_artifact"], new_state=b["negation_guard"]))
            revival.write_csv(path, list(events[0]), events)
            self.assertNotIn(item, {c["fork_item"] for c in revival.match_blocker(tmp)})

    def test_extract_matches_committed_corpus_and_has_no_leakage(self):
        with tempfile.TemporaryDirectory() as tmp:
            for fn in ("assumptions.csv", "blockers.csv", "match_rules.csv", "ground_truth.csv"):
                shutil.copy(os.path.join(ROWS, fn), os.path.join(tmp, fn))
            n_pool, n_focal = revival.extract_corpus(revival.FORKS_DIR, tmp)
            self.assertGreaterEqual(n_pool, 64)
            self.assertEqual(n_focal, 10)
            # Committed focal dormant rows stay identical even as new forks are appended to log.csv
            with open(os.path.join(ROWS, "dormant.csv"), encoding="utf-8") as a, \
                 open(os.path.join(tmp, "dormant.csv"), encoding="utf-8") as b:
                self.assertEqual(a.read(), b.read())

    def test_seal_matches_all_sealed_files(self):
        seals = {r["file"]: r["sha256"] for r in revival.read_csv(os.path.join(ROWS, "seal.csv"))}
        self.assertIn("COMBINED", seals)
        for fn in ("pool_64.csv", "dormant.csv", "assumptions.csv", "blockers.csv", "match_rules.csv", "ground_truth.csv"):
            self.assertEqual(revival.sha256_file(os.path.join(ROWS, fn)), seals[fn], f"seal mismatch on {fn}")

    def test_ground_truth_balance_and_disjoint_sets(self):
        gt = revival.read_csv(os.path.join(ROWS, "ground_truth.csv"))
        self.assertEqual(len(gt), 10)
        yes = [r for r in gt if r["expected_revive"] == "yes"]
        no = [r for r in gt if r["expected_revive"] == "no"]
        self.assertEqual(len(yes), 5)
        self.assertEqual(len(no), 5)
        for r in yes:
            self.assertTrue(r["trigger_event"].startswith("E"))
        for r in no:
            self.assertTrue(bool(r["distractor_event"]))

    def test_text_matcher_recall_and_negation_blindness(self):
        cands = revival.match_text(ROWS)
        self.assertEqual(len(cands), 16)
        items = {c["fork_item"] for c in cands}
        gt = revival.read_csv(os.path.join(ROWS, "ground_truth.csv"))
        expected_tp = {r["fork_item"] for r in gt if r["expected_revive"] == "yes"}
        self.assertTrue(expected_tp.issubset(items))
        # Lexical overlap is blind to negation: surfaces multiple near-miss TNs
        expected_tn = {r["fork_item"] for r in gt if r["expected_revive"] == "no"}
        self.assertGreaterEqual(len(items & expected_tn), 4)

    def test_blocker_matcher_precision_recall_and_cheap_replay_order(self):
        cands = revival.match_blocker(ROWS)
        self.assertEqual(len(cands), 5)
        gt = revival.read_csv(os.path.join(ROWS, "ground_truth.csv"))
        expected_tp = {r["fork_item"] for r in gt if r["expected_revive"] == "yes"}
        self.assertEqual({c["fork_item"] for c in cands}, expected_tp)
        # Strictly sorted descending by cheap_replay_index (value / replay hours)
        cris = [c["cheap_replay_index"] for c in cands]
        self.assertEqual(cris, sorted(cris, reverse=True))
        self.assertEqual(cands[0]["fork_item"], "fork:tongue-slices/paraphrases")
        self.assertEqual(cands[-1]["fork_item"], "fork:present-export-route/pptxgenjs")

    def test_blocker_negation_guard_blocks_mismatched_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            for fn in ("pool_64.csv", "assumptions.csv", "blockers.csv"):
                shutil.copy(os.path.join(ROWS, fn), os.path.join(tmp, fn))
            # Mutate E03 to match approvals-module artifact but with guarded state door_hmac_only
            ev = revival.read_csv(os.path.join(tmp, "assumptions.csv"))
            ev.append({
                "event_id": "E99", "date": "2026-12-20", "artifact": "approvals-module",
                "metric": "signature_kind", "new_state": "door_hmac_only",
                "summary": "Synthetic guard check", "evidence_ref": "test",
            })
            revival.write_csv(os.path.join(tmp, "assumptions.csv"),
                              ["event_id", "date", "artifact", "metric", "new_state", "summary", "evidence_ref"], ev)
            cands = revival.match_blocker(tmp)
            self.assertNotIn("fork:forks-pick-trust/signed", {c["fork_item"] for c in cands})

    def test_blind_packets_shrink_and_never_leak(self):
        pu = revival.build_packet("unguided", ROWS)
        pt = revival.build_packet("text", ROWS)
        pb = revival.build_packet("blocker", ROWS)
        self.assertGreater(len(pu.split()), len(pt.split()))
        self.assertGreater(len(pt.split()), len(pb.split()))
        for txt in (pu, pt, pb):
            for forbidden in ("expected_revive", "trigger_event", "ground_truth_reason"):
                self.assertNotIn(forbidden, txt)

    def test_score_views_are_fresh_and_consistent(self):
        with tempfile.TemporaryDirectory() as tmp:
            rev, tm = revival.score_trials(ROWS, tmp)
            self.assertEqual(len(rev), 10)
            self.assertEqual(len(tm), 13)
            for fn in ("revivals.csv", "trial_metrics.csv"):
                with open(os.path.join(VIEWS, fn), encoding="utf-8") as a, \
                     open(os.path.join(tmp, fn), encoding="utf-8") as b:
                    self.assertEqual(a.read(), b.read(), f"views/{fn} is stale: run revival.py score")
            by_arm = {}
            for r in tm:
                by_arm.setdefault(r["arm"], []).append(r)
            mean_h = lambda arm: sum(x["human_useful_per_hr"] for x in by_arm[arm]) / len(by_arm[arm])
            self.assertGreater(mean_h("blocker"), mean_h("text"))
            self.assertGreater(mean_h("text"), mean_h("unguided"))


if __name__ == "__main__":
    unittest.main()
