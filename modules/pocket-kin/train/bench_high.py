# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""English to High Derpish bench for free local models, as they come (no tuning).

Will (2026-12-21): find the best free local models for English to High Derpish at each video-memory size: BEAST
(the everyday PC: 4 and 8 GB) and DERPY (the enthusiast box, unified memory: 8, 16, 32, 64, 96 GB and max). Then
refine High Derpish so it lines up with what those models already do well, and so it reads well to people.

Every model gets the same card in front of the task (the word card: every word's example line, High words marked,
plus a few worked pathways from the translator kit's train side) and answers held pathways it never saw. Pip scores:

  shape        the answer has Unclear, High and Derpish parts
  steps        the Derpish part is the same steps as the gold
  high opens   the High part opens back to the model's own Derpish part
  high raised  the High part uses a High word wherever one fits (it equals raise_steps of the model's Derpish)
  high right   all four: the whole pathway is right

Identical inputs get one answer set (audit 3): prompts with the same user text are one question, every gold of that
question is an accepted alternative, and check() reports both per answer and per question ("questions | ..."), a
question being right only when every answer to it is. Answers join prompts by id, with exact coverage. A run pins its
manifest (model, backend, prompt and card digests, budget) beside its answers and will not resume under another.

The models list is rows (rows/local-models.csv): profile, memory size, Ollama tag, licence, why it is a candidate.
A model that keeps getting worse while others improve is swapped out (Will 2026-12-21): that is a row edit.

    python bench_high.py build --out bench                       # prompts.jsonl, card.md, receipt.json
    python bench_high.py run --prompts bench/prompts.jsonl --model qwen3.5:4b --out bench/answers/qwen3.5_4b.jsonl
    python bench_high.py check --prompts bench/prompts.jsonl --answers bench/answers/qwen3.5_4b.jsonl

Thinking is off unless --think says otherwise, on both backends (Ollama's think; llama.cpp's chat_template_kwargs), the
same policy as kin.chat and hearth.py answer. Each answer row keeps finish (length: cut off at 1,200 tokens), the token
count, the thinking and the context it ran with; check reports "cut off" apart from wrong answers and never scores
text inside a <think> block, closed or not (audit3 CX-04, CW-P1-3).
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import translator as TR  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "..", "savant", "fallback"))
from think import strip_think  # noqa: E402,F401  (B.strip_think stays the name tests and check() use)

H = TR.H
kin = H.kin
MODELS = os.path.join(HERE, "rows", "local-models.csv")
N_RAISED, N_PLAIN, N_LONG, N_SHOWN = 100, 30, 30, 4


def high_words():
    return [r["word"] for r in kin.rows(os.path.join(H.MODS, "derpish", "rows", "tiers.csv")) if r["tier"] == "high"]


def card(shown):
    """What every model reads first: the words by example (High words marked), then worked pathways."""
    import conditions as C
    hw = set(high_words())
    lines = C.example_lines()
    out = ["Derpish words, each shown in one step line. Words marked HIGH are High Derpish: one word for what plain "
           "Derpish says in several steps. Use a HIGH word in the High part wherever it fits; the Derpish part says "
           "the same steps with plain words only.", ""]
    for w in sorted(lines):
        out.append("%s%s: %s" % (w, " (HIGH)" if w in hw else "", lines[w]))
    out += ["", "Worked examples:"]
    for e in shown:
        out += ["", "Task: " + e["messages"][1]["content"][len(TR.PATH_ASK):], e["messages"][-1]["content"]]
    return "\n".join(out)


