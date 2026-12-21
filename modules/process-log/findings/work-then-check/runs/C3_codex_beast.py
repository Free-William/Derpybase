import re

def compare_versions(a: str, b: str) -> int:
    def parse(v):
        # R8 only the first hyphen before metadata is a separator.
        version, plus, metadata = v.partition('+')
        main, sep, tail = version.partition('-')
        core = main.split('.')
        if len(core)!=3 or any(not re.fullmatch('0|[1-9][0-9]*', n) for n in core):
            raise ValueError(v)
        for present, group in ((sep,tail), (plus,metadata)):
            if present and any(not re.fullmatch('[A-Za-z0-9-]+', t) for t in group.split('.')):
                raise ValueError(v)
        if any(t.isdigit() and len(t)>1 and t.startswith('0') for t in tail.split('.')):
            raise ValueError(v)
        return [(len(n), n) for n in core], not sep, tail.split('.')
    (x, rx, px), (y, ry, py) = parse(a), parse(b)
    if x != y:
        return (x > y) - (x < y)
    if rx != ry:
        return 1 if rx else -1
    for u,v in zip(px, py):
        if u != v and u.isdigit() and v.isdigit():
            return 1 if (len(u),u) > (len(v),v) else -1
        if u != v:
            if u.isdigit() != v.isdigit():
                return -1 if u.isdigit() else 1
            return 1 if u > v else -1
    return (len(px)>len(py)) - (len(px)<len(py))
