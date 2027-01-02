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
import string
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# Use the same numeric spelling in notes (e.g. uniq=>.1) and replies.
NUMBER = r"[-+]?(?:\d[\d,]*(?:\.\d+)?|(?<![\w.])\.\d+)%?"
NUM = re.compile(r"(?<![\w.\-#])" + NUMBER)
CODE = re.compile(r"\b(?=[A-Z0-9_-]*[A-Z])(?=[A-Z0-9_-]*[0-9_-]|[A-Z]{2,})[A-Z0-9][A-Z0-9_-]{1,}\b")
SNAKE = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")
# Quotes are matched pairs: "...", “...”, ‘...’, or '...' with no letter or digit outside either mark, so the
# apostrophe in "It's" or "provider's" never opens or closes a quote (audit 3, Antigravity P0-1).
QUOTED = re.compile(r"\"([^\"\n]{2,60})\"|“([^”\n]{2,60})”|‘([^’\n]{2,60})’(?!\w)|(?<!\w)'([^'\n]{2,60})'(?!\w)")
QUOTE_TRAIL = ".,;:!?"   # American style puts the sentence's punctuation inside the quotes: "Age band,"
DATE = re.compile(r"\b(?:19|20)\d\d-\d\d(?:-\d\d)?\b")


def name_parts(raw):
    """The parts of every snake_case name the rows hold: a plain "ID" copies member_id's "id", it invents nothing."""
    return {p for n in SNAKE.findall(raw.lower()) for p in n.split("_") if p}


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
NOT_VALUE = sorted((w["word"] for w in WORDS if w["kind"] == "notvalue"), key=len, reverse=True)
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
    for m in QUOTED.finditer(text):
        q = next(g for g in m.groups() if g is not None).strip().rstrip(QUOTE_TRAIL).strip()
        if q:
            out.append(("quoted", q))
    return out


_TEMPLATE_LABEL_FIELDS = {
    "role": ("subject",),
    "summarize": (),
    "caption": ("value",),
    "folder": ("value",),
    "hidden": (),
    "active": ("subject",),
    "levels": ("value",),
    "hunch": ("subject",),
}
_TEMPLATE_WHY_FIELDS = ("why",)


def _format_with_spans(pattern, values, protected_keys, rationale_keys=()):
    out, label_spans, why_spans, pos = [], [], [], 0
    for literal, field_name, format_spec, conversion in string.Formatter().parse(pattern):
        if literal:
            out.append(literal)
            pos += len(literal)
        if field_name is not None:
            val = values[field_name]
            if conversion == "r":
                val = repr(val)
            elif conversion == "s":
                val = str(val)
            elif conversion == "a":
                val = ascii(val)
            piece = format(val, format_spec or "")
            start = pos
            out.append(piece)
            pos += len(piece)
            if piece:
                if field_name in protected_keys:
                    label_spans.append((start, pos))
                if field_name in rationale_keys:
                    why_spans.append((start, pos))
    text = "".join(out)
    # Include enclosing template quotes (e.g. caption 'Show it as "{value}".') so masking leaves no stray quotes.
    expanded = []
    for s, e in label_spans:
        if s > 0 and e < len(text) and text[s - 1] == '"' and text[e] == '"':
            expanded.append((s - 1, e + 1))
        else:
            expanded.append((s, e))
    return text, expanded, why_spans


def _mask_spans(text, spans):
    if not spans:
        return text
    n = len(text)
    norm = []
    for start, end in spans:
        s, e = max(0, start), min(n, end)
        if s < e:
            norm.append((s, e))
    if not norm:
        return text
    norm.sort()
    merged = [norm[0]]
    for s, e in norm[1:]:
        ps, pe = merged[-1]
        if s <= pe:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    out, cur = [], 0
    for s, e in merged:
        out.append(text[cur:s])
        out.append(" ")
        cur = e
    out.append(text[cur:])
    return "".join(out)


