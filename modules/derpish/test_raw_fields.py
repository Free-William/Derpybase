import unittest

import compile as compiler
import derpish as d


class RawFields(unittest.TestCase):
    def test_rolls(self):
        lang = d.Language(packs=["ironsworn"])
        for key, spec in lang.programs.items():
            if not key[1].startswith("games/ironsworn"):
                continue
            cols = compiler.sql_fields(lang, *key, data="sandbox")
            row = dict.fromkeys(cols, 2)
            run = compiler.load_python(lang, *key, data="sandbox")
            self.assertEqual(compiler.run_sql_rows(lang, *key, [row], data="sandbox"), [(run(row), None)])
            for field in cols:
                for bad in ("01", b"1", 1.0, None, -2**63, "1\0tail"):
                    sample = dict(row, **{field: bad})
                    with self.subTest(key=key, field=field, bad=bad):
                        self.assertIsInstance(run(sample), d.Held)
                        self.assertIsInstance(d.run(lang, *key, {spec["takes"]: sample}, data="sandbox"), d.Held)
                        [(value, reason)] = compiler.run_sql_rows(lang, *key, [sample], data="sandbox")
                        self.assertIsNone(value)
                        self.assertIn(field, reason)

    def test_typed_inputs(self):
        for pack, name, scope, field in [
            ("healthcare", "missing stay kind", "healthcare/gearwell/stays", "clm_type_cd"),
            ("population-health", "is unclassified year", "healthcare/population health", "risk_tier"),
            ("studio-suite", "is the picked one", "studio/suite", "town"),
            ("ironsworn", "companion can help", "games/ironsworn", "health"),
        ]:
            lang = d.Language(packs=[pack])
            if pack == "studio-suite":
                lang.context[scope, "picked field"]["value"] = field
                lang.context[scope, "picked value"]["value"] = "1"
            for bad in (False, True, d.Held("upstream"), 2**63, float("nan")):
                with self.assertRaisesRegex(compiler.SQLTableError, "upstream" if isinstance(bad, d.Held) else field):
                    compiler.run_sql_rows(lang, name, scope, [{field: bad}])
            for value in ("1", b"1", 1, None):
                py = compiler.load_python(lang, name, scope, data="sandbox")({field: value})
                [(answer, *notes)] = compiler.run_sql_rows(lang, name, scope, [{field: value}])
                reason = notes[0] if notes else None
                if isinstance(py, d.Held):
                    self.assertIsNone(answer)
                    self.assertTrue(reason)
                else:
                    self.assertEqual((answer, reason), (py, None))

    def test_checked_lanes(self):
        from findings import bits
        from findings.metal import lower

        lang = d.Language(packs=["ironsworn"])
        key = "is a match", "games/ironsworn", "roll"
        rows = [{"challenge one": v, "challenge two": v}
                for v in ("1", 1.0, b"1", True, None, 1, d.Held("prior"))]
        report = bits.check_planes(lang, *key, rows)
        self.assertEqual(report["agree"], len(rows))
        self.assertEqual(report["held"], 6)
        packed = lower.Program(lang, *key).encode(rows)
        self.assertEqual(packed["challenge one"][1], [False] * 5 + [True, False])
