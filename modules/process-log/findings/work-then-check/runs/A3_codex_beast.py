import re

def compare_versions(a: str, b: str) -> int:
    def key(v):
        plain, _, build = v.partition('+')
        main, _, pre = plain.partition('-')
        def num(n):
            if not re.fullmatch('0|[1-9][0-9]*', n):
                raise ValueError(v)
            return len(n), n
        if main.count('.') != 2:
            raise ValueError(v)
        for val, present in [(build, '+' in v), (pre, '-' in plain)]:
            if present and not re.fullmatch(r'[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*', val):
                raise ValueError(v)
        return tuple(map(num, main.split('.'))), not pre, [(0,num(x)) if x.isdigit() else (1,x) for x in pre.split('.')]
    x,y = key(a),key(b)
    return (x>y)-(x<y)
