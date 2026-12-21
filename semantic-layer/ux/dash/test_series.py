"""Contract checks for Studio's ordered-series operators, without a DOM."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which('node'), 'Node required for dashboard JS')
class SeriesTest(unittest.TestCase):
    def test_contract(self):
        subprocess.run(['node', '-e', """
const S=require('./series.js'), assert=require('node:assert/strict')
const rows=[['A',5],['B',10],['A',2]]
const totals=S.sumBy(rows,r=>r[0],r=>r[1])
assert.deepEqual(S.pair(totals,['A','B'],'B',1),[7,10])
assert.equal(S.pair(totals,['A','C','B'],'B',1),null)
assert.throws(()=>S.sumBy(rows,r=>r[0],r=>NaN))
assert.throws(()=>S.path([],1,'orphan'))
const current=['A','x']
assert.deepEqual(S.path(current,0,'B'),['B'])
assert.deepEqual(current,['A','x'])
const rules={weekStart:1,thresholds:[[28,'Days'],[90,'Weeks'],[null,'Months']]}
assert.deepEqual(S.calendar('2024-02-28','2024-03-01',rules,'Default').ticks,
                 ['2024-02-28','2024-02-29','2024-03-01'])
assert.deepEqual(S.calendar('2024-12-29','2025-01-01',rules,'Weeks').ticks,
                 ['2024-12-23','2024-12-30'])
assert.equal(S.duration(1445),'24h 05')
assert.equal(S.taper(1,9,10,0,2),'1,10 9,8 9,12 1,10')
"""], cwd=Path(__file__).parent, check=True)
