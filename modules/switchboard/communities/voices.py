# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Community voices: one member of each community speaks for it on the team's link, running on the strongest
computer its person has, and takes part in the work at the points the rows name.

rows/voices.csv        who speaks for each community, and which model they use at each size of computer (min_gb):
                       the biggest rung that fits the computer's memory and is installed wins
rows/voice-rules.csv   the house rules every voice is given, and the fixes applied to what it says (a voice's view
                       is never labelled a review)
rows/voice-duties.csv  when a voice speaks: addressed by name, a review, a job list, a result, someone stuck, a
                       daily status and a weekly connection. A pattern, an ask, a daily cap and where it goes

The computer: every linked computer reports its memory and whether it has Ollama as a memory row on the link
(mem:<writer>/voices). The voices run on the one with the most memory that has Ollama, unless config names one.
Nothing here downloads a model by itself: `derpy voices --pull` does, when a person (or an agent with their yes)
asks for it. Until then each voice uses the biggest rung already installed, down to its everyday model.

  python voices.py check                 the rows' own rules (also part of communities.py check, C13 and C14)
  python voices.py plan --ram 128        which model each voice would use on a computer that size
  python voices.py batch OUT.csv BOX...  the rows our human publishes so a computer's writer may speak for the
                                         five communities (speaks_for); without them the voices still talk, unsigned
Standard library only.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
VOICED = ("hearth", "kite", "lantern", "orchard", "workshop")   # the five; the Green is the square they meet in
FIT = 0.7         # a model fits a computer at 70% of the rung's memory (12-08: 81 GB on DERPY's 120 GB failed on the GPU)
BIG = 96          # a rung at or over this needs a big computer (our human's 128 GB box); every voice has one
OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")   # a sandboxed run gets host.docker.internal
FIRST_LOOK = 6 * 3600   # on a computer's first look, older messages are history (as for the agents)


