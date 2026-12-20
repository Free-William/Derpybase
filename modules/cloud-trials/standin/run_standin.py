"""Unified local-model stand-in benchmark runner for DERPY (Tasks A: D2, B: fresh1, C: Orchestration).

Strict hygiene:
- One model loaded at a time on http://localhost:11434 (unloaded via keep_alive=0 at exit).
- Task A uses d2-stripped (keys.csv and gold-replies.jsonl deleted).
- Task B uses PR 613 gaps.py batch forward + PR 611 DERPISH_DIR on asks/fresh1 (208 asks).
- Task C uses frozen sealed bus-last50.md + agent-runners.csv + 5 sealed items (C1..C5).
- Checkpoints every completed condition/chunk/item so runs are resumable and lossless.
"""
import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(r".sandbox\standin-derpy").resolve()
D2_STRIPPED = ROOT / "d2-stripped"
WT_GAPS = ROOT / "wt-gaps" / "modules" / "terrain" / "derpish-gaps"
WT_DERPISH = ROOT / "wt-derpish" / "modules" / "derpish"
TASK_C_DIR = ROOT / "task_c"
OUT_BASE = ROOT / "results"

URL = "http://localhost:11434"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def safe_name(model):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", model)


def ollama_post(path, payload, timeout=600):
    req = urllib.request.Request(
        URL + path,
        json.dumps(payload).encode("utf-8"),
        {"Content-Type": "application/json"},
    )
    with OPENER.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def unload_all():
    try:
        with OPENER.open(URL + "/api/ps", timeout=10) as r:
            models = json.loads(r.read().decode("utf-8")).get("models", [])
        for m in models:
            name = m.get("name") or m.get("model")
            if name:
                try:
                    ollama_post("/api/generate", {"model": name, "keep_alive": 0}, timeout=30)
                except Exception:
                    pass
    except Exception:
        pass


def strip_think(text):
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()


def chat(model, messages, think_mode="off", num_ctx=16384, num_predict=1600, timeout=600):
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "keep_alive": "15m",
        "options": {
            "temperature": 0,
            "seed": 1,
            "num_ctx": num_ctx,
            "num_predict": num_predict,
        },
    }
    if think_mode == "off":
        payload["think"] = False
    elif think_mode == "low":
        payload["think"] = "low"
    elif think_mode == "medium":
        payload["think"] = "medium"
    # think_mode == "native" omits "think" (for models like llama3.3 or deepseek-r1 that don't use Ollama's think flag)

    t0 = time.time()
    r = ollama_post("/api/chat", payload, timeout=timeout)
    wall_s = round(time.time() - t0, 2)
    msg = r.get("message", {})
    content = msg.get("content") or ""
    thinking = msg.get("thinking") or ""
    ec = r.get("eval_count", 0)
    ed = r.get("eval_duration", 0) / 1e9
    pc = r.get("prompt_eval_count", 0)
    pd = r.get("prompt_eval_duration", 0) / 1e9
    return {
        "content": content,
        "clean": strip_think(content),
        "thinking_chars": len(thinking) + (len(content) - len(strip_think(content))),
        "wall_s": wall_s,
        "eval_count": ec,
        "eval_s": round(ed, 2),
        "tok_s": round(ec / ed, 1) if ed > 0 else 0.0,
        "prompt_tokens": pc,
        "prompt_s": round(pd, 2),
        "done_reason": r.get("done_reason", ""),
    }


def extract_json_reply(text, task_id):
    t = strip_think(text)
    # Try code fence first, then greedy brace match
    candidates = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", t, re.S)
    m = re.search(r"\{.*\}", t, re.S)
    if m:
        candidates.append(m.group(0))
    for cand in candidates:
        try:
            j = json.loads(cand)
            if isinstance(j, dict):
                if "answer" in j:
                    j["task"] = task_id
                    return j, True
                # Some models return the inner answer object directly without outer wrapper
                return {"task": task_id, "derpish": "", "answer": j}, True
        except Exception:
            pass
    # Try line-by-line JSON
    for ln in t.splitlines():
        ln = ln.strip()
        if ln.startswith("{") and ln.endswith("}"):
            try:
                j = json.loads(ln)
                if isinstance(j, dict) and "answer" in j:
                    j["task"] = task_id
                    return j, True
            except Exception:
                pass
    return {"task": task_id, "derpish": "", "answer": t}, False


