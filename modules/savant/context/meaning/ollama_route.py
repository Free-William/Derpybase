# SPDX-License-Identifier: Apache-2.0
"""The meaning router with a real model behind it, for a box that runs Ollama (BEAST or DERPY). This container can't
download model weights, so it ships the harness and the box runs it.

Two arms, both behind the detectors (they go first; the model is asked only when they are silent), both writing
proposed rows only:

  embed   a sentence-embedding model (e.g. nomic-embed-text, mxbai-embed-large, bge-m3): cosine between the ask and
          each package's own text (route.package_text), with the route_* settings from rows/settings.csv
  choose  a small chat model (e.g. qwen3.5:4b, gemma4:e2b) reads the one-line pack cards (out/pack-cards.csv) and
          answers with package ids or "none"; ids it invents are dropped and counted

  python ollama_route.py embed MODEL asks.csv [--sweep]   --sweep: choose settings on blind set 1 + our asks only
  python ollama_route.py choose MODEL asks.csv
  python ollama_route.py combine MODEL asks.csv   detectors plus the model's picks (union), from the choose output
  python ollama_route.py cascade MODEL EMBED asks.csv   the chat model decides; when it says none, the embedding
                                                     model's pick fills in (from the choose and embed outputs)

Writes out/route-<model>-<arm>-<asks>.csv (id, needs, detectors, model, detectors_then_model, raw, origin, status).
Set OLLAMA_HOST if Ollama isn't on localhost:11434.
Set ROUTE_V1 to an OpenAI-shaped /v1 base (such as the sandbox Space) to run choose there, and ROUTE_PACE to the seconds to wait between asks.
"""
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import context as C  # noqa: E402
import route as R  # noqa: E402

HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
V1 = os.environ.get("ROUTE_V1", "")  # an OpenAI-shaped /v1 base (e.g. the sandbox Space); chat models only
PACE = float(os.environ.get("ROUTE_PACE", "0"))  # seconds between asks, for rate-limited servers