def _template_spans(text, rows):
    """If text is the exact template rendering for single-subject rows, return (label_spans, rationale_spans)."""
    if not rows:
        return (), ()
    subjects = {r.get("subject") for r in rows}
    if len(subjects) != 1 or None in subjects:
        return (), ()
    if not all("attr" in r and "value" in r for r in rows):
        return (), ()
    tpl_text, tpl_labels, tpl_whys = _explain_with_spans(rows)
    if not tpl_text or text.strip() != tpl_text:
        return (), ()
    lead = len(text) - len(text.lstrip())
    return (
        [(lead + s, lead + e) for s, e in tpl_labels],
        [(lead + s, lead + e) for s, e in tpl_whys],
    )


def _template_label_spans(text, rows):
    """If text is the exact template rendering for single-subject rows, return its inserted label spans."""
    return _template_spans(text, rows)[0]


def _rationale_phrases(rows, attrs=None):
    """Multi-word rationale phrases copied from row notes (single words are never exempted in free prose)."""
    seen, out = set(), []
    for r in rows:
        if attrs is not None and r.get("attr") not in attrs:
            continue
        note = (r.get("note") or "").strip()
        if not note:
            continue
        m = re.match(r"(?:confidence|p)\s+[\d.]+;\s*(.*)", note)
        why = (m.group(1) if m else note).strip().lower()
        if len(re.findall(r"[a-z]+", why)) >= 2 and why not in seen:
            seen.add(why)
            out.append(why)
    out.sort(key=len, reverse=True)
    return out


