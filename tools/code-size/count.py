# SPDX-License-Identifier: Apache-2.0
# Counts non-blank lines of source in a repository or its subfolders, splitting tests from product code.
# Usage: python count.py REPO [SUBFOLDER ...]   (prints JSON). Used for docs/22 "How little code it takes".
import os,sys,json,re
CODE={'.py','.js','.mjs','.cjs','.ts','.tsx','.jsx','.html','.css','.scss','.less','.java','.kt','.go','.clj','.cljs','.cljc','.rb','.sql','.vue','.svelte','.rs','.c','.cc','.cpp','.h','.sh','.ps1','.php','.scala'}
SKIPD={'node_modules','.git','dist','build','vendor','third_party','__pycache__','.next','coverage','target','venv','.venv','static/assets','locales','i18n','translations','migrations','fixtures','__snapshots__','generated','storybook-static'}
TEST=re.compile(r'(^|/)(tests?|__tests__|spec|specs|e2e|cypress|playwright|testing|test_utils|integration_tests|functional|unit)(/|$)|(^|/)test_[^/]*$|_test\.|\.test\.|\.spec\.|(^|/)conftest\.py$|(^|/)mutat',re.I)
def count(root,sub=''):
    prod=test=0; base=os.path.join(root,sub)
    for d,ds,fs in os.walk(base):
        ds[:]=[x for x in ds if x not in SKIPD and not x.startswith('.')]
        for f in fs:
            ext=os.path.splitext(f)[1].lower()
            if ext not in CODE or f.endswith('.min.js') or f.endswith('.d.ts'): continue
            p=os.path.join(d,f)
            try:
                if os.path.getsize(p)>1_000_000: continue
                with open(p,errors='ignore') as fh: L=[l for l in fh if l.strip()]
            except OSError as e:   # a file that can't be read is reported, not silently left out (audit3 AG-P2-3)
                print('unreadable, not counted: %s (%s)'%(p,e),file=sys.stderr); continue
            if any(len(l)>2000 for l in L[:50]): continue
            rel=os.path.relpath(p,root)
            if TEST.search(rel): test+=len(L)
            else: prod+=len(L)
    return prod,test
if __name__=='__main__':
    r=sys.argv[1]; subs=sys.argv[2:] or ['']
    P=T=0
    for s in subs: p,t=count(r,s);P+=p;T+=t
    print(json.dumps({'repo':r,'subs':subs,'product':P,'tests':T}))
