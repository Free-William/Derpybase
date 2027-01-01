# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""pagekit: each check with a known-bad input it must refuse.  python semantic-layer/ux/pagekit/test_pagekit.py"""
import os
import tempfile
import unittest

import pagekit as P


class Escape(unittest.TestCase):
    def test_js_cannot_close_the_script(self):
        self.assertEqual(P.js({"a": "</script><b>"}), '{"a": "<\\/script><b>"}')
        self.assertNotIn("</", P.js(["</style>", "</SCRIPT"]))

    def test_js_escapes_html_comment_and_line_separators_as_valid_json(self):
        import json
        payload = {"ask": "Label <!--<script> test\u2028line\u2029para</script>"}
        encoded = P.js(payload, ensure_ascii=False)
        self.assertNotIn("<!--", encoded)
        self.assertNotIn("</", encoded)
        self.assertNotIn("\u2028", encoded)
        self.assertNotIn("\u2029", encoded)
        self.assertEqual(json.loads(encoded), payload)

    def test_js_passes_dump_options(self):
        self.assertEqual(P.js({"b": 1, "a": "é"}, sort_keys=True, ensure_ascii=False, separators=(",", ":")), '{"a":"é","b":1}')

    def test_script_text(self):
        self.assertEqual(P.script("x='</script>';y='</div>'"), "x='<\\/script>';y='</div>'")

    def test_script_any_case(self):
        self.assertEqual(P.script("a='</SCRIPT>';b='</Script'"), "a='<\\/SCRIPT>';b='<\\/Script'")

    def test_script_refuses_comment_then_script(self):
        for text in ("<!--<script>", "a<!--b\nconst label = '<ScRiPt >';"):
            with self.subTest(text=text), self.assertRaisesRegex(SystemExit, "widget.js"):
                P.script(text, source="widget.js")
        for text in ("a<!--b", "'<script>'", "'<script>'; a<!--b"):
            self.assertEqual(P.script(text), text)

    def test_write_uses_lf(self):
        p = os.path.join(tempfile.mkdtemp(), "p.html")
        P.write(p, "a\nb\n")
        with open(p, "rb") as f:
            self.assertEqual(f.read(), b"a\nb\n")


class Fill(unittest.TestCase):
    def test_data_page_checks_the_slot_before_overwriting_output(self):
        with tempfile.TemporaryDirectory() as folder:
            template, out = (os.path.join(folder, f) for f in ("t.html", "out.html"))
            P.write(template, "<script>/*DATA*/null</script>")
            P.write_data(template, out, {"x": "é</a>"}, ensure_ascii=False)
            expected = '<script>{"x":"é<\\/a>"}</script>'
            self.assertEqual(P.read(out), expected)
            for bad in ("", "/*DATA*/null" * 2):
                P.write(template, bad)
                with self.assertRaisesRegex(SystemExit, "t.html"):
                    P.write_data(template, out, {})
                self.assertEqual(P.read(out), expected)
            P.write(template, "const D = __DATA__;")
            P.write_data(template, out, {"ok": True}, marker="__DATA__", separators=None)
            self.assertEqual(P.read(out), 'const D = {"ok": true};')

    def test_fills_in_order(self):
        self.assertEqual(P.fill("<a>/*A*/</a><b>/*B*/</b>", {"/*A*/": "1", "/*B*/": "2"}), "<a>1</a><b>2</b>")

    def test_missing_marker_stops_the_build(self):
        with self.assertRaises(SystemExit) as e:
            P.fill("<a>/*A*/</a>", {"/*A*/": "1", "/*B*/": "2"}, "x.html")
        self.assertIn("/*B*/", str(e.exception))
        self.assertIn("x.html", str(e.exception))

    def test_doubled_marker_stops_the_build(self):
        with self.assertRaises(SystemExit) as e:
            P.fill("/*A*/ and /*A*/", {"/*A*/": "1"})
        self.assertIn("found 2", str(e.exception))


class Slots(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        for name, text in {"a.css": "a{}", "b.css": "b{}", "x.js": "s='</script>'", "y.js": "t=1", "m.json": '{"k":"</b>"}',
                           "t.html": "<style>/*CSS*/</style><script>/*JS*/</script><script>/*M*/</script>/*F*/"}.items():
            with open(os.path.join(self.d, name), "w", encoding="utf-8") as f:
                f.write(text)

    def slots(self, body):
        p = os.path.join(self.d, "slots.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write("marker,kind,sources,join,why\n" + body)
        return p

    def test_script_checks_joined_sources(self):
        P.write(os.path.join(self.d, "x.js"), "a<!--b")
        P.write(os.path.join(self.d, "y.js"), "const label = '<SCRIPT>';")
        slots = self.slots("/*JS*/,script,x.js|y.js,nl,code\n")
        with self.assertRaisesRegex(SystemExit, "x[.]js.*y[.]js"):
            P.build(os.path.join(self.d, "t.html"), slots)

    def test_every_kind(self):
        p = self.slots("/*CSS*/,text,a.css|b.css,,styles\n/*JS*/,script,x.js|y.js,nl,code\n/*M*/,json,m.json,,data\n/*F*/,fn,f,,computed\n")
        out = P.build(os.path.join(self.d, "t.html"), p, {"f": lambda page: str(page.count("<script>"))})
        self.assertEqual(out, "<style>a{}b{}</style><script>s='<\\/script>'\nt=1</script><script>{\"k\":\"<\\/b>\"}</script>2")

    def test_fn_sees_the_page_so_far(self):
        p = self.slots("/*CSS*/,text,a.css,,s\n/*F*/,fn,f,,c\n/*JS*/,script,y.js,,j\n/*M*/,json,m.json,,d\n")
        out = P.build(os.path.join(self.d, "t.html"), p, {"f": lambda page: "A" if "a{}" in page and "/*JS*/" in page else "B"})
        self.assertTrue(out.endswith("A"))

    def test_unknown_kind_refused(self):
        with self.assertRaises(SystemExit):
            P.build(os.path.join(self.d, "t.html"), self.slots("/*CSS*/,style,a.css,,s\n"))

    def test_blank_sources_refused(self):
        with self.assertRaises(SystemExit):
            P.build(os.path.join(self.d, "t.html"), self.slots("/*CSS*/,text,,,s\n"))

    def test_unknown_function_refused(self):
        with self.assertRaises(SystemExit) as e:
            P.build(os.path.join(self.d, "t.html"), self.slots("/*F*/,fn,nope,,c\n"), {})
        self.assertIn("nope", str(e.exception))

    def test_missing_source_file_fails(self):
        with self.assertRaises(OSError):
            P.build(os.path.join(self.d, "t.html"), self.slots("/*CSS*/,text,gone.css,,s\n"))

    def test_slot_marker_missing_in_template(self):
        with self.assertRaises(SystemExit):
            P.build(os.path.join(self.d, "t.html"), self.slots("/*NOPE*/,text,a.css,,s\n"))


class RealSlots(unittest.TestCase):
    def test_studio_slots_are_valid_rows(self):
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio_slots.csv")
        rows = P.rows(p)
        self.assertEqual(len({r["marker"] for r in rows}), len(rows), "a marker listed twice")
        base = os.path.dirname(p)
        for r in rows:
            if r["kind"] in ("text", "script"):  # json slots read build outputs (store.json is written by studio_bridge.py)
                for s in r["sources"].split("|"):
                    self.assertTrue(os.path.exists(os.path.join(base, s)), "%s: %s is missing" % (r["marker"], s))


if __name__ == "__main__":
    unittest.main()
