import re

def tidy(text: str) -> str:
    def ends(s):
        return s.endswith(('.', '!', '?')) and not re.search(
            r'\b(?:e\.g|i\.e|etc|vs|Dr|Mr|Ms)\.$', s)
    start = True
    lines = []
    fenced = pending = False
    for raw in text.split('\n'):
        marker = raw.strip().startswith('```')
        if not fenced and not raw.strip():
            start = True
            pending = bool(lines)
            continue
        if pending:
            lines.append('')
            pending = False
        if fenced or marker:
            lines.append(raw)
            start = True
            fenced ^= marker
            continue
        parts = re.split(r'(`[^`]*`)', raw.strip())
        for j in range(0,len(parts),2):
            p = re.sub(r'[ \t]+', ' ', parts[j])
            p = re.sub(' (?=[,.;:!?])', '', p)
            p = ''.join(c+' ' if c in ',;:' and p[i+1:i+2].isalpha() else c for i,c in enumerate(p))
            p = re.sub(r'(?<!\.)\.{3}(?!\.)', '…', p)
            p = re.sub(r'(?<=[^ -]) *-- *(?=[^ -])', ' — ', p)
            p = re.sub(r"""(?<![^ ,;:!?'"—])i(?![^ ,;:!?'"—])""", 'I', p)
            p = re.sub(r"(?<![a-z'])([a-z]+)(?: \1(?![a-z']))+", r'\1', p, flags=re.I|re.A)
            p = re.sub(r'(?<![^ (\[])"', '“', p).replace('"', '”')
            parts[j] = ''.join(c.upper() if 'a'<=c<='z' and (
                (j==0 and k==0 and start) or (k>=2 and p[k-1]==' ' and ends(p[:k-1])))
                else c for k,c in enumerate(p))
        start = ends(parts[-1])
        lines.append(''.join(parts))
    return '\n'.join(lines)
