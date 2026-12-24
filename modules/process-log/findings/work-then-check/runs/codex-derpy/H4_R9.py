def capitalize_i(piece: str) -> str:
    boundaries = " ,;:!?'\"—"
    return "".join(
        "I" if char == "i"
        and (index == 0 or piece[index - 1] in boundaries)
        and (index + 1 == len(piece) or piece[index + 1] in boundaries)
        else char
        for index, char in enumerate(piece)
    )
