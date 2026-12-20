def r12(piece: str) -> str:
    return "".join(
        char if char != '"' else ("“" if i == 0 or piece[i - 1] in " ([" else "”")
        for i, char in enumerate(piece)
    )
