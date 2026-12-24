# SPDX-License-Identifier: Apache-2.0
"""One invented Gearwell delivery. Only synthetic data in disposable in-memory stores."""
import csv
import gzip
import hashlib
import io
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / x) for x in ("kernel", "modules/rights", "apps/rowapp")]
import derpybase_mini as k
import semantic_layer as sl
import rights
import rowapp

AT = "2026-12-01T00:00Z"
PACK = ROOT / "apps/rowapp/packs/service-desk"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def config(name):
    return read(HERE / "rows" / (name + ".csv"))


def receive(s):
    folder, month = s["root"] / "staging", s["month"]
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", month):
        raise ValueError("expected YYYY-MM")
    date.fromisoformat(month + "-01")
    settings = {r["name"]: r["value"] for r in read(ROOT / "data/examples/gearwell/spec/settings.csv")}
    if not settings["first_month"] <= month <= settings["last_month"]:
        raise ValueError("outside service window (runout is not a new close)")
    files = {}
    for r in read(folder / "MANIFEST.csv"):
        if r["delivery_month"] != month:
            continue
        name = r["file"]
        if not name or Path(name).name != name or name in files:
            raise ValueError("invalid or repeated file")
        data = (folder / month / name).read_bytes()
        if len(data) != int(r["bytes"]) or hashlib.sha256(data).hexdigest() != r["sha256"]:
            raise ValueError("manifest mismatch " + name)
        files[name] = r["sha256"]
        if r["feed"] in ("MCD_ROSTER", "CAP_820") and r["feed"] in s:
            raise ValueError("multiple deliveries for " + r["feed"])
        try:
            expected_rows = int((r.get("rows") or "").strip())
        except ValueError as exc:
            raise ValueError("row count " + name) from exc
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")))
        if len(rows) != expected_rows:
            raise ValueError("row count " + name)
        for line_no, row in enumerate(rows, 2):
            if None in row:
                raise ValueError("extra fields in %s at line %d" % (r["feed"] or name, line_no))
        if r["feed"] in ("MCD_ROSTER", "CAP_820"):
            s[r["feed"]] = rows
    if set(files) != {p.name for p in (folder / month).iterdir() if p.is_file()}:
        raise ValueError("unlisted file")
    if not s.get("MCD_ROSTER") or "CAP_820" not in s:
        raise ValueError("missing roster or remittance")
    s["files"] = files
    # Audit the synthetic ledger separately. Its answers never enter the calculation.
    with gzip.open(s["root"] / "answer_key/busters_planted.csv.gz", "rt", encoding="utf-8") as f:
        ledger = csv.DictReader(f)
        if not {"delivery_month", "buster", "feed", "detail"}.issubset(ledger.fieldnames or []):
            raise ValueError("malformed audit ledger")
        for i, r in enumerate(ledger, 2):
            if r["delivery_month"]:
                date.fromisoformat(r["delivery_month"] + "-01")
            if r["delivery_month"] in ("", month):
                s["holds"].append(("ledger", i, r["buster"], r["feed"], r["detail"]))


def roster(s):
    active = defaultdict(list)
    for i, r in enumerate(s["MCD_ROSTER"], 2):
        mid = (r["medicaid_id"] or "").strip()
        cell = (r["rate_cell"] or "").strip()
        try:
            start, end = (date.fromisoformat(r[x] or "") for x in ("eligibility_start", "eligibility_end"))
        except ValueError:
            s["holds"].append(("834", i, "invalid eligibility date"))
            continue
        if not mid or end < start or r["maintenance_type"] != "030" or not cell:
            s["holds"].append(("834", i, "missing key, invalid span or termination"))
        elif not start.isoformat()[:7] <= s["month"] <= end.isoformat()[:7]:
            s["holds"].append(("834", i, "outside coverage"))
        else:
            active[mid].append((i, cell))
    s["active"] = active


