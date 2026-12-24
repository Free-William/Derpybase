import unittest
from pathlib import Path
from unittest.mock import Mock

import catchup
import process


class Catchup(unittest.TestCase):
    def test_every_cursor(self):
        rows = process.changes()
        for seen in range(len(rows) + 1):
            packet = catchup.digest(seen, rows)
            self.assertEqual(packet.count("\n"), len(rows) - seen + int(seen < len(rows)))
            for row, line in zip(rows[seen:], packet.splitlines()[1:]):
                self.assertTrue(line.startswith("#" + row["n"] + " ["))
                self.assertIn(row["affects"], line)
                self.assertTrue(line.endswith(row["change"]))
            if seen < len(rows):
                self.assertIn("wait for approval", packet)
                self.assertIn(f"process-seen: {len(rows)}", packet)

    def test_stale_sources(self):
        rows = process.changes()
        for seen, minimum in [(-1, 0), (len(rows), 0), (0, len(rows))]:
            with self.assertRaises(ValueError):
                catchup.digest(seen, rows[:-1], minimum)

    def test_header(self):
        self.assertEqual(catchup.header(Path(__file__).with_name("PROCESS.md")), process.latest())
        bad = Mock()
        bad.read_text.return_value = "## Changes\nLatest: **#100**"
        with self.assertRaises(ValueError):
            catchup.header(bad)


if __name__ == "__main__":
    unittest.main()
