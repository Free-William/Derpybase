import re


def tidy(text: str) -> str:
    """Normalize prose while respecting fenced blocks and inline code."""
    result = []
    inside = pending_blank = False
    capitalize_first = True
    boundaries = " ,;:!?'\u0022—"
    abbreviation = re.compile(r"\b(?:e\.g|i\.e|etc|vs|Dr|Mr|Ms)\.$")

    for line in text.split("\n"):
        marker = line.strip().startswith("```")
        if not inside and not marker:
            line = re.sub(r"[ \t]+", " ", line.strip())
            if not line:
                pending_blank = bool(result)
                capitalize_first = True
                continue
        if pending_blank:
            result.append("")
            pending_blank = False
        if inside or marker:
            result.append(line)
            if marker:
                inside = not inside
            capitalize_first = True
            continue

        pieces = re.split(r"(`[^`]*`)", line)
        ends_sentence = False
        for index, piece in enumerate(pieces):
            ends_sentence = False
            if index % 2:
                continue
            piece = re.sub(r" +(?=[,.;:!?])", "", piece)
            piece = "".join(
                char + " " if char in ",;:" and piece[i + 1:i + 2].isalpha() else char
                for i, char in enumerate(piece)
            )
            piece = re.sub(r"(?<!\.)\.{3}(?!\.)", "…", piece)
            piece = re.sub(r"(?<=[^ -]) *-- *(?=[^ -])", " — ", piece)
            piece = "".join(
                "I" if char == "i"
                and (i == 0 or piece[i - 1] in boundaries)
                and (i + 1 == len(piece) or piece[i + 1] in boundaries)
                else char
                for i, char in enumerate(piece)
            )

            parts = []
            cursor = 0
            previous = None
            previous_end = -1
            for match in re.finditer(r"[A-Za-z]+", piece):
                start, end = match.span()
                if start and (piece[start - 1].isalpha() or piece[start - 1] == "'"):
                    continue
                if end < len(piece) and (piece[end].isalpha() or piece[end] == "'"):
                    continue
                word = match.group().lower()
                if word == previous and piece[previous_end:start] == " ":
                    parts.append(piece[cursor:previous_end])
                    cursor = end
                previous = word
                previous_end = end
            parts.append(piece[cursor:])
            piece = "".join(parts)
            piece = "".join(
                char if char != '"' else ("“" if i == 0 or piece[i - 1] in " ([" else "”")
                for i, char in enumerate(piece)
            )

            revised = list(piece)
            for i, char in enumerate(piece):
                if (index == 0 and i == 0 and capitalize_first) or (
                    i >= 2 and piece[i - 1] == " " and ends_sentence
                ):
                    if "a" <= char <= "z":
                        revised[i] = char.upper()
                if char != " ":
                    ends_sentence = char in "!?" or (
                        char == "." and not abbreviation.search(piece[max(0, i - 4):i + 1])
                    )
            pieces[index] = "".join(revised)
        result.append("".join(pieces))
        capitalize_first = ends_sentence
    return "\n".join(result)
