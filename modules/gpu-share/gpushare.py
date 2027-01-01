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
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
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
    if isinstance(x, bool):
        return 1.0 if x else 0.0
    if isinstance(x, (int, float)):
        v = float(x)
        return v if math.isfinite(v) else 0.0
    if isinstance(x, str):
        s = x.strip()
        if not NUM.fullmatch(s):
            return 0.0
        v = float(s)
        return v if math.isfinite(v) else 0.0
    return 0.0


def value(tok, env):
    return num(tok) if NUM.fullmatch(tok) else num(env.get(tok, 0))


def formula(f, env):
    t = str(f).strip().split()
    if not t or len(t) % 2 == 0 or not all(re.fullmatch(r"[A-Za-z0-9_.-]+", x) for x in t[::2]) or not all(x in ("+", "-") for x in t[1::2]):
        raise ValueError("bad formula " + str(f))
    v = value(t[0], env)
    for i in range(1, len(t) - 1, 2):
        if t[i] == "+":
            v += value(t[i + 1], env)
        elif t[i] == "-":
            v -= value(t[i + 1], env)
        else:
            raise ValueError("bad formula " + f)
    return v if math.isfinite(v) else 0.0


def term(s, env):
    m = re.fullmatch(r"([A-Za-z0-9_]+)\s*(>=|<=|!=|=|>|<)\s*(\S+)", str(s).strip())
    if not m:
        raise ValueError("bad term " + str(s))
    return OPS[m.group(2)](value(m.group(1), env), value(m.group(3), env))


def decide(R, signals):
    env = {p["id"]: num(p["value"]) for p in R["policy"] if isinstance(p.get("value"), str) and NUM.fullmatch(p["value"].strip())}
    env.update({k: num(v) for k, v in (signals or {}).items()})
    for d in R["derived"]:
        env[d["id"]] = formula(d["formula"], env)
    for r in sorted(R["rules"], key=lambda r: num(r["order"])):
        w = (r["when"] or "").strip()
        if not w or all(term(t, env) for t in re.split(r"\s+and\s+", w)):
            return {"mode": r["mode"], "rule": r["order"], "why": r["why"], "env": env}
    return {"mode": None, "rule": None, "why": "no rule matched", "env": env}


# ---------------------------------------------------------------- probes
def _norm_model(name):
    s = str(name or "").strip()
    return s[:-7] if s.endswith(":latest") else s


def sh(cmd):
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0   # no console flash under pythonw
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10, creationflags=flags)
        return res.stdout if res.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _validate_ollama_url(raw):
    s = str(raw or "").strip()
    u = urllib.parse.urlparse(s)
    if u.scheme not in ("http", "https") or (u.hostname or "").lower() not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("ollama_url must be local http(s) loopback: " + repr(raw))
    return s.rstrip("/")


def ollama(R, path, body=None):
    base = _validate_ollama_url(pol(R, "ollama_url", "http://127.0.0.1:11434"))
    url = base + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # local only: never through a proxy
    with opener.open(req, timeout=120 if body else 5) as r:
        return json.loads(r.read().decode() or "{}")


def _parse_nvidia_smi(out):
    gpus = []
    for line in (out or "").splitlines():
        parts = line.rsplit(",", 2)
        if len(parts) != 3:
            continue
        name, tot_s, used_s = (x.strip() for x in parts)
        if not NUM.fullmatch(tot_s):
            continue
        tot = num(tot_s)
        if tot <= 0:
            continue
        used = max(0.0, num(used_s)) if NUM.fullmatch(used_s) else 0.0
        gpus.append((name, tot, used))
    return gpus


def _proc_names(raw, is_nt):
    names = []
    if is_nt:
        for row in csv.reader(io.StringIO(raw or "")):
            if not row:
                continue
            img = row[0].strip().lower()
            if not img or img.startswith("info:"):
                continue
            names.append(img[:-4] if img.endswith(".exe") else img)
    else:
        for line in (raw or "").splitlines():
            p = os.path.basename(line.strip()).lower()
            if p:
                names.append(p[:-4] if p.endswith(".exe") else p)
    return names


