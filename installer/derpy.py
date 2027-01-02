#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""derpy: run DERPYBase on your own computer. No AI agents, no accounts, nothing leaves your machine.

  derpy                      open Derpy Home in your browser (the launcher; Ctrl+C stops it)
  derpy open TOOL            open one piece directly: studio, pipeline, architecture, tower, journeys, campaign,
                             blend, improve, io, apps  (derpy list shows which ones this copy has)
  derpy list                 what this copy can open, rebuild and run
  derpy rebuild TOOL         regenerate a page from its rows (studio, pipeline, architecture)
  derpy bring-in FILE        plan a file (CSV, Excel, Parquet, JSON lines, SQLite...): nothing loads until approved
  derpy approve NAME [COLUMN --meaning M]   approve columns of a planned file (all of them without COLUMN)
  derpy load NAME            load the approved columns into your store, through the kernel's gate
  derpy send-out FORMAT      export your store: xlsx, csv, parquet, sqlite, postgres (each target is read back)
  derpy dossier new          your own dossier (--example copies the invented person); then add, set, tailor, scaffold
  derpy studio               see your own data in a Studio page (fields, meanings, charts, plain-words questions)
  derpy demo io|blend        run the data in/out road or the Tableau blend demo into your workspace
  derpy postgres start|stop|status|url    a private local PostgreSQL (installed with the Postgres option)
  derpy add postgres|everything           add an option later, without running the installer again
  derpy start | stop         run Derpy Home in the background (for AI agents and shortcuts) and print its address
  derpy connect [--join]     link this computer with your others through a folder they share (Google Drive...)
  derpy front [--name N]     make this a front PC: join the link a bigger computer made, wake no helpers here,
                             and hand heavy work to the others (rows: profiles.csv)
  derpy ask BOX TEXT         hand work to a linked computer (derpy ask beast -- rebuild my Studio); its helpers wake
  derpy share on --for BOX|ADDRESS   let one front PC on your home network use this computer's Home (off by
                             default; firewall rule for that one address, Private networks only; rows: share-rows.csv)
  derpy share off            close it: stop listening, remove the firewall rule, retire the pairing code
  derpy share                what the LAN view opens right now, in plain words
  derpy view BOX             on the front PC: open BOX's Home through its LAN view
  derpy digest [--last N] [--routes CSV]  jobs and messages by thread, --draft KIND JOB BRIEF RESULT previews a job
  derpy connected            which computers are linked, and the digest to compare between them
  derpy seal JOB FILE... --from PARTICIPANT [--reveal]   seal a blind submission or unlock the round
  derpy disconnect           stop keeping this computer in step (the link and its history stay)
  derpy agents [APP]         which agent app to use (codex, antigravity, claude, chatgpt): folder and safe mode
  derpy agents --setup       write AGENTS.md (and CLAUDE.md, GEMINI.md) into your workspace for any agent you open there,
                             and let the five-minute check wake each agent app when the link has news for it
  derpy agents --wake [on|off] [APP]      which agents wake by timer (rows: agent-runners.csv)
  derpy agents --install [APP]            add an agent's command line with its maker's installer (claude, codex, antigravity)
  derpy sandbox [--net] IMAGE [CMD]           run CMD in a throwaway container with only the workspace mounted
  derpy say TEXT [--from APP] [--to MEMBER]   post on the link; derpy inbox shows what was said
  derpy majordomo [status]   recovery: which duty is covered by whom (owner: appoint/pause/resume/reconcile)
  derpy majordomo witness [--check]   the end-to-end recovery witness on a disposable duty
  derpy voices [on|off]      the five communities' voices: which computer they speak from, and each one's model
  derpy voices --pull        download (with Ollama) the models this computer's voices would use; big downloads
  derpy voices --try COMMUNITY DUTY   one voice's duty now on the latest messages, printed with its seconds, not posted
  derpy voices --ps          what Ollama holds in memory, and the voices' last log lines
  derpy voices --box NAME    speak from that computer instead of the one with the most memory (--box auto undoes)
  derpy ai                   which AI can plan your Studio dashboards: local models found running, and the rest
  derpy doctor               check the install, one line per check
  derpy update               fetch the newest DERPYBase; your workspace and database are kept
  derpy update --refresh     reinstall master with data tools and existing timer and PostgreSQL choices
  derpy update --auto on|off let it update itself from GitHub every six hours (asked at install; default off)
  derpy uninstall [--everything]          remove DERPYBase (your workspace stays unless --everything)

Everything runs as a visible pipeline: each step says what it read, what it wrote and its check.
The launcher itself is standard library only. Home listens on 127.0.0.1 and asks for a per-run token.
"""
import csv
import getpass
import http.server
import io
import json
import os
import platform
import re
import secrets
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)   # Windows opens a console per child otherwise, over whoever is at the PC

VERSION = "0.1.0"
HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WINDOWS = platform.system() == "Windows"

# pythonw (the windowless Python the scheduled link check uses) gives a program no stdout or stderr at all, and
# the first print or isatty would crash it before it did anything. Give it somewhere harmless to write.
if sys.stdout is None or sys.stderr is None:
    _null = open(os.devnull, "w", encoding="utf-8")
    sys.stdout = sys.stdout or _null
    sys.stderr = sys.stderr or _null

# Windows pipes default to the ANSI code page, which has no ✓; never let a tick crash a step.
for _stream in (sys.stdout, sys.stderr):
    try:
        if not _stream.isatty():
            _stream.reconfigure(encoding="utf-8", errors="replace")
        else:
            _stream.reconfigure(errors="replace")
    except (AttributeError, ValueError, OSError):
        pass


def _default_home():
    if os.environ.get("DERPY_HOME"):
        # absolute and tidy: the Windows shim passes "<home>\\bin\\..", which rmdir can't remove
        return Path(os.path.abspath(os.path.expanduser(os.environ["DERPY_HOME"])))
    if REPO.name == "app" and (REPO.parent / ".derpybase-home").exists():   # <home>/app/installer/derpy.py
        return REPO.parent
    if WINDOWS and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "DERPYBase"
    return Path.home() / ".derpybase"


HOME = _default_home()
CONFIG = HOME / "config.json"
MARKER = HOME / ".derpybase-home"            # written by the installers; uninstall deletes only a folder that has it


def _configured_work():
    try:
        return json.loads(CONFIG.read_text("utf-8-sig")).get("work")
    except (OSError, ValueError, AttributeError):
        return None


WORK = Path(os.environ.get("DERPY_WORK") or _configured_work() or (Path.home() / "DERPYBase")).expanduser()
# Your database is your data, so it lives in the workspace and survives an uninstall (unless --everything).
PGDATA = WORK / "postgres-data"

# Every piece the launcher knows. A piece shows up only when its files exist in this copy, so the
# launcher keeps working as pull requests land on master or move things.
TOOLS = [
    # key, title, kicker, blurb, page, thumbnail, rebuild script
    ("studio", "DERPYBase Studio", "Your fields, explained",
     "Like the data pane in Tableau or Power BI, drawn as pictures: every field, what it means, how they connect. Build charts from it.",
     "semantic-layer/ux/studio.html", "docs/images/semantic-studio-build.png", "semantic-layer/ux/studio_bridge.py"),
    ("pipeline", "From messy files to clean tables", "The whole road",
     "Follow messy files from arrival to clean tables: what got in, what was held back and why, and who decided.",
     "semantic-layer/ux/pipeline.html", "docs/images/pipeline-gate.png", "semantic-layer/ux/pipeline_bridge.py"),
    ("architecture", "How all the pieces fit", "The whole architecture",
     "How DERPYBase works, in one animated picture: many files in, one careful check, one store, every view out.",
     "semantic-layer/ux/architecture.html", "docs/images/architecture-hourglass-shape.png",
     "semantic-layer/ux/architecture_bridge.py"),
    ("tower", "How one table holds everything", "One tall table",
     "Why one tall table can become any table you need: watch the facts stack up, then regroup.",
     "semantic-layer/ux/tall_table.html", "docs/images/tall-table-tower.gif", None),
    ("journeys", "Studio on patient journeys", "Studio example",
     "A week of invented hospital visits, each patient a moving dot: a showcase of what the charts can do.",
     "semantic-layer/ux/journeys/journeys.html", "docs/images/patient-journeys.gif", None),
    ("campaign", "Studio on a game campaign", "Studio example",
     "The same Studio on a tabletop campaign: an advisor for your next level.",
     "semantic-layer/campaign/studio-campaign.html", "docs/images/campaign-level-up.png", None),
    ("blend", "Tableau: a tidy data pane on your database", "BI module · Tableau",
     "Give Tableau a tidy data pane on your own database: folders, field order, descriptions and drill paths, ready to open.",
     "modules/bi-blend/blend.html", "docs/images/bi-blend-semantic-layer.png", None),
    ("improve", "Tableau: fix up a data source you already have", "BI module · Tableau",
     "Bring in a Tableau data source you already use, see what is missing, fill it in, and get one file back for Tableau.",
     "modules/bi-improve/improve.html", "docs/images/bi-improve-your-tableau-semantic-layer.gif", None),
    ("io", "Data in and out", "Import and export",
     "Bring data in from files and databases, send it out to Excel, CSV, Parquet or Postgres, each copy checked against the original.",
     "modules/data-io/io.html", "docs/images/data-io-road.png", None),
    ("dossier", "Your dossier", "Job hunt and beyond",
     "Applications, skills, a timeline of your life and a tailored resume for each posting, all from your own rows. It stays on this computer.",
     "modules/dossier/sample/out/app.html", "docs/images/dossier-flow.png", None),
    ("apps", "Apps made of rows", "Apps",
     "Work tracking, CRM, a data catalog and more, each one an app built from the same rows.",
     "apps/rowapp/shell.html", "docs/images/apps-made-of-rows.png", None),
]


C = {"o": "\033[38;5;208m", "k": "\033[38;5;236m", "g": "\033[32m", "r": "\033[31m", "y": "\033[33m",
     "b": "\033[1m", "d": "\033[2m", "x": "\033[0m", "p": "\033[38;5;99m"}
if not sys.stdout.isatty() or os.environ.get("NO_COLOR") or (WINDOWS and not os.environ.get("WT_SESSION")
                                                               and not os.environ.get("TERM")):
    C = {k: "" for k in C}

TIGER = r"""
{o}      /\_/\  {k}  ___{x}
{o}     ( {x}o{o}.{x}O{o} ) {k} / _ \ {x}{b}  DERPYBase{x}
{o}      > {p}^{o} <  {k}| |_| |{x}  {d}every fact is a row{x}
{o}     /|{k}|||{o}|\  {k}\___/{x}
"""


def say(msg="", end="\n"):
    for key, code in C.items():          # replace, not str.format: paths and data may contain braces
        msg = msg.replace("{%s}" % key, code)
    print(msg, end=end, flush=True)


def step(n, text):
    say("{o}{b}%s{x} %s" % (n, text))


def ok(text):
    say("  {g}✓{x} %s" % text)


def bad(text):
    say("  {r}✗{x} %s" % text)


def note(text):
    say("  {d}%s{x}" % text)


# --------------------------------------------------------------------------------------------- config

def load_config():
    try:
        text = CONFIG.read_text("utf-8-sig")              # PowerShell 5.1 writes a BOM
    except OSError:
        return {}
    try:
        return json.loads(text)
    except ValueError:
        # Never save over a file we couldn't read: it may hold the database password. Keep it aside.
        aside = CONFIG.with_name("config.unreadable-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
        try:
            os.replace(CONFIG, aside)
            sys.stderr.write("derpy: config.json couldn't be read; kept it as %s\n" % aside.name)
        except OSError:
            pass
        return {}


def save_config(cfg):
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2, sort_keys=True), "utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, CONFIG)


def tools():
    out = []
    for key, title, kicker, blurb, page, thumb, rebuild in TOOLS:
        if (REPO / page).exists():
            out.append({"key": key, "title": title, "kicker": kicker, "blurb": blurb, "page": page,
                        "href": "/dossier/" if key == "dossier" else "/app/" + page,
                        "thumb": thumb if thumb and (REPO / thumb).exists() else None,
                        "rebuild": rebuild if rebuild and (REPO / rebuild).exists() else None})
    return out


def tool(key):
    for t in tools():
        if t["key"] == key:
            return t
    known = ", ".join(t["key"] for t in tools())
    raise SystemExit("derpy: no piece called %r in this copy (it has: %s)" % (key, known))


def has_module(name):
    try:
        __import__(name)
        return True
    except Exception:
        return False


def py_env():
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    pgb = pg_bin_dir()
    if pgb:                                   # the modules find psql on PATH; this one is the private server's
        env["PATH"] = str(pgb) + os.pathsep + env.get("PATH", "")
    env.setdefault("RUNTIME__DLTHUB_TELEMETRY", "false")
    pg = load_config().get("postgres") or {}
    if pg.get("password") and not os.environ.get("DERPY_PG_URL"):
        # The steps' URLs carry no password (AG-P1-13d). Ours wins over one already set: GitHub's Windows runners
        # set PGPASSWORD for their own Postgres, and the private server's step then failed to sign in.
        env["PGPASSWORD"] = pg["password"]
    return env


def open_path(p):
    p = str(p)
    try:
        if WINDOWS:
            os.startfile(p)  # noqa: S606 - opening the user's own file in their own app
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", p])
        else:
            subprocess.Popen(["xdg-open", p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


def open_url(url):
    if os.environ.get("DERPY_NO_BROWSER"):
        return False
    try:
        return webbrowser.open(url)
    except Exception:
        return False


# --------------------------------------------------------------------------------------------- jobs

class Job:
    """One subprocess run whose output the Home page can follow line by line."""
    jobs = {}
    lock = threading.Lock()

    def __init__(self, title, steps):
        self.id = secrets.token_hex(6)
        self.title = title
        self.steps = steps          # [(label, argv, cwd)]
        self.lines = []
        self.state = "running"
        self.result = {}
        with Job.lock:
            Job.jobs[self.id] = self

    def log(self, line):
        self.lines.append(line.rstrip("\n"))

    def run(self, after=None):
        def go():
            for i, (label, argv, cwd) in enumerate(self.steps, 1):
                self.log("§ %d/%d %s" % (i, len(self.steps), label))
                rc = run_streaming(argv, cwd, self.log)
                if rc != 0:
                    self.log("✗ stopped at step %d: %s (exit %d)" % (i, label, rc))
                    missing = sorted(set(re.findall(r"No module named '([A-Za-z0-9_]+)", "\n".join(self.lines))))
                    if missing:
                        self.log("✗ in plain words: this needs %s, which comes with the data tools: "
                                 "derpy add everything" % ", ".join(missing))
                    self.state = "failed"
                    return
                self.log("✓ %s" % label)
            if after:
                try:
                    self.result = after() or {}
                except Exception as e:  # shown to the person, never swallowed
                    self.log("✗ %s" % e)
                    self.state = "failed"
                    return
            self.state = "done"
        threading.Thread(target=go, daemon=True).start()
        return self

    def view(self, since=0):
        return {"id": self.id, "title": self.title, "state": self.state, "lines": self.lines[since:],
                "next": len(self.lines), "result": self.result}


def run_streaming(argv, cwd, log):
    try:
        p = subprocess.Popen(argv, cwd=str(cwd), env=py_env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace")
    except OSError as e:
        log("could not start %s: %s" % (argv[0], e))
        return 127
    with p.stdout:
        for line in p.stdout:
            log(line)
    return p.wait()


def run_cli(argv, cwd):
    return run_streaming(argv, cwd, lambda line: print("  " + line.rstrip("\n"), flush=True))


# --------------------------------------------------------------------------------------------- data in / out

IO = REPO / "modules" / "data-io"
STORE = WORK / "my-store"
SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_name(name):
    name = SAFE.sub("-", Path(name).name).strip("-.") or "file"
    return name[:80]


def intake_dir(name):
    return WORK / "intake" / safe_name(Path(name).stem if "." in name else name)


def plan_steps(src):
    return [("plan %s: one mapping row per column, nothing loads yet" % Path(src).name,
             [sys.executable, str(IO / "bring_in.py"), "plan", str(src), str(intake_dir(Path(src).name))], IO)]


def read_plan(name):
    d = intake_dir(name)
    m = d / "mapping.csv"
    if not m.exists():
        raise ValueError("nothing planned under %r yet: derpy bring-in FILE first" % name)
    with m.open(newline="", encoding="utf-8") as f:
        log = list(csv.DictReader(f))
    # mapping.csv is append-only: an approval adds a row. Show each column once, as its latest row says.
    latest = {}
    for r in log:
        latest[(r["stream"], r["column"])] = r
    rows = list(latest.values())
    review = (d / "review.md").read_text("utf-8") if (d / "review.md").exists() else ""
    src = (d / "source.txt").read_text("utf-8").strip() if (d / "source.txt").exists() else ""
    receipts = {}
    for r in d.glob("receipt-*.json"):
        try:
            receipts[r.stem[len("receipt-"):]] = json.loads(r.read_text("utf-8"))
        except ValueError:
            pass
    blanks = _review_blanks(review)
    for r in rows:
        r["blanks"] = blanks.get((r["stream"], r["column"]), 0)
    return {"name": d.name, "rows": rows, "review": review, "source": src, "receipts": receipts}


def _review_blanks(review):
    """Blank counts per (stream, column), read from bring_in's review.md table (mapping.csv doesn't keep them)."""
    out, stream = {}, None
    for line in review.splitlines():
        m = re.match(r"## (.+?) \(\d+ rows\)", line)
        if m:
            stream = m.group(1)
            continue
        m = re.match(r"\| `([^`]+)` \|(.*)", line)
        if m and stream:
            cells = [c.strip() for c in m.group(2).split(" | ")]
            if len(cells) >= 5 and cells[4].isdigit():
                out[(stream, m.group(1))] = int(cells[4])
    return out


def approve_steps(name, approvals):
    """approvals: [{target, meaning?}]; empty target list = every row."""
    d = intake_dir(name)
    by = "%s (via derpy)" % (getpass.getuser() or "a person")
    steps = []
    for a in approvals:
        argv = [sys.executable, str(IO / "bring_in.py"), "approve", str(d / "mapping.csv"), a["target"], "--by", by]
        for flag in ("meaning", "attr", "type", "allowed", "role"):
            if a.get(flag):
                argv += ["--" + flag.replace("_", "-"), a[flag]]
        if a.get("blank_meaning"):
            argv += ["--blank-meaning", a["blank_meaning"]]
        steps.append(("approve %s" % a["target"], argv, IO))
    return steps


def load_steps(name):
    d = intake_dir(name)
    src = (d / "source.txt").read_text("utf-8").strip()
    return [("load the approved columns through the kernel's gate into %s" % STORE.name,
             [sys.executable, str(IO / "bring_in.py"), "load", src, str(d / "mapping.csv"), str(STORE)], IO)]


FORMATS = {
    "xlsx": ("Excel workbook", lambda out: "xlsx:" + str(out / (export_stem() + ".xlsx")), "openpyxl"),
    "csv": ("CSV + CSVW sidecars", lambda out: "csv:" + str(out), None),
    "parquet": ("Parquet", lambda out: "parquet:" + str(out), "pyarrow"),
    "sqlite": ("SQLite database", lambda out: "sqlite:///" + str(out / (export_stem() + ".db")), None),
}


def export_stem():
    """Name a single-file export after what's in it (members.xlsx); my-store when the store holds several kinds."""
    kinds = set()
    for m in (WORK / "intake").glob("*/mapping.csv"):
        try:
            with m.open(newline="", encoding="utf-8") as f:
                kinds |= {r["stream"] for r in csv.DictReader(f) if r.get("status", "").startswith("approved")}
        except (OSError, KeyError, csv.Error):
            pass
    return safe_name(kinds.pop()) if len(kinds) == 1 else STORE.name


