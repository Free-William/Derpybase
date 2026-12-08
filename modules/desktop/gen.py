#!/usr/bin/env python3
"""Rows -> desktop shell config. shell.csv is the whole shell: name, window, menus, shortcuts,
file types and how Derpy Home starts. This writes src-tauri/tauri.conf.json and src-tauri/shell.json,
the only two files the Rust side reads. Stdlib only. Run: python modules/desktop/gen.py [--check]"""
import csv, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACTIONS = ("go:", "api:", "os:", "url:")
OS_ACTIONS = {"quit", "reload", "fullscreen"}
API_ACTIONS = {"/api/reveal"}   # the only Home POSTs a menu may make (body {})


def load(path=HERE / "shell.csv"):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def size(v):
    w, h = v.lower().split("x")
    return int(w), int(h)


def build(rows):
    one = {(r["kind"], r["key"]): r for r in rows}
    def get(kind, key, col="value"):
        if (kind, key) not in one:
            raise ValueError("shell.csv needs a %s,%s row" % (kind, key))
        return one[(kind, key)][col]

    accel = {r["key"]: r["value"] for r in rows if r["kind"] == "accel"}
    menus, ids = [], set()
    for r in rows:
        if r["kind"] != "menu":
            continue
        top, _, item = r["key"].partition("/")
        if not item:
            raise ValueError("menu key must be Top/Item: %r" % r["key"])
        a = r["value"]
        if not a.startswith(ACTIONS):
            raise ValueError("unknown action %r (use go:/path, api:/api/..., os:quit|reload|fullscreen, url:https://...)" % a)
        kind, _, arg = a.partition(":")
        if kind == "go" and not arg.startswith("/"):
            raise ValueError("go: must be a path on Home, starting with /: %r" % a)
        if kind == "os" and arg not in OS_ACTIONS:
            raise ValueError("os: action must be one of %s" % sorted(OS_ACTIONS))
        if kind == "api" and arg not in API_ACTIONS:
            raise ValueError("api: action must be one of %s" % sorted(API_ACTIONS))
        if kind == "url" and not arg.startswith("https://"):
            raise ValueError("url: must be https: %r" % a)
        if r["key"] in ids:
            raise ValueError("duplicate menu row %r" % r["key"])
        ids.add(r["key"])
        m = next((m for m in menus if m["title"] == top), None)
        if not m:
            m = {"title": top, "items": []}
            menus.append(m)
        m["items"].append({"id": r["key"], "label": r["label"] or item, "action": a, "accel": accel.get(r["key"], "")})
    stray = set(accel) - ids
    if stray:
        raise ValueError("accel rows with no menu row: %s" % sorted(stray))

    if get("link", "home") not in ("window", "same"):
        raise ValueError("link,home must be window or same")
    if get("link", "other") not in ("browser", "deny"):
        raise ValueError("link,other must be browser or deny")
    if any(c in get("save", "folder") for c in ":\\") or ".." in get("save", "folder"):
        raise ValueError("save,folder is a folder name under your user folder")
    w, h = size(get("window", "main"))
    mw, mh = size(get("window", "min"))
    files = [{"ext": [r["key"]], "name": r["label"], "mimeType": r["value"], "role": "Viewer"}
             for r in rows if r["kind"] == "file"]
    conf = {
        "$schema": "https://schema.tauri.app/config/2",
        "productName": get("app", "name", "label"),
        "version": get("app", "version"),
        "identifier": get("app", "identifier"),
        "build": {"frontendDist": "../dist"},
        # No windows here: the Rust side makes the one window after Home answers, so it opens on Home.
        "app": {"windows": [], "withGlobalTauri": False,
                "security": {"csp": None, "capabilities": []}},
        "bundle": {"active": True, "targets": "all", "icon": ["icons/icon.png", "icons/icon.ico"],
                   "fileAssociations": files,
                   # The normal installers ride along, unchanged, so one download is enough: no Python or
                   # other third-party binary is redistributed; first run fetches them as the installer does.
                   "resources": {"../../../installer/install.sh": "setup/install.sh",
                                 "../../../installer/install.ps1": "setup/install.ps1"},
                   "shortDescription": "Universal Data Curation System",
                   "licenseFile": "../../../LICENSE.md"},
    }
    shell = {"title": get("window", "main", "label"), "size": [w, h], "min": [mw, mh],
             "home_command": get("home", "command").split(), "bring_in": get("home", "bring_in").split(), "wait_seconds": int(get("home", "wait_seconds")),
             "find": {"unix": get("home", "find_unix"), "windows": get("home", "find_windows")},
             "setup": {"unix": get("setup", "unix").split(), "windows": get("setup", "windows").split(),
                       "wait_seconds": int(get("setup", "wait_seconds"))},
             "links": {"home": get("link", "home"), "other": get("link", "other")},
             "save_folder": get("save", "folder"),
             "menus": menus, "file_exts": [f["ext"][0] for f in files]}
    return conf, shell


def main(argv):
    conf, shell = build(load())
    out = {HERE / "src-tauri" / "tauri.conf.json": conf, HERE / "src-tauri" / "shell.json": shell}
    stale = []
    for p, obj in out.items():
        text = json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
        if "--check" in argv:
            if not p.exists() or p.read_text("utf-8") != text:
                stale.append(p.name)
        else:
            p.write_text(text, "utf-8")
    if stale:
        print("out of date with shell.csv: %s (run python modules/desktop/gen.py)" % ", ".join(stale))
        return 1
    print("shell: %d menus, %d items, %d file types" % (len(shell["menus"]), sum(len(m["items"]) for m in shell["menus"]), len(shell["file_exts"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
