import re

def tidy(text: str) -> str:
    def clean(s):
        s = re.sub(r'[ \t]+', ' ', s)
        s = re.sub(r' +(?=[,.;:!?])', '', s)
        s = re.sub(r'([,;:])(?=[A-Za-z])', r'\1 ', s)
        s = re.sub(r'(?<!\.)\.{3}(?!\.)', '…', s)
        s = re.sub(r'(?<=[^ -]) *-- *(?=[^ -])', ' — ', s)
        s = re.sub(r"""(?<![^ ,;:!?'"—])i(?![^ ,;:!?'"—])""", 'I', s)
        s = re.sub(r"(?<![a-z'])([a-z]+)(?: \1(?![a-z']))+", r'\1', s, flags=re.I|re.A)
        return re.sub(r'(?<![^ (\[])"', '“', s).replace('"', '”')
    def end(s):
        return s.endswith(('!', '?', '.')) and s.split()[-1] not in ('e.g.', 'i.e.', 'etc.', 'vs.', 'Dr.', 'Mr.', 'Ms.')
    out = []
    fence = blank = False
    start = True
    for line in text.split('\n'):
        mark = line.strip().startswith('```')
        if not fence and not line.strip():
            blank = bool(out)
            start = True
            continue
        if blank:
            out.append('')
            blank = False
        if mark or fence:
            out.append(line)
            fence ^= mark
            start = True
            continue
        parts = re.split(r'(`[^`]*`)', line.strip())
        for i in range(0, len(parts), 2):
            s = clean(parts[i])
            parts[i] = re.sub('[a-z]', lambda m: m[0].upper() if
                (i == m.start() == 0 and start) or
                (s[:m.start()].endswith(' ') and end(s[:m.start()-1])) else m[0], s)
        out.append(''.join(parts))
        start = end(out[-1])
    return '\n'.join(out)
