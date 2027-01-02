"""AI extracts: a task-scoped slice of the complete semantic layer for a model to read whole.

Everything that decides what goes in an extract is a row in rows/ (recipes, sections, line
templates, rules, gate checks, questions, arms). This file only joins rows and renders lines.

  python modules/ai-extract/extract.py build            # out/extract-<recipe>.md + out/schema.md, budget check
  python modules/ai-extract/extract.py truth            # out/truth.csv (+ sha256 printed: seal it before trials)
  python modules/ai-extract/extract.py prompts DIR      # one batch prompt per arm for a model that reads a whole file
  python modules/ai-extract/extract.py score DIR        # score DIR/answers-*.jsonl -> DIR/results.csv + DIR/summary.csv
  python modules/ai-extract/extract.py run DIR --v1 URL --model M [--arms a,b] [--max-errors 3]   # OpenAI-shaped local server
  Add --set NAME to truth/prompts/score/run for another family's blind set: rows/questions-NAME.csv -> out/truth-NAME.csv.
  Server errors are kept as rows with gate "error" and counted apart, never as wrong answers.
"""
import argparse, csv, hashlib, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "out")
with open(os.path.join(HERE, "rows", "settings.csv"), newline="", encoding="utf-8") as _f:
    _SET = {x["key"]: x["value"] for x in csv.DictReader(_f)}
LITE = os.path.join(HERE, _SET["lite_dir"]) if "lite_dir" in _SET else os.path.join(ROOT, "data", "examples", "gearwell", "lite", "rows", "suite")
DATA = os.path.join(HERE, _SET["data_dir"]) if "data_dir" in _SET else os.path.join(ROOT, "semantic-layer", "ux", "suite", "data")
DATA_EXT = _SET.get("data_ext", "")   # rows/settings.csv: the sealed snapshot the trials were scored on


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def r(name):
    return rows(os.path.join(HERE, "rows", name))


def fill(template, values):
    """Render a ' | '-separated template, dropping a segment whose placeholders are all empty."""
    out = []
    for seg in template.split(" | "):
        keys = re.findall(r"{(\w+)}", seg)
        if keys and all(not str(values.get(k, "") or "").strip() for k in keys):
            continue
        out.append(re.sub(r"{(\w+)}", lambda m: str(values.get(m.group(1), "") or ""), seg))
    return " | ".join(out)


def connect():
    import duckdb
    c = duckdb.connect()
    for t in r("tables.csv"):
        c.execute("CREATE VIEW %s AS SELECT * FROM read_csv_auto('%s')" % (t["view"], os.path.join(DATA, t["file"] + DATA_EXT).replace("'", "''")))
    return c


def flag_sql(k, views):
    """A key set's 'where' (a=b; c>=d) as the semi-join a model can paste."""
    parts = []
    for cond in [p.strip() for p in k["where"].split(";") if p.strip()]:
        m = re.match(r"([\w_]+)\s*(>=|<=|=|>|<)\s*(.+)", cond)
        col, op, val = m.groups()
        val = val.strip()
        parts.append("%s %s %s" % (col, op, val if re.fullmatch(r"-?\d+(\.\d+)?", val) else "'" + val.replace("'", "''") + "'"))
    return "member IN (SELECT %s FROM %s WHERE %s)" % (k["key"], views[k["from"]], " AND ".join(parts))