def keep_latest(out, fmt):
    """exports/latest-FORMAT/ always holds the newest export, so a file reopened in Excel has a stable path."""
    latest = WORK / "exports" / ("latest-" + fmt)
    try:
        if latest.exists():
            shutil.rmtree(latest)
        shutil.copytree(out, latest)
    except OSError as e:          # e.g. the old copy is open in Excel on Windows: keep going, the dated folder is there
        note("couldn't refresh %s (%s); the new export is in %s" % (latest, e.strerror or e, out))


def export_steps(fmt):
    if not store_exists():
        raise ValueError("your store is empty: bring in a file first")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out = WORK / "exports" / ("%s-%s" % (fmt, stamp))
    if fmt == "postgres":
        url = pg_url(required=True, password=False)
        target = url + ("&" if "?" in url else "?") + "schema=derpy_my_store"
        out.mkdir(parents=True, exist_ok=True)
        argv = [sys.executable, str(IO / "send_out.py"), str(STORE), target, "--out", str(out)]
        return out, [("send out to your local Postgres, schema derpy_my_store, then read it back", argv, IO)]
    if fmt not in FORMATS:
        raise ValueError("unknown format %r (try: %s, postgres)" % (fmt, ", ".join(FORMATS)))
    label, target, need = FORMATS[fmt]
    if need and not has_module(need):
        raise ValueError("%s needs %s, which comes with the data tools: derpy add everything" % (label, need))
    out.mkdir(parents=True, exist_ok=True)
    argv = [sys.executable, str(IO / "send_out.py"), str(STORE), target(out), "--out", str(out)]
    return out, [("send out as %s, then read it back" % label, argv, IO)]


# Studio on your own store: the generator lives with Studio (semantic-layer/ux); Home only runs it.
STUDIO_GEN = REPO / "semantic-layer" / "ux" / "store_studio.py"
STUDIO_OUT = WORK / "studio" / "my-store.html"
# Your dossier: its rows live in your workspace; the module in the repo holds the app and the one door for changes.
DOSSIER = WORK / "dossier"
DOSSIER_CLI = REPO / "modules" / "dossier" / "dossier.py"


def dossier(*args, check=True):
    """Run the dossier module on your own folder. Returns (ok, its output)."""
    r = subprocess.run([sys.executable, str(DOSSIER_CLI), *args, "--dir", str(DOSSIER)], capture_output=True, creationflags=NO_WINDOW,
                       text=True, encoding="utf-8", errors="replace", env=py_env())
    text = (r.stdout + r.stderr).strip()
    saved = r.returncode == 0 or r.returncode == 1 and "\npage: " in "\n" + r.stdout   # 1: saved, part of it held
    if check and not saved:
        raise ValueError(re.sub(r"^dossier: ", "", text.split("\ndossier: ")[-1]) if text else "the dossier module failed")
    return r.returncode == 0, text


def dossier_post(body):
    action = body.get("action")
    if action == "new":
        return {"ok": dossier("new", *(["--example"] if body.get("example") else []))[0]}
    if action == "save":   # rows the page's own gate passed; the module's gate decides again, and stamps them yours
        rows = body.get("rows")
        if not isinstance(rows, list) or not rows or len(rows) > 500 or not all(
                isinstance(r, dict) and all(isinstance(r.get(k), str) for k in ("entity", "attr", "value")) for r in rows):
            raise ValueError("nothing to save")
        inbox = DOSSIER / "inbox"
        inbox.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix="from-home-%s-" % time.strftime("%Y%m%d-%H%M%S"), suffix=".csv", dir=inbox)
        f = Path(name)
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as out:
            w = csv.writer(out)
            w.writerow(["entity", "attr", "value"])
            w.writerows([r["entity"], r["attr"], r["value"]] for r in rows)
        ok_, text = dossier("take", str(f), "--mine")
        return {"ok": ok_, "held": [ln[6:] for ln in text.splitlines() if ln.startswith("HELD  ")]}
    if action in ("tailor", "brief"):
        dossier(action)
        return {"ok": True, "rel": rel_work(DOSSIER / "out" / ("documents" if action == "tailor" else ""))}
    raise ValueError("unknown dossier action")


def studio_steps():
    if not STUDIO_GEN.exists():
        raise ValueError("this version of DERPYBase has no Studio page for your own data yet: derpy update")
    if not store_exists():
        raise ValueError("bring in a file first: then Studio has your data to show")
    STUDIO_OUT.parent.mkdir(parents=True, exist_ok=True)
    return [("build a Studio page from your store", [sys.executable, str(STUDIO_GEN), str(STORE), str(STUDIO_OUT)],
             STUDIO_GEN.parent)]


def store_exists():
    return STORE.exists() and (STORE.is_file() and STORE.stat().st_size > 0 or STORE.is_dir() and any(STORE.iterdir()))


def receipt_summary(out):
    r = out / "receipt.json"
    if not r.exists():
        return {}
    data = json.loads(r.read_text("utf-8"))
    files = [p.name for p in sorted(out.iterdir()) if p.is_file() and p.name != "receipt.json"]
    latest = WORK / "exports" / ("latest-" + Path(out).name.split("-")[0])
    return {"folder": str(out), "rel": rel_work(out), "tables": data.get("tables", []), "files": files,
            "latest": str(latest) if latest.is_dir() and not Path(out).name.startswith("latest-") else ""}


def rel_work(p):
    try:
        return Path(p).resolve().relative_to(WORK.resolve()).as_posix()
    except ValueError:
        return None


# --------------------------------------------------------------------------------------------- postgres

def pg_bin_dir():
    try:
        # pgserver (Apache-2.0) ships PostgreSQL's own binaries (PostgreSQL License). Find them without importing
        # pgserver: its import sets up locks and runtime folders that derpy doesn't use.
        import importlib.util
        spec = importlib.util.find_spec("pgserver")
        if spec and spec.submodule_search_locations:
            b = Path(list(spec.submodule_search_locations)[0]) / "pginstall" / "bin"
            if b.is_dir():
                return b
    except Exception:
        pass
    if os.environ.get("DERPY_PG_BIN"):
        return Path(os.environ["DERPY_PG_BIN"])
    found = shutil.which("pg_ctl")
    return Path(found).parent if found else None


def _ascii_path(p, copy_to=None):
    """PostgreSQL on Windows finds its own files through the ANSI code page, so a folder like
    C:\\Users\\José breaks it. Use the 8.3 short name when the disk has them; otherwise, if allowed,
    copy the folder to an ASCII place under ProgramData (which any user may create folders in)."""
    p = Path(p)
    if not WINDOWS or str(p).isascii():
        return p
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(32768)
        if ctypes.windll.kernel32.GetShortPathNameW(str(p), buf, len(buf)) and buf.value.isascii():
            return Path(buf.value)
    except Exception:
        pass
    if copy_to is None:
        return p
    import hashlib
    base = Path(os.environ.get("ProgramData") or "C:\\ProgramData") / "DERPYBase"
    dest = base / ("%s-%s" % (copy_to, hashlib.sha1(str(p).encode("utf-8")).hexdigest()[:10]))
    if not (dest / ".complete").exists():
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(p, dest)
        (dest / ".complete").write_text(str(p), "utf-8")
    return dest


def pg_exe(name):
    d = pg_bin_dir()
    if d and WINDOWS and not str(d).isascii():
        d = _ascii_path(d.parent, copy_to="postgres") / d.name    # the whole pginstall (bin, lib, share)
    if not d:
        raise RuntimeError("no PostgreSQL here: reinstall with the Postgres option, or point "
                           "DERPY_PG_URL at a server you already run")
    exe = d / (name + (".exe" if WINDOWS else ""))
    if not exe.exists():
        raise RuntimeError("PostgreSQL's %s is missing from %s" % (name, d))
    return str(exe)


def free_port(start):
    for port in range(start, start + 200):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                if not WINDOWS:
                    # Same flag http.server sets, so a port left in TIME_WAIT
                    # by the last run still counts as free.
                    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("no free port near %d" % start)


def pg_running(cfg=None):
    cfg = cfg or load_config()
    pg = cfg.get("postgres")
    if not pg:
        return False
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", pg["port"])) == 0


def pg_url(required=False, password=True):
    """The local Postgres URL. password=False for a step's argv (anyone can read a command line with `ps`):
    py_env() hands the password over in PGPASSWORD, which psql, psycopg and send_out all read."""
    if os.environ.get("DERPY_PG_URL"):
        return os.environ["DERPY_PG_URL"]
    cfg = load_config()
    pg = cfg.get("postgres")
    if pg and pg_running(cfg):
        return "postgresql://%s%s@127.0.0.1:%d/%s" % (pg["user"], ":" + pg["password"] if password else "",
                                                      pg["port"], pg["db"])
    if required:
        raise ValueError("your local Postgres isn't running: derpy postgres start")
    return None


