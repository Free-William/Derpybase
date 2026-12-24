import re


def tidy(text: str) -> str:
    lines = []
    fenced = False
    capitalize = True
    ending = re.compile(r"[.!?](?= |$)")
    short = re.compile(r"\b(?:e\.g|i\.e|etc|vs|Dr|Mr|Ms)\.$")
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            capitalize = True
            fenced = not fenced
            lines.append(line)
            continue
        if fenced:
            lines.append(line)
            continue
        line = re.sub(r"[ \t]+", " ", line.strip())
        if not line:
            capitalize = True
            if lines and lines[-1]:
                lines.append("")
            continue
        pieces = re.split(r"(`[^`]*`)", line)
        for index in range(0, len(pieces), 2):
            part = pieces[index]
            part = re.sub(r" +([,.;:!?])", r"\1", part)
            part = re.sub(r"[,;:](?=.)",
                          lambda m: m[0] + (" " if part[m.end()].isalpha() else ""),
                          part)
            part = re.sub(r"(?<!\.)\.{3}(?!\.)", "…", part)
            part = re.sub(r"(?<=[^ -]) *-- *(?=[^ -])", " — ", part)
            part = re.sub(r"(?<![^ ,;:!?'\"—])i(?![^ ,;:!?'\"—])", "I", part)
            part = re.sub(r"(?<![a-z'])([a-z]+)(?: \1)+(?![a-z'])",
                          r"\1", part, flags=re.ASCII | re.IGNORECASE)
            part = "".join(
                ("“" if i == 0 or part[i - 1] in " ([" else "”")
                if char == '"' else char
                for i, char in enumerate(part)
            )
            starts = [0] if index == 0 and capitalize else []
            at_end = False
            for match in ending.finditer(part):
                end = match.end()
                if match[0] == "." and short.search(part, 0, end):
                    continue
                if end == len(part):
                    at_end = True
                else:
                    starts.append(end + 1)
            chars = list(part)
            for pos in starts:
                if pos < len(chars) and "a" <= chars[pos] <= "z":
                    chars[pos] = chars[pos].upper()
            pieces[index] = "".join(chars)
        capitalize = at_end
        lines.append("".join(pieces))
    if not fenced and lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)