def reconcile(s):
    payments = defaultdict(list)
    seen = set()
    for i, r in enumerate(s["CAP_820"], 2):
        mid, ref = (r["medicaid_id"] or "").strip(), (r["remittance_id"] or "").strip()
        cell = (r["rate_cell"] or "").strip()
        if not ref or ref in seen:
            raise ValueError("blank or repeated remittance at line %d" % i)
        seen.add(ref)
        if (not mid or not cell or r["payment_month"] != s["month"] or r["coverage_month"] != s["month"]
                or r["adjustment_reason"] != ""):
            s["holds"].append(("820", i, "missing key, adjustment or other period"))
            continue
        value = r["capitation_amount"] or ""
        if not re.fullmatch(r"[0-9]+[.][0-9]{2}", value) or Decimal(value) <= 0:
            s["holds"].append(("820", i, "invalid current amount"))
            continue
        payments[mid].append((i, cell, value))
    for mid in sorted(set(s["active"]) | set(payments)):
        a, b = s["active"][mid], payments[mid]
        if len(a) == len(b) == 1 and a[0][1] == b[0][1]:
            s["matched"].append((mid, b[0][2], b[0][1]))
            continue
        reasons = [label for label, rows in (("834", a), ("820", b)) if len(rows) != 1]
        why = "missing or duplicate " + " and ".join(reasons) if reasons else "rate cell mismatch"
        s["tickets"].append(dict(member=mid, reason=why, roster=[x[0] for x in a], payments=[x[0] for x in b]))


    for feed, key, side in (("MCD_ROSTER", "834", "roster"), ("CAP_820", "820", "payments")):
        accounted = len(s["matched"]) + sum(len(t[side]) for t in s["tickets"])
        if accounted + sum(h[0] == key for h in s["holds"]) != len(s[feed]):
            raise ValueError("unaccounted row in " + feed)


def refresh(s):
    if not s["matched"]:
        s["dashboard"] = dict(month=s["month"], months=0, capitation=None, pmpm=None)
        return
    c = k.connect()
    try:
        _refresh(s, c)
    finally:
        c.close()   # the in-memory store goes when the step ends


def _refresh(s, c):
    sl.install(c, AT)
    terms, model, facts = [], [], []
    for m in config("measures"):
        name = m["name"]
        terms.extend(("term:" + name, key, value) for key, value in
                     dict(meaning=name, type=m["type"], unit=m["unit"], owner="Gearwell", grain="matched member month", period_anchor="coverage_month").items())
        attrs = dict(label=name, role="measure", entity_kind="gwcap", transform="none", sensitivity="internal")
        attrs.update({a: m[a] for a in ("source_attr", "aggregation", "additivity", "ratio_of") if m[a]})
        model.extend(("field:" + name, key, value) for key, value in attrs.items())
    terms.extend(("term:coverage_month", a, v) for a, v in
                 dict(meaning="Month of matched enrollment", type="text", owner="Gearwell").items())
    terms.extend(("term:rate_cell", a, v) for a, v in
                 dict(meaning="The Medicaid rate cell the matched payment was made under", type="text", owner="Gearwell").items())
    model.extend(("field:rate_cell", a, v) for a, v in dict(label="rate cell", role="dimension", entity_kind="gwcap",
                                                             source_attr="rate_cell", transform="none",
                                                             sensitivity="internal").items())
    for i, (_, value, cell) in enumerate(s["matched"]):
        facts.append(("gwcap:%d" % i, "coverage_month", s["month"]))
        facts.append(("gwcap:%d" % i, "rate_cell", cell))
        facts.extend([("gwcap:%d" % i, "capitation", value), ("gwcap:%d" % i, "months", "1")])
    surface = dict(tier="S0", form="tall", sql_object="store", covers="*", covers_kinds="*", built_at="live",
                   clocks="both", approval_filter="approved", keeps_holds="yes", audience="restricted",
                   assumes="", witness="passed")
    model.extend(("surface:tall", a, v) for a, v in surface.items())
    for name, rows in (("terms", terms), ("facts", facts), ("model", model)):
        if sl.admit_rows(c, name, rows, AT)["held"]:
            raise ValueError("semantic holds in " + name)
    d = dict(month=s["month"])
    for measures in (["capitation", "months"], ["pmpm"]):
        result = sl.plan(c, dict(measures=measures))
        if result["status"] != "answered":
            raise ValueError(result["status"])
        d.update(result["rows"][0])
    total = sum(Decimal(v) for _, v, _ in s["matched"])
    expected = (total / len(s["matched"])).quantize(Decimal(".01"), rounding=ROUND_HALF_EVEN)
    if d["months"] != len(s["matched"]) or Decimal(str(d["capitation"])) != total or Decimal(str(d["pmpm"])) != expected:
        raise ValueError("PMPM witness disagrees")
    # Per rate cell (from Antigravity's take): the same plan by the rate_cell dimension, each cell witnessed in
    # decimal like the total, and the cells must add back to the total.
    merged = {}
    for measures in (["capitation", "months"], ["pmpm"]):
        part = sl.plan(c, dict(measures=measures, dimensions=["rate_cell"]))
        if part["status"] != "answered":
            raise ValueError("rate cells: " + part["status"])
        for row in part["rows"]:
            merged.setdefault(row["rate_cell"], {}).update(row)
    cells = {"rows": list(merged.values())}
    by = defaultdict(list)
    for _, v, cell in s["matched"]:
        by[cell].append(Decimal(v))
    d["by_rate_cell"] = []
    for row in sorted(cells["rows"], key=lambda r: r["rate_cell"]):
        vals = by[row["rate_cell"]]
        want = (sum(vals) / len(vals)).quantize(Decimal(".01"), rounding=ROUND_HALF_EVEN)
        if row["months"] != len(vals) or Decimal(str(row["capitation"])) != sum(vals) or Decimal(str(row["pmpm"])) != want:
            raise ValueError("rate cell witness disagrees for " + row["rate_cell"])
        d["by_rate_cell"].append(row)
    if set(by) != {r["rate_cell"] for r in d["by_rate_cell"]} or sum(r["months"] for r in d["by_rate_cell"]) != d["months"]:
        raise ValueError("rate cells don't add back to the total")
    s["dashboard"] = d


