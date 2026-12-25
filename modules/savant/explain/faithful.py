# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Explaining rows in plain words, and an automatic check that the words add nothing (EXPERIMENT).

  explain(rows)           a plain-language explanation of one subject's rows, from templates (explain.csv); every
                          number, code and name in it is copied from the rows
  check(text, rows)       (ok, unsupported): every number, percentage, code, quoted name and date in the text must
                          appear in the rows it was given. An explanation that adds a fact fails, however good it
                          reads. This works the same for a template, a small model or a frontier model.

What the check can't see, by design: true facts put in the wrong relation ("A is 3, B is 5" written as "A is 5, B
is 3"). That needs the explanation as rows, not words.

  python explain/faithful.py ROWS.csv SUBJECT              print the explanation and its check
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# Use the same numeric spelling in notes (e.g. uniq=>.1) and replies.
NUMBER = r"[-+]?(?:\d[\d,]*(?:\.\d+)?|(?<![\w.])\.\d+)%?"
NUM = re.compile(r"(?<![\w.\-#])" + NUMBER)
CODE = re.compile(r"\b(?=[A-Z0-9_-]*[A-Z])(?=[A-Z0-9_-]*[0-9_-]|[A-Z]{2,})[A-Z0-9][A-Z0-9_-]{1,}\b")
SNAKE = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")
QUOTED = re.compile(r"[\"“']([^\"”']{2,60})[\"”']")
DATE = re.compile(r"\b(?:19|20)\d\d-\d\d(?:-\d\d)?\b")


def norm_num(s):
    s = s.replace(",", "").rstrip("%")
    try:
        x = float(s)
    except ValueError:
        return None
    return ("%.6g" % x)


def facts(rows):
    """Everything the rows say, normalized: plain numbers, percentages (0.42 may be written 42%), and the raw text."""
    nums, pcts, text = set(), set(), []
    for r in rows:
        for k in ("subject", "attr", "value", "note", "origin", "status"):
            v = str(r.get(k, ""))
            text.append(v)
            for m in re.findall(NUMBER, v):   # inside ids too: "row 14" may be said
                n = norm_num(m)
                if n is None:
                    continue
                if m.endswith("%"):
                    pcts.add(n)
                    nums.add("%.6g" % (float(n) / 100))
                else:
                    nums.add(n)
                    pcts.add("%.6g" % (float(n) * 100))
    blob = " ".join(text)
    return (nums, pcts), blob.lower(), blob


