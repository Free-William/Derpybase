#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Core + Offerings catalog: row-driven layout, Venn-bundle gate, and README renderer.

Everything that defines the reorg lives in rows under offerings/rows/:
  offerings.csv    Core, the five user offerings, and Workshop (internal-only)
  components.csv   Every module, core part, app, starter, and internal tool
  bundles.csv      Venn-diagram reuse edges ("One Home, Many Bundles")
  nav.csv          Top-bar web-page menu and per-page prose word budgets
  rules.csv        Automated gates O1-O10 as rows

Commands:
  python offerings/catalog.py check [--root DIR]     run gates O1-O10; exit 1 on error
  python offerings/catalog.py build [--root DIR]     refresh nav/table blocks and views/
  python offerings/catalog.py summary [--root DIR]   compact counts and Venn stats

Standard library only.
"""
import csv
import json
import os
import posixpath
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.normpath(os.path.join(HERE, ".."))

VALID_KINDS = {"core", "pack", "adapter", "workshop", "content"}
VALID_STATUS = {"shipped", "planned"}
VALID_RULE_KINDS = {
    "module_coverage",
    "top_level_coverage",
    "paths_exist",
    "core_two_part_gate",
    "viz_bi_split",
    "one_home_many_bundles",
    "manifest_alignment",
    "nav_and_links",
    "prose_budget",
    "generated_fresh",
}
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
BLOCK_RE = re.compile(
    r"(<!-- catalog:([a-z0-9_-]+):start -->\n).*?(<!-- catalog:\2:end -->)",
    re.S,
)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = []
        for idx, row in enumerate(reader, start=2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError("%s:%d: wrong column count (check CSV quoting)" % (path, idx))
            rows.append(row)
        return rows


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def load_catalog(root=DEFAULT_ROOT):
    rdir = os.path.join(root, "offerings", "rows")
    offerings = read_csv(os.path.join(rdir, "offerings.csv"))
    components = read_csv(os.path.join(rdir, "components.csv"))
    bundles = read_csv(os.path.join(rdir, "bundles.csv"))
    nav = read_csv(os.path.join(rdir, "nav.csv"))
    rules = read_csv(os.path.join(rdir, "rules.csv"))
    return {
        "offerings": sorted(offerings, key=lambda r: int(r["order"])),
        "components": components,
        "bundles": bundles,
        "nav": sorted(nav, key=lambda r: int(r["order"])),
        "rules": rules,
    }


def load_manifests(root):
    out = {}
    mdir = os.path.join(root, "modules")
    if not os.path.isdir(mdir):
        return out
    for name in sorted(os.listdir(mdir)):
        mpath = os.path.join(mdir, name, "module.csv")
        if os.path.isfile(mpath):
            kv = {}
            for r in read_csv(mpath):
                kv[r["key"]] = r["value"]
            out[name] = kv
    return out


def split_tokens(val):
    return [x for x in (val or "").split() if x]


def norm_rel_path(path):
    p = (path or "").strip().replace("\\", "/")
    if not p:
        return ""
    norm = posixpath.normpath(p).strip("/")
    return "" if norm == "." else norm


def md_path_link(path, label=None):
    target = "../" + path.lstrip("/")
    return "[%s](%s)" % (label or path, target)


def render_nav(nav_rows, active_id):
    parts = []
    for r in nav_rows:
        if r["id"] == active_id:
            parts.append("**%s**" % r["label"])
        else:
            parts.append("[%s](%s)" % (r["label"], r["file"]))
    return "<!-- Drawn from offerings/rows/nav.csv by offerings/catalog.py. -->\n" + " · ".join(parts)


def render_doorways(cat):
    by_off = {}
    for c in cat["components"]:
        by_off.setdefault(c["primary_offering"], []).append(c)
    bun_to = {}
    for b in cat["bundles"]:
        bun_to.setdefault(b["offering_id"], []).append(b)
    lines = [
        "<!-- Drawn from offerings/rows/offerings.csv, components.csv and bundles.csv. -->",
        "| Doorway | Pitch | Owned | Bundled in | Page |",
        "|---|---|---:|---:|---|",
    ]
    for o in cat["offerings"]:
        if o["kind"] == "internal":
            continue
        oid = o["id"]
        owned = len(by_off.get(oid, []))
        bundled = len(bun_to.get(oid, []))
        page = "[%s](%s)" % (o["name"], o["readme"]) if o["readme"] else "-"
        lines.append("| **%s** | %s | %d | %d | %s |" % (o["name"], o["pitch"], owned, bundled, page))
    return "\n".join(lines)


def render_offering_table(cat, offering_id):
    comps = [c for c in cat["components"] if c["primary_offering"] == offering_id]
    by_id = {c["id"]: c for c in cat["components"]}
    off_name = {o["id"]: o["name"] for o in cat["offerings"]}
    lines = [
        "<!-- Drawn from offerings/rows/components.csv and bundles.csv. -->",
        "| Component | Kind | Status | Where today | What it does |",
        "|---|---|---|---|---|",
    ]
    for c in comps:
        where = md_path_link(c["current_path"], "`%s`" % c["current_path"])
        if c["proposed_path"] and c["proposed_path"] != c["current_path"]:
            where += " -> `%s`" % c["proposed_path"]
        lines.append(
            "| **%s** (`%s`) | %s | %s | %s | %s |"
            % (c["title"], c["id"], c["kind"], c["status"], where, c["one_line"])
        )
    bundled = [b for b in cat["bundles"] if b["offering_id"] == offering_id]
    if bundled:
        lines.append("")
        lines.append("### Also bundled here (owned elsewhere)")
        lines.append("")
        lines.append("| Component | Primary home | Role | Why bundled |")
        lines.append("|---|---|---|---|")
        for b in bundled:
            c = by_id[b["component_id"]]
            home_id = c["primary_offering"]
            home_off = next(o for o in cat["offerings"] if o["id"] == home_id)
            home_ref = "[%s](%s)" % (off_name[home_id], home_off["readme"]) if home_off["readme"] else off_name[home_id]
            lines.append("| **%s** (`%s`) | %s | %s | %s |" % (c["title"], c["id"], home_ref, b["role"], b["why"]))
    return "\n".join(lines)


def render_receipts_table(cat):
    relocs = [c for c in cat["components"] if c["relocate_note"]]
    lines = [
        "<!-- Drawn from offerings/rows/components.csv (relocations & planned items). -->",
        "| Component | Primary home | Status | Path today -> proposed | Note |",
        "|---|---|---|---|---|",
    ]
    for c in relocs:
        where = "`%s` -> `%s`" % (c["current_path"], c["proposed_path"])
        lines.append(
            "| **%s** (`%s`) | %s | %s | %s | %s |"
            % (c["title"], c["id"], c["primary_offering"], c["status"], where, c["relocate_note"])
        )
    return "\n".join(lines)


def render_venn_matrix(cat):
    user_offs = [o for o in cat["offerings"] if o["kind"] != "internal"]
    off_ids = [o["id"] for o in user_offs]
    bun_map = {}
    for b in cat["bundles"]:
        bun_map[(b["component_id"], b["offering_id"])] = b["role"]
    lines = [
        "# Offerings Venn Matrix (generated)",
        "",
        "Generated from `offerings/rows/{offerings,components,bundles}.csv` by `offerings/catalog.py build`.",
        "Legend: **HOME** = single owning offering; `foundation` / `integration` / `optional-panel` / `companion` / `demo` = bundled by reference.",
        "",
        "| Component | " + " | ".join(o["name"] for o in user_offs) + " |",
        "|---|" + "|".join("---" for _ in user_offs) + "|",
    ]
    for c in cat["components"]:
        if c["primary_offering"] == "workshop":
            continue
        cells = []
        for oid in off_ids:
            if c["primary_offering"] == oid:
                cells.append("**HOME**")
            elif (c["id"], oid) in bun_map:
                cells.append(bun_map[(c["id"], oid)])
            else:
                cells.append("")
        lines.append("| `%s` | %s |" % (c["id"], " | ".join(cells)))
    lines.append("")
    return "\n".join(lines)


def render_block(cat, nav_row, block_name):
    if block_name == "nav":
        return render_nav(cat["nav"], nav_row["id"])
    if block_name == "doorways":
        return render_doorways(cat)
    if block_name == "table" and nav_row["offering_id"]:
        return render_offering_table(cat, nav_row["offering_id"])
    if block_name == "receipts":
        return render_receipts_table(cat)
    return None


def apply_blocks(text, cat, nav_row):
    def repl(m):
        name = m.group(2)
        body = render_block(cat, nav_row, name)
        if body is None:
            return m.group(0)
        return m.group(1) + body + "\n" + m.group(3)

    return BLOCK_RE.sub(repl, text)


def count_prose_words(text):
    stripped = BLOCK_RE.sub("", text)
    stripped = re.sub(r"```.*?```", "", stripped, flags=re.S)
    stripped = re.sub(r"<[^>]+>", " ", stripped)
    lines = [ln for ln in stripped.splitlines() if not ln.lstrip().startswith("|")]
    body = "\n".join(lines)
    body = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", body)
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'_-]*", body))


def check_catalog(root=DEFAULT_ROOT):
    cat = load_catalog(root)
    findings = []
    rule_ids = set()
    rules_by_kind = {}
    for r in cat["rules"]:
        if r["id"] in rule_ids:
            findings.append(("R0", "error", "rules.csv: duplicate rule id %s" % r["id"]))
        if r["kind"] not in VALID_RULE_KINDS:
            findings.append(("R0", "error", "rules.csv: unknown kind %r on %s" % (r["kind"], r["id"])))
        rule_ids.add(r["id"])
        rules_by_kind[r["kind"]] = r

    def add(kind, msg):
        r = rules_by_kind.get(kind)
        if not r:
            return
        findings.append((r["id"], r["severity"], msg))

    off_by_id = {o["id"]: o for o in cat["offerings"]}
    comp_by_id = {}
    for c in cat["components"]:
        cid = c["id"]
        if cid in comp_by_id:
            add("one_home_many_bundles", "duplicate component id %r" % cid)
        comp_by_id[cid] = c

    # O1: every modules/<dir> is covered
    if "module_coverage" in rules_by_kind:
        mdir = os.path.join(root, "modules")
        covered_mods = set()
        for c in cat["components"]:
            for p in [c["current_path"]] + split_tokens(c.get("extra_paths")):
                parts = p.strip("/").split("/")
                if len(parts) >= 2 and parts[0] == "modules":
                    covered_mods.add(parts[1])
        if os.path.isdir(mdir):
            for name in sorted(os.listdir(mdir)):
                if os.path.isdir(os.path.join(mdir, name)) and name not in covered_mods:
                    add("module_coverage", "modules/%s/ is not listed in components.csv" % name)

    # O2: every tracked top-level dir and apps/* dir is covered
    if "top_level_coverage" in rules_by_kind:
        covered_top = set()
        covered_apps = set()
        for c in cat["components"]:
            for p in [c["current_path"]] + split_tokens(c.get("extra_paths")):
                parts = p.strip("/").split("/")
                if parts and parts[0]:
                    covered_top.add(parts[0])
                if len(parts) >= 2 and parts[0] == "apps":
                    covered_apps.add(parts[1])
        skip_top = {".git", "__pycache__"}
        for name in sorted(os.listdir(root)):
            full = os.path.join(root, name)
            if os.path.isdir(full) and name not in skip_top and name not in covered_top:
                add("top_level_coverage", "top-level directory %s/ is not covered by components.csv" % name)
        adir = os.path.join(root, "apps")
        if os.path.isdir(adir):
            for name in sorted(os.listdir(adir)):
                if os.path.isdir(os.path.join(adir, name)) and name not in covered_apps:
                    add("top_level_coverage", "apps/%s/ is not covered by components.csv" % name)

    # O3: shipped paths exist on disk
    if "paths_exist" in rules_by_kind:
        for c in cat["components"]:
            if c["status"] != "planned":
                for p in [c["current_path"]] + split_tokens(c.get("extra_paths")):
                    if not os.path.exists(os.path.join(root, p)):
                        add("paths_exist", "%s: path %r does not exist" % (c["id"], p))

    # O4: Core two-part gate
    if "core_two_part_gate" in rules_by_kind:
        for c in cat["components"]:
            if c["primary_offering"] == "core":
                if split_tokens(c["needs"]):
                    add("core_two_part_gate", "core component %r declares external needs %r" % (c["id"], c["needs"]))
                if c["kind"] not in ("core", "content"):
                    add("core_two_part_gate", "core component %r has kind %r (must be core or content)" % (c["id"], c["kind"]))

    # O5: Viz/BI split (Will's rule)
    if "viz_bi_split" in rules_by_kind:
        vc = comp_by_id.get("viz-core")
        if not vc or vc["primary_offering"] != "core" or vc["layer"] != "universal-kit" or split_tokens(vc["needs"]):
            add("viz_bi_split", "viz-core must be in core (layer universal-kit) with no external needs")
        for c in cat["components"]:
            cid = c["id"]
            if (cid.startswith("bi-") or cid.startswith("pbi-")) and c["kind"] != "workshop":
                if c["primary_offering"] != "studio":
                    add("viz_bi_split", "BI compatibility component %r must have primary_offering=studio (not %r)" % (cid, c["primary_offering"]))

    # O6: One Home, Many Bundles
    if "one_home_many_bundles" in rules_by_kind:
        path_owners = {}
        for c in cat["components"]:
            cid = c["id"]
            if c["primary_offering"] not in off_by_id:
                add("one_home_many_bundles", "%s: unknown primary_offering %r" % (cid, c["primary_offering"]))
            if c["kind"] not in VALID_KINDS:
                add("one_home_many_bundles", "%s: unknown kind %r" % (cid, c["kind"]))
            if c["status"] not in VALID_STATUS:
                add("one_home_many_bundles", "%s: unknown status %r" % (cid, c["status"]))
            owned_fields = [("current_path", c["current_path"])] + [
                ("extra_paths", p) for p in split_tokens(c.get("extra_paths"))
            ]
            for field, raw_path in owned_fields:
                norm = norm_rel_path(raw_path)
                if not norm:
                    if field == "current_path":
                        add("one_home_many_bundles", "%s: empty current_path" % cid)
                    continue
                if norm in path_owners and path_owners[norm][0] != cid:
                    prev_id, prev_off, prev_field = path_owners[norm]
                    add(
                        "one_home_many_bundles",
                        "components.csv: path %r claimed by %r (%s, %s) and already owned by %r (%s, %s)"
                        % (norm, cid, c["primary_offering"], field, prev_id, prev_off, prev_field),
                    )
                else:
                    path_owners.setdefault(norm, (cid, c["primary_offering"], field))
        seen_edges = set()
        for b in cat["bundles"]:
            cid, oid = b["component_id"], b["offering_id"]
            if cid not in comp_by_id:
                add("one_home_many_bundles", "bundles.csv: unknown component_id %r" % cid)
                continue
            if oid not in off_by_id:
                add("one_home_many_bundles", "bundles.csv: unknown offering_id %r" % oid)
                continue
            c = comp_by_id[cid]
            if oid == c["primary_offering"]:
                add("one_home_many_bundles", "bundles.csv: %s self-bundles into primary home %s" % (cid, oid))
            if (cid, oid) in seen_edges:
                add("one_home_many_bundles", "bundles.csv: duplicate edge %s -> %s" % (cid, oid))
            seen_edges.add((cid, oid))
            if not (b["why"] or "").strip():
                add("one_home_many_bundles", "bundles.csv: edge %s -> %s has empty why" % (cid, oid))
            if c["primary_offering"] == "workshop" and oid != "workshop":
                add("one_home_many_bundles", "bundles.csv: workshop component %s bundled into user offering %s" % (cid, oid))
            if oid == "core":
                add("one_home_many_bundles", "bundles.csv: core may not bundle offering component %s" % cid)

    # O7: manifest alignment
    if "manifest_alignment" in rules_by_kind:
        manifests = load_manifests(root)
        for c in cat["components"]:
            if c["kind"] == "adapter" and not split_tokens(c["needs"]):
                add("manifest_alignment", "adapter %r must declare non-empty needs" % c["id"])
            if c["kind"] == "pack" and split_tokens(c["needs"]):
                add("manifest_alignment", "pack %r declares external needs %r" % (c["id"], c["needs"]))
            parts = c["current_path"].strip("/").split("/")
            if len(parts) == 2 and parts[0] == "modules" and c["current_path"].endswith("/"):
                mid = parts[1]
                if mid in manifests and manifests[mid].get("kind") != c["kind"]:
                    add(
                        "manifest_alignment",
                        "%s: kind %r disagrees with modules/%s/module.csv (%r)"
                        % (c["id"], c["kind"], mid, manifests[mid].get("kind")),
                    )

    # O8, O9, O10: nav, links, prose budget, generated freshness
    odir = os.path.join(root, "offerings")
    for nr in cat["nav"]:
        fpath = os.path.normpath(os.path.join(odir, nr["file"]))
        if not os.path.isfile(fpath):
            add("nav_and_links", "nav page %s is missing" % nr["file"])
            continue
        text = read_text(fpath)
        if nr["file"].startswith("../"):
            if "nav_and_links" in rules_by_kind:
                links = {m.group(1).split("#", 1)[0].split("?", 1)[0] for m in LINK_RE.finditer(text)}
                if "offerings/README.md" not in links:
                    add("nav_and_links", "%s: root page must link to offerings/README.md" % nr["file"])
            continue
        if "nav_and_links" in rules_by_kind:
            expected_nav = "<!-- catalog:nav:start -->\n%s\n<!-- catalog:nav:end -->" % render_nav(cat["nav"], nr["id"])
            if expected_nav not in text:
                add("nav_and_links", "%s: missing or stale top-bar nav block" % nr["file"])
            for m in LINK_RE.finditer(text):
                raw = m.group(1)
                if raw.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                rel_target = raw.split("#", 1)[0].split("?", 1)[0]
                if not rel_target:
                    continue
                resolved = os.path.normpath(os.path.join(os.path.dirname(fpath), rel_target))
                if not os.path.exists(resolved):
                    add("nav_and_links", "%s: broken relative link %r" % (nr["file"], raw))
        if "prose_budget" in rules_by_kind:
            budget = int(nr["max_prose_words"])
            words = count_prose_words(text)
            if words > budget:
                add("prose_budget", "%s: %d prose words exceeds budget %d" % (nr["file"], words, budget))
        if "generated_fresh" in rules_by_kind:
            expected = apply_blocks(text, cat, nr)
            if expected != text:
                add("generated_fresh", "%s: generated catalog block is stale (run catalog.py build)" % nr["file"])

    if "generated_fresh" in rules_by_kind:
        vpath = os.path.join(odir, "views", "venn-matrix.md")
        expected_venn = render_venn_matrix(cat)
        if not os.path.isfile(vpath) or read_text(vpath) != expected_venn:
            add("generated_fresh", "views/venn-matrix.md is missing or stale (run catalog.py build)")

    return findings


def build_catalog(root=DEFAULT_ROOT):
    cat = load_catalog(root)
    odir = os.path.join(root, "offerings")
    updated = []
    for nr in cat["nav"]:
        if nr["file"].startswith("../"):
            continue
        fpath = os.path.join(odir, nr["file"])
        if os.path.isfile(fpath):
            orig = read_text(fpath)
            new = apply_blocks(orig, cat, nr)
            if new != orig:
                write_text(fpath, new)
                updated.append(nr["file"])
    vpath = os.path.join(odir, "views", "venn-matrix.md")
    write_text(vpath, render_venn_matrix(cat))
    jpath = os.path.join(odir, "views", "catalog.json")
    write_text(jpath, json.dumps(cat, indent=2, sort_keys=True) + "\n")
    return updated


def print_summary(root=DEFAULT_ROOT):
    cat = load_catalog(root)
    by_off = {}
    for c in cat["components"]:
        by_off.setdefault(c["primary_offering"], []).append(c)
    bun_by_comp = {}
    for b in cat["bundles"]:
        bun_by_comp.setdefault(b["component_id"], []).append(b["offering_id"])
    multi = sum(1 for c in cat["components"] if c["id"] in bun_by_comp)
    relocs = sum(1 for c in cat["components"] if c["relocate_note"])
    print(
        "offerings catalog: %d offerings (%d user + core + workshop), %d components (%d shipped, %d planned), "
        "%d bundle edges (%d multi-offering components), %d relocation/roadmap notes"
        % (
            len(cat["offerings"]),
            sum(1 for o in cat["offerings"] if o["kind"] == "offering"),
            len(cat["components"]),
            sum(1 for c in cat["components"] if c["status"] == "shipped"),
            sum(1 for c in cat["components"] if c["status"] == "planned"),
            len(cat["bundles"]),
            multi,
            relocs,
        )
    )
    for o in cat["offerings"]:
        oid = o["id"]
        owned = len(by_off.get(oid, []))
        bundled = sum(1 for b in cat["bundles"] if b["offering_id"] == oid)
        print("  %-16s owned=%2d  bundled_in=%2d  (%s)" % (oid, owned, bundled, o["kind"]))


def main(argv):
    root = DEFAULT_ROOT
    args = list(argv)
    if "--root" in args:
        i = args.index("--root")
        root = os.path.abspath(args[i + 1])
        del args[i : i + 2]
    cmd = args[0] if args else "check"
    if cmd == "build":
        updated = build_catalog(root)
        print("built offerings views; updated %d page(s): %s" % (len(updated), ", ".join(updated) or "none"))
        return 0
    if cmd == "summary":
        print_summary(root)
        return 0
    if cmd == "check":
        findings = check_catalog(root)
        if findings:
            for rid, sev, msg in findings:
                print("  %-5s %-3s %s" % (sev.upper(), rid, msg))
            errs = sum(1 for _, sev, _ in findings if sev == "error")
            print("FAIL: %d error(s), %d total finding(s)" % (errs, len(findings)))
            return 1 if errs else 0
        cat = load_catalog(root)
        print(
            "ok: %d rules clean (%d offerings, %d components, %d bundle edges, %d nav pages)"
            % (len(cat["rules"]), len(cat["offerings"]), len(cat["components"]), len(cat["bundles"]), len(cat["nav"]))
        )
        return 0
    print("usage: catalog.py [check|build|summary] [--root DIR]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
