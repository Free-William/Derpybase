"""Mine GitHub PR reviews for who reviewed whom (rows/review-mining.csv is its summary).

Fetch first, one pair of files per PR into RAW (gh api: pulls/N with --jq {n,title,ref,user,merged,created,state,body}
as N.pr, pulls/N/reviews as N.json), then: python mine_reviews.py RAW OUT.csv
Author family comes from the head branch (box/antigravity-*, box/codex-*, claude/*); reviewer family from the first
family word in the review; hold or changes by keyword. Crude on purpose, and said so where it is quoted.
"""
import json,glob,re,collections,csv,sys
RAW=sys.argv[1].rstrip('/'); OUT=sys.argv[2]
def fam_ref(ref,user,body):
    r=(ref or '').lower()
    if 'antigravity' in r or 'gemini' in r or '/agy' in r: return 'gemini'
    if 'codex' in r or 'chatgpt' in r or 'openai' in r: return 'openai'
    if r.startswith('claude') or 'claude' in r: return 'claude'
    if r.startswith('box/'): return 'box-other'
    b=(body or '').lower()
    return 'claude?'  # cloud Claude threads made most non-box branches
KW=[('openai',r'codex|chatgpt|openai|gpt-'),('gemini',r'antigravity|gemini|argon|neon'),('claude',r'claude|sonnet|opus|fable|haiku')]
def fam_rev(body):
    h=(body or '')[:300].lower()
    best=None
    for fam,pat in KW:
        m=re.search(pat,h)
        if m and (best is None or m.start()<best[0]): best=(m.start(),fam)
    if best: return best[1]
    return 'unk'
rows=[]
for f in glob.glob(RAW+'/*.pr'):
    try: pr=json.load(open(f))
    except: continue
    try: revs=json.load(open(f[:-3]+'.json'))
    except: revs=[]
    if 'ref' not in pr: continue
    a=fam_ref(pr['ref'],pr['user'],pr['body'])
    if not isinstance(revs,list): revs=[]
    for r in revs:
        if not isinstance(r,dict): continue
        b=r.get('body') or ''
        if not b.strip(): continue
        rf=fam_rev(b)
        vm=re.search(r'\(verdict: ([^)]*)\)',b)
        v=(vm.group(1) if vm else '').lower()
        txt=(v+' '+b[:600]).lower()
        neg=any(k in txt for k in ['hold','changes requested','request changes','request_changes','changes_requested','blocker','critical'])
        pos=('approve' in v) and not neg
        rows.append(dict(pr=pr['n'],created=pr['created'][:10],author=a,reviewer=rf,verdict=v[:60],negative=int(neg),approve=int(pos),merged=int(bool(pr['merged']))))
w=csv.DictWriter(open(OUT,'w'),fieldnames=list(rows[0]))
w.writeheader();w.writerows(sorted(rows,key=lambda r:r['pr']))
m=collections.Counter((r['author'],r['reviewer']) for r in rows)
neg=collections.Counter((r['author'],r['reviewer']) for r in rows if r['negative'])
print('author -> reviewer : reviews (with changes/hold)')
for k in sorted(m): print(k,m[k],neg[k])
prs=collections.Counter()
for f in glob.glob(RAW+'/*.pr'):
    try: p=json.load(open(f))
    except: continue
    if 'ref' in p: prs[fam_ref(p['ref'],'','')]+=1
print('PRs by author family',prs)