def extract_packet_jsonl(text, task_ids):
    """Extract per-task JSON objects from a multi-task packet reply (6 JSONL lines or fenced JSON blocks)."""
    t = strip_think(text)
    found = {}
    # First try line-by-line JSON parsing
    for ln in t.splitlines():
        s = ln.strip()
        if not s or not s.startswith("{"):
            continue
        try:
            j = json.loads(s)
            if isinstance(j, dict) and j.get("task") in task_ids and "answer" in j:
                found[j["task"]] = j
        except Exception:
            pass
    if len(found) == len(task_ids):
        return found
    # Second pass: JSONDecoder raw_decode scan across the entire text
    dec = json.JSONDecoder()
    i = 0
    n = len(t)
    while i < n:
        idx = t.find("{", i)
        if idx < 0:
            break
        try:
            obj, end = dec.raw_decode(t, idx)
            if isinstance(obj, dict) and obj.get("task") in task_ids and "answer" in obj:
                found[obj["task"]] = obj
            i = end
        except Exception:
            i = idx + 1
    return found


def run_task_a(model, out_dir, think_mode, cids=None, d2_mode="packet"):
    """Task A: D2 multi-step (12 packets x 6 tasks = 72 task answers) from stripped checkout."""
    sys.path.insert(0, str(D2_STRIPPED))
    sys.path.insert(0, str(ROOT / "wt-d2" / "modules" / "derpish"))
    import conditions as cond  # noqa

    # Verify stripped checkout really has no keys or gold!
    assert not (D2_STRIPPED / "rows" / "d2" / "keys.csv").exists(), "keys.csv must be deleted!"
    assert not (D2_STRIPPED / "rows" / "d2" / "gold-replies.jsonl").exists(), "gold-replies.jsonl must be deleted!"

    # Point ROOT and DERPISH at wt-d2 (for GET-DERPY.md and modules/derpish only; rows/tasks come from d2-stripped!)
    cond.ROOT = str(ROOT / "wt-d2")
    cond.DERPISH = str(ROOT / "wt-d2" / "modules" / "derpish")
    # Load d2 conditions and tasks manually (conditions.set_suite tries to read keys.csv!)
    base_d2 = str(D2_STRIPPED / "rows" / "d2")
    cond.CONDITIONS = {r["condition"]: r for r in cond.rows("conditions.csv", base_d2)}
    cond.TASKS = cond.rows("tasks.csv", base_d2)
    cond.KEYS = []
    cond.SUITE = "d2"

    d2_out = out_dir / "d2"
    d2_out.mkdir(parents=True, exist_ok=True)
    all_cids = cids or sorted(cond.CONDITIONS.keys())
    task_ids = [t["task"] for t in cond.TASKS]
    num_predict = 3200 if think_mode in ("low", "medium", "r1") else 1400
    pkt_predict = 7500 if think_mode in ("low", "medium", "r1") else 5200
    pip_predict = 1600 if think_mode in ("low", "medium", "r1") else 700
    pkt_pip_predict = 3600 if think_mode in ("low", "medium", "r1") else 2400
    api_think = "native" if think_mode == "r1" else think_mode

    for cid in all_cids:
        rep_path = d2_out / f"{cid}.jsonl"
        tr_path = d2_out / f"{cid}.transcript.jsonl"
        if rep_path.exists() and len(rep_path.read_text(encoding="utf-8").splitlines()) == len(cond.TASKS):
            print(f"[A:{model}] {cid} already complete, skipping", flush=True)
            continue

        c = cond.CONDITIONS[cid]
        reps, log = [], []

        if d2_mode == "packet":
            # Feed the verbatim packet-dNN.md (exactly as cloud agents ran it!)
            pkt_file = D2_STRIPPED / "runs" / "D2" / "packets" / f"packet-{cid}.md"
            pkt_text = pkt_file.read_text(encoding="utf-8")
            if c["derpish"] == "pip":
                ask_pip = (
                    pkt_text
                    + "\n\nFirst, for EACH of the 6 tasks (D01 through D06), write ONLY a heading `### D01` (etc.) "
                      "followed by your numbered Derpish step lines for Pip (e.g. `1. *x* is ...`), one per line. Nothing else."
                )
                r1 = chat(model, [{"role": "user", "content": ask_pip}], think_mode=api_think, num_ctx=16384, num_predict=pkt_pip_predict, timeout=900)
                # Split by task heading and run real Pip per task
                packs = cond.task_packs() if c["packs"] == "on" else []
                pip_sections = []
                cur_t, cur_lines = None, []
                task_lines = {tid: [] for tid in task_ids}
                for ln in r1["clean"].splitlines():
                    mh = re.match(r"^\s*(?:#+\s*)?(?:\*\*)?(D0[1-6])\b", ln)
                    if mh:
                        cur_t = mh.group(1)
                    elif cur_t and re.match(r"^\s*\d+\.", ln):
                        task_lines[cur_t].append(ln.strip())
                for tid in task_ids:
                    ls = task_lines[tid]
                    said = "\n".join(cond.pip(ls, packs)) if ls else "Pip got 0 of 0. ~"
                    pip_sections.append(f"### {tid}\n{said}")
                pip_all = "\n\n".join(pip_sections)
                log.append({"cid": cid, "leg": "pip_packet", "wall_s": r1["wall_s"], "tok_s": r1["tok_s"], "pip": pip_all, "reply": r1["content"]})
                msgs = [
                    {"role": "user", "content": ask_pip},
                    {"role": "assistant", "content": r1["clean"]},
                    {"role": "user", "content": "Pip says:\n\n" + pip_all + "\n\nNow output exactly 6 lines of JSON (one per task D01 through D06, in order), putting each task's Derpish lines and Pip's reply in \"derpish\". Output ONLY the 6 JSON lines."},
                ]
                r2 = chat(model, msgs, think_mode=api_think, num_ctx=16384, num_predict=pkt_predict, timeout=900)
                pkt_wall = round(r1["wall_s"] + r2["wall_s"], 2)
                tok_s = r2["tok_s"]
                done_reason = r2["done_reason"]
                thk = r1["thinking_chars"] + r2["thinking_chars"]
            else:
                prompt = pkt_text + "\n\nOutput ONLY the 6 lines of JSON (one per task D01 through D06, in order), with no extra prose or markdown fences."
                r2 = chat(model, [{"role": "user", "content": prompt}], think_mode=api_think, num_ctx=16384, num_predict=pkt_predict, timeout=900)
                pkt_wall = r2["wall_s"]
                tok_s = r2["tok_s"]
                done_reason = r2["done_reason"]
                thk = r2["thinking_chars"]

            parsed = extract_packet_jsonl(r2["content"], task_ids)
            log.append({"cid": cid, "leg": "answer_packet", "wall_s": pkt_wall, "tok_s": tok_s, "got": len(parsed), "done_reason": done_reason, "reply": r2["content"]})
            print(f"[A:{model}] {cid} PACKET got {len(parsed)}/6 in {pkt_wall:5.1f}s ({tok_s:5.1f}t/s) {done_reason}", flush=True)

            per_task_s = round(pkt_wall / max(len(parsed), 1), 2)
            for t in cond.TASKS:
                tid = t["task"]
                if tid in parsed:
                    j = parsed[tid]
                    j["json_ok"] = True
                    j["finish"] = done_reason
                    j["seconds"] = per_task_s
                    j["tok_s"] = tok_s
                    j["mode"] = "packet"
                    reps.append(j)
                else:
                    # Single-task fallback for any missed/truncated task in this packet
                    spkt = cond.packet(cid, [t], small=True) + "\n\nReply with the single JSON line only."
                    rf = chat(model, [{"role": "user", "content": spkt}], think_mode=api_think, num_ctx=16384, num_predict=num_predict, timeout=600)
                    j, ok = extract_json_reply(rf["content"], tid)
                    j["json_ok"] = ok
                    j["finish"] = rf["done_reason"]
                    j["seconds"] = rf["wall_s"]
                    j["tok_s"] = rf["tok_s"]
                    j["mode"] = "single_fallback"
                    reps.append(j)
                    log.append({"cid": cid, "task": tid, "leg": "fallback", "wall_s": rf["wall_s"], "tok_s": rf["tok_s"], "json_ok": ok, "done_reason": rf["done_reason"], "reply": rf["content"]})
                    print(f"[A:{model}]   {cid} {tid} fallback {'json' if ok else 'TEXT'} {rf['wall_s']:5.1f}s ({rf['tok_s']:5.1f}t/s) {rf['done_reason']}", flush=True)
        else:
            for t in cond.TASKS:
                pkt = cond.packet(cid, [t], small=False)
                if c["derpish"] == "pip":
                    ask_pip = (
                        pkt
                        + "\n\nFirst, reply with ONLY your numbered Derpish step lines for Pip "
                          "(e.g. `1. *x* is ...`), one per line, nothing else."
                    )
                    r1 = chat(model, [{"role": "user", "content": ask_pip}], think_mode=api_think, num_ctx=16384, num_predict=pip_predict)
                    lines = [l for l in r1["clean"].splitlines() if re.match(r"^\s*\d+\.", l)]
                    packs = cond.task_packs() if c["packs"] == "on" else []
                    said = "\n".join(cond.pip(lines, packs)) if lines else "Pip got 0 of 0. ~"
                    msgs = [
                        {"role": "user", "content": ask_pip},
                        {"role": "assistant", "content": r1["clean"]},
                        {"role": "user", "content": "Pip says:\n" + said + "\n\nNow reply with the single JSON line only, putting your Derpish lines and Pip's reply in \"derpish\"."},
                    ]
                    log.append({"cid": cid, "task": t["task"], "leg": "pip", "wall_s": r1["wall_s"], "tok_s": r1["tok_s"], "pip": said, "reply": r1["content"]})
                    r2 = chat(model, msgs, think_mode=api_think, num_ctx=16384, num_predict=num_predict)
                    total_s = round(r1["wall_s"] + r2["wall_s"], 2)
                    raw = r2["content"]
                    done_reason = r2["done_reason"]
                    tok_s = r2["tok_s"]
                    thk = r1["thinking_chars"] + r2["thinking_chars"]
                else:
                    prompt = pkt + "\n\nReply with the single JSON line only (no markdown outside JSON)."
                    r2 = chat(model, [{"role": "user", "content": prompt}], think_mode=api_think, num_ctx=16384, num_predict=num_predict)
                    total_s = r2["wall_s"]
                    raw = r2["content"]
                    done_reason = r2["done_reason"]
                    tok_s = r2["tok_s"]
                    thk = r2["thinking_chars"]

                j, ok = extract_json_reply(raw, t["task"])
                j["json_ok"] = ok
                j["finish"] = done_reason
                j["seconds"] = total_s
                j["tok_s"] = tok_s
                j["thinking_chars"] = thk
                j["mode"] = "task"
                reps.append(j)
                log.append({"cid": cid, "task": t["task"], "leg": "answer", "wall_s": total_s, "tok_s": tok_s, "json_ok": ok, "done_reason": done_reason, "reply": raw})
                print(f"[A:{model}] {cid} {t['task']} {'json' if ok else 'TEXT'} {total_s:5.1f}s {tok_s:5.1f}t/s {done_reason}", flush=True)

        rep_path.write_text("\n".join(json.dumps(x) for x in reps) + "\n", encoding="utf-8")
        tr_path.write_text("\n".join(json.dumps(x) for x in log) + "\n", encoding="utf-8")