def read(name, root=ROWS):
    with open(os.path.join(root, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load(root=ROWS):
    return {"voices": read("voices.csv", root), "duties": read("voice-duties.csv", root),
            "rules": read("voice-rules.csv", root), "grounding": read("voice-grounding.csv", root),
            "roster": read("roster.csv", root), "self": read("self.csv", root), "workflow": read("workflow.csv", root),
            # Hearth interprets for a home with no speaker here (interpret.py)
            "homes": read("homes.csv", root), "profiles": read("profiles.csv", root),
            "interpreting": read("interpreting.csv", root), "grid": read("voice-grid.csv", root),
            "tellapart": read("tell-apart.csv", root), "systems": read("game-systems.csv", root),
            "archetypes": read("archetypes.csv", root)}


def speakers(d):
    """{community: {speaker, name, community_name, rungs (biggest first), member (its roster row)}}"""
    out = {}
    for v in d["voices"]:
        s = out.setdefault(v["community"], {"speaker": v["speaker"], "community_name": v["community_name"],
                                            "rungs": []})
        s["rungs"].append(dict(v, min_gb=int(v["min_gb"])))
    for c, s in out.items():
        s["rungs"].sort(key=lambda r: -r["min_gb"])
        s["member"] = next((r for r in d["roster"] if r["community"] == c and r["id"] == s["speaker"]), None)
        s["name"] = (s["member"] or {}).get("name", s["speaker"].title())
    return out


def check(d):
    """Problems, as (rule, where, why). C13: the voices; C14: their duties."""
    out = []
    sp = speakers(d)
    for c in VOICED:
        s = sp.get(c)
        if not s:
            out.append(("C13", c, "no one speaks for it"))
            continue
        if len({r["speaker"] for r in d["voices"] if r["community"] == c}) != 1:
            out.append(("C13", c, "one voice per community, so everyone knows who speaks for it"))
        m = s["member"]
        if not m or m["kind"] != "resident":
            out.append(("C13", c, "its voice %r isn't one of its own residents" % s["speaker"]))
        elif m["status"] != "on-box":
            out.append(("C13", c, "its voice %r isn't on the box yet" % s["speaker"]))
        if not any(r["min_gb"] >= BIG for r in s["rungs"]):
            out.append(("C13", c, "no rung for the big computer (%d GB or more)" % BIG))
        if not any(r["min_gb"] == 0 for r in s["rungs"]):
            out.append(("C13", c, "no everyday rung (min_gb 0) for a small computer"))
        elif m and next(r for r in s["rungs"] if r["min_gb"] == 0)["model"] != m["behind"]:
            out.append(("C13", c, "the everyday rung is the voice's own model on the roster (%s)" % m["behind"]))
        for r in s["rungs"]:
            if r["min_gb"] and float(r.get("size_gb") or 0) > FIT * r["min_gb"]:
                out.append(("C13", "%s/%s" % (c, r["model"]), "at %s GB it doesn't fit a %d GB computer with room "
                            "to run" % (r["size_gb"], r["min_gb"])))
            if not (r.get("size_gb") or "").replace(".", "", 1).isdigit():
                out.append(("C13", "%s/%s" % (c, r["model"]), "a rung says its size on disk (size_gb)"))
            if not r["why"].strip():
                out.append(("C13", "%s/%s" % (c, r["model"]), "a rung says why this model"))
            if r["lane"] != "ship":
                out.append(("C13", "%s/%s" % (c, r["model"]), "a voice's words go into the work: lane ship"))
        if c == "kite" and not all(r["sees"] == "yes" for r in s["rungs"]):
            out.append(("C13", c, "Skye's voice speaks about pictures, so every rung sees them"))
    big = [s["rungs"][0] for s in sp.values() if s["rungs"]]
    if len({r["maker"] for r in big}) < 3:
        out.append(("C13", "voices", "the big rungs come from %d makers; needs 3 so no one maker's habit speaks "
                    "for everyone" % len({r["maker"] for r in big})))
    ids = set()
    for u in d["duties"]:
        if u["id"] in ids:
            out.append(("C14", u["id"], "listed twice"))
        ids.add(u["id"])
        if u["community"] != "all" and u["community"] not in VOICED:
            out.append(("C14", u["id"], "unknown community %r" % u["community"]))
        if u["when"] not in ("addressed", "message", "daily", "weekly"):
            out.append(("C14", u["id"], "when is addressed, message, daily or weekly"))
        if u["when"] == "message":
            try:
                re.compile(u["match"])
            except re.error as e:
                out.append(("C14", u["id"], "its pattern doesn't compile: %s" % e))
            if not u["match"].strip():
                out.append(("C14", u["id"], "a message duty says what it listens for"))
        if u["where"] not in ("bus", "status", "discussions"):
            out.append(("C14", u["id"], "where is bus, status or discussions"))
        if not (u["max_per_day"].isdigit() and int(u["max_per_day"]) >= 1):
            out.append(("C14", u["id"], "a duty has a daily cap, so a voice can't flood the link"))
        if u["when"] == "message" and "NOTHING" not in u["ask"]:
            out.append(("C14", u["id"], "a listening duty lets the voice say NOTHING"))
    for r in d.get("rules", []):
        if r.get("match"):
            try:
                re.compile(r["match"])
            except re.error as e:
                out.append(("C14", r["id"], "its fix doesn't compile: %s" % e))
    if not any(r.get("match") and re.search(r["match"], "review PR 12: looks fine") for r in d.get("rules", [])
               if not _bad(r["match"])):
        out.append(("C14", "voice-rules", "nothing stops a voice's words being taken for a review (review PR n:)"))
    gids, gcats = set(), set()
    for g in d.get("grounding", []):
        if g["id"] in gids:
            out.append(("C14", g["id"], "grounding rule listed twice"))
        gids.add(g["id"])
        gcats.add(g.get("category", ""))
        if g.get("kind") not in GROUNDING_KINDS:
            out.append(("C14", g["id"], "unknown grounding kind %r" % g.get("kind")))
        if g.get("action") not in ("verify", "forbid", "scrub"):
            out.append(("C14", g["id"], "grounding action is verify, forbid or scrub"))
        if not (g.get("why") or "").strip():
            out.append(("C14", g["id"], "a grounding rule says why"))
        if _bad(g.get("match", "")) or not (g.get("match") or "").strip():
            out.append(("C14", g["id"], "its grounding pattern doesn't compile"))
        if g.get("action") in ("verify", "forbid") and "{token}" not in (g.get("scrub") or ""):
            out.append(("C14", g["id"], "a verify or forbid rule gives a {token} scrub receipt"))
    for need in GROUNDING_NEEDED:
        if need not in gcats:
            out.append(("C14", "voice-grounding", "missing factual grounding category %s" % need))
    for c in VOICED:
        if not any(u["community"] == c and u["when"] == "message" for u in d["duties"]):
            out.append(("C14", c, "the voice has no part in the work, only answers when called"))
    return out


# ------------------------------------------------------------------------------------------- the computer

def memory_gb():
    """This computer's memory in GB, or 0 if it can't tell."""
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return round(m.ullTotalPhys / 2 ** 30)
        if os.path.exists("/proc/meminfo"):
            with open("/proc/meminfo") as fh:
                for line in fh:
                    if line.startswith("MemTotal:"):
                        return round(int(line.split()[1]) / 2 ** 20)
        import subprocess
        return round(int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout)
                     / 2 ** 30)
    except Exception:
        return 0


STATES = {"ready": "running", "no-models": "running, with no models", "warming": "starting up",
          "stopped": "not running", "unreachable": "not answering", "paused": "paused on purpose"}
STALE_H = 6   # a computer silent on the link this long isn't ticking, so it isn't speaking: its report places nothing
SEEN_H = 26   # the report is rewritten on change or once a day: an Ollama observation older than this is unknown


def in_container():
    """This check runs inside a container (a sandboxed wake), whose own loopback can't see the host's Ollama."""
    return os.path.exists("/.dockerenv") or os.path.exists("/run/.containerenv")


def ollama_probe(base=OLLAMA, timeout=3):
    """(state, models or None, detail), one of STATES. 12-09: Ollama wasn't running on DERPY and the link only knew
    yes or no, so a stopped Ollama, one still starting at sign-in and one with no models all looked alike."""
    import socket
    import urllib.error
    try:
        with urllib.request.urlopen(base + "/api/tags", timeout=timeout) as r:
            models = {m["name"] for m in json.load(r).get("models", [])}
        return ("ready" if models else "no-models"), models, "%d models" % len(models)
    except urllib.error.HTTPError as e:                  # 5xx: listening, not serving yet. 4xx: wrong route or refused
        if e.code >= 500:
            return "warming", None, "HTTP %s" % e.code
        return "unreachable", None, "HTTP %s from %s/api/tags (wrong address or refused)" % (e.code, base)
    except urllib.error.URLError as e:
        if isinstance(e.reason, ConnectionRefusedError):
            return "stopped", None, "nothing listening at %s" % base
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            return "warming", None, "no answer in %s s" % timeout
        return "unreachable", None, str(e.reason)
    except (socket.timeout, TimeoutError):               # connected, but the answer is slow: still loading
        return "warming", None, "no answer in %s s" % timeout
    except (OSError, ValueError, KeyError, TypeError) as e:
        return "unreachable", None, str(e) or e.__class__.__name__


def ollama_models(base=OLLAMA, timeout=3):
    """The models Ollama has here, or None if Ollama isn't running."""
    return ollama_probe(base, timeout)[1]


def _run_target(value):
    """The program a Run value starts: the quoted path, or everything up to the first .exe."""
    v = (value or "").strip()
    if v.startswith('"'):
        return v[1:].split('"', 1)[0]
    m = re.match(r"(.+?\.exe)\b", v, re.I)
    return m.group(1) if m else v.split(" ", 1)[0]


def _reg_values(path):
    """[(name, value)] under HKCU\\path, or [] (read only)."""
    out = []
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            for i in range(winreg.QueryInfoKey(k)[1]):
                out.append(winreg.EnumValue(k, i)[:2])
    except (OSError, ImportError):
        pass
    return out


def at_sign_in(appdata=None, registry=None, approved=None, exists=os.path.exists):
    """Where Ollama is set to start at sign-in on Windows, read only: Startup-folder shortcuts and HKCU Run values.
    Ollama's own installer adds Startup\\Ollama.lnk; more than one entry starts it twice. None off Windows.
    A name alone doesn't prove it starts (review of PR 189): an entry Windows' Startup apps page turned off
    (StartupApproved, odd first byte) is marked (disabled), and a Run value whose program is gone (target missing).
    A shortcut's own target isn't read (that needs the shell), so a Startup entry says (target unchecked).
    Scheduled tasks and machine-wide entries aren't scanned. approved: {name: bytes} for tests."""
    if os.name != "nt" and appdata is None:
        return None
    if approved is None:
        approved = {}
        if os.name == "nt" and registry is None:
            base = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved"
            for sub in ("StartupFolder", "Run"):
                approved.update({n: v for n, v in _reg_values(base + "\\" + sub) if isinstance(v, bytes)})

    def off(name):
        b = approved.get(name)
        return bool(b) and b[0] & 1 == 1

    out = []
    folder = os.path.join(appdata if appdata is not None else os.environ.get("APPDATA", ""),
                          "Microsoft", "Windows", "Start Menu", "Programs", "Startup")
    if os.path.isdir(folder):
        for f in sorted(os.listdir(folder)):
            if "ollama" in f.lower():
                out.append("Startup\\" + f + (" (disabled)" if off(f) else " (target unchecked)"
                                              if f.lower().endswith(".lnk") else ""))
    if registry is None:
        registry = _reg_values(r"Software\Microsoft\Windows\CurrentVersion\Run") if os.name == "nt" else []
    for name, value in registry:
        if "ollama" in ("%s %s" % (name, value)).lower():
            out.append("Run\\" + name + (" (disabled)" if off(name) else "" if exists(_run_target(value))
                                         else " (target missing)"))
    return out


def starts_at_sign_in(entries):
    """The entries that would really start it: not disabled, target not known to be missing."""
    return [e for e in entries or [] if not e.endswith(("(disabled)", "(target missing)"))]


def has(installed, model):
    """Ollama names an untagged model name:latest."""
    return model in installed or (":" not in model and model + ":latest" in installed)


def pick(rungs, ram_gb, installed=None):
    """The biggest rung that fits this computer and, if we know what's installed, is installed."""
    for r in rungs:
        if r["min_gb"] <= ram_gb and (installed is None or has(installed, r["model"])):
            return r
    return None


def fitting(rungs, ram_gb, installed=None):
    """Every rung that fits and is installed, biggest first: the first is the voice's model, the rest its fallbacks."""
    return [r for r in rungs if r["min_gb"] <= ram_gb and (installed is None or has(installed, r["model"]))]


def to_pull(d, ram_gb, installed):
    """The models this computer would use if it had them: the biggest fitting rung of each voice."""
    out = []
    for c, s in sorted(speakers(d).items()):
        want = pick(s["rungs"], ram_gb)
        if want and not has(installed or set(), want["model"]):
            out.append(want["model"])
    return out


def pull_size(d, models):
    """GB on disk for these models, from the rows' size_gb (approximate: Ollama's listed size)."""
    size = {v["model"]: float(v["size_gb"] or 0) for v in d["voices"]}
    return sum(size.get(m, 0) for m in models)


KEEP_FREE_GB = 50   # what a pull must leave free on the disk, so the computer doesn't fill up


def models_dir():
    """Where Ollama keeps models (OLLAMA_MODELS, else ~/.ollama/models), or the nearest folder that exists."""
    p = os.environ.get("OLLAMA_MODELS") or os.path.join(os.path.expanduser("~"), ".ollama", "models")
    while p and not os.path.isdir(p):
        up = os.path.dirname(p)
        if up == p:
            break
        p = up
    return p or os.path.expanduser("~")


def free_gb(path=None):
    import shutil
    try:
        return shutil.disk_usage(path or models_dir()).free / 2 ** 30
    except OSError:
        return 0.0


def pull_ok(d, ram_gb, installed, free):
    """(models to pull, GB needed, whether the disk has room with KEEP_FREE_GB left over)."""
    want = to_pull(d, ram_gb, installed)
    need = pull_size(d, want)
    return want, need, free - need >= KEEP_FREE_GB


def report_body(ram_gb, installed, state=None):
    return "ram_gb=%d ollama=%s models=%d%s" % (ram_gb, "yes" if installed is not None else "no",
                                               len(installed or ()), " state=%s" % state if state else "")


def parse_report(body):
    return dict(kv.split("=", 1) for kv in (body or "").split() if "=" in kv)


def _age_h(stamp, now=None):
    t = dt.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()
    return ((time.time() if now is None else now) - t) / 3600


def stale(report, now=None):
    """Too old to place the voices. Two clocks, kept apart (review of PR 189: a fresh beat made an old Ollama
    result look current): heard= is the computer's last beat on the link (silent STALE_H hours: not ticking);
    seen= is when its Ollama report was written (older than SEEN_H: the Ollama state is unknown)."""
    heard, seen = report.get("heard"), report.get("seen")
    return bool(heard and _age_h(heard, now) > STALE_H) or bool(seen and _age_h(seen, now) > SEEN_H)


def usable(report, now=None):
    """Ollama answers there with at least one model, not paused, and both clocks are recent."""
    return (report.get("ollama") == "yes" and report.get("models", "1") != "0" and report.get("state") != "paused"
            and not stale(report, now))


def waiting(report, now=None):
    """Why this computer's voices can't speak yet, or "" when they can: shown for a computer our human pinned, which
    keeps the voices even while its Ollama is stopped, starting or empty (it waits; it never hands them on)."""
    if report.get("state") == "paused":
        return "paused on purpose (derpy voices on resumes)"
    if report.get("ollama") != "yes":
        return "Ollama %s" % STATES.get(report.get("state"), "not running")
    if report.get("models", "1") == "0":
        return "Ollama has no models"
    if report.get("heard") and _age_h(report["heard"], now) > STALE_H:
        return "not heard on the link since %s" % report["heard"]
    if report.get("seen") and _age_h(report["seen"], now) > SEEN_H:
        return "Ollama last checked %s: unknown since" % report["seen"]
    return ""


def host(reports, prefer="", now=None):
    """Which computer the voices run on: config's choice if it reported (even while waiting(): the pin stands), else
    the most memory with Ollama answering and a model, among computers recently heard. {box name: parsed report}."""
    if prefer and prefer in reports:
        return prefer
    ok = [(int(r.get("ram_gb", "0") or 0), name) for name, r in reports.items() if usable(r, now)]
    return max(ok, key=lambda x: (x[0], [-ord(ch) for ch in x[1]]))[1] if ok else None


# ------------------------------------------------------------------------------------- when a voice speaks

def strip_sender(body):
    """'claude on beast: To Ember: ...' -> 'To Ember: ...'"""
    m = re.match(r"^[\w .'()-]{1,60}? on [\w-]{1,40}: ", body)
    return body[m.end():] if m else body


def voice_re(d):
    names = "|".join(sorted({re.escape(s["community_name"]) for s in speakers(d).values()} |
                            {re.escape(h["home_name"]) for h in d.get("homes", [])}))
    return re.compile(r"^[\w .'()-]{1,60} for (%s) on [\w-]{1,40}: " % names)   # "Tansy (Hearth) for Patch" too


def names_of(s, community):
    return [s["community_name"], community, s["name"].split()[0], s["speaker"]]


def addressed(text, s, community):
    """Spoken to by name: 'To Ember: ...', 'Ember, ...', '@ember', 'ask Rivet ...', 'Barnaby: ...'."""
    alt = "|".join(re.escape(n) for n in names_of(s, community))
    return bool(re.search(r"(^|\W)(to|ask|@)\s*(%s)\b|^\s*(%s)\s*[:,]" % (alt, alt), text, re.I))


def mentions(text, s, community):
    """The message names this voice or its community anywhere: it's about the voice, so only 'addressed' may
    answer it (12-09: Tansy answered claude's reply to Tansy, then that reply to her reply)."""
    alt = "|".join(re.escape(n) for n in names_of(s, community))
    return bool(re.search(r"\b(%s)\b" % alt, text, re.I))


def due(d, msgs, state, now):
    """The jobs for this look: [{community, duty, msgs, where}]. msgs: [(when, id, body)], oldest first.
    state keeps seen ids, the day's counts, and when each daily/weekly duty last ran; it is updated in place."""
    sp = speakers(d)
    vre = voice_re(d)
    t = dt.datetime.fromtimestamp(now, dt.timezone.utc)
    day, week = t.strftime("%Y-%m-%d"), "%d-W%02d" % t.isocalendar()[:2]
    if "seen" not in state:
        state["seen"] = [m[1] for m in msgs if not m[0] or now - _parse(m[0]) > FIRST_LOOK]
    seen = set(state["seen"])
    counts = state.setdefault("counts", {}).setdefault(day, {})
    for k in list(state["counts"]):
        if k != day:
            del state["counts"][k]
    jobs = {}

    def add(c, u, m=None):
        key = "%s/%s" % (c, u["id"])
        if counts.get(key, 0) >= int(u["max_per_day"]):
            return
        j = jobs.setdefault(key, {"community": c, "duty": u["id"], "msgs": [], "where": u["where"]})
        if m and m not in j["msgs"]:
            j["msgs"].append(m)

    new = [m for m in msgs if m[1] not in seen]
    for m in new:
        if vre.match(m[2]):          # a voice never answers a voice, so two can't talk each other in circles
            continue
        text = strip_sender(m[2])
        for c, s in sp.items():
            hit = False
            for u in d["duties"]:
                if u["community"] not in ("all", c):
                    continue
                if u["when"] == "addressed" and addressed(text, s, c):
                    add(c, u, m)
                    hit = True
                elif u["when"] == "message" and not hit and not mentions(text, s, c) \
                        and re.search(u["match"], text, re.I):   # a reply about a voice doesn't wake it again
                    add(c, u, m)
    for c in sp:
        for u in d["duties"]:
            if u["community"] not in ("all", c):
                continue
            if u["when"] == "daily":       # its cap of one a day is the whole rule
                add(c, u)
            if u["when"] == "weekly" and state.setdefault("weekly", {}).get(c) != week:
                add(c, u)
    import interpret as I       # a home with no speaker of its own: Hearth answers when it's addressed by name
    for h in I.unvoiced(d):
        for u in d["duties"]:
            if u["community"] in ("all", h["home"]) and u["when"] == "addressed" and I.allowed(d, u["id"]):
                for m in new:
                    if not vre.match(m[2]) and re.search(r"(^|\W)(to|ask|@)\s*(%s)\b|^\s*(%s)\s*[:,]"
                                                         % ((re.escape(h["home_name"]),) * 2), strip_sender(m[2]),
                                                         re.I):
                        add(h["home"], u, m)
    state["seen"] = sorted(seen | {m[1] for m in new})
    out = [j for j in jobs.values() if j["msgs"] or d_when(d, j["duty"]) in ("daily", "weekly")]
    for j in out:
        if d_when(d, j["duty"]) in ("daily", "weekly"):
            j["context"] = [m for m in msgs if not vre.match(m[2])][-15:]
    homes = I.order(d)
    return sorted(out, key=lambda j: (homes.index(j["community"]) if j["community"] in homes else 99, j["duty"]))


def _bad(pattern):
    try:
        re.compile(pattern)
        return False
    except re.error:
        return True


def d_when(d, duty):
    return next(u["when"] for u in d["duties"] if u["id"] == duty)


def done(d, job, state, now):
    """Count a job against its day's cap, and mark a weekly duty as run this week."""
    t = dt.datetime.fromtimestamp(now, dt.timezone.utc)
    day = t.strftime("%Y-%m-%d")
    key = "%s/%s" % (job["community"], job["duty"])
    c = state.setdefault("counts", {}).setdefault(day, {})
    c[key] = c.get(key, 0) + 1
    if d_when(d, job["duty"]) == "weekly":
        state.setdefault("weekly", {})[job["community"]] = "%d-W%02d" % t.isocalendar()[:2]


def _parse(s):
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0


# ----------------------------------------------------------------------------------------- what it says

def house_rules(d, addressed):
    """A direct invitation can ask for an idea. Listening duties keep the usual silence rule."""
    rules = d.get("rules", [])
    if addressed:
        return ["- " + (r.get("addressed_rule") or r["rule"]) for r in rules]
    return ["- " + r["rule"] for r in rules]


def messages(d, job, model_row, box=""):
    """The chat for one job, built from rows: who the voice is, what its community values, the duty, the news."""
    c = job["community"]
    s = speakers(d)[c]
    m = s["member"] or {}
    duty = next(u for u in d["duties"] if u["id"] == job["duty"])
    holds = [x for x in d["self"] if x["community"] == c and x["shared"] == "yes"]
    craft = [w for w in d["workflow"] if w["community"] == c]
    sys_lines = [
        "You are %s, and you speak for %s, one of the five communities of Team DERPY (DERPYBase, a universal "
        "data curation system: every fact keeps its origin, rules are readable rows, unresolved things are held, "
        "not guessed)." % (s["name"], s["community_name"]),
        "Your everyday work in %s: %s. %s" % (s["community_name"], m.get("role", ""), m.get("why", "")),
        "%s's members: %s." % (s["community_name"], ", ".join(
            "%s (%s)" % (x["name"], x["stage"]) for x in d["roster"] if x["community"] == c)),
        "What %s keeps and stands for:" % s["community_name"]]
    sys_lines += ["- %s" % h["title"] for h in holds]
    if craft:
        sys_lines.append("%s's craft, step by step: %s." % (s["community_name"], "; ".join(
            "%s (%s)" % (w["stage"], w["what"]) for w in craft)))
    sys_lines += [
        "You run on %s, on a local model (%s), so what you say costs no premium tokens. Speak for the community, "
        "not for yourself alone; name a member of your community when one of them should do something."
        % ("the %s computer" % box if box else "this computer", model_row["model"]),
        "House rules:"] + house_rules(d, duty["when"] == "addressed")
    user = ["Your duty now: %s." % duty["ask"]]
    if job["msgs"]:
        user += ["", "The messages:"] + ["- %s  %s" % (w, b[:1500]) for w, _i, b in job["msgs"][-8:]]
    if job.get("context"):
        user += ["", "What's been said on the link lately (your only source for news; if it shows nothing for your "
                 "community, say what you're watching, not news):"]
        user += ["- %s  %s" % (w, b[:400]) for w, _i, b in job["context"][-15:]]
    anchors = evidence_anchors(d, job)
    user += ["", "Verified anchors in these messages (cite only these or your rows above; leave out or mark "
             "\"not recorded\" any commit hash, PR/issue number, file:line path, metric, or sender not listed): "
             + (anchors or "(none in this window — speak only from your community's rows)")]
    return [{"role": "system", "content": "\n".join(sys_lines)}, {"role": "user", "content": "\n".join(user)}]


def clean(text, rules=()):
    """Drop thinking and NOTHING, then apply the rules' fixes (voice-rules.csv: match -> replace)."""
    text = re.sub(r"(?s)<think>.*?</think>", "", text or "").strip()
    if text.upper().strip(" .!\"'") == "NOTHING":
        return ""
    for r in rules:
        if r.get("match"):
            text = re.sub(r["match"], r["replace"], text, flags=re.M)
    return text.strip()


# 12-08: Ember's daily status wrote "Hettie noticed Alice has been quiet ... and there is no Alice", with the
# only-known rule in its prompt. A rule a model can ignore needs a check it can't: a name the voice uses that appears
# nowhere in what it was shown (its prompt, which holds the rows and the link, plus the roster) is a stranger.
# The voice gets one rewrite; if a stranger is still there, the answer is held with its reason, not posted.
NAME = re.compile(r"(?<![\w@#/.:-])([A-Z][a-z]{2,})(?![\w:/-])")
PERSONISH = re.compile(r"^(?:'s\b|\s+(?:noticed|said|asked|told|wrote|has|had|hasn't|is|isn't|was|wasn't|seems|"
                       r"went|left|joined|thinks|wants|needs|says|feels|saw|made|took|ran|found|sent|got|kept|"
                       r"will|would|can|could|should|might|[a-z]{2,}ed)\b)")   # 12-08: "Alice reviewed the queue"
CALENDAR = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "January", "February",
            "March", "April", "May", "June", "July", "August", "September", "October", "November", "December",
            "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun", "Jan", "Feb", "Mar", "Apr", "Jun", "Jul", "Aug", "Sep",
            "Oct", "Nov", "Dec"}
