def format_table(headers, rows):
    def disp(v):
        if v is None: return ""
        if isinstance(v,bool): return "yes" if v else "no"
        if isinstance(v,float): return "%.2f"%v
        return str(v)
    n=len(headers); body=[]
    for r in rows:
        if len(r)>n: raise ValueError
        body.append(list(r)+[None]*(n-len(r)))
    w=[max([len(str(headers[i]))]+[len(disp(r[i])) for r in body]) for i in range(n)]
    lines=[" | ".join(str(h).ljust(w[i]) for i,h in enumerate(headers)).rstrip(), "-+-".join("-"*x for x in w)]
    for r in body:
        lines.append(" | ".join((disp(v).rjust(w[i]) if isinstance(v,(int,float)) and not isinstance(v,bool) else disp(v).ljust(w[i])) for i,v in enumerate(r)).rstrip())
    return "\n".join(lines)
