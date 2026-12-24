import re


def tidy(text: str) -> str:
    result = []
    fenced = False
    blank = False
    capitalize = True
    abbreviations = re.compile(r"\b(?:e\.g|i\.e|etc|vs|Dr|Mr|Ms)\.$")
    repeated = re.compile(r"(?<![^\W\d_])(?<!')([A-Za-z]+)(?: (?ai:\1)(?![^\W\d_]|'))+")
    for line in text.split("\n"):
        stripped = line.strip()
        fence = stripped.startswith("```")
        if fenced or fence:
            if blank:
                result.append("")
                blank = False
            result.append(line)
            if fence:
                fenced = not fenced
            capitalize = True
            continue
        if not stripped:
            blank = bool(result)
            capitalize = True
            continue
        if blank:
            result.append("")
            blank = False

        parts = re.split(r"(`[^`]*`)", stripped)
        for index in range(0, len(parts), 2):
            part = re.sub(r"[ \t]+", " ", parts[index])
            part = re.sub(r" +(?=[,.;:!?])", "", part)
            part = re.sub(r"([,;:])(?=[^\W\d_])", r"\1 ", part)
            part = re.sub(r"(?<!\.)\.{3}(?!\.)", "…", part)
            part = re.sub(r"(?<=[^ -]) *-- *(?=[^ -])", " — ", part)
            part = re.sub(r"""(?<![^ ,;:!?'"—])i(?![^ ,;:!?'"—])""", "I", part)
            part = repeated.sub(r"\1", part)
            part = re.sub(r'(?<![^ (\[])"', "“", part).replace('"', "”")

            if index == len(parts) - 1:
                next_start = part.endswith((".", "!", "?")) and not abbreviations.search(part)
            letters = list(part)
            if index == 0 and capitalize and part and "a" <= part[0] <= "z":
                letters[0] = part[0].upper()
            for match in re.finditer(r"[.!?] (?=[a-z])", part):
                if not abbreviations.search(part, 0, match.start() + 1):
                    letters[match.end()] = part[match.end()].upper()
            parts[index] = "".join(letters)

        result.append("".join(parts))
        capitalize = next_start
    return "\n".join(result)
