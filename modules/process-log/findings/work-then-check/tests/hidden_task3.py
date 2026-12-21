import importlib.util, sys, unittest
spec = importlib.util.spec_from_file_location("m", sys.argv.pop(1)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
c = m.compare_versions
class T(unittest.TestCase):
    def lt(self, a, b):
        self.assertEqual(c(a,b), -1, (a,b)); self.assertEqual(c(b,a), 1, (b,a))
    def bad(self, s):
        with self.assertRaises(ValueError, msg=s): c(s, "1.0.0")
    def test_R1(self):
        self.lt("1.9.0","1.10.0"); self.lt("1.0.0","2.0.0"); self.lt("2.1.1","2.1.2"); self.assertEqual(c("1.2.3","1.2.3"),0)
    def test_R2(self):
        self.lt("1.0.0-alpha","1.0.0"); self.lt("1.0.0","1.0.1-alpha"); self.lt("1.0.0-rc.1","1.0.0")
    def test_R3(self):
        self.lt("1.0.0-alpha.2","1.0.0-alpha.10"); self.lt("1.0.0-9","1.0.0-10")
    def test_R4(self):
        self.lt("1.0.0-1","1.0.0-alpha"); self.lt("1.0.0-alpha.1","1.0.0-alpha.beta"); self.lt("1.0.0-Beta","1.0.0-alpha"); self.lt("1.0.0-beta.11","1.0.0-rc.1")
    def test_R5(self):
        self.lt("1.0.0-alpha","1.0.0-alpha.1"); self.lt("1.0.0-alpha.beta","1.0.0-alpha.beta.1")
    def test_R6(self):
        self.assertEqual(c("1.0.0+a","1.0.0+b"),0); self.assertEqual(c("1.0.0-rc.1+exp.sha.5114f85","1.0.0-rc.1"),0); self.lt("1.0.0-alpha+z","1.0.0+a")
    def test_R7(self):
        for s in ["1.0","1.0.0.0","01.0.0","1.00.0","1.0.0-01","1.0.0-alpha..1","1.0.0-","1.0.0+","1.0.0-al_pha"," 1.0.0","1.0.0 ","","a.b.c","-1.0.0","1.0.0+bu ild"]: self.bad(s)
    def test_R8(self):
        self.assertEqual(c("1.0.0-x-y-z.--","1.0.0-x-y-z.--"),0); self.lt("1.0.0-x","1.0.0-x-y"); self.assertEqual(c("1.0.0+a-b","1.0.0"),0); self.lt("1.0.0--","1.0.0-a")
unittest.main(argv=["x","-q"], verbosity=0)
