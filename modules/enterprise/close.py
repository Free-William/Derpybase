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
        # every listed CSV has its row count checked, not only the two feeds the close reads (break-it ENT-03)
        if r["feed"] in ("MCD_ROSTER", "CAP_820") or name.lower().endswith(".csv"):
            reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
            names = reader.fieldnames or []
            rows = []
            source_lines = []
            unique = len(set(names)) == len(names)
            for row in reader:
                # B43 (spec/busters.csv: strip BOM; drop repeated headers): only an exact repeat of the header line is
                # dropped, and held with its line so the person sees it. With a repeated column name a row could only
                # look like the header, so nothing is dropped there (codex on derpy 12-31: Feb 2025 stopped at 112 vs 111)
                if unique and None not in row and [row[n] for n in names] == names:
                    s["holds"].append(("receive", reader.line_num, "repeated header dropped", name))
                    continue
                rows.append(row)
                source_lines.append(reader.line_num)
            if len(rows) != int(r["rows"]):
                raise ValueError("row count " + name)
        if r["feed"] in ("MCD_ROSTER", "CAP_820"):
            if r["feed"] in s:
                raise ValueError("multiple deliveries for " + r["feed"])
            if not unique:
                raise ValueError("duplicate column in " + name)
            for line_no, row in zip(source_lines, rows, strict=True):
                if None in row:
                    raise ValueError("extra columns in %s at line %d" % (name, line_no))
                if any(v is None for v in row.values()):
                    raise ValueError("missing columns in %s at line %d" % (name, line_no))
            s[r["feed"]] = rows
            # Use the CSV record's ending physical line, as in the receive hold.
            if source_lines and source_lines[-1] != len(rows) + 1:
                s.setdefault("source_lines", {})[r["feed"]] = tuple(source_lines)
    if set(files) != {p.name for p in (folder / month).iterdir() if p.is_file()}:
        raise ValueError("unlisted file")
    if not s.get("MCD_ROSTER") or "CAP_820" not in s:
        raise ValueError("missing roster or remittance")
    s["files"] = files
    # Audit the synthetic ledger separately. Its answers never enter the calculation.
    # C86 ENT-02: the person signs the ledger's exact bytes too, not only the rows it held for this month.
    raw = (s["root"] / "answer_key/busters_planted.csv.gz").read_bytes()
    s["ledger_sha256"] = hashlib.sha256(raw).hexdigest()
    with io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(raw)), encoding="utf-8") as f:
        ledger = csv.DictReader(f)
        if not {"delivery_month", "buster", "feed", "detail"}.issubset(ledger.fieldnames or []):
            raise ValueError("malformed audit ledger")
        for i, r in enumerate(ledger, 2):
            if r["delivery_month"]:
                date.fromisoformat(r["delivery_month"] + "-01")
            if r["delivery_month"] in ("", month):
                s["holds"].append(("ledger", i, r["buster"], r["feed"], r["detail"]))


def _numbered(s, feed):
    lines = s.get("source_lines", {}).get(feed)
    return enumerate(s[feed], 2) if lines is None else zip(lines, s[feed], strict=True)


def _flag(s, mid, feed, i):
    """C86 ENT-01: a held row that speaks about this member's month (a termination, an unreadable date, a void)
    stops the member clearing on its own: reconcile turns them into a ticket instead."""
    if mid:
        s.setdefault("flagged", defaultdict(list))[mid].append((feed, i))