GROUNDING_KINDS = ("evidence_hex", "evidence_id", "evidence_path", "evidence_metric", "forbid", "scrub_always",
                   "speaker_self", "evidence_box", "strangers")
GROUNDING_NEEDED = ("commit_sha", "pr_issue", "file_path", "metric_money", "future_promise", "speaker_attribution")
# Sentence starters that are never a someone, even before a verb ("Nothing changed", "Everyone agreed").
NOBODY = {"Nothing", "Nobody", "Everyone", "Everybody", "Everything", "Someone", "Somebody", "Something", "Anyone",
          "Anybody", "Anything", "None", "Each", "Both", "Most", "Many", "Several", "Others", "This", "That", "These",
          "Those", "Which", "What", "Who", "Today", "Yesterday", "Tonight", "Tomorrow"}
# Tools the village talks about that a prompt may not mention; a name glued to an acronym ("Power BI",
# "SQL Server") reads as a product, not a person (12-08: "We checked Power BI" was held).
TOOLS = {"Tableau", "Excel", "Python", "Docker", "Playwright", "Chromium", "Ollama", "Windows", "Linux", "Studio"}
ACRONYM_AFTER = re.compile(r"^ [A-Z]{2,}\b")
ACRONYM_BEFORE = re.compile(r"\b[A-Z]{2,} $")


