# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""How dense is the gate as Derpish rows, against the same gate as Python in the reference kernel?
Counts code only on both sides: Python lines and tokens without comments or docstrings; rows and cells of the
program columns without the prose columns (says, reason, why, the hand/gate.csv marker). Writes density.csv."""
import csv
import io
import os
import re
import sys
import tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dkernel as D  # noqa: E402

KSRC = os.path.join(D.ROOT, "kernel", "derpybase_mini.py")


def py_part(src, start, end):
    """The source between the first line matching `start` and the first later line matching `end`."""
    lines = src.splitlines(True)
    i = next(n for n, l in enumerate(lines) if re.search(start, l))
    j = next(n for n in range(i + 1, len(lines)) if re.search(end, lines[n]))
    return "".join(lines[i:j])


def py_count(code):
    """Code lines and tokens, comments, docstrings and blank lines left out."""
    import textwrap
    code = textwrap.dedent(code)
    toks, lines = 0, set()
    prev = None
    for t in tokenize.generate_tokens(io.StringIO(code).readline):
        if t.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER):
            prev = t
            continue
        if t.type == tokenize.STRING and (prev is None or prev.type in (tokenize.INDENT, tokenize.NEWLINE, tokenize.NL)):
            prev = t
            continue   # a docstring
        toks += 1
        lines.add(t.start[0])
        prev = t
    return len(lines), toks, len(code.encode())


def csv_count(name, cols):
    rows = D.rows(name)
    cells = sum(1 for r in rows for c in cols if r[c])
    words = sum(len(re.findall(r"[A-Za-z0-9_-]+|[|\"]", r[c])) for r in rows for c in cols)
    body = "".join(",".join(r[c] for c in cols) + "\n" for r in rows)
    return len(rows), cells, words, len(body.encode())


def main():
    src = open(KSRC, encoding="utf-8").read()
    parts = {
        "the data-row gate loop (_admit, step 2)": py_part(src, r"# 2\. Data rows", r"for h in engine_holds"),
        "_term (dictionary lookup)": py_part(src, r"^def _term", r"^def _type_ok"),
        "_type_ok (type parse)": py_part(src, r"^def _type_ok", r"^def _interval_problem"),
        "_interval_problem + _empty_span": py_part(src, r"^def _interval_problem", r"^def _latest_time"),
    }
    out = []
    tot = [0, 0, 0]
    for k, code in parts.items():
        l, t, b = py_count(code)
        tot = [tot[0] + l, tot[1] + t, tot[2] + b]
        out.append({"side": "python kernel", "part": k, "lines or rows": l, "tokens or words": t, "bytes": b})
    out.append({"side": "python kernel", "part": "TOTAL gate", "lines or rows": tot[0], "tokens or words": tot[1], "bytes": tot[2]})
    dsrc = open(os.path.join(HERE, "dkernel.py"), encoding="utf-8").read()
    f_l, f_t, f_b = py_count(py_part(dsrc, r"^def _day", r"^def interpret"))
    rows = [("gate.csv (the decision table)", "gate.csv", ["order", "when", "outcome", "kind"]),
            ("steps.csv (facts read + conditions)", "steps.csv", ["name", "word", "args"]),
            ("link-parts.csv + types.csv", None, None)]
    dt = [0, 0, 0]
    for label, name, cols in rows:
        if name:
            n, cells, words, b = csv_count(name, cols)
        else:
            a = csv_count("link-parts.csv", ["attr"])
            t = csv_count("types.csv", ["type"])
            n, cells, words, b = a[0] + t[0], a[1] + t[1], a[2] + t[2], a[3] + t[3]
        dt = [dt[0] + n, dt[1] + words, dt[2] + b]
        out.append({"side": "derpish rows", "part": label, "lines or rows": n, "tokens or words": words, "bytes": b})
    out.append({"side": "derpish rows", "part": "TOTAL decision (rows only)", "lines or rows": dt[0], "tokens or words": dt[1], "bytes": dt[2]})
    out.append({"side": "python still", "part": "facts: parse, join, group (dkernel._day .. as_rows)", "lines or rows": f_l,
                "tokens or words": f_t, "bytes": f_b})
    out.append({"side": "derpish + facts code", "part": "TOTAL", "lines or rows": dt[0] + f_l, "tokens or words": dt[1] + f_t,
                "bytes": dt[2] + f_b})
    with open(os.path.join(HERE, "density.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(r)
    return out


if __name__ == "__main__":
    main()