_NON_MODIFIER_WORDS = frozenset({
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "as", "like", "by", "of", "to", "in", "for", "from", "on", "at", "with",
    "it", "its", "this", "that", "these", "those", "or", "and", "not", "no",
})
_ALL_DOMAIN_WORDS = frozenset(w for dom in DOMAINS.values() for w in dom)
_APOS = r"['\u2019\u02bc]"
_LABEL_REF_VERB_SUFFIX = re.compile(
    r"(?<![a-z0-9])(?:captioned|labeled|labelled|named|titled|called|"
    r"(?:captioned|labeled|labelled|named|titled|called)\s+as)\s+$",
    re.I,
)
_LABEL_REF_COLON_SUFFIX = re.compile(
    r"(?<![a-z0-9])(?:caption|label|title|name|folder)\s*:\s*$",
    re.I,
)
_AGG_SUBJECT_WORD = re.compile(
    r"\b(?:aggregation|aggregations|summarization|summarizations|summary|summaries|"
    r"calculation|calculations|rollup|rollups|summarize|summarizing|"
    r"operation|method|function)\b",
    re.I,
)
_PASSIVE_DISPLAY_AS_SUFFIX = re.compile(r"(?<![a-z0-9])(?:shown|displayed)\s+as\s+$", re.I)
_PARA_BREAK = r"\r?\n[ \t]*\r?\n"
_CLAUSE_START_BEFORE_SUBJ = r"(?:^|(?:[.!?;:(]|" + _PARA_BREAK + r")\s*|,\s*|\b(?:that|where|and|but|while|so)\s+)"
_DISPLAY_COPULA = r"(?:(?:is|was|will\s+be|would\s+be|should\s+be|to\s+be|can\s+be|may\s+be)\s+)?"
_STANDALONE_DEFAULT_SUBJ = re.compile(
    r"(?:^|(?:[.!?;:(,]|" + _PARA_BREAK + r")\s*|\b(?:and|but|while|so|where|that|whose)\s+)"
    r"(?:the|its|this|that)\s+default\s+" + _DISPLAY_COPULA + r"$",
    re.I,
)
_UNFINISHED_TAIL_RE = re.compile(
    r"(?:\b(?:for|of|on|in|to|by|from|at|as|with|into|onto|over|under|about|per|via|"
    r"using|regarding|between|among|through|across|without|within|"
    r"the|a|an|this|that|these|those|its|their|our|my|your|his|her|whose|which|"
    r"is|are|was|were|be|been|being|will|would|should|shall|can|could|may|might|must|"
    r"has|have|had|do|does|did|and|or|but|while|so|where)|[,(\-])\s*$",
    re.I,
)
_CONTINUATION_HEAD_RE = re.compile(
    r"^\s*(?:is|are|was|were|be|been|being|will|would|should|shall|can|could|may|might|must|"
    r"has|have|had|for|of|on|to|in|by|as|with|from|captioned|labeled|labelled|named|titled|called|"
    r"shown|displayed)\b",
    re.I,
)
_NOUN_HEAD_END = r"(?![a-z0-9_'\u2019\u02bc]|\s+(?:default\s+)?(?:aggregation|summarization|summary|calculation|rollup)\b)"
_LABEL_AS_COMPLEMENT = (
    r"\s+as\s+(?:"
    r"(?:(?:a|an|the)\s+)?(?:(?:foreign|primary|surrogate|technical|hidden|visible)\s+)?"
    r"(?:measure|dimension|date|key|column|field)" + _NOUN_HEAD_END + r"|"
    r"(?:(?:a|an|the|its)\s+)?(?:caption|label|display\s+name|title|name)" + _NOUN_HEAD_END +
    r")"
)
_LABEL_SHOW_PREFIX = re.compile(r"(?:(?<![a-z0-9])(?:show|shows|display|displays)\s+)$", re.I)
_LABEL_SHOW_AS_SUFFIX = re.compile(r"^" + _LABEL_AS_COMPLEMENT, re.I)
_FOLDER_PREP_PREFIX = re.compile(r"(?:(?<![a-z0-9])(?:in|under|into)\s+(?:the\s+)?)$", re.I)
_FOLDER_SUFFIX = re.compile(r"^\s+folder\b", re.I)
_SENTENCE_START_PREFIX = re.compile(r"(?:^|[.!?]\s+|" + _PARA_BREAK + r"\s*)$")
_LABEL_SUBJECT_SUFFIX = re.compile(
    r"^(?:\s*\([^)]*\))?"
    r"(?:\s+(?:is|was|looks\s+like|appears\s+to\s+be|should\s+be|would\s+be)\s+"
    r"(?:(?:a|an)\s+)?(?:(?:measure|dimension|date|key|column|field)" + _NOUN_HEAD_END +
    r"|shown(?=$|[.,;!]|\s+(?:rather\s+than|instead\s+of|not\s+hidden|and\b|in\s+the\s+[a-z0-9_ -]+\s+folder\b))"
    r"|proposed(?!\s+as\b)"
    r"|hidden|summarized|summed|averaged|counted|aggregated|captioned|labeled|labelled|in\s+the\b)|"
    r"\s+(?:is|was|should\s+be|would\s+be)\s+(?:shown|proposed)" + _LABEL_AS_COMPLEMENT + r"|"
    r"\s+(?:is|was)\s+the\s+(?:column|field|caption|label)" + _NOUN_HEAD_END + r"|"
    r"\s+(?:belongs|lives|sits|appears)\s+in\b)",
    re.I,
)
_PASSIVE_AGG_AFTER = re.compile(
    r"^\s+(?:by\s+default\b|as\s+(?:(?:a|an|the|its)\s+)?(?:default\s+)?(?:aggregation|summarization|summary|calculation|rollup)\b)",
    re.I,
)


_SENT_SPLIT_RE = re.compile(r"[.!?;:]|" + _PARA_BREAK)
_COLON_SEG_SPLIT_RE = re.compile(r"[.!?;:(,]|" + _PARA_BREAK)


