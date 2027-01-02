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
            "rules": read("voice-rules.csv", root),
            "roster": read("roster.csv", root), "self": read("self.csv", root), "workflow": read("workflow.csv", root),
            # Hearth interprets for a home with no speaker here (interpret.py)
            "homes": read("homes.csv", root), "profiles": read("profiles.csv", root),
            "interpreting": read("interpreting.csv", root), "grid": read("voice-grid.csv", root),
            "tellapart": read("tell-apart.csv", root), "systems": read("game-systems.csv", root),
            "archetypes": read("archetypes.csv", root),
            "packet_rules": read("packet-rules.csv", root) if os.path.exists(os.path.join(root, "packet-rules.csv")) else []}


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
            if (r.get("think") or "") not in THINK:
                out.append(("C13", "%s/%s" % (c, r["model"]), "think is off, on, low, medium, high or blank"))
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
    import interpret as I       # a home with no speaker of its own: Hearth answers when it's addressed by name or id
    for h in I.unvoiced(d):
        pat = I.unvoiced_pattern(d, h)
        for u in d["duties"]:
            if u["community"] in ("all", h["home"]) and u["when"] == "addressed" and I.allowed(d, u["id"]):
                for m in new:
                    if not vre.match(m[2]) and pat.search(strip_sender(m[2])):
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
    return [{"role": "system", "content": "\n".join(sys_lines)}, {"role": "user", "content": "\n".join(user)}]


def clean(text, rules=()):
    """Drop thinking and NOTHING, then apply the rules' fixes (voice-rules.csv: match -> replace). Thinking is whole
    <think> blocks, everything before a closing tag whose opening tag the template wrote, and an unclosed block to the
    end (a reply cut off mid-thought): none of it reaches the link (audit3 CW-P2-6)."""
    text = re.sub(r"(?is)<think>.*?</think>", "", text or "")
    text = re.split(r"(?i)<think>", re.split(r"(?i)</think>", text)[-1])[0].strip()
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
            "March", "April", "June", "July", "August", "September", "October", "November", "December"}
# Sentence starters that are never a someone, even before a verb ("Nothing changed", "Everyone agreed").
NOBODY = {"Nothing", "Nobody", "Everyone", "Everybody", "Everything", "Someone", "Somebody", "Something", "Anyone",
          "Anybody", "Anything", "None", "Each", "Both", "Most", "Many", "Several", "Others", "This", "That", "These",
          "Those", "Which", "What", "Who", "Today", "Yesterday", "Tonight", "Tomorrow"}
# Tools the village talks about that a prompt may not mention; a name glued to an acronym ("Power BI",
# "SQL Server") reads as a product, not a person (12-08: "We checked Power BI" was held).
TOOLS = {"Tableau", "Excel", "Python", "Docker", "Playwright", "Chromium", "Ollama", "Windows", "Linux", "Studio"}
ACRONYM_AFTER = re.compile(r"^ [A-Z]{2,}\b")
ACRONYM_BEFORE = re.compile(r"\b[A-Z]{2,} $")


def strangers(text, known):
    """Names in text that appear nowhere in known. Mid-sentence, a Title-case word must appear in known as
    written. At the start of a sentence it counts only when it reads as a someone (followed by 's or a verb like
    noticed/said/has) and isn't in known in any case. Days, months, paths, @handles and model tags pass."""
    words = set(re.findall(r"[A-Za-z][A-Za-z'-]*", known or ""))
    words.update(w[:-2] for w in tuple(words) if w.endswith("'s"))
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
    """What a voice may name: everything it was shown, and every member of the village by full name."""
    return "\n".join([m["content"] for m in msgs] + [r.get("name", "") for r in d.get("roster", [])])


