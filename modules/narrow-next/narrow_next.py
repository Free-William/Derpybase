"""Drafts live beside the kernel. No approval or admission happens here."""
import csv
import json
import sys
from collections import Counter
from functools import wraps
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from statistics import median, quantiles
from uuid import uuid4

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "kernel"))
import semantic_layer as sl


def rows(name):
    with (HERE / "rows" / (name + ".csv")).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


LIMIT = {r["name"]: float(r["value"]) for r in rows("limits")}
SIZE = "SELECT entity FROM nn_keys WHERE flag=? ORDER BY entity"


def atomic(fn):
    @wraps(fn)
    def draft(conn, *args, **kwargs):
        conn.execute("SAVEPOINT nn_draft")
        try:
            return fn(conn, *args, **kwargs)
        except BaseException:
            conn.execute("ROLLBACK TO nn_draft")
            raise
        finally:
            conn.execute("RELEASE nn_draft")
    return draft


@atomic
def save_flag(conn, kind, expr=None, label=None, made_by=None, from_view=None, *, keys=None):
    if (expr is None) == (keys is None) or not all((label, made_by, from_view)):
        raise ValueError("supply one selection and its provenance")
    if kind not in sl._kinds_declared(conn):
        raise ValueError("unknown kind")
    attrs = []
    if expr is not None:
        result = sl.keyset(conn, expr, kind)
        if result["status"] != "ok" or result["exploration"]:
            raise ValueError(result["status"])
        attrs = result["attrs"]
        keys = [r[0] for r in conn.execute("SELECT entity FROM " + result["table"])]
        conn.execute("DROP TABLE " + result["table"])
    selected = set(keys)
    if not selected or any(not k.startswith(kind + ":") for k in selected):
        raise ValueError("empty or mixed key kinds")
    visible = {r[0] for r in conn.execute("""
        SELECT DISTINCT c.entity FROM current c JOIN sem_fields f ON f.source_attr=c.attr
        WHERE f.entity_kind=? AND c.approval='approved' AND f.sensitivity IN ('internal','public')
        AND c.entity GLOB ?""", (kind, kind + ":*"))}
    if not selected <= visible:
        raise ValueError("unknown or inaccessible keys")
    flag = "flag:" + uuid4().hex
    conn.execute("""CREATE TABLE IF NOT EXISTS nn_flags(flag PRIMARY KEY, kind, expr, label,
        made_by, from_view, made_at, origin, approval, revision, attrs)""")
    conn.execute("CREATE TABLE IF NOT EXISTS nn_keys(flag, entity, PRIMARY KEY(flag,entity))")
    conn.execute("INSERT INTO nn_flags VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                 (flag, kind, expr, label, made_by, from_view, datetime.now(timezone.utc).isoformat(),
                  "narrowing", "proposed", sl.data_revision(conn), json.dumps(attrs)))
    conn.executemany("INSERT INTO nn_keys VALUES (?,?)", ((flag, k) for k in sorted(selected)))
    return flag


def metadata(conn, flag):
    row = conn.execute("SELECT kind, expr, label, revision, attrs FROM nn_flags WHERE flag=?", (flag,)).fetchone()
    if not row or row[3] != sl.data_revision(conn):
        raise ValueError("unknown flag or changed data")
    return row


def flag_rows(conn, flag, sensitivity="internal"):
    """Build the (entity, attr, value) store rows for a governed key-list binding of a proposed flag.
    No approval or admission happens here: a person or policy admits and approves these rows through the kernel gate."""
    kind, _expr, label, revision, attrs = metadata(conn, flag)
    if sensitivity not in sl.AUDIENCE:
        raise ValueError("unknown sensitivity")
    made_by, from_view = conn.execute("SELECT made_by, from_view FROM nn_flags WHERE flag=?", (flag,)).fetchone()
    keys = [r[0] for r in conn.execute(SIZE, (flag,))]
    if not keys:
        raise ValueError("empty key list")
    encoded = json.dumps(keys) if any("|" in k for k in keys) else "|".join(keys)
    out = [
        (flag, "flag_label", label),
        (flag, "flag_kind", kind),
        (flag, "flag_sensitivity", sensitivity),
        (flag, "flag_keys", encoded),
        (flag, "flag_revision", str(revision)),
        (flag, "flag_from_view", from_view),
        (flag, "flag_made_by", made_by),
    ]
    used = sorted(set(json.loads(attrs or "[]")))
    if used:
        out.append((flag, "flag_fields", "|".join(used)))
    return out


def source(field):
    alias = "f" if field["source"] == "claim" else "d"
    col = alias + "." + field["attr"]
    if field["role"] in ("level", "time"):
        col = "substr(%s,1,%s)" % (col, 4 if field["role"] == "level" else 7)
    return col


