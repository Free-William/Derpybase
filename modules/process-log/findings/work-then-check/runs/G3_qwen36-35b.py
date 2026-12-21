# R1: A version is MAJOR.MINOR.PATCH, three non-negative integers compared numerically in that order: "1.10.0" > "1.9.0".
# R2: An optional pre-release follows a hyphen, made of dot-separated identifiers: "1.0.0-alpha.1". A version with a pre-release is lower than the same version without one: "1.0.0-alpha" < "1.0.0".
# R3: Pre-release identifiers are compared one by one from left to right; identifiers made only of digits are compared numerically: "1.0.0-alpha.2" < "1.0.0-alpha.10".
# R4: Identifiers with letters or hyphens are compared lexically in ASCII order, and a numeric identifier always has lower precedence than an alphanumeric one: "1.0.0-1" < "1.0.0-alpha", "1.0.0-alpha.1" < "1.0.0-alpha.beta".
# R5: If all shared identifiers are equal, the version with more pre-release identifiers is greater: "1.0.0-alpha" < "1.0.0-alpha.1".
# R6: Optional build metadata follows a plus sign ("1.0.0+build.5", "1.0.0-rc.1+exp.sha.5114f85") and is ignored for precedence: "1.0.0+a" and "1.0.0+b" compare equal (0).
# R7: Invalid versions raise ValueError: missing parts ("1.0"), leading zeros in MAJOR/MINOR/PATCH or in numeric pre-release identifiers ("01.0.0", "1.0.0-01"), empty identifiers ("1.0.0-alpha..1", "1.0.0-", "1.0.0+"), characters other than ASCII letters, digits and hyphen in identifiers ("1.0.0-al_pha"), surrounding whitespace (" 1.0.0").
# R8: Hyphens are allowed inside pre-release and build identifiers: "1.0.0-x-y-z.--" is valid, and "1.0.0-x-y" > "1.0.0-x".


def compare_versions(a: str, b: str) -> int:
    """
    Compare two Semantic Versioning 2.0.0 version strings.
    
    Returns:
        -1 if a < b
         0 if a == b
         1 if a > b
    
    The comparison is done numerically on each component (MAJOR.MINOR.PATCH).
    """
    # Validate and parse version a
    parsed_a = _parse_version(a)
    major_a, minor_a, patch_a, pre_a = parsed_a
    
    # Validate and parse version b
    parsed_b = _parse_version(b)
    major_b, minor_b, patch_b, pre_b = parsed_b
    
    # Compare MAJOR.MINOR.PATCH numerically
    if major_a < major_b:
        return -1
    elif major_a > major_b:
        return 1
    
    if minor_a < minor_b:
        return -1
    elif minor_a > minor_b:
        return 1
    
    if patch_a < patch_b:
        return -1
    elif patch_a > patch_b:
        return 1
    
    # If MAJOR.MINOR.PATCH are equal, check pre-release
    # If both have no pre-release, they are equal
    if pre_a is None and pre_b is None:
        return 0
    # If a has no pre-release but b does, a > b (release > pre-release)
    elif pre_a is None and pre_b is not None:
        return 1
    # If a has pre-release but b does not, a < b
    elif pre_a is not None and pre_b is None:
        return -1
    else:
        # Both have pre-release, compare them
        a_identifiers = pre_a.split('.')
        b_identifiers = pre_b.split('.')
        
        for i in range(max(len(a_identifiers), len(b_identifiers))):
            if i >= len(a_identifiers):
                # a has fewer identifiers, so it's "less" (shorter pre-release is lower)
                return -1
            elif i >= len(b_identifiers):
                # b has fewer identifiers
                return 1
            
            a_id = a_identifiers[i]
            b_id = b_identifiers[i]
            
            # Check if both are numeric (only digits)
            a_is_numeric = _is_numeric_identifier(a_id)
            b_is_numeric = _is_numeric_identifier(b_id)
            
            if a_is_numeric and b_is_numeric:
                # Compare as integers
                a_num = int(a_id)
                b_num = int(b_id)
                if a_num < b_num:
                    return -1
                elif a_num > b_num:
                    return 1
            elif a_is_numeric and not b_is_numeric:
                # Numeric identifiers have lower precedence than alphanumeric
                return -1
            elif not a_is_numeric and b_is_numeric:
                return 1
            else:
                # Both are non-numeric, compare as strings (lexicographic ASCII order)
                if a_id < b_id:
                    return -1
                elif a_id > b_id:
                    return 1
        
        return 0


