import re

def compare_versions(a: str, b: str) -> int:
    """
    Compares two Semantic Versioning 2.0.0 version strings and returns -1 if a < b,
    0 if they have equal precedence, and 1 if a > b.
    """
    a = a.strip()
    b = b.strip()

    if not a or not b:
        raise ValueError("Invalid version: missing parts")

    if re.match(r"^(\d+)(?:\.(\d+))?$", a) is None or re.match(r"^(\d+)(?:\.(\d+))?$", b) is None:
        raise ValueError("Invalid version: missing parts")

    a_parts = [int(x) for x in re.split(r"\.", a)]
    b_parts = [int(x) for x in re.split(r"\.", b)]

    if len(a_parts) > 3 or len(b_parts) > 3:
        raise ValueError("Invalid version: too many parts")

    if len(a_parts) < 1 or len(b_parts) < 1:
        raise ValueError("Invalid version: missing parts")

    if len(a_parts) > 3 or len(b_parts) > 3:
        raise ValueError("Invalid version: too many parts")

    pre_a = None
    pre_b = None

    if "-" in a:
        parts = a.split("-")
        if len(parts) > 2:
            raise ValueError("Invalid version: too many pre-release identifiers")
        if len(parts) == 2:
            pre_a = parts[0]
            a_parts = a_parts[1:]
        else:
            pre_a = None
    
    if "-" in b:
        parts = b.split("-")
        if len(parts) > 2:
            raise ValueError("Invalid version: too many pre-release identifiers")
        if len(parts) == 2:
            pre_b = parts[0]
            b_parts = b_parts[1:]
        else:
            pre_b = None

    max_len = max(len(a_parts), len(b_parts))

    a_parts += [0] * (max_len - len(a_parts))
    b_parts += [0] * (max_len - len(b_parts))

    for i in range(max_len):
        if pre_a is None and pre_b is None:
            if a_parts[i] > b_parts[i]:
                return 1
            elif a_parts[i] < b_parts[i]:
                return -1
            else:
                continue
        elif pre_a is None:
            if b_parts[i] > 0:
                return -1
            elif b_parts[i] < 0:
                return 1
            else:
                if a_parts[i] > 0:
                    return 1
                elif a_parts[i] < 0:
                    return -1
                else:
                    continue
        elif pre_b is None:
            if a_parts[i] > 0:
                return 1
            elif a_parts[i] < 0:
                return -1
            else:
                if b_parts[i] > 0:
                    return -1
                elif b_parts[i] < 0:
                    return 1
                else:
                    continue
        else:
            if pre_a == pre_b:
                if a_parts[i] > b_parts[i]:
                    return 1
                elif a_parts[i] < b_parts[i]:
                    return -1
                else:
                    continue
            elif pre_a < pre_b:
                return -1
            else:
                return 1

    return 0
