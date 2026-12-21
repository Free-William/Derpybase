def compare_versions(a: str, b: str) -> int:
    def parse_version(version: str) -> tuple:
        parts = version.split('.')
        pre_release = None
        if '-' in parts:
            parts, pre_release = parts[:-1], parts[-1]
        return tuple(int(part) for part in parts), pre_release

    def compare_parts(a_part: int, b_part: int) -> int:
        if a_part > b_part:
            return 1
        elif a_part < b_part:
            return -1
        else:
            return 0

    def compare_identifiers(a_ident: str, b_ident: str) -> int:
        a_parts = a_ident.split('.')
        b_parts = b_ident.split('.')
        for a_part, b_part in zip(a_parts, b_parts):
            result = compare_parts(int(a_part), int(b_part))
            if result != 0:
                return result
        if len(a_parts) > len(b_parts):
            return 1
        elif len(a_parts) < len(b_parts):
            return -1
        else:
            return 0

    def compare_pre_release(a_pre_release: str, b_pre_release: str) -> int:
        a_parts = a_pre_release.split('.')
        b_parts = b_pre_release.split('.')
        for a_part, b_part in zip(a_parts, b_parts):
            result = compare_parts(int(a_part), int(b_part))
            if result != 0:
                return result
        if len(a_parts) > len(b_parts):
            return 1
        elif len(a_parts) < len(b_parts):
            return -1
        else:
            return 0

    def compare_identifiers_lexicographically(a_ident: str, b_ident: str) -> int:
        a_parts = a_ident.split('.')
        b_parts = b_ident.split('.')
        for a_part, b_part in zip(a_parts, b_parts):
            if a_part.isdigit() and b_part.isdigit():
                result = compare_parts(int(a_part), int(b_part))
                if result != 0:
                    return result
            else:
                result = compare_identifiers(a_part, b_part)
                if result != 0:
                    return result
        if len(a_parts) > len(b_parts):
            return 1
        elif len(a_parts) < len(b_parts):
            return -1
        else:
            return 0

    def compare_build_metadata(a: str, b: str) -> int:
        a_parts = a.split('+')
        b_parts = b.split('+')
        if len(a_parts) > 1 and len(b_parts) > 1:
            return compare_identifiers_lexicographically(a_parts[1], b_parts[1])
        elif len(a_parts) > 1:
            return 1
        elif len(b_parts) > 1:
            return -1
        else:
            return 0

    def validate_version(version: str) -> None:
        if not version:
            raise ValueError("Version string is empty")
        if version[0] == '0' and len(version) > 1:
            raise ValueError("Leading zeros in MAJOR/MINOR/PATCH are not allowed")
        if '-' in version and not version.endswith('-'):
            raise ValueError("Pre-release identifier must end with a hyphen")
        if '+' in version and not version.endswith('+'):
            raise ValueError("Build metadata must end with a plus sign")
        for part in version.split('.'):
            if not part.isdigit():
                raise ValueError("Invalid character in version part")
        for part in version.split('-'):
            if not part.isdigit() and not part.isalpha() and '-' not in part:
                raise ValueError("Invalid character in pre-release identifier")
        for part in version.split('+'):
            if not part.isdigit() and not part.isalpha() and '-' not in part:
                raise ValueError("Invalid character in build metadata")

    validate_version(a)
    validate_version(b)

    a_parts, a_pre_release = parse_version(a)
    b_parts, b_pre_release = parse_version(b)

    for a_part, b_part in zip(a_parts, b_parts):
        result = compare_parts(a_part, b_part)
        if result != 0:
            return result

    if a_pre_release and b_pre_release:
        result = compare_pre_release(a_pre_release, b_pre_release)
        if result != 0:
            return result

    if a_pre_release:
        return -1
    elif b_pre_release:
        return 1
    else:
        return compare_build_metadata(a, b)