def roster(s):
    active = defaultdict(list)
    spans = defaultdict(list)   # each active 030 row's span, by member
    quiet = []                  # held rows with readable dates that don't touch this month
    s.setdefault("flagged", defaultdict(list))
    for i, r in _numbered(s, "MCD_ROSTER"):
        mid, cell = r["medicaid_id"].strip(), (r["rate_cell"] or "").strip()   # break-it ENT-01: "   " is blank
        try:
            start, end = (date.fromisoformat(r[x]) for x in ("eligibility_start", "eligibility_end"))
        except (TypeError, ValueError):
            # C86 ENT-01: one bad date (2024-02-30) aborted the whole close; now that row is held with its reason
            s["holds"].append(("834", i, "unreadable eligibility date"))
            _flag(s, mid, "834", i)
            continue
        touches = start.isoformat()[:7] <= s["month"] <= end.isoformat()[:7]
        if not mid or end < start or r["maintenance_type"] != "030" or not cell:
            s["holds"].append(("834", i, "missing key, invalid span or termination"))
            if touches or end < start:
                _flag(s, mid, "834", i)
            else:
                quiet.append((mid, i, start, end))
        elif not touches:
            s["holds"].append(("834", i, "outside coverage"))
        else:
            active[mid].append((i, cell))
            spans[mid].append((start, end))
    # C86 review (antigravity F2): a retro 024 ending last month (Gearwell B12/B14) still terminates the very span
    # an active 030 row claims, so a held row overlapping an active span stops clearance too. A closed old span
    # (2023-01-01..2023-12-31 beside 2024-01-01..) overlaps nothing and says nothing about this month.
    for mid, i, start, end in quiet:
        if any(start <= b and end >= a for a, b in spans.get(mid, ())):
            _flag(s, mid, "834", i)
    s["active"] = active


