import re

def compare_versions(a: str, b: str) -> int:
    """
    Compares two Semantic Versioning 2.0.0 version strings and returns -1 if a < b,
    0 if they have equal precedence, and 1 if a > b.
    """

    a = a.strip()
    b = b.strip()

    def parse_version(version_str):
        parts = re.split(r"-|\+|-", version_str)
        parts = [part.strip() for part in parts if part.strip()]
        return parts

    version_a = parse_version(a)
    version_b = parse_version(b)

    max_len = max(len(version_a), len(version_b))
    version_a += [''] * (max_len - len(version_a))
    version_b += [''] * (max_len - len(version_b))

    for i in range(max_len):
        try:
            a_part = version_a[i]
            b_part = version_b[i]

            if a_part == b_part:
                continue

            a_num = int(a_part) if a_part.isdigit() else float(a_part)
            b_num = int(b_part) if b_part.isdigit() else float(b_part)

            if a_num < b_num:
                return -1
            elif a_num > b_num:
                return 1

            # Handle pre-release identifiers
            if i < len(version_a) and i < len(version_b) and version_a[i] != '' and version_b[i] != '':
                a_pre = version_a[i]
                b_pre = version_b[i]

                if a_pre.startswith('-') and b_pre.startswith('-'):
                    if a_pre[1:] < b_pre[1:]:
                        return -1
                    elif a_pre[1:] > b_pre[1:]:
                        return 1
                elif a_pre.startswith('-') and not b_pre.startswith('-'):
                    return -1
                elif not a_pre.startswith('-') and b_pre.startswith('-'):
                    return 1
                else:
                    if a_pre < b_pre:
                        return -1
                    elif a_pre > b_pre:
                        return 1
        except ValueError:
            # Handle invalid numeric conversion
            pass

    return 0