def policy():
    c = k.connect()
    rights.install(c, AT)
    rows = []

    def add(entity, **attrs):
        rows.extend(dict(entity=entity, attr="rights." + a, value=v) for a, v in attrs.items())

    for entry in config("access"):
        p = entry["principal"]
        add(p, kind="user")
        add("rule:" + p[5:], principal=p, applies_to="ticket", effect="allow",
            attr="owner", op=entry["scope"])
        add("col:" + p[5:], principal=p, applies_to="ticket", attr="member", treatment=entry["member"])
    add("col:summary", principal="*", applies_to="ticket", attr="reason", treatment="show")
    rights.propose_and_approve(c, "roles", rows, AT, "user:cog", "user:sam", "2026-12-01T00:01Z")
    return rights.Rights(c)


def project(tickets, principal, snap):
    managers = [r["principal"] for r in config("access") if r["scope"] == "self"]
    result = {}
    for i, t in enumerate(tickets, 1):
        key = "ticket:GW-%05d" % i
        owner = managers[sum(t["member"].encode()) % len(managers)]
        if not snap.row_decision(principal, "ticket", key, dict(t, owner=owner))["visible"]:
            continue
        row = {}
        for a in ("reason", "member"):
            treatment = snap.column(principal, "ticket", a)["treatment"]
            if treatment == "show":
                row[a] = t[a]
            elif treatment == "mask":
                row[a] = "•••"
        result[key] = row
    return result