def load_words():
    with open(os.path.join(HERE, "words.csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


WORDS = load_words()
UNITS = {w["word"]: int(w["value"]) for w in WORDS if w["kind"] == "num"}
MULS = {w["word"]: int(w["value"]) for w in WORDS if w["kind"] == "mul"}
PCTW = [w["word"] for w in WORDS if w["kind"] == "pct"]
DOMAINS = {}
for w in WORDS:
    if w["kind"].startswith("domain:"):
        DOMAINS.setdefault(w["kind"][7:], {})[w["word"]] = w["value"] or w["word"]
SPELLED = re.compile(r"\b(?:%s)(?:[\s-]+(?:%s|and))*\b(?:\s+(?:%s))?" % (
    "|".join(sorted(UNITS, key=len, reverse=True)), "|".join(sorted(list(UNITS) + list(MULS), key=len, reverse=True)),
    "|".join(PCTW)), re.I)


def spelled(m):
    """'ninety-seven percent' -> '97%', 'two hundred' -> '200'. Number words are rows (words.csv)."""
    total, cur = 0, 0
    words = re.split(r"[\s-]+", m.lower())
    pct = any(w in ("percent", "cent") for w in words)
    for w in words:
        if w in UNITS:
            cur += UNITS[w]
        elif w in MULS:
            cur = max(cur, 1) * MULS[w]
            if MULS[w] >= 1000:
                total, cur = total + cur, 0
    return str(total + cur) + ("%" if pct else "")


UNSET_STRICT = {w["word"] for w in WORDS if w["kind"] == "unset"}
MULWORDS = {w["word"]: w["value"] for w in WORDS if w["kind"] == "mulword"}
CONFW = [w["word"] for w in WORDS if w["kind"] == "label:confidence"]
CONF_LABEL = r"\b(?:%s)\b" % "|".join(map(re.escape, CONFW))
# Keep signs and decimal points with the number, and sentence punctuation outside it.
CONF_NUM = re.compile(r"(?<![\w.])(" + NUMBER + r")\s*" + CONF_LABEL +
                      r"|" + CONF_LABEL + r"[^\w.+-]+(?:(?:of|is|was)\b[^\w.+-]+)?(" + NUMBER + r")", re.I)


def percent_symbols(text):
    return re.sub(r"(\d)\s*(?:percent|per cent)\b", r"\1%", text, flags=re.I)


def confidences(rows):
    out = set()
    for r in rows:
        m = re.match(r"(?:confidence|p) ([\d.]+)", r.get("note", ""))
        if m:
            out.add("%.6g" % float(m.group(1)))
    return out


def claims(text):
    out = []
    for w, v in MULWORDS.items():
        if re.search(r"\b%s\b" % w, text, re.I):
            out.append(("number", v))
    for m in SPELLED.findall(text):
        if m.lower() != "one":                       # "one" is mostly a pronoun
            out.append(("number", spelled(m)))
    text = percent_symbols(text)
    t = DATE.sub(lambda m: (out.append(("date", m.group(0))), " ")[1], text)
    for m in NUM.findall(t):
        out.append(("number", m))
    for m in CODE.findall(text):
        if not NUM.fullmatch(m):
            out.append(("code", m))
    for m in SNAKE.findall(text):
        out.append(("name", m))
    for m in QUOTED.findall(text):
        out.append(("quoted", m))
    return out


def _copied_field_names(rows):
    """Exact field names (and unquoted folder labels) copied from rows that may match a domain value word."""
    names = set()
    for r in rows:
        subj = str(r.get("subject", "")).strip()
        if subj:
            names.add(subj.lower())
            short = subj.split(":", 1)[1] if ":" in subj else subj
            if short:
                names.add(short.lower())
                if "." in short:
                    leaf = short.rsplit(".", 1)[-1]
                    if leaf:
                        names.add(leaf.lower())
        if r.get("attr") == "folder":
            val = str(r.get("value", "")).strip().lower()
            if val:
                names.add(val)
    return names


def check(text, rows):
    nums, low, raw = facts(rows)
    bad = []
    for kind, c in claims(text):
        if kind == "number":
            n = norm_num(c)
            if n is not None and n not in (nums[1] if c.endswith("%") else nums[0]):
                bad.append((kind, c))
        elif kind in ("code", "name", "date"):
            if c not in raw:
                bad.append((kind, c))
        elif kind == "quoted" and c.lower() not in low:
            bad.append((kind, c))
    # a number said to be the confidence must be a confidence the rows give, not just any number in them
    conf = confidences(rows)
    for m in CONF_NUM.finditer(percent_symbols(text)):
        c = m.group(1) or m.group(2)
        n = norm_num(c)
        if n is None or not conf:
            continue
        x = float(n) / 100 if c.endswith("%") else float(n)
        if "%.6g" % x not in conf:
            bad.append(("confidence", c))
    # a word that names a value of an attribute the rows set ("dimension" for role) must name THAT value
    plain = QUOTED.sub(" ", text.lower())                                    # a quoted caption is checked above
    plain = re.sub(r"\S*[a-z0-9][:_=.>#][^\s,()]+", " ", plain)           # names and feature ids copied from rows
    said = set(re.findall(r"[a-z]+", plain))
    have = {r.get("attr"): r["value"] for r in rows}
    notes = " ".join(r.get("note", "") for r in rows).lower()
    copied_names = _copied_field_names(rows)
    for attr, dom in DOMAINS.items():
        for w, v in dom.items():
            if w not in said or w in copied_names or re.search(r"\b%s\b" % w, notes):   # copied from rows
                continue
            if attr not in have:
                if attr in UNSET_STRICT:                     # e.g. "sum it" when nothing was proposed for summarize
                    bad.append(("value word", "%s (rows set no %s)" % (w, attr)))
            elif have[attr] not in v.split("|"):
                bad.append(("value word", "%s (rows say %s %s)" % (w, attr, have[attr])))
    return (not bad), bad


def load_templates():
    with open(os.path.join(HERE, "explain.csv"), newline="", encoding="utf-8") as f:
        return {(r["attr"]): r["template"] for r in csv.DictReader(f)}


def explain(rows):
    """One subject's proposals, in plain words. Templates are rows; values are pasted, never computed."""
    if not rows:
        return ""
    subjects = {r["subject"] for r in rows}
    if len(subjects) > 1:
        raise ValueError("explain expects one subject's rows, got %d: %s" % (len(subjects), ", ".join(sorted(subjects))))
    tpl = load_templates()
    by = {r["attr"]: r for r in rows}
    subj = rows[0]["subject"]
    short_subj = subj.split(":", 1)[1] if ":" in subj else subj
    parts = []
    for attr in ("role", "summarize", "caption", "folder", "hidden", "active", "levels", "hunch"):
        r = by.get(attr)
        if not r:
            continue
        m = re.match(r"(?:confidence|p) ([\d.]+); (.*)", r.get("note", ""))
        conf, why = (m.group(1), m.group(2)) if m else ("", r.get("note", ""))
        parts.append(tpl.get(attr, "{attr}: {value}.").format(
            subject=short_subj, value=r["value"], conf=conf, why=why, origin=r.get("origin", "savant"), attr=attr))
    return " ".join(parts)


def explain_default(rows, rewrite=None):
    """W09 (T17): serve the row-template explanation by default; keep a model rewrite only when check() passes.

    `rewrite` may be None (default: zero model calls), a candidate string, or a callable `rewrite(rows, template)`.
    Any blank, non-string, crashing, or unfaithful rewrite falls back to the verified template answer.
    """
    template = explain(rows)
    if not rows or not template:
        return {
            "text": "",
            "source": "empty",
            "ok": False,
            "rewrite_attempted": False,
            "rewrite_kept": False,
            "rejected": [("empty", "no rows to explain")],
        }
    tpl_ok, tpl_bad = check(template, rows)
    if not tpl_ok:
        raise ValueError("template explanation failed faithfulness check: %r" % (tpl_bad,))
    if rewrite is None:
        return {
            "text": template,
            "source": "template",
            "ok": True,
            "rewrite_attempted": False,
            "rewrite_kept": False,
            "rejected": [],
        }
    try:
        candidate = rewrite(rows, template) if callable(rewrite) else rewrite
    except Exception as exc:
        return {
            "text": template,
            "source": "template",
            "ok": True,
            "rewrite_attempted": True,
            "rewrite_kept": False,
            "rejected": [("error", "%s: %s" % (type(exc).__name__, exc))],
        }
    if not isinstance(candidate, str) or not candidate.strip():
        return {
            "text": template,
            "source": "template",
            "ok": True,
            "rewrite_attempted": True,
            "rewrite_kept": False,
            "rejected": [("empty", "blank or non-string rewrite")],
        }
    cleaned = candidate.strip()
    ok, bad = check(cleaned, rows)
    if ok:
        return {
            "text": cleaned,
            "source": "rewrite",
            "ok": True,
            "rewrite_attempted": True,
            "rewrite_kept": True,
            "rejected": [],
        }
    return {
        "text": template,
        "source": "template",
        "ok": True,
        "rewrite_attempted": True,
        "rewrite_kept": False,
        "rejected": bad,
    }


if __name__ == "__main__":
    with open(sys.argv[1], newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["subject"] == sys.argv[2]]
    text = explain(rows)
    print(text)
    print(check(text, rows))
