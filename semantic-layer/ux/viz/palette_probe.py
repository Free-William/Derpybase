"""Diagnostic for neighbouring category colours. No changes to chart assignments."""
import re
from itertools import permutations
from pathlib import Path


def luminance(color):
    def linear(n):
        v = n / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return sum(w * linear(n) for w, n in zip((0.2126, 0.7152, 0.0722), bytes.fromhex(color[1:])))


def worst(order, light):
    # The chart cycles through CATS, so include the seam.
    return min(max(light[a], light[b]) / min(light[a], light[b])
               for a, b in zip(order, order[1:] + order[:1]))


def main():
    js = Path(__file__).with_name("viz.js").read_text(encoding="utf-8")
    source = re.search(r"const CATS\s*=\s*\[([^\]]+)\]", js)
    if not source:
        raise ValueError("CATS declaration missing")
    colors = tuple(re.findall(r"#[a-fA-F0-9]{6}\b", source[1]))
    if len(colors) != 8 or len(set(colors)) != 8:
        raise ValueError("expected eight distinct categories, review the search budget")
    light = {c: luminance(c) + 0.05 for c in colors}
    print("shipped", round(worst(colors, light), 4), *colors)
    cycles = ((colors[0],) + rest for rest in permutations(colors[1:]))
    best = max(cycles, key=lambda order: worst(order, light))
    print("candidate", round(worst(best, light), 4), *best)


if __name__ == "__main__":
    main()