def tracker(tickets, principal, out, dashboard=None, holds=()):
    visible = project(tickets, principal, policy())
    with TemporaryDirectory() as tmp:
        with (Path(tmp) / "rows.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow("batch learned_at entity attr value source origin valid_from".split())
            w.writerow(["setup", AT, "sla:P2", "kind", "sla", "close", "supplied", ""])
            for key, row in visible.items():
                attrs = dict(kind="ticket", title=row.get("reason", "Review"), status="New",
                             priority="P2", requester=row.get("member", "Withheld"), opened=AT[:-1])
                for a, v in attrs.items():
                    w.writerow(["close", AT, key, a, v, "close", "observed", ""])
        with (Path(tmp) / "app.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["key", "value"])
            w.writerow(["title", "Gearwell monthly close"])
            if dashboard:
                value = dashboard["pmpm"]
                label = "no matches" if value is None else "${:,.2f}".format(value)
                w.writerow(["subtitle", ("{} · Matched capitation PMPM {} · {} member months · "
                                         "{} visible ticket{} · {} close holds (separate from tracker intake)").format(
                    dashboard["month"], label, int(dashboard["months"]), len(visible),
                    "" if len(visible) == 1 else "s", len(holds))])
                w.writerow(["today", AT[:10]])
        _, data = rowapp.build(str(PACK), tmp)
    if data["holds"] or {x["entity"] for x in data["store"] if x["attr"] == "title"} != set(visible):
        raise ValueError("tracker did not admit every visible ticket")
    return rowapp.write_page(str(PACK), data, str(out))


TOOLS = {"close:" + f.__name__: f for f in (receive, roster, reconcile, refresh)}


def _canon(value):
    """Same facts, same digest: lists are sorted by their own JSON, so iteration order can't change what a person signs.
    The file sha256s and row numbers stay in, so a reordered file is still a different delivery."""
    if isinstance(value, dict):
        return {k: _canon(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        items = [_canon(v) for v in value]
        return sorted(items, key=lambda v: json.dumps(v, sort_keys=True, default=str))
    return value


def _allowed_actors(can_do):
    if can_do == "any":
        return {"person", "tool"}
    actors = {a.strip() for a in (can_do or "").split("|") if a.strip()}
    return actors if actors and actors <= {"person", "tool"} else set()


def run(root, month, decisions=None, steps=None):
    """Replay from the drop. A person acknowledges the exact inputs to their step."""
    s = dict(root=Path(root), month=month, tickets=[], holds=[], matched=[])
    definition = sorted(config("close-steps"), key=lambda r: int(r["order"]))
    if steps is None:   # one row in close-handoffs.csv moves a step between a person and a tool
        moves = {}
        for h in config("close-handoffs"):
            if h.get("task_kind") != "close":
                raise ValueError("handoff names unknown task_kind: " + repr(h.get("task_kind")))
            if h["step"] in moves:
                raise ValueError("duplicate handoff for step: " + h["step"])
            moves[h["step"]] = h["done_by"]
        unknown = set(moves) - {r["step"] for r in definition}
        if unknown:
            raise ValueError("handoff names no such step: " + ", ".join(sorted(unknown)))
        steps = [dict(r, done_by=moves.get(r["step"], r["done_by"])) for r in definition]
    rows = sorted(steps, key=lambda r: int(r["order"]))
    if len(rows) != len(definition) or len({int(r["order"]) for r in rows}) != len(rows):
        raise ValueError("incomplete or repeated step")
    for rule, r in zip(definition, rows):
        step, actor = r["step"], r["done_by"]
        if any(rule[key] != r[key] for key in rule if key != "done_by"):
            raise ValueError(step + ": assignment may only change done_by")
        if actor not in ("person", "tool") or actor not in _allowed_actors(r["can_do"]):
            raise ValueError(step + ": assignment refused")
        if actor == "person":
            # what the person signs: the delivered facts, never where this box keeps them
            facts = {key: v for key, v in s.items() if key not in ("root", "waiting")}
            payload = json.dumps([step, _canon(facts)], sort_keys=True, default=str).encode()
            token = hashlib.sha256(payload).hexdigest()
            decision = (decisions or {}).get(step)
            if step == "sign":
                if decision is None:
                    s["waiting"] = dict(step=step, check=r["check"], digest=token)
                    return s
                if not isinstance(decision, dict) or not isinstance(decision.get("by"), str):
                    raise ValueError("sign: missing signer identity")
                signer = decision["by"].strip()
                if signer not in policy().principals():
                    raise ValueError("sign: unknown signer " + repr(signer))
                if decision.get("digest") != token:
                    s["waiting"] = dict(step=step, check=r["check"], digest=token)
                    return s
                s["signed_by"] = signer
            else:
                given = decision.get("digest") if isinstance(decision, dict) else decision
                if given != token:
                    s["waiting"] = dict(step=step, check=r["check"], digest=token)
                    return s
        if r["tool"]:
            try:
                TOOLS[r["tool"]](s)
            except Exception as exc:
                raise ValueError(step + ": " + str(exc)) from exc
        elif actor != "person" or step != "sign":
            raise ValueError(step + ": missing tool")
    sign_decision = (decisions or {}).get("sign")
    sign_digest = sign_decision.get("digest") if isinstance(sign_decision, dict) else None
    if not sign_digest or not s.get("signed_by") or rows[-1]["step"] != "sign" or rows[-1]["done_by"] != "person":
        raise ValueError("sign: missing final review")
    s["signed"] = sign_digest
    return s


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("month")
    parser.add_argument("principal", choices=policy().principals())
    parser.add_argument("output", type=Path)
    parser.add_argument("--sign")
    parser.add_argument("--refresh")
    args = parser.parse_args()
    decisions = {"refresh": args.refresh}
    if args.sign:
        decisions["sign"] = {"digest": args.sign, "by": args.principal}
    state = run(args.root, args.month, decisions)
    if "dashboard" in state:
        dest = args.output / args.month / args.principal.replace(":", "-")
        print(tracker(state["tickets"], args.principal, dest, state["dashboard"], state["holds"]))
        (dest / "close.json").write_text(json.dumps({
            "dashboard": state["dashboard"], "waiting": state.get("waiting"), "signed": state.get("signed"),
            "signed_by": state.get("signed_by"),
            "holds_by_reason": dict(Counter(h[2] for h in state["holds"]))}, indent=2), encoding="utf-8")
    print(json.dumps({a: state[a] for a in ("waiting", "signed", "signed_by", "dashboard") if a in state},
                     indent=2, default=str))
    print(len(state["tickets"]), "tickets,", len(state["holds"]), "holds")
