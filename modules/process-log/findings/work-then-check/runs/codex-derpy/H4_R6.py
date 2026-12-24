def space_after_punctuation(piece: str) -> str:
    return "".join(
        char + " " if char in ",;:" and piece[i + 1:i + 2].isalpha() else char
        for i, char in enumerate(piece)
    )