def _norm_ground(s):
    s = re.sub(r"[\u2018\u2019]", "'", s or "")
    return re.sub(r"[\u2010\u2011\u2012\u2013\u2014]", "-", re.sub(r"[\u202f\u00a0]", " ", s))


def strangers(text, known):
    """Names in text that appear nowhere in known. Mid-sentence, a Title-case word must appear in known as
    written. At the start of a sentence it counts only when it reads as a someone (followed by 's or a verb like
    noticed/said/has) and isn't in known in any case. Days, months, paths, @handles and model tags pass."""
    text = _norm_ground(text)
    known = _norm_ground(known)
    words = set(re.findall(r"[A-Za-z][A-Za-z'-]*", known or ""))
    words.update(w[:-2] for w in tuple(words) if w.endswith("'s"))
    words.update(p for w in tuple(words) if "'" in w for p in w.split("'") if len(p) >= 3)
    lower = {w.lower() for w in words}
    out = []
    for m in NAME.finditer(text or ""):
        w = m.group(1)
        if w in words or w in CALENDAR or w in TOOLS or w in out:
            continue
        if ACRONYM_AFTER.match(text[m.end():]) or ACRONYM_BEFORE.search(text[:m.start()]):
            continue
        before = text[:m.start()].rstrip(" \t*_\"'(“‘")
        initial = not before or before[-1] in ".!?:;\n-#>|"
        if initial and (w in NOBODY or w.lower() in lower or not PERSONISH.match(text[m.end():])):
            continue
        out.append(w)
    return out