def pg_start(log=print):
    if not WINDOWS and hasattr(os, "geteuid") and os.geteuid() == 0:
        raise RuntimeError("PostgreSQL won't run as root. Run derpy as your everyday user")
    cfg = load_config()
    pg = cfg.get("postgres") or {}
    if pg and pg_running(cfg):
        log("already running on 127.0.0.1:%d" % pg["port"])
        return pg_url()
    env = dict(os.environ)
    if not (PGDATA / "PG_VERSION").exists():
        pg = {"user": "derpy", "db": "derpy", "password": secrets.token_urlsafe(18), "port": free_port(54329)}
        PGDATA.mkdir(parents=True, exist_ok=True)            # initdb accepts an empty folder
        pw = PGDATA.parent / ".derpy-pgpw"
        pw.write_text(pg["password"], "utf-8")
        try:
            log("creating your database cluster in %s" % PGDATA)
            r = subprocess.run([pg_exe("initdb"), "-D", str(_ascii_path(PGDATA)), "-U", pg["user"], "--pwfile",
                                str(_ascii_path(pw)), "--auth=scram-sha-256", "-E", "UTF8", "--no-locale"], env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            if r.returncode != 0:
                shutil.rmtree(PGDATA, ignore_errors=True)       # a half-made cluster would block the next try
                raise RuntimeError("PostgreSQL couldn't create its database folder:\n%s" % r.stdout.strip())
        finally:
            pw.unlink(missing_ok=True)
        with open(PGDATA / "postgresql.conf", "a", encoding="utf-8") as f:
            f.write("\n# derpy: private to this computer\nlisten_addresses = '127.0.0.1'\nport = %d\n"
                    "unix_socket_directories = ''\n" % pg["port"])
        cfg["postgres"] = pg
        save_config(cfg)
        fresh = True
    else:
        fresh = False
        if not pg:
            raise RuntimeError("%s exists but derpy has no record of it; move it aside and start again" % PGDATA)
    log("starting PostgreSQL on 127.0.0.1:%d" % pg["port"])
    data = _ascii_path(PGDATA)
    # pg_ctl's output goes to a file, never a pipe: the server it starts inherits the handles and keeps them
    # open, so on Windows a pipe would never reach end-of-file and this would wait forever.
    start_log = PGDATA / "derpy-start.log"
    with open(start_log, "wb") as out:
        r = subprocess.run([pg_exe("pg_ctl"), "-D", str(data), "-l", str(data / "derpy-server.log"), "-w", "-t", "60",
                            "start"], env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        raise RuntimeError("PostgreSQL didn't start:\n%s\n(see %s)" % (
            start_log.read_text("utf-8", "replace")[-2000:], PGDATA / "derpy-server.log"))
    if fresh:
        env["PGPASSWORD"] = pg["password"]
        subprocess.run([pg_exe("createdb"), "-h", "127.0.0.1", "-p", str(pg["port"]), "-U", pg["user"], pg["db"]],
                       check=True, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log("created database %s" % pg["db"])
    return pg_url()


def pg_stop(log=print):
    if not (PGDATA / "PG_VERSION").exists():
        log("no local Postgres to stop")
        return
    subprocess.run([pg_exe("pg_ctl"), "-D", str(_ascii_path(PGDATA)), "-m", "fast", "-w", "stop"],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    log("stopped")


# --------------------------------------------------------------------------------------------- demos

BLEND = REPO / "modules" / "bi-blend"


DEMO_NEEDS = {"io": ("dlt", "pyarrow", "openpyxl"), "blend": ()}


def demo_missing(which):
    return [m for m in DEMO_NEEDS.get(which, ()) if not has_module(m)]


def demo_steps(which):
    missing = demo_missing(which)
    if missing:
        raise ValueError("this demo needs the data tools (%s): click Add data tools, or run derpy add everything"
                         % ", ".join(missing))
    if which == "io":
        out = WORK / "demos" / "data-in-and-out"
        argv = [sys.executable, str(IO / "demo.py"), str(out)]
        url = pg_url(password=False)
        if url:
            argv += ["--pg", url]
        return out, [("the whole road: five sources in, one gate, every target read back", argv, IO)]
    if which == "blend":
        out = WORK / "demos" / "tableau-blend"
        url = pg_url(required=True, password=False)
        steps = [("build the invented Heronwood warehouse in your local Postgres",
                  [sys.executable, str(BLEND / "demo_warehouse.py"), "postgres", url, str(out)], BLEND),
                 ("write the Tableau workbook: folders, drill paths and meanings from rows",
                  [sys.executable, str(BLEND / "blend.py"), "publish", url + "?schema=heronwood",
                   str(out / "metadata.csv"), str(out / "tableau"), "--synthetic",
                   "--witness", "paid=dim_payer.payer_code"], BLEND)]
        return out, steps
    raise ValueError("demos: io, blend")


# --------------------------------------------------------------------------------------------- doctor

def network_checks(timeout=6, reach=None):
    """Can this computer reach the hosts DERPYBase needs (rows in net-hosts.csv)? Names the blocked host, so a
    person knows exactly what a firewall, proxy or VPN is stopping."""
    def default_reach(host):
        import urllib.error
        import urllib.request
        req = urllib.request.Request("https://%s/" % host, method="HEAD", headers={"User-Agent": "derpy"})
        try:
            urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError:
            pass                                     # it answered: reachable
        return True
    out = []
    with open(HERE / "net-hosts.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                good, why = bool((reach or default_reach)(r["host"])), ""
            except Exception as e:
                good, why = False, "%s: %s" % (type(e).__name__, str(e)[:120])
            out.append({"name": r["host"], "ok": good, "detail": r["needed_for"] if good else
                        "can't reach it (%s); %s" % (why, r["needed_for"]),
                        "fix": "" if good else "let this computer reach https://%s (firewall, proxy or VPN), or ask "
                                               "whoever runs the network" % r["host"]})
    return out
# Bring your own AI: the choices are Studio's own rows (semantic-layer/ux/byom/providers.csv). derpy only looks for
# local servers on this computer (GET /models on loopback); it never calls a cloud model and never holds a key.
AI_ROWS = REPO / "semantic-layer" / "ux" / "byom" / "providers.csv"


def ai_rows():
    if not AI_ROWS.is_file():
        return []
    with AI_ROWS.open(newline="", encoding="utf-8") as f:
        return sorted(csv.DictReader(f), key=lambda r: int(r["order"] or 99))


def ai_not_chat():
    """Lowercase name patterns for models that can't write a plan (Studio's byom/not_chat.csv)."""
    path = AI_ROWS.parent / "not_chat.csv"
    if not path.is_file():
        return ()
    with path.open(newline="", encoding="utf-8") as f:
        return tuple(r["pattern"].lower() for r in csv.DictReader(f) if r.get("pattern"))


def ai_chatty(model_id, patterns=None):
    """False for embedding and other models that can't write a plan (Studio's byom/not_chat.csv)."""
    if not model_id:
        return False
    pats = ai_not_chat() if patterns is None else patterns
    low = str(model_id).lower()
    return not any(p in low for p in pats)


def ai_probe(row, timeout=1.0):
    """The chat models a local server lists ([] if it has none), or None when nothing answers. Loopback only."""
    url = (row.get("base_url") or "").rstrip("/")
    host = urllib.parse.urlsplit(url).hostname
    if not url or host not in ("localhost", "127.0.0.1", "::1"):
        return None
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url + "/models", timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8") or "{}")
        pats = ai_not_chat()
        items = data.get("data", []) if isinstance(data, dict) else []
        return [m["id"] for m in items if isinstance(m, dict) and m.get("id") and ai_chatty(m["id"], pats)]
    except (OSError, ValueError):
        return None


def ai_local():
    return [(r, ai_probe(r)) for r in ai_rows() if r["kind"] in ("local", "builtin") and r["base_url"] and r["status"] == "ready"]


def ai_report():
    rows = ai_rows()
    if not rows:
        say("This copy has no AI choices yet: derpy update")
        return 1
    say("Studio's ask box can plan dashboards with the built-in rules (always there), or with an AI you choose.")
    say("Pick it beside the ask box in Studio. Pages Home serves are on 127.0.0.1, which local servers allow as is.\n")
    say("On this computer:")
    for r, models in ai_local():
        if models is not None:
            if r["kind"] == "local" and not models:
                say("  {y}○{x} %-38s running at %s (no chat models yet)" % (r["name"], r["base_url"]))
                hint = ("ollama pull %s" % (r["model"] or "a chat model")) if r["id"] == "ollama" else ("load a chat model in %s" % r["name"].split(" (")[0])
                note("    → it has no chat model yet (embedding models can't plan): " + hint)
            else:
                ok("%-38s running at %s%s" % (r["name"], r["base_url"], (": " + ", ".join(models[:6])) if models else ""))
                if r["model"] and models and r["model"] not in models:
                    note("    → %s isn't installed; Studio will use the closest one it has: pick it in Studio's Model box" % r["model"])
        else:
            say("  {y}○{x} %-38s not running%s" % (r["name"], (" (" + r["get_it"] + ")") if r["get_it"] else ""))
            if r["kind"] == "builtin" and r.get("origin_note"):
                note("    → " + r["origin_note"])     # the row says how to start it (core line: no module path here)
    say("\nIn the cloud, with your own key (typed into Studio, kept in your browser, sent only to that provider):")
    for r in rows:
        if r["kind"] == "cloud":
            say("  · %-38s %s" % (r["name"], r["get_it"]))
    note("\nHow to set up each one: docs/32-bring-your-own-ai.md")
    return 0


def doctor_checks(probe_ai=True):
    """probe_ai=False for Home's /api/status: probing loopback AI servers from inside Home's own request took past
    derpy start's 1.5 s answer check on Windows (a refused port costs about a second there each, and Savant's row
    names Home's own port 8765), so Home never looked started. derpy doctor and derpy ai still probe."""
    cfg = load_config()
    checks = []

    def add(name, good, detail, fix=""):
        checks.append({"name": name, "ok": bool(good), "detail": detail, "fix": fix})

    add("Python", sys.version_info >= (3, 9), "%s at %s" % (platform.python_version(), sys.executable),
        "DERPYBase needs Python 3.9 or newer; rerun the installer")
    add("DERPYBase files", (REPO / "kernel").is_dir(), str(REPO), "rerun the installer, or derpy update")
    add("Version", True, cfg.get("ref", "local copy") + (" @ " + cfg["commit"][:7] if cfg.get("commit") else ""))
    add("Workspace", WORK.is_dir(), str(WORK), "derpy setup makes it")
    for mod, why in (("duckdb", "DuckDB, for Parquet without pyarrow and dlt's local warehouse"),
                     ("pyarrow", "Parquet and Arrow"), ("openpyxl", "Excel in and out"), ("dlt", "dlt pipelines")):
        add(mod, has_module(mod), why if has_module(mod) else "not installed (%s)" % why,
            "derpy add everything")
    pgb = pg_bin_dir()
    add("PostgreSQL", pgb is not None, ("binaries in %s" % pgb) if pgb else "not installed (optional)",
        "derpy add postgres (or set DERPY_PG_URL to a server you already run)")
    if cfg.get("postgres"):
        add("Postgres server", pg_running(cfg), "127.0.0.1:%d" % cfg["postgres"]["port"], "derpy postgres start")
    add("Pieces", bool(tools()), ", ".join(t["key"] for t in tools()))
    if not probe_ai:
        return checks
    local = ai_local()
    ready = [r["name"].split(" (")[0] for r, m in local if m]
    empty = [r["name"].split(" (")[0] for r, m in local if m == []]
    detail = ("running: " + ", ".join(ready)) if ready else (("running without a chat model: " + ", ".join(empty)) if empty else "none running (optional: Studio uses its built-in rules)")
    add("Local AI", bool(ready), detail, "derpy ai shows the choices")
    return checks


# --------------------------------------------------------------------------------------------- Home server

HOME_PAGE = HERE / "home" / "index.html"
DOOR_STATE = HOME / "door"          # the little door's host folder: keys, switches, ledgers; never mounted into a sandbox


def door_mod():
    sys.path.insert(0, str(REPO / "modules" / "door"))
    import door
    return door


def door_state():
    """What the door's Work / Watch / Play page reads: the offer, recent events (paths only from this PC's own
    receipts, for its owner) and the passes. Reading grants nothing."""
    door = door_mod()
    d = door.Door(DOOR_STATE)
    if not (DOOR_STATE / "install.csv").exists() or not d.installed():     # a client install has no door
        return {"installed": False, "offer": None, "events": [], "events_total": 0, "passes": [], "items": {}}
    items = {}
    for r in d._csv("receipts.csv"):
        if r["kind"] == "do":
            items["%s:%s" % (r["pass"], r["n"])] = [r["src"], r["dst"], r["verb"]]
    events = d.events()
    return {"installed": True, "offer": d.offer(), "events": events[-300:], "events_total": len(events),
            "passes": d._csv("passes.csv"), "items": items}


def door_page(token):
    """The live door page and its CSP. It runs on Home's origin with Home's token, and it shows names agents
    wrote, so only its own script may run (a fresh nonce each time) and it may only talk to Home."""
    nonce = secrets.token_urlsafe(18)
    page = door_mod().build_page(None, None, live=True).replace("__DERPY_TOKEN__", token)
    if page.count("<script>") != 1:
        raise ValueError("the door page should have exactly one script")
    page = page.replace("<script>", '<script nonce="%s">' % nonce)
    csp = ("default-src 'none'; script-src 'nonce-%s'; style-src 'unsafe-inline'; img-src data:; "
           "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'" % nonce)
    return page, csp
STOPPED_PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Derpy Home</title><style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#f6f5f2;
color:#1c1c21;font:16px/1.5 Inter,system-ui,-apple-system,"Segoe UI",sans-serif}div{max-width:440px;text-align:center;
padding:24px}h1{font-size:26px;letter-spacing:-.02em;margin:12px 0 6px}code{background:#efede8;padding:2px 7px;
border-radius:6px}p{color:#45454d}@media(prefers-color-scheme:dark){body{background:#141318;color:#f1f0f4}
p{color:#c9c8d0}code{background:#25232c}}</style><div><div style="font-size:56px">😴</div>
<h1>This Derpy Home has closed</h1><p>Each start gets a fresh, private address. To open it again, double-click
<b>DERPYBase</b> (Windows desktop, Linux apps menu, Mac Applications folder) or type <code>derpy</code> in a terminal.
</p></div></html>"""


class Home(http.server.BaseHTTPRequestHandler):
    token = ""
    port = 0
    server_version = "derpy/" + VERSION

    def log_message(self, fmt, *args):
        if os.environ.get("DERPY_VERBOSE"):
            sys.stderr.write("home: " + fmt % args + "\n")

    # --- guards: local host names only (no DNS rebinding), and the per-run token on everything
    def _host_ok(self):
        host = (self.headers.get("Host") or "").lower()
        return host in ("127.0.0.1:%d" % self.port, "localhost:%d" % self.port)

    def _authed(self, q):
        cookie = self.headers.get("Cookie") or ""
        m = re.search(r"(?:^|;\s*)derpy_t=([A-Za-z0-9_-]+)", cookie)
        given = (m.group(1) if m else "") or self.headers.get("X-Derpy-Token", "") or q.get("t", [""])[0]
        return given.isascii() and secrets.compare_digest(given, self.token)

    def _send(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        if ctype.startswith("text/html") and "Content-Security-Policy" not in (extra or {}):
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data: blob:; "
                             "style-src 'self' 'unsafe-inline'; script-src 'unsafe-inline'; "
                             "base-uri 'none'; object-src 'none'; frame-ancestors 'self'")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _file(self, root, rel):
        try:
            p = (root / urllib.parse.unquote(rel)).resolve()
            p.relative_to(root.resolve())
        except (ValueError, OSError):
            return self._send(403, {"error": "outside the folder"})
        if p.is_dir():
            return self._send(200, {"files": sorted(x.name + ("/" if x.is_dir() else "") for x in p.iterdir())})
        if not p.is_file():
            return self._send(404, {"error": "not found"})
        ctype = {".html": "text/html; charset=utf-8", ".png": "image/png", ".gif": "image/gif", ".svg": "image/svg+xml",
                 ".json": "application/json", ".csv": "text/csv; charset=utf-8", ".md": "text/markdown; charset=utf-8",
                 ".js": "text/javascript", ".css": "text/css", ".mp4": "video/mp4", ".jpg": "image/jpeg",
                 ".twb": "application/xml", ".xlsx": "application/octet-stream"}.get(p.suffix.lower(),
                                                                                  "application/octet-stream")
        extra = {}
        if root == REPO:
            extra["Content-Security-Policy"] = "sandbox allow-scripts allow-downloads; connect-src 'none'; form-action 'none'"
        safe_name = re.sub(r'["\\\r\n]', "_", p.name)
        if root == WORK and p.suffix.lower() in (".html", ".htm", ".svg", ".xml", ".js", ".xhtml"):
            # Files in the workspace may have come from anywhere: never run them on Home's origin.
            ctype = "text/plain; charset=utf-8"
            extra["Content-Security-Policy"] = "sandbox"
            extra["Content-Disposition"] = 'attachment; filename="%s"' % safe_name
        elif ctype == "application/octet-stream" or p.suffix.lower() in (".twb", ".csv", ".db"):
            extra["Content-Disposition"] = 'attachment; filename="%s"' % safe_name
        return self._send(200, p.read_bytes(), ctype, extra)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self._host_ok():
            return self._send(421, {"error": "wrong host"})
        u = urllib.parse.urlsplit(self.path)
        q = urllib.parse.parse_qs(u.query)
        if not self._authed(q):
            return self._send(401, STOPPED_PAGE, "text/html; charset=utf-8")
        cookie = {"Set-Cookie": "derpy_t=%s; Path=/; HttpOnly; SameSite=Strict" % self.token}
        if "t" in q and u.path in ("/", "/index.html", "/dossier", "/dossier/", "/door", "/door/"):
            # The printed ?t= link is a one-time bootstrap (bookmarks keep working): set the cookie, then send the
            # browser to the same page without the token, so it isn't kept in history or shown in the address bar.
            # Scripts and the API use the X-Derpy-Token header; ?t= still works there for older callers.
            rest = urllib.parse.urlencode([(k, v) for k, v in urllib.parse.parse_qsl(u.query) if k != "t"])
            return self._send(303, b"", "text/plain", dict(cookie, Location=u.path + ("?" + rest if rest else "")))
        if u.path in ("/", "/index.html"):
            page = HOME_PAGE.read_text("utf-8").replace("__DERPY_TOKEN__", self.token)
            return self._send(200, page, "text/html; charset=utf-8", cookie)
        if u.path.startswith("/app/"):
            return self._file(REPO, u.path[len("/app/"):])
        if u.path in ("/studio", "/studio/"):
            if not STUDIO_OUT.is_file():
                return self._send(404, {"error": "no Studio page yet: click See your data in Studio"})
            # Its own opaque origin: scripts run, but it can't reach Home's token, cookies or API.
            return self._send(200, STUDIO_OUT.read_bytes(), "text/html; charset=utf-8",
                              {"Content-Security-Policy": "sandbox allow-scripts allow-popups allow-downloads; connect-src 'none'"})
        if u.path in ("/dossier", "/dossier/"):
            page = (DOSSIER_CLI.parent / "home.html").read_text("utf-8").replace("__DERPY_TOKEN__", self.token)
            return self._send(200, page.replace("__HAS_DOSSIER__", "1" if (DOSSIER / "rows.csv").is_file() else ""),
                              "text/html; charset=utf-8", cookie)
        if u.path == "/dossier/page":
            if not (DOSSIER / "out" / "app.html").is_file():
                return self._send(404, {"error": "no dossier yet"})
            # Its own opaque origin, like Studio on your data: it can ask its frame's owner to save, nothing more.
            return self._send(200, (DOSSIER / "out" / "app.html").read_bytes(), "text/html; charset=utf-8",
                              {"Content-Security-Policy": "sandbox allow-scripts allow-forms allow-modals allow-downloads; "
                                                          "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                                                          "img-src data:; form-action 'none'"})
        if u.path in ("/door", "/door/"):
            page, csp = door_page(self.token)
            return self._send(200, page, "text/html; charset=utf-8", dict(cookie, **{"Content-Security-Policy": csp}))
        if u.path.startswith("/work/"):
            return self._file(WORK, u.path[len("/work/"):])
        if u.path == "/api/status":
            return self._send(200, status())
        if u.path.startswith("/api/jobs/"):
            job = Job.jobs.get(u.path.rsplit("/", 1)[-1])
            if not job:
                return self._send(404, {"error": "no such job"})
            since = q.get("since", ["0"])[0]
            if not re.fullmatch(r"[0-9]{1,12}", since):
                return self._send(400, {"error": "invalid job offset"})
            return self._send(200, job.view(int(since)))
        if u.path.startswith("/api/plan/"):
            try:
                return self._send(200, read_plan(urllib.parse.unquote(u.path[len("/api/plan/"):])))
            except ValueError as e:
                return self._send(404, {"error": str(e)})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        if not self._host_ok():
            return self._send(421, {"error": "wrong host"})
        u = urllib.parse.urlsplit(self.path)
        # POSTs need the header too: a cookie alone could ride along on a cross-site form.
        length = self.headers.get("Content-Length", "0")
        if (not re.fullmatch(r"[0-9]{1,15}", length) or "Transfer-Encoding" in self.headers
                or (hasattr(self.headers, "get_all") and len(self.headers.get_all("Content-Length", [])) > 1)):
            return self._send(400, {"error": "invalid request length"})
        n = int(length)
        given = self.headers.get("X-Derpy-Token", "")
        if not given.isascii() or not secrets.compare_digest(given, self.token):
            # Read a small refused body before answering: on Windows, closing a socket with unread bytes sends a
            # reset, and the caller sees ConnectionAbortedError instead of the 401 (seen in CI on 2026-12-16).
            if 0 < n <= 64 * 1024:
                self.rfile.read(n)
            return self._send(401, {"error": "missing token"})
        if n < 0:   # rfile.read(-1) would wait for the connection to close (AG-P1-03)
            return self._send(400, {"error": "bad Content-Length"})
        if n > 512 * 1024 * 1024:
            return self._send(413, {"error": "files over 512 MB go through the command line: derpy bring-in FILE"})
        raw = self.rfile.read(n) if n else b""
        try:
            return self._send(200, post(u.path, raw, self.headers))
        except (ValueError, RuntimeError, KeyError, TypeError) as e:
            return self._send(400, {"error": str(e)})


def status():
    cfg = load_config()
    plans, unreadable = [], []
    for d in sorted((WORK / "intake").glob("*/mapping.csv"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            plans.append(read_plan(d.parent.name))
        except Exception as e:   # a corrupt plan is named, never dropped (audit3 CW-P2-7)
            unreadable.append({"name": d.parent.name, "error": "%s: %s" % (type(e).__name__, e)})
    exports = []
    for d in sorted((p for p in (WORK / "exports").glob("*/receipt.json") if not p.parent.name.startswith("latest-")),
                    key=lambda p: p.stat().st_mtime, reverse=True)[:8]:
        s = receipt_summary(d.parent)
        s["files"] = sorted(x.name for x in d.parent.iterdir())
        s["name"] = d.parent.name
        exports.append(s)
    demos = {}
    for name in ("data-in-and-out", "tableau-blend"):
        d = WORK / "demos" / name
        if d.exists():
            demos[name] = [p.relative_to(d).as_posix() for p in sorted(d.rglob("*")) if p.is_file()][:60]
    return {"version": VERSION, "ref": cfg.get("ref"), "commit": cfg.get("commit"), "work": str(WORK),
            "home": str(HOME), "user": getpass.getuser(), "tools": tools(), "plans": plans[:6], "plans_unreadable": unreadable, "exports": exports,
            "demos": demos, "store": store_exists(), "doctor": doctor_checks(probe_ai=False),
            "postgres": {"installed": pg_bin_dir() is not None, "running": pg_running(cfg),
                         "port": (cfg.get("postgres") or {}).get("port"),
                         "external": bool(os.environ.get("DERPY_PG_URL"))},
            "demo_missing": {w: demo_missing(w) for w in DEMO_NEEDS},
            "formats": {k: {"label": v[0], "ready": not v[2] or has_module(v[2])} for k, v in FORMATS.items()},
            "first_run": not cfg.get("home_seen"), "samples": samples(), "badges": sorted(cfg.get("badges") or []),
            "studio": {"available": STUDIO_GEN.exists(), "built": STUDIO_OUT.exists()},
            "agents": home_agents(cfg)}


def home_agents(cfg):
    """The agent apps for Home's "Sign in once" card. Never fails the page: a broken row just hides the card."""
    try:
        sys.path.insert(0, str(HERE))
        import connect as link
        return link.agent_status(cfg, HOME)
    except Exception:
        return []


def samples():
    d = WORK / "drop-files-here"
    return sorted(p.name for p in d.iterdir() if p.is_file() and not p.name.startswith(".")) if d.is_dir() else []


def post(path, raw, headers):
    body = json.loads(raw.decode("utf-8") or "{}") if headers.get("Content-Type", "").startswith(
        "application/json") else {}
    if not isinstance(body, dict):
        raise ValueError("expected a JSON object")
    if path == "/api/seen":
        cfg = load_config()
        cfg["home_seen"] = True
        save_config(cfg)
        return {"ok": True}
    if path == "/api/badge":
        # Kept in config.json rather than the browser, so a new port or browser keeps them.
        bid = str(body.get("id", ""))
        if not re.fullmatch(r"[a-z0-9-]{1,32}", bid):
            raise ValueError("bad badge id")
        cfg = load_config()
        have = set(cfg.get("badges") or [])
        have.add(bid)
        cfg["badges"] = sorted(have)
        save_config(cfg)
        return {"ok": True, "badges": cfg["badges"]}
    if path == "/api/upload":
        name = safe_name(urllib.parse.unquote(headers.get("X-Filename", "upload.csv")))
        drop = WORK / "drop-files-here"
        drop.mkdir(parents=True, exist_ok=True)
        (drop / name).write_bytes(raw)
        return start_plan(drop / name)
    if path == "/api/plan-sample":
        name = safe_name(body.get("name", ""))
        src = WORK / "drop-files-here" / name
        if not src.is_file():
            raise ValueError("no file %r in drop-files-here" % name)
        return start_plan(src)
    if path == "/api/approve":
        name = body.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError("approval needs a plan name")
        steps = approve_steps(name, body.get("approvals") or []) + (load_steps(name) if body.get("load") else [])
        if not steps:
            raise ValueError("pick at least one column")
        return Job("Approve and load %s" % name, steps).run(lambda: read_plan(name)).view()
    if path == "/api/export":
        out, steps = export_steps(body.get("format", ""))
        fmt = body.get("format", "")
        def done():
            keep_latest(out, fmt)
            return receipt_summary(out)
        return Job("Send out: %s" % fmt, steps).run(done).view()
    if path == "/api/rebuild":
        t = tool(body.get("tool", ""))
        if not t["rebuild"]:
            raise ValueError("%s is prebuilt; nothing to rebuild" % t["title"])
        script = REPO / t["rebuild"]
        return Job("Rebuild %s from rows" % t["title"],
                   [("rebuild %s" % t["title"], [sys.executable, str(script)], script.parent)]).run().view()
    if path == "/api/demo":
        out, steps = demo_steps(body.get("which", ""))
        out.mkdir(parents=True, exist_ok=True)
        return Job("Demo: %s" % body.get("which"), steps).run(lambda: {"rel": rel_work(out)}).view()
    if path == "/api/add":
        option = body.get("option", "")
        return Job("Add %s" % option, add_steps(option)).run(lambda: (record_extra(option), {})[1]).view()
    if path == "/api/postgres":
        action = body.get("action")
        job = Job("Postgres: %s" % action, [])

        def go():
            try:
                (pg_start if action == "start" else pg_stop)(job.log)
                job.state = "done"
            except Exception as e:
                job.log("✗ %s" % e)
                job.state = "failed"
        threading.Thread(target=go, daemon=True).start()
        return job.view()
    if path == "/api/studio":
        # Rebuilt on every click, so it always shows what's approved right now.
        return Job("Studio on your data", studio_steps()).run(lambda: {"url": "/studio/"}).view()
    if path == "/api/dossier":
        return dossier_post(body)
    if path in ("/api/agent-signin", "/api/agent-done", "/api/agent-add"):
        sys.path.insert(0, str(HERE))
        import connect as link
        row = link.helper_row(body.get("app"))
        if not row:
            raise ValueError("no such agent app")
        if path == "/api/agent-signin":
            opened = link.open_sign_in(row)
            return {"opened": bool(opened), "command": " ".join(link.sign_in_command(row) or [])}
        if path == "/api/agent-done":
            cfg = load_config()
            cfg["agents_signed_in"] = sorted(set(cfg.get("agents_signed_in") or []) | {row["app"]})
            save_config(cfg)
            return {"ok": True}
        cmd = link.install_runner(row, run=False)
        shell = (["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd] if os.name == "nt"
                 else ["sh", "-c", cmd])
        steps = [("add %s's command line" % row["app"], shell, str(Path.home()))]
        if row in link.runners():                         # an agent wakes by timer; a tool (GitHub) doesn't
            steps.append(("turn on its timer", [sys.executable, str(HERE / "derpy.py"), "agents", "--wake", "on",
                                                row["app"]], str(HOME)))
        return Job("Add %s" % row["app"], steps).run(lambda: {"app": row["app"]}).view()
    if path == "/api/door":
        return door_state()
    if path == "/api/door/stop":
        # The owner's Stop, from Home: Home runs as the owner, outside every agent's sandbox.
        if not (DOOR_STATE / "install.csv").exists() or not door_mod().Door(DOOR_STATE).installed():
            raise ValueError("the little door isn't installed on this PC")
        door_mod().Door(DOOR_STATE).stop(bool(body.get("on")), by="owner-home")
        return door_state()
    if path == "/api/reveal":
        rel = body.get("rel") or ""
        p = (WORK / rel).resolve()
        p.relative_to(WORK.resolve())
        return {"ok": open_path(p if p.is_dir() else p.parent)}     # a folder, never a file someone dropped
    raise ValueError("unknown action")


def start_plan(src):
    d = intake_dir(src.name)
    d.mkdir(parents=True, exist_ok=True)
    (d / "source.txt").write_text(str(src), "utf-8")
    return Job("Plan %s" % src.name, plan_steps(src)).run(lambda: read_plan(src.name)).view()


def _home_running(port, token):
    """True when a Derpy Home with this token already answers on this port."""
    import urllib.request
    try:
        req = urllib.request.Request("http://127.0.0.1:%d/api/status" % port,
                                     headers={"X-Derpy-Token": token, "Host": "127.0.0.1:%d" % port})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # never through a proxy
        with opener.open(req, timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def share_mod():
    sys.path.insert(0, str(HERE))
    import share
    return share


class ShareHome(Home):
    """Home for the one front PC the LAN view was switched on for: its own pairing code and host name, the front
    PC's address only, and never the paths share-rows.csv denies. Everything else is Home, unchanged."""
    allowed = ""
    bind = ""
    _failures = []
    _lock = threading.Lock()

    def _file(self, root, rel):
        if root == WORK:
            try:
                sub = urllib.parse.unquote(rel).partition("/")[0]
                if sub not in ("exports", "demos") or (WORK / sub).is_symlink():
                    raise ValueError
                (WORK / urllib.parse.unquote(rel)).resolve().relative_to((WORK / sub).resolve())
            except (ValueError, OSError):
                return self._send(403, {"error": "outside shared downloads"})
        return super()._file(root, rel)

    def _send(self, code, body, ctype="application/json", extra=None):
        if code == 401:
            with self._lock:
                self._failures.append(time.monotonic())
        if isinstance(body, dict) and "doctor" in body:
            body = dict(body, home="", work="[shared computer]", user="", agents=[], doctor=[], tools=[])
        if isinstance(body, (dict, list)):
            body = share_mod().public_result(body, (str(HOME), str(WORK), str(REPO), str(Path.home())))
        return super()._send(code, body, ctype, extra)

    def _host_ok(self):
        return (self.headers.get("Host") or "").lower() == share_mod().authority(self.bind, self.port)

    def _gate(self):
        if self.client_address[0] != self.allowed:
            self._send(403, {"error": "this computer's LAN view is only for one other computer"})
            return False
        with self._lock:
            cutoff = time.monotonic() - 60
            self._failures[:] = [t for t in self._failures if t >= cutoff]
            limited = len(self._failures) >= int(share_mod().setting("attempts"))
        if limited:
            self._send(429, {"error": "wait one minute before retrying pairing"})
            return False
        if share_mod().is_denied(urllib.parse.urlsplit(self.path).path):
            self._send(403, {"error": "that is only for the person at this computer"})
            return False
        return True

    def do_GET(self):
        if self._gate():
            Home.do_GET(self)

    def do_POST(self):
        if self._gate():
            Home.do_POST(self)


def start_share(cfg, server_cls):
    """Start the LAN view beside Home when `derpy share on` switched it on; returns its address or ''."""
    sh = cfg.get("share")
    if not sh:
        return ""
    ShareHome.token, ShareHome.port, ShareHome.bind, ShareHome.allowed = sh["token"], sh["port"], sh["bind"], sh["for"]
    try:
        if ":" in sh["bind"]:
            class IPv6Server(server_cls):
                address_family = socket.AF_INET6
            server_cls = IPv6Server
        lan = server_cls((sh["bind"], sh["port"]), ShareHome)
    except OSError as e:
        note("the LAN view couldn't start on %s:%d (%s): Home still runs here" % (sh["bind"], sh["port"], e))
        return ""
    threading.Thread(target=lan.serve_forever, daemon=True).start()
    return "%s:%d for %s" % (sh["bind"], sh["port"], sh["for"])


def restart_home_if_running():
    cfg = load_config()
    if cfg.get("home_pid") and cfg.get("home_token") and _home_running(
            int(cfg.get("home_live_port") or cfg.get("home_port") or 8765), cfg["home_token"]):
        if stop_background():
            return False
        start_background()
        return True
    return False


def serve(port=8765, open_browser=True):
    # The same address every time, so a bookmark keeps working: the port and token are kept in config.json
    # (readable only by you). A second `derpy` just reopens the Home that's already running.
    cfg = load_config()
    want = int(cfg.get("home_port") or port)
    token = cfg.get("home_token") or secrets.token_urlsafe(24)
    live = [want] + [int(cfg["home_live_port"])] if cfg.get("home_live_port") else [want]
    running = next((p for p in live if _home_running(p, token)), None)
    if running:
        url = "http://127.0.0.1:%d/?t=%s" % (running, token)
        ok("Derpy Home is already running at %s" % url)
        if open_browser and not open_url(url):
            note("open that address in your browser")
        return
    port = free_port(want)
    if port != want:
        note("port %d is busy (another program is using it), so Home is on %d this time and will go back to %d when it is free" % (want, port, want))
    cfg.update(home_port=want, home_token=token, home_live_port=port, home_pid=os.getpid())
    save_config(cfg)
    Home.token = token
    Home.port = port

    class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    httpd = Server(("127.0.0.1", port), Home)
    lan = start_share(cfg, Server)
    url = "http://127.0.0.1:%d/?t=%s" % (port, Home.token)
    say(TIGER)
    say("  {b}Derpy Home{x} is open at {o}%s{x}" % url)
    say("  {y}Leave this window open:{x} it is what runs Derpy Home. Close it (or press Ctrl+C) when you're done.")
    note("Only this computer can reach it%s. Next time: type derpy, or double-click DERPYBase." %
         (" (and %s, through the LAN view: derpy share off closes it)" % lan if lan else ""))
    if open_browser and not open_url(url):
        note("(couldn't open a browser by itself: copy the address above)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        say("\n  {o}bye!{x} your files stay in %s" % WORK)
    finally:
        httpd.server_close()


# --------------------------------------------------------------------------------------------- setup / update

SAMPLE = """member_id,name,favourite_snack,status,signup_date,spend
M001,Mochi Stripes,dumplings,active,2026-01-03,12.50
M002,Biscuit Okafor,popcorn,lapsed,2025-11-20,
M003,Pip Larkspur,dumplings,active,2026-02-14,40.00
M004,Juniper Vale,mango,active,2026-03-01,7.25
M005,Toast Moreau,popcorn,active,2026-03-09,19.99
M006,Wren Applewhite,mango,lapsed,2025-08-30,3.10
"""


def setup(quiet=False):
    for sub in ("drop-files-here", "intake", "exports", "demos"):
        (WORK / sub).mkdir(parents=True, exist_ok=True)
    sample = WORK / "drop-files-here" / "members.csv"
    if not sample.exists():
        sample.write_text(SAMPLE, "utf-8")
    readme = WORK / "README.txt"
    if not readme.exists():
        readme.write_text(
            "This is your DERPYBase workspace.\n\n"
            "  drop-files-here/  put CSV, Excel, Parquet or JSON lines files here (members.csv is an invented sample)\n"
            "  intake/           one folder per planned file: mapping.csv, review.md, receipts\n"
            "  my-store          your store: every fact is a row with its origin, approval and two clocks\n"
            "  exports/          everything you send out, each with receipt.json (read back and checked)\n"
            "  demos/            output of `derpy demo io` and `derpy demo blend`\n\n"
            "Type `derpy` in a terminal to open Derpy Home. Everything stays on this computer.\n"
            "Uninstalling DERPYBase leaves this folder alone.\n", "utf-8")
    cfg = load_config()
    cfg.setdefault("installed_at", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    save_config(cfg)
    if not quiet:
        ok("workspace ready at %s" % WORK)


def uninstall(everything=False):
    if not os.environ.get("DERPY_NO_SCHEDULE"):
        try:
            sys.path.insert(0, str(HERE))
            import connect as link
            link.unschedule()
        except Exception:
            pass
    if (PGDATA / "PG_VERSION").exists():
        try:
            pg_stop(note)
        except Exception:
            pass
    bins = [Path.home() / ".local" / "bin" / "derpy"]
    if os.environ.get("DERPY_BIN"):
        bins.append(Path(os.environ["DERPY_BIN"]) / "derpy")
    for b in bins:
        if b.exists() and "DERPYBase" in b.read_text("utf-8", "replace"):
            b.unlink()
            ok("removed %s" % b)
    if WINDOWS:
        # Remove only HOME\bin and keep REG_EXPAND_SZ intact (matching install.ps1).
        ps_path = (
            "$k=[Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment',$true);"
            "if($k){"
            "$p=$k.GetValue('Path','',[Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames);"
            "$rm=($env:DERPY_REMOVE_BIN).TrimEnd('\\');"
            "$parts=@($p -split ';' | Where-Object { $_ -and $_.TrimEnd('\\') -ine $rm });"
            "$kind=if($k.GetValueNames() -contains 'Path'){$k.GetValueKind('Path')}else{[Microsoft.Win32.RegistryValueKind]::ExpandString};"
            "$k.SetValue('Path',($parts -join ';'),$kind);$k.Close();"
            "[Environment]::SetEnvironmentVariable('DERPY_PATH_REFRESH',$null,'User')}"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps_path],
                       env=dict(os.environ, DERPY_REMOVE_BIN=str(HOME / "bin")), check=False)
        for lnk in (Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/DERPYBase.lnk",
                    Path.home() / "Desktop" / "DERPYBase.lnk", Path.home() / "OneDrive" / "Desktop" / "DERPYBase.lnk"):
            if lnk.exists():
                try:
                    lnk.unlink()
                except OSError:
                    pass
    for rc in (".zshrc", ".bashrc", ".bash_profile", ".profile"):      # the PATH line install.sh added, if any
        f = Path.home() / rc
        try:
            text = f.read_text("utf-8")
        except OSError:
            continue
        cleaned = re.sub(r"\n# DERPYBase\nexport PATH=\"[^\n]*\"\n", "\n", text)
        if cleaned != text:
            f.write_text(cleaned, "utf-8")
            ok("removed the PATH line from ~/%s" % rc)
    mac = Path.home() / "Applications" / "DERPYBase.command"
    if mac.exists() and "DERPYBase" in mac.read_text("utf-8", "replace"):
        mac.unlink()
    desktop = Path.home() / ".local/share/applications/derpybase.desktop"
    if desktop.exists():
        desktop.unlink()
    if everything and WORK.exists():
        shutil.rmtree(WORK)
        ok("removed your workspace %s" % WORK)
    if not MARKER.exists():
        bad("%s has no installer marker, so derpy won't delete it. Remove it yourself if it's DERPYBase's" % HOME)
        return
    # The running interpreter lives inside HOME, so on Windows the folder is removed after we exit.
    # (ping waits even without a console; timeout doesn't.)
    if WINDOWS:
        # Two tries, from a folder outside HOME, in case something inside is still closing.
        script = ("1..2 | ForEach-Object { Start-Sleep -Seconds 2; "
                  "Remove-Item -LiteralPath $env:DERPY_REMOVE_HOME -Recurse -Force -ErrorAction SilentlyContinue }")
        subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                         env=dict(os.environ, DERPY_REMOVE_HOME=str(HOME)), cwd=os.environ.get("SystemRoot") or "C:\\",
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    else:
        shutil.rmtree(HOME, ignore_errors=True)
    ok("removed DERPYBase from %s" % HOME)
    if not everything:
        note("your workspace (and your Postgres data, if any) is still at %s; "
             "derpy uninstall --everything removes it too" % WORK)
    say("  {o}the tiger waves goodbye{x} (=^･ω･^)ﾉ")


def find_uv():
    for c in (HOME / "bin" / ("uv.exe" if WINDOWS else "uv"),):
        if c.exists():
            return str(c)
    return shutil.which("uv")


def add_steps(option):
    """Install one more option into DERPYBase's own Python, after the same licence check as the installer."""
    sys.path.insert(0, str(HERE))
    import extras as ex
    opts = ex.options()
    if option not in opts:
        raise ValueError("options: %s" % ", ".join(opts))
    problems = ex.check(opts[option])
    if problems:
        raise ValueError("licence check: " + "; ".join(problems))
    uv = find_uv()
    pkgs = [r["pip"] for r in opts[option]]
    if uv:
        install = [uv, "pip", "install", "--python", sys.executable] + pkgs
    else:
        install = [sys.executable, "-m", "pip", "install"] + pkgs
    steps = [("install %s (%s), each licence-cleared" % (option, ", ".join(pkgs)), install, HOME),
             ("check every installed licence, dependencies included",
              [sys.executable, str(HERE / "extras.py"), "--scan"], HOME)]
    return steps


def record_extra(option):
    cfg = load_config()
    cfg["extras"] = sorted(set(cfg.get("extras", [])) | {option})
    save_config(cfg)


def update(quiet=False, *, refresh=False):
    cfg = load_config()
    installer = HERE / ("install.ps1" if WINDOWS else "install.sh")
    ref = "master" if refresh else (cfg.get("ref") or "master")
    if not ref_ok(ref):              # "local copy": a zip or folder install updates from master; never a climb
        ref = "master"
    say("  updating DERPYBase from %s ..." % ref)
    if WINDOWS:
        cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(installer), "-Ref", ref, "-Yes",
               "-NoOpen"]
    else:
        cmd = ["sh", str(installer), "--ref", ref, "--yes", "--no-open"]
    extras = cfg.get("extras", [])
    if refresh and (not isinstance(cfg.get("work"), str) or not cfg["work"].strip()
                    or not isinstance(cfg.get("extras"), list)):
        raise SystemExit("Refresh needs an existing workspace and readable installer choices.")
    if not refresh and "everything" not in extras:
        cmd.append("-Core" if WINDOWS else "--core")
    if "postgres" in extras:
        cmd += ["-With", "postgres"] if WINDOWS else ["--with", "postgres"]
    elif not WINDOWS:
        cmd.append("--no-postgres")
    else:
        cmd.append("-NoPostgres")
    kw = {"creationflags": 0x08000000} if quiet and os.name == "nt" else {}   # no console window from the timer
    if refresh:
        # Let the installer read the saved booleans. Ignore stale install-time overrides.
        env = os.environ.copy()
        for key in ("DERPY_CORE", "DERPY_WITH", "DERPY_SOURCE", "DERPY_AUTO_UPDATE", "DERPY_WAKE"):
            env.pop(key, None)
        env["DERPY_WORK"] = str(cfg.get("work") or WORK)
        kw["env"] = env
    # The timer manages Home itself. Never act on a stale PID alone.
    restart = (not quiet and cfg.get("home_pid") and cfg.get("home_token") and _home_running(
        int(cfg.get("home_live_port") or cfg.get("home_port") or 8765), cfg["home_token"]))
    if restart and stop_background():
        return 1
    try:
        if (PGDATA / "PG_VERSION").exists():
            pg_stop(note)               # the binaries are about to be replaced
        rc = subprocess.call(cmd, **kw)
    finally:
        if restart:
            home_rc = start_background()
    return rc or (home_rc if restart else 0)


# --------------------------------------------------------------------------------------------- CLI

def _job_cli(steps, title):
    say("{b}%s{x}" % title)
    for i, (label, argv, cwd) in enumerate(steps, 1):
        step("%d." % i, label)
        rc = run_cli(argv, cwd)
        if rc != 0:
            bad("stopped at step %d (exit %d)" % (i, rc))
            return rc
        ok("done")
    return 0


def _home_url(cfg):
    port = cfg.get("home_live_port") or cfg.get("home_port")
    return "http://127.0.0.1:%d/?t=%s" % (int(port), cfg["home_token"]) if port and cfg.get("home_token") else ""


def start_background(wait=30):
    """Start Derpy Home on its own, detached from this window, and return once it answers. An AI agent's shell
    never waits on it, and closing the window doesn't stop it (derpy stop does)."""
    cfg = load_config()
    for p in {int(cfg.get("home_port") or 8765), int(cfg.get("home_live_port") or 0)} - {0}:
        if cfg.get("home_token") and _home_running(p, cfg["home_token"]):
            ok("Derpy Home is already running at http://127.0.0.1:%d/?t=%s" % (p, cfg["home_token"]))
            return 0
    setup(quiet=True)
    log = HOME / "home.log"
    kw = {}
    if os.name == "nt":
        flags = 0x00000008 | 0x00000200 | 0x08000000   # DETACHED_PROCESS, CREATE_NEW_PROCESS_GROUP, CREATE_NO_WINDOW
        kw["creationflags"] = flags | 0x01000000       # CREATE_BREAKAWAY_FROM_JOB: outlive an agent's job object
    else:
        kw["start_new_session"] = True
    py = Path(sys.executable)
    if os.name == "nt" and py.with_name("pythonw.exe").exists():
        py = py.with_name("pythonw.exe")
    args = [str(py), str(Path(__file__).resolve()), "home", "--no-open"]
    with open(log, "ab") as out:
        try:
            subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=out, stderr=out, close_fds=True, **kw)
        except OSError:
            if os.name != "nt":
                raise
            kw["creationflags"] &= ~0x01000000          # the job doesn't allow breaking away: start it inside
            subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=out, stderr=out, close_fds=True, **kw)
    until = time.time() + wait
    while time.time() < until:
        time.sleep(0.5)
        cfg = load_config()
        url = _home_url(cfg)
        if url and _home_running(int(cfg.get("home_live_port") or cfg["home_port"]), cfg["home_token"]):
            ok("Derpy Home is running at %s" % url)
            note("It keeps running in the background. derpy stop stops it; the DERPYBase icon opens it.")
            return 0
    say("  {r}Derpy Home didn't answer within %d seconds.{x} What it said is in %s" % (wait, log))
    return 1


def _home_pid_gone(pid):
    if WINDOWS:
        result = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/FO", "CSV", "/NH"],
                                capture_output=True, creationflags=NO_WINDOW, timeout=2)
        if result.returncode or not result.stdout.strip():
            raise OSError("could not check the Home process")
        # tasklist emits a localized, unquoted message if no processes match.
        return not any(row.lstrip().startswith(b'"') for row in result.stdout.splitlines())
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    return False


def stop_background():
    cfg = load_config()
    pid = cfg.get("home_pid")
    if not pid:
        note("Derpy Home isn't running in the background")
        return 0
    token = cfg.get("home_token")
    try:
        port = int(cfg.get("home_live_port") or cfg.get("home_port") or 8765)
        pid = int(pid)
        if pid <= 0:
            raise ValueError("invalid Home PID")
        if WINDOWS:
            result = subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True,
                                    creationflags=NO_WINDOW, timeout=10)
            if result.returncode and not _home_pid_gone(pid):
                raise OSError("taskkill exited with code %d" % result.returncode)
        else:
            import signal
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        # A signal can return before Home exits. Keep the saved PID on any uncertainty.
        deadline = time.monotonic() + 5
        for _ in range(50):
            if (not token or not _home_running(port, token)) and _home_pid_gone(pid):
                break
            if time.monotonic() >= deadline:
                raise TimeoutError("Home is still running")
            time.sleep(.1)
        else:
            raise TimeoutError("Home is still running")
    except (OSError, TypeError, ValueError, OverflowError, subprocess.TimeoutExpired) as exc:
        bad("Could not confirm Derpy Home stopped (%s). Close it and try again." % exc)
        return 1
    cfg.pop("home_pid", None)
    save_config(cfg)
    ok("Derpy Home stopped")
    return 0


def agent_apps():
    with open(HERE / "agent-apps.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_agent_files(quiet=False):
    sys.path.insert(0, str(HERE))
    import connect as link
    WORK.mkdir(parents=True, exist_ok=True)
    for name, text in link.agent_files(load_config(), WORK, REPO, HOME).items():
        link.write_in_work(WORK, WORK / name, text.encode("utf-8"))
    # derpy publish & mirror bridge for sandboxes with no derpy CLI (seen as /work/.derpy/ in Docker)
    pub_bytes = (HERE / "publish.sh").read_text("utf-8").replace("\r\n", "\n").encode("utf-8")
    link.write_in_work(WORK, WORK / ".derpy" / "publish.sh", pub_bytes)
    link.stage_mirror_bridge(WORK)
    if not quiet:
        ok("wrote AGENTS.md, CLAUDE.md and GEMINI.md in %s: any agent you open there reads them" % WORK)


def _no_installs():
    """Test runs and CI never install agent command lines on the machine running them."""
    return bool(os.environ.get("DERPY_NO_AGENT_INSTALL") or os.environ.get("GITHUB_ACTIONS")
                or os.environ.get("CI"))


def agents_setup(install=None, schedule_it=None):
    """Everything an agent app needs on this computer, with no questions (run by the installer and by every
    update): the house-rules files, the command line of each agent app this person already uses, the timer
    that wakes them, and the five-minute check itself. What's left is one sign-in per app, on Derpy Home."""
    sys.path.insert(0, str(HERE))
    import connect as link
    write_agent_files()
    if WINDOWS and (HOME / "bin" / "derpy.cmd").exists():
        # Claude Code's shell on Windows is Git Bash, which can't run derpy.cmd by the name derpy: give it a twin
        (HOME / "bin" / "derpy").write_text(
            '#!/bin/sh\n# DERPYBase launcher for Git Bash (made by derpy agents --setup)\n'
            'here="$(cd "$(dirname "$0")/.." && pwd)"\nexport DERPY_HOME="$here"\n'
            'exec "$here/venv/Scripts/python.exe" "$here/app/installer/derpy.py" "$@"\n', "utf-8", newline="\n")
    # Installing another maker's program on the host is the person's yes (RISK-POLICY.md): a click on Derpy
    # Home's Add it, derpy agents --install, or auto_install_agents: true in config. Never by default.
    if install is None:
        install = bool(load_config().get("auto_install_agents")) and not _no_installs()
    log = HOME / "agent-install.log"
    for r in link.to_install():
        if not install:
            note("%s: its app is here but its command line isn't; Add it on Derpy Home installs it (%s)"
                 % (r["app"], link.install_runner(r, run=False)))
            continue
        say("  adding %s's command line (%s) ..." % (r["app"], link.install_runner(r, run=False)))
        try:
            with open(log, "a", encoding="utf-8") as fh:
                fh.write("%s %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S"), r["app"]))
            link.install_runner(r)
            ok("%s's command line is here%s" % (r["app"], "" if link.find_runner(r) else " (a new terminal finds it)"))
        except (RuntimeError, OSError) as e:
            note("%s's command line didn't install (%s); Derpy Home offers it again" % (r["app"], e))
    cfg = load_config()
    found = [r["app"] for r in link.runners() if link.find_runner(r)]
    off = set(cfg.get("wake_off") or [])
    live = {r["app"] for r in link.runners()}                # a retired runner (its maker stopped it) drops out
    # The installer asks once whether the timer may wake agents (default no) and writes wake_by_timer. A copy
    # installed before that question has no key and keeps waking as it did.
    may_wake = cfg.get("wake_by_timer") is not False
    cfg["wake_apps"] = sorted(((set(cfg.get("wake_apps") or []) | set(found)) - off) & live) if may_wake else []
    save_config(cfg)
    on = [a for a in cfg["wake_apps"] if a in found]
    if on:
        ok("the five-minute check wakes %s when there's news for them (derpy agents --wake off stops one)"
           % ", ".join(on))
    elif not may_wake:
        note("the timer wakes no agent: you said no at install (derpy agents --wake on switches it on)")
    else:
        note("no agent command line here yet, so nothing wakes by timer")
    # Nothing for the check to do (no updates, no waking, no linked computers): no timer at all.
    idle = not updates_on(cfg) and not may_wake and not cfg.get("link_path")
    if schedule_it is None:
        schedule_it = not (os.environ.get("DERPY_NO_SCHEDULE") or _no_installs() or idle)
    want = " ".join(link._task_command(HOME))         # a task that runs another copy is rewritten, so a stale one heals
    if schedule_it and (not cfg.get("tick_scheduled") or cfg.get("tick_command") != want):
        try:
            link.schedule(HOME)
            cfg["tick_scheduled"], cfg["tick_command"] = True, want
            save_config(cfg)
            does = [w for w, yes in (("keeps DERPYBase up to date", updates_on(cfg)),
                                     ("wakes the agents you allowed", bool(on)),
                                     ("links your computers", bool(cfg.get("link_path")))) if yes]
            ok("a check runs every five minutes: it %s" % (" and ".join(does) or "has nothing to do yet"))
        except (RuntimeError, OSError) as e:
            note("couldn't schedule the five-minute check (%s)" % e)
    say("  each agent names itself on the link with exactly:")
    for r in link.runners():
        say("    %-56s derpy say --from %s -- ..." % (r["who"], r["app"]))
    waiting = [a["app"] for a in link.agent_status(cfg, HOME) if a["here"] and a["signed_in"] is not True]
    if waiting:
        note("one thing left for a person: sign in to %s, once each. Derpy Home has a button for each."
             % ", ".join(waiting))
    return 0


def ensure_timer(cfg):
    """After a person turns updates or waking on (or both off), keep the five-minute check in step: schedule it
    when there's something for it to do, take it away when there's nothing."""
    sys.path.insert(0, str(HERE))
    import connect as link
    busy = updates_on(cfg) or cfg.get("wake_by_timer") is not False or cfg.get("link_path")
    if os.environ.get("DERPY_NO_SCHEDULE") or _no_installs():
        save_config(cfg)                                 # tests, CI and DERPY_NO_SCHEDULE never touch the host's timer
        return
    try:
        if busy and not cfg.get("tick_scheduled"):
            link.schedule(HOME)
            cfg["tick_scheduled"], cfg["tick_command"] = True, " ".join(link._task_command(HOME))
            ok("a check now runs every five minutes")
        elif not busy and cfg.get("tick_scheduled"):
            link.unschedule()
            cfg["tick_scheduled"] = False
            ok("the five-minute check is gone: nothing runs on its own")
    except (RuntimeError, OSError) as e:
        note("couldn't change the five-minute check (%s)" % e)
    save_config(cfg)


def auto_update_cli(argv):
    """derpy update --auto on|off: the person's answer to the install question, changed later."""
    what = argv[0] if argv else "status"
    cfg = load_config()
    if what in ("on", "off"):
        if under_an_agent():
            raise SystemExit("updating by itself is a person's yes: run derpy update --auto %s in your own terminal" % what)
        cfg["auto_update"] = what == "on"
        save_config(cfg)
        ensure_timer(cfg)
    say("  updates by itself: %s" % ("on" if updates_on(cfg) else "off"))
    return 0


# ------------------------------------------------------------------------------- staying up to date

def valid_update_ref(ref):
    return ref_ok(ref)
def updates_on(cfg):
    """Whether this copy updates by itself. Both installers write the person's answer as true or false, and only
    true turns it on. A copy installed before the question existed has no key: it keeps updating as it always did,
    the same way both installers carry it over on a reinstall (Will 2027-01-01, C110 F05; README "keeps doing what
    it did"). Anything else (a string, null) is off, and so is a config that isn't a real install's: load_config()
    gives {} when config.json can't be read, and that must never turn on updates a stored false switched off
    (Codex on BEAST, PR 265). Every install writes ref, so a config without one is not an older install."""
    if not isinstance(cfg, dict):
        return False
    if "auto_update" in cfg:
        return cfg["auto_update"] is True
    return bool(cfg.get("ref"))


def ref_ok(ref):
    """Shared canonical L1 git ref check via connect.ref_ok -> mirror.ref_ok (CG-01)."""
    here = str(HERE)
    if here not in sys.path:
        sys.path.insert(0, here)
    import connect as link
    return link.ref_ok(ref)


def latest_commit(ref, repo="Free-William/Derpybase", timeout=10):
    import urllib.request
    req = urllib.request.Request("https://api.github.com/repos/%s/commits/%s" % (repo, ref),
                                 headers={"Accept": "application/vnd.github.sha", "User-Agent": "derpy"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("ascii", "replace").strip()


def wished_update(cfg, wish, launch=None):
    """The bus asked for a version (an update row from our human or the cloud). Act once per ask: switch to the
    asked branch if there is one, and update when this copy isn't already the asked commit."""
    if not wish or not updates_on(cfg):
        return "no ask"
    key = "%s|%s|%s" % (wish.get("ref", ""), wish.get("commit", ""), wish.get("at", ""))
    if cfg.get("update_ask_done") == key:
        return "asked before"
    ref, commit = wish.get("ref") or "", wish.get("commit") or ""
    if ref and not ref_ok(ref) or commit and not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        return "ask ignored (not a branch or commit)"
    cfg["update_ask_done"] = key
    same_ref = not ref or ref == cfg.get("ref")
    have = cfg.get("commit") or ""
    if same_ref and (not commit or have.startswith(commit)):
        save_config(cfg)
        return "already what %s asked for" % wish.get("by")
    if ref:
        cfg["ref"] = ref
    save_config(cfg)
    (launch or _launch_self_update)()
    return "updating to %s, as %s asked" % (ref or commit[:7], wish.get("by"))


def _load_agent_env():
    here = str(HERE)
    if here not in sys.path:
        sys.path.insert(0, here)
    try:
        import grandma_gate
        return grandma_gate.agent_env_vars()
    except Exception:
        return ("DERPY_AGENT", "CLAUDECODE", "CODEX_SANDBOX", "CODEX_SANDBOX_NETWORK_DISABLED",
                "GEMINI_CLI", "ANTIGRAVITY_AGENT", "CURSOR_AGENT")


AGENT_ENV = _load_agent_env()


def under_an_agent():
    """Run by an AI agent's shell, which is often sandboxed (no DNS, no writes outside the workspace)."""
    return any(os.environ.get(v) for v in AGENT_ENV)


def headless_agent():
    """Started by the five-minute check's wake (connect.wake_env sets DERPY_HEADLESS): nobody is there to say yes."""
    return os.environ.get("DERPY_HEADLESS") == "1"


def owner_only(cmd, argv, rows=None, headless=True):
    """The row of owner-only.csv that makes `derpy CMD ARGV` the person's command, as its why, or "" (AG-P0-10,
    audit3). A woken agent's allow list has `derpy *` (agent-allow.csv), so the line is drawn here, from rows.
    who: headless (refused to an agent the timer woke, with nobody there) or any-agent (refused in any agent's
    shell). match: * (always), has:TOKEN, seq:A B (consecutive words), lacks:TOKEN, from:NAME (any --from value),
    from-not-app (a --from isn't an agent app in agent-runners.csv), file-outside-work (--file or --body-file outside
    WORK)."""
    if rows is None:
        with open(HERE / "owner-only.csv", newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    words = [str(w) for w in argv]
    # Every --from counts, not only the first: the CLIs take the last one (audit3 round 2, Antigravity), and say/ask
    # also take one back out of a swallowed text word ("hello --from will", _unswallow).
    senders = [words[i + 1] for i, w in enumerate(words[:-1]) if w == "--from"]
    parsed_files = None
    if cmd == "majordomo":             # its own parser decides who is speaking: "owner" when no --from was read
        senders = [majordomo_args(words)[0]]
    if cmd in ("say", "ask"):          # the very parser link_cli uses, so no shape slips between the two (round 3)
        sub_words = words[1:] if cmd == "ask" and words and not words[0].startswith("-") else words
        a, _, seen, parsed_files = say_args(sub_words, read=False, with_files=True)
        # only what say_args itself read counts: a "--from x" after "--" or eaten by "--to" is text, not a sender
        senders = seen + ([a["sender"]] if a["sender"] else [])
    if cmd == "publish":
        pub_opts, _name, pub_senders, pub_files = publish_args(words)
        senders = pub_senders + ([pub_opts["--from"]] if pub_opts["--from"] else [])
        parsed_files = pub_files
    for r in rows:
        if r["command"] != cmd or (r["who"] == "headless" and not headless):
            continue
        if r["who"] not in ("headless", "any-agent"):
            raise ValueError("owner-only.csv: unknown who %r" % r["who"])
        kind, _, val = r["match"].partition(":")
        if kind == "*":
            hit = True
        elif kind == "has":
            hit = val in words
        elif kind == "seq":
            seq = val.split()
            hit = any(words[i:i + len(seq)] == seq for i in range(len(words)))
        elif kind == "lacks":
            # "--from" with nothing after it ("say hi --from") names no one: judge by who was named, not the flag
            hit = (not senders) if val == "--from" else val not in words
        elif kind == "from":
            hit = val in senders
        elif kind == "from-not-app":
            sys.path.insert(0, str(HERE))
            import connect as link
            apps = {x["app"] for x in link.runners(retired=True)}
            hit = not senders or any(not x or x not in apps for x in senders)
        elif kind == "file-outside-work":
            files = parsed_files if parsed_files is not None else [
                words[i + 1] for i, w in enumerate(words[:-1]) if w in ("--file", "--body-file")]
            hit = any(not _inside(WORK, Path(f).expanduser()) for f in files)
        else:
            raise ValueError("owner-only.csv: unknown match %r" % r["match"])
        if hit:
            return r["why"]
    return ""


def _inside(root, p):
    try:
        Path(p).resolve().relative_to(Path(root).resolve())
        return True
    except (ValueError, OSError):
        return False


def request_update():
    """An agent asked for derpy update. Its sandbox may have no network (DERPY's agents hit DNS errors), so leave
    a request in the workspace, the one place every sandbox may write; the five-minute check, which runs outside
    any sandbox, updates within five minutes."""
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / ".derpy-update-request").write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "utf-8")
    ok("asked for an update: the five-minute check runs it outside your sandbox")
    return 0


def requested_update(launch=None, cfg=None):
    """The check's side: an agent left an update request in the workspace. Any sandbox can write that file, so
    it asks; it never overrides the person's no (AG-P0-7b, audit3): with updates off it's dropped and logged."""
    req = WORK / ".derpy-update-request"
    if not (req.exists() or req.is_symlink()):
        return ""
    req.unlink()
    if not updates_on(cfg if cfg is not None else load_config()):
        return "an agent asked for an update; updates are off (derpy update --auto on, or derpy update yourself)"
    (launch or _launch_self_update)()
    return "updating, as an agent asked"


def maybe_update(cfg, now=None, fetch=None, launch=None):
    """Called by the five-minute check. Every few hours, ask GitHub for the newest commit of the branch this copy
    came from; when it's newer, update in the background (derpy self-update). Off with auto_update: false;
    a copy installed from a folder never updates itself. Returns what it did, for link.log."""
    now = time.time() if now is None else now
    ref = cfg.get("ref") or ""
    if not updates_on(cfg) or not ref_ok(ref):
        return "off"
    if now - float(cfg.get("update_checked") or 0) < float(cfg.get("update_every_hours") or 6) * 3600:
        return "not yet"
    cfg["update_checked"] = now
    save_config(cfg)
    try:
        sha = (fetch or latest_commit)(ref)
    except Exception as e:                               # offline: try again next time
        return "couldn't ask GitHub (%s)" % type(e).__name__
    if not re.fullmatch(r"[0-9a-f]{40}", sha or "") or sha == cfg.get("commit"):
        return "current"
    (launch or _launch_self_update)()
    return "updating to %s" % sha[:7]


def _launch_self_update():
    kw = {"creationflags": 0x00000008 | 0x00000200 | 0x08000000} if os.name == "nt" else {"start_new_session": True}
    log = open(HOME / "update.log", "ab")
    subprocess.Popen([sys.executable, str(HERE / "derpy.py"), "self-update"], cwd=str(HOME),
                     stdin=subprocess.DEVNULL, stdout=log, stderr=log, **kw)


def self_update():
    """Stop Home, update, start Home again if it was running. The installer's last step runs agents setup, so
    new agent rows, fixes and command lines arrive with no one typing."""
    cfg = load_config()
    was = bool(cfg.get("home_pid"))
    if was and WINDOWS:
        # Closing the console can leave a PID behind. Never kill a possibly
        # reassigned PID or reopen a Home the user already closed.
        try:
            pid = int(cfg["home_pid"])
            if pid <= 0:
                raise ValueError("invalid Home PID")
            port = int(cfg.get("home_live_port") or cfg.get("home_port") or 8765)
            if not cfg.get("home_token") or not _home_running(port, cfg["home_token"]):
                if not _home_pid_gone(pid):
                    raise OSError("saved PID still exists but Home is not answering")
                cfg.pop("home_pid")
                save_config(cfg)
                was = False
        except (OSError, TypeError, ValueError, OverflowError, subprocess.TimeoutExpired) as exc:
            bad("Could not confirm Derpy Home state (%s). Close it and try again." % exc)
            return 1
    if was and stop_background():
        return 1
    rc = update(quiet=True)
    if rc != 0:                                       # say why where a person or an agent will look
        blocked = [c["name"] for c in network_checks() if not c["ok"]]
        print("self-update failed (exit %d)%s" % (rc, "; can't reach " + ", ".join(blocked) if blocked else ""))
    if was:
        start_background()
    return rc


def sandbox_cmd(argv, work=None):
    """derpy sandbox [--net] [--with NAME] IMAGE [COMMAND ...]: built in connect.sandbox_cmd (the woken agents'
    runner rows use the same door)."""
    sys.path.insert(0, str(HERE))
    import connect as link
    return link.sandbox_cmd(argv, work or WORK)


def sandbox_cli(argv):
    cmd = sandbox_cmd(argv)
    if not shutil.which("docker"):
        raise SystemExit("docker isn't on this computer (or isn't running), so derpy sandbox can't start")
    return subprocess.call(cmd)


def push_cli(argv):
    """derpy push --from AGENT BRANCH: push the current clone's HEAD to one of that agent's own branches on this
    computer, as push-rules.csv allows (box/<agent>-<box>/...). The one door to pushing, so a headless agent's
    allow list needs only `derpy *`, whatever shell it uses, and nothing can reach master."""
    sender, branch = "", ""
    while argv:
        w = argv.pop(0)
        if w == "--from" and argv:
            sender = argv.pop(0)
        else:
            branch = w
    cfg = load_config()
    box = cfg.get("link_name", "")
    with open(HERE / "push-rules.csv", newline="", encoding="utf-8") as fh:
        prefixes = [r["branch_prefix"] for r in csv.DictReader(fh) if r["agent"] == sender and r["box"] == box]
    if not prefixes:
        raise SystemExit("no push rule for %s on %s (push-rules.csv); hand the work over as a patch in "
                         "team-out/Process/handoffs/ instead" % (sender or "?", box or "this computer"))
    if branch and not any(branch.startswith(p) for p in prefixes):
        branch = prefixes[0] + branch.split("/")[-1]
    if not branch or not ref_ok(branch):
        raise SystemExit("derpy push --from %s NAME   (pushes HEAD to %sNAME)" % (sender, prefixes[0]))
    rc = subprocess.call(["git", "push", "origin", "HEAD:refs/heads/" + branch])
    if rc == 0:
        ok("pushed to %s" % branch)
    return rc


def publish_args(argv):
    """Shared parser for `derpy publish` and `owner_only` (CG-02): returns (opts, name, senders_seen, files_seen)."""
    argv = list(argv)
    opts, name, senders, files = {"--from": "", "--title": "", "--base": "master", "--body-file": ""}, "", [], []
    while argv:
        w = argv.pop(0)
        if w in opts and argv:
            v = argv.pop(0)
            opts[w] = v
            if w == "--from":
                senders.append(v)
            elif w == "--body-file":
                files.append(v)
        elif w == "--pr" and argv:
            opts["--title"] = argv.pop(0)
        else:
            name = w
    return opts, name, senders, files


def publish_cli(argv):
    """derpy publish --from AGENT NAME [--title T] [--base master] [--body-file F], in a git clone: queue its HEAD
    for the five-minute check, which pushes it to that agent's own branch (push-rules.csv) and opens a draft pull
    request. Works from any sandbox that can write the workspace; inside a container use /work/.derpy/publish.sh."""
    sys.path.insert(0, str(HERE))
    import connect as link
    opts, name, _, _ = publish_args(argv)
    if not (opts["--from"] and name):
        raise SystemExit("derpy publish --from AGENT NAME [--title T] [--base master] [--body-file F]")
    body = Path(opts["--body-file"]).read_text("utf-8") if opts["--body-file"] else ""
    try:
        d = link.make_publish(Path.cwd(), WORK, opts["--from"], name, opts["--title"], opts["--base"], body)
    except (ValueError, RuntimeError) as e:
        raise SystemExit(str(e))
    ok("queued %s (%s): the five-minute check pushes it and opens a draft pull request, then says so on the link"
       % (name, d))
    return 0


def mirror_cli(argv):
    """derpy mirror [list|clone DEST [--branch master]|fetch REF [--clone DIR] [--remote mirror]|sync]: read-only workspace git mirror."""
    sys.path.insert(0, str(HERE))
    import connect as link
    sub = argv.pop(0) if argv else "list"
    if sub == "list":
        try:
            refs = link.mirror_list(WORK)
        except (ValueError, csv.Error) as exc:
            raise SystemExit(str(exc)) from exc
        if not refs:
            note("no mirrored refs yet at %s (host tick keeps it fresh from installer/mirror-refs.csv)" % link.mirror_path(WORK))
            return 0
        for branch, sha, ctime in refs:
            stamp = time.strftime("%Y-%m-%d", time.gmtime(ctime))
            say("  {o}%-42s{x} {d}%s  %s{x}" % (branch, sha[:10], stamp))
        return 0
    if sub == "clone":
        opts, dest = {"--branch": None, "--remote": "origin"}, ""
        while argv:
            w = argv.pop(0)
            if w in opts and argv:
                opts[w] = argv.pop(0)
            else:
                dest = w
        if not dest:
            raise SystemExit("derpy mirror clone DEST [--branch master] [--remote origin]")
        try:
            res = link.mirror_clone(WORK, Path(dest), branch=opts["--branch"], remote=opts["--remote"])
        except (ValueError, RuntimeError) as e:
            raise SystemExit(str(e))
        ok("cloned %s (%s) into %s via %s" % (res["branch"], res["sha"][:10], res["dst"], res["via"]))
        return 0
    if sub == "fetch":
        opts, ref = {"--clone": str(Path.cwd()), "--remote": "mirror"}, ""
        while argv:
            w = argv.pop(0)
            if w in opts and argv:
                opts[w] = argv.pop(0)
            else:
                ref = w
        if not ref:
            raise SystemExit("derpy mirror fetch REF [--clone DIR] [--remote mirror]")
        try:
            res = link.mirror_fetch(WORK, Path(opts["--clone"]), ref, remote=opts["--remote"])
        except (ValueError, RuntimeError) as e:
            raise SystemExit(str(e))
        ok("fetched %s (%s) -> %s via %s" % (res["ref"], res["sha"][:10], res["remote_ref"], res["via"]))
        return 0
    if sub == "sync":
        res = link.mirror_refs(load_config(), HOME, WORK)
        if not res.get("ok"):
            raise SystemExit("mirror sync failed: %s" % res.get("error", res.get("skipped", "unknown")))
        ok("mirror synced (%s): %d mirrored, %d fetched, %d pruned, %d expired" % (
            res["path"], res["mirrored"], res["fetched"], res["pruned"], res["expired"]))
        return 0
    raise SystemExit("derpy mirror [list|clone DEST [--branch master]|fetch REF [--clone DIR] [--remote mirror]|sync]")


def agents_cli(argv):
    """Which app, which folder, which mode, for each agent app: rows in agent-apps.csv."""
    if argv and argv[0] == "--setup":
        if "--dry-run" in argv[1:]:
            sys.path.insert(0, str(HERE))
            import connect as link
            cfg = load_config()
            found = [r["app"] for r in link.runners() if link.find_runner(r)]
            may_wake = cfg.get("wake_by_timer") is not False
            idle = cfg.get("auto_update") is not True and not may_wake and not cfg.get("link_path")
            plan = {
                "dry_run": True,
                "work": str(WORK),
                "files": ["AGENTS.md", "CLAUDE.md", "GEMINI.md", ".derpy/publish.sh", ".derpy/mirror.py"],
                "found_runners": found,
                "would_schedule": not (os.environ.get("DERPY_NO_SCHEDULE") or _no_installs() or idle),
                "wake_by_timer": may_wake,
            }
            if "--json" in argv[1:]:
                print(json.dumps(plan, indent=2, sort_keys=True))
            else:
                say("  dry-run: would write %s into %s (found runners: %s)" % (
                    ", ".join(plan["files"]), WORK, ", ".join(found) or "none"))
            return 0
        return agents_setup()
    if argv and argv[0] == "--install":
        if under_an_agent():
            raise SystemExit("Only a person can install agent tools.")
        sys.path.insert(0, str(HERE))
        import connect as link
        all_runners = link.runners()
        known = {r["app"] for r in all_runners}
        unknown = [a for a in argv[1:] if a not in known]
        if unknown:
            raise SystemExit("unknown agent app %s (choose from: %s)" % (
                ", ".join(unknown), ", ".join(sorted(known))))
        rows = [r for r in all_runners if (r["app"] in argv[1:]) or (not argv[1:] and r["app"] != "gemini")]
        cfg = load_config()
        for r in rows:
            if link.find_runner(r):
                ok("%s: already here (%s)" % (r["app"], link.find_runner(r)))
            else:
                say("{b}%s{x}: %s" % (r["app"], link.install_runner(r, run=False)))
                try:
                    link.install_runner(r)
                except RuntimeError as e:
                    say("  {r}%s didn't install:{x} %s" % (r["app"], e))
                    continue
                ok("%s installed%s" % (r["app"], "" if link.find_runner(r) else " (open a new terminal if it isn't found yet)"))
            note("  sign-in: %s" % r["sign_in"])
            if r["app"] not in (cfg.get("wake_apps") or []):
                cfg["wake_apps"] = sorted(set(cfg.get("wake_apps") or []) | {r["app"]})
        save_config(cfg)
        return 0
    if argv[:2] in (["--wake", "on"], ["--wake", "off"]) and under_an_agent():
        raise SystemExit("Only the person at this computer can change timer wakes")
    if argv and argv[0] == "--wake":
        cfg = load_config()
        sys.path.insert(0, str(HERE))
        import connect as link
        apps = [r["app"] for r in link.runners()]
        what = argv[1] if len(argv) > 1 else "status"
        if what not in ("status", "on", "off"):
            raise SystemExit("derpy agents --wake [on|off|status] [%s]" % "|".join(apps))
        unknown = [a for a in argv[2:] if a not in apps]
        if unknown:
            raise SystemExit("unknown agent app %s (choose from: %s)" % (", ".join(unknown), ", ".join(apps)))
        pick = argv[2:] or apps
        if what == "on":
            if not argv[2:]:
                # A bare "on" undoes the last bare "off": the helpers it paused, or else the ones this computer has.
                # It never switches on a helper that isn't here (BEAST's check, 12-12).
                paused = cfg.pop("wake_paused", None)
                pick = paused if paused is not None else [r["app"] for r in link.runners() if link.find_runner(r)]
            cfg["wake_apps"] = sorted(set(cfg.get("wake_apps") or []) | set(pick))
            cfg["wake_off"] = [a for a in (cfg.get("wake_off") or []) if a not in pick]
            cfg["wake_by_timer"] = True                      # the person's yes, after a no at install
        elif what == "off":
            if not argv[2:]:
                cfg["wake_paused"] = sorted(a for a in (cfg.get("wake_apps") or []) if a not in (cfg.get("wake_off") or []))
            cfg["wake_apps"] = [a for a in (cfg.get("wake_apps") or []) if a not in pick]
            cfg["wake_off"] = sorted(set(cfg.get("wake_off") or []) | set(pick))   # setup won't turn it back on
        if what == "off" and not cfg.get("wake_apps"):
            cfg["wake_by_timer"] = False                     # every helper off: the timer may go if nothing else needs it
        save_config(cfg)
        if what in ("on", "off"):
            ensure_timer(cfg)
        for r in link.runners():
            exe = link.find_runner(r)
            say("  %-12s %-4s %s" % (r["app"], "on" if r["app"] in (cfg.get("wake_apps") or []) else "off",
                                       exe or "(not on this computer)"))
        return 0
    as_json = "--json" in argv
    rest = [a for a in argv if a != "--json"]
    rows = agent_apps()
    if rest:
        rows = [r for r in rows if r["app"] == rest[0].lower()]
        if not rows:
            raise SystemExit("derpy agents [%s]" % "|".join(r["app"] for r in agent_apps()))
    if as_json:
        sys.path.insert(0, str(HERE))
        import connect as link
        print(json.dumps({"apps": rows, "status": link.agent_status(load_config(), HOME)}, indent=2, sort_keys=True))
        return 0
    for r in rows:
        say("")
        say("{o}{b}%s{x} {d}(%s){x}" % (r["app"], r["vendor"]))
        say("  %s" % r["what_it_is"])
        for label, key in (("Get it", "get_it"), ("Use it for", "use_it_for"), ("Open", "open_this_folder"),
                           ("Mode", "mode"), ("Why", "why_this_mode"), ("Once", "the_one_approval"),
                           ("First message", "first_message")):
            say("  {b}%-13s{x} %s" % (label, r[key].replace("{work_typed}", "%USERPROFILE%\\DERPYBase" if WINDOWS else "~/DERPYBase").replace("{work}", str(WORK))))
        note("  checked against %s" % r["checked"])
    return 0


def say_args(argv, read=True, with_files=False):
    """How `derpy say` reads its words: ({sender, to}, text words, every --from value seen[, file paths]). The last
    --from wins, and a --from swallowed into the text (PowerShell quoting) counts when no flag gave one. owner_only()
    calls this same function, so what it checks is what say sends (audit3 round 3, Antigravity). read=False leaves
    --file unread (owner_only only needs the names)."""
    argv = list(argv)
    a, words, seen, files, file_paths = {"sender": "", "to": ""}, [], [], [], []
    while argv:
        w = argv.pop(0)
        if w == "--":                      # quoting-safe form: derpy say --from claude -- the text
            words += argv
            break
        if w in ("--from", "--to") and argv:
            v = argv.pop(0)
            a["sender" if w == "--from" else "to"] = v
            if w == "--from":
                seen.append(v)
        elif w == "--file" and argv:
            f = argv.pop(0)
            file_paths.append(f)
            files.append(Path(f).read_text("utf-8").strip() if read else "")
        else:
            words.append(w)
    # A file's text is the message, never flags: only the typed words give back a swallowed --from (audit3
    # round 3b, Antigravity), so reading the file or not can't change who is speaking.
    cleaned = [w for w in _unswallow(words, a) + files if w]
    return (a, cleaned, seen, file_paths) if with_files else (a, cleaned, seen)


def _unswallow(words, a):
    """PowerShell can hand `derpy say "text" --from claude` over as one word ending in `" --from claude`. Take
    trailing --from/--to back out of the text and drop the stray quotes."""
    text = " ".join(words)
    while True:
        m = re.search(r'["\']*\s+--(from|to)\s+["\']?([A-Za-z0-9:_.-]+)["\']?\s*$', text)
        if not m:
            break
        a["sender" if m.group(1) == "from" else "to"] = a.get("sender" if m.group(1) == "from" else "to") or m.group(2)
        text = text[:m.start()]
    text = text.strip().strip('"').strip()
    return [text] if text else []


def front_hello(cfg, link, p, box, poll=20):
    """The front PC's first test: one ask to a bigger computer, then wait for its answer and show it."""
    if not box:
        say("  {y}No bigger computer is linked yet,{x} so there's no one to say hello to. Start DERPYBase on it first.")
        return 1
    mid = link.say(cfg, HOME, p.get("hello", "hello"), sender="front", to="box-" + box, work=WORK)
    if not mid:
        note("the hello is queued and goes out with the next check: derpy inbox shows the answer when it comes")
        return 0
    ok("said hello to box:%s; waiting for its answer (up to %s minutes)..." % (box, p.get("hello_minutes", "15")))
    until = time.time() + 60 * float(p.get("hello_minutes") or 15)
    while time.time() < until:
        got = link.answer_after(cfg, box, mid)
        if got:
            ok("box:%s answered: %s" % (box, got[1]))
            note("It works. From now on: derpy ask %s -- what you need, and derpy inbox for answers." % box)
            return 0
        time.sleep(poll)
    say("  {y}No answer yet.{x} That's usually Drive still syncing or %s asleep: derpy inbox shows it when it "
        "comes, and derpy connected shows whether %s is up." % (box, box))
    return 2


def share_cli(cfg, link, argv):
    sh = share_mod()
    what = argv[0] if argv else "status"
    if what == "on":
        target = argv[argv.index("--for") + 1] if "--for" in argv and argv.index("--for") + 1 < len(argv) else ""
        if not target:
            raise SystemExit("derpy share on --for BOX|ADDRESS   (the front PC: its box name on the link, or its address)")
        addr = target if sh.home_net(target) else link.box_address(cfg, link.slug(target.replace("box:", "")))
        if not addr:
            raise SystemExit("box:%s hasn't told the link its address yet: run derpy front on it (or give its "
                             "address: ipconfig there shows the IPv4 Address)" % target)
        share = sh.plan(addr)
        old = cfg.get("share")
        if old:
            sh.apply_firewall(old, on=False)
        cfg["share"] = share
        save_config(cfg)
        say("{b}The LAN view: what this opens{x}")
        for line in sh.opens():
            say("  - " + line)
        done, cmds = sh.apply_firewall(share, on=True)
        if not done:
            say("  {y}One step needs an administrator:{x} open PowerShell as administrator and run")
            for c in cmds:
                say("    " + sh.quote(c))
            note("Until then Windows keeps the front PC out (nothing else changes). derpy share off undoes it all.")
        elif cmds:
            ok("firewall rule %r: TCP %d from %s only, Private networks only" % (sh.setting("firewall_rule"),
                                                                                  share["port"], addr))
        if cfg.get("link_path"):
            link.share_announce(cfg, HOME, sh.offer_body(share, cfg["link_name"]))
            ok("on the front PC run derpy view %s and check the address %s" % (cfg["link_name"], sh.endpoint(share)))
            say("  Pairing code (keep private) " + share["token"])
        else:
            note("on the front PC, open %s" % sh.url(share))
        if restart_home_if_running():
            ok("Derpy Home restarted with the LAN view on %s:%d" % (share["bind"], share["port"]))
        else:
            note("start Derpy Home (derpy start) and the LAN view comes up with it")
        return 0
    if what == "off":
        old = cfg.pop("share", None)
        save_config(cfg)
        done, cmds = sh.apply_firewall(old or {}, on=False)
        if not done:
            say("  {y}To remove the firewall rule, run this in PowerShell as administrator:{x}")
            for c in cmds:
                say("    " + sh.quote(c))
        if cfg.get("link_path"):
            link.share_announce(cfg, HOME, "off")
        restart_home_if_running()
        ok("the LAN view is off: Home listens on 127.0.0.1 only and the pairing code is retired")
        return 0
    cur = cfg.get("share")
    if not cur:
        say("  The LAN view is off: Derpy Home listens on 127.0.0.1 only. derpy share on --for BOX switches it on.")
        return 0
    say("  The LAN view is on: %s:%d, for %s only." % (cur["bind"], cur["port"], cur["for"]))
    for line in sh.opens():
        say("  - " + line)
    return 0


def link_cli(cmd, argv):
    sys.path.insert(0, str(HERE))
    import connect as link
    cfg = load_config()
    if cmd == "connect":
        a = {"name": None, "folder": None, "join": False, "dry_run": False}
        as_json = False
        while argv:
            flag = argv.pop(0)
            if flag == "--join":
                a["join"] = True
            elif flag == "--dry-run":
                a["dry_run"] = True
            elif flag == "--json":
                as_json = True
            elif flag in ("--name", "--folder") and argv:
                a[flag[2:]] = argv.pop(0)
            else:
                raise SystemExit("derpy connect [--join] [--name NAME] [--folder PATH] [--dry-run] [--json]")
        if a["dry_run"]:
            plan = link.connect(cfg, HOME, say=lambda *_: None, **a)
            if as_json:
                print(json.dumps(plan, indent=2, sort_keys=True))
            else:
                say("  dry-run: would %s %s as box:%s" % (plan["action"], plan["link_path"], plan["link_name"]))
            return 0
        say("{b}Connecting this computer{x}")
        cfg.update(link.connect(cfg, HOME, say=print, **a))
        save_config(cfg)
        write_agent_files(quiet=True)   # the workspace's AGENTS.md now says which box this is
        print()
        link.show(link.status(cfg), say=print)
        note("On your other computer: derpy connect --join. Then derpy connected on both: the digests match.")
        return 0
    if cmd == "front":
        a = {"name": None, "folder": None}
        hello = None
        while argv:
            flag = argv.pop(0)
            if flag in ("--name", "--folder") and argv:
                a[flag[2:]] = argv.pop(0)
            elif flag == "--hello":
                hello = argv.pop(0) if argv and not argv[0].startswith("-") else ""
            else:
                raise SystemExit("derpy front [--name NAME] [--folder PATH] [--hello [BOX]]")
        p = link.profile("front")
        say("{b}Making this computer a %s{x}" % p.get("label", "front PC"))
        cfg.update(link.connect(cfg, HOME, say=print, join=p.get("link") == "join", role="front", **a))
        if p.get("wake") == "off":
            cfg["wake_paused"] = sorted(set(cfg.get("wake_apps") or []) - set(cfg.get("wake_off") or []))
            cfg["wake_off"] = sorted(set(cfg.get("wake_off") or []) | {r["app"] for r in link.runners()})
            cfg["wake_apps"], cfg["wake_by_timer"] = [], False
        if p.get("voices") == "off":
            cfg["voices"] = "off"
        save_config(cfg)
        addr = share_mod().lan_address()
        if share_mod().home_net(addr):
            link.address_announce(cfg, HOME, addr)
        write_agent_files(quiet=True)
        print()
        link.show(link.status(cfg), say=print)
        others = [b["box"][4:] for b in link.status(cfg)["boxes"] if not b["this_computer"] and b["box"] != "box:sandbox"]
        note("Hand work to %s: derpy ask %s -- what you need. Read replies with derpy inbox."
             % (" or ".join(others) or "another computer", others[0] if others else "BOX"))
        if hello is not None:
            return front_hello(cfg, link, p, hello or link.big_box(cfg))
        return 0
    if cmd == "link-tick":
        # run by the scheduler with no window, so it keeps its own short log of what each check did
        log = HOME / "link.log"
        try:
            cfg["_save"] = lambda c: save_config({k: v for k, v in c.items() if k != "_save"})
            out = link.tick(cfg, HOME, work=WORK) if cfg.get("link_path") else \
                {"linked": False, "team": link.team_sync(cfg, WORK)}   # one computer: the same folder, local
            asked = wished_update(load_config(), link.update_wish(cfg)) if cfg.get("link_path") else "no ask"
            out["update"] = requested_update(cfg=load_config()) or (
                asked if asked.startswith("updating") else maybe_update(load_config()))
            out = json.dumps(out)
        except Exception as e:
            out = json.dumps({"error": "%s: %s" % (type(e).__name__, e)})
            raise
        finally:
            old = log.read_text("utf-8").splitlines()[-200:] if log.exists() else []
            log.write_text("\n".join(old + ["%s %s" % (time.strftime("%Y-%m-%dT%H:%M:%S"), out)]) + "\n", "utf-8")
        print(out)
        return 0
    if not cfg.get("link_path") and not (cmd == "digest" and ("--help" in argv or "-h" in argv)):
        raise SystemExit("This computer isn't linked yet: derpy connect")
    if cmd == "connected":
        st = link.status(cfg)
        if "--json" in argv:
            print(json.dumps(st, indent=1))
        else:
            link.show(st, say=print)
        return 0
    if cmd in ("say", "ask-parsed"):
        a, words, _ = say_args(argv) if cmd == "say" else argv
        if not words:
            raise SystemExit('derpy say --from codex [--to member] -- text   (or --file note.txt)')
        mid = link.say(cfg, HOME, " ".join(words), work=WORK, **a)
        if mid:
            ok("said it on the link: %s" % mid)
        else:
            ok("queued in %s; it goes out with the next check, within five minutes" % (WORK / "link-outbox"))
        return 0
    if cmd == "ask":
        if not argv or argv[0].startswith("-"):
            raise SystemExit("derpy ask BOX [--from APP] -- what you need   (derpy connected lists the boxes)")
        box = link.slug(argv.pop(0).replace("box:", ""))
        boxes = {b["box"][4:] for b in link.status(cfg)["boxes"]}
        if box not in boxes:
            raise SystemExit("There's no box:%s on the link. Linked: %s" % (box, ", ".join(sorted(boxes))))
        if box == cfg.get("link_name"):
            raise SystemExit("box:%s is this computer: ask it here, or name another one" % box)
        # The words owner_only() checked, parsed by the same say_args, with the box as the one "to": never new
        # words added to argv, which a dangling --from or --file would swallow (audit3 round 4, Antigravity).
        a, words, _ = say_args(argv)
        a["to"] = "box-" + box
        return link_cli("ask-parsed", (a, words, None))
    if cmd == "share":
        return share_cli(cfg, link, argv)
    if cmd == "view":
        if not argv:
            raise SystemExit("derpy view BOX   (the computer that ran derpy share on for this one)")
        box = link.slug(argv[0].replace("box:", ""))
        offer = link.share_offer(cfg, box)
        if not offer:
            raise SystemExit("box:%s hasn't switched its LAN view on. On it: derpy share on --for %s"
                             % (box, cfg.get("link_name", "this-pc")))
        sh = share_mod()
        if not sh.valid_offer(offer, box):
            raise SystemExit("Invalid LAN offer. Ask the other computer to share again.")
        mine = sh.lan_address(urllib.parse.urlsplit(offer["url"]).hostname)
        if mine != offer["for"]:
            raise SystemExit("This offer is for a different network address. Ask the other computer to share again.")
        say("Check that %s matches the address shown on %s." % (offer["url"], box))
        token = getpass.getpass("If it matches, enter the pairing code shown there: ")
        if not re.fullmatch(r"[A-Za-z0-9_-]{32}", token):
            raise SystemExit("Invalid pairing code")
        if not open_url(offer["url"] + "?t=" + token):
            raise SystemExit("Could not open the browser. Use the address shown on the sharing computer.")
        return 0
    if cmd == "digest":
        import bus_digest
        try:
            return bus_digest.main(link, cfg, HOME, argv)
        except (ValueError, OSError, KeyError, csv.Error) as exc:
            raise SystemExit(str(exc))
    if cmd == "inbox":
        for when, mid, body in link.inbox(cfg, int(argv[0]) if argv and argv[0].isdigit() else 10):
            print("  %s  %s" % (when, body))
        return 0
    if cmd == "voices":
        return voices_cli(link, cfg, argv)
    if cmd == "majordomo":
        return majordomo_cli(link, cfg, argv)
    if cmd == "disconnect":
        link.unschedule()
        for k in ("link_path", "link_writer"):
            cfg.pop(k, None)
        save_config(cfg)
        ok("this computer no longer keeps in step; the link folder and its history stay where they are")
        return 0


OWNER_EVENTS = ("appoint", "pause", "resume", "reconcile", "keep_cover", "reassign")


def majordomo_args(argv):
    """How `derpy majordomo` reads its words: (sender, id, kw, other words). --from, --id, --class and --brief each
    take the next word whatever it is. owner_only() calls this same function, so `--id --from ...` can't look like a
    --from to one and an --id to the other (audit3 round 5, Antigravity)."""
    sender, cmd_id, kw = "owner", None, {}
    args, it = [], iter(argv)
    for a in it:
        if a in ("--from", "--id", "--class", "--brief"):
            v = next(it, "")
            if a == "--from":
                sender = v
            elif a == "--id":
                cmd_id = v
            else:
                kw[{"--class": "task_class", "--brief": "brief"}[a]] = v
        else:
            args.append(a)
    return sender, cmd_id, kw, args


def majordomo_cli(link, cfg, argv):
    """derpy majordomo: the installed recovery route (modules/majordomo). Owner commands run only here, on the box
    itself (rows/routes.csv); agents send worker commands with --from or through WORK/majordomo-inbox/."""
    import time as _t
    if argv[:1] == ["witness"]:
        say(link.majordomo_witness(cfg, HOME, WORK, check="--check" in argv))
        return 0
    if argv[:1] == ["tick"]:
        say(json.dumps(link.majordomo_tick(cfg, HOME, WORK), indent=1, default=str))
        return 0
    M, md = link.majordomo_open(cfg, HOME)
    try:
        if not argv or argv[0] == "status":
            for d in md.duties():
                say("  {o}%-24s{x} %-9s lead %-12s holder %-12s gen %d cp %d" % (
                    d["duty"], d["state"], d["lead"], d["holder"] or "-", d["gen"], d["cp"]))
                say("  {d}%s{x}" % md.display(d))
            if not md.duties():
                note("no Majordomo duties on this computer: derpy majordomo appoint DUTY LEAD [--class review]")
            age = md.supervision_age()
            if age is not None and age > 900:
                note("the monitor last ran %d minutes ago: is the five-minute check running?" % (age // 60))
            return 0
        sender, cmd_id, kw, args = majordomo_args(argv)
        if sender == "owner" and (under_an_agent() or headless_agent()):   # T10, whatever owner_only saw (round 5)
            raise SystemExit("derpy majordomo: owner commands (team rule T10) are the person's, run on the box "
                             "itself; an agent sends worker commands with --from APP")
        if len(args) < 2:
            raise SystemExit("derpy majordomo [--from APP] [--id ID] EVENT DUTY [LEAD | key=value ...]  "
                             "(events: modules/majordomo/rows/transitions.csv)")
        ev, duty, rest = args[0], args[1], args[2:]
        for r in rest:
            if "=" in r:
                k, v = r.split("=", 1)
                kw[k] = v
            elif ev in ("appoint", "reassign"):
                kw["lead"] = r
            elif ev == "reconcile" and r in ("happened", "not_happened"):
                kw["happened"] = r
            elif ev == "reconcile":
                kw["evidence_sha256"] = r
        role = "owner" if sender == "owner" else "worker"
        if role == "owner" and ev not in OWNER_EVENTS:
            raise SystemExit("%s is an agent's command: add --from APP" % ev)
        if role == "worker" and ev in OWNER_EVENTS:
            raise SystemExit("%s is the person's command (team rule T10): run it without --from" % ev)
        d = md.duty(duty)
        if role == "worker" and d and "ticket" not in kw:
            kw["ticket"] = str(d["gen"])
        cmd = dict(kw, sender=sender, duty=duty, event=ev, cmd_id=cmd_id or "%s-%s-%d" % (sender, ev, _t.time_ns()))
        try:
            r = md.apply(cmd, role)
        except M.Refused as e:
            raise SystemExit("refused: %s" % e.code)
        ok("%s %s: %s%s" % (ev, duty, r["outcome"], " (retry: original receipt)" if r.get("duplicate") else ""))
        say("  {d}%s{x}" % r["notice"])
        return 0
    finally:
        md.close()


def voices_cli(link, cfg, argv):
    """derpy voices: one member of each community speaks for it, from the strongest computer (rows:
    modules/switchboard/communities/rows/voices.csv and voice-duties.csv)."""
    V = link.voices_mod()
    if argv and argv[0] in ("on", "off"):
        cfg["voices"] = argv[0]
        save_config(cfg)
        ok("community voices %s on this computer" % argv[0])
        return 0
    if argv[:1] == ["--box"] and len(argv) > 1:
        if argv[1] == "auto":
            cfg.pop("voices_box", None)
        else:
            cfg["voices_box"] = argv[1]
        save_config(cfg)
        ok("voices speak from %s" % (argv[1] if argv[1] != "auto" else "the computer with the most memory"))
        return 0
    if argv[:1] == ["--try"] and len(argv) >= 3:     # one duty now, printed, not posted: for timing a model
        model, secs, text = link.voices_try(cfg, argv[1], argv[2])
        say("voices on DERPYBase %s" % (cfg.get("ref", "local copy") + (" @ " + cfg["commit"][:7]
                                                                          if cfg.get("commit") else "")))
        print("  %s/%s on %s, %.0f s (not posted)" % (argv[1], argv[2], model or "no model", secs))
        print("  " + (text or "NOTHING").replace("\n", "\n  "))
        return 0
    if argv[:1] == ["--run"]:
        say("voices on DERPYBase %s" % (cfg.get("ref", "local copy") + (" @ " + cfg["commit"][:7]
                                                                          if cfg.get("commit") else "")))
        said = link.voices_run(cfg, HOME, WORK)
        for c, duty, where, text in said:
            print("  %s/%s -> %s: %s" % (c, duty, where, text[:200].replace("\n", " ")))
        return 0
    if argv[:1] == ["--ps"]:                 # what Ollama holds in memory, and the voices' last log lines
        try:
            for m in V.loaded():
                print("  loaded: %-28s %6.1f GB  until %s" % (m["name"], m["size_gb"], m["until"]))
        except Exception as e:
            print("  Ollama didn't answer: %s" % e)
        log = HOME / "voices.log"
        for line in (log.read_text("utf-8", "replace").splitlines()[-20:] if log.exists() else []):
            print("  " + line)
        return 0
    d = V.load()
    ram = V.memory_gb()
    state, installed, detail = V.ollama_probe()
    if argv[:1] == ["--pull"]:
        if installed is None:
            raise SystemExit("Ollama isn't running here: start it (or install it from ollama.com) first")
        free = V.free_gb()
        want, need, room = V.pull_ok(d, ram, installed, free)
        if not want:
            ok("every voice already has its model here")
        elif not room:
            raise SystemExit("not pulling: %s need about %.0f GB and the disk has %.0f GB free; %d GB must stay free"
                             % (", ".join(want), need, free, V.KEEP_FREE_GB))
        for m in want:
            say("{b}ollama pull %s{x}" % m)
            r = subprocess.run([shutil.which("ollama") or "ollama", "pull", m])
            if r.returncode != 0:
                raise SystemExit("ollama pull %s failed (exit %d)" % (m, r.returncode))
        return 0
    where, me = link.voices_where(cfg, HOME, ram=ram, installed=installed, state=state)
    say("{b}The five communities' voices{x}")
    print("  this computer: %s, %d GB, Ollama %s%s, DERPYBase %s" % (
        cfg.get("link_name"), ram, V.STATES[state], "" if state == "ready" else " (%s)" % detail,
        cfg.get("ref", "local copy") + (" @ " + cfg["commit"][:7] if cfg.get("commit") else "")))
    if cfg.get("voices") == "off":
        print("  voices: paused on purpose here (derpy voices on resumes); the link is told so")
    if where == cfg.get("link_name") and V.waiting(me):
        print("  the voices are pinned here and waiting: %s" % V.waiting(me))
    starts = V.at_sign_in()
    if starts is not None:                   # read only: adding one is a host change, for our human's signed yes
        live = V.starts_at_sign_in(starts)
        print("  Ollama at sign-in: %s" % ((", ".join(starts) + ("  (more than one: it starts twice)"
                                                                  if len(live) > 1 else "")) if starts
                                            else "no Startup or HKCU Run entry (scheduled tasks not checked)"))
    for name, r in sorted(link.voices_reports(cfg).items()):
        if name == cfg.get("link_name"):
            continue
        why = V.waiting(r)
        print("  %s: %s GB, Ollama %s, %s models, last heard %s, Ollama checked %s%s" % (
            name, r.get("ram_gb", "?"), V.STATES.get(r.get("state"), "running" if r.get("ollama") == "yes"
                                                     else "not running"),
            r.get("models", "?"), r.get("heard", "unknown"), r.get("seen", "unknown"),
            "  (%s: %s)" % ("waiting, pinned" if name == where else "not placing the voices", why) if why else ""))
    want, need, room = V.pull_ok(d, ram, installed or set(), V.free_gb())
    print("  disk: %.0f GB free where Ollama keeps models%s" % (V.free_gb(), "; the missing models need about %.0f GB"
                                                                 " (%s)" % (need, "room" if room else "NOT enough room")
                                                                 if want else ""))
    print("  they speak from: %s%s" % (where or "nowhere yet (no linked computer with Ollama)",
                                       "  (this one)" if where == cfg.get("link_name") else ""))
    for c, s in sorted(V.speakers(d).items(), key=lambda x: V.VOICED.index(x[0])):
        use, best = V.pick(s["rungs"], ram, installed or set()), V.pick(s["rungs"], ram)
        print("  %-8s %-9s %-24s %s" % (s["community_name"], s["name"].split()[0], use["model"] if use else "-",
                                        "" if use == best else "(best here: %s; derpy voices --pull)" % best["model"]))
    if cfg.get("voices") == "off":
        note("voices are off on this computer: derpy voices on")
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv.pop(0) if argv else "home"
    if cmd in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    if under_an_agent() or headless_agent():  # the person's commands stay the person's (owner-only.csv)
        why = owner_only(cmd, argv, headless=headless_agent())
        if why:
            raise SystemExit("derpy %s: that's the person's command, not an agent's (%s). Ask them to run it in "
                             "their own terminal." % (" ".join([cmd] + argv[:2]), why))
    if cmd in ("-V", "--version", "version"):
        cfg = load_config()
        print("derpy %s · DERPYBase %s%s" % (VERSION, cfg.get("ref", "local copy"),
                                             " @ " + cfg["commit"][:7] if cfg.get("commit") else ""))
        return 0
    if cmd == "home":
        setup(quiet=True)
        port = int(os.environ.get("DERPY_PORT", "8765"))
        serve(port, "--no-open" not in argv)
        return 0
    if cmd == "agents":
        return agents_cli(argv)
    if cmd == "start":
        return start_background()
    if cmd == "self-update":
        return request_update() if under_an_agent() else self_update()
    if cmd == "sandbox":
        return sandbox_cli(argv)
    if cmd == "push":
        return push_cli(argv)
    if cmd == "publish":
        return publish_cli(argv)
    if cmd == "seal":
        sys.path.insert(0, str(HERE))
        import connect as link
        try:
            print(link.mirror_seal(WORK, argv))
        except (ValueError, OSError, csv.Error) as exc:
            raise SystemExit(str(exc))
        return 0
    if cmd == "mirror":
        return mirror_cli(argv)
    if cmd == "stop":
        return stop_background()
    if cmd in ("connect", "front", "ask", "connected", "disconnect", "link-tick", "say", "inbox", "digest", "voices", "majordomo", "share",
               "view"):
        return link_cli(cmd, argv)
    if cmd == "setup":
        setup()
        return 0
    if cmd == "list":
        for t in tools():
            say("  {o}%-13s{x} %-32s {d}%s%s{x}" % (t["key"], t["title"], t["page"], "  (rebuild)" if t["rebuild"] else ""))
        return 0
    if cmd == "open":
        if not argv:
            raise SystemExit("derpy open TOOL (derpy list shows them)")
        p = REPO / tool(argv[0])["page"]
        ok("opening %s" % p)
        if not open_path(p):
            note("open this file in your browser: %s" % p)
        return 0
    if cmd == "rebuild":
        t = tool(argv[0] if argv else "")
        if not t["rebuild"]:
            raise SystemExit("%s is prebuilt; nothing to rebuild" % t["title"])
        s = REPO / t["rebuild"]
        return _job_cli([("rebuild %s from rows" % t["title"], [sys.executable, str(s)], s.parent)], "Rebuild")
    if cmd == "bring-in":
        if not argv:
            raise SystemExit("derpy bring-in FILE")
        src = Path(argv[0]).expanduser().resolve()
        if not src.exists() and not re.match(r"^[a-z]+:", argv[0]):
            raise SystemExit("no file %s" % src)
        setup(quiet=True)
        d = intake_dir(src.name)
        d.mkdir(parents=True, exist_ok=True)
        (d / "source.txt").write_text(str(src), "utf-8")
        rc = _job_cli(plan_steps(src), "Bring in %s" % src.name)
        if rc == 0:
            print()
            print((d / "review.md").read_text("utf-8"))
            say("  next: {o}derpy approve %s{x} (every column) or {o}derpy approve %s STREAM.COLUMN --meaning \"...\"{x}"
                % (d.name, d.name))
        return rc
    if cmd == "approve":
        if not argv:
            raise SystemExit("derpy approve NAME [STREAM.COLUMN] [--meaning M]")
        name = argv.pop(0)
        plan = read_plan(name)
        a = {}
        while argv and argv[0].startswith("--") is False:
            a["target"] = argv.pop(0)
        while argv:
            flag = argv.pop(0).lstrip("-").replace("-", "_")
            a[flag] = argv.pop(0) if argv else ""
        if "target" in a:
            approvals = [a]
        else:
            streams = sorted({r["stream"] for r in plan["rows"]})
            approvals = [dict(a, target=s) for s in streams]
        rc = _job_cli(approve_steps(name, approvals), "Approve")
        if rc == 0:
            say("  next: {o}derpy load %s{x}" % name)
        return rc
    if cmd == "load":
        name = argv[0] if argv else ""
        rc = _job_cli(load_steps(name), "Load %s" % name)
        if rc == 0:
            say("  next: {o}derpy send-out xlsx{x} (or csv, parquet, sqlite, postgres)")
        return rc
    if cmd == "send-out":
        out, steps = export_steps(argv[0] if argv else "")
        rc = _job_cli(steps, "Send out")
        if rc == 0:
            keep_latest(out, argv[0])
            ok("files in %s (and a copy in exports/latest-%s)" % (out, argv[0]))
        return rc
    if cmd == "studio":
        try:
            steps = studio_steps()
        except ValueError as e:
            raise SystemExit(str(e))
        rc = _job_cli(steps, "Studio on your data")
        if rc == 0:
            ok("page: %s" % STUDIO_OUT)
            if not open_url(STUDIO_OUT.as_uri()):
                note("open that file in your browser")
        return rc
    if cmd == "demo":
        out, steps = demo_steps(argv[0] if argv else "")
        out.mkdir(parents=True, exist_ok=True)
        rc = _job_cli(steps, "Demo")
        if rc == 0:
            ok("everything it wrote is in %s" % out)
        return rc
    if cmd == "postgres":
        action = argv[0] if argv else "status"
        if action == "start":
            url = pg_start(note)
            ok("running: %s" % re.sub(r":[^:@/]+@", ":•••@", url))
        elif action == "stop":
            pg_stop(note)
        elif action == "url":
            print(pg_url(required=True))
        else:
            cfg = load_config()
            if not pg_bin_dir():
                note("PostgreSQL isn't installed (it's an install option)")
            elif not cfg.get("postgres"):
                note("installed, never started: derpy postgres start")
            else:
                (ok if pg_running(cfg) else bad)("127.0.0.1:%d %s" % (cfg["postgres"]["port"],
                                                                    "running" if pg_running(cfg) else "stopped"))
        return 0
    if cmd == "dossier":
        setup(quiet=True)
        ok_, text = dossier(*(argv or ["help"]), check=False)
        print(text)
        return 0 if ok_ else 1
    if cmd == "ai":
        return ai_report()
    if cmd == "doctor":
        optional = ("duckdb", "pyarrow", "openpyxl", "dlt", "PostgreSQL", "Postgres server", "Local AI")
        if "--json" in argv:
            checks = doctor_checks() + network_checks()
            sys.path.insert(0, str(HERE))
            import grandma_gate
            gg = grandma_gate.check(HERE)
            required_ok = all(c["ok"] for c in checks if c["name"] not in optional)
            print(json.dumps({"ok": bool(required_ok and gg["ok"]), "checks": checks, "grandma_gate": gg},
                             indent=2, sort_keys=True))
            return 0 if (required_ok and gg["ok"]) else 1
        say(TIGER)
        worst = 0
        for c in doctor_checks() + network_checks():
            if c["ok"]:
                ok("%-16s %s" % (c["name"], c["detail"]))
            elif c["name"] in optional:
                say("  {y}○{x} %-16s %s" % (c["name"], c["detail"]))
            else:
                bad("%-16s %s" % (c["name"], c["detail"]))
            if not c["ok"] and c["fix"]:
                note("    → " + c["fix"])
                worst = max(worst, 0 if c["name"] in optional else 1)
        return worst
    if cmd == "update":
        if argv and argv[0] == "--auto" and (len(argv) == 1 or argv[1:] in (["on"], ["off"], ["status"])):
            return auto_update_cli(argv[1:])
        if argv == ["--refresh"]:
            if under_an_agent() or headless_agent():
                raise SystemExit("Run derpy update --refresh in your own terminal on the host")
            return update(refresh=True)
        if argv and argv != ["--here"]:
            raise SystemExit("Usage: derpy update [--refresh | --here | --auto on|off]")
        if (under_an_agent() or headless_agent()) and "--here" not in argv:   # a woken agent asks too (round 5)
            return request_update()
        return update()
    if cmd == "add":
        option = argv[0] if argv else ""
        rc = _job_cli(add_steps(option), "Add %s" % option)
        if rc == 0:
            record_extra(option)
            ok("added %s" % option)
        return rc
    if cmd == "uninstall":
        uninstall("--everything" in argv)
        return 0
    print(__doc__)
    say("{r}derpy: unknown command %r{x}" % cmd)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, RuntimeError) as e:
        say("{r}derpy:{x} %s" % e)
        sys.exit(1)
