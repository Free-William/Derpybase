import pathlib,csv,gzip,collections
def manifest(folder):
    return {(r['delivery_month'],r['file']):r for r in csv.DictReader(open(folder+'/staging/MANIFEST.csv'))}
a,b=manifest('base'),manifest('sample')
assert a.keys()==b.keys()
ids={r['cur_clm_uniq_id'].encode() for r in csv.DictReader(gzip.open('sample/answer_key/claim_versions.csv.gz','rt')) if r['claim_id'].startswith('D')}
seen=set()
changes=collections.Counter()
for k,r in a.items():
    if r==b[k]: continue
    changes[r['feed']]+=1
    x,y=[(pathlib.Path(folder,'staging',*k)).read_bytes() for folder in ('base','sample')]
    if r['feed']=='CCLF5':
        assert y.startswith(x)
        for line in y[len(x):].splitlines():
            v=line.split(b',')[0]
            assert v in ids
            seen.add(v)
    else:
        assert r['feed']=='CCLF0'
        for l,m in zip(x.splitlines(),y.splitlines(),strict=True):
            if l==m: continue
            p,q=l.split(b','),m.split(b',')
            assert p[0]==b'CCLF5' and p[:2]==q[:2] and p[3:]==q[3:]
            fk=(k[0],p[1].decode())
            assert int(q[2])-int(p[2])==int(b[fk]['rows'])-int(a[fk]['rows'])
assert seen==ids and len(seen)==14
print(len(a),changes,len(seen),'appended IDs, other payloads unchanged')