def guarded(ask, model, msgs, d, log=print, tag=""):
    """Ask, clean, and check for strangers: one rewrite if any, held ("") if any remain. "" means post nothing.
    An exception from ask propagates, so the rung ladder still hands over to the next model down."""
    known = known_text(d, msgs)
    text = clean(ask(model, msgs), d.get("rules", ()))
    who = strangers(text, known)
    if not who:
        return text
    log("voices: %s on %s named %s, who aren't in the messages or rows; asking once for a rewrite"
        % (tag, model, ", ".join(who)))
    again = msgs + [{"role": "assistant", "content": text},
                    {"role": "user", "content": "You named %s. No one by that name appears in the messages or rows: "
                                                "there is no such person here. Rewrite without them, saying only "
                                                "what the messages show. If nothing is left, answer NOTHING."
                                                % ", ".join(who)}]
    text = clean(ask(model, again), d.get("rules", ()))
    still = strangers(text, known)
    if still:
        log("voices: %s held: still names %s, not in the messages or rows" % (tag, ", ".join(still)))
        return ""
    return text


def loaded(base=OLLAMA, timeout=5):
    """What Ollama has in memory now (its /api/ps): [{name, size_gb, until}]."""
    with urllib.request.urlopen(base + "/api/ps", timeout=timeout) as r:
        return [{"name": m.get("name", ""), "size_gb": round(m.get("size", 0) / 2 ** 30, 1),
                 "until": m.get("expires_at", "")} for m in json.load(r).get("models", [])]


# How each rung's model is asked to think (voices.csv think): off, or a level for gpt-oss, which can't turn it off;
# blank for a model that doesn't think, so nothing is sent
THINK = {"": None, "off": False, "on": True, "low": "low", "medium": "medium", "high": "high"}


class CutOff(Exception):
    """A reply that would be cut: the prompt doesn't fit num_ctx, or the reply hit num_predict (done_reason length)."""


def _tag(name):
    return name if ":" in name else name + ":latest"


def unload(model, base=OLLAMA, timeout=60):
    body = json.dumps({"model": model, "keep_alive": 0}).encode()
    req = urllib.request.Request(base + "/api/generate", data=body, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=timeout).read()


def chat(model, msgs, base=OLLAMA, timeout=900):
    """One reply from Ollama with the rows' settings (voice-call.csv: context, cap, temperature; voices.csv think).
    Raises CutOff rather than return a reply that was cut, at either end."""
    call = {r["key"]: r["value"] for r in read("voice-call.csv")}
    ctx, cap = int(call["num_ctx"]), int(call["num_predict"])
    if sum(len(m.get("content") or "") for m in msgs) / 4 > ctx - cap:
        raise CutOff("the prompt (%d characters) won't fit a %d-token context with room for the reply"
                     % (sum(len(m.get("content") or "") for m in msgs), ctx))
    try:                            # the voices take turns: free the memory the last voice's model holds
        for m in loaded(base):
            if _tag(m["name"]) != _tag(model):   # Ollama lists an untagged pull as name:latest (AG-P2-1)
                unload(m["name"], base)
    except Exception:
        pass
    body = {"model": model, "messages": msgs, "stream": False,
            "options": {"num_ctx": ctx, "num_predict": cap, "temperature": float(call["temperature"])}}
    think = THINK[next((r.get("think") or "" for r in read("voices.csv") if r["model"] == model), "")]
    if think is not None:
        body["think"] = think
    req = urllib.request.Request(base + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        got = json.load(r)
    if got.get("done_reason") == "length":
        raise CutOff("cut off at %s tokens (num_predict)" % (got.get("eval_count") or cap))
    return got["message"]["content"]


def sender(d, community):
    s = speakers(d)[community]
    return "%s for %s" % (s["name"].split()[0], s["community_name"])


def run(d, jobs, state, now, ram_gb, installed, say, write_team, ask=chat, box="", log=print, still_mine=None):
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
                               "%s/%s" % (j["community"], j["duty"]))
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
            foot = I.footer(d, j["community"])
            bus_limit = I.packet_int(d, "bus-max-chars", 3000)
            text = I.fit_bus(text, foot, bus_limit) if j["where"] == "bus" else "%s\n\n%s" % (text, foot)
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    p = sub.add_parser("plan")
    p.add_argument("--ram", type=int, default=0)
    b = sub.add_parser("batch")
    b.add_argument("out")
    b.add_argument("boxes", nargs="+")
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


if __name__ == "__main__":
    sys.exit(main())
