"""Compile the sealed directory and sample workspace into an offline page."""
from pathlib import Path
import json
import re

here = Path(__file__).parent
parts = re.findall(r'^- \[(.*?)\]\((.*?)\) — (.*)$', (here / 'PLAN.md').read_text(), re.M)
assert len(parts) == 27
for _, path, _ in parts:
    assert (here / path).exists(), path
model = json.loads((here / 'sample.json').read_text())
model['parts'] = parts
(here / 'index.html').write_text((here / 'relay.html').read_text().replace(
    '/*DATA*/', json.dumps(model, ensure_ascii=False).replace('<', r'\u003c')))
