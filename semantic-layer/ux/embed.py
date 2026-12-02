import os
import subprocess
import sys
m=open('store.json').read().replace('</','<\\/')
page=open('app.html').read().replace('/*MODEL*/',m)
# The patient-journeys flex (a DotFlow viz on synthetic data): engine, config and data from journeys/.
sys.path.insert(0, 'journeys')
from build_journeys import bundle  # noqa: E402
eng, cfg, data = bundle()
page=page.replace('<script>/*DOTFLOW*/</script>','<script>'+eng+'</script>').replace('<script>/*TRIAGE*/</script>','<script>'+cfg+'</script>').replace('/*JOURNEYS*/',data)
open('studio.html','w').write(page)
# The Power BI / Tableau tab: compile the model just embedded and put the downloads and receipts in the page.
subprocess.run([sys.executable, os.path.join('..', '..', 'kernel', 'bi_demo.py'), 'studio-payload', 'studio.html'], check=True)
