def remove_spaces_before_punctuation(piece: str) -> str:
    import re

    return re.sub(r" +(?=[,.;:!?])", "", piece)