def probe(R, args):
    if args.vram is not None:
        if not isinstance(args.vram, (int, float)) or isinstance(args.vram, bool) or not math.isfinite(args.vram) or args.vram <= 0:
            raise ValueError("vram must be a positive finite number: " + repr(args.vram))
    s = {"gpu_present": 0, "vram_total_mb": 0, "vram_used_mb": 0, "ai_vram_mb": 0, "ai_loaded": 0, "ai_wanted": 0,
         "ai_need_mb": 0, "heavy_app": 0, "outside_ai": 0, "studio_heavy": 0}
    seen = {"gpu": "", "models": [], "heavy": [], "notes": []}
    if shutil.which("nvidia-smi"):
        out = sh(["nvidia-smi", "--query-gpu=name,memory.total,memory.used", "--format=csv,noheader,nounits"]).strip()
        gpus = _parse_nvidia_smi(out)
        if gpus:
            name, tot, used = max(gpus, key=lambda g: g[1])
            s.update(gpu_present=1, vram_total_mb=tot, vram_used_mb=used)
            seen["gpu"] = name
            if len(gpus) > 1:
                seen["notes"].append("%d GPUs found; sized from largest (%s, %d MB)" % (len(gpus), name, tot))
    try:
        resp = ollama(R, "/api/ps")
        ps = resp.get("models", []) if isinstance(resp, dict) else []
        if not isinstance(ps, list):
            ps = []
        for m in ps:
            if not isinstance(m, dict):
                continue
            seen["models"].append({"name": m.get("name"), "size_mb": round(max(0.0, num(m.get("size"))) / 2**20),
                                   "vram_mb": round(max(0.0, num(m.get("size_vram"))) / 2**20), "expires_at": m.get("expires_at")})
        s["ai_loaded"] = len(seen["models"])
        s["ai_vram_mb"] = sum(x["vram_mb"] for x in seen["models"])
        s["ai_need_mb"] = sum(max(x["size_mb"], x["vram_mb"]) for x in seen["models"])
    except (OSError, ValueError, TypeError):
        pass
    if not s["gpu_present"] and s["ai_vram_mb"] > 0 and args.gpu != "off":
        s["gpu_present"] = 1
        seen["notes"].append("GPU inferred from Ollama VRAM usage (%d MB); pass --vram MB for exact card size" % s["ai_vram_mb"])
    raw_procs = sh(["tasklist", "/fo", "csv", "/nh"]) if os.name == "nt" else sh(["ps", "-eo", "comm"])
    pnames = _proc_names(raw_procs, os.name == "nt")
    for h in R["heavy-apps"]:
        pats = [p.strip().lower() for p in h["pattern"].split("|") if p.strip()]
        if any(pn == pat for pn in pnames for pat in pats):
            seen["heavy"].append(h["label"])
    s["heavy_app"] = 1 if seen["heavy"] else 0
    # Ollama unloads a model after its keep_alive (5 minutes by default), so a loaded model was asked for recently and
    # counts as wanted, unless an outside AI runs the show (--outside on); --ai on/off overrides both
    s["ai_wanted"] = 1 if s["ai_loaded"] and args.outside != "on" else 0
    if args.vram is not None:
        s.update(gpu_present=1, vram_total_mb=float(args.vram))
    sizes = {_norm_model(r["model"]): r for r in R["sizes"]}
    if args.model:
        s["ai_wanted"] = 1
        target_norm = _norm_model(args.model)
        sizes_need = num(sizes.get(target_norm, {}).get("size_mb"))
        target_measured = sum(max(x["size_mb"], x["vram_mb"]) for x in seen["models"] if _norm_model(x["name"]) == target_norm)
        need = max(sizes_need, target_measured)
        if sizes_need and target_measured > sizes_need:
            seen["notes"].append("%s currently uses %d MB (above %d MB in sizes.csv); sized from live usage" % (args.model, target_measured, sizes_need))
        if not need:   # not in rows/sizes.csv and not loaded: ask Ollama what it has on disk
            try:
                tags_resp = ollama(R, "/api/tags")
                tags = tags_resp.get("models", []) if isinstance(tags_resp, dict) else []
                need = next((round(max(0.0, num(m.get("size"))) / 2**20) for m in tags if isinstance(m, dict) and _norm_model(m.get("name")) == target_norm), 0)
            except (OSError, ValueError, TypeError):
                need = 0
        if not need:   # still unknown: assume it fills the card, so nothing claims the room it may need
            need = s["vram_total_mb"]
            seen["notes"].append("size of %s unknown: counted as the whole card" % args.model)
        other_vram = sum(x["vram_mb"] for x in seen["models"] if _norm_model(x["name"]) != target_norm)
        s["ai_need_mb"] = need + other_vram
    if s["vram_total_mb"] > 0 and s["vram_used_mb"] > 0:
        other_used = max(0.0, s["vram_used_mb"] - s["ai_vram_mb"])
        base_desk = num(pol(R, "desktop_mb", 1024))
        if other_used > base_desk:
            s["desktop_mb"] = other_used
            seen["notes"].append("other GPU usage (%d MB) exceeds policy desktop_mb (%d MB)" % (other_used, base_desk))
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
def plan(R, mode, model=None, ai_wanted=None):
    ai = next((r for r in R["local-ai"] if r["mode"] == mode), None)
    st = next((r for r in R["share"] if r["mode"] == mode), None)
    m = next((r for r in R["modes"] if r["id"] == mode), None)
    if not (ai and st and m):
        raise ValueError("unknown mode " + repr(mode))
    action = ai["action"]
    keep = ai["keep_alive"]
    if keep.startswith("policy:"):
        keep = pol(R, keep[7:])
    pick = model
    if mode == "cpu_only" and ai_wanted is False:
        action, keep, pick = "unload", "0", None
    elif model and ai["prefer_model"] == "smaller":
        norm = _norm_model(model)
        pick = next((r["smaller"] for r in R["sizes"] if _norm_model(r["model"]) == norm and r["smaller"]), model)
    return {"mode": mode, "label": m["label"],
            "local_ai": {"action": action, "num_gpu": ai["num_gpu"], "keep_alive": keep, "model": pick,
                         "release_cpu": ai.get("release_cpu", "no"), "why": ai["why"]},
            "studio": {"param": "?card=" + mode, "set_aside": st["set_aside"], "power_preference": st["power_preference"], "gpu_light": st["gpu_light"], "why": st["why"]}}


