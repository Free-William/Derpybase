import re


def compare_versions(a: str, b: str) -> int:
    """
    Compare two Semantic Versioning 2.0.0 version strings.
    
    Returns -1 if a < b, 0 if equal precedence, 1 if a > b.
    Raises ValueError for invalid versions.
    """
    def parse_version(version_str: str) -> tuple:
        """
        Parse a semantic version string into its components.
        
        Returns (major, minor, patch, pre_release_identifiers, build_metadata_identifiers)
        where pre_release_identifiers and build_metadata_identifiers are lists of strings.
        Raises ValueError if the version is invalid.
        """
        # Check for surrounding whitespace
        if version_str != version_str.strip():
            raise ValueError(f"Version has surrounding whitespace: '{version_str}'")
        
        # Split off build metadata first (after +)
        build_metadata_identifiers = []
        if '+' in version_str:
            main_part, build_part = version_str.split('+', 1)
            # Build metadata identifiers are dot-separated
            if not build_part:
                raise ValueError(f"Empty build metadata in '{version_str}'")
            build_metadata_identifiers = build_part.split('.')
            for ident in build_metadata_identifiers:
                if not ident:
                    raise ValueError(f"Empty identifier in build metadata of '{version_str}'")
                # Build identifiers can contain letters, digits, and hyphens
                if not re.match(r'^[A-Za-z0-9\-]+$', ident):
                    raise ValueError(f"Invalid characters in build identifier '{ident}' of '{version_str}'")
        else:
            main_part = version_str
        
        # Split off pre-release (after first -)
        pre_release_identifiers = []
        if '-' in main_part:
            core_part, pre_part = main_part.split('-', 1)
            if not pre_part:
                raise ValueError(f"Empty pre-release identifier in '{version_str}'")
            pre_release_identifiers = pre_part.split('.')
            for ident in pre_release_identifiers:
                if not ident:
                    raise ValueError(f"Empty identifier in pre-release of '{version_str}'")
                # Pre-release identifiers can contain letters, digits, and hyphens
                if not re.match(r'^[A-Za-z0-9\-]+$', ident):
                    raise ValueError(f"Invalid characters in pre-release identifier '{ident}' of '{version_str}'")
        else:
            core_part = main_part
        
        # Parse core version (MAJOR.MINOR.PATCH)
        parts = core_part.split('.')
        if len(parts) != 3:
            raise ValueError(f"Version must have exactly three parts in core: '{version_str}'")
        
        major_str, minor_str, patch_str = parts
        
        # Check for leading zeros in MAJOR, MINOR, PATCH
        for name, val_str in [("MAJOR", major_str), ("MINOR", minor_str), ("PATCH", patch_str)]:
            if not val_str:
                raise ValueError(f"Empty {name} in '{version_str}'")
            if len(val_str) > 1 and val_str[0] == '0':
                raise ValueError(f"Leading zero in {name} of '{version_str}'")
            # Must be all digits
            if not val_str.isdigit():
                raise ValueError(f"{name} contains non-digit characters in '{version_str}'")
        
        major = int(major_str)
        minor = int(minor_str)
        patch = int(patch_str)
        
        return (major, minor, patch, pre_release_identifiers, build_metadata_identifiers)
    
    def compare_pre_release(pre_a: list, pre_b: list) -> int:
        """
        Compare two pre-release identifier lists.
        
        Returns -1 if a < b, 0 if equal, 1 if a > b.
        """
        # Compare shared identifiers one by one
        min_len = min(len(pre_a), len(pre_b))
        for i in range(min_len):
            ident_a = pre_a[i]
            ident_b = pre_b[i]
            
            # Check if both are numeric
            a_is_numeric = ident_a.isdigit()
            b_is_numeric = ident_b.isdigit()
            
            if a_is_numeric and b_is_numeric:
                # Compare numerically
                num_a = int(ident_a)
                num_b = int(ident_b)
                if num_a < num_b:
                    return -1
                elif num_a > num_b:
                    return 1
                # else continue to next identifier
            elif a_is_numeric and not b_is_numeric:
                # Numeric identifiers have lower precedence than alphanumeric
                return -1
            elif not a_is_numeric and b_is_numeric:
                # Alphanumeric has higher precedence than numeric
                return 1
            else:
                # Both are alphanumeric, compare lexically in ASCII order
                if ident_a < ident_b:
                    return -1
                elif ident_a > ident_b:
                    return 1
                # else continue to next identifier
        
        # All shared identifiers are equal; the one with more identifiers is greater
        if len(pre_a) < len(pre_b):
            return -1
        elif len(pre_a) > len(pre_b):
            return 1
        else:
            return 0
    
    def compare_versions_internal(a_parsed, b_parsed) -> int:
        major_a, minor_a, patch_a, pre_a, build_a = a_parsed
        major_b, minor_b, patch_b, pre_b, build_b = b_parsed
        
        # Compare MAJOR
        if major_a < major_b:
            return -1
        elif major_a > major_b:
            return 1
        
        # Compare MINOR
        if minor_a < minor_b:
            return -1
        elif minor_a > minor_b:
            return 1
        
        # Compare PATCH
        if patch_a < patch_b:
            return -1
        elif patch_a > patch_b:
            return 1
        
        # Core versions are equal; compare pre-release
        # A version without pre-release has higher precedence than one with pre-release
        has_pre_a = len(pre_a) > 0
        has_pre_b = len(pre_b) > 0
        
        if not has_pre_a and not has_pre_b:
            # Both have no pre-release, they are equal in precedence
            return 0
        elif has_pre_a and not has_pre_b:
            # a has pre-release, b doesn't -> a < b
            return -1
        elif not has_pre_a and has_pre_b:
            # a doesn't have pre-release, b does -> a > b
            return 1
        else:
            # Both have pre-release, compare them
            return compare_pre_release(pre_a, pre_b)
    
    # Parse both versions
    a_parsed = parse_version(a)
    b_parsed = parse_version(b)
    
    # Compare
    result = compare_versions_internal(a_parsed, b_parsed)
    
    return result
