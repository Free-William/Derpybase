"""Savant as the context loader (fork, Will 2026-12-29): read a task, propose what to load as rows, let a plain loader
apply them, and score the guess against what the work turned out to need.

Two shelves, one model shape:
  repo     the repository's packs (a module, a tool, kernel, docs...). Truth comes from git: the packs each merged
           change touched, so nobody wrote the answers. Trained on older changes, tested on the newest.
  dialect  Derpish Dialect packs. Truth is trials/dialect/asks.csv, written and sealed before any run.

The model is rows: assoc.csv (word, item, score) and weights.csv (feature, weight). A manifest is rows too: task,
item, action, why, confidence, status. Savant only proposes; load.py applies what a rule or a person approved and
holds installs for the gate.

    python context.py build      rebuild rows/cases.csv and rows/items-*.csv from git and the tree
    python context.py train      learn assoc.csv + weights.csv from the training slice
    python context.py score      every arm on the test slice -> out/results.csv
    python context.py dialect [asks.csv]   a sealed Dialect trial -> out/dialect[-family].csv
    python context.py propose "task text" [--shelf repo|dialect]   a manifest, as CSV on stdout
    python context.py detect "ask" [--role pm]   the packs whose own detectors fire
    python context.py detect asks.csv   every arm on a sealed ask file -> out/detect[-family].csv
    python context.py detect floor   the no-pack floor and new cue rows, on and off -> out/detect-floor.csv
    python context.py cards     one line per pack for small models -> out/pack-cards.csv
    python context.py slots [package]   fill the shared reference slots; gaps carry a search -> out/slots.csv
    python context.py load manifest.csv   what the plain loader reads, and the installs it holds
"""
import collections
import csv
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ROWS = os.path.join(HERE, "rows")
OUT = os.path.join(HERE, "out")


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows, fields):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def setting(key):
    return {r["key"]: r["value"] for r in read(os.path.join(ROWS, "settings.csv"))}[key]


# ------------------------------------------------------------------------------------------------ words

STOP = {r["word"] for r in read(os.path.join(ROWS, "stopwords.csv"))}
STEMS = [(r["suffix"], r["replace"], int(r["min_stem"])) for r in read(os.path.join(ROWS, "stems.csv"))]


def stem(w):
    for suf, rep, mn in STEMS:
        if w.endswith(suf) and len(w) - len(suf) >= mn:
            return w[: len(w) - len(suf)] + rep
    return w


def tokens(text):
    text = re.sub(r"\(#\d+\)", " ", text)
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    out = []
    for w in re.findall(r"[a-z][a-z0-9]+", text.lower().replace("_", " ").replace("-", " ")):
        if w not in STOP and len(w) > 1:
            out.append(stem(w))
    return out


# ------------------------------------------------------------------------------------------------ build the shelves

def pack_of(path):
    """Which pack a file belongs to (rows/packing.csv says how deep each top folder splits)."""
    deep = {r["top"]: int(r["depth"]) for r in read(os.path.join(ROWS, "packing.csv"))}
    parts = path.split("/")
    if len(parts) == 1:
        return "root"
    d = deep.get(parts[0], 1)
    return "/".join(parts[:d]) if len(parts) > d else parts[0]


def describe(pack):
    """A pack's card text: its module.csv title and for-line, else its README's first heading and paragraph."""
    d = os.path.join(REPO, pack)
    bits = [pack.replace("/", " ")]
    mc = os.path.join(d, "module.csv")
    if os.path.exists(mc):
        kv = {}
        with open(mc, newline="", encoding="utf-8") as f:
            for row in csv.reader(f):
                if len(row) >= 2:
                    kv[row[0]] = row[1]
        bits += [kv.get("title", ""), kv.get("for", "")]
    rd = os.path.join(d, "README.md")
    if os.path.exists(rd):
        text = open(rd, encoding="utf-8", errors="replace").read()
        bits.append(" ".join(text.split("\n\n")[:2])[:600])
    return " ".join(b for b in bits if b)


def card_files(pack):
    """What loading a pack means: its card (module.csv + README.md), or a listing when it has neither."""
    d = os.path.join(REPO, pack)
    files = [os.path.join(pack, f) for f in ("module.csv", "README.md") if os.path.exists(os.path.join(d, f))]
    return files


def card_tokens(pack):
    files = card_files(pack)
    if files:
        return sum(os.path.getsize(os.path.join(REPO, f)) for f in files) // 4
    d = os.path.join(REPO, pack)
    return max(50, len(os.listdir(d)) * 8) if os.path.isdir(d) else 50