@atomic
def profile(conn, flag):
    kind, _, _, revision, _ = metadata(conn, flag)
    if kind != "member":
        raise ValueError("the Cedar Valley recipe requires member keys")
    n = len(conn.execute(SIZE, (flag,)).fetchall())
    out = []

    def emit(signal, field, fired, sql, **numbers):
        out.append(dict(flag=flag, id=len(out)+1, signal=signal, field=field,
                        fired=bool(fired), sql=sql, **numbers))

    emit("size", "", n < LIMIT["min_keys"], SIZE, n=n)
    if not out[0]["fired"]:
        if not sl._aux(conn, "star", None, "internal", None, "member"):
            raise ValueError("requires a current witnessed member star")
        if not sl._readable(conn, "claim_member", "claim", "internal"):
            raise ValueError("unreadable join")
        fields = [f for f in rows("cedar") if sl._readable_field(conn, f["field"], "internal")]
        sql = ("SELECT k.entity IS NOT NULL, f.claim_member, " + ", ".join(map(source, fields)) +
               " FROM star_fact_claim f JOIN star_dim_member d USING(dim_sk)"
               " LEFT JOIN nn_keys k ON k.entity=f.claim_member AND k.flag=?"
               " WHERE f._dim_state='ok' ORDER BY f.entity")
        data = conn.execute(sql, (flag,)).fetchall()
        active = {row[1] for row in data if row[0]}
        if len(active) >= LIMIT["min_keys"]:
            summarize(data, fields, sql, emit)
        else:
            out[0].update(fired=True, no_claims=not active, too_few_claimants=True, sql=sql)
    conn.execute("CREATE TABLE IF NOT EXISTS nn_profile(flag, id, signal, field, fired, sql, details, PRIMARY KEY(flag,id))")
    conn.execute("DELETE FROM nn_profile WHERE flag=?", (flag,))
    conn.executemany("INSERT INTO nn_profile VALUES (?,?,?,?,?,?,?)",
                     ((flag, r["id"], r["signal"], r["field"], r["fired"], r["sql"], json.dumps(r)) for r in out))
    return out


def summarize(data, fields, sql, emit):
    # Claim shares describe activity. Distinct member counts protect small cells.
    lim = LIMIT
    dims = {}
    levels = []
    for i, f in enumerate(fields, 2):
        name, role = f["field"], f["role"]
        def record(signal, fired, **kw):
            emit(signal, name, fired and eligible, sql, **kw)

        all_v = [r[i] for r in data if r[i] is not None]
        sub = [r[i] for r in data if r[0] and r[i] is not None]
        counts, pop = Counter(sub), Counter(all_v)
        support = {(r[1], r[i]) for r in data if r[0] and r[i] is not None}
        by_value = Counter(v for _, v in support)
        distinct = len(counts)
        keys = len({k for k, _ in support})
        eligible = keys >= lim["min_keys"] and distinct > 1
        cov = len(sub) / max(1, sum(r[0] for r in data))
        overall = len(all_v) / max(1, len(data))
        record("rare_field", cov >= lim["common"] and overall <= lim["sparse"],
               cov_set=cov, cov_all=overall, distinct=distinct, keys=keys)
        if role == "dim":
            dims[name] = i
            for v in sorted(pop):
                share = pop[v] / len(all_v)
                if not counts[v]:
                    record("gone_value", share >= lim["gone"], value=v, share_all=share)
                elif by_value[v] >= lim["min_keys"]:
                    lift = counts[v] / len(sub) / share
                    record("over_value", lift >= lim["lift"], value=v, lift=lift, support=by_value[v])
        elif role == "time" and sub:
            def period(v):
                return int(v[:4])*12 + int(v[5:7])
            span = period(max(sub)) - period(min(sub))
            record("time_span", distinct >= lim["periods"] and span >= lim["span"], span=span, periods=distinct, grain="month")
            start = period(min(all_v)) + (period(max(all_v)) - period(min(all_v)) + 1)*2//3
            def recent(vs):
                return sum(period(v) >= start for v in vs)/len(vs)
            a, b = recent(sub), recent(all_v)
            record("time_shift", a/b >= lim["shift_high"] or a/b <= lim["shift_low"], share_set=a, share_all=b)
        elif role == "measure" and sub and len(all_v) > 1:
            q1, mid, q3 = quantiles(map(float, all_v), method="inclusive")
            m = median(map(float, sub))
            record("measure_shift", q3 > q1 and abs(m-mid) >= lim["iqr"]*(q3-q1),
                   measure=name, set_med=m, all_med=mid, iqr=q3-q1)
        elif role == "geo" and sub:
            spread = distinct / len(pop)
            hhi = sum((c/len(sub))**2 for c in counts.values())
            baseline = sum((c/len(all_v))**2 for c in pop.values())
            top = counts.most_common(3)
            record("geo_spread", spread <= lim["spread"] or hhi/baseline >= lim["geo_hhi_lift"],
                   n_places=len(top), share=sum(c for _, c in top)/len(sub),
                   spread=spread, hhi=hhi, baseline=baseline)
        elif role == "level" and eligible:
            levels.append(name)
    if levels:
        emit("hierarchy", levels[0], len(levels) >= lim["levels"], sql, n=len(levels), levels=levels)
    for a, b in combinations(dims, 2):
        pairs = [(r[0], r[1], (r[dims[a]], r[dims[b]])) for r in data
                 if r[dims[a]] is not None and r[dims[b]] is not None]
        pop = Counter(v for _, _, v in pairs)
        sub = Counter(v for inside, _, v in pairs if inside)
        if not sub or any(len({v[i] for v in sub}) < 2 for i in (0, 1)):
            continue
        # every joint cell with enough distinct keys is a candidate, not only the most common one (Antigravity's review of
        # lane K): the strongest lift among supported cells is the pair the set is about
        support = {}
        for inside, k, v in pairs:
            if inside:
                support.setdefault(v, set()).add(k)
        total_sub, total_pop, best = sum(sub.values()), len(pairs), None
        # Compute both marginals on the same complete pairs as the joint lift.
        margins = [(Counter(v[i] for inside, _, v in pairs if inside),
                    Counter(v[i] for _, _, v in pairs)) for i in (0, 1)]
        for v in sorted(sub):
            keys = len(support[v])
            if keys < lim["min_keys"]:
                continue
            lift = sub[v]/total_sub / (pop[v]/total_pop)
            marginal = max(m[v[i]]/total_sub / (p[v[i]]/total_pop)
                           for i, (m, p) in enumerate(margins))
            if lift < lim["pair_synergy"] * marginal:
                continue
            if best is None or lift > best[1]:
                best = (v, lift, keys)
        if best:
            top, lift, keys = best
            emit("pairs", a, lift >= lim["lift"], sql, other=b, a=top[0], b=top[1], lift=lift, support=keys)


