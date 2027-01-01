import re
ID=r'[0-9A-Za-z-]+'
RX=re.compile(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-('+ID+r'(?:\.'+ID+r')*))?(?:\+('+ID+r'(?:\.'+ID+r')*))?',re.ASCII)
def _p(v):
    m=RX.fullmatch(v) if isinstance(v,str) else None
    if not m: raise ValueError(v)
    pre=m.group(4).split('.') if m.group(4) else []
    for i in pre:
        if i.isdigit() and len(i)>1 and i[0]=='0': raise ValueError(v)
    return tuple(int(m.group(k)) for k in (1,2,3)), pre
def _k(i): return (0,int(i),'') if i.isdigit() else (1,0,i)
def compare_versions(a,b):
    (x,p),(y,q)=_p(a),_p(b)
    if x!=y: return -1 if x<y else 1
    if not p or not q: return 0 if p==q else (1 if not p else -1)
    for i,j in zip(p,q):
        if _k(i)!=_k(j): return -1 if _k(i)<_k(j) else 1
    return (len(p)>len(q))-(len(p)<len(q))