def _subject_names(rows):
    """Normalized subject identifiers from rows (e.g. 'fct_claim.paid_amt', 'paid_amt')."""
    seen, out = set(), []
    for r in rows:
        subj = (r.get("subject") or "").strip().lower()
        if not subj:
            continue
        short = subj.split(":", 1)[1] if ":" in subj else subj
        for cand in (subj, short, short.rsplit(".", 1)[-1]):
            cand = cand.strip()
            if cand and cand not in seen:
                seen.add(cand)
                out.append(cand)
    out.sort(key=len, reverse=True)
    return out


def _qualified_subject_spans(text, rows):
    """Spans of known qualified subject identifiers that contain clause-delimiter punctuation."""
    subj_parts = [re.escape(s) for s in _subject_names(rows) if _COLON_SEG_SPLIT_RE.search(s)]
    if not subj_parts:
        return []
    pat = re.compile(r"(?<![a-z0-9_])(?:" + "|".join(subj_parts) + r")(?![a-z0-9_])", re.I)
    return [(m.start(), m.end()) for m in pat.finditer(text)]


def _last_clause_segment(text, delim_re, rows=()):
    """Return text after the last delimiter outside known qualified subject identifiers."""
    masked = text
    subj_parts = [re.escape(s) for s in _subject_names(rows) if delim_re.search(s)]
    if subj_parts:
        pat = re.compile(r"(?<![a-z0-9_])(?:" + "|".join(subj_parts) + r")(?![a-z0-9_])", re.I)
        masked = pat.sub(lambda m: "x" * len(m.group(0)), masked)
    last_end = 0
    for m in delim_re.finditer(masked):
        if "\n" in m.group(0) and (
            _UNFINISHED_TAIL_RE.search(text[:m.start()])
            or _CONTINUATION_HEAD_RE.search(text[m.end():])
        ):
            continue
        last_end = m.end()
    return text[last_end:]


def _is_sentence_start(before):
    """True at string start, after sentence punctuation, or after a blank line following a finished clause."""
    m = _SENTENCE_START_PREFIX.search(before)
    if not m:
        return False
    boundary = m.group(0)
    if "\n" in boundary and not re.search(r"[.!?]", boundary):
        return _UNFINISHED_TAIL_RE.search(before[:m.start()]) is None
    return True


def _is_label_ref_context(before, after, rows=()):
    """True for explicit naming/label cues unless the subject or complement is an aggregation."""
    if _PASSIVE_AGG_AFTER.search(after):
        return False
    m_colon = _LABEL_REF_COLON_SUFFIX.search(before)
    if m_colon:
        seg = _last_clause_segment(before[:m_colon.start()], _COLON_SEG_SPLIT_RE, rows)
        return not _AGG_SUBJECT_WORD.search(seg)
    m_verb = _LABEL_REF_VERB_SUFFIX.search(before)
    if not m_verb:
        return False
    prefix = before[:m_verb.start()]
    sent = _last_clause_segment(prefix, _SENT_SPLIT_RE, rows)
    clauses = re.split(
        r"(?:,\s*(?:and|but|while|so)\b|,\s+|\b(?:and|but|while|so|whose|where|that)\b)",
        sent,
        flags=re.I,
    )
    tail = clauses[-1]
    tail_head = re.sub(r"^\s*(?:(?:which|that|it)\s+)?" + _DISPLAY_COPULA + r"$", "", tail, flags=re.I).strip()
    scope = tail if tail_head else sent
    if _AGG_SUBJECT_WORD.search(scope) or _STANDALONE_DEFAULT_SUBJ.search(scope):
        return False
    return True


