# SPDX-License-Identifier: Apache-2.0
"""Pip with a small model: forks for why consulting Pip cost small local models points in round D1.

Will (2026-12-19), on D1's small models (0.26 to 0.50; consulting Pip scored below no Derpish for five of six; a
fifth of answers cut off or not JSON): "some sort of 'combine pip with a small model' or 'create our own, possibly
hiring out a powerful server to help' concept may be worth considering."

What D1's replies show: no small model wrote a step set Pip read whole (cloud agents: 247 sets). They wrote
Derpish-shaped prose ("*answer* is how many there are in each person who came back..."), Pip asked about every line,
the local runner gave one try, and the model then answered from a page of Pip's questions.

Each fork is a row in rows/pairings.csv; this file only runs them over the same packets, keys and scorer as D1:
  shape     free: as D1 | schema: the endpoint holds the reply to its JSON schema (OpenAI-style response_format,
            which Ollama, LM Studio, vLLM and llama.cpp's server accept)
  steps     free: the model writes step lines | picked: the model picks each step's word from Derpish's word list
            and fills its slots (a JSON schema with the words as an enum), and Pip writes the line
  pip_tries how many times Pip's asks go back to the model

    python pairing.py run --endpoint http://localhost:11434/v1 --model qwen3.5:4b --pairing p3 --out runs/D2/pairing
    python pairing.py lines --steps steps.json     # what Pip writes from picked steps
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import conditions as C  # noqa: E402

PAIRINGS = {r["pairing"]: r for r in C.rows("pairings.csv")}
SCOPE = "tables"


def language():
    import derpish as dl
    return dl, dl.Language()


def words(high=True):
    """The words a model may pick: every word on the packet's sheets (each has a line Pip reads)."""
    ex = C.example_lines()
    hi = C.high_words()
    return sorted(w for w in ex if high or w not in hi)


def step_schema(ws):
    return {"type": "object", "additionalProperties": False, "required": ["steps"], "properties": {"steps": {
        "type": "array", "minItems": 1, "maxItems": 12, "items": {
            "type": "object", "additionalProperties": False, "required": ["name", "word", "args"], "properties": {
                "name": {"type": "string", "pattern": "^[a-z][a-z0-9 ]{0,30}$"},
                "word": {"type": "string", "enum": ws},
                "args": {"type": "array", "maxItems": 4, "items": {"type": "string", "maxLength": 80}}}}}}}


REPLY_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["derpish", "answer"],
                "properties": {"derpish": {"type": "string", "maxLength": 3000},
                               "answer": {"type": "string", "maxLength": 4000}}}


def lines_of(steps):
    """Picked steps -> the step lines Pip reads: Derpish's own plain wording of each word, slots filled. Names go in
    *stars*; "quoted" text and numbers stay as they are."""
    dl, T = language()
    out = []
    for i, s in enumerate(steps, 1):
        _, says = dl.voice_says(T, s["word"], SCOPE, None)
        args = [a.strip() for a in s.get("args") or []]
        body = dl.fill(says, ["*%s*" % a if a and not re.match(r'^[\d."-]', a) else a for a in args])
        out.append("%d. *%s* is %s." % (i, s["name"].strip(), body))
    return out