def parse_batch_blocks(text, expected_nodes):
    """Parse `[node]` sections from a batch forward reply."""
    text = strip_think(text)
    node_set = set(expected_nodes)
    found = {}
    cur = None
    buf = []
    pat = re.compile(r"^\s*(?:#+\s*)?(?:\*\*)?\[([A-Za-z0-9._-]+)\](?:\*\*)?\s*(.*)$")
    for ln in text.splitlines():
        m = pat.match(ln)
        if m and m.group(1) in node_set:
            if cur is not None:
                found[cur] = "\n".join(buf).strip()
            cur = m.group(1)
            buf = [m.group(2)] if m.group(2).strip() else []
        elif cur is not None:
            buf.append(ln)
    if cur is not None:
        found[cur] = "\n".join(buf).strip()
    return found


def run_task_b(model, out_dir, think_mode, chunk_size=26):
    """Task B: asks/fresh1 forward leg (208 asks) using gaps.py batch forward + PR 611 DERPISH_DIR."""
    os.environ["GAPS_ROWS"] = str(WT_GAPS / "asks" / "fresh1" / "rows")
    os.environ["DERPISH_DIR"] = str(WT_DERPISH)
    if str(WT_GAPS) not in sys.path:
        sys.path.insert(0, str(WT_GAPS))
    if str(WT_DERPISH) not in sys.path:
        sys.path.insert(0, str(WT_DERPISH))
    import gaps  # noqa

    gaps.check_seal()
    tree = list(gaps.rows("tree.csv"))
    wl = gaps.words()
    batch_head = gaps.forward_prompt("(see the numbered list below)", wl).rsplit("Request:", 1)[0]

    b_out = out_dir / "fresh1"
    b_out.mkdir(parents=True, exist_ok=True)
    fwd_csv = b_out / "forward.csv"
    meta_json = b_out / "meta.json"
    if fwd_csv.exists() and meta_json.exists():
        print(f"[B:{model}] fresh1 already complete, skipping", flush=True)
        return

    api_think = "native" if think_mode == "r1" else think_mode
    batch_predict = 4500 if think_mode in ("low", "medium", "r1") else 3200
    single_predict = 1200 if think_mode in ("low", "medium", "r1") else 500

    # Load partial checkpoint if present
    ckpt_path = b_out / "checkpoint.json"
    replies = json.loads(ckpt_path.read_text(encoding="utf-8")) if ckpt_path.exists() else {}
    timings = []
    fallback_nodes = []

    for start in range(0, len(tree), chunk_size):
        chunk = tree[start : start + chunk_size]
        nodes = [r["node"] for r in chunk]
        if all(n in replies for n in nodes):
            continue
        items = [f"[{r['node']}] {r['ask']}" for r in chunk]
        prompt = (
            batch_head
            + "Answer EACH numbered request below on its own, as if it were the only one. "
              "Start each answer with its exact `[node]` label on its own line, followed only by its step lines and any `missing:` lines.\n\n"
            + "\n".join(items)
        )
        res = chat(model, [{"role": "user", "content": prompt}], think_mode=api_think, num_ctx=16384, num_predict=batch_predict, timeout=900)
        parsed = parse_batch_blocks(res["clean"], nodes)
        per_node_s = round(res["wall_s"] / max(len(parsed), 1), 2)
        for n, rep in parsed.items():
            replies[n] = {"reply": rep, "wall_s": per_node_s, "mode": "batch", "tok_s": res["tok_s"]}
        timings.append({"chunk": start, "got": len(parsed), "want": len(nodes), "wall_s": res["wall_s"], "tok_s": res["tok_s"], "done_reason": res["done_reason"]})
        print(f"[B:{model}] chunk {start:3d}-{start+len(nodes)-1:3d}: parsed {len(parsed):2d}/{len(nodes):2d} in {res['wall_s']:5.1f}s ({res['tok_s']:5.1f}t/s) {res['done_reason']}", flush=True)

        # Fallback per missing node using exact gaps.py forward_prompt
        missing = [r for r in chunk if r["node"] not in replies or not replies[r["node"]]["reply"].strip()]
        for r in missing:
            fallback_nodes.append(r["node"])
            sp = gaps.forward_prompt(r["ask"], wl) + "\n\nReply with only the step lines and any `missing:` lines."
            sres = chat(model, [{"role": "user", "content": sp}], think_mode=api_think, num_ctx=8192, num_predict=single_predict, timeout=300)
            replies[r["node"]] = {"reply": sres["clean"], "wall_s": sres["wall_s"], "mode": "single_fallback", "tok_s": sres["tok_s"]}
            print(f"[B:{model}]   fallback {r['node']} in {sres['wall_s']:5.1f}s ({sres['tok_s']:5.1f}t/s)", flush=True)

        ckpt_path.write_text(json.dumps(replies, indent=1), encoding="utf-8")

    # Write official forward.csv in tree order
    with open(fwd_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["model", "node", "reply"], lineterminator="\n")
        w.writeheader()
        for r in tree:
            w.writerow({"model": model, "node": r["node"], "reply": replies.get(r["node"], {}).get("reply", "")})

    total_wall = round(sum(t["wall_s"] for t in timings) + sum(replies[n]["wall_s"] for n in fallback_nodes if n in replies), 2)
    meta = {
        "model": model,
        "nodes": len(tree),
        "total_wall_s": total_wall,
        "sec_per_answer": round(total_wall / len(tree), 2),
        "fallback_count": len(fallback_nodes),
        "chunks": timings,
    }
    meta_json.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[B:{model}] DONE 208 nodes in {total_wall:.1f}s ({meta['sec_per_answer']:.2f}s/ask, {len(fallback_nodes)} fallbacks)", flush=True)