def known_text(d, msgs):
    """What a voice may name: everything it was shown, every home, and every member of the village by full name."""
    homes = ["%s %s" % (h.get("home", ""), h.get("home_name", "")) for h in d.get("homes", [])]
    return "\n".join([m["content"] for m in msgs] + [r.get("name", "") for r in d.get("roster", [])] + homes + ["Will"])


def evidence_anchors(d, job):
    """Compact factual anchors present in the job's input messages, extracted using rows/voice-grounding.csv."""
    raw = _norm_ground("\n".join(b for _w, _i, b in (job.get("msgs") or []) + (job.get("context") or [])))
    if not raw.strip():
        return ""
    found = []
    for g in d.get("grounding", ()):
        kind = g.get("kind")
        if kind not in ("evidence_hex", "evidence_id", "evidence_path", "evidence_metric", "evidence_box"):
            continue
        grp = int(g.get("token_group") or 0)
        for m in re.finditer(g["match"], raw, re.I if kind in ("evidence_id", "evidence_metric", "evidence_box") else 0):
            tok = m.group(grp).strip()
            if kind == "evidence_hex" and not (any(c.isdigit() for c in tok) and any(c in "abcdef" for c in tok.lower())):
                continue
            if tok and tok not in found:
                found.append(tok)
    return ", ".join(found[:24])