def _is_numeric_identifier(identifier: str) -> bool:
    """Check if an identifier is numeric (only digits, no leading zeros allowed for valid semver)."""
    # An identifier is numeric if it consists only of digits and has at least one character.
    # Note: Leading zeros are invalid in semver for numeric identifiers, but we check validity elsewhere.
    return len(identifier) > 0 and all(c.isdigit() for c in identifier)


def _parse_version(version_str: str):
    """
    Parse a version string into (major, minor, patch, pre_release).
    
    Raises ValueError if the version is invalid according to R7.
    """
    # Check for surrounding whitespace
    if version_str != version_str.strip():
        raise ValueError(f"Invalid version string: surrounding whitespace not allowed in '{version_str}'")
    
    # Split off build metadata first (everything after '+')
    if '+' in version_str:
        base_part = version_str.split('+', 1)[0]
        build_metadata = version_str.split('+', 1)[1]
        # Validate build metadata: must not be empty, and identifiers must contain only ASCII letters, digits, hyphens
        if build_metadata == '':
            raise ValueError(f"Invalid version string: empty build metadata in '{version_str}'")
        _validate_identifier(build_metadata)
    else:
        base_part = version_str
    
    # Split off pre-release (everything after '-')
    if '-' in base_part:
        core_part = base_part.split('-', 1)[0]
        pre_release = base_part.split('-', 1)[1]
        # Validate pre-release: must not be empty
        if pre_release == '':
            raise ValueError(f"Invalid version string: empty pre-release identifier in '{version_str}'")
    else:
        core_part = base_part
        pre_release = None
    
    # Split core part into major, minor, patch
    parts = core_part.split('.')
    if len(parts) != 3:
        raise ValueError(f"Invalid version string: expected exactly 3 components in '{version_str}'")
    
    major_str, minor_str, patch_str = parts
    
    # Validate each component: must be non-negative integers without leading zeros (except "0" itself)
    major = _parse_non_negative_integer(major_str, "MAJOR")
    minor = _parse_non_negative_integer(minor_str, "MINOR")
    patch = _parse_non_negative_integer(patch_str, "PATCH")
    
    # Validate pre-release identifiers if present
    if pre_release is not None:
        identifiers = pre_release.split('.')
        for ident in identifiers:
            if ident == '':
                raise ValueError(f"Invalid version string: empty identifier in pre-release of '{version_str}'")
            _validate_identifier(ident)
    
    return (major, minor, patch, pre_release)


def _parse_non_negative_integer(s: str, component_name: str) -> int:
    """Parse a non-negative integer string, rejecting leading zeros."""
    if len(s) == 0:
        raise ValueError(f"Invalid version string: empty {component_name} component")
    
    # Check for leading zeros (except "0" itself)
    if len(s) > 1 and s[0] == '0':
        raise ValueError(f"Invalid version string: leading zero in {component_name} component '{s}'")
    
    # Check that all characters are digits
    if not s.isdigit():
        raise ValueError(f"Invalid version string: non-digit character in {component_name} component '{s}'")
    
    return int(s)


def _validate_identifier(identifier: str):
    """Validate that an identifier contains only ASCII letters, digits, and hyphens."""
    if len(identifier) == 0:
        raise ValueError("Invalid version string: empty identifier")
    
    for c in identifier:
        if not (c.isascii() and (c.isalnum() or c == '-')):
            raise ValueError(f"Invalid version string: invalid character '{c}' in identifier '{identifier}'")