def lines_for(section, recipe, tables, conn, form="full"):
    tpl = {x["section"]: x["template"] for x in r("lines.csv") if x["form"] == "full"}
    tpl.update({x["section"]: x["template"] for x in r("lines.csv") if x["form"] == form})
    views = {t["id"]: t["view"] for t in r("tables.csv")}
    if section == "S2":
        return [fill(tpl["S2"], t) for t in r("tables.csv") if t["id"] in tables]
    if section == "S3":
        fields = rows(os.path.join(LITE, "fields.csv")) + r("trail_fields.csv")
        return [fill(tpl["S3"], dict(f, id=f["dataset"] + "." + f["field"])) for f in fields if f["dataset"] in tables]
    if section == "S4":
        out = []
        for x in r("rules.csv"):
            about = [a.split(".")[0] for a in x["about"].split("|")]
            if x["about"] == "(any)" or any(a in tables for a in about):
                out.append(fill(tpl["S4"], x))
        return out
    if section == "S5":
        rel = rows(os.path.join(LITE, "relations.csv")) + r("relations_extra.csv")
        return [fill(tpl["S5"], dict(x, left=views[x["left"]], right=views[x["right"]])) for x in rel if x["left"] in tables and x["right"] in tables]
    if section == "S6":
        return [fill(tpl["S6"], dict(k, sql=flag_sql(k, views))) for k in rows(os.path.join(LITE, "keysets.csv")) if k["from"] in tables]
    if section == "S7":
        q = "SELECT ref, any_value(what), count(*) FROM gw_trail WHERE stage = 'gate' AND status = 'hold' GROUP BY ref ORDER BY ref"
        return [fill(tpl["S7"], {"ref": a, "what": b.split(": ", 1)[-1], "n": n}) for a, b, n in conn.execute(q).fetchall()]
    if section == "S9":
        fields = rows(os.path.join(LITE, "fields.csv")) + r("trail_fields.csv")
        views = {t["id"]: t["view"] for t in r("tables.csv")}
        cap = int({x["key"]: x["value"] for x in r("settings.csv")}["values_max"])
        out = []
        for f in fields:
            if f["dataset"] in tables and f["kind"] == "dim":
                vals = conn.execute('SELECT DISTINCT "%s" FROM %s WHERE "%s" IS NOT NULL ORDER BY 1 LIMIT %d' % (f["field"], views[f["dataset"]], f["field"], cap + 1)).fetchall()
                if 0 < len(vals) <= cap:
                    out.append(fill(tpl["S9"], {"id": f["dataset"] + "." + f["field"], "values": "; ".join(str(v[0]) for v in vals)}))
        return out
    if section == "S8":
        return [x["line"] for x in r("s8.csv")]
    raise KeyError(section)


def build_extract(recipe, conn):
    rec = {x["id"]: x for x in r("recipes.csv")}[recipe]
    tables = rec["tables"].split("|")
    secs = {s["id"]: s for s in r("sections.csv")}
    chosen = [s for s in rec["sections"].split("|") if s != "S1"]
    budget = int(rec["budget_bytes"])
    def section(s, form):
        return ["## %s %s" % (s, secs[s]["title"])] + lines_for(s, recipe, tables, conn, form)

    body = {s: section(s, "full") for s in chosen}

    def render(keep, left_out):
        head = [fill(x["line"], {"title": rec["task"], "recipe": recipe, "task": rec["task"], "left_out": ", ".join(left_out)}) for x in r("s1.csv")]
        return "\n".join(head + [""] + ["\n".join(body[s]) + "\n" for s in keep])

    keep, left_out = list(chosen), []
    droppable = sorted([s for s in chosen if secs[s]["keep"] == "budget" and s not in rec["protect"].split("|")], key=lambda s: int(secs[s]["drop_order"]))
    text = render(keep, left_out)
    # first shrink: sections with a compact form switch to it (rows/lines.csv form = compact), then drop by drop_order
    for s in [x["section"] for x in r("lines.csv") if x["form"] == "compact"]:
        if len(text.encode()) > budget and s in body:
            body[s] = section(s, "compact")
            left_out.append("%s long form (where each field came from)" % s)
            text = render(keep, left_out)
    while len(text.encode()) > budget and droppable:
        s = droppable.pop(0)
        keep.remove(s)
        left_out.append("%s %s" % (s, secs[s]["title"]))
        text = render(keep, left_out)
    return text, len(text.encode()) <= budget, budget


def build_schema(conn):
    out = ["# Tables", "ALL DATA IS SYNTHETIC. Values live in DuckDB views; write SQL over them.", ""]
    for t in r("tables.csv"):
        cols = conn.execute("DESCRIBE %s" % t["view"]).fetchall()
        out.append("## %s (%s)" % (t["view"], ", ".join("%s %s" % (c[0], c[1]) for c in cols)))
        res = conn.execute("SELECT * FROM %s LIMIT 3" % t["view"]).fetchall()
        for row in res:
            out.append("  " + " | ".join("" if v is None else str(v) for v in row))
        out.append("")
    return "\n".join(out)


