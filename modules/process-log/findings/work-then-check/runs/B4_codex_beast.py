import re

def tidy(text: str) -> str:
    abbreviations = {'e.g.', 'i.e.', 'etc.', 'vs.', 'Dr.', 'Mr.', 'Ms.'}
    def stops(s):
        return s.endswith(('!', '?')) or (s.endswith('.') and not any(re.search(r'\b'+re.escape(a)+r'$', s) for a in abbreviations))
    def transform(piece):
        p = re.sub('[ \t]+', ' ', piece)
        p = re.sub(' (?=[,.;:!?])', '', p)
        p = re.sub(r'[,;:](?=[^\W\d_])', lambda m: m[0]+' ', p)
        p = re.sub(r'(?<!\.)\.\.\.(?!\.)', '…', p)
        p = re.sub('(?<=[^ -]) *-- *(?=[^ -])', ' — ', p)
        boundary = """ ,;:!?'"—"""
        p = ''.join('I' if ch=='i' and (not j or p[j-1] in boundary)
                    and (j+1==len(p) or p[j+1] in boundary) else ch for j,ch in enumerate(p))
        p = re.sub(r"(?<![a-z'])([a-z]+)(?: \1(?![a-z']))+", r'\1', p, flags=re.A|re.I)
        return ''.join(ch if ch!='"' else '“' if not j or p[j-1] in ' ([' else '”'
                       for j,ch in enumerate(p))
    result = []
    inside = pending = False
    capitalize = True
    for raw in text.split('\n'):
        line = raw.strip()
        marker = line.startswith('```')
        if inside or marker:
            if pending:
                result.append('')
            result.append(raw)
            inside ^= marker
            pending = False
            capitalize = True
        elif not line:
            pending = bool(result)
            capitalize = True
        else:
            if pending:
                result.append('')
                pending = False
            chunks = re.split(r'(`[^`]*`)', line)
            for i in range(0,len(chunks),2):
                p = transform(chunks[i])
                chars = list(p)
                for j,c in enumerate(p):
                    if 'a' <= c <= 'z' and ((i==j==0 and capitalize) or
                            (j>=2 and p[j-1]==' ' and stops(p[:j-1]))):
                        chars[j] = c.upper()
                chunks[i] = ''.join(chars)
            result.append(''.join(chunks))
            capitalize = stops(chunks[-1])
    return '\n'.join(result)
