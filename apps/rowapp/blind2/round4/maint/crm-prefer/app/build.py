"""Build Derpy CRM: run pack/ through the DERPYBase row engine and its gate, then write one offline page.
Run: python3 build.py  -> out/app.html (and out/computed.json for the Python-vs-browser parity test)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))
import rowapp  # noqa: E402


def main():
    pack = os.path.join(HERE, "pack")
    conn, data = rowapp.build(pack)
    ents, inc, out = rowapp.state(conn)
    ctx = {"today": data["today"], "ents": ents, "incoming": inc, "outgoing": out, "app": data["app"]}
    rowapp.apply_computed(ents, ctx, data["computed"])
    names = {c["name"] for c in data["computed"]}
    parity = {i: {k: v for k, v in e.items() if k in names} for i, e in ents.items() if any(k in names for k in e)}
    read = lambda *p: open(os.path.join(HERE, *p), encoding="utf-8").read()
    imp = os.path.join(pack, "imports")
    data["imports"] = {f: open(os.path.join(imp, f), encoding="utf-8").read() for f in sorted(os.listdir(imp))} if os.path.isdir(imp) else {}
    blob = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    page = read("app", "page.html")
    for k, v in (("/*EXPR*/", read("engine", "expr.js")), ("/*ROWCORE*/", read("engine", "rowcore.js")),
                 ("/*APP*/", read("app", "app.js")), ("/*DATA*/null", blob)):
        page = page.replace(k, v.replace("</script", "<\\/script"), 1)
    page = page.replace("<title>Derpy CRM</title>", "<title>%s</title>" % data["app"]["title"])
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with open(os.path.join(HERE, "out", "app.html"), "w", encoding="utf-8") as f:
        f.write(page)
    with open(os.path.join(HERE, "out", "computed.json"), "w") as f:
        json.dump(parity, f)
    print("out/app.html: %d store rows, %d holds, %d batches, %d KB" % (
        len(data["store"]), len(data["holds"]), len(data["batches"]), len(page) // 1024))


if __name__ == "__main__":
    main()
