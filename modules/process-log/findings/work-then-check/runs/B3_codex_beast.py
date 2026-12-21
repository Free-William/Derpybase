import re

def compare_versions(a: str, b: str) -> int:
    number = r'(0|[1-9][0-9]*)'
    ids = r'[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*'
    pattern = r'\.'.join([number]*3) + rf'(?:-({ids}))?(?:\+{ids})?'
    def parse(s):
        match = re.fullmatch(pattern, s)
        if not match:
            raise ValueError(s)
        *core, suffix = match.groups()
        parts = []
        for token in suffix.split('.') if suffix else []:
            if token.isdigit():
                if not re.fullmatch(number, token):
                    raise ValueError(s)
                parts.append((0, len(token), token))
            else:
                parts.append((1, token))
        return [(len(n), n) for n in core], suffix is None, parts
    left, right = parse(a), parse(b)
    return (left > right) - (left < right)