def build(out_dir):
    """A fixed draw from the translator kit's pathways: held ones the gold raises (High differs from plain), held
    ones it doesn't, and long plans; worked examples come from the train side only."""
    os.makedirs(out_dir, exist_ok=True)
    H.MID = "ember-pocket"
    pw = TR.pathway_examples()
    rnd = random.Random("bench-high|1")

    def raised(e):
        p = TR.parts_of(e["messages"][-1]["content"])
        return p and p[1] != p[2]
    held = sorted(pw["test"], key=lambda e: e["messages"][1]["content"])
    up = [e for e in held if raised(e)]
    flat = [e for e in held if not raised(e)]
    longs = [e for e in up + flat if len(TR.parts_of(e["messages"][-1]["content"])[2]) >= 6]
    pick = rnd.sample(up, min(N_RAISED, len(up))) + rnd.sample(flat, min(N_PLAIN, len(flat)))
    seen = {e["messages"][1]["content"] for e in pick}
    pick += [e for e in rnd.sample(longs, len(longs)) if e["messages"][1]["content"] not in seen][:N_LONG]
    shown = rnd.sample([e for e in pw["train"] if raised(e) and len(e["messages"][-1]["content"]) < 900], N_SHOWN)
    c = card(shown)
    with open(os.path.join(out_dir, "card.md"), "w", encoding="utf-8") as f:
        f.write(TR.SYSTEM + "\n\n" + c)   # the whole system prompt, read once by run
    rows_ = []
    for i, e in enumerate(pick):
        gold = e["messages"][-1]["content"]
        kind = "raised" if raised(e) else "plain"
        if len(TR.parts_of(gold)[2]) >= 6:
            kind += " long"
        rows_.append({"id": "bh%03d" % i, "kind": kind, "user": e["messages"][1]["content"], "gold": gold})
    p = os.path.join(out_dir, "prompts.jsonl")
    with open(p, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows_)
    receipt = {"words": H.words_pin(), "prompts": len(rows_), "by kind": {}, "card_chars": len(c),
               "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()}
    for r in rows_:
        receipt["by kind"][r["kind"]] = receipt["by kind"].get(r["kind"], 0) + 1
    with open(os.path.join(out_dir, "receipt.json"), "w") as f:
        json.dump(receipt, f, indent=1)
    return receipt


def _post(opener, url, body, timeout=900):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.loads(opener.open(req, timeout=timeout).read())


# The thinking policy when --think isn't given: off. A pathway is a short structured answer, and thinking spends the
# same max_new budget, so a thinking model could end empty with done_reason length (audit3 CW-P1-3). --think on|low|
# medium|high measures thinking on purpose; every answer row records which.
THINK_DEFAULT = "off"


def _llamacpp_ctx(opener, url):
    """llama-server's context, from /props (set when it starts, -c; it can't be set per request)."""
    try:
        with opener.open(url + "/props", timeout=30) as r:
            p = json.loads(r.read())
    except Exception as e:   # noqa: BLE001  any failure means the setting can't be confirmed
        raise SystemExit("llama-server's /props didn't answer (%s), so its context can't be confirmed" % e)
    n = (p.get("default_generation_settings") or {}).get("n_ctx") or p.get("n_ctx")
    if not n:
        raise SystemExit("llama-server's /props names no n_ctx, so its context can't be confirmed")
    return int(n)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run_manifest(prompts, model, url, think, ctx, max_new, api):
    """What makes two partial runs the same run: model, backend, prompt file, card and budget (audit 3, Codex 08)."""
    card_path = os.path.join(os.path.dirname(os.path.abspath(prompts)), "card.md")
    return {"model": model, "api": api, "url": url, "think": think, "ctx": ctx, "max_new": max_new,
            "prompts_sha256": _sha(prompts), "card_sha256": _sha(card_path)}


def pin_manifest(out_path, want, prompts):
    """Writes <answers>.manifest.json before the first answer; on resume, refuses (SystemExit) unless the pinned
    manifest is the same. Returns the ids already answered."""
    mp = out_path + ".manifest.json"
    if not os.path.exists(out_path) or os.path.getsize(out_path) == 0:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(want, f, indent=1, sort_keys=True)
        return set()
    if not os.path.exists(mp):
        raise SystemExit("%s has answers but no %s: refusing to resume a run whose settings are unknown" % (out_path, mp))
    have = json.loads(Path(mp).read_text(encoding="utf-8"))
    diff = sorted(k for k in set(have) | set(want) if have.get(k) != want.get(k))
    if diff:
        raise SystemExit("refusing to resume %s: %s changed since its first answer (%s)" % (
            out_path, ", ".join(diff), "; ".join("%s %r -> %r" % (k, have.get(k), want.get(k)) for k in diff)))
    return set(answers_by_id(prompts, out_path, partial=True))


def run(prompts, model, out_path, url="http://localhost:11434", think=False, ctx=16384, max_new=1200, api="ollama"):
    """One model, temperature 0, resumable (ids already answered stay). api "ollama" is Ollama's chat API (the model is
    unloaded at the end); "llamacpp" is llama.cpp's llama-server (OpenAI-style chat; start it with the backend under
    test: Vulkan, ROCm/HIP or CUDA). Each answer keeps its reading and writing speed, so speed runs are the same runs,
    and why it ended (finish: stop, or length when max_new cut it off), its token count, and the thinking and context
    it ran with. llama.cpp takes thinking on or off (chat_template_kwargs) and its context is the server's own: a level
    of thinking, or a --ctx the server isn't running, is refused before the first answer rather than dropped (CX-04)."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    if api == "llamacpp":
        if think not in (None, True, False):
            raise SystemExit("llama-server takes thinking on or off, not %r" % think)
        have = _llamacpp_ctx(opener, url)
        if ctx and have != ctx:
            raise SystemExit("llama-server runs a %d-token context, not the %d asked for: restart it with -c %d, or pass "
                             "--ctx %d" % (have, ctx, ctx, have))
        ctx = have
    questions = read_prompts(prompts)
    done = pin_manifest(out_path, run_manifest(prompts, model, url, think, ctx, max_new, api), questions)
    with open(os.path.join(os.path.dirname(os.path.abspath(prompts)), "card.md"), encoding="utf-8") as card_file:
        system = card_file.read()
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    msgs = lambda r: [{"role": "system", "content": system}, {"role": "user", "content": r["user"]}]
    with open(out_path, "a", encoding="utf-8") as f:
        for r in questions:
            if r["id"] in done:
                continue
            t = time.time()
            if api == "ollama":
                body = {"model": model, "stream": False, "keep_alive": "5m", "messages": msgs(r),
                        "options": {"temperature": 0, "num_ctx": ctx, "num_predict": max_new}}
                if think is not None:
                    body["think"] = think
                got = _post(opener, url + "/api/chat", body)
                answer, finish = got["message"]["content"], got.get("done_reason") or ""
                ns = lambda k: (got.get(k) or 0) / 1e9
                read = (got.get("prompt_eval_count") or 0) / ns("prompt_eval_duration") if ns("prompt_eval_duration") else None
                write = (got.get("eval_count") or 0) / ns("eval_duration") if ns("eval_duration") else None
                n = got.get("eval_count")
            else:
                body = {"model": model, "messages": msgs(r), "temperature": 0, "max_tokens": max_new}
                if think is not None:
                    body["chat_template_kwargs"] = {"enable_thinking": think}
                got = _post(opener, url + "/v1/chat/completions", body)
                ch = got["choices"][0]
                answer, finish = ch["message"]["content"] or "", ch.get("finish_reason") or ""
                tm = got.get("timings", {})
                read, write = tm.get("prompt_per_second"), tm.get("predicted_per_second")
                n = tm.get("predicted_n") or (got.get("usage") or {}).get("completion_tokens")
            f.write(json.dumps({"id": r["id"], "answer": answer, "seconds": round(time.time() - t, 2), "eval_count": n,
                                "read_tps": read and round(read, 1), "write_tps": write and round(write, 1),
                                "finish": finish, "think": think, "ctx": ctx, "max_new": max_new}) + "\n")
            f.flush()
    if api == "ollama":
        _post(opener, url + "/api/generate", {"model": model, "keep_alive": 0}, 120)


RUNS = os.path.join(HERE, "rows", "backend-runs.csv")
RULE = os.path.join(HERE, "rows", "backend-rule.csv")
DEFAULTS = os.path.join(HERE, "rows", "backend-defaults.csv")


def _median(xs):
    xs = sorted(x for x in xs if x)
    return round(xs[len(xs) // 2], 1) if xs else ""


def receipt(prompts, answers, profile, memory_gb, model, backend, gpu_gb="", notes=""):
    """One speed run as a row in rows/backend-runs.csv (append-only): median reading and writing tokens a second, plus
    the run's High score, so a faster backend that answers worse never wins."""
    import csv
    mp = answers + ".manifest.json"   # the labels must be the run's own, not just the caller's (audit 3, Codex 08)
    if os.path.exists(mp):
        m = json.loads(Path(mp).read_text(encoding="utf-8"))
        if m.get("model") != model or not backend.startswith(m.get("api", "")) or m.get("prompts_sha256") != _sha(prompts):
            raise SystemExit("receipt labels %s/%s or prompts differ from the run's manifest %s" % (model, backend, mp))
    elif notes.find("no manifest") < 0:
        raise SystemExit("%s has no manifest; say so in --notes ('no manifest: ...') to receipt it anyway" % answers)
    rows_ = list(answers_by_id(read_prompts(prompts), answers).values())
    sc = check(prompts, answers)
    row = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "profile": profile, "memory_gb": memory_gb,
           "model": model, "backend": backend, "answers": len(rows_),
           "read_tps": _median(r.get("read_tps") for r in rows_), "write_tps": _median(r.get("write_tps") for r in rows_),
           "high_right": sc["all | high right"]["right"], "gpu_gb": gpu_gb,
           "answers_sha256": _sha(answers)[:16], "notes": notes}
    new = not os.path.exists(RUNS) or os.path.getsize(RUNS) == 0
    with open(RUNS, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    return row


def defaults():
    """Each (profile, memory size) keeps a default backend, a row in rows/backend-defaults.csv. A backend takes the
    default only when there are a full `window` of models that compare backends on that size, it was the fastest
    writer (among answers within `score_slack` of the best) on at least `wins` of them, and on every one of them it
    answered within `score_slack` High answers of the best: one model where it answered worse vetoes the flip
    (audit 3, Codex 09: 5 wins of 6 with a 10-answer loss used to promote). Rule values are rows
    (rows/backend-rule.csv). Writes the file and returns what changed, with how many runs it took."""
    import csv
    rule = {r["key"]: r["value"] for r in kin.rows(RULE)}
    window, wins, slack = int(rule["window"]), int(rule["wins"]), int(rule["score_slack"])
    runs = kin.rows(RUNS) if os.path.exists(RUNS) else []
    cur = {(r["profile"], r["memory_gb"]): r for r in kin.rows(DEFAULTS)}
    rounds = {}   # (profile, size) -> [(at, {backend: run})] one round per model, in time order
    for r in runs:
        k = (r["profile"], r["memory_gb"])
        rounds.setdefault(k, {}).setdefault(r["model"], []).append(r)
    changed = []
    for k, by_model in rounds.items():
        results = []
        for model, rs in by_model.items():
            last = {}
            for r in sorted(rs, key=lambda r: r["at"]):
                last[r["backend"]] = r
            if len(last) < 2:
                continue
            best = max(int(r["high_right"]) for r in last.values())
            ok = [r for r in last.values() if int(r["high_right"]) >= best - slack and r["write_tps"]]
            worse = {b for b, r in last.items() if int(r["high_right"]) < best - slack}
            results.append((max(r["at"] for r in last.values()),
                            max(ok, key=lambda r: float(r["write_tps"]))["backend"] if ok else "", worse))
        window_ = sorted(results, key=lambda x: x[0])[-window:]
        recent = [b for _, b, _ in window_]
        if len(recent) < window or not any(recent):
            continue   # not a full window yet: no flip
        top = max(set(b for b in recent if b), key=recent.count)
        row = cur.get(k, {"profile": k[0], "memory_gb": k[1], "backend": "ollama", "runs": "0", "why": "starting default"})
        if top != row["backend"] and recent.count(top) >= wins and not any(top in w for _, _, w in window_):
            changed.append({"profile": k[0], "memory_gb": k[1], "from": row["backend"], "to": top, "runs": len(recent)})
            row = {"profile": k[0], "memory_gb": k[1], "backend": top, "runs": str(len(recent)),
                   "why": "fastest writer in %d of the last %d compared models, answers no worse" % (recent.count(top), len(recent))}
        cur[k] = row
    with open(DEFAULTS, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["profile", "memory_gb", "backend", "runs", "why"])
        w.writeheader()
        w.writerows(sorted(cur.values(), key=lambda r: (r["profile"], r["memory_gb"])))
    return changed


_LANG = []


def score(answer, gold):
    import derpish as dl
    if not _LANG:   # one Language per process: check() now scores each answer against every alternative gold
        _LANG.append(dl.Language())
    T = _LANG[0]
    s = TR.check_pathway(answer, gold)
    got = TR.parts_of(answer)
    s["pathway high raised"] = False
    if got and s["pathway high opens"]:
        pg, ph = TR._steps(got[2]), TR._steps(got[1], TR.REGISTER)
        s["pathway high raised"] = TR.steps_key(ph) == TR.steps_key(dl.raise_steps(T, dl.open_steps(T, pg)))
    s["pathway high right"] = all(s.values())
    return s


def read_prompts(path):
    with open(path, encoding="utf-8") as source:
        rows = [json.loads(line) for line in source if line.strip()]
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("%s: duplicate prompt id" % path)
    return rows


def answers_by_id(prompts, answers, partial=False):
    """{id: answer row}, with exact coverage of the prompt ids or ValueError: no missing, repeated or unknown id
    (audit 3, Codex 07: a repeated right answer used to count twice and a missing one not at all)."""
    ids = {p["id"] for p in prompts}
    got = {}
    for i, line in enumerate(Path(answers).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        a = json.loads(line)
        if a.get("id") in got:
            raise ValueError("%s line %d: id %s answered twice" % (answers, i, a.get("id")))
        if not isinstance(a.get("answer"), str):
            raise ValueError("%s line %d needs a string answer" % (answers, i))
        got[a.get("id")] = a
    extra, missing = sorted(set(got) - set(ids), key=str), [k for k in ids if k not in got]
    if extra or (missing and not partial):
        raise ValueError("%s: %d unknown ids %s, %d missing %s" % (answers, len(extra), extra[:5], len(missing), missing[:5]))
    return got


def check(prompts, answers):
    """Counts per answer ("all | ..." and per kind) and per question ("questions | ..."). Prompts with the same user
    text are one question: the card and the text are all the model sees, so every gold of that question is a
    verified alternative (each is a Pip-read plan for the same task) and an answer is scored against the one it
    matches best. A question counts once, and is right only when every answer to it is (audit 3, Codex 02: one
    question appeared 21 times with 21 different golds)."""
    ps = read_prompts(prompts)
    got = answers_by_id(ps, answers)
    golds = {}
    for p in ps:
        golds.setdefault(p["user"], []).append(p["gold"])
    by, per_q = {}, {}
    secs = []
    cut = [0, 0]   # answers cut off at max_new (finish length), reported apart from wrong ones (CW-P1-3)
    for p in ps:
        a = got[p["id"]]
        secs.append(a.get("seconds") or 0)
        cut[0], cut[1] = cut[0] + 1, cut[1] + (a.get("finish") == "length")
        text = strip_think(a["answer"])
        res = [score(text, g) for g in golds[p["user"]]]
        best = max(res, key=lambda s: (s["pathway high right"], s["pathway steps"], sum(s.values())))
        for k, ok in best.items():
            for kind in ("all", p["kind"]):
                n, r = by.get((kind, k), (0, 0))
                by[(kind, k)] = (n + 1, r + int(ok))
            per_q.setdefault((p["user"], k), []).append(bool(ok))
    for (_, k), oks in per_q.items():
        n, r = by.get(("questions", k), (0, 0))
        by[("questions", k)] = (n + 1, r + int(all(oks)))
    out = {"%s | %s" % (kind, k.replace("pathway ", "")): {"of": n, "right": r} for (kind, k), (n, r) in sorted(by.items())}
    out["seconds per answer"] = round(sum(secs) / max(1, len(secs)), 2)
    out["cut off"] = {"of": cut[0], "cut": cut[1]}
    return out


def default_api(api, profile, memory_gb, path=None):
    """The backend `run` uses (audit3 CX-10): --api when given, else the row `defaults()` keeps for this box's profile
    and memory size in rows/backend-defaults.csv, else the starting default, ollama."""
    if api:
        return api
    for r in kin.rows(path or DEFAULTS):
        if (r["profile"], r["memory_gb"]) == (profile, str(memory_gb)) and r["backend"]:
            if r["backend"] not in ("ollama", "llamacpp"):
                raise ValueError("Unknown backend in defaults: " + r["backend"])
            return r["backend"]
    return "ollama"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--out", required=True)
    r = sub.add_parser("run")
    r.add_argument("--prompts", required=True)
    r.add_argument("--model", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--url", default="http://localhost:11434")
    r.add_argument("--think", choices=("off", "on", "low", "medium", "high"), default=THINK_DEFAULT)
    r.add_argument("--ctx", type=int, default=16384)
    r.add_argument("--api", choices=("ollama", "llamacpp"), default=None,
                   help="default: this box's row in rows/backend-defaults.csv (--profile, --memory-gb), else ollama")
    r.add_argument("--profile", default="", help="the box's profile, as in backend-runs.csv (BEAST, DERPY)")
    r.add_argument("--memory-gb", default="")
    rc = sub.add_parser("receipt")
    for k in ("prompts", "answers", "profile", "memory-gb", "model", "backend"):
        rc.add_argument("--" + k, required=True)
    rc.add_argument("--gpu-gb", default="")
    rc.add_argument("--notes", default="")
    sub.add_parser("defaults")
    c = sub.add_parser("check")
    c.add_argument("--prompts", required=True)
    c.add_argument("--answers", required=True)
    a = ap.parse_args()
    if a.cmd == "build":
        print(json.dumps(build(a.out), indent=1))
    elif a.cmd == "run":
        th = {"off": False, "on": True}.get(a.think, a.think)
        api = default_api(a.api, a.profile, a.memory_gb, os.environ.get("BENCH_HIGH_DEFAULTS"))
        run(a.prompts, a.model, a.out, a.url, th, a.ctx, api=api)
    elif a.cmd == "receipt":
        print(json.dumps(receipt(a.prompts, a.answers, a.profile, a.memory_gb, a.model, a.backend, a.gpu_gb, a.notes)))
    elif a.cmd == "defaults":
        print(json.dumps(defaults(), indent=1))
    else:
        print(json.dumps(check(a.prompts, a.answers), indent=1))
