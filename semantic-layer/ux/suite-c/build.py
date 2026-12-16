"""Compose a local, offline entry point from the checked-in Studio build."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
UX = HERE.parent


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def build():
    page = (UX / "studio.html").read_text(encoding="utf-8")
    actions = rows(HERE / "actions.csv")
    programs = {r["program"]: r for r in rows(
        UX.parents[1] / "modules/derpish/packs/studio-suite/programs.csv")}
    if len({r["id"] for r in actions}) != len(actions):
        raise ValueError("Duplicate action")
    for row in actions:
        if row["requires"] not in {"always", "filtered", "ratio", "measure", "point", "split", "series"}:
            raise ValueError(f"Unknown predicate in {row}")
        if row["dimension"]:
            if not row["view"] or not row["program"]:
                raise ValueError(f"Missing destination or gloss in {row}")
        elif row["id"] not in {"rows", "reverse", "definition", "ratio", "receipt"}:
            raise ValueError(f"Unknown command in {row}")
        row["score"] = int(row["score"])
        if row["program"]:
            row["phrase"] = programs[row["program"]]["says"]
    # Keep the dock's target resolution, keyboard handling and native commands.
    hook = "return {head, items: it};"
    start = page.index("function chartItems(t)")
    end = page.index("function full(on)", start)
    if page.count(hook) != 1 or hook not in page[start:end] or page.count("\n</body>") != 1:
        raise ValueError("Studio changed. Check chartItems and the document end.")
    page = page.replace(hook, "return window.forkMenu ? window.forkMenu(head,it,mk,Q) : {head,items:it};")
    css = (HERE / "focus.css").read_text(encoding="utf-8")
    js = (HERE / "focus.js").read_text(encoding="utf-8")
    data = json.dumps(actions).replace("</", "<\\/")
    extra = f"<style>{css}</style><script>(({js})({data}))</script>"
    output = page.replace("\n</body>", extra + "\n</body>")
    (UX / "suite-c.html").write_bytes(output.encode("utf-8"))


if __name__ == "__main__":
    build()