def picks(profile):
    rules = {r["when_signal"]: r for r in rows("pick_rules")}
    result = []
    if any(p["signal"] == "size" and p["fired"] for p in profile):
        profile = [p for p in profile if p["signal"] == "size"]
    seen = set()
    for p in sorted(profile, key=lambda x: x.get("lift", x.get("share_all", 0)), reverse=True):
        if not p["fired"]:
            continue
        r = rules[p["signal"]]
        key = (r["rule"], p["field"])
        if key in seen:
            continue
        seen.add(key)
        if p.get("no_claims"):
            r = dict(r, why_template="{n} member keys have no matching claims")
        elif p.get("too_few_claimants"):
            r = dict(r, why_template="Too few of the {n} members have matching claims to profile")
        values = {k: (format(v, ".1%") if k.startswith(("cov_", "share")) else
                      round(v, 2) if isinstance(v, float) else v) for k, v in p.items()}
        result.append(dict(r, profile_id=p["id"], field=p["field"], other=p.get("other"),
                           why=r["why_template"].format(**values)))
    return sorted(result, key=lambda r: -int(r["rank_base"]))


@atomic
def make_mart(conn, flag, profile):
    kind, expr, label, _, attrs = metadata(conn, flag)
    saved = [json.loads(r[0]) for r in conn.execute("SELECT details FROM nn_profile WHERE flag=? ORDER BY id", (flag,))]
    if not saved or saved != profile or saved[0]["fired"]:
        raise ValueError("requires this flag's full, current profile")
    stats = {p["field"]: p for p in saved if p["signal"] == "rare_field"}
    active = {p.get(k) for p in saved if p["fired"] for k in ("field", "other")}
    rules = {r["rule"]: r for r in rows("mart_rules")}
    kept, notes = [], []
    for f in rows("cedar"):
        name = f["field"]
        stat = stats.get(name)
        used = f["attr"] in json.loads(attrs)
        rule = ("M6" if not stat or not sl._readable_field(conn, name, "internal") else
                "M2" if f["role"] in ("key", "time") else
                "M8" if used and stat["distinct"] == 1 else
                "M4" if stat["distinct"] == 1 else
                "M5" if stat["cov_set"] < LIMIT["empty"] else
                "M7" if used else "M1" if name in active else
                "M3" if f["role"] == "measure" and stat["cov_set"] >= LIMIT["measure"] else "M9")
        decision = rules[rule]
        if decision["keeps_or_drops"] == "keep":
            kept.append(name)
        notes.append(("" if rule == "M6" else name, "" if rule == "M6" else f["folder"], rule, decision["why_text"]))
    mart = "mart:" + flag.split(":")[1]
    props = dict(mart_subject=label, mart_fields="|".join(kept), mart_surfaces="surface:star",
                 mart_scope_kind=kind, mart_scope=expr or flag)
    conn.execute("CREATE TABLE IF NOT EXISTS nn_marts(mart, flag, attr, value, approval, PRIMARY KEY(mart,attr))")
    conn.execute("CREATE TABLE IF NOT EXISTS nn_notes(mart, field, folder, rule, reason)")
    conn.execute("DELETE FROM nn_notes WHERE mart=?", (mart,))
    conn.executemany("INSERT INTO nn_notes VALUES (?,?,?,?,?)", ((mart, *note) for note in notes))
    conn.executemany("INSERT OR REPLACE INTO nn_marts VALUES (?,?,?,?,'proposed')",
                     ((mart, flag, a, v) for a, v in props.items()))
    return mart
