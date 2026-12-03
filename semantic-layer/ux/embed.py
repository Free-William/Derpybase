import sys
m=open('store.json').read().replace('</','<\\/')
open('studio.html','w').write(open('app.html').read().replace('/*MODEL*/',m))
