import re
U={'d':86400,'h':3600,'m':60,'s':1}
def parse_duration(s):
    if not isinstance(s,str): raise ValueError
    t=s.strip()
    if not t: raise ValueError
    if re.fullmatch(r'\d+(\.\d+)?',t,re.ASCII): return int(round(float(t)+1e-9)) if False else _r(float(t))
    seen=set(); total=0.0; pos=0
    for mt in re.finditer(r'\s*(\d+(?:\.\d+)?)([dhmsDHMS])\s*',t,re.ASCII):
        if mt.start()!=pos: raise ValueError
        u=mt.group(2).lower()
        if u in seen: raise ValueError
        seen.add(u); total+=float(mt.group(1))*U[u]; pos=mt.end()
    if pos!=len(t) or not seen: raise ValueError
    return _r(total)
def _r(x):
    import math; return int(math.floor(x+0.5))
