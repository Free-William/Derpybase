"""B35 decimal probe, including all twelve float-first false acceptances."""
import unittest

import compile as compiler
import derpish
import ticketing


class SeatImport(unittest.TestCase):
    def test_original_tokens(self):
        import seat_import
        lang = derpish.Language(packs=["ticketing"])
        key = "seat counts", ticketing.SCOPE
        compiled = compiler.load_python(lang, *key, data="sandbox")
        fields = ("size", "booked", "cancelled")
        cases = []
        for n in (5, 2**53, 2**63 - 2):
            for booked in (n-1, n, n+1):
                for cancelled in (0, 1, n-1, n):
                    expected = ((n-booked+cancelled, None) if cancelled <= booked <= n
                                else (None, "bad seat counts"))
                    cases.append(([str(n), str(booked), str(cancelled)], expected))
        for i, field in enumerate(fields):
            for token in ("2.0", "2.5", "541"[i] + ".0", "541"[i] + ".5", "541"[i] + ".00000000000000001"):
                tokens = ["5", "4", "1"]
                tokens[i] = token
                cases.append((tokens, (None, f"{field} {token!r} is not a whole number")))
        rows = []
        for tokens, expected in cases:
            source = dict(zip(fields, tokens))
            row = seat_import.read_counts(source)
            self.assertEqual(list(source.values()), tokens)
            rows.append(row)
            for result in (derpish.run(lang, *key, {"row": row}, data="sandbox"), compiled(row)):
                actual = (None, result.note) if isinstance(result, derpish.Held) else (result, None)
                self.assertEqual(actual, expected, source)
        self.assertEqual(list(compiler.run_sql_rows(lang, *key, rows, data="sandbox")), [e for _, e in cases])


if __name__ == "__main__":
    unittest.main()