def reconcile(s):
    payments = defaultdict(list)
    seen = set()
    for i, r in _numbered(s, "CAP_820"):
        mid, ref = r["medicaid_id"].strip(), r["remittance_id"].strip()
        if not ref or ref in seen:
            raise ValueError("blank or repeated remittance at line %d" % i)
        seen.add(ref)
        # a void or adjustment for this coverage month speaks about this month's payment, even if paid later
        # C86 review (antigravity F3): a blank, padded or impossible coverage month can't be shown to be another
        # month, so like an unreadable 834 date it fails closed and stops the member clearing
        cm = r["coverage_month"]
        readable = bool(re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", cm or ""))
        this_month = cm == s["month"]
        if not mid or r["payment_month"] != s["month"] or not this_month or r["adjustment_reason"]:
            s["holds"].append(("820", i, "missing key, adjustment or other period" if readable
                               else "unreadable coverage month"))
            if this_month or not readable:
                _flag(s, mid, "820", i)
            continue
        value, cell = r["capitation_amount"], (r["rate_cell"] or "").strip()
        if not cell:   # break-it ENT-01: a blank rate cell on the 820 is held too, never matched to a blank 834 cell
            s["holds"].append(("820", i, "missing rate cell"))
            _flag(s, mid, "820", i)
            continue
        if not re.fullmatch(r"[0-9]+[.][0-9]{2}", value) or Decimal(value) <= 0:
            s["holds"].append(("820", i, "invalid current amount"))
            _flag(s, mid, "820", i)
            continue
        payments[mid].append((i, cell, value))
    flagged = s.get("flagged", {})
    for mid in sorted(set(s["active"]) | set(payments)):
        a, b = s["active"][mid], payments[mid]
        held = sorted(flagged.get(mid, []))
        if len(a) == len(b) == 1 and a[0][1] == b[0][1] and not held:
            s["matched"].append((mid, b[0][2], b[0][1]))
            continue
        reasons = [label for label, rows in (("834", a), ("820", b)) if len(rows) != 1]
        why = ("missing or duplicate " + " and ".join(reasons) if reasons
               else "rate cell mismatch" if a[0][1] != b[0][1] else "")
        if held:
            note = "held " + " and ".join(sorted({f for f, _ in held})) + (" row" if len(held) == 1 else " rows")
            note += " this month"
            why = why + "; " + note if why else note
        # held rows are listed apart: they are already counted once, as holds
        s["tickets"].append(dict(member=mid, reason=why, roster=[x[0] for x in a], payments=[x[0] for x in b],
                                 held=["%s:%d" % x for x in held]))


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

    def _principal_parts(p):
        for pre, knd in rights.PREFIX.items():
            if knd != "group" and p.startswith(pre) and len(p) > len(pre):
                return knd, (p[len(pre):] if pre == "user:" else knd + "-" + p[len(pre):])
        raise ValueError("invalid principal %r (expected user:, agent:, or service:)" % (p,))

    declared = set()
    for entry in config("access"):
        p = entry["principal"]
        knd, slug = _principal_parts(p)
        if p not in declared:
            add(p, kind=knd)
            declared.add(p)
        add("rule:" + slug, principal=p, applies_to="ticket", effect="allow",
            attr="owner", op=entry["scope"])
        add("col:" + slug, principal=p, applies_to="ticket", attr="member", treatment=entry["member"])
    for entry in config("signers"):   # who may decide a person step of the close (break-it ENT-04)
        p = entry["principal"]
        knd, slug = _principal_parts(p)
        if p not in declared:
            add(p, kind=knd)
            declared.add(p)
        add("grant:sign-" + slug, principal=p, object="close", capability="sign_close", effect="allow",
            why=entry["why"])
    add("col:summary", principal="*", applies_to="ticket", attr="reason", treatment="show")
    rights.propose_and_approve(c, "roles", rows, AT, "user:cog", "user:sam", "2026-12-01T00:01Z")
    return rights.Rights(c)


def project(tickets, principal, snap):
    if principal in getattr(snap, "inactive", ()):
        return {}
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
                if a == "reason" and t.get("held") and snap.column(principal, "ticket", "member")["treatment"] == "show":
                    # C86 review (antigravity F5): the held feed:line refs show on the tracker too, not only in the
                    # signed state. A line number leads back to the member in the delivered file, so only someone
                    # who may already see the member gets it.
                    row[a] += " (" + ", ".join(t["held"]) + ")"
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
    """Same facts, same digest: lists and sets are sorted by their own JSON, so iteration order can't change what a person signs.
    A tuple is one record whose places mean something (("ledger", row, buster, feed, detail)), so it keeps its order:
    C86 ENT-02 found sorting inside it let swapped buster/feed columns sign the same.
    The file sha256s and row numbers stay in, so a reordered file is still a different delivery."""
    if isinstance(value, dict):
        if any(not isinstance(k, str) for k in value):
            return [[k, _canon(v)] for k, v in sorted(
                value.items(), key=lambda kv: (kv[0] is not None, "" if kv[0] is None else str(kv[0]), type(kv[0]).__name__))]   # 1 and "1" never tie
        return {k: _canon(v) for k, v in value.items()}
    if isinstance(value, tuple):
        return [_canon(v) for v in value]
    if isinstance(value, (list, set)):
        items = [_canon(v) for v in value]
        return sorted(items, key=lambda v: json.dumps(v, sort_keys=True, default=str))
    return value


def run(root, month, decisions=None, steps=None):
    """Replay from the drop. A person acknowledges the exact inputs to their step."""
    s = dict(root=Path(root), month=month, tickets=[], holds=[], matched=[])
    definition = sorted(config("close-steps"), key=lambda r: int(r["order"]))
    if steps is None:   # one row in close-handoffs.csv moves a step between a person and a tool
        # break-it ENT-04: a handoff for a task kind the close doesn't have, or two for one step, is refused
        # rather than skipped or settled by whichever row came last
        handoffs = config("close-handoffs")
        kinds = {h["task_kind"] for h in handoffs} - {r["task_kind"] for r in definition}
        if kinds:
            raise ValueError("handoff names no such task kind: " + ", ".join(sorted(kinds)))
        steps_named = [h["step"] for h in handoffs]
        if len(set(steps_named)) != len(steps_named):
            raise ValueError("more than one handoff for a step")
        moves = {h["step"]: h["done_by"] for h in handoffs}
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
        # can_do reads like the accounts steps: one actor, several joined by |, or any (break-it ENT-04)
        if actor not in ("person", "tool") or (r["can_do"] != "any" and actor not in r["can_do"].split("|")):
            raise ValueError(step + ": assignment refused")
        if actor == "person":
            # what the person signs: the delivered facts, never where this box keeps them
            facts = {key: v for key, v in s.items() if key not in ("root", "waiting")}
            payload = json.dumps([step, _canon(facts)], sort_keys=True, default=str).encode()
            token = hashlib.sha256(payload).hexdigest()
            if (decisions or {}).get(step) != token:
                s["waiting"] = dict(step=step, check=r["check"], digest=token)
                return s
            s.setdefault("decisions", []).append(dict(step=step, digest=token, by=_signer(step, decisions)))
        if r["tool"]:
            try:
                TOOLS[r["tool"]](s)
            except Exception as exc:
                raise ValueError(step + ": " + str(exc)) from exc
        elif actor != "person" or step != "sign":
            raise ValueError(step + ": missing tool")
    if not (decisions or {}).get("sign") or rows[-1]["step"] != "sign" or rows[-1]["done_by"] != "person":
        raise ValueError("sign: missing final review")
    s["signed"] = decisions["sign"]
    return s


def _signer(step, decisions):
    """Who decides a person step: the principal the customer's identity provider signed in (accounts.sign_in gives it to
    the caller), who must hold sign_close on the close (rows/signers.csv). A digest alone named no one (break-it ENT-04)."""
    by = (decisions or {}).get("by")
    if not by or not policy().can(by, "sign_close", "close")["allowed"]:
        raise ValueError("%s: %s may not sign the close" % (step, by or "an unnamed person"))
    return by


def signed_in(store, issuer, subject, at):
    """The principal the customer's identity provider signed in, through accounts.sign_in on the accounts store: the
    command line never takes a principal on its word (Codex on PR 173). A refused sign-in stops the run."""
    if str(store) != ":memory:" and not Path(store).is_file():
        raise SystemExit("sign-in refused: accounts store not found: %s" % store)
    sys.path.insert(0, str(ROOT / "modules" / "accounts"))
    import accounts
    conn = k.connect(store)
    try:
        out = accounts.sign_in(conn, issuer, subject, at)
    finally:
        conn.close()
    if out["refused"]:
        raise SystemExit("sign-in refused: " + out["refused"])
    return out["principal"], out["receipt"]


def main(argv=None):
    import argparse
    from datetime import datetime, timezone
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("month")
    parser.add_argument("principal", choices=policy().principals())
    parser.add_argument("output", type=Path)
    parser.add_argument("--sign")
    parser.add_argument("--refresh")
    parser.add_argument("--accounts", help="the accounts store that holds the sign-in methods (modules/accounts)")
    parser.add_argument("--issuer", help="your identity provider's issuer, as the host verified it (checking the "
                        "provider's token is the host's job, as for accounts.sign_in)")
    parser.add_argument("--subject", help="your subject at that identity provider")
    args = parser.parse_args(argv)
    decisions = {"sign": args.sign, "refresh": args.refresh}
    receipt = None
    if args.sign or args.refresh:
        if not (args.accounts and args.issuer and args.subject):
            parser.error("deciding a step needs a sign-in: --accounts, --issuer and --subject")
        at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        decisions["by"], receipt = signed_in(args.accounts, args.issuer, args.subject, at)
    state = run(args.root, args.month, decisions)
    for d in state.get("decisions", []):
        d["sign_in"] = receipt   # the sign-in that named who decided, kept beside the decision
    keep = ("waiting", "signed", "decisions", "dashboard")
    if "dashboard" in state:
        dest = args.output / args.month / args.principal.replace(":", "-")
        print(tracker(state["tickets"], args.principal, dest, state["dashboard"], state["holds"]))
        (dest / "close.json").write_text(json.dumps(dict(
            {a: state.get(a) for a in keep}, holds_by_reason=dict(Counter(h[2] for h in state["holds"]))),
            indent=2), encoding="utf-8")
    print(json.dumps({a: state[a] for a in keep if a in state}, indent=2, default=str))
    print(len(state["tickets"]), "tickets,", len(state["holds"]), "holds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
