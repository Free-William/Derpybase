#!/usr/bin/env python3
"""Rows -> desktop shell config, for each face of the one shell.

shell.csv holds what every face shares (how Home starts, first-run setup, link and download rules, places).
faces/<face>.csv holds one app: its name, window, menus, tray, allowed derpy commands, file types. A face row
replaces a shared row with the same kind and key. This writes, per face, faces/<face>.json (what the Rust side
reads, baked in at build time with DERPY_FACE=<face>) and the Tauri config: src-tauri/tauri.conf.json for the
default face (studio) and src-tauri/faces/<face>.conf.json, a --config override, for the others.
Stdlib only. Run: python modules/desktop/gen.py [--check]"""
import csv, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_FACE = "studio"
ACTIONS = ("go", "api", "os", "url", "open", "view", "derpy", "sep")
OS_ACTIONS = {"quit", "reload", "fullscreen", "show", "hide"}
API_ACTIONS = {"/api/reveal"}          # the only Home POSTs a menu may make (body {})
# derpy subcommands a menu may never run: they change the install, publish, move data or speak for someone.
NEVER = {"uninstall", "update", "self-update", "publish", "push", "sandbox", "say", "connect", "disconnect",
         "approve", "load", "send-out", "add", "postgres", "bring-in", "link-tick", "start", "stop", "home"}
SAFE_ARG = re.compile(r"^[A-Za-z0-9_.-]+$")


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def faces():
    return sorted(p.stem for p in (HERE / "faces").glob("*.csv"))


def merged(face, base=None, face_rows=None):
    base = load(HERE / "shell.csv") if base is None else base
    face_rows = load(HERE / "faces" / (face + ".csv")) if face_rows is None else face_rows
    own = {(r["kind"], r["key"]) for r in face_rows}
    return face_rows + [r for r in base if (r["kind"], r["key"]) not in own]   # the face's order leads


def size(v):
    w, h = v.lower().split("x")
    return int(w), int(h)


def build(rows, face=DEFAULT_FACE):
    one = {}
    for r in rows:
        if r["kind"] not in ("menu", "tray", "stage", "cache") and (r["kind"], r["key"]) in one:
            raise ValueError("duplicate %s,%s row" % (r["kind"], r["key"]))
        one[(r["kind"], r["key"])] = r

    def get(kind, key, col="value", default=None):
        if (kind, key) not in one:
            if default is not None:
                return default
            raise ValueError("%s needs a %s,%s row" % (face, kind, key))
        return one[(kind, key)][col]

    allow = {r["key"]: r["value"].split() for r in rows if r["kind"] == "allow"}
    for k, argv in allow.items():
        if not argv or argv[0] in NEVER or any(not SAFE_ARG.match(a) for a in argv):
            raise ValueError("allow,%s: derpy %s is not a command a menu may run" % (k, " ".join(argv)))
    places = {r["key"]: r["value"].split("|") for r in rows if r["kind"] == "place"}
    stages, seen_stages = [], set()
    for r in rows:
        if r["kind"] != "stage":
            continue
        if r["key"] in seen_stages:
            raise ValueError("duplicate stage row %r" % r["key"])
        seen_stages.add(r["key"])
        if not r["label"].strip():
            raise ValueError("stage,%s needs a plain-English label" % r["key"])
        stages.append({"id": r["key"], "label": r["label"], "match": r["value"], "note": r["note"]})
    caches = {}
    for r in rows:
        if r["kind"] != "cache":
            continue
        if r["key"] in caches:
            raise ValueError("duplicate cache row %r" % r["key"])
        if r["key"] not in allow:
            raise ValueError("cache,%s: no matching allow row" % r["key"])
        spec = r["value"]
        if spec.split("/")[0] not in places or ".." in spec or "/" not in spec:
            raise ValueError("cache,%s: place path %r is not allowed" % (r["key"], spec))
        caches[r["key"]] = {"label": r["label"] or spec, "path": spec}

    def check_action(a, where):
        kind, _, arg = a.partition(":")
        if kind not in ACTIONS:
            raise ValueError("%s: unknown action %r" % (where, a))
        bad = {"go": not arg.startswith("/"), "api": arg not in API_ACTIONS, "os": arg not in OS_ACTIONS,
               "url": not arg.startswith("https://"), "derpy": arg not in allow, "sep": arg != "",
               "open": arg.split("/")[0] not in places or ".." in arg,
               "view": arg.split("/")[0] not in places or ".." in arg or "/" not in arg}[kind]
        if bad:
            raise ValueError("%s: action %r is not allowed" % (where, a))
        return a

    def items(kind):
        out, seen = [], set()
        for r in rows:
            if r["kind"] != kind:
                continue
            if r["key"] in seen:
                raise ValueError("duplicate %s row %r" % (kind, r["key"]))
            seen.add(r["key"])
            out.append({"id": r["key"], "label": r["label"], "action": check_action(r["value"], r["key"])})
        return out

    menus = []
    for it in items("menu"):
        top, _, item = it["id"].partition("/")
        if not item:
            raise ValueError("menu key must be Top/Item: %r" % it["id"])
        it["accel"] = ""
        m = next((m for m in menus if m["title"] == top), None)
        if not m:
            m = {"title": top, "items": []}
            menus.append(m)
        m["items"].append(it)
    menus.sort(key=lambda m: m["title"] == "Help")   # Help sits last, as on every desktop
    accel = {r["key"]: r["value"] for r in rows if r["kind"] == "accel"}
    by_id = {i["id"]: i for m in menus for i in m["items"]}
    stray = set(accel) - set(by_id)
    if stray:
        raise ValueError("accel rows with no menu row: %s" % sorted(stray))
    for k, v in accel.items():
        by_id[k]["accel"] = v
    tray = items("tray")

    if get("link", "home") not in ("window", "same"):
        raise ValueError("link,home must be window or same")
    if get("link", "other") not in ("browser", "deny"):
        raise ValueError("link,other must be browser or deny")
    if any(c in get("save", "folder") for c in ":\\") or ".." in get("save", "folder"):
        raise ValueError("save,folder is a folder name under your user folder")
    close = get("window", "close", default="quit")
    if close not in ("quit", "hide"):
        raise ValueError("window,close must be quit or hide")
    if close == "hide" and not any(i["action"] == "os:quit" for i in tray):
        raise ValueError("a face that hides on close needs a tray Quit row")

    w, h = size(get("window", "main"))
    mw, mh = size(get("window", "min"))
    files = [{"ext": [r["key"]], "name": r["label"], "mimeType": r["value"], "role": "Viewer"}
             for r in rows if r["kind"] == "file"]
    conf = {
        "$schema": "https://schema.tauri.app/config/2",
        "productName": get("app", "name", "label"),
        "mainBinaryName": get("app", "binary"),
        "version": get("app", "version"),
        "identifier": get("app", "identifier"),
        "build": {"frontendDist": "../dist"},
        # No windows here: the Rust side makes them, so the first one can move to Home when Home answers.
        "app": {"windows": [], "withGlobalTauri": False, "security": {"csp": None, "capabilities": []}},
        "bundle": {"active": True, "targets": "all", "icon": ["icons/icon.png", "icons/icon.ico"],
                   "fileAssociations": files,
                   "shortDescription": get("app", "description", default="Universal Data Curation System"),
                   "licenseFile": "licence.txt",   # plain text: the installer shows it as is
                   # The normal installers ride along, unchanged, so one download is enough: no Python or
                   # other third-party binary is redistributed; first run fetches them as the installer does.
                   "resources": {"../../../installer/install.sh": "setup/install.sh",
                                 "../../../installer/install.ps1": "setup/install.ps1"}},
    }
    shell = {"face": face, "title": get("window", "main", "label"), "size": [w, h], "min": [mw, mh],
             "close": close, "home_command": get("home", "command").split(), "bring_in": get("home", "bring_in").split(),
             "wait_seconds": int(get("home", "wait_seconds")),
             "find": {"unix": get("home", "find_unix"), "windows": get("home", "find_windows")},
             "setup": {"unix": get("setup", "unix").split(), "windows": get("setup", "windows").split(),
                       "wait_seconds": int(get("setup", "wait_seconds"))},
             "stages": stages,
             "links": {"home": get("link", "home"), "other": get("link", "other")},
             "save_folder": get("save", "folder"), "places": places, "allow": allow, "caches": caches,
             "menus": menus, "tray": tray, "tooltip": get("tooltip", "text", default=""),
             "tooltip_seconds": int(get("tooltip", "seconds", default="30")),
             "file_exts": [f["ext"][0] for f in files]}
    return conf, shell