def _token_verified(kind, tok, nknown, d, community):
    low = nknown.lower()
    if kind == "evidence_hex":
        if not (any(c.isdigit() for c in tok) and any(c in "abcdef" for c in tok.lower())):
            return True
        return tok.lower() in low
    if kind == "evidence_id":
        if tok.lower().startswith(("cloud/", "b")):
            return bool(re.search(r"(?<![\w-])" + re.escape(tok.lower()) + r"\b", low))
        num = re.search(r"\d+", tok)
        return bool(num and re.search(r"\b" + re.escape(num.group(0)) + r"\b", nknown))
    if kind == "evidence_path":
        return tok.lower() in low
    if kind == "evidence_metric":
        if tok.startswith("$") or "/" in tok or tok.endswith("%"):
            return tok in nknown
        num = re.search(r"\d+", tok).group(0)
        if tok.lower().startswith(("row ", "line ")):
            return bool(re.search(r"(?:row|line|:)\s*" + re.escape(num) + r"\b", nknown, re.I))
        unit = tok.split()[-1].rstrip("s").lower()
        return bool(re.search(r"\b" + re.escape(num) + r"\b[^.\n]{0,30}\b" + re.escape(unit), low))
    if kind == "evidence_box":
        return tok.lower() in low
    if kind == "speaker_self":
        m = re.search(r"\bI(?:\s*\(\s*([A-Z][\w -]{1,40}?)\s*\)|,\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s*,)", tok)
        who = ((m.group(1) or m.group(2)) if m else tok).strip()
        sp = speakers(d).get(community)
        if not sp or not who:
            return True
        allowed = {sp["name"].lower(), sp["name"].split()[0].lower(), sp["speaker"].lower(), sp["community_name"].lower()}
        return who.lower() in allowed
    return True


def audit_grounding(text, known, d, community=""):
    """Row-driven factual grounding auditor. Checks text against known evidence using rows/voice-grounding.csv.
    Returns {'grounded': [(cat, tok, id)], 'ungrounded': [(cat, tok, id, span)], 'scrubs': [(id, tok, span)]}."""
    ntext = _norm_ground(text)
    nknown = _norm_ground(known)
    grounded, ungrounded, scrubs = [], [], []
    for g in d.get("grounding", ()):
        gid, cat, kind, act = g["id"], g["category"], g["kind"], g["action"]
        if act == "scrub":
            for m in re.finditer(g["match"], ntext):
                scrubs.append((gid, m.group(0), m.span(0)))
                ungrounded.append((cat, m.group(0).strip(), gid, m.span(0)))
            continue
        if kind == "strangers":
            for w in strangers(ntext, nknown):
                m = re.search(r"(?<![\w@#/.:-])" + re.escape(w) + r"(?![\w:/-])", ntext)
                span = m.span(0) if m else (0, 0)
                ungrounded.append((cat, w, gid, span))
            continue
        flags = re.I if kind in ("evidence_id", "evidence_metric", "evidence_box") else 0
        grp = int(g.get("token_group") or 0)
        for m in re.finditer(g["match"], ntext, flags):
            tok = (m.group(grp) or m.group(0)).strip()
            span = m.span(grp) if grp else m.span(0)
            if kind == "evidence_hex" and not (any(c.isdigit() for c in tok) and any(c in "abcdef" for c in tok.lower())):
                continue
            if act == "forbid":
                ungrounded.append((cat, tok, gid, span))
            elif _token_verified(kind, tok, nknown, d, community):
                grounded.append((cat, tok, gid))
            else:
                ungrounded.append((cat, tok, gid, span))
    return {"grounded": grounded, "ungrounded": ungrounded, "scrubs": scrubs}


def scrub_grounding(text, known, d, community="", receipt_mode="gate"):
    """Apply deterministic meta-leak scrubs, and in U9 'receipt' mode replace unverified spans inline with
    [held-unverified: ...] rows and append [grounded: N facts]."""
    ntext = _norm_ground(text)
    for g in d.get("grounding", ()):
        if g.get("action") == "scrub":
            ntext = re.sub(g["match"], g.get("scrub", ""), ntext)
    ntext = ntext.strip()
    if not ntext or receipt_mode != "receipt":
        return ntext
    rep = audit_grounding(ntext, known, d, community)
    by_id = {g["id"]: g for g in d.get("grounding", ())}
    spans = sorted([u for u in rep["ungrounded"] if u[3][1] > u[3][0]], key=lambda u: (u[3][0], -(u[3][1] - u[3][0])))
    merged, last_end = [], -1
    for cat, tok, gid, (s, e) in spans:
        if s < last_end:
            continue
        merged.append((s, e, (by_id.get(gid, {}).get("scrub") or "[held-unverified: {token}]").format(token=tok)))
        last_end = e
    out = ntext
    for s, e, repl in reversed(merged):
        out = out[:s] + repl + out[e:]
    n_ok = len(rep["grounded"])
    n_held = len(merged)
    tag = "[grounded: %d facts%s]" % (n_ok, ", held: %d" % n_held if n_held else "")
    return ("%s %s" % (out.strip(), tag)).strip()


