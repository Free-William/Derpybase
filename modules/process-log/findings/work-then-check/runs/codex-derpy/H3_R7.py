def validate_version(version: str) -> None:
    import re

    number = r"(?:0|[1-9][0-9]*)"
    identifier = r"[A-Za-z0-9-]+"
    match = re.fullmatch(
        rf"{number}\.{number}\.{number}"
        rf"(?:-({identifier}(?:\.{identifier})*))?"
        rf"(?:\+{identifier}(?:\.{identifier})*)?",
        version,
    )
    if match is None:
        raise ValueError(f"Invalid semantic version: {version!r}")
    if match[1] is not None:
        for part in match[1].split("."):
            if len(part) > 1 and part.startswith("0") and part.isdigit():
                raise ValueError(f"Leading zero in pre-release identifier: {part!r}")