def needs(pack):
    """Outside packages a pack needs. Its own module.csv `needs` row wins (the pack declares it); only a pack that
    declares nothing gets a scan of its Python imports, which overreaches (optional kits count too)."""
    d = os.path.join(REPO, pack)
    mc = os.path.join(d, "module.csv")
    if os.path.exists(mc):
        with open(mc, newline="", encoding="utf-8") as f:
            for row in csv.reader(f):
                if len(row) >= 2 and row[0] == "needs":
                    return sorted(row[1].replace(",", " ").split())
    if not os.path.isdir(d):
        return []
    local = set()
    for root, _ds, fs in os.walk(REPO):
        if "/.git" in root:
            continue
        local |= {f[:-3] for f in fs if f.endswith(".py")}
        local |= set(_ds)
    out = set()
    for root, _ds, fs in os.walk(d):
        for f in fs:
            if f.endswith(".py"):
                for m in re.findall(r"^\s*(?:import\s+([A-Za-z_]\w*)|from\s+([A-Za-z_]\w*)[\w.]*\s+import\s)", open(os.path.join(root, f), encoding="utf-8",
                                                                                     errors="replace").read(), re.M):
                    m = m[0] or m[1]
                    if m not in sys.stdlib_module_names and m not in local:
                        out.add(m)
    return sorted(out)


def build():
    log = subprocess.run(["git", "-C", REPO, "log", "--first-parent", "--format=@@%h|%ad|%s", "--date=iso-strict",
                          "--name-only", "master"], capture_output=True, text=True, check=True).stdout
    tracked = subprocess.run(["git", "-C", REPO, "ls-files"], capture_output=True, text=True, check=True).stdout.split()
    now = sorted({pack_of(p) for p in tracked})
    spine = {r["item"] for r in read(os.path.join(ROWS, "spine.csv"))}
    cases, cur = [], None
    for line in log.splitlines():
        if line.startswith("@@"):
            h, at, subj = line[2:].split("|", 2)
            cur = {"id": h, "at": at, "task": subj, "files": []}
            cases.append(cur)
        elif line.strip():
            cur["files"].append(line.strip())
    rows = []
    for c in reversed(cases):
        need = sorted({pack_of(f) for f in c["files"]} & set(now) - spine)
        if need:
            rows.append({"id": c["id"], "at": c["at"], "task": c["task"], "needs": " ".join(need)})
    write(os.path.join(ROWS, "cases.csv"), rows, ["id", "at", "task", "needs"])
    items = [{"item": p, "text": describe(p), "tokens": card_tokens(p), "needs": " ".join(needs(p))}
             for p in now if p not in spine]
    write(os.path.join(ROWS, "items-repo.csv"), items, ["item", "text", "tokens", "needs"])
    print("cases %d, repo items %d" % (len(rows), len(items)))
    dialect_items()


