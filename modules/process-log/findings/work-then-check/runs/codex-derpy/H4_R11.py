def sentence_starts(line: str, capitalize_first: bool) -> tuple[str, bool]:
    """Return the revised line and whether its final punctuation starts a sentence."""
    import re

    result = list(line)
    ends_sentence = False
    for match in re.finditer(r"`[^`]*`|[^`]+|`", line):
        piece = match.group()
        ends_sentence = False
        if piece.startswith("`") and len(piece) > 1:
            continue
        for i, char in enumerate(piece):
            if (match.start() + i == 0 and capitalize_first) or (
                i >= 2 and piece[i - 1] == " " and ends_sentence
            ):
                if "a" <= char <= "z":
                    result[match.start() + i] = char.upper()
            if char != " ":
                ends_sentence = char in "!?" or (
                    char == "." and not re.search(
                        r"\b(?:e\.g|i\.e|etc|vs|Dr|Mr|Ms)\.$", piece[max(0, i - 4):i + 1]
                    )
                )
    return "".join(result), ends_sentence
