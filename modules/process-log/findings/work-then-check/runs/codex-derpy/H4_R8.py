def replace_double_hyphens(piece: str) -> str:
    import re

    return re.sub(r"(?<=[^ -]) *-- *(?=[^ -])", " — ", piece)
