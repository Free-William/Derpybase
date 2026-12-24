"""Build a file:// catalog directly from the sealed coverage rows."""
import json, re
from pathlib import Path
here = Path(__file__).resolve().parent
rows = re.findall(r'^- (\w+) / \[([^]]+)\]\((.*?)\) — (.*)$',
                  (here/'PLAN.md').read_text(encoding='utf8'), re.M)
assert len(rows) == 27
assert all((here/r[2]).exists() for r in rows)
(here/'catalog.js').write_text('const catalog = '+json.dumps(rows, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
