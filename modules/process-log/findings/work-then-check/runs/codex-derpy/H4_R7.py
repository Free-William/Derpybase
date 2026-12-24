def replace_ellipsis(piece: str) -> str:
    import re

    return re.sub(r"(?<!\.)\.{3}(?!\.)", "…", piece)
