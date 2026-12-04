import json
import os
import subprocess
import sys
m=open('store.json').read().replace('</','<\\/')
page=open('app.html').read().replace('/*MODEL*/',m)
# The chart engine (viz/viz.js, library-free) and its styles; Cytoscape.js (MIT, vendored with its licence) for network views.
page=page.replace('<script>/*VIZJS*/</script>','<script>'+open(os.path.join('viz','viz.js')).read().replace('</script','<\\/script')+'</script>')
page=page.replace('/*VIZCSS*/',open(os.path.join('viz','viz.css')).read())
# Snap: the Build shelves as pieces that snap together (snap/snap.js runs after the main script and uses its globals).
page=page.replace('/*SNAPCSS*/',''.join(open(os.path.join('snap',f)).read() for f in ('snap.css','links.css','pull.css')))
page=page.replace('<script>/*SNAPJS*/</script>','<script>'+'\n'.join(open(os.path.join('snap',f)).read() for f in ('snap.js','links.js','pull.js')).replace('</script','<\\/script')+'</script>')
# Dashboard slicers and click-to-cross-filter (dash/dash.js runs after snap and wraps the dashboard's globals).
page=page.replace('/*DASHCSS*/',open(os.path.join('dash','dash.css')).read())
page=page.replace('<script>/*DASHJS*/</script>','<script>'+open(os.path.join('dash','dash.js')).read().replace('</script','<\\/script')+'</script>')
page=page.replace('<script>/*CYTOSCAPE*/</script>','<script>'+open(os.path.join('viz','vendor','cytoscape-3.35.0.min.js')).read().replace('</script','<\\/script')+'</script>')
# The kernel's two-clock counts (claim versions known per service month at each cutoff, from believed()), so the
# "belief over time" chart can check itself against the kernel in the page.
known = json.load(open('pipeline.json'))['known'] if os.path.exists('pipeline.json') else {}
page=page.replace('/*KNOWN*/',json.dumps(known, sort_keys=True))
# The patient-journeys flex (a DotFlow viz on synthetic data): engine, config and data from journeys/.
sys.path.insert(0, 'journeys')
from build_journeys import bundle  # noqa: E402
eng, cfg, data = bundle()
page=page.replace('<script>/*DOTFLOW*/</script>','<script>'+eng+'</script>').replace('<script>/*TRIAGE*/</script>','<script>'+cfg+'</script>').replace('/*JOURNEYS*/',data)
open('studio.html','w').write(page)
# The Power BI / Tableau tab: compile the model just embedded and put the downloads and receipts in the page.
subprocess.run([sys.executable, os.path.join('..', '..', 'kernel', 'bi_demo.py'), 'studio-payload', 'studio.html'], check=True)