def post(path, body, timeout=300, base=None):
    req = urllib.request.Request((base or HOST).rstrip("/") + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def embed(model, texts):
    return post("/api/embed", {"model": model, "input": texts})["embeddings"]


def unit(v):
    n = sum(x * x for x in v) ** 0.5
    return [x / n for x in v] if n else v


def embed_scores(model, asks):
    packs = sorted(os.listdir(C.CONTEXTS))
    P = [unit(v) for v in embed(model, [R.package_text(p)[:6000] for p in packs])]
    A = [unit(v) for v in embed(model, [a["ask"] for a in asks])]
    return [sorted(((sum(x * y for x, y in zip(a, p)), name) for p, name in zip(P, packs)), reverse=True) for a in A]


def choose_one(model, ask, role, cards, ids):
    prompt = ("Context packages, one per line (id: what it is, when to ask for it):\n%s\n\n"
              "An %s asks: \"%s\"\n\nWhich packages does answering this need? Most asks need one, some need two, and "
              "some need none. Reply with only the ids, comma-separated, or the word none." %
              ("\n".join(cards), role or "anyone", ask))
    if V1:  # same prompt; Qwen3's own switch turns thinking off, and any think block is dropped
        out = post("/chat/completions", {"model": model, "temperature": 0, "max_tokens": 60,
                                         "messages": [{"role": "user", "content": prompt + " /no_think"}]},
                   base=V1)["choices"][0]["message"]["content"] or ""
        out = re.sub(r"(?s)<think>.*?</think>", "", out)
    else:
        out = post("/api/generate", {"model": model, "prompt": prompt, "stream": False, "think": False,
                                     "options": {"temperature": 0, "num_predict": 40}})["response"]
    got = set(re.findall(r"[a-z][a-z0-9-]+", out.lower()))
    return out.strip(), got & ids, got - ids - {"none", "and"}


def model_setting(key, model):
    """route_floor:<model> if the box has recorded one for this model, else the shared route_floor."""
    keys = {r["key"]: r["value"] for r in C.read(os.path.join(C.HERE, "rows", "settings.csv"))}
    return float(keys.get("%s:%s" % (key, model), keys[key]))


def run(arm, model, path, floor=None, margin=None, band=None, ranked=None):
    asks = C.read(path)
    dets = C.detectors()
    rows, invented = [], 0
    if arm == "embed":
        ranked = ranked or embed_scores(model, asks)
        floor = model_setting("route_floor", model) if floor is None else floor
        margin = model_setting("route_margin", model) if margin is None else margin
        band = model_setting("route_band", model) if band is None else band
    else:
        cards = ["%s" % r["card"] for r in C.read(os.path.join(C.OUT, "pack-cards.csv"))]
        ids = set(os.listdir(C.CONTEXTS))
    for i, a in enumerate(asks):
        truth = set() if a["needs"] in ("none", "") else set(a["needs"].replace(",", " ").split())
        det = C.as_derpish(C.detect_pick(a["ask"], a.get("role") or None, dets))
        if arm == "embed":
            got, raw = R.pick(ranked[i], floor, margin, band), "%s %.3f" % (ranked[i][0][1], ranked[i][0][0])
        else:
            if PACE and i:
                time.sleep(PACE)
            t0 = time.time()
            raw, got, bad = choose_one(model, a["ask"], a.get("role"), cards, ids)
            raw = "%s [%.1fs]" % (raw, time.time() - t0)
            invented += len(bad)
        got = C.as_derpish(got)
        rows.append({"id": a["id"], "needs": " ".join(sorted(truth)) or "none",
                     "detectors": " ".join(sorted(det)) or "none", "model": " ".join(sorted(got)) or "none",
                     "detectors_then_model": " ".join(sorted(det or got)) or "none", "raw": raw,
                     "origin": "meaning-router %s %s" % (arm, model), "status": "proposed"})
    return rows, invented


def report(rows, invented=0):
    for arm in ("detectors", "model", "detectors_then_model"):
        t = R.tally([dict(r, router=r[arm]) for r in rows], "router")
        print("%-22s %d/%d  one-pack %d/%d  two-pack %d/%d  no-pack %d/%d" % (
            arm, t["right"], t["of"], t["one"], t["one_of"], t["two"], t["two_of"], t["none"], t["none_of"]))
    if invented:
        print("ids the model invented (dropped): %d" % invented)


def sweep(model):
    """Settings for the embed arm, chosen on blind set 1 and our own asks only (route.TUNE)."""
    pre = {f: embed_scores(model, C.read(os.path.join(C.HERE, "trials", "dialect", f))) for f in R.TUNE}
    best = None
    for floor in [x / 100 for x in range(20, 90, 5)]:
        for margin in (0, 0.01, 0.02, 0.03, 0.05, 0.08):
            tot = sum(sum(r["detectors_then_model"] == r["needs"] for r in
                          run("embed", model, os.path.join(C.HERE, "trials", "dialect", f), floor, margin, 0,
                              pre[f])[0]) for f in R.TUNE)
            if best is None or tot > best[0]:
                best = (tot, floor, margin)
    print("best on blind set 1 + our asks: %d right at floor %.2f, margin %.2f. Add them to rows/settings.csv as "
          "route_floor:%s and route_margin:%s, and commit BEFORE scoring any other set."
          % (best + (model, model)))


def combine(model, path):
    """Detectors plus the chat model: the union of both sets of picks. Chosen on blind set 2, where it tied the model
    alone (27 of 38) and, unlike detectors-first, kept the model's two-pack answers (trials/dialect/plan-blind-3.csv)."""
    stem = os.path.splitext(os.path.basename(path))[0]
    src = os.path.join(C.OUT, "route-%s-choose-%s.csv" % (re.sub(r"[^a-z0-9]+", "-", model.lower()), stem))
    rows = []
    for r in C.read(src):
        both = {x for x in (r["detectors"] + " " + r["model"]).split() if x != "none"}
        rows.append(dict(r, detectors_then_model=" ".join(sorted(both)) or "none",
                         origin="meaning-router detectors plus %s" % model))
    return rows


def cascade(model, embed_model, path):
    """The chat model decides; the embedding model fills in only when the chat model says none. On blind sets 2 and 3
    this scored 26 and 23 against Qwen alone's 27 and 24 (trials/dialect/plan-blind-4.csv)."""
    stem = os.path.splitext(os.path.basename(path))[0]
    slug = lambda m: re.sub(r"[^a-z0-9]+", "-", m.lower())  # noqa: E731
    emb = {r["id"]: r for r in C.read(os.path.join(C.OUT, "route-%s-embed-%s.csv" % (slug(embed_model), stem)))}
    rows = []
    for r in C.read(os.path.join(C.OUT, "route-%s-choose-%s.csv" % (slug(model), stem))):
        pick = r["model"] if r["model"] != "none" else emb[r["id"]]["model"]
        rows.append(dict(r, detectors_then_model=pick, origin="meaning-router %s then %s" % (model, embed_model)))
    return rows


def main(argv):
    if len(argv) >= 4 and argv[0] == "cascade":
        report(cascade(argv[1], argv[2], argv[3]))
        print("(the detectors_then_model line above is the chat model, then the embedding model when it says none)")
        return
    if len(argv) >= 3 and argv[0] == "combine":
        rows = combine(argv[1], argv[2])
        report(rows)
        print("(the detectors_then_model line above is detectors PLUS the model)")
        return
    if len(argv) < 3:
        print(__doc__)
        return
    arm, model, path = argv[0], argv[1], argv[2]
    if arm == "embed" and "--sweep" in argv:
        sweep(model)
        return
    rows, invented = run(arm, model, path)
    name = "route-%s-%s-%s.csv" % (re.sub(r"[^a-z0-9]+", "-", model.lower()), arm,
                                   os.path.splitext(os.path.basename(path))[0])
    C.write(os.path.join(C.OUT, name), rows, list(rows[0]))
    report(rows, invented)


if __name__ == "__main__":
    main(sys.argv[1:])
