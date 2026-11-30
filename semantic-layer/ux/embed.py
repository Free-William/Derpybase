import os
import subprocess
import sys
m=open('store.json').read().replace('</','<\\/')
open('studio.html','w').write(open('app.html').read().replace('/*MODEL*/',m))
# The Power BI / Tableau tab: compile the model just embedded and put the downloads and receipts in the page.
subprocess.run([sys.executable, os.path.join('..', '..', 'kernel', 'bi_demo.py'), 'studio-payload', 'studio.html'], check=True)
