#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The Python twin of the page's writers: the same approved rows, applied by T1b (improve.py) and P1b (pbi_improve.py).

  python twin.py check CASES_DIR BASE_DIR

CASES_DIR holds case folders written by the browser (test_your_layer.js): approved.json (the rows the person approved,
in order), and what writers.js wrote: tds.xml, twb.xml (the data source edits only) and pbi/ (the edited TMDL files).
For each case this applies the same rows with the Python modules and compares: canonical XML for Tableau (attribute
order and indentation aside, every element, attribute and text equal) and the TMDL text byte for byte for Power BI.
It also runs T1b's own untouched() check and P1b's read-back on what the browser wrote. Prints one line per case; exits
1 on any difference.
"""
import json
import os
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
import your_layer as YL  # noqa: E402  (sets up the module paths)
I, P, blend = YL.I, YL.P, YL.blend


def canon(text):
    return ET.canonicalize(text, strip_text=True)


def rows_for(approved):
    return [blend.row(r["subject"], r["attr"], r["value"], r["origin"]) for r in approved]


def tableau_twin(base_path, approved):
    src = I.load(base_path)
    inv = I.inventory(src["ds"])
    text, rep = I.write_back(src, I.their_rows(inv) + rows_for(approved))
    return text if text is not None else src["text"], rep


def pbi_twin(project, approved, out):
    rep = P.write_back(project, rows_for(approved), out)
    return rep


def check(cases, base):
    bad = 0
    for case in sorted(os.listdir(cases)):
        d = os.path.join(cases, case)
        approved = json.load(open(os.path.join(d, "approved.json"), encoding="utf-8"))
        notes = []
        for kind, base_file in (("tds", YL.TDS), ("twb", YL.WORKBOOK + ".twb")):
            js = open(os.path.join(d, kind + ".xml"), encoding="utf-8").read()
            py, _rep = tableau_twin(os.path.join(base, base_file), [r for r in approved if r["tool"] == "tableau"])
            if canon(js) != canon(py):
                a, b_ = canon(js), canon(py)
                i = next((k for k in range(min(len(a), len(b_))) if a[k] != b_[k]), min(len(a), len(b_)))
                notes.append("%s differs at %d: js ...%s... py ...%s..." % (kind, i, a[max(0, i - 80):i + 80], b_[max(0, i - 80):i + 80]))
            orig = open(os.path.join(base, base_file), encoding="utf-8").read()
            u = I.untouched(orig, js)
            if u:
                notes.append("%s: browser changed what T1b never changes: %s" % (kind, "; ".join(u[:3])))
        tmp = tempfile.mkdtemp(prefix="twin-")
        try:
            out = os.path.join(tmp, "out")
            pbi_twin(os.path.join(base, "pbi-team"), [r for r in approved if r["tool"] == "powerbi"], out)
            jsdir = os.path.join(d, "pbi")
            for root, _ds, fs in os.walk(jsdir):
                for fn in fs:
                    rel = os.path.relpath(os.path.join(root, fn), jsdir)
                    js = open(os.path.join(root, fn), encoding="utf-8").read()
                    py = open(os.path.join(out, rel), encoding="utf-8").read()
                    if js != py:
                        jl, pl = js.split("\n"), py.split("\n")
                        k = next((k for k in range(min(len(jl), len(pl))) if jl[k] != pl[k]), min(len(jl), len(pl)))
                        notes.append("pbi %s differs at line %d: js %r py %r" % (rel, k + 1, jl[k] if k < len(jl) else None, pl[k] if k < len(pl) else None))
            # and the files the browser did NOT touch must be untouched by Python too
            for root, _ds, fs in os.walk(os.path.join(out, YL.TM.NAME + ".SemanticModel")):
                for fn in fs:
                    rel = os.path.relpath(os.path.join(root, fn), out)
                    if not os.path.exists(os.path.join(jsdir, rel)):
                        a = open(os.path.join(out, rel), encoding="utf-8").read()
                        b_ = open(os.path.join(base, "pbi-team", rel), encoding="utf-8").read()
                        if a != b_:
                            notes.append("pbi %s: Python changed it, the browser didn't" % rel)
            # the same rows on a copy with a byte-order mark and Windows line ends: P1b keeps both, and so must the page
            crdir = os.path.join(d, "pbicrlf")
            if os.path.isdir(crdir):
                proj = os.path.join(tmp, "crlf")
                shutil.copytree(os.path.join(base, "pbi-team"), proj)
                for root, _ds, fs in os.walk(proj):
                    for fn in fs:
                        if fn.endswith(".tmdl"):
                            q = os.path.join(root, fn)
                            t = open(q, encoding="utf-8").read()
                            open(q, "wb").write(b"\xef\xbb\xbf" + t.replace("\n", "\r\n").encode("utf-8"))
                out2 = os.path.join(tmp, "out-crlf")
                pbi_twin(proj, [r for r in approved if r["tool"] == "powerbi"], out2)
                for root, _ds, fs in os.walk(crdir):
                    for fn in fs:
                        rel = os.path.relpath(os.path.join(root, fn), crdir)
                        if open(os.path.join(root, fn), "rb").read() != open(os.path.join(out2, rel), "rb").read():
                            notes.append("pbi (BOM + CRLF) %s differs byte for byte" % rel)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        n_t = sum(1 for r in approved if r["tool"] == "tableau")
        n_p = len(approved) - n_t
        print("%s %s  (%d Tableau rows, %d Power BI rows)%s" % ("ok  " if not notes else "FAIL", case, n_t, n_p,
                                                                 "" if not notes else "\n    " + "\n    ".join(notes)))
        bad += bool(notes)
    return bad


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "check":
        sys.exit(1 if check(a[1], a[2]) else 0)
    sys.exit(__doc__)
