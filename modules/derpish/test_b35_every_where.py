"""B35 every where must preserve uncertainty even after a definite no."""
import sqlite3
import unittest
import compile as cp
import derpish as dl
from test_all_holds import program
from test_counted_totals import paths


class EveryWhere(unittest.TestCase):
    def test_predicate(self):
        t = dl.Language()
        program(t,'check scan','row',[('flag','field','row|"flag"'),
                    ('bad','field','row|"bad"'), ('answer','held when','bad|flag|"invalid scan"')])
        key = program(t,'check all','rows',[('answer','every where','rows|check scan')])
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('create table scans(flag,bad)')
        for flags,expected in [([],True), ([(1,0)],True), ([(0,0)],False),
                               ([(0,0),(1,1)],'invalid scan'), ([(1,1),(0,0)],'invalid scan')]:
            rows = [dict(flag=f,bad=b) for f,b in flags]
            for name,fn,H in paths(t,key):
                with self.subTest(engine=name, flags=flags):
                    v = fn(rows=rows)
                    self.assertEqual(v.note if isinstance(v,H) else v,expected)
            db.execute('delete from scans')
            db.executemany('insert into scans values (?,?)',flags)
            with self.subTest(engine='sqlite',flags=flags):
                got = db.execute(cp.to_sql(t,*key,'scans')).fetchone()
                self.assertEqual(got,(None,expected) if isinstance(expected,str) else (expected,None))

    def test_missing_note_and_combined_holds(self):
        t = dl.Language()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('create table scans(flag, bad, msg)')
        program(t, 'read scan', 'row', [
            ('flag', 'field', 'row|"flag"'), ('bad', 'field', 'row|"bad"'),
            ('msg', 'field', 'row|"msg"'), ('answer', 'held when', 'bad|flag|msg')])
        program(t, 'reject', 'x', [('answer', 'held when', '1|x|"pred bad"')])
        for scalar, flags, expected in [
                (False, [(0, 1, None), (1, 0, 'ok')], 'held, no reason given'),
                (True, [(1, 1, None)], 'held, no reason given'),
                (True, [(1, 1, None), (2, 0, 'ok')], 'held, no reason given; pred bad'),
                (True, [(1, 1, 'item bad'), (2, 0, 'ok')], 'item bad; pred bad'),
                (True, [(1, 1, 'z'), (2, 0, 'ok'), (3, 1, 'a'), (4, 1, 'z')], 'a; pred bad; z'),
                (True, [(1, 1, 'only')], 'only')]:
            steps = ([('xs', 'each', 'rows|read scan'), ('answer', 'every where', 'xs|reject')]
                     if scalar else [('answer', 'every where', 'rows|read scan')])
            key = program(t, 'check all', 'rows', steps)
            rows = [dict(flag=f, bad=b, msg=m) for f,b,m in flags]
            db.execute('delete from scans')
            db.executemany('insert into scans values (?,?,?)', flags)
            for name, fn, H in paths(t, key):
                with self.subTest(engine=name, flags=flags):
                    self.assertEqual(fn(rows=rows), H(expected))
            with self.subTest(engine='sqlite', flags=flags):
                self.assertEqual(db.execute(cp.to_sql(t, *key, 'scans')).fetchone(),
                                 (None, expected))

    def test_null_batch_reason(self):
        t = dl.Language()
        program(t, 'read msg', 'row', [('answer', 'field', 'row|"msg"')])
        program(t, 'ignore input', 'row', [('answer', 'is', '1|1')])
        key = program(t, 'check batch', 'rows', [
            ('msgs', 'each', 'rows|read msg'), ('why', 'first of', 'msgs'),
            ('batch', 'held when', '1|rows|why'), ('answer', 'every where', 'batch|ignore input')])
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('create table scans(msg)')
        db.execute('insert into scans values (NULL)')
        for name, fn, H in paths(t, key):
            with self.subTest(engine=name):
                self.assertEqual(fn(rows=[dict(msg=None)]), H('held, no reason given'))
        self.assertEqual(db.execute(cp.to_sql(t, *key, 'scans')).fetchone(),
                         (None, 'held, no reason given'))

    def test_held_items(self):
        t = dl.Language()
        program(t,'ignore input','row',[('answer','is','1|1')])
        key = program(t,'check all','rows',[('answer','every where','rows|ignore input')])
        for name,fn,H in paths(t,key):
            with self.subTest(engine=name):
                self.assertEqual(fn(rows=[H('z'),H('a'),H('z')]).note,'a; z')
                self.assertEqual(fn(rows=H('batch')).note,'batch')


if __name__ == '__main__':
    unittest.main()