def apply(R, p, loaded):
    a, done = p["local_ai"], []
    if a["action"] in ("unload", "unload_idle"):
        for m in loaded:
            ollama(R, "/api/generate", {"model": m["name"], "keep_alive": 0})
            done.append("unloaded " + m["name"])
    elif a["action"] == "leave" and a.get("release_cpu") == "yes":
        for m in loaded:
            if num(m.get("size_mb", 0)) > 0 and num(m.get("vram_mb", 0)) <= 0:
                ollama(R, "/api/generate", {"model": m["name"], "keep_alive": 0})
                done.append("released CPU-pinned " + m["name"] + " back to GPU")
    elif a["action"] == "load_cpu":
        for m in loaded:   # anything already on the card comes off first, model named or not
            if num(m.get("vram_mb", 0)) > 0:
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
        s = sets(args)
        d = decide(R, s)
        out = d if args.cmd == "decide" else plan(R, d["mode"], args.model, ai_wanted=(bool(s["ai_wanted"]) if "ai_wanted" in s else None))
        print(json.dumps(out if args.json or args.cmd == "plan" else {"mode": d["mode"], "rule": d["rule"], "why": d["why"]}, indent=1))
        return 0
    last = None
    while True:
        s, seen = probe(R, args)
        d = decide(R, s)
        # no --model: when local AI is wanted, the biggest loaded model is the one to move or shrink
        model = args.model or (max(seen["models"], key=lambda m: m["size_mb"], default={}).get("name") if s["ai_wanted"] else None)
        p = plan(R, d["mode"], model, ai_wanted=bool(s["ai_wanted"]))
        if args.json:
            print(json.dumps({"signals": s, "seen": seen, "decision": {k: d[k] for k in ("mode", "rule", "why")}, "plan": p}, indent=1))
        elif d["mode"] != last:
            show(s, seen, d, p)
        applied_ok = True
        if args.cmd in ("apply", "watch") and d["mode"] != last:
            if args.yes:
                try:
                    for line in apply(R, p, seen["models"]):
                        print("done:   " + line)
                except (OSError, ValueError) as exc:
                    applied_ok = False
                    print("error:  " + str(exc), file=sys.stderr)
                    if args.cmd != "watch":
                        return 1
            else:
                print("(dry run: add --yes to load or unload)")
        if args.cmd != "watch":
            return 0
        if applied_ok:
            last = d["mode"]
        time.sleep(max(1.0, num(pol(R, "poll_s", 15))))


if __name__ == "__main__":
    sys.exit(main())
