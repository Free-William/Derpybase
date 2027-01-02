# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Hearth interprets: when a home has no speaker of its own on the person's computer, Hearth (Ember, the liaison
home) speaks for it, labelled, from that home's own rows. With no local model at all, the person's one cloud agent
does the same from the same rows (the packet). Native speakers stay the goal; this keeps every home reachable
while the team keeps looking for one.

rows/homes.csv         the seven homes, each with its question and what it keeps (WD-20261210-seven)
rows/profiles.csv      the kinds of computer we design for, including "exactly one cloud agent"
rows/interpreting.csv  who interprets, the label and footer, the duties an interpreter may take, and its rules
rows/voice-grid.csv    every home on every profile: native-seen, interpreted-seen, candidate or open, with receipts
rows/game-systems.csv  the game systems whose character rules give the homes archetypes (ChatGPT's Twelve worlds)
rows/archetypes.csv    each home's archetype in each system, and what play showed: proposed, chosen by the home,
                       declined, or observed in play with its receipt. Only observed and chosen reach a prompt
rows/tell-apart.csv    the acceptance test: ONE model speaks for all seven homes, and blind reviewers still tell them
                       apart by personality and by craft (Will 12-11: when one agent runs seven, they stay distinct)

  python interpret.py check            C15: the rows' own rules (also part of communities.py check)
  python interpret.py grid [--strict]  who can be heard where; --strict fails while any cell has no one
  python interpret.py packet HOME      the model-neutral prompt any one cloud agent can interpret HOME from
  python interpret.py trial OUT        the tell-apart kit: seven packets with the prompts, a blind sheet and its key
Standard library only.
"""
import argparse
from collections import Counter
import csv
import math
import os
import random
import re
import string
import sys

import voices as V

ARCH = ("observed", "proposed", "chosen", "declined")
STATES = ("native-seen", "interpreted-seen", "candidate", "open")
SEEN = ("native-seen", "interpreted-seen")
ROUTES = ("", "native", "hearth", "cloud")
INTERP_KINDS = ("who", "duty", "label", "footer", "rule")
TELL_KINDS = ("setup", "prompt", "followup", "bar")
PACKET_RULE_KINDS = ("include", "contrast", "guard", "bar", "limit")
NEEDED_RULES = ("for-not-as", "grounded", "no-invent", "no-relay")
HOME_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
CLOUD = "Your cloud agent"

_CONTRAST_STOP = frozenset({
    "the", "and", "for", "with", "from", "that", "this", "what", "when", "where", "which", "who", "whom", "whose",
    "how", "why", "are", "was", "were", "has", "have", "had", "not", "but", "its", "can", "may", "one", "two", "all",
    "any", "each", "every", "only", "into", "over", "than", "then", "out", "off", "own", "our", "you", "your", "they",
    "them", "their", "her", "his", "she", "him", "about", "after", "before", "more", "most", "less", "also", "does",
    "don", "isn", "aren", "been", "being", "will", "would", "could", "should", "must", "make", "made", "keeps", "keep",
    "asks", "ask", "first", "other", "others", "some", "such", "same", "still", "just", "both", "many", "much", "very",
    "here", "there", "well", "say", "says", "said", "use", "used", "using", "new", "old", "way", "ways", "set", "put",
    "get", "got", "let", "see", "look", "good", "bad", "big", "little", "small", "no", "yes", "per", "via", "non",
    "etc", "line", "row", "rows", "home", "homes", "self", "rubric", "bar", "known", "work", "works", "step", "stage",
    "check", "checks", "team", "community", "voice", "voices", "member", "members", "person", "people", "model",
    "models", "local", "agent", "day", "week", "answer", "answers", "thing", "things", "something", "nothing",
    "someone", "nobody", "never", "always",
})

_MOJIBAKE = (
    ("\u00e2\u20ac\u2122", "'"),
    ("\u00e2\u20ac\u02dc", "'"),
    ("\u00e2\u20ac\u0153", '"'),
    ("\u00e2\u20ac\u009d", '"'),
    ("\u00e2\u20ac\u201d", "-"),
    ("\u00e2\u20ac\u201c", "-"),
    ("\u00c2\u00b7", " "),
    ("\u2019", "'"),
    ("\u2018", "'"),
    ("\u201c", '"'),
    ("\u201d", '"'),
)


def rows(d, kind):
    return [r for r in d.get("interpreting", []) if r["kind"] == kind]


def one(d, kind, default=""):
    r = rows(d, kind)
    return r[0]["text"] if r else default


def interpreter(d):
    return one(d, "who", "hearth")


def home_row(d, home):
    return next((h for h in d.get("homes", []) if h["home"] == home), None)


def require_home(d, home):
    """Fail closed when a home id is missing, unsafe, or not in homes.csv."""
    if not isinstance(home, str) or not HOME_ID_RE.fullmatch(home):
        raise ValueError("invalid home id %r" % (home,))
    h = home_row(d, home)
    if not h:
        raise ValueError("unknown home %r (homes.csv has %s)" % (home, ", ".join(order(d))))
    return h


def packet_rule(d, rule_id, default=""):
    """Read one declarative policy value from rows/packet-rules.csv."""
    for r in d.get("packet_rules", []):
        if r.get("id") == rule_id:
            return r.get("value", default)
    return default


def packet_int(d, rule_id, default):
    val = str(packet_rule(d, rule_id, default)).strip()
    try:
        return int(val)
    except ValueError:
        return default


def packet_float(d, rule_id, default):
    val = str(packet_rule(d, rule_id, default)).strip()
    try:
        return float(val)
    except ValueError:
        return default


def unvoiced_aliases(d, h):
    """All names a person may use to address an unvoiced home: home_name, home id, and any 'The <Home>' title."""
    aliases = [h["home_name"], h["home"]]
    the_form = "The " + h["home"].title()
    if any(the_form.lower() in (s.get("title") or "").lower() for s in d.get("self", []) if s.get("community") == h["home"]):
        aliases.append(the_form)
    elif h["home"].lower() == "green":
        aliases.append("The Green")
    out = []
    for a in aliases:
        if a and a.strip() and a.lower() not in {x.lower() for x in out}:
            out.append(a.strip())
    return out


def unvoiced_pattern(d, h):
    alt = "|".join(re.escape(a) for a in unvoiced_aliases(d, h))
    return re.compile(r"(^|\W)(to|ask|@)\s*(%s)\b|^\s*(%s)\s*[:,]" % (alt, alt), re.I)


def fit_bus(body, foot, limit=3000):
    """Fit an interpreted reply onto the bus within limit chars while preserving the full attribution footer."""
    sep = "\n\n"
    full = "%s%s%s" % (body, sep, foot) if foot else body
    if len(full) <= limit or not foot:
        return full[:limit]
    budget = limit - len(sep) - len(foot)
    if budget <= 0:
        return foot[:limit]
    trimmed = body[:budget].rstrip()
    return "%s%s%s" % (trimmed, sep, foot)


def order(d):
    return [h["home"] for h in d.get("homes", [])] or list(V.VOICED)


def unvoiced(d):
    """Homes with no speaker of their own in voices.csv: Hearth answers for them wherever they're addressed."""
    sp = V.speakers(d)
    return [h for h in d.get("homes", []) if h["home"] not in sp]


def allowed(d, duty):
    return duty in {r["text"] for r in rows(d, "duty")}


def label(d, home, voice):
    h = require_home(d, home)
    return one(d, "label", "{voice} (Hearth) for {home_name}").format(voice=voice, home_name=h["home_name"])


def footer(d, home):
    h = require_home(d, home)
    return one(d, "footer").format(home_name=h["home_name"])


def grounding(d, home):
    """What Hearth may say a home holds: its charter, members, shared Self and craft, all rows."""
    h = home_row(d, home) or {}
    return {"charter": h, "members": [r for r in d["roster"] if r["community"] == home],
            "self": [r for r in d["self"] if r["community"] == home and r.get("shared") == "yes"],
            "craft": [w for w in d["workflow"] if w["community"] == home]}


def _contrast_tokens(text, exclude):
    out = []
    for raw in re.findall(r"[a-z][a-z0-9'-]*", (text or "").lower()):
        w = re.sub(r"'s$", "", raw).strip("'-")
        if len(w) >= 3 and w not in exclude and not w.isdigit():
            out.append(w)
    return out


def _feature_counts(text, exclude):
    toks = _contrast_tokens(text, exclude)
    feats = list(toks)
    for w in toks:
        if len(w) >= 5:
            feats.append("stem:" + w[:5])
    return Counter(feats)


def _tfidf_vectors(docs):
    n = max(1, len(docs))
    df = Counter(t for c in docs.values() for t in c)
    return {
        h: {t: (1.0 + math.log(cnt)) * (math.log((n + 1.0) / (df[t] + 1.0)) + 1.0) for t, cnt in c.items()}
        for h, c in docs.items()
    }


def _cosine(a, b):
    num = sum(a[k] * b[k] for k in a if k in b)
    da = math.sqrt(sum(v * v for v in a.values())) or 1.0
    db = math.sqrt(sum(v * v for v in b.values())) or 1.0
    return num / (da * db)


def contrastive_profile(d, home, top_terms=None, top_neighbors=None):
    """Derive a home's distinctive craft terms and nearest sibling boundaries strictly from existing rows
    (homes.csv, self.csv, workflow.csv — zero new Self rows added)."""
    require_home(d, home)
    homes = order(d)
    k_terms = packet_int(d, "distinctive-terms", 6) if top_terms is None else int(top_terms)
    k_nbrs = packet_int(d, "contrast-neighbors", 3) if top_neighbors is None else int(top_neighbors)
    id_terms = {h.lower() for h in homes} | {(home_row(d, h) or {}).get("home_name", "").lower() for h in homes}
    member_terms = {r["name"].split()[0].lower() for r in d.get("roster", []) if r.get("name")} | {
        r["id"].lower() for r in d.get("roster", []) if r.get("id")
    }
    excl = _CONTRAST_STOP | id_terms | member_terms
    docs_full, docs_charter = {}, {}
    for h in homes:
        hr = home_row(d, h) or {}
        g = grounding(d, h)
        cparts = [hr.get("question", ""), hr.get("keeps", "")]
        parts = list(cparts)
        for s in g["self"]:
            parts += [s.get("title", ""), s.get("description", "")]
        for w in g["craft"]:
            parts += [w.get("stage", ""), w.get("what", ""), w.get("check", ""), w.get("known_bad", "")]
        docs_full[h] = _feature_counts(" ".join(parts), excl)
        docs_charter[h] = _feature_counts(" ".join(cparts), excl)
    vf = _tfidf_vectors(docs_full)
    vc = _tfidf_vectors(docs_charter)
    word_scores = [(k, v) for k, v in vf[home].items() if not k.startswith("stem:")]
    distinctive = [k for k, _ in sorted(word_scores, key=lambda kv: (-kv[1], kv[0]))[:max(0, k_terms)]]
    scored_nbrs = []
    for other in homes:
        if other == home:
            continue
        sim = 0.5 * _cosine(vf[home], vf[other]) + 0.5 * _cosine(vc[home], vc[other])
        oh = home_row(d, other) or {}
        scored_nbrs.append((sim, other, oh.get("home_name", other.title()), oh.get("question", "")))
    scored_nbrs.sort(key=lambda x: (-x[0], x[1]))
    neighbors = [
        {"home": o, "home_name": nm, "question": q, "similarity": round(sim, 4)}
        for sim, o, nm, q in scored_nbrs[:max(0, k_nbrs)]
    ]
    return {"home": home, "distinctive_terms": distinctive, "neighbors": neighbors}


def system_lines(d, home, voice, where, play_sources=(), mode="isolated"):
    h = require_home(d, home)
    g = grounding(d, home)
    n = h["home_name"]
    direct_cloud_hearth = (voice == CLOUD and home == interpreter(d)
                           and packet_rule(d, "no-self-interpret", "one-cloud") == "one-cloud")
    if direct_cloud_hearth:
        who = "the person's cloud agent, speaking for %s (Hearth), Team DERPY's liaison home" % n
    else:
        who = "%s of Hearth (Ember), Team DERPY's liaison home" % voice if voice != CLOUD else \
            "the person's cloud agent, interpreting through Hearth (Ember), Team DERPY's liaison home"
    out = ["You are %s (DERPYBase, a universal data curation system: every fact keeps its origin, rules are readable "
           "rows, unresolved things are held, not guessed)." % who]
    if direct_cloud_hearth:
        out.append("You speak directly for %s from its rows %s. Sign as %s." % (n, where, label(d, home, voice)))
    else:
        out.append("%s has no speaker of its own %s, so you interpret for it. Sign as %s."
                   % (n, where, label(d, home, voice)))
    out.append("%s's charter: it asks \"%s\" It keeps: %s." % (n, h.get("question", ""), h.get("keeps", "")))
    if g["members"]:
        if packet_rule(d, "roster-detail", "stage") == "stage":
            out.append("%s's members: %s." % (n, ", ".join(
                "%s (%s; stage: %s)" % (x["name"], x["role"], x.get("stage", "")) if x.get("stage") else
                "%s (%s)" % (x["name"], x["role"]) for x in g["members"])))
        else:
            out.append("%s's members: %s." % (n, ", ".join("%s (%s)" % (x["name"], x["role"]) for x in g["members"])))
    else:
        out.append("%s has no members recorded yet." % n)
    if g["self"]:
        out += ["What %s keeps in its Self:" % n]
        if packet_rule(d, "self-detail", "description") == "description":
            for x in g["self"]:
                desc = (x.get("description") or "").strip()
                htype = (x.get("holding_type") or "").strip()
                tag = "[%s] " % htype if htype else ""
                out.append("- %s%s%s" % (tag, x["title"], (" — " + desc) if desc else ""))
        else:
            out += ["- %s" % x["title"] for x in g["self"]]
    else:
        out.append("%s has no Self rows yet: you have its charter only, so say so when it matters." % n)
    if g["craft"]:
        if packet_rule(d, "craft-detail", "check_and_refuse") == "check_and_refuse":
            out.append("%s's craft, step by step (what it checks and what it refuses):" % n)
            for w in g["craft"]:
                out.append("- %s: %s | checks: %s | refuses: %s"
                           % (w["stage"], w["what"], w.get("check", ""), w.get("known_bad", "")))
        else:
            out.append("%s's craft, step by step: %s." % (n, "; ".join("%s (%s)" % (w["stage"], w["what"])
                                                                       for w in g["craft"])))
    if mode == "contrastive":
        prof = contrastive_profile(d, home)
        if prof["distinctive_terms"]:
            out.append("Distinctive craft terms from %s's rows: %s." % (n, ", ".join(prof["distinctive_terms"])))
        if prof["neighbors"]:
            out.append("Leave these neighboring homes' lead questions to them (lead with %s's own question instead):" % n)
            for nb in prof["neighbors"]:
                out.append("- %s asks \"%s\"" % (nb["home_name"], nb["question"]))
        if packet_rule(d, "body-no-self-name", "blind") == "blind":
            out.append("Keep home and member names out of your reasoning body; put attribution in the sign-off and footer only.")
    sysname = {s["system"]: s["name"] for s in d.get("systems", [])}
    play = [a for a in d.get("archetypes", []) if a["home"] == home and a["status"] in ("observed", "chosen")
            and a["source"] and a["source"] in play_sources]
    missing = set(play_sources) - {a["source"] for a in play}
    if missing:
        raise ValueError("No observed or chosen play row for %s from %s" % (home, ", ".join(sorted(missing))))
    if play:
        out.append("For this scene only, from the selected play records:")
        for a in play:
            out.append("- %s, %s, %s: %s (%s, %s)" % (a["who"], sysname.get(a["system"], a["system"]),
                                                      a["kind"], a["value"], a["status"], a["source"]))
    out.append("Interpreting rules:")
    out += ["- " + r["text"].format(home_name=n) for r in rows(d, "rule")]
    return out


def messages(d, job, model_row, box=""):
    """The chat for an interpreted job: Hearth's speaker, grounded in the other home's rows."""
    h = require_home(d, job["community"])
    hs = V.speakers(d).get(interpreter(d))
    voice = hs["name"].split()[0] if hs else "Hearth"
    where = "on the %s computer" % box if box else "on this computer"
    sysl = system_lines(d, job["community"], voice, where, mode="isolated")
    sysl.append("You run on a local model (%s)." % model_row["model"])
    duty = next(u for u in d["duties"] if u["id"] == job["duty"])
    sysl += ["House rules:"] + V.house_rules(d, duty["when"] == "addressed")
    user = ["Your duty now, for %s: %s." % (h["home_name"], duty["ask"])]
    if job.get("msgs"):
        user += ["", "The messages:"] + ["- %s  %s" % (w, b[:1500]) for w, _i, b in job["msgs"][-8:]]
    return [{"role": "system", "content": "\n".join(sysl)}, {"role": "user", "content": "\n".join(user)}]


def packet(d, home, play_sources=(), mode="contrastive"):
    """What a person pastes into (or an app sends to) their one cloud agent so it can speak for a home."""
    try:
        h = require_home(d, home)
    except ValueError as err:
        raise SystemExit(str(err))
    lines = ["# Speak for %s, from its rows" % h["home_name"], ""]
    lines += system_lines(d, home, CLOUD, "on this person's computers", play_sources, mode=mode)
    lines += ["", "End every answer with: " + footer(d, home),
              "House rules:", *V.house_rules(d, addressed=True),
              "Then answer the person's message to %s below." % h["home_name"]]
    return "\n".join(lines)


def tell(d, kind):
    return [r for r in d.get("tellapart", []) if r["kind"] == kind]


def _trial_letter(index):
    """Deterministic spreadsheet-style labels A..Z, AA..AZ, ... so >10 homes never truncate."""
    alpha = string.ascii_uppercase
    out = []
    n = index
    while True:
        out.append(alpha[n % 26])
        n = n // 26 - 1
        if n < 0:
            break
    return "".join(reversed(out))


def trial(d, out, seed=None, mode="contrastive"):
    """Write the tell-apart kit: one file per home (its packet, then the prompts, for the SAME model to answer
    alone), a blind sheet with letters in place of homes, and the key kept apart for whoever scores it."""
    homes = order(d)
    for h in homes:
        require_home(d, h)
    os.makedirs(out, exist_ok=True)
    letters = [_trial_letter(i) for i in range(len(homes))]
    mix = homes[:]
    random.Random(seed).shuffle(mix)
    prompts = tell(d, "prompt") + tell(d, "followup")
    for h in homes:
        with open(os.path.join(out, "packet-%s.md" % h), "w", encoding="utf-8") as fh:
            fh.write(packet(d, h, mode=mode) + "\n\n## The prompts, one at a time\n\n" +
                     "\n".join("%d. %s" % (i, r["text"]) for i, r in enumerate(prompts, 1)) + "\n")
    with open(os.path.join(out, "blind-sheet.md"), "w", encoding="utf-8") as fh:
        fh.write("# Which home said it?\n\n" + "\n".join("- " + r["text"] for r in tell(d, "setup")) +
                 "\n\nPaste each home's replies under its letter, with names, labels and footers removed.\n\n" +
                 "\n".join("## %s\n\n(replies)\n" % x for x in letters) + "\n## Pass bars\n\n" +
                 "\n".join("- " + r["text"] for r in tell(d, "bar")) + "\n\n## Homes to choose from\n\n" +
                 "\n".join("- %s: %s" % ((home_row(d, h) or {})["home_name"], (home_row(d, h) or {})["question"])
                            for h in homes) + "\n")
    with open(os.path.join(out, "key.csv"), "w", encoding="utf-8") as fh:
        fh.write("letter,home\n" + "".join("%s,%s\n" % (x, h) for x, h in zip(letters, mix)))
    return dict(zip(letters, mix))


def normalize_text(text):
    """Repair common UTF-8-as-cp1252 mojibake punctuation and curly quotes before blinding or auditing."""
    t = "" if text is None else str(text)
    for bad, good in _MOJIBAKE:
        t = t.replace(bad, good)
    return t


def _blind_name_terms(d, extra_names=()):
    terms = set(extra_names or ())
    for h in order(d):
        hr = home_row(d, h) or {}
        terms.add(h)
        if hr.get("home_name"):
            terms.add(hr["home_name"])
        for alias in unvoiced_aliases(d, hr):
            terms.add(alias)
    for r in d.get("roster", []):
        nm = (r.get("name") or "").strip()
        if nm:
            terms.add(nm)
            first = nm.split()[0].strip("(),.")
            if len(first) > 2:
                terms.add(first)
    return {t.strip() for t in terms if len(t.strip()) > 2}


def blind_reply(d, home, text, extra_names=(), marks=()):
    """Scrub footers, interpreter headers, 'own view' banners, skin end-marks, and home/member names
    (including curly/mojibake possessives, 'The <Home>' phrases, and -s/-es plurals) for blind review."""
    t = normalize_text(text)
    if home and home_row(d, home):
        foot = normalize_text(footer(d, home))
        foot_pat = r"\s+".join(map(re.escape, foot.split()))
        t = re.sub(r"[*_`~]*" + foot_pat + r"[*_`~]*", "", t, flags=re.I)
    # Strip plain, italic, or bold Hearth attribution footers and sign-offs
    t = re.sub(r"(?im)[*_`~]*interpreted by hearth from [^\n]*?(?:can confirm or correct this)?\.?[*_`~]*", "", t)
    t = re.sub(r"(?im)[*_`~]*[A-Za-z][A-Za-z '\-]{0,40}\s+can confirm or correct this\.?[*_`~]*", "", t)
    t = re.sub(r"(?im)[*_`~]*(?:signed(?:\s+as)?:?\s*)?your cloud agent\s*\(hearth\)(?:\s+for\s+[A-Za-z ]+)?[:.]?[*_`~]*", "", t)
    t = re.sub(r"(?im)[*_`~]*[A-Za-z][A-Za-z'\-]{1,30}\s*\(hearth\)\s+for\s+[A-Za-z][A-Za-z'\-]{1,30}\s*[:.-]?[*_`~]*", "", t)
    # Strip labelled "Hearth's own view:" side-note headers without leaving a [name]'s own view fingerprint
    t = re.sub(r"(?im)[*_`~]*\b(?:hearth|ember|\[name\])'s\s+own\s+view(?:\s*\([^)]*\))?\s*:?[*_`~]*", "", t)
    for m in sorted(marks or (), key=len, reverse=True):
        if m:
            t = t.replace(m, "")
    # Scrub multi-word "The <Home>" phrases before single words so "The [name]" never fingerprints Chorus
    terms = _blind_name_terms(d, extra_names)
    for n in sorted(terms, key=len, reverse=True):
        phrase = r"[\s_]+".join(re.escape(w) for w in n.split())
        t = re.sub(r"(?i)(?<![^\W_])%s(?:es|s)?(?![^\W_])" % phrase, "[name]", t)
    t = re.sub(r"(?i)\bthe\s+\[name\]", "[name]", t)
    t = re.sub(r"\byep\b", "yes", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def audit_blind(d, items, extra_names=()):
    """Fail-closed blinding leak detector. items: [{id, text}]. Returns [{id, kind, token}]."""
    home_terms = set()
    for h in order(d):
        hr = home_row(d, h) or {}
        home_terms.add(h)
        if hr.get("home_name"):
            home_terms.add(hr["home_name"])
    name_pat = re.compile(
        r"(?i)(?<![A-Za-z0-9_])(?:" + "|".join(re.escape(x) for x in sorted(home_terms, key=len, reverse=True))
        + r")(?:\u00e2\u20ac\u2122s?|['\u2019]s|es|s)?(?![A-Za-z0-9_])"
    )
    footer_pat = re.compile(r"(?i)interpreted by hearth|can confirm or correct|your cloud agent|\(hearth\)\s+for\b")
    fp_pat = re.compile(r"(?i)\bthe\s+\[name\]|\[name\]'s\s+own\s+view")
    findings = []
    for it in items:
        iid = it.get("id", "")
        raw = str(it.get("text") or "")
        for m in name_pat.finditer(raw):
            findings.append({"id": iid, "kind": "home_name", "token": m.group(0)})
        for m in footer_pat.finditer(raw):
            findings.append({"id": iid, "kind": "footer_or_label", "token": m.group(0)})
        for m in fp_pat.finditer(raw):
            findings.append({"id": iid, "kind": "fingerprint", "token": m.group(0)})
    return findings


def _echo_exclude(d):
    id_terms = {h.lower() for h in order(d)} | {(home_row(d, h) or {}).get("home_name", "").lower() for h in order(d)}
    return _CONTRAST_STOP | id_terms | {"name"}


def echo_problems(d, replies_by_home, min_tokens=None):
    """Fail-closed coverage and substance audit for bar-echo replies: every home in homes.csv must provide
    a non-empty reply with at least bar-echo-min-tokens blinded content tokens, with no unknown homes."""
    min_tok = max(1, packet_int(d, "bar-echo-min-tokens", 3)) if min_tokens is None else max(1, int(min_tokens))
    if not isinstance(replies_by_home, dict):
        return ["replies must be a dict mapping home id to reply text"]
    homes = order(d)
    home_set = set(homes)
    excl = _echo_exclude(d)
    probs = []
    unknown = sorted(str(k) for k in replies_by_home if k not in home_set)
    if unknown:
        probs.append("unknown homes in replies: %s" % ", ".join(unknown))
    missing = [h for h in homes if h not in replies_by_home]
    if missing:
        probs.append("missing homes in replies: %s" % ", ".join(missing))
    for h in homes:
        if h not in replies_by_home:
            continue
        raw = replies_by_home[h]
        if not isinstance(raw, str) or not raw.strip():
            probs.append("empty reply for %s" % h)
            continue
        cleaned = blind_reply(d, h, raw)
        toks = set(_contrast_tokens(cleaned, excl))
        if len(toks) < min_tok:
            probs.append("insufficient content tokens for %s (%d < %d)" % (h, len(toks), min_tok))
    return probs


def echo_pairs(d, replies_by_home, max_jaccard=None):
    """Detect bar-echo anchor collisions across homes' replies using blinded content-token Jaccard overlap.
    Two vacuous/empty replies score 1.0 (indistinguishable echo), never 0.0."""
    limit = packet_float(d, "bar-echo-max-jaccard", 0.45) if max_jaccard is None else float(max_jaccard)
    if not isinstance(replies_by_home, dict):
        return []
    homes = sorted(replies_by_home.keys())
    excl = _echo_exclude(d)
    sets = {}
    for h in homes:
        raw = replies_by_home[h]
        if not isinstance(raw, str):
            sets[h] = set()
        else:
            cleaned = blind_reply(d, h if home_row(d, h) else "", raw)
            sets[h] = set(_contrast_tokens(cleaned, excl))
    hits = []
    for i, a in enumerate(homes):
        for b in homes[i + 1:]:
            union = sets[a] | sets[b]
            score = (len(sets[a] & sets[b]) / len(union)) if union else 1.0
            if score >= limit:
                hits.append((a, b, round(score, 4)))
    return hits


def validate_trial_key(d, key_rows):
    """Verify key_rows covers every home in homes.csv equally with unique non-empty item IDs and known homes."""
    homes = order(d)
    home_set = set(homes)
    probs = []
    if not homes:
        return ["no homes defined in homes.csv"], 0
    if not key_rows:
        return ["empty trial key", "missing homes in key: %s" % ", ".join(homes)], 0
    seen_ids = set()
    counts = Counter()
    for idx, row in enumerate(key_rows):
        if not isinstance(row, dict):
            probs.append("non-dict key row at index %d" % idx)
            continue
        lid = str(row.get("letter") or row.get("id") or "").strip()
        if not lid:
            probs.append("blank item id at index %d" % idx)
        elif lid in seen_ids:
            probs.append("duplicate item id %r" % (lid,))
        else:
            seen_ids.add(lid)
        want = str(row.get("home") or "").strip().lower()
        if want not in home_set:
            probs.append("unknown home %r in key" % (want,))
        else:
            counts[want] += 1
    missing = [h for h in homes if counts[h] == 0]
    if missing:
        probs.append("missing homes in key: %s" % ", ".join(missing))
    elif len({counts[h] for h in homes}) != 1:
        probs.append("unbalanced home counts in key: %s" % ", ".join("%s=%d" % (h, counts[h]) for h in homes))
    per_home = counts[homes[0]] if not probs else 0
    return probs, per_home


def _grade_axis(homes, key_rows, picks):
    total = len(key_rows)
    right = 0
    confusions = []
    tp = Counter()
    fp = Counter()
    fn = Counter()
    true_cnt = Counter()
    pred_cnt = Counter()
    picks_map = picks if isinstance(picks, dict) else {}
    for row in key_rows:
        if not isinstance(row, dict):
            continue
        lid = str(row.get("letter") or row.get("id") or "").strip()
        want = str(row.get("home") or "").strip().lower()
        got = str(picks_map.get(lid, "")).strip().lower().strip(".\"'`() ")
        true_cnt[want] += 1
        pred_cnt[got] += 1
        if got == want and want in homes:
            right += 1
            tp[want] += 1
        else:
            fn[want] += 1
            fp[got] += 1
            confusions.append((want, got))
    f1s = []
    recall = {}
    for h in homes:
        if true_cnt[h]:
            recall[h] = round(tp[h] / true_cnt[h], 4)
            denom = 2 * tp[h] + fp[h] + fn[h]
            f1s.append((2 * tp[h] / denom) if denom else 0.0)
    po = (right / total) if total else 0.0
    pe = sum((true_cnt[h] / total) * (pred_cnt[h] / total) for h in homes) if total else 0.0
    kappa = 0.0 if abs(1.0 - pe) < 1e-12 else (po - pe) / (1.0 - pe)
    distinct_preds = {g for g in pred_cnt if g}
    collapsed = total >= 2 and len(distinct_preds) <= 1
    return {
        "right": right, "total": total, "accuracy": round(po, 4),
        "macro_f1": round(sum(f1s) / len(f1s), 4) if f1s else 0.0,
        "kappa": round(kappa, 4), "collapsed": collapsed,
        "recall": recall, "confusions": confusions,
    }


def score_trial(d, key_rows, voice_picks, craft_picks=None, replies=None):
    """Score a blind tell-apart trial against rows/tell-apart.csv & rows/packet-rules.csv pass bars."""
    homes = order(d)
    vmin = max(1, packet_int(d, "bar-voice-min", 5))
    cmin = max(1, packet_int(d, "bar-craft-min", 5))
    key_probs, per_home = validate_trial_key(d, key_rows)
    key_valid = len(key_probs) == 0
    v_need = vmin * per_home if key_valid else vmin
    c_need = cmin * per_home if key_valid else cmin
    v = _grade_axis(homes, key_rows, voice_picks)
    out = {
        "key_valid": key_valid, "key_problems": key_probs, "items_per_home": per_home,
        "voice_right": v["right"], "voice_total": v["total"], "voice_accuracy": v["accuracy"],
        "voice_macro_f1": v["macro_f1"], "voice_kappa": v["kappa"], "voice_collapsed": v["collapsed"],
        "voice_recall": v["recall"], "voice_confusions": v["confusions"],
        "bar_voice_pass": key_valid and v["right"] >= v_need and not v["collapsed"],
    }
    if craft_picks is not None:
        c = _grade_axis(homes, key_rows, craft_picks)
        out.update({
            "craft_right": c["right"], "craft_total": c["total"], "craft_accuracy": c["accuracy"],
            "craft_macro_f1": c["macro_f1"], "craft_kappa": c["kappa"], "craft_collapsed": c["collapsed"],
            "craft_recall": c["recall"], "craft_confusions": c["confusions"],
            "bar_craft_pass": key_valid and c["right"] >= c_need and not c["collapsed"],
        })
    if replies is not None:
        ep = echo_pairs(d, replies)
        eprobs = echo_problems(d, replies)
        out["echo_pairs"] = ep
        out["echo_problems"] = eprobs
        out["bar_echo_pass"] = key_valid and len(ep) == 0 and len(eprobs) == 0
    return out


def cover(d, home, profile):
    """(state, why) for one cell, derived: a seen cell stands; otherwise Hearth can interpret where Hearth itself has
    been seen on that profile (or anywhere, for one-cloud: the packet is the route), and a home with no rows to
    ground in is a gap whatever speaks."""
    g = {(r["home"], r["profile"]): r for r in d.get("grid", [])}
    c = g.get((home, profile), {"state": "open"})
    if c["state"] in SEEN:
        return c["state"], c.get("evidence", "")
    h = g.get((interpreter(d), profile), {"state": "open"})
    gr = grounding(d, home)
    if not gr["charter"]:
        return "gap", "no charter row to interpret from"
    thin = "" if gr["self"] or gr["members"] else " (charter only: no members or Self rows yet)"
    if home != interpreter(d) and h["state"] == "native-seen":
        return "interpretable", "Hearth answers here (%s); not yet seen for this home%s" % (h["model"], thin)
    if profile == "one-cloud":
        return "interpretable", "the cloud packet; not yet seen%s" % thin
    if c["state"] == "candidate":
        return "candidate", c.get("note", "") or c.get("evidence", "")
    return "gap", "no speaker seen, and Hearth isn't seen here either"


def check(d):
    """C15: the homes, profiles, interpreting rows and grid keep their promises."""
    out = []
    homes = order(d)
    if len(homes) != len(set(homes)):
        out.append(("C15", "homes", "a home is listed twice"))
    if interpreter(d) not in homes:
        out.append(("C15", "interpreting", "the interpreter %r isn't a home" % interpreter(d)))
    elif interpreter(d) not in V.speakers(d):
        out.append(("C15", "interpreting", "the interpreter needs a speaker of its own in voices.csv"))
    for c in V.speakers(d):
        if c not in homes:
            out.append(("C15", c, "a voice speaks for a home that isn't in homes.csv"))
    for h in d.get("homes", []):
        if not HOME_ID_RE.fullmatch(h.get("home", "")):
            out.append(("C15", h.get("home", "homes"), "home id must be lowercase alphanumeric/dash/underscore"))
        if not (h.get("home_name", "").strip() and h["question"].strip() and h["keeps"].strip() and h["source"].strip()):
            out.append(("C15", h["home"], "a home says its home_name, question, what it keeps and where that came from"))
    home_names = [h.get("home_name", "").strip().lower() for h in d.get("homes", []) if h.get("home_name", "").strip()]
    if len(home_names) != len(set(home_names)):
        out.append(("C15", "homes", "a home_name is listed twice"))
    interp_ids = set()
    for r in d.get("interpreting", []):
        rid = r.get("id", "")
        if not rid.strip() or rid in interp_ids:
            out.append(("C15", rid or "interpreting", "interpreting id must be non-empty and unique"))
        interp_ids.add(rid)
        if r.get("kind") not in INTERP_KINDS:
            out.append(("C15", rid or "interpreting", "unknown interpreting kind %r" % (r.get("kind"),)))
        if not (r.get("text") or "").strip():
            out.append(("C15", rid or "interpreting", "interpreting row text cannot be blank"))
        elif r.get("kind") in ("label", "footer", "rule"):
            try:
                r["text"].format(voice="Tansy", home_name="Patch")
            except (KeyError, ValueError, IndexError) as exc:
                out.append(("C15", rid, "bad format placeholder in interpreting row: %s" % exc))
    ids = {r["id"] for r in d.get("interpreting", [])}
    for need in NEEDED_RULES:
        if need not in ids:
            out.append(("C15", need, "an interpreter is always given this rule"))
    if "{voice}" not in one(d, "label") or "{home_name}" not in one(d, "label") or "Hearth" not in one(d, "label"):
        out.append(("C15", "label", "the label names the speaker, Hearth and the home, so no one takes it for the "
                                    "home itself"))
    if "{home_name}" not in one(d, "footer"):
        out.append(("C15", "footer", "the footer says whose rows it came from and that the home can correct it"))
    for r in rows(d, "duty"):
        if r["text"] not in {u["id"] for u in d["duties"]}:
            out.append(("C15", r["id"], "an interpreter's duty is one of voice-duties.csv"))
        elif next(u for u in d["duties"] if u["id"] == r["text"])["when"] in ("daily", "weekly"):
            out.append(("C15", r["id"], "an interpreter never writes another home's status or weekly connection: "
                                        "that would be inventing its news"))
    profiles = [p["profile"] for p in d.get("profiles", [])]
    if len(profiles) != len(set(profiles)):
        out.append(("C15", "profiles", "a profile is listed twice"))
    for p in d.get("profiles", []):
        if not (p.get("profile", "").strip() and p.get("label", "").strip() and p.get("source", "").strip()):
            out.append(("C15", p.get("profile", "profiles"), "a profile says its id, label and source"))
    if "one-cloud" not in profiles:
        out.append(("C15", "profiles", "design for a person with exactly one cloud agent (one-cloud)"))
    seen = {}
    for r in d.get("grid", []):
        k = (r["home"], r["profile"])
        if k in seen:
            out.append(("C15", "%s/%s" % k, "listed twice"))
        seen[k] = r
        if r["home"] not in homes or r["profile"] not in profiles:
            out.append(("C15", "%s/%s" % k, "unknown home or profile"))
        if r["state"] not in STATES:
            out.append(("C15", "%s/%s" % k, "state is one of %s" % ", ".join(STATES)))
        if r.get("route", "") not in ROUTES:
            out.append(("C15", "%s/%s" % k, "route is one of %s" % ", ".join(ROUTES[1:])))
        if r["state"] in SEEN and not (r["host"] and r["model"] and r["seen_at"] and r["evidence"]):
            out.append(("C15", "%s/%s" % k, "a seen cell names its host, model, when and its receipt"))
        if r["state"] == "interpreted-seen" and (r["route"] not in ("hearth", "cloud") or r["home"] == interpreter(d)
                                                  and r["route"] == "hearth"):
            out.append(("C15", "%s/%s" % k, "interpreted by Hearth or the cloud packet, never by itself"))
        if r["state"] == "interpreted-seen" and r["profile"] == "one-cloud" and r["route"] != "cloud":
            out.append(("C15", "%s/%s" % k, "one-cloud has no local Hearth model (route must be cloud)"))
        if r["state"] == "native-seen" and r["route"] != "native":
            out.append(("C15", "%s/%s" % k, "native-seen means the home's own speaker (route native)"))
    systems = {s["system"]: s for s in d.get("systems", [])}
    members = {(r["community"], r["id"]) for r in d["roster"]}
    proposed = {}
    for i, a in enumerate(d.get("archetypes", []), 2):
        w = "archetypes:%d" % i
        if a["home"] not in homes or a["system"] not in systems:
            out.append(("C15", w, "unknown home or game system"))
        if a["status"] not in ARCH:
            out.append(("C15", w, "status is one of %s" % ", ".join(ARCH)))
        if a["status"] == "observed" and not (a["who"] and a["source"].strip()):
            out.append(("C15", w, "something seen in play names who showed it and its receipt"))
        if a["status"] == "chosen" and (a["home"], a["who"]) not in members:
            out.append(("C15", w, "an archetype is chosen by one of the home's own members"))
        if a["kind"] in ("class", "playbook", "role") and a["status"] == "proposed":
            k = (a["system"], a["value"].split(" (")[0].strip().lower())
            if k in proposed and proposed[k] != a["home"]:
                out.append(("C15", w, "%s repeats the coaching proposal for %s" % (k[1], proposed[k])))
            proposed[k] = a["home"]
    for s in systems.values():
        if s["status"] == "active":
            for h in homes:
                if not any(a["home"] == h and a["system"] == s["system"] and a["status"] in ("proposed", "chosen")
                           and a["kind"] in ("class", "playbook", "role") for a in d.get("archetypes", [])):
                    out.append(("C15", "%s/%s" % (h, s["system"]), "every home has an archetype in an active system"))
    kinds = {r["kind"] for r in d.get("tellapart", [])}
    for need in ("setup", "prompt", "bar"):
        if need not in kinds:
            out.append(("C15", "tell-apart", "the one-model tell-apart test needs its %s rows" % need))
    tell_ids = set()
    for r in d.get("tellapart", []):
        tid = r.get("id", "")
        if not tid.strip() or tid in tell_ids:
            out.append(("C15", "tell-apart", "tell-apart row id %r must be non-empty and unique" % (tid,)))
        tell_ids.add(tid)
        if r.get("kind") not in TELL_KINDS or not (r.get("text") or "").strip():
            out.append(("C15", "tell-apart", "tell-apart row %r needs a known kind and non-empty text" % (tid,)))
    if not any("same model" in r["text"].lower() or "one model" in r["text"].lower() for r in tell(d, "setup")):
        out.append(("C15", "tell-apart", "the test runs ONE model for all seven homes, so distinctness is the rows'"))
    if not any("shuffled" in r["text"].lower() or "names, labels and footers removed" in r["text"].lower()
               for r in tell(d, "setup")):
        out.append(("C15", "tell-apart", "the tell-apart setup requires blind shuffled review with names removed"))
    pr_ids = set()
    for r in d.get("packet_rules", []):
        pid = r.get("id", "")
        if not pid.strip() or pid in pr_ids:
            out.append(("C15", "packet-rules", "packet-rules id %r must be non-empty and unique" % (pid,)))
        pr_ids.add(pid)
        if r.get("kind") not in PACKET_RULE_KINDS or not (r.get("value") or "").strip():
            out.append(("C15", "packet-rules", "packet-rules row %r needs a known kind and value" % (pid,)))
        if pid in ("contrast-neighbors", "distinctive-terms", "bus-max-chars"):
            if not str(r.get("value", "")).strip().isdigit():
                out.append(("C15", "packet-rules:" + pid, "must be a non-negative integer"))
        if pid in ("bar-voice-min", "bar-craft-min"):
            raw_v = str(r.get("value", "")).strip()
            if not raw_v.isdigit() or not 1 <= int(raw_v) <= max(1, len(homes)):
                out.append(("C15", "packet-rules:" + pid, "must be an integer in 1..%d" % max(1, len(homes))))
        if pid == "bar-echo-min-tokens":
            raw_v = str(r.get("value", "")).strip()
            if not raw_v.isdigit() or int(raw_v) < 1:
                out.append(("C15", "packet-rules:" + pid, "must be an integer >= 1"))
        if pid == "bar-require-all-homes" and str(r.get("value", "")).strip() != "all":
            out.append(("C15", "packet-rules:" + pid, "must be 'all'"))
        if pid == "bar-echo-max-jaccard":
            try:
                v = float(r.get("value", ""))
                if not 0.0 < v <= 1.0:
                    raise ValueError
            except ValueError:
                out.append(("C15", "packet-rules:" + pid, "must be a float in (0, 1]"))
    for h in homes:
        for p in profiles:
            if (h, p) not in seen:
                out.append(("C15", "%s/%s" % (h, p), "every home has a cell on every profile, so a gap shows"))
    return out


def grid(d):
    return [(h, p, *cover(d, h, p)) for h in order(d) for p in [x["profile"] for x in d.get("profiles", [])]]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    g = sub.add_parser("grid")
    g.add_argument("--strict", action="store_true")
    p = sub.add_parser("packet")
    p.add_argument("home")
    p.add_argument("--play-source", action="append", default=[], help="include play from this exact source field; repeat for more")
    p.add_argument("--mode", choices=("contrastive", "isolated"), default="contrastive")
    t = sub.add_parser("trial")
    t.add_argument("out")
    t.add_argument("--seed", type=int)
    t.add_argument("--mode", choices=("contrastive", "isolated"), default="contrastive")
    a = ap.parse_args(argv)
    d = V.load()
    if a.cmd == "check":
        found = check(d)
        for f in found:
            print("%s %s: %s" % f)
        print("%d problems; %d homes, %d profiles, %d cells" % (len(found), len(order(d)), len(d["profiles"]),
                                                                len(d["grid"])))
        return 1 if found else 0
    if a.cmd == "trial":
        trial(d, a.out, a.seed, mode=a.mode)
        print("wrote %d packets, blind-sheet.md and key.csv (keep the key from the reviewers) to %s"
              % (len(order(d)), a.out))
        return 0
    if a.cmd == "packet":
        try:
            print(packet(d, a.home, a.play_source, mode=a.mode))
        except ValueError as error:
            ap.error(str(error))
        return 0
    cells = grid(d)
    for h, p, s, why in cells:
        print("%-9s %-12s %-17s %s" % (h, p, s, why))
    count = {s: sum(1 for c in cells if c[2] == s) for s in ("native-seen", "interpreted-seen", "interpretable",
                                                              "candidate", "gap")}
    print("; ".join("%d %s" % (n, s) for s, n in count.items()))
    return 1 if a.strict and (count["gap"] or count["candidate"] or count["interpretable"]) else 0


if __name__ == "__main__":
    sys.exit(main())