def chat(endpoint, model, messages, schema=None, name="reply", max_tokens=900, effort=""):
    ask = {"model": model, "temperature": 0, "max_tokens": max_tokens, "messages": messages}
    if schema:
        ask["response_format"] = {"type": "json_schema", "json_schema": {"name": name, "strict": True, "schema": schema}}
    if effort:
        ask["reasoning_effort"] = effort
    req = urllib.request.Request(endpoint.rstrip("/") + "/chat/completions", json.dumps(ask).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        got = json.loads(r.read())["choices"][0]
    return got["message"]["content"] or "", got.get("finish_reason")


def _json(text):
    m = re.search(r"\{.*\}", C.strip_think(text), re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except ValueError:
        return None


def prompt_record(text):
    """The whole prompt and its sha256 (transcripts used to keep only its last 400 characters: audit 3, Codex 12)."""
    import hashlib
    return {"prompt": text, "prompt_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}


def pip_said(lines, cid):
    packs = C.task_packs() if C.CONDITIONS[cid]["packs"] == "on" else []
    said = C.pip(lines, packs)
    return said, any("Pip got all" in s for s in said)


def one_task(talk, cid, t, pr, prefix="/no_think\n"):
    """One task under one condition and one pairing. talk(messages, schema, name, max_tokens) -> (text, finish).
    Returns the reply row and the transcript."""
    c = C.CONDITIONS[cid]
    base = prefix + C.packet(cid, [t], small=True)
    msgs, log, derpish = [], [], ""
    plan_finish = []   # each step call's finish reason, kept apart from the answer's (audit 3, Codex 12)
    if c["derpish"] != "none":
        high = c["derpish"] in ("high", "pip")
        if pr["steps"] == "picked":
            ask = base + ("\n\nFirst, plan the task as Derpish steps. For each step give its *name*, the Derpish word "
                          "it uses (from the sheets above) and that word's slots in order: names bare, text in "
                          "\"quotes\", numbers bare. The last step's name is answer. Reply with the JSON only.")
            schema = step_schema(words(high))
        else:
            ask = base + "\n\nFirst, reply with ONLY your Derpish step lines, one per line, nothing else."
            schema = None
        msgs = [{"role": "user", "content": ask}]
        tries = int(pr["pip_tries"]) if c["derpish"] == "pip" else 1
        for k in range(tries):
            raw, fin = talk(msgs, schema, "steps", 600)
            plan_finish.append(fin)
            if schema:
                j = _json(raw) or {}
                try:
                    lines = lines_of(j.get("steps") or [])
                except Exception as e:   # a word Derpish doesn't know, or slots that don't fit: Pip will say so
                    lines = ["1. *answer* is %s." % json.dumps(j)[:200]]
                    log.append({"leg": "render", "error": repr(e)})
            else:
                lines = [l for l in C.strip_think(raw).splitlines() if re.match(r"^\s*\d+\.", l)]
            leg = {"cid": cid, "task": t["task"], "leg": "steps %d" % (k + 1), **prompt_record(msgs[-1]["content"]),
                   "reply": raw, "lines": lines, "finish": fin}
            if c["derpish"] != "pip":
                log.append(leg)
                derpish = "\n".join(lines)
                break
            said, whole = pip_said(lines, cid)
            leg["pip"] = said
            log.append(leg)
            derpish = "\n".join(lines + ["PIP: " + s for s in said])
            msgs = msgs + [{"role": "assistant", "content": raw}]
            if whole or k == tries - 1:
                break
            msgs.append({"role": "user", "content": "Pip says:\n%s\n\nFix only the steps Pip asked about. Same reply "
                                                    "shape as before." % "\n".join(said)})
    final = ("Now answer the task. Reply with JSON: \"derpish\" holds your steps%s, \"answer\" what you would hand "
             "the person." % (" and Pip's last reply" if c["derpish"] == "pip" else "")) if c["derpish"] != "none" \
        else "Reply with the one JSON line only."
    if c["derpish"] == "none":
        msgs = [{"role": "user", "content": base + "\n\n" + final}]
    else:
        msgs = msgs + [{"role": "user", "content": "Your steps, as Pip has them:\n%s\n\n%s" % (derpish, final)}]
    t0 = time.time()
    raw, finish = talk(msgs, REPLY_SCHEMA if pr["shape"] == "schema" else None, "reply", 900)
    j, ok = C.reply_line(raw, t["task"])
    if c["derpish"] != "none" and not j.get("derpish"):
        j["derpish"] = derpish
    j.update(json_ok=ok, finish=finish, seconds=round(time.time() - t0, 1), pairing=pr["pairing"])
    if plan_finish:
        j["plan_finish"] = plan_finish
    log.append({"cid": cid, "task": t["task"], "leg": "answer", **prompt_record(msgs[-1]["content"]), "reply": raw,
                "finish": finish})
    return j, log


def run(endpoint, model, pairing, cids, task_ids, out, effort="", prefix="/no_think\n"):
    pr = PAIRINGS[pairing]
    talk = lambda m, s, n, mt: chat(endpoint, model, m, s, n, mt, effort)  # noqa: E731
    os.makedirs(out, exist_ok=True)
    for cid in cids:
        reps, logs = [], []
        for t in [x for x in C.TASKS if x["task"] in task_ids]:
            j, log = one_task(talk, cid, t, pr, prefix)
            reps.append(j)
            logs += log
            print(pairing, cid, t["task"], "json" if j["json_ok"] else "text", j["seconds"], "s", flush=True)
        with open(os.path.join(out, "%s-%s.jsonl" % (pairing, cid)), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in reps)
        with open(os.path.join(out, "%s-%s.transcript.jsonl" % (pairing, cid)), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in logs)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--endpoint", required=True)
    r.add_argument("--model", required=True)
    r.add_argument("--pairing", choices=sorted(PAIRINGS), required=True)
    r.add_argument("--conditions", default="c00,c02,c04,c06")
    r.add_argument("--tasks", default=",".join(t["task"] for t in C.TASKS))
    r.add_argument("--out", required=True)
    r.add_argument("--effort", default="")
    r.add_argument("--no-think-prefix", default="/no_think\n", help="text put before each packet; empty matches round D1's local runs")
    s = sub.add_parser("lines")
    s.add_argument("--steps", required=True)
    x = ap.parse_args(argv)
    if x.cmd == "run":
        run(x.endpoint, x.model, x.pairing, x.conditions.split(","), x.tasks.split(","), x.out, x.effort, x.no_think_prefix)
    else:
        with open(x.steps, encoding="utf-8") as f:
            print("\n".join(lines_of(json.load(f)["steps"])))


if __name__ == "__main__":
    main()