def _is_passive_display_label_context(before, after, rows):
    """True only when passive 'shown/displayed as' clearly refers to the field or its label."""
    if not _PASSIVE_DISPLAY_AS_SUFFIX.search(before):
        return False
    if _PASSIVE_AGG_AFTER.search(after):
        return False
    prefix = _PASSIVE_DISPLAY_AS_SUFFIX.sub("", before)
    subj_parts = [re.escape(s) for s in _subject_names(rows)]
    label_noun = r"(?:(?:column|field)\s+)?(?:caption|label|display\s+name|title|name)" + _NOUN_HEAD_END
    owners = [r"(?:the|its|this|that|(?:the\s+)?(?:column|field)(?:" + _APOS + r"s)?)"]
    if subj_parts:
        owners.append(r"(?:%s)%ss" % ("|".join(subj_parts), _APOS))
    subj_choices = [
        r"(?:the|this|that)\s+(?:column|field)" + _NOUN_HEAD_END,
        r"(?:%s)\s+%s" % ("|".join(owners), label_noun),
    ]
    if subj_parts:
        subj_choices.append(r"(?:%s)(?![a-z0-9_.'\u2019\u02bc])" % "|".join(subj_parts))
    field_or_label = r"(?:%s)" % "|".join(subj_choices)
    m_direct = re.search(
        r"(" + _CLAUSE_START_BEFORE_SUBJ + r")(" + field_or_label + r")(?:\s*\([^)]*\))?\s+" + _DISPLAY_COPULA + r"$",
        prefix,
        re.I,
    )
    if m_direct:
        boundary = m_direct.group(1)
        subj_start = m_direct.start(2)
        spans = _qualified_subject_spans(prefix, rows)
        in_qualified_id = any(s < subj_start < e for s, e in spans)
        attached_punct = (
            subj_start >= 2
            and prefix[subj_start - 1] in ".:"
            and re.match(r"[a-z0-9_]", prefix[subj_start - 2], re.I) is not None
        )
        unfinished_para = (
            "\n" in boundary
            and not re.search(r"[.!?;:(,]", boundary)
            and _UNFINISHED_TAIL_RE.search(prefix[:m_direct.start(1)]) is not None
        )
        if not in_qualified_id and not attached_punct and not unfinished_para:
            return True
    clause = _last_clause_segment(prefix, _SENT_SPLIT_RE, rows).lstrip()
    m_head = re.match(
        r"^" + field_or_label + r"(?:\s*\([^)]*\))?\s+"
        r"(?:is|was|looks\s+like|appears\s+to\s+be|should\s+be|would\s+be)\b",
        clause,
        re.I,
    )
    m_tail = re.search(r"\band\s+" + _DISPLAY_COPULA + r"$", clause, re.I)
    if m_head and m_tail and m_head.end() <= m_tail.start():
        middle = clause[m_head.end():m_tail.start()]
        if (not re.search(r"\b(?:aggregation|summarization|summary|calculation|chart|visual|report)\b", middle, re.I)
                and not re.search(r"(?:,|\band\b|\bbut\b|\bwhile\b)[^.!?;:]*\b(?:is|are|was|were)\b", middle, re.I)):
            return True
    return False


def _is_multiword_label_context(before, after, rows=()):
    if _is_label_ref_context(before, after, rows):
        return True
    if _is_passive_display_label_context(before, after, rows):
        return True
    if _LABEL_SHOW_PREFIX.search(before) and _LABEL_SHOW_AS_SUFFIX.search(after):
        return True
    if _FOLDER_PREP_PREFIX.search(before) and _FOLDER_SUFFIX.search(after):
        return True
    if _is_sentence_start(before) and _LABEL_SUBJECT_SUFFIX.search(after):
        return True
    return False


def _multiword_labels(rows):
    """Multi-word caption/folder values with at least two non-article words."""
    seen, out = set(), []
    for r in rows:
        if r.get("attr") not in ("caption", "folder"):
            continue
        val = (r.get("value") or "").strip().lower()
        toks = re.findall(r"[a-z]+", val)
        content = [t for t in toks if t not in ("a", "an", "the")]
        if len(content) >= 2 and val not in seen:
            seen.add(val)
            out.append(val)
    out.sort(key=len, reverse=True)
    return out


