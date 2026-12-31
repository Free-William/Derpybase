#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Who gets the video card: Studio, a local AI (Ollama), or the rest of the PC.

Data first: the modes, the signals, the decision table, what each mode does to the local AI and to Studio are rows
(rows/*.csv here, and semantic-layer/ux/engines/rows/share.csv for Studio). This file reads the machine, runs the
table (the same little language card.js reads; test_gpushare.py checks the two agree on rows/cases.csv) and, only
with --yes, asks Ollama to load or unload. Everything it does can be undone by the next request to the model.

  python gpushare.py status                      what the card holds now, and the mode the rows pick
  python gpushare.py decide --set ai_wanted=1    the mode for given signals (no probing)
  python gpushare.py plan [--set ...]            what each side would do in that mode
  python gpushare.py apply --yes [--model NAME]  do the local AI's half (Ollama), print Studio's ?card=MODE
  python gpushare.py watch [--yes]               status every policy poll_s seconds; applies only on a change
"""
import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SHARE = os.path.join(ROOT, "semantic-layer", "ux", "engines", "rows", "share.csv")
OPS = {"=": lambda a, b: a == b, "!=": lambda a, b: a != b, ">=": lambda a, b: a >= b,
       "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, "<": lambda a, b: a < b}
NUM = re.compile(r"^-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$")   # card.js has the same pattern


def read(name, folder=None):
    with open(os.path.join(folder or os.path.join(HERE, "rows"), name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def rows():
    R = {n[:-4]: read(n) for n in sorted(os.listdir(os.path.join(HERE, "rows"))) if n.endswith(".csv")}
    R["share"] = read(os.path.basename(SHARE), os.path.dirname(SHARE))
    return R


def pol(R, key, default=None):
    for p in R["policy"]:
        if p["id"] == key:
            return p["value"]
    return default


# ---------------------------------------------------------------- the little language (twin of card.js)
def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def value(tok, env):
    return float(tok) if NUM.match(tok) else num(env.get(tok, 0))


def formula(f, env):
    t = str(f).split()
    if not t or len(t) % 2 == 0 or not all(re.match(r"^[\w.-]+$", x) for x in t[::2]) or not all(x in ("+", "-") for x in t[1::2]):
        raise ValueError("bad formula " + str(f))
    v = value(t[0], env)
    for i in range(1, len(t) - 1, 2):
        if t[i] == "+":
            v += value(t[i + 1], env)
        elif t[i] == "-":
            v -= value(t[i + 1], env)
        else:
            raise ValueError("bad formula " + f)
    return v


def term(s, env):
    m = re.match(r"^(\w+)\s*(>=|<=|!=|=|>|<)\s*(\S+)$", s.strip())
    if not m:
        raise ValueError("bad term " + s)
    return OPS[m.group(2)](value(m.group(1), env), value(m.group(3), env))


def decide(R, signals):
    env = {p["id"]: float(p["value"]) for p in R["policy"] if NUM.match(p["value"])}
    env.update({k: num(v) for k, v in signals.items()})
    for d in R["derived"]:
        env[d["id"]] = formula(d["formula"], env)
    for r in sorted(R["rules"], key=lambda r: num(r["order"])):
        w = (r["when"] or "").strip()
        if not w or all(term(t, env) for t in re.split(r"\s+and\s+", w)):
            return {"mode": r["mode"], "rule": r["order"], "why": r["why"], "env": env}
    return {"mode": None, "rule": None, "why": "no rule matched", "env": env}


# ---------------------------------------------------------------- probes
def sh(cmd):
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0   # no console flash under pythonw
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10, creationflags=flags).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def ollama(R, path, body=None):
    url = pol(R, "ollama_url", "http://127.0.0.1:11434").rstrip("/") + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # local only: never through a proxy
    with opener.open(req, timeout=120 if body else 5) as r:
        return json.loads(r.read().decode() or "{}")


def probe(R, args):
    s = {"gpu_present": 0, "vram_total_mb": 0, "vram_used_mb": 0, "ai_vram_mb": 0, "ai_loaded": 0, "ai_wanted": 0,
         "ai_need_mb": 0, "heavy_app": 0, "outside_ai": 0, "studio_heavy": 0}
    seen = {"gpu": "", "models": [], "heavy": [], "notes": []}
    if shutil.which("nvidia-smi"):
        out = sh(["nvidia-smi", "--query-gpu=name,memory.total,memory.used", "--format=csv,noheader,nounits"]).strip()
        if out:
            name, tot, used = [x.strip() for x in out.splitlines()[0].split(",")[:3]]
            s.update(gpu_present=1, vram_total_mb=num(tot), vram_used_mb=num(used))
            seen["gpu"] = name
    try:
        ps = ollama(R, "/api/ps").get("models", [])
        for m in ps:
            seen["models"].append({"name": m.get("name"), "size_mb": round(num(m.get("size")) / 2**20),
                                   "vram_mb": round(num(m.get("size_vram")) / 2**20), "expires_at": m.get("expires_at")})
        s["ai_loaded"] = len(ps)
        s["ai_vram_mb"] = sum(x["vram_mb"] for x in seen["models"])
        s["ai_need_mb"] = max([x["size_mb"] for x in seen["models"]] or [0])
    except OSError:
        pass
    procs = (sh(["tasklist", "/fo", "csv", "/nh"]) if os.name == "nt" else sh(["ps", "-eo", "comm"])).lower()
    for h in R["heavy-apps"]:
        if any(re.search(r"(^|[\\/\",])" + re.escape(p) + r"(\.exe)?([\",]|$)", procs, re.M) for p in h["pattern"].split("|")):
            seen["heavy"].append(h["label"])
    s["heavy_app"] = 1 if seen["heavy"] else 0
    # Ollama unloads a model after its keep_alive (5 minutes by default), so a loaded model was asked for recently and
    # counts as wanted, unless an outside AI runs the show (--outside on); --ai on/off overrides both
    s["ai_wanted"] = 1 if s["ai_loaded"] and args.outside != "on" else 0
    if args.vram:
        s.update(gpu_present=1, vram_total_mb=args.vram)
    sizes = {r["model"]: r for r in R["sizes"]}
    if args.model:
        s["ai_wanted"] = 1
        need = num(sizes.get(args.model, {}).get("size_mb")) or next((x["size_mb"] for x in seen["models"] if x["name"] == args.model), 0)
        if not need:   # not in rows/sizes.csv and not loaded: ask Ollama what it has on disk
            try:
                need = next((round(num(m.get("size")) / 2**20) for m in ollama(R, "/api/tags").get("models", []) if m.get("name") == args.model), 0)
            except OSError:
                need = 0
        if not need:   # still unknown: assume it fills the card, so nothing claims the room it may need
            need = s["vram_total_mb"]
            seen["notes"].append("size of %s unknown: counted as the whole card" % args.model)
        s["ai_need_mb"] = need
    for flag, key in (("ai", "ai_wanted"), ("heavy", "heavy_app"), ("outside", "outside_ai"), ("studio_heavy", "studio_heavy"), ("gpu", "gpu_present")):
        v = getattr(args, flag, None)
        if v is not None:
            s[key] = 1 if v == "on" else 0
    return s, seen


def sets(args):
    out = {}
    for kv in args.set or []:
        k, _, v = kv.partition("=")
        out[k.strip()] = num(v)
    return out


# ---------------------------------------------------------------- what each side does
def plan(R, mode, model=None):
    ai = next(r for r in R["local-ai"] if r["mode"] == mode)
    st = next(r for r in R["share"] if r["mode"] == mode)
    m = next(r for r in R["modes"] if r["id"] == mode)
    keep = ai["keep_alive"]
    if keep.startswith("policy:"):
        keep = pol(R, keep[7:])
    pick = model
    if model and ai["prefer_model"] == "smaller":
        pick = next((r["smaller"] for r in R["sizes"] if r["model"] == model and r["smaller"]), model)
    return {"mode": mode, "label": m["label"], "local_ai": {"action": ai["action"], "num_gpu": ai["num_gpu"], "keep_alive": keep, "model": pick, "why": ai["why"]},
            "studio": {"param": "?card=" + mode, "set_aside": st["set_aside"], "power_preference": st["power_preference"], "gpu_light": st["gpu_light"], "why": st["why"]}}


def apply(R, p, loaded):
    a, done = p["local_ai"], []
    if a["action"] in ("unload", "unload_idle"):
        for m in loaded:
            ollama(R, "/api/generate", {"model": m["name"], "keep_alive": 0})
            done.append("unloaded " + m["name"])
    elif a["action"] == "load_cpu":
        for m in loaded:   # anything already on the card comes off first, model named or not
            if m["vram_mb"] > 0:
                ollama(R, "/api/generate", {"model": m["name"], "keep_alive": 0})
                done.append("unloaded " + m["name"] + " from the card")
        if a["model"]:
            ollama(R, "/api/generate", {"model": a["model"], "keep_alive": a["keep_alive"], "options": {"num_gpu": int(num(a["num_gpu"]))}})
            done.append("loaded %s on the CPU (num_gpu 0)" % a["model"])
    return done


def show(s, seen, d, p):
    print("card:   %s" % (seen["gpu"] or "none found"), "%d of %d MB used" % (s["vram_used_mb"], s["vram_total_mb"]) if s["gpu_present"] else "")
    print("local:  %s" % (", ".join("%s (%d MB on card)" % (m["name"], m["vram_mb"]) for m in seen["models"]) or "no model loaded"))
    if seen["heavy"]:
        print("heavy:  " + ", ".join(seen["heavy"]))
    for n in seen.get("notes", []):
        print("note:   " + n)
    print("mode:   %s  (rule %s: %s)" % (p["label"], d["rule"], d["why"]))
    a = p["local_ai"]
    words = {"leave": "stays where it is", "unload": "unload every local model", "unload_idle": "unload idle local models",
             "load_cpu": ("load %s on the CPU (num_gpu 0)" % a["model"]) if a["model"] else "runs on the CPU when asked (num_gpu 0)"}
    print("AI:     " + words.get(a["action"], a["action"]))
    print("Studio: open with %s  (%s)" % (p["studio"]["param"], p["studio"]["why"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["status", "decide", "plan", "apply", "watch"])
    ap.add_argument("--set", action="append", help="signal=value (decide/plan only; no probing)")
    ap.add_argument("--model", help="the local model someone wants now (counts as ai on)")
    for f in ("ai", "heavy", "outside", "studio_heavy", "gpu"):
        ap.add_argument("--" + f.replace("_", "-"), dest=f, choices=["on", "off"])
    ap.add_argument("--vram", type=float, help="the card's memory in MB, where nvidia-smi isn't there (AMD, Intel)")
    ap.add_argument("--yes", action="store_true", help="really ask Ollama to load or unload")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    R = rows()
    if args.cmd in ("decide", "plan"):
        d = decide(R, sets(args))
        out = d if args.cmd == "decide" else plan(R, d["mode"], args.model)
        print(json.dumps(out if args.json or args.cmd == "plan" else {"mode": d["mode"], "rule": d["rule"], "why": d["why"]}, indent=1))
        return 0
    last = None
    while True:
        s, seen = probe(R, args)
        d = decide(R, s)
        # no --model: the model already loaded (the biggest) is the one to move or shrink
        model = args.model or max(seen["models"], key=lambda m: m["size_mb"], default={}).get("name")
        p = plan(R, d["mode"], model)
        if args.json:
            print(json.dumps({"signals": s, "seen": seen, "decision": {k: d[k] for k in ("mode", "rule", "why")}, "plan": p}, indent=1))
        elif d["mode"] != last:
            show(s, seen, d, p)
        if args.cmd in ("apply", "watch") and d["mode"] != last:
            if args.yes:
                for line in apply(R, p, seen["models"]):
                    print("done:   " + line)
            else:
                print("(dry run: add --yes to load or unload)")
        if args.cmd != "watch":
            return 0
        last = d["mode"]
        time.sleep(num(pol(R, "poll_s", 15)))


if __name__ == "__main__":
    sys.exit(main())