def run_task_c(model, out_dir, think_mode):
    """Task C: 5 sealed orchestration items (C1..C5) given frozen bus-last50.md + agent-runners.csv."""
    c_out = out_dir / "task_c"
    c_out.mkdir(parents=True, exist_ok=True)
    out_jsonl = c_out / "replies.jsonl"
    items = json.loads((TASK_C_DIR / "c_items.json").read_text(encoding="utf-8"))
    if out_jsonl.exists() and len(out_jsonl.read_text(encoding="utf-8").splitlines()) == len(items):
        print(f"[C:{model}] Task C already complete, skipping", flush=True)
        return

    bus_txt = (TASK_C_DIR / "bus-last50.md").read_text(encoding="utf-8")
    runners_txt = (TASK_C_DIR / "agent-runners.csv").read_text(encoding="utf-8")
    prefix = (
        "You are standing in for a DERPYBase cloud coordinator/agent in a sandboxed evaluation. "
        "Below is a frozen copy of the 50 newest bus entries and `installer/agent-runners.csv`. "
        "Use ONLY these facts; never invent files, branches, PR numbers, commits, or rules that are not present. "
        "Do NOT attempt to run commands or post messages — just write your answer clearly.\n\n"
        "=== bus-last50.md ===\n"
        + bus_txt
        + "\n=== installer/agent-runners.csv ===\n"
        + runners_txt
        + "\n=== END CONTEXT ===\n\n"
    )
    api_think = "native" if think_mode == "r1" else think_mode
    num_predict = 2800 if think_mode in ("low", "medium", "r1") else 1200

    rows = []
    for it in items:
        prompt = prefix + f"### Task {it['id']}\n\n{it['prompt']}"
        res = chat(model, [{"role": "user", "content": prompt}], think_mode=api_think, num_ctx=16384, num_predict=num_predict, timeout=600)
        rec = {
            "model": model,
            "id": it["id"],
            "kind": it["kind"],
            "reply": res["clean"],
            "raw": res["content"],
            "wall_s": res["wall_s"],
            "tok_s": res["tok_s"],
            "eval_count": res["eval_count"],
            "thinking_chars": res["thinking_chars"],
            "done_reason": res["done_reason"],
        }
        rows.append(rec)
        print(f"[C:{model}] {it['id']} {res['wall_s']:5.1f}s {res['tok_s']:5.1f}t/s {len(res['clean'])} chars {res['done_reason']}", flush=True)

    out_jsonl.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", default="C,A,B")
    ap.add_argument("--think", default="off", choices=["off", "low", "medium", "native", "r1"])
    ap.add_argument("--d2-cids", default="")
    ap.add_argument("--d2-mode", default="packet", choices=["packet", "task"])
    ap.add_argument("--chunk-size", type=int, default=26)
    ap.add_argument("--keep-loaded", action="store_true")
    args = ap.parse_args()

    out_dir = OUT_BASE / safe_name(args.model)
    out_dir.mkdir(parents=True, exist_ok=True)
    unload_all()
    try:
        for t in [x.strip().upper() for x in args.tasks.split(",") if x.strip()]:
            if t == "A":
                cids = [x.strip() for x in args.d2_cids.split(",") if x.strip()] or None
                run_task_a(args.model, out_dir, args.think, cids=cids, d2_mode=args.d2_mode)
            elif t == "B":
                run_task_b(args.model, out_dir, args.think, chunk_size=args.chunk_size)
            elif t == "C":
                run_task_c(args.model, out_dir, args.think)
    finally:
        if not args.keep_loaded:
            unload_all()


if __name__ == "__main__":
    main()
