import json, sys, time, urllib.request, urllib.error

URL = "http://localhost:11434"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

CANDIDATES = [
    "qwen3.5:122b-a10b",
    "gpt-oss:120b",
    "nemotron-3.5-super:120b",
    "qwen3-next:80b",
    "llama3.3:70b",
    "deepseek-r1:70b",
    "gemma4:31b-it-q8_0",
    "gemma4:31b",
    "qwen3.6:35b-a3b",
    "qwen3.8:27b",
    "gemma4:26b",
    "flint:40b",
    "olmo-3:32b",
    "d3:27b",
    "granite4.2:30b",
    "mistral-small:24b",
    "gpt-oss:20b",
    "qwen3.5:9b",
]

def post(path, payload, timeout=180):
    req = urllib.request.Request(
        URL + path,
        json.dumps(payload).encode("utf-8"),
        {"Content-Type": "application/json"},
    )
    with OPENER.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def unload(model):
    try:
        post("/api/generate", {"model": model, "keep_alive": 0}, timeout=30)
    except Exception:
        pass

def ps():
    try:
        with OPENER.open(URL + "/api/ps", timeout=10) as r:
            return json.loads(r.read().decode("utf-8")).get("models", [])
    except Exception:
        return []

results = []
for m in CANDIDATES:
    t0 = time.time()
    payload = {
        "model": m,
        "messages": [{"role": "user", "content": "Reply with exactly: {\"ok\": true, \"n\": 42}"}],
        "stream": False,
        "keep_alive": "2m",
        "options": {"temperature": 0, "seed": 1, "num_ctx": 8192, "num_predict": 64},
    }
    if m.startswith(("qwen3.5", "qwen3.6", "qwen3.8", "gemma4", "d3", "nemotron")):
        payload["think"] = False
    elif "oss" in m:
        payload["think"] = "low"
    try:
        r = post("/api/chat", payload, timeout=240)
        dt = time.time() - t0
        loaded = ps()
        vram_gb = round(loaded[0].get("size_vram", 0) / 1024**3, 2) if loaded else -1
        size_gb = round(loaded[0].get("size", 0) / 1024**3, 2) if loaded else -1
        ec = r.get("eval_count", 0)
        ed = r.get("eval_duration", 1) / 1e9
        pc = r.get("prompt_eval_count", 0)
        pd = r.get("prompt_eval_duration", 1) / 1e9
        tps = round(ec / ed, 1) if ed > 0 else 0
        ptps = round(pc / pd, 1) if pd > 0 else 0
        msg = r.get("message", {})
        txt = (msg.get("content") or "").replace("\n", " ")[:60]
        thk = len(msg.get("thinking") or "")
        row = {"model": m, "fits": True, "wall_s": round(dt, 1), "tok_s": tps, "prompt_tok_s": ptps,
               "size_gb": size_gb, "vram_gb": vram_gb, "think_chars": thk, "reply": txt}
        print(f"OK   {m:26s} wall={dt:5.1f}s  gen={tps:5.1f} t/s  prompt={ptps:6.1f} t/s  mem={size_gb:5.1f}G (vram={vram_gb:5.1f}G)  thk={thk:3d}  {txt}", flush=True)
    except Exception as e:
        dt = time.time() - t0
        err = str(e)
        if hasattr(e, "read"):
            try:
                err += " " + e.read().decode("utf-8", "ignore")[:120]
            except Exception:
                pass
        row = {"model": m, "fits": False, "wall_s": round(dt, 1), "error": err[:200]}
        print(f"FAIL {m:26s} wall={dt:5.1f}s  {err[:120]}", flush=True)
    results.append(row)
    unload(m)
    time.sleep(1)

with open(r".sandbox\standin-derpy\probe_results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)
print("DONE", len(results))