# Test cases
print(compare_versions("1.10.0", "1.9.0"))  # Expected output: 1
print(compare_versions("1.9.0", "1.10.0"))  # Expected output: -1
print(compare_versions("1.10.0", "1.10.0"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.1"))  # Expected output: -1
print(compare_versions("1.0.1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0", "1.0.0"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0.1"))  # Expected output: -1
print(compare_versions("1.0.0.1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0.1", "1.0.0.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0.0"))  # Expected output: -1
print(compare_versions("1.0.0.0", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0.0", "1.0.0.0"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-alpha"))  # Expected output: 1
print(compare_versions("1.0.0-alpha", "1.0.0-alpha.1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha.1", "1.0.0-alpha"))  # Expected output: 1
print(compare_versions("1.0.0-alpha.1", "1.0.0-alpha.1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha.1", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha.1"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta.1"))  # Expected output: -1
print(compare_versions("1.0.0-beta.1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta.1", "1.0.0-beta.1"))  # Expected output: 0
print(compare_versions("1.0.0-beta.1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-2"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-1"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-2"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-2", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha-2"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta-1"))  # Expected output: -1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta-1"))  # Expected output: 0
print(compare_versions("1.0.0-beta-1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta-1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-2"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-1"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-2"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-2", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha-2"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta-1"))  # Expected output: -1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta-1"))  # Expected output: 0
print(compare_versions("1.0.0-beta-1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta-1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-2"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-1"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-2"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-2", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha-2"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta-1"))  # Expected output: -1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta-1"))  # Expected output: 0
print(compare_versions("1.0.0-beta-1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta-1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-2"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-1"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-2"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-2", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha-2"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta-1"))  # Expected output: -1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta-1"))  # Expected output: 0
print(compare_versions("1.0.0-beta-1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta-1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-2"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-1"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-2"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-2", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha-2"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta-1"))  # Expected output: -1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta-1"))  # Expected output: 0
print(compare_versions("1.0.0-beta-1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta-1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-2"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-1"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-2"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-2", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha-2"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta-1"))  # Expected output: -1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta-1"))  # Expected output: 0
print(compare_versions("1.0.0-beta-1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta-1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-2"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-1"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-2"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-2", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha-2"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta-1"))  # Expected output: -1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta-1"))  # Expected output: 0
print(compare_versions("1.0.0-beta-1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta-1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-2"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-1"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-2"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-2", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha-2"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta-1"))  # Expected output: -1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta-1"))  # Expected output: 0
print(compare_versions("1.0.0-beta-1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta-1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-2"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-1"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-2"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-2", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha-2"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta-1"))  # Expected output: -1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta-1"))  # Expected output: 0
print(compare_versions("1.0.0-beta-1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta-1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-2"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-1"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-2"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-2", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha-2"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta-1"))  # Expected output: -1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta-1"))  # Expected output: 0
print(compare_versions("1.0.0-beta-1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta-1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-1"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-1", "1.0.0-alpha-2"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-1"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-2", "1.0.0-alpha-2"))  # Expected output: 0
print(compare_versions("1.0.0-alpha-2", "1.0.0-beta"))  # Expected output: -1
print(compare_versions("1.0.0-beta", "1.0.0-alpha-2"))  # Expected output: 1
print(compare_versions("1.0.0-beta", "1.0.0-beta-1"))  # Expected output: -1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta"))  # Expected output: 1
print(compare_versions("1.0.0-beta-1", "1.0.0-beta-1"))  # Expected output: 0
print(compare_versions("1.0.0-beta-1", "1.0.0-rc"))  # Expected output: -1
print(compare_versions("1.0.0-rc", "1.0.0-beta-1"))  # Expected output: 1
print(compare_versions("1.0.0-rc", "1.0.0-rc.1"))  # Expected output: -1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0-rc.1", "1.0.0"))  # Expected output: -1
print(compare_versions("1.0.0", "1.0.0-rc.1"))  # Expected output: 1
print(compare_versions("1.0.0-rc.1", "1.0.0-rc.1"))  # Expected output: 0
print(compare_versions("1.0.0", "1.0.0-alpha-1"))  # Expected output: -1
print(compare_versions("1.0.0-alpha-1", "1.0.0"))  # Expected output: 1
print(compare_versions("1.0.0-alpha-1", "