def _mask_multiword_labels(plain, rows):
    """Mask exact multi-word copied captions/folders only in explicit label-reference or field-subject contexts."""
    for label in _multiword_labels(rows):
        words = r"\s+".join(re.escape(tok) for tok in label.split())
        pat = re.compile(r"(?<![a-z0-9])" + words + r"(?![a-z0-9])", re.I)
        out, pos = [], 0
        for m in pat.finditer(plain):
            out.append(plain[pos:m.start()])
            if _is_multiword_label_context(plain[:m.start()], plain[m.end():], rows):
                out.append(" ")
            else:
                out.append(m.group(0))
            pos = m.end()
        out.append(plain[pos:])
        plain = "".join(out)
    return plain


def _note_modifier_domain_bigrams(rows):
    """Contiguous modifier + domain-word bigrams copied from row notes (e.g. 'calendar key')."""
    seen, out = set(), []
    for phrase in _rationale_phrases(rows):
        toks = re.findall(r"[a-z]+", phrase)
        for a, b in zip(toks, toks[1:]):
            if a not in _NON_MODIFIER_WORDS and b in _ALL_DOMAIN_WORDS:
                pair = (a, b)
                if pair not in seen:
                    seen.add(pair)
                    out.append(pair)
    return out


_RATIONALE_CUE = (
    r"(?:(?<![a-z0-9])(?:mostly\s+)?because\s+of|"
    r"(?<![a-z0-9])due\s+to|"
    r"(?<![a-z0-9])based\s+on|"
    r"(?<![a-z0-9])(?:reason|rationale|note)\s*:)\s+"
)
_HIDDEN_RATIONALE_CUE = r"(?:(?<![a-z0-9])(?:hidden|shown)\s+as)\s+"
_NON_PREDICATIVE_PREP = r"(?:(?<![a-z0-9])(?:of|to|from)\s+(?:the|a|an|its|each|this|that)\s+)"


def _mask_rationale_contexts(plain, rows):
    """In free prose, mask copied multi-word rationales only in explicit non-predicative contexts."""
    for phrase in _rationale_phrases(rows):
        words = r"\s+".join(re.escape(tok) for tok in phrase.split())
        plain = re.sub(
            r"(" + _RATIONALE_CUE + r")" + words + r"(?![a-z0-9])",
            r"\1 ",
            plain,
            flags=re.I,
        )
    for phrase in _rationale_phrases(rows, attrs={"hidden"}):
        words = r"\s+".join(re.escape(tok) for tok in phrase.split())
        plain = re.sub(
            r"(" + _HIDDEN_RATIONALE_CUE + r")" + words + r"(?![a-z0-9])",
            r"\1 ",
            plain,
            flags=re.I,
        )
    for mod, word in _note_modifier_domain_bigrams(rows):
        plain = re.sub(
            r"(" + _NON_PREDICATIVE_PREP + r")" + re.escape(mod) + r"\s+" + re.escape(word) + r"(?![a-z0-9])",
            r"\1 ",
            plain,
            flags=re.I,
        )
    return plain


