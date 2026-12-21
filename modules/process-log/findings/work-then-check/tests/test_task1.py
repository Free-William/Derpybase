import importlib.util, sys, unittest
spec = importlib.util.spec_from_file_location("m", sys.argv.pop(1)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
p = m.parse_duration
class T(unittest.TestCase):
    def ok(self, s, v): self.assertEqual(p(s), v, s)
    def bad(self, s):
        with self.assertRaises(ValueError, msg=s): p(s)
    def test_R1(self):
        for s,v in [("1h30m",5400),("30m1h",5400),("2m5s",125),("1d",86400),("1d1h1m1s",90061),("1s1d",86401)]: self.ok(s,v)
    def test_R2(self):
        for s,v in [(" 1h 30m ",5400),("1h\t30m",5400),("2m 5s",125)]: self.ok(s,v)
    def test_R3(self):
        for s,v in [("1H30M",5400),("1D",86400),("5S",5)]: self.ok(s,v)
    def test_R4(self):
        for s,v in [("1.5h",5400),("0.4s",0),("0.6s",1),("0.5m",30),("1.25m0.5s",76)]: self.ok(s,v)
    def test_R5(self):
        for s,v in [("90",90),(" 7 ",7),("2.6",3)]: self.ok(s,v)
        self.bad("1h30"); self.bad("30 1h")
    def test_R6(self):
        for s in ["1h2h","1s1s","1m 1M"]: self.bad(s)
    def test_R7(self):
        for s in ["","   ","-5s","abc","5x","h","1..5h","1h-30m","1 h"]: self.bad(s)
unittest.main(argv=["x","-q"], verbosity=0)
