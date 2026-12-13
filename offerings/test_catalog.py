#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Unit tests for offerings/catalog.py (clean repo + known-bad check for every rule O1-O10)."""
import csv
import os
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))

import sys

if HERE not in sys.path:
    sys.path.insert(0, HERE)
if os.path.join(HERE, "forks") not in sys.path:
    sys.path.insert(0, os.path.join(HERE, "forks"))

import catalog  # noqa: E402
import facets_comparison  # noqa: E402


def write_f(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def read_f(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def make_fixture(tmp):
    """Build a minimal self-contained repo copy for fast known-bad gate tests."""
    for d in ("kernel", "modules/alpha", "modules/bi-alpha", "apps/demo", "semantic-layer/ux/viz", "docs"):
        os.makedirs(os.path.join(tmp, d), exist_ok=True)
    write_f(os.path.join(tmp, "kernel", "k.py"), "# core\n")
    write_f(
        os.path.join(tmp, "modules", "alpha", "module.csv"),
        "key,value\nid,alpha\nkind,pack\nneeds,\n",
    )
    write_f(
        os.path.join(tmp, "modules", "bi-alpha", "module.csv"),
        "key,value\nid,bi-alpha\nkind,adapter\nneeds,tableau\n",
    )
    rdir = os.path.join(tmp, "offerings", "rows")
    os.makedirs(rdir, exist_ok=True)
    shutil.copyfile(os.path.join(HERE, "rows", "rules.csv"), os.path.join(rdir, "rules.csv"))
    write_f(
        os.path.join(rdir, "offerings.csv"),
        "id,order,name,kind,audience,install_mode,readme,pitch,boundary_rule\n"
        "core,1,Core,substrate,everyone,always-on,core.md,Core pitch,Core rule\n"
        "studio,2,Studio,offering,analysts,optional-bundle,studio.md,Studio pitch,Studio rule\n"
        "workshop,3,Workshop,internal,maintainers,never-installed,,Workshop pitch,Workshop rule\n",
    )
    write_f(
        os.path.join(tmp, "README.md"),
        "# Root README\n\nMain front page with a link to [offerings catalog](offerings/README.md).\n",
    )
    write_f(
        os.path.join(rdir, "nav.csv"),
        "order,id,label,file,offering_id,max_prose_words,tagline\n"
        "0,home,Home,../README.md,,0,Main root README\n"
        "1,offerings,Offerings,README.md,,80,Offerings index tag\n"
        "2,core,Core,core.md,core,80,Core tag\n"
        "3,studio,Studio,studio.md,studio,80,Studio tag\n",
    )
    write_f(
        os.path.join(rdir, "components.csv"),
        "id,title,primary_offering,layer,kind,status,current_path,proposed_path,extra_paths,needs,one_line,relocate_note\n"
        "k,Kernel,core,kernel,core,shipped,kernel/k.py,kernel/k.py,kernel/,,Kernel store,\n"
        "viz-core,Viz Core,core,universal-kit,core,shipped,semantic-layer/ux/viz/,semantic-layer/ux/viz/,semantic-layer/,,Viz kit,\n"
        "offerings-cat,Catalog,core,universal-kit,content,shipped,offerings/,offerings/,,,Catalog rows,\n"
        "alpha,Alpha Pack,studio,ux,pack,shipped,modules/alpha/,modules/alpha/,,,Alpha pack,\n"
        "bi-alpha,BI Alpha,studio,bi-compat,adapter,shipped,modules/bi-alpha/,modules/bi-alpha/,,tableau,BI adapter,\n"
        "demo-app,Demo App,studio,apps,pack,shipped,apps/demo/,apps/demo/,,,Demo app,\n"
        "docs-meta,Docs,workshop,meta,content,shipped,docs/,docs/,,,Internal docs,\n",
    )
    write_f(
        os.path.join(rdir, "bundles.csv"),
        "component_id,offering_id,role,why\n"
        "viz-core,studio,foundation,Studio draws with viz-core.\n",
    )
    for fname, body in (
        (
            "README.md",
            "<!-- catalog:nav:start -->\n<!-- catalog:nav:end -->\n\n# Home\n\n"
            "Short intro with [Core](core.md).\n\n<!-- catalog:doorways:start -->\n<!-- catalog:doorways:end -->\n",
        ),
        (
            "core.md",
            "<!-- catalog:nav:start -->\n<!-- catalog:nav:end -->\n\n# Core\n\n"
            "Short core page.\n\n<!-- catalog:table:start -->\n<!-- catalog:table:end -->\n",
        ),
        (
            "studio.md",
            "<!-- catalog:nav:start -->\n<!-- catalog:nav:end -->\n\n# Studio\n\n"
            "Short studio page.\n\n<!-- catalog:table:start -->\n<!-- catalog:table:end -->\n",
        ),
    ):
        write_f(os.path.join(tmp, "offerings", fname), body)
    catalog.build_catalog(tmp)


def edit_csv(path, fn):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        fields = r.fieldnames
        rows = list(r)
    rows = fn(rows)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


class TestCatalogLive(unittest.TestCase):
    def test_live_repo_clean(self):
        findings = catalog.check_catalog(REPO)
        self.assertEqual(findings, [], "Live catalog check failed: %r" % (findings,))

    def test_live_facets_comparison(self):
        res = facets_comparison.compare(REPO)
        self.assertGreaterEqual(res["user_components"], 50)
        self.assertEqual(res["one_home_many_bundles"]["ambiguous_owners"], 0)
        self.assertGreater(res["pure_capability_facets"]["ambiguous_owners"], 15)
        self.assertGreater(res["pure_capability_facets"]["card_bloat_ratio"], 1.3)


class TestCatalogGates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="derpy-offerings-test-")
        make_fixture(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def rule_ids(self):
        return {r[0] for r in catalog.check_catalog(self.tmp)}

    def test_fixture_clean(self):
        self.assertEqual(catalog.check_catalog(self.tmp), [])

    def test_O1_unlisted_module(self):
        os.makedirs(os.path.join(self.tmp, "modules", "orphan"))
        self.assertIn("O1", self.rule_ids())

    def test_O2_unlisted_top_level_and_app(self):
        os.makedirs(os.path.join(self.tmp, "stray-dir"))
        self.assertIn("O2", self.rule_ids())
        shutil.rmtree(os.path.join(self.tmp, "stray-dir"))
        os.makedirs(os.path.join(self.tmp, "apps", "stray-app"))
        self.assertIn("O2", self.rule_ids())

    def test_O3_missing_shipped_path(self):
        os.remove(os.path.join(self.tmp, "kernel", "k.py"))
        self.assertIn("O3", self.rule_ids())

    def test_O4_core_external_needs_or_bad_kind(self):
        p = os.path.join(self.tmp, "offerings", "rows", "components.csv")
        edit_csv(p, lambda rows: [dict(r, needs="postgres") if r["id"] == "k" else r for r in rows])
        self.assertIn("O4", self.rule_ids())

    def test_O4_core_pack_refused(self):
        p = os.path.join(self.tmp, "offerings", "rows", "components.csv")
        edit_csv(p, lambda rows: [dict(r, kind="pack") if r["id"] == "k" else r for r in rows])
        self.assertIn("O4", self.rule_ids())

    def test_O5_viz_bi_split(self):
        p = os.path.join(self.tmp, "offerings", "rows", "components.csv")
        edit_csv(p, lambda rows: [dict(r, primary_offering="studio") if r["id"] == "viz-core" else r for r in rows])
        self.assertIn("O5", self.rule_ids())

    def test_O5_bi_outside_studio(self):
        p = os.path.join(self.tmp, "offerings", "rows", "components.csv")
        edit_csv(p, lambda rows: [dict(r, primary_offering="core", needs="") if r["id"] == "bi-alpha" else r for r in rows])
        self.assertIn("O5", self.rule_ids())

    def test_O6_self_bundle_workshop_and_core_inward(self):
        bp = os.path.join(self.tmp, "offerings", "rows", "bundles.csv")
        edit_csv(bp, lambda rows: rows + [{"component_id": "alpha", "offering_id": "studio", "role": "x", "why": "dup"}])
        self.assertIn("O6", self.rule_ids())

        edit_csv(bp, lambda rows: [{"component_id": "docs-meta", "offering_id": "studio", "role": "x", "why": "bad"}])
        self.assertIn("O6", self.rule_ids())

        edit_csv(bp, lambda rows: [{"component_id": "alpha", "offering_id": "core", "role": "x", "why": "bad"}])
        self.assertIn("O6", self.rule_ids())

        edit_csv(bp, lambda rows: [{"component_id": "viz-core", "offering_id": "studio", "role": "foundation", "why": ""}])
        self.assertIn("O6", self.rule_ids())

    def test_O6_duplicate_primary_path_and_extra_alias(self):
        cp = os.path.join(self.tmp, "offerings", "rows", "components.csv")
        # Exact duplicate current_path under a second component id and offering (with trailing-slash / ./ normalization).
        edit_csv(
            cp,
            lambda rows: rows
            + [
                dict(
                    next(r for r in rows if r["id"] == "viz-core"),
                    id="second-viz-home",
                    primary_offering="studio",
                    current_path="./semantic-layer/ux/viz",
                    extra_paths="",
                )
            ],
        )
        findings = [f for f in catalog.check_catalog(self.tmp) if f[0] == "O6"]
        self.assertTrue(any("second-viz-home" in f[2] and "viz-core" in f[2] for f in findings), findings)

        # Duplicate via extra_paths alias onto another component's current_path.
        edit_csv(
            cp,
            lambda rows: [
                dict(r, extra_paths="modules/alpha") if r["id"] == "demo-app" else r
                for r in rows
                if r["id"] != "second-viz-home"
            ],
        )
        findings = [f for f in catalog.check_catalog(self.tmp) if f[0] == "O6"]
        self.assertTrue(any("demo-app" in f[2] and "alpha" in f[2] for f in findings), findings)

        # Intentional parent-directory inventory row (semantic-layer/ on viz-core) remains clean alongside a sibling child path.
        edit_csv(
            cp,
            lambda rows: [dict(r, extra_paths="") if r["id"] == "demo-app" else r for r in rows],
        )
        self.assertEqual([f for f in catalog.check_catalog(self.tmp) if f[0] == "O6"], [])

    def test_O7_manifest_mismatch_and_adapter_needs(self):
        p = os.path.join(self.tmp, "offerings", "rows", "components.csv")
        edit_csv(p, lambda rows: [dict(r, kind="adapter", needs="x") if r["id"] == "alpha" else r for r in rows])
        self.assertIn("O7", self.rule_ids())

        edit_csv(p, lambda rows: [dict(r, kind="pack", needs="") if r["id"] == "alpha" else (dict(r, needs="") if r["id"] == "bi-alpha" else r) for r in rows])
        self.assertIn("O7", self.rule_ids())

    def test_O8_broken_link_and_missing_nav(self):
        sp = os.path.join(self.tmp, "offerings", "studio.md")
        txt = read_f(sp)
        write_f(sp, txt + "\nSee [nowhere](../does-not-exist.md).\n")
        self.assertIn("O8", self.rule_ids())

    def test_O8_root_readme_link_back_and_untouched_by_build(self):
        rp = os.path.join(self.tmp, "README.md")
        orig = read_f(rp)
        # build_catalog must never overwrite the main root README.md
        catalog.build_catalog(self.tmp)
        self.assertEqual(read_f(rp), orig)
        # Removing the link from root README to offerings/README.md must fail O8
        write_f(rp, "# Root README\n\nNo link to the offerings catalog.\n")
        findings = [f for f in catalog.check_catalog(self.tmp) if f[0] == "O8"]
        self.assertTrue(any("offerings/README.md" in f[2] for f in findings), findings)

    def test_O9_prose_budget(self):
        sp = os.path.join(self.tmp, "offerings", "studio.md")
        txt = read_f(sp)
        write_f(sp, txt + "\n" + ("word " * 95) + "\n")
        self.assertIn("O9", self.rule_ids())

    def test_O10_stale_generated_view(self):
        vp = os.path.join(self.tmp, "offerings", "views", "venn-matrix.md")
        write_f(vp, "# stale\n")
        self.assertIn("O10", self.rule_ids())

    def test_malformed_csv_refused(self):
        cp = os.path.join(self.tmp, "offerings", "rows", "components.csv")
        with open(cp, "a", encoding="utf-8", newline="\n") as f:
            f.write("bad,row,with,too,few\n")
        with self.assertRaises(ValueError):
            catalog.check_catalog(self.tmp)


if __name__ == "__main__":
    unittest.main()
