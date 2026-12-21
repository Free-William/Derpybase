import re


def compare_versions(a: str, b: str) -> int:
    def parse_version(version_str: str):
        if not version_str:
            raise ValueError("Empty version string")

        # Check for surrounding whitespace
        if version_str != version_str.strip():
            raise ValueError("Version string has surrounding whitespace")

        # Split into pre-release and build metadata parts
        if '+' in version_str:
            main_part, build_part = version_str.split('+', 1)
        else:
            main_part = version_str
            build_part = None

        # Validate MAJOR.MINOR.PATCH format
        if '.' not in main_part:
            raise ValueError("Missing parts in version string")

        parts = main_part.split('.')
        if len(parts) != 3:
            raise ValueError("Invalid number of parts in version string")

        major, minor, patch = parts

        # Validate MAJOR.MINOR.PATCH are non-negative integers without leading zeros (except "0")
        for part_name, part_val in [('MAJOR', major), ('MINOR', minor), ('PATCH', patch)]:
            if not part_val:
                raise ValueError(f"Empty {part_name} identifier")
            if len(part_val) > 1 and part_val[0] == '0':
                raise ValueError(f"Leading zeros in {part_name}")
            try:
                int(part_val)
            except ValueError:
                raise ValueError(f"{part_name} is not a valid integer")

        # Parse pre-release
        pre_release = None
        if '-' in main_part:
            idx = main_part.index('-')
            pre_release_str = main_part[idx+1:]

            if not pre_release_str:
                raise ValueError("Empty pre-release identifier")

            pre_release_parts = []
            pre_release_identifiers = pre_release_str.split('.')

            for i, ident in enumerate(pre_release_identifiers):
                if not ident:
                    raise ValueError(f"Empty pre-release identifier at index {i}")

                # Check for invalid characters (only letters, digits, hyphens allowed)
                if not re.match(r'^[0-9a-zA-Z-]+$', ident):
                    raise ValueError(f"Invalid character in pre-release identifier")

                is_numeric = ident.isdigit()

                if is_numeric:
                    # Check for leading zeros in numeric pre-release identifiers
                    if len(ident) > 1 and ident[0] == '0':
                        raise ValueError("Leading zeros in numeric pre-release identifier")
                    try:
                        num_val = int(ident)
                    except ValueError:
                        raise ValueError(f"Invalid integer in pre-release identifier")
                    pre_release_parts.append(('numeric', num_val))
                else:
                    # Alphanumeric comparison
                    pre_release_parts.append(('alphanumeric', ident))

            # Pre-release versions are lower than normal versions
            return ('pre_release', pre_release_parts)
        else:
            return ('normal', [])

    def compare_identifiers(id1, id2):
        type1, val1 = id1
        type2, val2 = id2

        # Numeric identifiers always have lower precedence than alphanumeric
        if type1 == 'numeric' and type2 == 'alphanumeric':
            return -1
        elif type1 == 'alphanumeric' and type2 == 'numeric':
            return 1
        else:
            # Compare values
            if type1 == 'numeric':
                if val1 < val2:
                    return -1
                elif val1 > val2:
                    return 1
            else:
                # Lexical ASCII comparison
                if val1 < val2:
                    return -1
                elif val1 > val2:
                    return 1
            return 0

    def compare_pre_release(pre1, pre2):
        if pre1 is None and pre2 is None:
            return 0

        if pre1 is None:
            # No pre-release vs with pre-release -> normal is greater
            return 1

        if pre2 is None:
            # With pre-release vs no pre-release -> pre-release is lower
            return -1

        # Compare identifiers one by one
        max_len = max(len(pre1), len(pre2))

        for i in range(max_len):
            if i >= len(pre1):
                # pre1 has fewer identifiers, so it is greater (R5)
                return 1
            if i >= len(pre2):
                # pre2 has fewer identifiers, so it is greater (R5)
                return -1

            cmp = compare_identifiers(pre1[i], pre2[i])
            if cmp != 0:
                return cmp

        # All shared identifiers are equal, the version with more pre-release identifiers is greater (R5)
        if len(pre1) < len(pre2):
            return -1
        elif len(pre1) > len(pre2):
            return 1
        else:
            return 0

    try:
        parsed_a = parse_version(a)
        parsed_b = parse_version(b)
    except ValueError:
        raise ValueError("Invalid version string")

    # Compare type first (normal vs pre-release)
    cmp_type = compare_pre_release(parsed_a[1], parsed_b[1])

    if cmp_type != 0:
        return cmp_type

    # If both are normal or both are pre-release, they are equal in precedence
    # (Build metadata is ignored per R6)
    return 0