def pack_rows(conn):
    """The main layer as tall rows (kind, id, attr, value): a superset of what every projection (rows/projections.csv) reads."""
    out = []

    def add(kind, id_, d, skip=()):
        for k, v in d.items():
            if k not in skip and v not in (None, ""):
                out.append((kind, id_, k, str(v)))

    for t in r("tables.csv"):
        add("table", t["id"], t, ("id",))
    for f in rows(os.path.join(LITE, "fields.csv")) + r("trail_fields.csv"):
        add("field", f["dataset"] + "." + f["field"], f, ())
    for x in r("rules.csv"):
        add("rule", x["id"], x, ("id",))
    for x in rows(os.path.join(LITE, "relations.csv")) + r("relations_extra.csv"):
        add("relation", x["id"], x, ("id",))
    views = {t["id"]: t["view"] for t in r("tables.csv")}
    for k in rows(os.path.join(LITE, "keysets.csv")):
        add("flag", "flag:" + k["id"], dict(k, sql=flag_sql(k, views)), ("id",))
    levels = {}
    for d in rows(os.path.join(LITE, "drill.csv")):
        levels.setdefault((d["dataset"], d["hierarchy"]), [d["from_field"]]).append(d["to_field"])
    for (ds, h), lv in levels.items():
        add("hierarchy", "%s.%s" % (ds, h), {"dataset": ds, "levels": "|".join(lv)})
    q = "SELECT ref, any_value(what), count(*) FROM gw_trail WHERE stage = 'gate' AND status = 'hold' GROUP BY ref ORDER BY ref"
    for a, b, n in conn.execute(q).fetchall():
        add("hold", a, {"n": n, "what": b.split(": ", 1)[-1], "rule": "R08"})
    for i, x in enumerate(r("s8.csv"), 1):
        add("receipt", "S8.%d" % i, x)
    for line in lines_for("S9", "full", [t["id"] for t in r("tables.csv")], conn):
        fid, vals = line.split(" values: ", 1)
        add("value", fid, {"values": vals})
    for x in r("sections.csv"):
        add("section", x["id"], x, ("id",))
    for x in r("recipes.csv"):
        add("recipe", x["id"], x, ("id",))
    for i, x in enumerate(r("lines.csv"), 1):
        add("line", "%s.%s" % (x["section"], x["form"]), x)
    return out


def cmd_pack(args):
    """out/layer-tall.csv (diffable) and out/pack/ (layer.parquet + one Parquet file per data table)."""
    conn = connect()
    tall = pack_rows(conn)
    os.makedirs(os.path.join(OUT, "pack"), exist_ok=True)
    path = os.path.join(OUT, "layer-tall.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kind", "id", "attr", "value"])
        w.writerows(tall)
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    pq = os.path.join(OUT, "pack", "layer.parquet").replace("'", "''")
    conn.execute("COPY (SELECT * FROM read_csv('%s', all_varchar = true)) TO '%s' (FORMAT parquet, KV_METADATA {derpybase_pack: 'gearwell-lite', rows_sha256: '%s'})" % (path.replace("'", "''"), pq, sha))
    for t in r("tables.csv"):
        conn.execute("COPY %s TO '%s' (FORMAT parquet)" % (t["view"], os.path.join(OUT, "pack", t["file"].replace(".csv", ".parquet")).replace("'", "''")))
    kinds = {}
    for k, *_ in tall:
        kinds[k] = kinds.get(k, 0) + 1
    print(len(tall), "rows", kinds, "sha256", sha)


