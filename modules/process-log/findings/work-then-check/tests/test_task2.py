import importlib.util, sys, unittest
spec = importlib.util.spec_from_file_location("m", sys.argv.pop(1)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
f = m.format_table
class T(unittest.TestCase):
    def test_R1_R2_R3(self):
        out = f(["a","bb"], [["xyz", "q"]])
        self.assertEqual(out, "a   | bb\n----+---\nxyz | q")
    def test_R4_numbers_right(self):
        out = f(["name","n"], [["a", 5], ["bb", 123]])
        self.assertEqual(out, "name | n\n-----+----\na    |   5\nbb   | 123".replace("-----+----","-----+----"[:0]+"-----+----"))
    def test_R4_headers_left(self):
        out = f(["n"], [[12345]])
        self.assertEqual(out.split("\n")[0], "n")
        self.assertEqual(out.split("\n")[2], "12345")
    def test_R5(self):
        out = f(["x","y","z"], [[1.5, True, False]])
        self.assertEqual(out.split("\n")[2], "1.50 | yes | no")
    def test_R5_bool_left(self):
        out = f(["flag"], [[True]])
        self.assertEqual(out.split("\n")[2], "yes")
        out = f(["fl"], [[True], [10]])
        self.assertEqual(out.split("\n")[2:], ["yes", " 10"])
    def test_R6(self):
        out = f(["a","b"], [[None, "x"]])
        self.assertEqual(out.split("\n")[2], "  | x")
    def test_R7(self):
        out = f(["long","b"], [["x", None], ["y", ""]])
        self.assertFalse(any(l != l.rstrip() for l in out.split("\n")))
        self.assertFalse(out.endswith("\n"))
    def test_R8(self):
        out = f(["a","b","c"], [["x"]])
        self.assertEqual(out.split("\n")[2], "x |   |".rstrip())
        with self.assertRaises(ValueError): f(["a"], [["x","y"]])
unittest.main(argv=["x","-q"], verbosity=0)