def dialect_items():
    base = os.path.join(REPO, "modules", "derpish", "packs")
    items = []
    for name in sorted(os.listdir(base)):
        d = os.path.join(base, name)
        if not os.path.isdir(d) or name.startswith("_"):
            continue
        bits, size = [name.replace("-", " ")], 0
        for f, cols in (("pack.csv", ("value",)), ("scopes.csv", ("scope", "says")), ("terms.csv", ("term", "means")),
                        ("programs.csv", ("program", "says", "about")), ("lexicon.csv", ("word",)),
                        ("context.csv", ("key",))):
            p = os.path.join(d, f)
            if os.path.exists(p):
                size += os.path.getsize(p)
                for r in read(p):
                    bits += [r.get(c) or "" for c in cols]
        items.append({"item": name, "text": " ".join(bits), "tokens": size // 4, "needs": ""})
    write(os.path.join(ROWS, "items-dialect.csv"), items, ["item", "text", "tokens", "needs"])


# ------------------------------------------------------------------------------------------------ the model

FEATURES = ["name", "card", "assoc", "prior", "recent"]


def split():
    cases = read(os.path.join(ROWS, "cases.csv"))
    n_test, n_val = int(setting("test_cases")), int(setting("val_cases"))
    return cases[: -n_test - n_val], cases[-n_test - n_val: -n_test], cases[-n_test:], cases


class Shelf:
    def __init__(self, kind, assoc=None, prior=None):
        self.items = read(os.path.join(ROWS, "items-%s.csv" % kind))
        self.names = [r["item"] for r in self.items]
        self.text = {r["item"]: collections.Counter(tokens(r["text"])) for r in self.items}
        self.name_toks = {r["item"]: set(tokens(r["item"].split("/")[-1])) for r in self.items}
        df = collections.Counter(t for c in self.text.values() for t in c)
        n = len(self.items)
        self.idf = {t: math.log((n + 1) / (k + 0.5)) for t, k in df.items()}
        self.tok = {r["item"]: int(r["tokens"]) for r in self.items}
        self.assoc = assoc or {}
        self.prior = prior or {}

    def features(self, toks, item, recent=()):
        ts = set(toks)
        nt = self.name_toks[item]
        name = len(ts & nt) / len(nt) if nt else 0.0
        card = sum(self.idf.get(t, 0) for t in ts if t in self.text[item])
        card = card / (1 + sum(self.idf.get(t, 0) for t in ts))
        assoc = sum(self.assoc.get((t, item), 0.0) for t in ts) / (1 + len(ts)) ** 0.5
        return {"name": name, "card": card, "assoc": assoc, "prior": self.prior.get(item, 0.0),
                "recent": 1.0 if item in recent else 0.0}


def learn_assoc(cases, shelf):
    """Smoothed positive PMI between a task word and a pack it needed, from the training slice only."""
    nt, ni, nti = collections.Counter(), collections.Counter(), collections.Counter()
    for c in cases:
        ts, need = set(tokens(c["task"])), c["needs"].split()
        for t in ts:
            nt[t] += 1
        for i in need:
            ni[i] += 1
            for t in ts:
                nti[(t, i)] += 1
    N, out = len(cases), {}
    for (t, i), k in nti.items():
        if k < 2:
            continue
        pmi = math.log((k * N) / (nt[t] * ni[i]))
        if pmi > 0:
            out[(t, i)] = round(pmi * min(1.0, k / 4), 4)
    prior = {i: round(math.log(1 + k) / math.log(1 + max(ni.values())), 4) for i, k in ni.items()}
    return out, prior


def recent_of(history, at_index, k):
    seen = set()
    for c in history[max(0, at_index - k): at_index]:
        seen |= set(c["needs"].split())
    return seen


def sigmoid(z):
    return 1 / (1 + math.exp(-max(-30, min(30, z))))


def fit(X, y, epochs=400, lr=0.1, l2=1e-3):
    w = [0.0] * (len(FEATURES) + 1)
    pos = sum(y) or 1
    wt = (len(y) - pos) / pos  # balance the rare positives
    for _ in range(epochs):
        g = [0.0] * len(w)
        for x, t in zip(X, y):
            p = sigmoid(w[0] + sum(a * b for a, b in zip(w[1:], x)))
            e = (p - t) * (wt if t else 1.0)
            g[0] += e
            for j, v in enumerate(x):
                g[j + 1] += e * v
        w = [wi - lr * (gi / len(y) + l2 * wi) for wi, gi in zip(w, g)]
    return w


def train():
    tr, _va, _te, allc = split()
    shelf = Shelf("repo")
    assoc, prior = learn_assoc(tr, shelf)
    shelf.assoc, shelf.prior = assoc, prior
    k = int(setting("recent_window"))
    X, y = [], []
    idx = {c["id"]: n for n, c in enumerate(allc)}
    for c in tr:
        toks, need = tokens(c["task"]), set(c["needs"].split())
        rec = recent_of(allc, idx[c["id"]], k)
        for it in shelf.names:
            f = shelf.features(toks, it, rec)
            X.append([f[n] for n in FEATURES])
            y.append(1 if it in need else 0)
    w = fit(X, y)
    write(os.path.join(HERE, "assoc.csv"), [{"word": t, "item": i, "score": s} for (t, i), s in sorted(assoc.items())],
          ["word", "item", "score"])
    write(os.path.join(HERE, "prior.csv"), [{"item": i, "score": s} for i, s in sorted(prior.items())], ["item", "score"])
    co = learn_co(tr)
    write(os.path.join(HERE, "co.csv"), [{"item": a, "with": b, "share": v} for (a, b), v in sorted(co.items())],
          ["item", "with", "share"])
    write(os.path.join(HERE, "weights.csv"), [{"feature": n, "weight": "%.4f" % v} for n, v in zip(["bias"] + FEATURES, w)],
          ["feature", "weight"])
    print("trained on %d changes, %d assoc rows" % (len(tr), len(assoc)))


def learn_co(cases):
    """How often a pack was needed alongside another, from the training slice: share of a's changes that also needed b."""
    n, both = collections.Counter(), collections.Counter()
    for c in cases:
        need = c["needs"].split()
        for a in need:
            n[a] += 1
            for b in need:
                if a != b:
                    both[(a, b)] += 1
    return {(a, b): round(k / n[a], 3) for (a, b), k in both.items() if k >= 2 and k / n[a] >= 0.25}


def revise(manifest, seen, co, floor):
    """After the first look: the work has opened `seen`. Keep the manifest, add what usually comes with what was seen,
    and mark rows the look did not back as premature (they stay, flagged, so a wrong first guess is visible)."""
    out = set(manifest) | {seen} | {b for (a, b), v in co.items() if a == seen and v >= floor}
    premature = {m for m in manifest if m != seen and co.get((seen, m), 0) == 0}
    return out, premature


def first_look(c):
    """The pack the work opens first, standing in for an agent's first real step: one needed pack, picked by a hash of
    the change id so the choice is fixed and has nothing to do with the guess."""
    need = sorted(c["needs"].split())
    return need[int(c["id"], 16) % len(need)]


def check_and_revise(manifest_rows, need, co, floor, looks):
    """The honest version of the first look: the work opens Savant's own picks, most confident first, up to `looks`
    of them, and each open says only whether that pack turned out to be needed (an agent reading it and finding it
    relevant or not). A needed pick pulls in what usually comes with it; an unneeded one is dropped as premature.
    Nothing outside Savant's own picks is ever handed over."""
    order = [r["item"] for r in sorted(manifest_rows, key=lambda r: -float(r["confidence"]))]
    keep, dropped = set(order), set()
    for it in order[:looks]:
        if it in need:
            keep |= {b for (a, b), v in co.items() if a == it and v >= floor}
        else:
            keep.discard(it)
            dropped.add(it)
    return keep, dropped


def load_model(kind="repo"):
    assoc = {(r["word"], r["item"]): float(r["score"]) for r in read(os.path.join(HERE, "assoc.csv"))}
    prior = {r["item"]: float(r["score"]) for r in read(os.path.join(HERE, "prior.csv"))}
    w = {r["feature"]: float(r["weight"]) for r in read(os.path.join(HERE, "weights.csv"))}
    if kind != "repo":
        assoc, prior = {}, {}
    return Shelf(kind, assoc, prior), w


def propose(task, shelf, w, recent=(), floor=None, cap=None):
    """The manifest: one row per pack worth loading, with why and how sure. Never more than `cap` rows."""
    floor = float(setting("floor")) if floor is None else floor
    cap = int(setting("cap")) if cap is None else cap
    toks = tokens(task)
    scored = []
    for it in shelf.names:
        f = shelf.features(toks, it, recent)
        z = w["bias"] + sum(w[n] * f[n] for n in FEATURES)
        contrib = sorted(((w[n] * f[n], n) for n in FEATURES if w[n] * f[n] > 0.05), reverse=True)
        words = [t for t in set(toks) if t in shelf.text[it] or (t, it) in shelf.assoc][:4]
        why = "; ".join(n for _v, n in contrib[:3]) + (" (words: %s)" % " ".join(sorted(words)) if words else "")
        scored.append((sigmoid(z), it, why))
    scored.sort(reverse=True)
    out = []
    for p, it, why in scored[:cap]:
        if p >= floor:
            out.append({"task": task, "item": it, "action": "read", "why": why, "confidence": "%.2f" % p,
                        "tokens": shelf.tok[it], "origin": "savant", "status": "proposed"})
    return out


# ------------------------------------------------------------------------------------------------ arms + scoring

def arm_savant(shelf, w, **kw):
    return lambda c, rec: {r["item"] for r in propose(c["task"], shelf, w, rec, **kw)}


def arm_names(shelf):
    """Plain rule: load a pack when a word of its name is in the task."""
    return lambda c, rec: {it for it in shelf.names if shelf.name_toks[it] & set(tokens(c["task"]))}


def arm_recent(_shelf):
    """Plain rule: load whatever the last few changes needed."""
    return lambda c, rec: set(rec)


def arm_all(shelf):
    return lambda c, rec: set(shelf.names)


def evaluate(cases, allc, arm, shelf):
    k = int(setting("recent_window"))
    idx = {c["id"]: n for n, c in enumerate(allc)}
    every = sum(shelf.tok.values())
    tp = fp = fn = full = 0
    toks = []
    for c in cases:
        need = set(c["needs"].split())
        got = arm(c, recent_of(allc, idx[c["id"]], k))
        read_too = set()
        if isinstance(got, tuple):  # (kept, opened and dropped): a dropped pack was still read, so it still costs
            got, read_too = got
        tp += len(need & got)
        fp += len(got - need)
        fn += len(need - got)
        full += need <= got
        toks.append(sum(shelf.tok.get(i, 0) for i in got | read_too))
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"precision": "%.2f" % p, "recall": "%.2f" % r, "f1": "%.2f" % (2 * p * r / (p + r) if p + r else 0),
            "all_needed": "%.2f" % (full / len(cases)), "avg_tokens": int(sum(toks) / len(toks)),
            "share_of_everything": "%.3f" % (sum(toks) / len(toks) / every)}


def score():
    _tr, va, te, allc = split()
    shelf, w = load_model("repo")
    arms = [("savant", arm_savant(shelf, w)), ("names rule", arm_names(shelf)), ("recent rule", arm_recent(shelf)),
            ("names + recent", lambda c, rec: arm_names(shelf)(c, rec) | rec), ("load everything", arm_all(shelf))]
    co = {(r["item"], r["with"]): float(r["share"]) for r in read(os.path.join(HERE, "co.csv"))}
    cf = float(setting("co_floor"))
    sav = arm_savant(shelf, w)
    looks = int(setting("looks"))
    wide = dict(floor=float(setting("look_floor")), cap=int(setting("look_cap")))
    arms.append(("savant, opens its own picks and revises",
                 lambda c, rec: check_and_revise(propose(c["task"], shelf, w, rec, **wide), set(c["needs"].split()),
                                                 co, cf, looks)))
    # Codex (BEAST) review of PR 140: widening the first picks alone reaches the same full coverage, so the revise
    # step has to beat this arm, not the narrow one.
    arms.append(("savant, widened picks, no revise",
                 lambda c, rec: {r["item"] for r in propose(c["task"], shelf, w, rec, **wide)}))
    arms.append(("ORACLE savant, revised after a free first look", lambda c, rec: revise(sav(c, rec), first_look(c), co, cf)[0]))
    arms.append(("ORACLE first look alone + co", lambda c, rec: revise(set(), first_look(c), co, cf)[0]))
    arms.append(("ORACLE savant, revised, premature dropped",
                 lambda c, rec: (lambda r: r[0] - r[1])(revise(sav(c, rec), first_look(c), co, cf))))
    rows = []
    for slice_name, cases in (("validation", va), ("test", te)):
        for name, arm in arms:
            rows.append(dict(evaluate(cases, allc, arm, shelf), slice=slice_name, arm=name, cases=len(cases)))
    fields = ["slice", "arm", "cases", "precision", "recall", "f1", "all_needed", "avg_tokens", "share_of_everything"]
    write(os.path.join(OUT, "results.csv"), rows, fields)
    for r in rows:
        print(",".join(str(r[f]) for f in fields))


def dialect(asks_path=None):
    sys.path.insert(0, os.path.join(REPO, "modules", "derpish"))
    import derpish as lang  # noqa: E402
    shelf, w = load_model("dialect")
    asks_path = asks_path or os.path.join(HERE, "trials", "dialect", "asks.csv")
    asks = read(asks_path)
    T = lang.Language()
    rows = []
    for a in asks:
        truth = set() if a["needs"] == "none" else set(a["needs"].replace(",", " ").split())
        _L, added, _ux = lang.pull_in(T, a["ask"])
        words = set(added)
        # savant: the card feature alone transfers to a shelf it never trained on; top pack if it clears the margin
        toks = tokens(a["ask"])
        sc = sorted(((shelf.features(toks, it)["card"], it) for it in shelf.names), reverse=True)
        top, second = sc[0], sc[1]
        sav = {top[1]} if top[0] >= float(setting("dialect_floor")) and top[0] > second[0] else set()
        rows.append({"id": a["id"], "ask": a["ask"], "needs": a["needs"], "word_lookup": " ".join(sorted(words)) or "none",
                     "savant": " ".join(sorted(sav)) or "none", "savant_score": "%.2f" % top[0], "runner_up": second[1],
                     "both": " ".join(sorted(words | sav)) or "none"})
    name = os.path.splitext(os.path.basename(asks_path))[0].replace("asks", "dialect", 1)
    write(os.path.join(OUT, name + ".csv"), rows, list(rows[0]))
    for arm in ("word_lookup", "savant", "both"):
        right = sum((set() if r[arm] == "none" else set(r[arm].split())) == (set() if r["needs"] == "none" else
                                                                              set(r["needs"].split())) for r in rows)
        print("%s: %d of %d exactly right" % (arm, right, len(rows)))


def load(manifest, approve_reads=True):
    """The plain loader: no guessing here. Each manifest row becomes files to read (the pack's card) and, for a
    Python package the pack imports that this machine lacks, an install row that is held for a person or the gate.
    Reads are approved by the rule in rows/load-rules.csv; nothing is installed from here."""
    import importlib.util
    rules = {r["action"]: r for r in read(os.path.join(ROWS, "load-rules.csv"))}
    items = {r["item"]: r for r in read(os.path.join(ROWS, "items-repo.csv"))}
    out = []
    for m in manifest:
        it = items.get(m["item"], {})
        status = rules["read"]["status"] if approve_reads else "proposed"
        for f in card_files(m["item"]) or [m["item"] + "/"]:
            out.append({"item": m["item"], "action": "read", "what": f, "status": status, "why": m["why"]})
        for pkg in (it.get("needs") or "").split():
            have = importlib.util.find_spec(pkg) is not None
            r = rules["install"]
            out.append({"item": m["item"], "action": "install", "what": pkg,
                        "status": "present" if have else r["status"], "why": "present already" if have else r["why"]})
    return out


PACKS = os.path.join(REPO, "modules", "derpish", "packs")
CONTEXTS = os.path.join(REPO, "modules", "contexts", "packages")


def package(name):
    with open(os.path.join(CONTEXTS, name, "package.csv"), newline="", encoding="utf-8") as f:
        return {r["key"]: r["value"] for r in csv.DictReader(f)}


def detectors():
    """{package: rows of its detect.csv}: the only thing the router reads. Each context package (modules/contexts)
    carries its own cues, its "not this, try that" cues and the roles it serves, so the core holds no field's words
    (Will 2026-12-29). A package may bind a Derpish pack, or none."""
    out = {}
    for name in sorted(os.listdir(CONTEXTS)):
        p = os.path.join(CONTEXTS, name, "detect.csv")
        if os.path.exists(p):
            out[name] = read(p)
    return out


def as_derpish(packages):
    """The Derpish packs a set of context packages binds (a package with no Derpish binding keeps its own name)."""
    return {package(p).get("derpish") or p for p in packages}


def _hit(text, toks, phrase):
    pt = tokens(phrase)
    if not pt:
        return False
    if len(pt) == 1 and not re.search(r"[\s-]", phrase.strip()):
        return pt[0] in toks
    return re.search(r"(?<![a-z])%s(?![a-z])" % re.escape(phrase.lower()), text) is not None or \
        (len(pt) > 1 and " ".join(pt) in " ".join(toks))


def detect(ask, role=None, dets=None):
    """[(score, pack, why)] best first. A cue adds 1 (a phrase adds phrase_weight), a "not" cue takes 1 from its pack and gives half to the pack it
    names, and an asker whose role the pack serves adds half. Nothing here knows any field's words."""
    dets = dets if dets is not None else detectors()
    text, toks = ask.lower(), tokens(ask)
    pw = float(setting("phrase_weight"))
    score, why = collections.Counter(), collections.defaultdict(list)
    for pack, rows in dets.items():
        for r in rows:
            if r["status"] == "refused" or not _hit(text, toks, r["text"]):
                continue
            if r["kind"] == "cue":
                score[pack] += pw if re.search(r"[\s-]", r["text"].strip()) else 1
                why[pack].append(r["text"])
            elif r["kind"] == "not":
                score[pack] -= 1
                if not r["instead"]:  # "not this, and nothing else either": the word means something outside every pack
                    continue
                score[r["instead"]] += 0.5
                why[r["instead"]].append("not %s: %s" % (pack, r["text"]))
    # The role bonus comes after every cue is counted, so a later package's "not" cue can't change it (Codex, PR 140).
    for pack, rows in dets.items():
        roles = {x for r in rows for x in r.get("roles", "").split("|") if x}
        if role and role in roles and score[pack] > 0:
            score[pack] += 0.5
            why[pack].append("role " + role)
    return sorted(((v, p, "; ".join(why[p])) for p, v in score.items() if v > 0), reverse=True)


def detect_pick(ask, role=None, dets=None):
    ranked = detect(ask, role, dets)
    floor = float(setting("detect_floor"))
    if not ranked or ranked[0][0] < floor:
        return set()
    top = ranked[0][0]
    return {p for v, p, _w in ranked if v >= top - 0.5 * float(setting("detect_band")) and v >= floor}


def detect_trial(asks_path):
    """Word lookup, the card score, the pack detectors and detectors-then-card on one sealed ask file."""
    sys.path.insert(0, os.path.join(REPO, "modules", "derpish"))
    import derpish as lang  # noqa: E402
    shelf, _w = load_model("dialect")
    T, dets = lang.Language(), detectors()
    sure = float(setting("card_fallback_floor"))
    rows = []
    for a in read(asks_path):
        truth = set() if a["needs"] == "none" else set(a["needs"].replace(",", " ").split())
        wl = set(lang.pull_in(T, a["ask"])[1])
        sc = sorted(((shelf.features(tokens(a["ask"]), it)["card"], it) for it in shelf.names), reverse=True)
        card = {sc[0][1]} if sc[0][0] >= float(setting("dialect_floor")) and sc[0][0] > sc[1][0] else set()
        det = as_derpish(detect_pick(a["ask"], a.get("role") or None, dets))
        rows.append({"id": a["id"], "needs": " ".join(sorted(truth)) or "none",
                     "word_lookup": " ".join(sorted(wl)) or "none", "card": " ".join(sorted(card)) or "none",
                     "detectors": " ".join(sorted(det)) or "none",
                     "detectors_then_card": " ".join(sorted(det or card)) or "none",
                     "detectors_then_sure_card": " ".join(sorted(det or (card if sc[0][0] >= sure else set()))) or "none"})
    name = os.path.splitext(os.path.basename(asks_path))[0].replace("asks", "detect", 1)
    write(os.path.join(OUT, name + ".csv"), rows, list(rows[0]))
    det_bytes = sum(os.path.getsize(os.path.join(CONTEXTS, p, "detect.csv")) for p in dets)
    bound = sorted({package(p).get("derpish") for p in dets} - {""})
    all_bytes = det_bytes + sum(os.path.getsize(os.path.join(PACKS, p, f)) for p in bound
                                for f in os.listdir(os.path.join(PACKS, p)))
    print("router reads %d bytes of detector rows; the packs hold %d bytes (%.1f%%)" % (det_bytes, all_bytes,
                                                                                       100 * det_bytes / all_bytes))
    for arm in ("word_lookup", "card", "detectors", "detectors_then_card", "detectors_then_sure_card"):
        print("%s: %d of %d exactly right" % (arm, sum(r[arm] == r["needs"] for r in rows), len(rows)))


def floor_trial():
    """The floor, the phrase weight and the cue rows added after blind set 1, each switched on in turn, on both ask
    sets. Rows from that set's misses carry it in their origin, so the arms without them show what the settings alone
    do. Writes out/detect-floor.csv."""
    base = detectors()
    without = {p: [r for r in rows if "blind set 1" not in r["origin"]] for p, rows in base.items()}
    real = setting
    arms = [("floor 1, phrase 1, no new cue rows (before)", without, 1, 1), ("floor 1.5", without, 1.5, 1),
            ("floor 1.5, phrase 1.5", without, 1.5, 1.5), ("floor 1.5, phrase 1.5, new cue rows", base, 1.5, 1.5),
            ("floor 1.5, new cue rows (kept)", base, 1.5, 1)]
    out = []
    try:
        for name, dets, floor, pw in arms:
            globals()["setting"] = lambda k, f=floor, p=pw: {"detect_floor": str(f), "phrase_weight": str(p)}.get(k) or real(k)
            for path in ("asks-antigravity.csv", "asks.csv"):
                ok = n = none_ok = none_n = 0
                for a in read(os.path.join(HERE, "trials", "dialect", path)):
                    truth = set() if a["needs"] in ("none", "") else set(a["needs"].replace(",", " ").split())
                    got = as_derpish(detect_pick(a["ask"], a.get("role") or None, dets))
                    n, ok = n + 1, ok + (got == truth)
                    if not truth:
                        none_n, none_ok = none_n + 1, none_ok + (not got)
                out.append({"arm": name, "asks": path, "right": ok, "of": n, "no_pack_right": none_ok, "no_pack_of": none_n})
    finally:
        globals()["setting"] = real
    write(os.path.join(OUT, "detect-floor.csv"), out, ["arm", "asks", "right", "of", "no_pack_right", "no_pack_of"])
    return out


def cards():
    """One line per pack that a small model can carry instead of the pack: what it is, and when to ask for it."""
    out = []
    for pack, rows in detectors().items():
        info = package(pack)
        sp = os.path.join(PACKS, info.get("derpish") or "-", "scopes.csv")
        says = (read(sp) or [{"says": ""}])[0]["says"] if os.path.exists(sp) else info.get("title", pack)
        cues = [r["text"] for r in rows if r["kind"] == "cue"][:5]
        out.append({"pack": pack, "card": "%s: %s Ask for it when you hear: %s." % (pack, says.rstrip("."),
                                                                                  ", ".join(cues))})
    write(os.path.join(OUT, "pack-cards.csv"), out, ["pack", "card"])
    return out


SLOTS = os.path.join(REPO, "modules", "contexts", "rows")


def slots(name):
    """Fill the shared reference slots (modules/contexts/rows/slots.csv) for one package, the same way for every field
    (Will 2026-12-29: business, project, engineering and safety parts repeat). Each slot gets the package's own rows,
    then its parent's (variant_of), then a shared fill whose applies_to is 'all' or one of the package's tags, else a
    gap carrying a search to run. A gap fill is only proposed: someone checks the source before it becomes a row."""
    info = package(name)
    tags = {"all"} | {t for t in info.get("tags", "").split(";") if t}
    own = read(os.path.join(CONTEXTS, name, "references.csv"))
    parent = read(os.path.join(CONTEXTS, info["variant_of"], "references.csv")) if info.get("variant_of") else []
    shared = [r for r in read(os.path.join(SLOTS, "shared-references.csv")) if r["applies_to"] in tags]
    proposed = read(os.path.join(SLOTS, "proposed-references.csv"))
    out = []
    for s in read(os.path.join(SLOTS, "slots.csv")):
        for state, rows in (("own", own), ("inherited from " + info.get("variant_of", ""), parent), ("shared", shared)):
            hits = [r for r in rows if r["slot"] == s["slot"] and r.get("why") != "gap"]
            if hits:
                out += [{"package": name, "slot": s["slot"], "state": state, "name": r["name"], "url": r["url"],
                         "search": ""} for r in hits]
                break
        else:
            waiting = [r for r in proposed if r["package"] == name and r["slot"] == s["slot"]]
            if waiting:  # a fill someone found but nobody has accepted yet: shown, not counted as filled
                out += [{"package": name, "slot": s["slot"], "state": "proposed", "name": r["name"], "url": r["url"],
                         "search": r["search"], "status": "proposed"} for r in waiting]
            elif s["kind"] == "field":
                out.append({"package": name, "slot": s["slot"], "state": "gap", "name": "", "url": "",
                            "search": s["search"].replace("{field}", info.get("title", name).split(":")[0].lower()),
                            "status": "proposed"})
    return out


def slot_table():
    rows = [r for name in sorted(os.listdir(CONTEXTS)) for r in slots(name)]
    write(os.path.join(OUT, "slots.csv"), rows, ["package", "slot", "state", "name", "url", "search"])
    return rows


def main(argv):
    cmd = argv[0] if argv else "score"
    if cmd == "build":
        build()
    elif cmd == "train":
        train()
    elif cmd == "score":
        score()
    elif cmd == "dialect":
        dialect(argv[1] if len(argv) > 1 else None)
    elif cmd == "propose":
        kind = argv[argv.index("--shelf") + 1] if "--shelf" in argv else "repo"
        shelf, w = load_model(kind)
        rows = propose(argv[1], shelf, w)
        wr = csv.DictWriter(sys.stdout, ["task", "item", "action", "why", "confidence", "tokens", "origin", "status"],
                            lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    elif cmd == "detect":
        if len(argv) > 1 and argv[1] == "floor":
            for r in floor_trial():
                print("%-45s %-22s %d/%d  no pack %d/%d" % (r["arm"], r["asks"], r["right"], r["of"], r["no_pack_right"],
                                                            r["no_pack_of"]))
        elif len(argv) > 1 and argv[1].endswith(".csv"):
            detect_trial(argv[1])
        else:
            role = argv[argv.index("--role") + 1] if "--role" in argv else None
            for v, p, why in detect(argv[1], role)[:5]:
                print("%.1f  %s  (%s)" % (v, p, why))
    elif cmd == "cards":
        print("%d pack cards -> out/pack-cards.csv" % len(cards()))
    elif cmd == "slots":
        if len(argv) > 1:
            for r in slots(argv[1]):
                print("%-13s %-10s %s" % (r["slot"], r["state"][:10], r["name"] or "search: " + r["search"]))
        else:
            rows = slot_table()
            print("%d slot rows, %d gaps, %d proposed fills waiting -> out/slots.csv" % (
                len(rows), sum(r["state"] == "gap" for r in rows), sum(r["state"] == "proposed" for r in rows)))
    elif cmd == "load":
        rows = load(read(argv[1]))
        wr = csv.DictWriter(sys.stdout, ["item", "action", "what", "status", "why"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