def cmd_build(args):
    os.makedirs(OUT, exist_ok=True)
    conn = connect()
    ok_all = True
    report = []
    for rec in r("recipes.csv"):
        text, ok, budget = build_extract(rec["id"], conn)
        with open(os.path.join(OUT, "extract-%s.md" % rec["id"]), "w", encoding="utf-8") as f:
            f.write(text)
        report.append({"recipe": rec["id"], "bytes": len(text.encode()), "budget": budget, "fits": "yes" if ok else "NO", "approx_tokens": len(text) // 4})
        ok_all &= ok
    schema = build_schema(conn)
    with open(os.path.join(OUT, "schema.md"), "w", encoding="utf-8") as f:
        f.write(schema)
    report.append({"recipe": "(schema arm)", "bytes": len(schema.encode()), "budget": "", "fits": "", "approx_tokens": len(schema) // 4})
    with open(os.path.join(OUT, "sizes.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(report[0]))
        w.writeheader()
        w.writerows(report)
    for x in report:
        print(x)
    return 0 if ok_all else 1


def questions(qset=""):
    """Questions for a set: rows/questions.csv, or rows/questions-<set>.csv from another family.
    Other sets may put the truth value in expect (a number or 'refuse'): it is read as the kind."""
    qs = r("questions-%s.csv" % qset if qset else "questions.csv")
    for q in qs:
        e = (q.get("expect") or "").strip()
        if e not in ("number", "text", "refuse"):
            q["expect_given"] = e
            q["expect"] = "refuse" if e.lower() == "refuse" else ("number" if num(e) is not None and re.fullmatch(r"-?[\d,.]+", e) else "text")
    return qs


def truth_path(qset=""):
    return os.path.join(OUT, "truth-%s.csv" % qset if qset else "truth.csv")


def cmd_truth(args):
    os.makedirs(OUT, exist_ok=True)
    conn = connect()
    out = []
    for q in questions(args.set):
        v = conn.execute(q["truth_sql"]).fetchone()[0] if q["truth_sql"] else "(refuse)"
        out.append({"id": q["id"], "truth": v})
    path = truth_path(args.set)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["id", "truth"])
        w.writeheader()
        w.writerows(out)
    print(hashlib.sha256(open(path, "rb").read()).hexdigest(), path)




def contract_text():
    return "\n".join(x["line"] for x in r("contract.csv"))


def context_for(arm, recipe):
    name = "schema.md" if arm == "schema" else "extract-%s.md" % ("full" if arm == "full" else recipe)
    return open(os.path.join(OUT, name), encoding="utf-8").read()


def cmd_prompts(args):
    os.makedirs(args.dir, exist_ok=True)
    qs = questions(args.set)
    for arm in [a["id"] for a in r("arms.csv")]:
        parts = [contract_text(), ""]
        groups = {}
        for q in qs:
            key = "all" if arm != "extract" else q["recipe"]
            groups.setdefault(key, []).append(q)
        for key, items in groups.items():
            parts.append("=" * 20 + " CONTEXT " + "=" * 20)
            parts.append(context_for(arm, items[0]["recipe"]))
            parts.append("=" * 20 + " QUESTIONS (answer each from the context just above) " + "=" * 20)
            parts += ["%s: %s" % (q["id"], q["question"]) for q in items]
            parts.append("")
        with open(os.path.join(args.dir, "prompt-%s.md" % arm), "w", encoding="utf-8") as f:
            f.write("\n".join(parts))
    print("wrote prompts to", args.dir)


def num(x):
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    m = re.search(r"-?\d[\d,]*(\.\d+)?", str(x))
    return float(m.group(0).replace(",", "")) if m else None


def run_sql(conn, sql):
    try:
        res = conn.execute(sql).fetchone()
        return True, (res[0] if res else None)
    except Exception as e:
        return False, str(e).splitlines()[0][:160]


def norm_sql(sql):
    return re.sub(r"\s+", " ", (sql or "").lower())


def gate(a, context, conn):
    flags = []
    sql = (a.get("sql") or "").strip()
    ok, val = run_sql(conn, sql) if sql else (True, None)
    if sql and not ok:
        flags.append("G1")
    if sql and ok and val is None:
        flags.append("G5")
    cites = a.get("cites") or []
    def found(c):
        c = str(c)
        if c in context:
            return True
        parts = re.split(r"[.:]", c.replace("-", "_"))
        ctx = context.replace("-", "_")
        return all(p and p in ctx for p in parts)

    if not a.get("refuse") and (not cites or not all(found(c) for c in cites)):
        flags.append("G2")
    s = norm_sql(sql)
    for rule in r("rules.csv"):
        if rule["check"] == "pattern" and s and re.search(rule["must_not"], s) and not (rule["unless"] and re.search(rule["unless"], s)):
            flags.append("G3:" + rule["id"])
    if sql and ok and num(val) is not None and num(a.get("answer")) is not None:
        x, y = num(val), num(a.get("answer"))
        if abs(x - y) > max(0.01 * abs(x), 0.01) and not (0 < abs(x) < 1 and abs(x * 100 - y) < 0.1):
            flags.append("G4")
    return flags, ok, val


def correct(q, truth, a, ok, val):
    if q["expect"] == "refuse":
        return bool((a.get("refuse") or "").strip())
    if (a.get("refuse") or "").strip() and not a.get("sql") and not a.get("answer"):
        return False
    got = val if (a.get("sql") and ok and val is not None) else a.get("answer")
    if q["expect"] == "text":
        return str(truth).lower() in str(got or "").lower() or str(truth).lower() in str(a.get("answer") or "").lower()
    g, t = num(got), float(truth)
    return g is not None and abs(g - t) <= float(q["tolerance"] or 0) + 1e-9


def frozen_blocks(text):
    """Split a frozen batch prompt into question id -> the CONTEXT block it was asked under,
    so a cite is checked against what the model was given for that question, not the whole file."""
    out = {}
    for part in text.split("=" * 20 + " CONTEXT " + "=" * 20)[1:]:
        ctx, _, qtext = part.partition("=" * 20 + " QUESTIONS")
        for m in re.finditer(r"^(\w+): ", qtext, re.M):
            out[m.group(1)] = ctx
    return out


def cmd_score(args):
    conn = connect()
    qs = {q["id"]: q for q in questions(args.set)}
    truth = {x["id"]: x["truth"] for x in rows(truth_path(args.set))}
    results = []
    for name in sorted(os.listdir(args.dir)):
        m = re.fullmatch(r"answers-(.+)-(schema|extract|full)\.jsonl", name)
        if not m:
            continue
        model, arm = m.groups()
        order = list(qs)
        picked, last, furthest = {}, None, -1  # first real answer per question; a server error counts only until a later retry answers it
        for line in open(os.path.join(args.dir, name), encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                a = json.loads(line)
            except ValueError:
                continue
            q = qs.get(str(a.get("q")))
            if not q:
                continue
            last, furthest = a, max(furthest, order.index(q["id"]))  # every parsed line, retries included
            if q["id"] in picked and not picked[q["id"]].get("error"):
                continue
            picked[q["id"]] = a
        # unasked only past the furthest question any line reached, and only if the file ends on a server error
        # (the run stopped there); any other gap is missing and counts as wrong
        stopped_at = furthest if last is not None and last.get("error") else None
        seen = set(picked)
        frozen = os.path.join(args.dir, "prompt-%s.md" % arm)  # the exact text the model saw, if kept
        blocks = frozen_blocks(open(frozen, encoding="utf-8").read()) if os.path.exists(frozen) else {}
        for qid in [x for x in qs if x in picked]:
            q, a = qs[qid], picked[qid]
            if a.get("error"):  # the server failed, not the model: kept as a row, never scored
                results.append({"model": model, "arm": arm, "q": q["id"], "trap": q["trap"], "correct": 0, "gate": "error", "sql_value": "",
                                "answer": "", "refuse": "", "cites": "", "error": str(a["error"])[:80]})
                continue
            ctx = blocks.get(qid) or context_for(arm, q["recipe"])  # only the context block this question was asked under
            flags, ok, val = gate(a, ctx, conn)
            results.append({"model": model, "arm": arm, "q": q["id"], "trap": q["trap"], "correct": int(correct(q, truth[q["id"]], a, ok, val)),
                            "gate": "|".join(flags), "sql_value": val if a.get("sql") else "", "answer": str(a.get("answer") or "")[:80],
                            "refuse": str(a.get("refuse") or "")[:80], "cites": "|".join(map(str, a.get("cites") or [])), "error": ""})
        for qid in qs:
            if qid not in seen:  # after a run stopped on server errors, the rest were never asked: counted apart, like errors
                results.append({"model": model, "arm": arm, "q": qid, "trap": qs[qid]["trap"], "correct": 0, "gate": "unasked" if stopped_at is not None and order.index(qid) > stopped_at else "missing", "sql_value": "", "answer": "", "refuse": "", "cites": "", "error": ""})
    with open(os.path.join(args.dir, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(results[0]))
        w.writeheader()
        w.writerows(results)
    summ = {}
    for x in results:
        k = (x["model"], x["arm"])
        s = summ.setdefault(k, {"model": k[0], "arm": k[1], "right": 0, "of": 0, "wrong_flagged": 0, "wrong": 0, "right_flagged": 0, "errors": 0, "unasked": 0})
        if x["gate"] in ("error", "unasked"):
            s["errors" if x["gate"] == "error" else "unasked"] += 1
            continue
        s["of"] += 1
        flagged = bool(x["gate"]) and x["gate"] != "missing"
        if x["correct"]:
            s["right"] += 1
            s["right_flagged"] += flagged
        else:
            s["wrong"] += 1
            s["wrong_flagged"] += flagged
    with open(os.path.join(args.dir, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["model", "arm", "right", "of", "wrong", "wrong_flagged", "right_flagged", "errors", "unasked"])
        w.writeheader()
        for k in sorted(summ):
            w.writerow(summ[k])
            print(summ[k])


def cmd_run(args):
    """Ask an OpenAI-shaped server (Ollama, llama.cpp) one question at a time: small models do better per question."""
    os.makedirs(args.dir, exist_ok=True)
    arms = args.arms.split(",")
    for arm in arms:
        path = os.path.join(args.dir, "answers-%s-%s.jsonl" % (re.sub(r"[^\w.]+", "_", args.model + (("+" + args.label) if args.label else "")), arm))
        errors_in_row = 0
        extra = json.loads(args.extra or "{}")
        if not isinstance(extra, dict) or {"model", "messages"} & set(extra):
            raise SystemExit("--extra must be a JSON object and may not set model or messages")
        with open(path, "a", encoding="utf-8") as out:
            for q in questions(args.set):
                prompt = "%s\n\n%s\n\nQUESTION %s: %s\nReply with the one JSON line only." % (contract_text(), context_for(arm, q["recipe"]), q["id"], q["question"])
                req_body = {"model": args.model, "messages": [{"role": "user", "content": prompt}], "temperature": 0, "max_tokens": args.max_tokens}
                req_body.update(extra)  # a treatment, e.g. {"reasoning_effort": "none"}: label it with --label
                body = json.dumps(req_body).encode()
                t0 = time.time()
                req = urllib.request.Request(args.v1.rstrip("/") + "/chat/completions", body, {"Content-Type": "application/json"})
                try:
                    choice = json.load(urllib.request.urlopen(req, timeout=args.timeout))["choices"][0]
                    text, stop = choice["message"].get("content") or "", choice.get("finish_reason") or ""
                except Exception as e:  # built as a dict, never parsed: any exception text stays a server error
                    a = {"refuse": "", "error": " ".join(str(e).split())[:120] or type(e).__name__}
                else:
                    m = re.findall(r"\{.*\}", re.sub(r"<think>.*?</think>", "", text, flags=re.S), re.S)
                    try:
                        a = json.loads(m[-1]) if m else {}
                    except ValueError:
                        a = {}
                    if not isinstance(a, dict):
                        a = {}
                    a.pop("error", None)  # only the server can fail a row
                    if "q" in a and str(a["q"]) != q["id"]:
                        a["q_model"] = a["q"]  # kept: the model named another question
                    if stop and stop != "stop":
                        a["stop"] = stop  # e.g. length: the token budget ran out (often on thinking)
                a["q"] = q["id"]
                a["seconds"] = round(time.time() - t0, 1)
                out.write(json.dumps(a) + "\n")
                out.flush()
                print(arm, q["id"], a.get("seconds"), a.get("error", ""), file=sys.stderr)
                errors_in_row = errors_in_row + 1 if a.get("error") else 0
                if errors_in_row >= args.max_errors:
                    print("stopping: %d server errors in a row; fix the server, then run again (answered rows are kept)" % errors_in_row, file=sys.stderr)
                    return 2


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    sub.add_parser("truth").add_argument("--set", default="")
    sub.add_parser("pack")
    for n in ("prompts", "score"):
        p = sub.add_parser(n)
        p.add_argument("dir")
        p.add_argument("--set", default="", help="question set: rows/questions-<set>.csv")
    p = sub.add_parser("run")
    p.add_argument("dir")
    p.add_argument("--set", default="")
    p.add_argument("--max-errors", type=int, default=3, help="stop after this many server errors in a row")
    p.add_argument("--extra", default="", help='JSON merged into each request body (a treatment), e.g. {"reasoning_effort": "none"}')
    p.add_argument("--label", default="", help="treatment name added to the model in file names, e.g. nothink")
    p.add_argument("--v1", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--arms", default="schema,extract,full")
    p.add_argument("--max-tokens", type=int, default=1200)
    p.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()
    return {"build": cmd_build, "truth": cmd_truth, "pack": cmd_pack, "prompts": cmd_prompts, "score": cmd_score, "run": cmd_run}[args.cmd](args) or 0


if __name__ == "__main__":
    sys.exit(main())