def outputs():
    out, confs = {}, {}
    for face in faces():
        conf, shell = build(merged(face), face)
        confs[face] = conf
        out[HERE / "faces" / (face + ".json")] = shell
    base = confs[DEFAULT_FACE]
    out[HERE / "src-tauri" / "tauri.conf.json"] = base
    for face, conf in confs.items():
        if face != DEFAULT_FACE:   # a merge patch over the default: only what differs
            diff = {k: conf[k] for k in ("productName", "mainBinaryName", "identifier") if conf[k] != base[k]}
            bundle_diff = {"fileAssociations": conf["bundle"]["fileAssociations"]}
            if conf["bundle"]["shortDescription"] != base["bundle"]["shortDescription"]:
                bundle_diff["shortDescription"] = conf["bundle"]["shortDescription"]
            diff["bundle"] = bundle_diff
            out[HERE / "src-tauri" / "faces" / (face + ".conf.json")] = diff
    out[HERE / "src-tauri" / "licence.txt"] = plain(LICENCE.read_text("utf-8"))
    return out


LICENCE = HERE.parent.parent / "LICENSE.md"


def plain(md):
    """The licence as plain text, since the installer's licence page shows Markdown marks raw."""
    lines = []
    for line in md.splitlines():
        h = re.match(r"#+\s+(.*)", line)
        if h:
            line = h.group(1).upper()
        line = re.sub(r"^>\s*", "", line)
        line = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", lambda m: m.group(1) or m.group(2), line)
        line = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: m.group(1) if m.group(2).startswith("docs/") or m.group(2) == m.group(1)
                      else "%s (%s)" % (m.group(1), m.group(2)), line)
        line = re.sub(r"\*\*([^*]+)\*\*|\*([^*]+)\*|__([^_]+)__|`([^`]+)`",
                      lambda m: next(g for g in m.groups() if g is not None), line)
        lines.append(re.sub(r"^- ", "  * ", line))
    # ASCII only: the Windows installer's licence page reads the file in the system code page.
    text = "\n".join(lines).rstrip().replace("\u00a9", "(c)") + "\n"
    return text.encode("ascii", "replace").decode("ascii")


def main(argv):
    stale = []
    for p, obj in outputs().items():
        text = obj if isinstance(obj, str) else json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
        if "--check" in argv:
            if not p.exists() or p.read_text("utf-8") != text:
                stale.append(str(p.relative_to(HERE)))
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, "utf-8")
    if stale:
        print("out of date with the rows: %s (run python modules/desktop/gen.py)" % ", ".join(stale))
        return 1
    for face in faces():
        _, s = build(merged(face), face)
        print("%s: %d menus, %d menu items, %d tray items, %d allowed commands, %d file types" % (
            face, len(s["menus"]), sum(len(m["items"]) for m in s["menus"]), len(s["tray"]), len(s["allow"]),
            len(s["file_exts"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