def check(text, rows, label_spans=None, rationale_spans=None):
    nums, low, raw = facts(rows)
    bad = []
    if label_spans is None or rationale_spans is None:
        tpl_labels, tpl_whys = _template_spans(text, rows)
        if label_spans is None:
            label_spans = tpl_labels
        if rationale_spans is None:
            rationale_spans = tpl_whys
    # Mask trusted template label spans before claims, confidence, and value-word checks.
    masked = _mask_spans(text, label_spans)
    for kind, c in claims(masked):
        if kind == "number":
            n = norm_num(c)
            if n is not None and n not in (nums[1] if c.endswith("%") else nums[0]):
                bad.append((kind, c))
        elif kind in ("code", "name", "date"):
            if c not in raw and not (kind == "code" and c.lower() in name_parts(raw)):
                bad.append((kind, c))
        elif kind == "quoted" and c.lower() not in low:
            bad.append((kind, c))
    # a number said to be the confidence must be a confidence the rows give, not just any number in them
    conf = confidences(rows)
    for m in CONF_NUM.finditer(percent_symbols(masked)):
        c = m.group(1) or m.group(2)
        n = norm_num(c)
        if n is None or not conf:
            continue
        x = float(n) / 100 if c.endswith("%") else float(n)
        if "%.6g" % x not in conf:
            bad.append(("confidence", c))
    # a word that names a value of an attribute the rows set ("dimension" for role) must name THAT value;
    # only explicitly identified label spans, copied rationale spans, quoted spans, and qualified ids are masked here
    plain = _mask_spans(text, list(label_spans) + list(rationale_spans)).lower()
    if not rationale_spans:
        plain = _mask_rationale_contexts(plain, rows)
    plain = QUOTED.sub(" ", plain)                                           # a quoted caption/label is checked above
    for phrase in NOT_VALUE:                                                # "dimension table": another table, not a role
        plain = re.sub(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", " ", plain)
    if not label_spans:
        plain = _mask_multiword_labels(plain, rows)
    plain = re.sub(r"\S*[a-z0-9][:_=.>#][^\s,()]+", " ", plain)           # names and feature ids copied from rows
    said = set(re.findall(r"[a-z]+", plain))
    have = {r.get("attr"): r["value"] for r in rows}
    for attr, dom in DOMAINS.items():
        for w, v in dom.items():
            if w not in said:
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


def _explain_with_spans(rows):
    """Render one subject's template explanation and return (text, label_spans, rationale_spans)."""
    if not rows:
        return "", [], []
    subjects = {r["subject"] for r in rows}
    if len(subjects) > 1:
        raise ValueError("explain expects one subject's rows, got %d: %s" % (len(subjects), ", ".join(sorted(subjects))))
    tpl = load_templates()
    by = {r["attr"]: r for r in rows}
    subj = rows[0]["subject"]
    short_subj = subj.split(":", 1)[1] if ":" in subj else subj
    parts, label_spans, why_spans, offset = [], [], [], 0
    for attr in ("role", "summarize", "caption", "folder", "hidden", "active", "levels", "hunch"):
        r = by.get(attr)
        if not r:
            continue
        if parts:
            offset += 1
        m = re.match(r"(?:confidence|p) ([\d.]+); (.*)", r.get("note", ""))
        conf, why = (m.group(1), m.group(2)) if m else ("", r.get("note", ""))
        values = {
            "subject": short_subj,
            "value": r["value"],
            "conf": conf,
            "why": why,
            "origin": r.get("origin", "savant"),
            "attr": attr,
        }
        piece, piece_labels, piece_whys = _format_with_spans(
            tpl.get(attr, "{attr}: {value}."), values, _TEMPLATE_LABEL_FIELDS.get(attr, ()), _TEMPLATE_WHY_FIELDS
        )
        parts.append(piece)
        for s, e in piece_labels:
            label_spans.append((offset + s, offset + e))
        for s, e in piece_whys:
            why_spans.append((offset + s, offset + e))
        offset += len(piece)
    return " ".join(parts), label_spans, why_spans


def explain(rows):
    """One subject's proposals, in plain words. Templates are rows; values are pasted, never computed."""
    return _explain_with_spans(rows)[0]


def explain_default(rows, rewrite=None):
    """W09 (T17): serve the row-template explanation by default; keep a model rewrite only when check() passes.

    `rewrite` may be None (default: zero model calls), a candidate string, or a callable `rewrite(rows, template)`.
    Any blank, non-string, crashing, or unfaithful rewrite falls back to the verified template answer.
    """
    template, tpl_spans, tpl_whys = _explain_with_spans(rows)
    if not rows or not template:
        return {
            "text": "",
            "source": "empty",
            "ok": False,
            "rewrite_attempted": False,
            "rewrite_kept": False,
            "rejected": [("empty", "no rows to explain")],
        }
    tpl_ok, tpl_bad = check(template, rows, label_spans=tpl_spans, rationale_spans=tpl_whys)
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
