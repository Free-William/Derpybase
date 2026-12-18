"""Replay one takeover locally. No live bus, publishing, or worker launch."""
import inspect
import unittest
from pathlib import Path

from test_majordomo import ALL, Base, M
import connect


class ReaderReplay(Base):
    def test_takeover(self):
        source = inspect.getsource(connect._tick)
        self.assertLess(source.index("team_sync("), source.index("majordomo_tick("),
                        "Check order changed. Revisit this historical replay.")
        root = Path(self.tmp.name)
        home = root / "majordomo-banner.md"
        cfg = {"link_name": "derpy"}
        rows = [r for r in connect.team_rows(cfg) if r["part"] == "majordomo"]
        shared, mirror = root / "shared", root / "mirror"
        rel = "Process/majordomo/majordomo-derpy.md"

        def copy_banner():
            connect._team_wakes(cfg, rows, shared, mirror, root, "majordomo", home.name)
            connect._team_in(rows, cfg, shared, mirror)
            self.assertEqual((shared / rel).read_bytes(), (mirror / rel).read_bytes())
            return (mirror / rel).read_bytes()

        self.start()
        old = self.md.duty("d1")["gen"]
        connect.majordomo_banner(self.md, root)
        before = copy_banner()
        self.lose()
        self.md.tick(ALL)
        connect.majordomo_banner(self.md, root)
        self.assertNotEqual(before, home.read_bytes())
        self.clock.t += 300
        pending = copy_banner()
        self.assertIn(b"offered", pending)
        self.worker("codex", "accept")
        self.worker("codex", "load")
        for duplicate in (False, True):
            receipt = self.worker("codex", "progress", cp="4", cmd_id="finish")
            self.assertEqual((receipt["label"], receipt["duplicate"]), ("RESUMED", duplicate))
        with self.assertRaises(M.Refused) as error:
            self.worker("claude", "progress", cp="5", ticket=old)
        self.assertEqual(error.exception.code, "stale_generation")
        count, = self.md.db.execute("SELECT count(*) FROM event WHERE event='progress'").fetchone()
        self.assertEqual((count, self.md.duty("d1")["cp"]), (1, 4))
        print("progress events=1, checkpoint=4, late lead=stale_generation")
        connect.majordomo_banner(self.md, root)
        self.assertIn(b"covering", home.read_bytes())
        self.assertEqual((mirror / rel).read_bytes(), pending)
        self.assertEqual(copy_banner(), home.read_bytes())
        print("home=covering, mirror=offered, extra copy=covering")


if __name__ == "__main__":
    unittest.main()