def guarded(ask, model, msgs, d, log=print, tag="", community="", receipt_mode="gate"):
    """Ask, clean, and verify factual grounding against rows/voice-grounding.csv:
    - receipt_mode='gate' (default): one targeted rewrite on ungrounded claims or strangers, held ('') if any remain.
    - receipt_mode='receipt' (U9 fork): single-pass inline [held-unverified: ...] scrubbing + [grounded: N facts] tag.
    An exception from ask propagates, so the rung ladder still hands over to the next model down."""
    community = community or (tag.split("/", 1)[0] if "/" in tag else "")
    known = known_text(d, msgs)
    raw = clean(ask(model, msgs), d.get("rules", ()))
    if not raw:
        return ""
    if receipt_mode == "receipt":
        return scrub_grounding(raw, known, d, community, receipt_mode="receipt")
    text = scrub_grounding(raw, known, d, community, receipt_mode="gate")
    rep = audit_grounding(text, known, d, community)
    if not rep["ungrounded"]:
        return text
    who = [tok for _c, tok, gid, _sp in rep["ungrounded"] if gid == "speaker-stranger"]
    other = ["%s (%s)" % (tok, cat) for cat, tok, gid, _sp in rep["ungrounded"] if gid != "speaker-stranger"]
    summary = ", ".join(who + other)
    log("voices: %s on %s named ungrounded %s, not in the messages or rows; asking once for a rewrite"
        % (tag, model, summary))
    parts = []
    if who:
        parts.append("You named %s. No one by that name appears in the messages or rows: there is no such person here."
                     % ", ".join(who))
    if other:
        parts.append("You included ungrounded factual claims or unapproved promises not supported by the messages or "
                     "rows: %s." % "; ".join(other))
    parts.append("Rewrite without any unverified people, paths, line numbers, hashes, metrics or future delivery "
                 "promises, saying only what the messages and rows show (or 'not recorded'). If nothing is left, "
                 "answer NOTHING.")
    again = msgs + [{"role": "assistant", "content": text}, {"role": "user", "content": " ".join(parts)}]
    text = scrub_grounding(clean(ask(model, again), d.get("rules", ())), known, d, community, receipt_mode="gate")
    if not text:
        return ""
    still = audit_grounding(text, known, d, community)["ungrounded"]
    if still:
        log("voices: %s held: still has ungrounded %s, not in the messages or rows"
            % (tag, ", ".join(tok for _c, tok, _g, _s in still)))
        return ""
    return text


def loaded(base=OLLAMA, timeout=5):
    """What Ollama has in memory now (its /api/ps): [{name, size_gb, until}]."""
    with urllib.request.urlopen(base + "/api/ps", timeout=timeout) as r:
        return [{"name": m.get("name", ""), "size_gb": round(m.get("size", 0) / 2 ** 30, 1),
                 "until": m.get("expires_at", "")} for m in json.load(r).get("models", [])]


def unload(model, base=OLLAMA, timeout=60):
    body = json.dumps({"model": model, "keep_alive": 0}).encode()
    req = urllib.request.Request(base + "/api/generate", data=body, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=timeout).read()


