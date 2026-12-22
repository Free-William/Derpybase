"""Build from grouped facts. Optionally refresh W07 from the pinned CSV."""
from pathlib import Path
import csv, json, sys
from collections import Counter
from datetime import datetime
from urllib.parse import unquote

here = Path(__file__).resolve().parent
ux = here.parents[3] / 'semantic-layer/ux'
sys.path.insert(0, str(ux / 'pagekit'))
import pagekit

if len(sys.argv) > 1:
    sums = Counter()
    with open(sys.argv[1], encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            month = datetime.strptime(row['Order Date'], '%m/%d/%Y').strftime('%Y-%m')
            sums[row['Category'], month, row['Sub-Category']] += int(row['Sales'][1:].replace(',', ''))
    (here/'W07/facts.json').write_text('[\n'+',\n'.join(json.dumps([*k,v]) for k,v in sorted(sums.items()))+'\n]\n')

with (here.parents[1]/'rows/workouts.csv').open(encoding='utf8') as f:
    kit = {r['id']:r for r in csv.DictReader(f)}
sys.path.insert(0, str(ux / 'feel'))
import feel_rows   # Studio's shared sound cues and engine, so these pages keep the one remembered switch
feel = ('window.FEEL_ROWS=' + json.dumps(feel_rows.tables(('themes', 'sound_packs', 'motion_sets', 'tricks', 'cues')), separators=(',', ':'), ensure_ascii=False) + ';\n'
        + pagekit.read(ux / 'feel' / 'feel.js') + '\n')
for folder in sorted(here.glob('W0?')):
    layer = json.loads((folder/'layer.json').read_text(encoding='utf8'))
    source = kit[layer['source']]['data_files']
    entry = kit[folder.name]
    layer.update(id=folder.name, author=entry['author'], link=entry['challenge_url'],
                 file=unquote(source.split('/')[-1]), url=source,
                 facts=json.loads((folder/'facts.json').read_text(encoding='utf8')))
    page = pagekit.fill(pagekit.read(here/'page.html'), {
        '@STYLE@':pagekit.read(here/'style.css'),
        '@KIT@':pagekit.script(feel + pagekit.read(ux/'dash/series.js')),
        '@DATA@':pagekit.js(layer, separators=(',',':')),
        '@VIEW@':pagekit.script(pagekit.read(here/'view.js'))})
    (folder/'index.html').write_text(page,encoding='utf8')
