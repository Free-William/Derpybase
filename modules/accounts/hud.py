#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Game-HUD builder for modules/accounts: role_admin, what_if, and rights_audit as interactive rows.

Reads directly from accounts.role_admin(), accounts.what_if(), accounts.rights_audit(), and rows/hud-looks.csv
(P44 two heavily varied looks stored as rows). Produces a 100% self-contained single-file HTML screen with zero
network calls, visualization always in view, tools on the right, and U4 gamer-check feedback + remembered-mute audio.

Usage:
    python modules/accounts/hud.py --out modules/accounts/out/hud.html
    python modules/accounts/hud.py --both --out-dir modules/accounts/out
"""
import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
TEMPLATE = os.path.join(HERE, "hud_template.html")

for p in (HERE, os.path.join(HERE, "..", "rights"), os.path.join(HERE, "..", "..", "kernel")):
    if p not in sys.path:
        sys.path.insert(0, p)

import accounts as ac  # noqa: E402
import rights as rt  # noqa: E402


def read_looks(rows_dir=None):
    path = os.path.join(rows_dir or ROWS, "hud-looks.csv")
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def demo_hud_world():
    """Build the accounts demo world plus live pending role-admin edges and realistic sign-in receipts."""
    conn = ac.demo()
    # Realistic sign-in receipts (approved OIDC, passkey, service_key, suspended SAML refusal, unknown identity refusal)
    for idx, (iss, sub, ts) in enumerate((
        ("https://login.heronwood.example", "8f3a-alice", "2026-12-12T05:10Z"),
        ("https://login.heronwood.example", "passkey-sam-01", "2026-12-12T05:15Z"),
        ("derpybase-host", "savant-key-01", "2026-12-12T05:20Z"),
        ("urn:contractor-idp.example", "frank@contractor.example", "2026-12-12T05:25Z"),
        ("https://login.heronwood.example", "unknown-guest", "2026-12-12T05:30Z"),
    )):
        ac.sign_in(conn, iss, sub, ts, on="2026-12-12")
    # Pending role admin states so all three states (approved, waiting to be added, waiting to end) are visible
    ac.add_member(conn, "user:bob", "grp:east-analysts", "user:pat", "2026-12-12T05:40Z")
    ac.end_member(conn, "edge:member-erin-care-managers", "user:pat", "2026-12-12T05:45Z", "2026-12-31")
    return conn, "user:dana", "2026-12-12T06:00Z", "2026-12-12"


def collect_hud_data(conn, asker, at, on, kind="claim", rows_dir=None):
    """Collect role_admin, what_if (every principal x group), rights_audit, and P44 look rows."""
    snap = rt.Rights(conn, known_at=at, on=on)
    accts = ac.Accounts(conn, known_at=at, on=on)
    roles = ac.role_admin(conn, at, on)
    audit = ac.rights_audit(conn, asker, at)
    looks = read_looks(rows_dir)

    # Index latest audit provenance per entity for hover metadata
    prov = {}
    for ch in audit["changes"]:
        e = ch["entity"]
        prov[e] = {
            "when": ch["when"],
            "state": ch["state"],
            "proposed_by": ch["proposed_by"],
            "decided_by": ch["decided_by"],
            "valid_to": ch["valid_to"],
        }

    # Principals (users, agents, services) and groups
    acct_by_principal = {}
    for aid, ad in accts.accounts().items():
        if ad.get("acct.principal"):
            acct_by_principal[ad["acct.principal"]] = {
                "account": aid,
                "status": ad.get("acct.status") or "unknown",
                "label": ad.get("acct.label") or aid,
            }

    principals = []
    groups = []
    for e, d in sorted(snap.ents.items()):
        knd = snap.kind(e)
        if knd in ("user", "agent", "service"):
            vis_rows = sorted(row_id for row_id, vd in snap.visible(e, kind).items() if vd["visible"])
            attrs = sorted({a for row in snap.data.get(kind, {}).values() for a in row if not a.startswith("_")})
            cols = {a: snap.column(e, kind, a)["treatment"] for a in attrs}
            pairs = sorted({(g.get("capability"), g.get("object")) for _, g in snap._grant_items})
            caps = []
            cap_grants = {}
            for cap_name, obj_name in pairs:
                res = snap.can(e, cap_name, obj_name)
                if not res["allowed"]:
                    continue
                cap_key = "%s on %s" % (cap_name, obj_name)
                caps.append(cap_key)
                grant_entries = []
                for gid in res["by"]:
                    g_row = None
                    for item_id, item_d in snap._grant_items:
                        if (item_id == gid and item_d.get("effect") == "allow"
                                and item_d.get("capability") == cap_name
                                and item_d.get("object") == res["level"]
                                and snap._counts(item_d, "allow")):
                            g_row = item_d
                            break
                    if g_row is None:
                        g_row = snap.grants.get(gid) or {}
                    gp = g_row.get("principal")
                    if gp == e:
                        skind = "direct"
                    elif gp and snap.kind(gp) == "group":
                        skind = "group"
                    elif gp == "*":
                        skind = "everyone"
                    else:
                        skind = "unknown"
                    grant_entries.append({
                        "grant": gid,
                        "principal": gp,
                        "source_kind": skind,
                        "level": res["level"],
                    })
                cap_grants[cap_key] = grant_entries
            caps.sort()
            ai = acct_by_principal.get(e) or {}
            principals.append({
                "id": e,
                "kind": knd,
                "label": d.get("label") or e,
                "login": d.get("login") or "",
                "account": ai.get("account") or "",
                "account_status": ai.get("status") or "no account",
                "groups": sorted(snap.groups(e)),
                "visible_count": len(vis_rows),
                "visible_ids": vis_rows,
                "columns": cols,
                "capabilities": caps,
                "capability_grants": cap_grants,
                "provenance": prov.get(ai.get("account") or e) or {},
            })
        elif knd == "group":
            members = roles.get(e, [])
            groups.append({
                "id": e,
                "label": d.get("label") or e,
                "members": members,
                "provenance": prov.get(e) or {},
            })

    # Pre-compute real accounts.what_if() results for every principal x group (join or leave)
    # Every result is produced by accounts.what_if() with written=False and zero leaked claim values.
    group_ids = [g["id"] for g in groups]
    what_if_matrix = {}
    for p in principals:
        pid = p["id"]
        direct_groups = {
            ed.get("to") for ed in snap.edges
            if ed.get("kind") == "member_of" and ed.get("from") == pid and ed.get("_approved")
        }
        p_map = {}
        for gid in group_ids:
            if gid in direct_groups:
                w = ac.what_if(conn, asker, pid, at, on, leave=[gid], kind=kind)
                p_map["leave:" + gid] = w
            else:
                w = ac.what_if(conn, asker, pid, at, on, join=[gid], kind=kind)
                p_map["join:" + gid] = w
        what_if_matrix[pid] = p_map

    # Re-fetch audit AFTER what_if? No — what_if writes only whatif:* receipts and never mutates store rows,
    # keeping audit['changes'] clean and matching the pre-simulation snapshot.
    all_caps = sorted({c for p in principals for c in p["capabilities"]})
    total_data_rows = len(snap.data.get(kind, {}))

    # Map every audited entity (edge:*, grant:*, acct:*, signin:*, link:*, rule:*, col:*, ent:*) to graph node IDs
    hist_attrs = {}
    for ch in audit["changes"]:
        ent = ch["entity"]
        attr = ch["attr"]
        key = attr[7:] if attr.startswith("rights.") else attr
        hist_attrs.setdefault(ent, {})[key] = ch["value"]
    for ent, d in snap.ents.items():
        if ent in hist_attrs or ent.startswith(ac.AUDIT_PREFIXES):
            merged = dict(hist_attrs.get(ent, {}))
            for k_, v_ in d.items():
                if not k_.startswith("_"):
                    merged[k_] = v_
            hist_attrs[ent] = merged

    acct_principal_map = {
        aid: ad.get("acct.principal")
        for aid, ad in accts.accounts().items()
        if ad.get("acct.principal")
    }
    for ent, attrs in hist_attrs.items():
        if ent.startswith("acct:") and attrs.get("acct.principal") and ent not in acct_principal_map:
            acct_principal_map[ent] = attrs["acct.principal"]

    node_ids = {p["id"] for p in principals} | {g["id"] for g in groups} | {"cap:" + c for c in all_caps}
    audit_targets = {}
    for ent in sorted({ch["entity"] for ch in audit["changes"]}):
        attrs = hist_attrs.get(ent, {})
        hits = []
        if ent in node_ids:
            hits.append(ent)
        if ent.startswith("edge:"):
            for end in (attrs.get("from"), attrs.get("to")):
                if end in node_ids:
                    hits.append(end)
        elif ent.startswith("grant:"):
            gp = attrs.get("principal")
            if gp in node_ids:
                hits.append(gp)
            if attrs.get("capability") and attrs.get("object"):
                cid = "cap:%s on %s" % (attrs["capability"], attrs["object"])
                if cid in node_ids:
                    hits.append(cid)
        elif ent.startswith("acct:"):
            ap = attrs.get("acct.principal")
            if ap in node_ids:
                hits.append(ap)
        elif ent.startswith(("signin:", "link:")):
            ap = acct_principal_map.get(attrs.get("acct.account"))
            if ap in node_ids:
                hits.append(ap)
        elif ent.startswith(("rule:", "col:", "ent:")):
            for fld in ("principal", "unless"):
                v = attrs.get(fld)
                if v in node_ids:
                    hits.append(v)
        dedup = list(dict.fromkeys(hits))
        if dedup:
            audit_targets[ent] = dedup

    return {
        "meta": {
            "asker": asker,
            "at": at,
            "on": on,
            "kind": kind,
            "total_data_rows": total_data_rows,
            "source_note": "Rows read directly from accounts.role_admin, accounts.what_if, accounts.rights_audit, and rows/hud-looks.csv",
        },
        "looks": looks,
        "principals": principals,
        "groups": groups,
        "role_admin": roles,
        "capabilities": all_caps,
        "what_if": what_if_matrix,
        "rights_audit": audit,
        "audit_targets": audit_targets,
    }


def _safe_json_for_script(obj):
    return (json.dumps(obj, separators=(",", ":"), sort_keys=True)
            .replace("&", "\\u0026")
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
            .replace("\u2028", "\\u2028")
            .replace("\u2029", "\\u2029"))


def build_hud_html(data, default_look="tactical-command"):
    """Render self-contained HUD HTML from collected rows and hud_template.html."""
    look_ids = {l["look_id"] for l in data.get("looks", [])}
    if default_look not in look_ids and look_ids:
        default_look = data["looks"][0]["look_id"]
    payload = dict(data, default_look=default_look)
    with open(TEMPLATE, encoding="utf-8") as f:
        tpl = f.read()
    blob = _safe_json_for_script(payload)
    return tpl.replace("/*HUD_DATA*/null", blob)


def write_hud(conn, asker, at, on, out_path, default_look="tactical-command", kind="claim"):
    data = collect_hud_data(conn, asker, at, on, kind=kind)
    html_text = build_hud_html(data, default_look=default_look)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html_text)
    return data, out_path


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the Accounts Game-HUD screen from rows")
    ap.add_argument("--out", default=os.path.join(HERE, "out", "accounts-hud.html"), help="Output HTML file path")
    ap.add_argument("--look", default="tactical-command", help="Default P44 look_id from rows/hud-looks.csv")
    ap.add_argument("--both", action="store_true", help="Write both P44 default looks into --out-dir")
    ap.add_argument("--out-dir", default=os.path.join(HERE, "out"), help="Output directory when using --both")
    a = ap.parse_args(argv)

    conn, asker, at, on = demo_hud_world()
    try:
        data = collect_hud_data(conn, asker, at, on)
        if a.both:
            os.makedirs(a.out_dir, exist_ok=True)
            for look in data["looks"]:
                lid = look["look_id"]
                p = os.path.join(a.out_dir, "accounts-hud-%s.html" % lid)
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(build_hud_html(data, default_look=lid))
                print("wrote %s (%s)" % (p, look["label"]))
        else:
            os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
            with open(a.out, "w", encoding="utf-8", newline="\n") as f:
                f.write(build_hud_html(data, default_look=a.look))
            print("wrote %s (look=%s, principals=%d, groups=%d, changes=%d, sign_ins=%d)" % (
                a.out, a.look, len(data["principals"]), len(data["groups"]),
                len(data["rights_audit"]["changes"]), len(data["rights_audit"]["sign_ins"])))
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