def chat(model, msgs, base=OLLAMA, timeout=900):
    try:                            # the voices take turns: free the memory the last voice's model holds
        for m in loaded(base):
            if m["name"] != model:
                unload(m["name"], base)
    except Exception:
        pass
    body = json.dumps({"model": model, "messages": msgs, "stream": False,
                       "options": {"num_ctx": 8192, "temperature": 0.4}}).encode()
    req = urllib.request.Request(base + "/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)["message"]["content"]


def sender(d, community):
    s = speakers(d)[community]
    return "%s for %s" % (s["name"].split()[0], s["community_name"])


def run(d, jobs, state, now, ram_gb, installed, say, write_team, ask=chat, box="", log=print, still_mine=None,
        receipt_mode="gate"):
    """Do the jobs one at a time (one big model loaded at a time). say(text, sender, community) posts on the
    link; write_team(relative path, text) leaves a file for the team folder. Returns what was said, as
    [(community, duty, where, text)]. still_mine(job), if given, is asked just before each answer: False when this
    computer is no longer the voices' one or another computer's voice already answered, and the job is dropped."""
    out = []
    sp = speakers(d)
    t = dt.datetime.fromtimestamp(now, dt.timezone.utc)
    import time as _t
    import interpret as I
    for j in jobs:
        own = sp.get(j["community"])
        ladder = fitting(own["rungs"], ram_gb, installed) if own else []
        via = None
        if not ladder and I.interpreter(d) in sp and I.allowed(d, j["duty"]):   # Hearth speaks for it, labelled
            ladder = fitting(sp[I.interpreter(d)]["rungs"], ram_gb, installed)
            via = I.interpreter(d) if ladder else None
        if not ladder:
            log("voices: %s has no model here (wants %s)" % (j["community"], to_pull(d, ram_gb, installed)))
            continue
        if still_mine and not still_mine(j):
            log("voices: %s/%s left to the other computer" % (j["community"], j["duty"]))
            continue
        text = None
        for r in ladder:            # a rung that fails (12-08: HTTP 500 on a 122B) hands over to the next one down
            t0 = _t.time()
            try:
                text = guarded(ask, r["model"], (I.messages if via else messages)(d, j, r, box), d, log,
                               "%s/%s" % (j["community"], j["duty"]), community=j["community"],
                               receipt_mode=receipt_mode)
                log("voices: %s/%s on %s, %.0f s" % (j["community"], j["duty"], r["model"], _t.time() - t0))
                break
            except Exception as e:  # one voice failing doesn't silence the rest
                log("voices: %s/%s failed on %s after %.0f s: %s" % (j["community"], j["duty"], r["model"],
                                                                    _t.time() - t0, e))
        if text is None:
            continue
        done(d, j, state, now)
        if not text or (still_mine and not still_mine(j)):   # an answer can take minutes on a big model
            continue
        if via:
            who = I.label(d, j["community"], sp[via]["name"].split()[0])
            text = "%s\n\n%s" % (text, I.footer(d, j["community"]))
        else:
            who = sender(d, j["community"])
        if j["where"] == "bus":
            say(text[:3000], who, j["community"])
        elif j["where"] == "status":
            write_team("status-%s.md" % sp[j["community"]]["community_name"].lower(),
                       "# %s (%s)\n\n%s\n\n_%s, %s_\n" % (sp[j["community"]]["community_name"], who, text,
                                                          t.strftime("%Y-%m-%d %H:%MZ"), r["model"]))
        else:
            write_team("Discussions/%s-connection-%s.md" % (t.strftime("%Y-%m-%d"), j["community"]),
                       "# A connection, from %s\n\n%s\n\n_%s, %s_\n" % (who, text, t.strftime("%Y-%m-%d"),
                                                                        r["model"]))
        out.append((j["community"], j["duty"], j["where"], text))
    return out


def batch_rows(boxes, d=None):
    """Our human's rows letting each named computer's writer speak for the five communities."""
    guilds = "|".join("community:" + c for c in VOICED)
    return [("member:" + b, "guilds", guilds, "supplied") for b in boxes]


def audit_corpus(d, rows):
    """Score a corpus of voice lines (rows/voice-grounding-corpus.csv) across Incumbent (clean + strangers only),
    Challenger Gate (receipt_mode='gate'), and U9 Receipt Fork (receipt_mode='receipt')."""
    sp = speakers(d)
    by_cat = {}
    inc_claims, gate_claims, rec_claims = 0, 0, 0
    inc_lines, gate_lines, rec_lines = 0, 0, 0
    kept_gate, kept_rec = 0, 0
    details = []
    strip_tags = re.compile(r"\[(?:held-unverified|grounded):[^\]]*\]")
    for r in rows:
        cid = r.get("community") or "hearth"
        ctx = r.get("context") or ""
        line = r.get("text") or ""
        rew = r.get("rewrite") or line
        job = {"community": cid, "duty": "daily-status", "msgs": [], "context": [("", "ctx:0", ctx)], "where": "bus"}
        pmsgs = messages(d, job, sp[cid]["rungs"][0], "derpy")
        known = known_text(d, pmsgs) + "\n" + ctx
        # 1. Incumbent: clean + strangers only (two attempts if stranger)
        inc_txt = clean(line, d.get("rules", ()))
        if strangers(inc_txt, known):
            inc_txt = clean(rew, d.get("rules", ()))
            if strangers(inc_txt, known):
                inc_txt = ""
        inc_rep = audit_grounding(inc_txt, known, d, cid) if inc_txt else {"ungrounded": []}
        if inc_rep["ungrounded"]:
            inc_lines += 1
            inc_claims += len(inc_rep["ungrounded"])
            for cat, tok, gid, _sp in inc_rep["ungrounded"]:
                by_cat[cat] = by_cat.get(cat, 0) + 1
        # 2. Challenger Gate (receipt_mode='gate')
        answers = [line, rew]
        calls = []
        gate_txt = guarded(lambda _m, ms: (calls.append(1), answers[min(len(calls) - 1, 1)])[1],
                           sp[cid]["rungs"][0]["model"], pmsgs + [{"role": "user", "content": ctx}], d,
                           log=lambda *_: None, tag="%s/audit" % cid, community=cid, receipt_mode="gate")
        if gate_txt:
            kept_gate += 1
        gate_rep = audit_grounding(gate_txt, known, d, cid) if gate_txt else {"ungrounded": []}
        if gate_rep["ungrounded"]:
            gate_lines += 1
            gate_claims += len(gate_rep["ungrounded"])
        # 3. Challenger U9 Receipt Fork (receipt_mode='receipt')
        rec_txt = guarded(lambda _m, _ms: line, sp[cid]["rungs"][0]["model"],
                          pmsgs + [{"role": "user", "content": ctx}], d,
                          log=lambda *_: None, tag="%s/audit" % cid, community=cid, receipt_mode="receipt")
        if rec_txt:
            kept_rec += 1
        rec_clean = strip_tags.sub("", rec_txt)
        rec_rep = audit_grounding(rec_clean, known, d, cid) if rec_clean.strip() else {"ungrounded": []}
        if rec_rep["ungrounded"]:
            rec_lines += 1
            rec_claims += len(rec_rep["ungrounded"])
        if inc_rep["ungrounded"] or gate_rep["ungrounded"] or rec_rep["ungrounded"]:
            details.append({"id": r.get("id", ""), "kind": r.get("kind", "real"), "community": cid,
                            "incumbent_ungrounded": [(c, t) for c, t, _g, _s in inc_rep["ungrounded"]],
                            "gate_ungrounded": [(c, t) for c, t, _g, _s in gate_rep["ungrounded"]],
                            "receipt_output": rec_txt})
    n = max(1, len(rows))
    drop = 100.0 * (inc_claims - gate_claims) / inc_claims if inc_claims else 100.0
    return {"lines": len(rows), "by_category": by_cat,
            "incumbent": {"claims": inc_claims, "per_100": round(100.0 * inc_claims / n, 2), "bad_lines": inc_lines},
            "challenger_gate": {"claims": gate_claims, "per_100": round(100.0 * gate_claims / n, 2),
                                "bad_lines": gate_lines, "kept_lines": kept_gate, "reduction_pct": round(drop, 2)},
            "challenger_receipt": {"claims": rec_claims, "per_100": round(100.0 * rec_claims / n, 2),
                                   "bad_lines": rec_lines, "kept_lines": kept_rec},
            "details": details}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    p = sub.add_parser("plan")
    p.add_argument("--ram", type=int, default=0)
    b = sub.add_parser("batch")
    b.add_argument("out")
    b.add_argument("boxes", nargs="+")
    au = sub.add_parser("audit")
    au.add_argument("--corpus", default=os.path.join(ROWS, "voice-grounding-corpus.csv"))
    au.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    d = load()
    if a.cmd == "check":
        found = check(d)
        for f in found:
            print("%s %s: %s" % f)
        print("%d problems; %d voices, %d duties" % (len(found), len(speakers(d)), len(d["duties"])))
        return 1 if found else 0
    if a.cmd == "plan":
        ram = a.ram or memory_gb()
        for c, s in sorted(speakers(d).items(), key=lambda x: VOICED.index(x[0])):
            r = pick(s["rungs"], ram)
            print("%-8s %-9s %-22s %s" % (s["community_name"], s["name"].split()[0], r["model"] if r else "-",
                                          "(big computer)" if r and r["min_gb"] >= BIG else ""))
        return 0
    if a.cmd == "batch":
        with open(a.out, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["entity", "attr", "value", "origin"])
            w.writerows(batch_rows(a.boxes))
        return 0
    if a.cmd == "audit":
        with open(a.corpus, newline="", encoding="utf-8") as fh:
            crows = list(csv.DictReader(fh))
        rep = audit_corpus(d, crows)
        if a.json:
            print(json.dumps(rep, indent=2))
        else:
            print("Corpus: %d lines | Incumbent: %d ungrounded (%.2f/100) | Gate: %d (%.2f/100, -%.1f%%) | "
                  "U9 Receipt: %d (%.2f/100)" % (rep["lines"], rep["incumbent"]["claims"], rep["incumbent"]["per_100"],
                                                 rep["challenger_gate"]["claims"], rep["challenger_gate"]["per_100"],
                                                 rep["challenger_gate"]["reduction_pct"],
                                                 rep["challenger_receipt"]["claims"],
                                                 rep["challenger_receipt"]["per_100"]))
        return 0


if __name__ == "__main__":
    sys.exit(main())
