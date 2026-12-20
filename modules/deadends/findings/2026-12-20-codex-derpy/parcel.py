"""C61. Exit 1 until both runtimes preserve the empty-list hold."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "derpish"))
import derpish as d
import compile as compiler

lang = d.Language()
scope = "business"
title = "first price"
key = title, scope
if key in lang.programs:
    raise ValueError("Probe name already in use")
meta = dict(program=title, scope=scope)
lang.programs[key] = dict(meta, takes="list", gives="answer", source="B35",
                          about="Things", says="first price {1}")
lang.steps[key] = [
    dict(meta, step="1", name="row", word="first of", args="list"),
    dict(meta, step="2", name="answer", word="field", args='row|"price"'),
]
for check, ok, message in d.check(lang):
    if not ok:
        raise ValueError((check, message))

engines = {
    "interpreter": lambda rows: d.run(lang, title, scope, {"list": rows}),
    "compiled": compiler.load_python(lang, title, scope),
}
failed = False
for name, run in engines.items():
    for rows, expected in [([{"price": 500}], 500), ([], d.Held("nothing to take the first of"))]:
        try:
            actual = run(rows)
        except TypeError as exc:
            actual = f"TypeError {exc}"
        print(name, rows, repr(actual), "expected", repr(expected))
        failed |= actual != expected
sys.exit(int(failed))
