# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""site/apps.csv, the one list of apps the preview site and the Hugging Face Space ship: rows that can't collide or
point nowhere, and a stage run that keeps tests and scripts out and drops a failed build without stopping the rest.

    python3 site/test_apps.py
"""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_site  # noqa: E402

KINDS = {"app", "kit", "code"}
# names the site already uses at its top level, which no app folder may take
TAKEN = {"images", "songs", "pieces", "index.html", "all.html", "map.html", "groovy.html", "guide.json", "guide.txt"} | set(build_site.PAGES)


class Rows(unittest.TestCase):
    rows = build_site.apps()

    def test_columns_and_kinds(self):
        self.assertEqual(list(self.rows[0]), ["key", "kind", "dir", "as", "build", "leave", "link", "title", "what"])
        for a in self.rows:
            self.assertIn(a["kind"], KINDS, a["key"])
            self.assertTrue(a["what"], a["key"])

    def test_keys_and_folders_unique_and_free(self):
        keys = [a["key"] for a in self.rows]
        self.assertEqual(len(keys), len(set(keys)))
        names = [build_site.folder(a) for a in self.rows if a["dir"]]
        self.assertEqual(len(names), len(set(names)), names)
        self.assertFalse(set(names) & TAKEN)

    def test_each_kind_has_what_it_needs(self):
        for a in self.rows:
            if a["kind"] == "code":
                self.assertTrue(a["link"].startswith("https://github.com/Free-William/Derpybase/"), a["key"])
                self.assertFalse(a["dir"] or a["build"], a["key"])
            elif a["kind"] == "kit":
                self.assertFalse(a["title"] or a["link"], a["key"])
                self.assertTrue(os.path.isdir(os.path.join(build_site.ROOT, a["dir"])), a["key"])
            else:
                self.assertTrue(a["title"] and a["link"] and not a["link"].startswith(("/", "http")), a["key"])
                if a["dir"]:
                    self.assertEqual(a["link"].split("/")[0], build_site.folder(a), a["key"])

    def test_built_rows_build_outside_the_source(self):
        for a in self.rows:
            if a["build"]:
                self.assertTrue(a["dir"].startswith("_build/"), a["key"])
                for cmd in a["build"].split(";"):
                    argv = cmd.split()
                    self.assertIn(argv[0], ("python", "python3"), a["key"])
                    self.assertTrue(os.path.isfile(os.path.join(build_site.ROOT, argv[1])), argv[1])
            else:
                self.assertFalse(a["dir"].startswith("_build/"), a["key"])


class Stage(unittest.TestCase):
    def test_stage_skips_tests_and_scripts_and_survives_a_failed_build(self):
        tmp = tempfile.mkdtemp()
        try:
            rows = [
                {"key": "ok", "kind": "app", "dir": "semantic-layer/ux/voice", "as": "", "build": "", "leave": "", "link": "voice/demo.html", "title": "t", "what": "w"},
                {"key": "bad", "kind": "app", "dir": "_build/bad", "as": "", "build": "python3 -c raise", "leave": "", "link": "bad/index.html", "title": "t", "what": "w"},
                {"key": "gone", "kind": "app", "dir": "", "as": "", "build": "", "leave": "", "link": "voice/nowhere.html", "title": "t", "what": "w"},
                {"key": "c", "kind": "code", "dir": "", "as": "", "build": "", "leave": "", "link": "https://github.com/Free-William/Derpybase", "title": "t", "what": "w"},
            ]
            with mock.patch.object(build_site, "STAGE", tmp + "/_apps"), mock.patch.object(build_site, "apps", lambda: rows), \
                    mock.patch.object(build_site, "ROOT", build_site.ROOT):
                got = [a["key"] for a in build_site.stage_apps()]
            self.assertEqual(got, ["ok", "c"])
            staged = os.listdir(tmp + "/_apps/voice")
            self.assertIn("demo.html", staged)
            self.assertFalse([f for f in staged if f.startswith("test_") or f.endswith(".py")], staged)
            line, more = build_site.apps_html([r for r in rows if r["key"] in got])
            self.assertIn("one more app", line)
            self.assertIn("In the code", more)
        finally:
            shutil.rmtree(tmp)
            shutil.rmtree(os.path.join(build_site.ROOT, "_build", "bad"), ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
