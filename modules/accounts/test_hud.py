#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for the Accounts Game-HUD (modules/accounts/hud.py, hud_template.html, rows/hud-looks.csv)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "..", "rights"), os.path.join(HERE, "..", "..", "kernel")):
    if p not in sys.path:
        sys.path.insert(0, p)

import accounts as ac  # noqa: E402
import derpybase_mini as k  # noqa: E402
import hud  # noqa: E402


class TestAccountsHud(unittest.TestCase):
    def setUp(self):
        self.conn, self.asker, self.at, self.on = hud.demo_hud_world()

    def tearDown(self):
        self.conn.close()

    def test_preview_preserves_transaction_and_receipts(self):
        before = self.conn.execute("SELECT count(*) FROM receipts").fetchone()
        self.conn.execute("BEGIN")
        hud.collect_hud_data(self.conn, self.asker, self.at, self.on)
        self.assertTrue(self.conn.in_transaction)
        self.assertEqual(before, self.conn.execute("SELECT count(*) FROM receipts").fetchone())

    def test_hud_data_matches_accounts_rows_and_leaks_zero_values(self):
        data = hud.collect_hud_data(self.conn, self.asker, self.at, self.on)
        live_roles = ac.role_admin(self.conn, self.at, self.on)
        live_audit = ac.rights_audit(self.conn, self.asker, self.at)

        self.assertEqual(data["role_admin"], live_roles)
        self.assertEqual(data["rights_audit"]["changes"], live_audit["changes"])
        self.assertEqual(data["rights_audit"]["sign_ins"], live_audit["sign_ins"])

        # All three role_admin states are represented in the demo HUD
        states = {m["state"] for ms in data["role_admin"].values() for m in ms}
        self.assertEqual(states, {"approved", "waiting to be added", "waiting to end"})

        # Both pass and refused sign-ins appear in the ticker
        si_results = {s["result"] for s in data["rights_audit"]["sign_ins"]}
        self.assertEqual(si_results, {"pass", "refused"})

        # Every What-If result matches accounts.what_if contract: written=False, no receipt, no claim values
        bob_east = data["what_if"]["user:bob"]["join:grp:east-analysts"]
        self.assertFalse(bob_east["written"])
        self.assertNotIn("receipt", bob_east)
        self.assertGreater(len(bob_east["rows_gained"]), 0)
        # Ensure zero claim diagnosis / amount values leaked into what_if payload
        whatif_blob = json.dumps(data["what_if"])
        self.assertNotIn("claim.dx", whatif_blob.replace('"claim.dx"', ""))
        for forbidden_val in ("E11.9", "I50.9", "J44.1"):
            self.assertNotIn(forbidden_val, whatif_blob)

    def test_known_bad_unauthorized_asker_refused(self):
        # user:alice holds neither audit_rights nor set_rights -> MUST be refused
        with self.assertRaises(k.Refusal):
            hud.collect_hud_data(self.conn, "user:alice", self.at, self.on)

    def test_p44_two_heavily_varied_looks_in_rows(self):
        looks = hud.read_looks()
        self.assertGreaterEqual(len(looks), 2)
        a, b = looks[0], looks[1]
        self.assertEqual(a["look_id"], "tactical-command")
        self.assertEqual(b["look_id"], "atelier-ledger")
        # Genuinely varied across theme, layout, right-hand tool chrome, canvas color, and display font
        for col in ("theme_mode", "layout_mode", "tool_chrome", "bg_canvas", "font_display"):
            self.assertNotEqual(a[col], b[col], "P44 looks must heavily vary on %s" % col)

    def test_hud01_every_capability_gets_a_place(self):
        # break-it HUD-01 (12-24): the layout took only the first ten capabilities, so an eleventh never showed
        html_text = hud.build_hud_html(hud.collect_hud_data(self.conn, self.asker, self.at, self.on),
                                       default_look="tactical-command")
        layout = re.search(r"function computePositions\(\) \{(.*?)\n  \}", html_text, re.S).group(1)
        self.assertRegex(layout, r"const C = DATA\.capabilities;")
        self.assertNotRegex(layout, r"capabilities\.slice\(")

    def test_html_build_u4_markers_xss_safety_and_js_syntax(self):
        data = hud.collect_hud_data(self.conn, self.asker, self.at, self.on)
        # Inject an adversarial XSS probe into a principal label to verify safe JSON escaping
        data["principals"][0]["label"] = "</script><script>alert('xss')</script>"
        html_text = hud.build_hud_html(data, default_look="tactical-command")
        self.assertIn("sim.readable_rows_gained", html_text)
        self.assertNotIn("sim.rows_gained", html_text)
        self.assertNotIn("sim.receipt", html_text)

        # Embedded script JSON must never contain raw </script>
        m_json = re.search(r'<script id="hud-data" type="application/json">(.*?)</script>', html_text, re.S)
        self.assertIsNotNone(m_json)
        self.assertNotIn("</script>", m_json.group(1))
        parsed = json.loads(m_json.group(1))
        self.assertEqual(parsed["principals"][0]["label"], "</script><script>alert('xss')</script>")

        # U4 gamer check & P44 markers present
        for marker in (
            "derpy_accounts_hud_muted",
            "AudioContext",
            "prefers-reduced-motion",
            "aria-live",
            "tool-rail",
            "conduit-sim-gain",
            "atelier-ledger",
            "tactical-command",
        ):
            self.assertIn(marker, html_text, "missing U4/P44 marker: %s" % marker)

        # Zero innerHTML usage anywhere in the HUD script
        scripts = re.findall(r"<script>(.*?)</script>", html_text, re.S)
        self.assertEqual(len(scripts), 1)
        self.assertNotIn("innerHTML", scripts[0])

        # Verify JavaScript syntax with node --check if node is available
        if shutil.which("node"):
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
                tf.write(scripts[0])
                js_path = tf.name
            try:
                r = subprocess.run(["node", "--check", js_path], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, "node --check failed: " + r.stderr)
            finally:
                os.unlink(js_path)

    def test_cli_builds_both_p44_looks(self):
        with tempfile.TemporaryDirectory() as td:
            rc = hud.main(["--both", "--out-dir", td])
            self.assertEqual(rc, 0)
            p1 = os.path.join(td, "accounts-hud-tactical-command.html")
            p2 = os.path.join(td, "accounts-hud-atelier-ledger.html")
            self.assertTrue(os.path.exists(p1))
            self.assertTrue(os.path.exists(p2))
            with open(p1, encoding="utf-8") as f1, open(p2, encoding="utf-8") as f2:
                self.assertIn('"default_look":"tactical-command"', f1.read())
                self.assertIn('"default_look":"atelier-ledger"', f2.read())

    def test_capability_grants_and_audit_targets_data_model(self):
        data = hud.collect_hud_data(self.conn, self.asker, self.at, self.on)
        by_id = {p["id"]: p for p in data["principals"]}

        # Pat and Sam hold set_rights on rights via direct grants, never via grp:all-staff or grp:admins
        self.assertEqual(
            by_id["user:pat"]["capability_grants"]["set_rights on rights"],
            [{"grant": "grant:pat-rights", "principal": "user:pat", "source_kind": "direct", "level": "rights"}],
        )
        self.assertEqual(
            by_id["user:sam"]["capability_grants"]["set_rights on rights"],
            [{"grant": "grant:sam-rights", "principal": "user:sam", "source_kind": "direct", "level": "rights"}],
        )

        # Dana holds audit_rights on rights via grp:auditors (not grp:all-staff)
        self.assertEqual(
            by_id["user:dana"]["capability_grants"]["audit_rights on rights"],
            [{"grant": "grant:auditors-audit", "principal": "grp:auditors", "source_kind": "group", "level": "rights"}],
        )

        # First and last audit entries map to real graph nodes
        changes = data["rights_audit"]["changes"]
        self.assertEqual(changes[0]["entity"], "grant:sam-rights")
        self.assertEqual(changes[-1]["entity"], "edge:member-erin-care-managers")
        self.assertEqual(
            set(data["audit_targets"]["grant:sam-rights"]),
            {"user:sam", "cap:set_rights on rights"},
        )
        self.assertEqual(
            set(data["audit_targets"]["edge:member-erin-care-managers"]),
            {"user:erin", "grp:care-managers"},
        )

    def test_interactive_dom_both_looks_grants_audit_and_keyboard(self):
        if not shutil.which("node"):
            self.skipTest("node is required to execute HUD inline script checks")

        data = hud.collect_hud_data(self.conn, self.asker, self.at, self.on)
        html_tactical = hud.build_hud_html(data, default_look="tactical-command")
        html_atelier = hud.build_hud_html(data, default_look="atelier-ledger")

        # Build a third payload with unknown and everyone (*) grant sources to verify no group is ever implied
        unknown_data = json.loads(json.dumps(data))
        alice = next(p for p in unknown_data["principals"] if p["id"] == "user:alice")
        alice["capabilities"] = sorted(set(alice["capabilities"]) | {"set_rights on rights", "audit_rights on rights"})
        alice["capability_grants"]["set_rights on rights"] = [
            {"grant": "grant:unknown-src", "principal": None, "source_kind": "unknown", "level": "rights"}
        ]
        alice["capability_grants"]["audit_rights on rights"] = [
            {"grant": "grant:everyone-audit", "principal": "*", "source_kind": "everyone", "level": "rights"}
        ]
        html_unknown = hud.build_hud_html(unknown_data, default_look="tactical-command")

        node_harness = r"""
const fs = require("fs");
const vm = require("vm");
const assert = require("assert");

function extractHtml(html) {
  const dataM = html.match(/<script id="hud-data" type="application\/json">([\s\S]*?)<\/script>/);
  const scriptM = html.match(/<script>([\s\S]*?)<\/script>/);
  assert(dataM && scriptM, "failed to extract scripts");
  return { jsonText: dataM[1], scriptText: scriptM[1] };
}

class FakeNode {
  constructor(tag, doc) {
    this.tagName = String(tag || "").toUpperCase();
    this.doc = doc;
    this.attrs = {};
    this.children = [];
    this.parentNode = null;
    this.listeners = {};
    this._text = "";
    this.value = "";
    this.selected = false;
    this.classList = {
      add: (...cs) => {
        const set = new Set((this.attrs.class || "").split(/\s+/).filter(Boolean));
        cs.forEach(c => set.add(c));
        this.attrs.class = Array.from(set).join(" ");
      },
      remove: (...cs) => {
        const set = new Set((this.attrs.class || "").split(/\s+/).filter(Boolean));
        cs.forEach(c => set.delete(c));
        this.attrs.class = Array.from(set).join(" ");
      },
      toggle: (c, force) => {
        const has = this.classList.contains(c);
        const want = force === undefined ? !has : Boolean(force);
        if (want) this.classList.add(c); else this.classList.remove(c);
        return want;
      },
      contains: (c) => (this.attrs.class || "").split(/\s+/).filter(Boolean).includes(c),
    };
  }
  get id() { return this.attrs.id || ""; }
  set id(v) { this.attrs.id = String(v); }
  get textContent() {
    if (this.children.length) return this.children.map(c => c.textContent).join("");
    return this._text;
  }
  set textContent(v) {
    this.children.forEach(c => { c.parentNode = null; });
    this.children = [];
    this._text = String(v);
  }
  setAttribute(k, v) {
    this.attrs[k] = String(v);
    if (k === "value") this.value = String(v);
  }
  getAttribute(k) {
    return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null;
  }
  appendChild(child) {
    child.parentNode = this;
    this.children.push(child);
    return child;
  }
  contains(other) {
    let cur = other;
    while (cur) {
      if (cur === this) return true;
      cur = cur.parentNode;
    }
    return false;
  }
  closest(sel) {
    let cur = this;
    while (cur) {
      if (sel.includes('role="button"') && cur.getAttribute && cur.getAttribute("role") === "button") return cur;
      if (sel.includes("button") && cur.tagName === "BUTTON") return cur;
      cur = cur.parentNode;
    }
    return null;
  }
  addEventListener(ev, fn) {
    (this.listeners[ev] = this.listeners[ev] || []).push(fn);
  }
  dispatchEvent(ev) {
    ev.target = ev.target || this;
    ev.defaultPrevented = false;
    ev._stopped = false;
    ev.preventDefault = () => { ev.defaultPrevented = true; };
    ev.stopPropagation = () => { ev._stopped = true; };
    let cur = this;
    while (cur && !ev._stopped) {
      (cur.listeners[ev.type] || []).forEach(fn => fn(ev));
      cur = cur.parentNode;
    }
    if (!ev._stopped) {
      (this.doc._winListeners[ev.type] || []).forEach(fn => fn(ev));
    }
    return !ev.defaultPrevented;
  }
  click() {
    this.dispatchEvent({ type: "click" });
  }
  focus() {
    this.doc.activeElement = this;
    this.dispatchEvent({ type: "focus" });
  }
  blur() {
    if (this.doc.activeElement === this) this.doc.activeElement = this.doc.body;
    this.dispatchEvent({ type: "blur" });
  }
  walk(fn) {
    fn(this);
    this.children.forEach(c => c.walk(fn));
  }
}

function mountHud(html) {
  const { jsonText, scriptText } = extractHtml(html);
  const winListeners = {};
  const doc = {
    _winListeners: winListeners,
    activeElement: null,
    createElement(tag) { return new FakeNode(tag, doc); },
    createElementNS(_ns, tag) { return new FakeNode(tag, doc); },
    createTextNode(t) { const n = new FakeNode("#text", doc); n._text = String(t); return n; },
  };
  const body = new FakeNode("body", doc);
  doc.body = body;
  doc.activeElement = body;

  const ids = [
    "hud-data", "look-name", "hud-meta-line", "btn-mute", "btn-look", "btn-reset",
    "btn-help", "btn-close-help", "btn-collapse", "collapse-icon", "hud-kpis",
    "signin-ticker", "hover-title", "hover-kv", "hover-card", "hud-toast",
    "sr-announce", "flow-svg", "drawer-panel", "drawer-title", "drawer-badge",
    "drawer-body", "kbd-modal",
  ];
  const byId = {};
  ids.forEach(id => {
    const tag = id === "flow-svg" ? "svg" : (id.startsWith("btn-") ? "button" : "div");
    const n = new FakeNode(tag, doc);
    n.id = id;
    if (id === "hud-data") n.textContent = jsonText;
    body.appendChild(n);
    byId[id] = n;
  });
  const railTabs = ["roles", "whatif", "audit"].map(m => {
    const b = new FakeNode("button", doc);
    b.classList.add("rail-tab");
    b.setAttribute("data-mode", m);
    body.appendChild(b);
    return b;
  });

  doc.getElementById = (id) => {
    if (byId[id]) return byId[id];
    let found = null;
    body.walk(n => { if (!found && n.id === id) found = n; });
    return found;
  };
  doc.querySelectorAll = (sel) => {
    if (sel === ".rail-tab[data-mode]") return railTabs;
    const out = [];
    body.walk(n => {
      if (sel === ".node-g" && n.classList.contains("node-g")) out.push(n);
      else if (sel === ".node-g.selected" && n.classList.contains("node-g") && n.classList.contains("selected")) out.push(n);
      else if (sel === ".node-g.audit-hit" && n.classList.contains("node-g") && n.classList.contains("audit-hit")) out.push(n);
      else if (sel === 'g[role="button"]' && n.tagName === "G" && n.getAttribute("role") === "button") out.push(n);
      else if (sel === "path.conduit" && n.tagName === "PATH" && n.classList.contains("conduit")) out.push(n);
    });
    return out;
  };

  let intervals = 0;
  const store = {};
  const win = {
    document: doc,
    localStorage: {
      getItem: (k) => (k in store ? store[k] : null),
      setItem: (k, v) => { store[k] = String(v); },
    },
    addEventListener: (ev, fn) => { (winListeners[ev] = winListeners[ev] || []).push(fn); },
    dispatchEvent: (ev) => {
      ev.preventDefault = () => { ev.defaultPrevented = true; };
      ev.stopPropagation = () => { ev._stopped = true; };
      (winListeners[ev.type] || []).forEach(fn => fn(ev));
    },
    setTimeout: () => 1,
    clearTimeout: () => {},
    setInterval: () => { intervals++; return intervals; },
    clearInterval: () => {},
  };
  const ctx = vm.createContext({
    window: win,
    document: doc,
    setTimeout: win.setTimeout,
    clearTimeout: win.clearTimeout,
    setInterval: win.setInterval,
    clearInterval: win.clearInterval,
    console,
  });
  vm.runInContext(scriptText, ctx);
  return { doc, win, getIntervalCount: () => intervals };
}

function pathStart(pathEl) {
  const m = (pathEl.getAttribute("d") || "").match(/^M\s+([0-9.-]+)\s+([0-9.-]+)/);
  assert(m, "bad path d: " + pathEl.getAttribute("d"));
  return [Number(m[1]), Number(m[2])];
}

function verifyLook(html, lookId) {
  const { doc, win, getIntervalCount } = mountHud(html);
  assert.strictEqual(doc.body.getAttribute("data-look"), lookId);

  // 1. Direct grants: select "set_rights on rights"
  const capSetRights = doc.querySelectorAll('g[role="button"]').find(g => g.getAttribute("data-node-id") === "cap:set_rights on rights");
  assert(capSetRights, lookId + ": cap:set_rights on rights missing");
  capSetRights.click();

  const allPaths = doc.querySelectorAll("path.conduit");
  const hotCapPaths = allPaths.filter(p => p.getAttribute("data-grant-kind") && p.classList.contains("conduit-hot"));
  const hotRolePaths = allPaths.filter(p => p.getAttribute("data-edge-id") && p.classList.contains("conduit-hot"));
  assert.strictEqual(hotRolePaths.length, 0, lookId + ": direct-only set_rights must highlight 0 group membership edges");
  assert.strictEqual(hotCapPaths.length, 2, lookId + ": expected 2 direct set_rights conduits");

  const byGrant = Object.fromEntries(hotCapPaths.map(p => [p.getAttribute("data-grant"), p]));
  assert(byGrant["grant:pat-rights"] && byGrant["grant:sam-rights"], lookId + ": missing pat/sam direct grants");
  assert.strictEqual(byGrant["grant:pat-rights"].getAttribute("data-source"), "user:pat");
  assert.strictEqual(byGrant["grant:pat-rights"].getAttribute("data-grant-kind"), "direct");
  assert.strictEqual(byGrant["grant:sam-rights"].getAttribute("data-source"), "user:sam");
  assert.strictEqual(byGrant["grant:sam-rights"].getAttribute("data-grant-kind"), "direct");

  const patStart = pathStart(byGrant["grant:pat-rights"]);
  const samStart = pathStart(byGrant["grant:sam-rights"]);
  if (lookId === "tactical-command") {
    assert.strictEqual(patStart[0], 126, "Tactical Pat direct grant must start at principal column x=126, not group x=482");
    assert.strictEqual(samStart[0], 126, "Tactical Sam direct grant must start at principal column x=126, not group x=482");
  } else {
    assert.strictEqual(patStart[1], 114, "Atelier Pat direct grant must start at principal tier y=114, not group tier");
    assert.strictEqual(samStart[1], 114, "Atelier Sam direct grant must start at principal tier y=114, not group tier");
  }

  // Group grant: select "audit_rights on rights" (Dana via grp:auditors, Sam direct)
  const capAudit = doc.querySelectorAll('g[role="button"]').find(g => g.getAttribute("data-node-id") === "cap:audit_rights on rights");
  assert(capAudit, lookId + ": cap:audit_rights on rights missing");
  capAudit.click();

  const auditCapPaths = doc.querySelectorAll("path.conduit").filter(p => p.getAttribute("data-grant-kind") && p.classList.contains("conduit-hot"));
  const auditByGrant = Object.fromEntries(auditCapPaths.map(p => [p.getAttribute("data-grant"), p]));
  assert(auditByGrant["grant:auditors-audit"], lookId + ": Dana audit_rights grant missing");
  assert.strictEqual(auditByGrant["grant:auditors-audit"].getAttribute("data-source"), "grp:auditors");
  assert.strictEqual(auditByGrant["grant:auditors-audit"].getAttribute("data-grant-kind"), "group");
  assert(auditByGrant["grant:sam-audit"], lookId + ": Sam direct audit_rights grant missing");
  assert.strictEqual(auditByGrant["grant:sam-audit"].getAttribute("data-source"), "user:sam");
  assert.strictEqual(auditByGrant["grant:sam-audit"].getAttribute("data-grant-kind"), "direct");

  const auditHotRoleEdges = doc.querySelectorAll("path.conduit").filter(p => p.getAttribute("data-edge-id") && p.classList.contains("conduit-hot"));
  assert.deepStrictEqual(
    auditHotRoleEdges.map(p => p.getAttribute("data-source") + "->" + p.getAttribute("data-target")),
    ["user:dana->grp:auditors"],
    lookId + ": only user:dana->grp:auditors should highlight for audit_rights"
  );

  // Reset selection before Audit & Keyboard checks
  doc.getElementById("btn-reset").click();

  // 2. Audit scrubber: press 3 -> check last entry (640/640) then scrub to first entry (1/640)
  win.dispatchEvent({ type: "keydown", key: "3", target: doc.body });
  assert.strictEqual(doc.getElementById("drawer-badge").textContent, "640 / 640", lookId + ": initial audit badge");
  const lastHits = doc.querySelectorAll(".node-g.audit-hit").map(n => n.getAttribute("data-node-id")).sort();
  assert.deepStrictEqual(lastHits, ["grp:care-managers", "user:erin"], lookId + ": last audit entry must highlight edge endpoints");
  const lastAuditConduit = doc.querySelectorAll("path.conduit").filter(p => p.classList.contains("conduit-audit-hit"));
  assert.strictEqual(lastAuditConduit.length, 1, lookId + ": last audit edge conduit should highlight");
  assert.strictEqual(lastAuditConduit[0].getAttribute("data-edge-id"), "edge:member-erin-care-managers");

  const range = doc.getElementById("audit-range");
  assert(range, lookId + ": audit range slider missing");
  range.focus();
  range.value = "0";
  range.dispatchEvent({ type: "input" });
  assert.strictEqual(doc.getElementById("drawer-badge").textContent, "1 / 640", lookId + ": badge must update in place on scrub");
  assert.strictEqual(doc.activeElement, range, lookId + ": slider must keep focus while scrubbing");
  assert(doc.getElementById("audit-list").textContent.includes("grant:sam-rights"), lookId + ": first entry must show grant:sam-rights");
  const firstHits = doc.querySelectorAll(".node-g.audit-hit").map(n => n.getAttribute("data-node-id")).sort();
  assert.deepStrictEqual(firstHits, ["cap:set_rights on rights", "user:sam"], lookId + ": first audit entry must highlight Sam + set_rights");

  // 3. Keyboard activation on SVG g[role=button]: Enter + Space + focus restore + Space does NOT start audit playback
  const firstBtn = doc.querySelectorAll('g[role="button"]')[0];
  const firstId = firstBtn.getAttribute("data-node-id");
  firstBtn.focus();
  firstBtn.dispatchEvent({ type: "keydown", key: "Enter" });
  let selected = doc.querySelectorAll(".node-g.selected");
  assert.strictEqual(selected.length, 1, lookId + ": Enter must select focused graph button");
  assert.strictEqual(selected[0].getAttribute("data-node-id"), firstId);
  assert.strictEqual(selected[0].getAttribute("aria-pressed"), "true");
  assert.strictEqual(doc.activeElement.getAttribute("data-node-id"), firstId, lookId + ": focus must restore after SVG redraw on Enter");

  // Press Space on focused graph node while in Audit mode: must toggle selection, restore focus, and NOT start audit playback
  const intervalsBefore = getIntervalCount();
  doc.activeElement.dispatchEvent({ type: "keydown", key: " " });
  assert.strictEqual(doc.querySelectorAll(".node-g.selected").length, 0, lookId + ": Space must deselect active graph node");
  assert.strictEqual(doc.activeElement.getAttribute("data-node-id"), firstId, lookId + ": focus must restore after SVG redraw on Space");
  assert.strictEqual(getIntervalCount(), intervalsBefore, lookId + ": Space on graph button must not trigger audit playback");
  assert.strictEqual(doc.getElementById("audit-play-btn").textContent, "Play", lookId + ": audit play button must stay Play");

  // Also test Space selecting a group node and a capability node
  for (const targetId of ["grp:auditors", "cap:set_rights on rights"]) {
    const node = doc.querySelectorAll('g[role="button"]').find(g => g.getAttribute("data-node-id") === targetId);
    assert(node, lookId + ": missing node " + targetId);
    node.focus();
    node.dispatchEvent({ type: "keydown", key: " " });
    const sel = doc.querySelectorAll(".node-g.selected");
    assert.strictEqual(sel.length, 1, lookId + ": Space must select " + targetId);
    assert.strictEqual(sel[0].getAttribute("data-node-id"), targetId);
    assert.strictEqual(doc.activeElement.getAttribute("data-node-id"), targetId, lookId + ": focus restored on " + targetId);
    assert.strictEqual(getIntervalCount(), intervalsBefore, lookId + ": Space on " + targetId + " must not start playback");
  }
}

function verifyUnknownSource(html) {
  const { doc } = mountHud(html);
  const paths = doc.querySelectorAll("path.conduit");
  const unk = paths.find(p => p.getAttribute("data-grant") === "grant:unknown-src");
  const ev = paths.find(p => p.getAttribute("data-grant") === "grant:everyone-audit");
  assert(unk && ev, "unknown/everyone conduits missing");
  assert.strictEqual(unk.getAttribute("data-source"), "user:alice");
  assert.strictEqual(unk.getAttribute("data-grant-kind"), "unknown");
  assert.strictEqual(pathStart(unk)[0], 126, "unknown source must draw from principal, not a group");
  assert.strictEqual(ev.getAttribute("data-source"), "user:alice");
  assert.strictEqual(ev.getAttribute("data-grant-kind"), "everyone");
  assert.strictEqual(pathStart(ev)[0], 126, "everyone (*) source must draw from principal, not a group");

  // Selecting grp:all-staff must NOT highlight Alice's unknown or everyone grants
  const allStaff = doc.querySelectorAll('g[role="button"]').find(g => g.getAttribute("data-node-id") === "grp:all-staff");
  allStaff.click();
  const afterPaths = doc.querySelectorAll("path.conduit");
  const unkAfter = afterPaths.find(p => p.getAttribute("data-grant") === "grant:unknown-src");
  const evAfter = afterPaths.find(p => p.getAttribute("data-grant") === "grant:everyone-audit");
  assert(unkAfter.classList.contains("conduit-dim"), "grp:all-staff must not claim unknown grant");
  assert(evAfter.classList.contains("conduit-dim"), "grp:all-staff must not claim everyone grant");
}

verifyLook(fs.readFileSync(process.argv[2], "utf8"), "tactical-command");
verifyLook(fs.readFileSync(process.argv[3], "utf8"), "atelier-ledger");
verifyUnknownSource(fs.readFileSync(process.argv[4], "utf8"));
console.log("HUD_DOM_CHECKS_OK");
"""
        with tempfile.TemporaryDirectory() as td:
            p_tac = os.path.join(td, "tac.html")
            p_ate = os.path.join(td, "ate.html")
            p_unk = os.path.join(td, "unk.html")
            p_js = os.path.join(td, "check.js")
            for p, txt in ((p_tac, html_tactical), (p_ate, html_atelier), (p_unk, html_unknown), (p_js, node_harness)):
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(txt)
            r = subprocess.run(["node", p_js, p_tac, p_ate, p_unk], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, "HUD DOM checks failed:\nSTDOUT:\n%s\nSTDERR:\n%s" % (r.stdout, r.stderr))
            self.assertIn("HUD_DOM_CHECKS_OK", r.stdout)

    def _find_chromium(self):
        candidates = [
            os.environ.get("CHROME_BIN"),
            os.environ.get("CHROMIUM_BIN"),
            shutil.which("chromium"),
            shutil.which("chromium-browser"),
            shutil.which("google-chrome"),
            shutil.which("chrome"),
            shutil.which("msedge"),
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        ]
        for c in candidates:
            if c and os.path.isfile(c):
                return c
        return None

    def test_browser_layout_reachability_and_audit_click(self):
        chrome = self._find_chromium()
        if not chrome or not shutil.which("node"):
            self.skipTest("headless Chromium/Chrome and node are required for real-browser layout checks")
        ws_check = subprocess.run(["node", "-e", "process.exit(typeof WebSocket === 'function' ? 0 : 1)"])
        if ws_check.returncode != 0:
            self.skipTest("node with built-in WebSocket is required for CDP browser checks")

        cdp_probe = r"""
const { spawn } = require("child_process");
const path = require("path");
const assert = require("assert");

const [chromeBin, tacPath, atePath, profBase] = process.argv.slice(2);
const fileUrl = p => "file:///" + path.resolve(p).replace(/\\/g, "/");

async function withPage(url, width, height, profDir, fn) {
  const proc = spawn(chromeBin, [
    "--headless=new", "--no-sandbox", "--disable-gpu", "--no-first-run",
    "--allow-file-access-from-files", "--disable-background-timer-throttling",
    `--window-size=${width},${height}`, "--remote-debugging-port=0",
    `--user-data-dir=${profDir}`, "about:blank",
  ], { stdio: ["ignore", "pipe", "pipe"] });
  let buf = "";
  const wsUrl = await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("Chrome launch timeout: " + buf)), 15000);
    proc.stderr.on("data", d => {
      buf += d.toString();
      const m = buf.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (m) { clearTimeout(timer); resolve(m[1]); }
    });
    proc.on("exit", code => reject(new Error("Chrome exited early: " + code + " " + buf)));
  });
  const baseHttp = wsUrl.replace(/^ws:\/\//, "http://").replace(/\/devtools\/browser\/.*$/, "");
  const targets = await (await fetch(baseHttp + "/json/list")).json();
  const pageTarget = targets.find(t => t.type === "page");
  const ws = new WebSocket(pageTarget.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let nextId = 1;
  const pending = new Map(), listeners = new Map(), exceptions = [];
  ws.onmessage = ev => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) reject(new Error(msg.error.message)); else resolve(msg.result);
    } else if (msg.method) {
      if (msg.method === "Runtime.exceptionThrown") exceptions.push(msg.params.exceptionDetails.text || "exception");
      (listeners.get(msg.method) || []).forEach(cb => cb(msg.params));
    }
  };
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
  const on = (m, cb) => { (listeners.get(m) || listeners.set(m, []).get(m)).push(cb); };
  const evaluate = async expr => {
    const res = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
    if (res.exceptionDetails) throw new Error(res.exceptionDetails.exception?.description || res.exceptionDetails.text);
    return res.result ? res.result.value : undefined;
  };
  const wait = ms => new Promise(r => setTimeout(r, ms));
  try {
    await send("Page.enable");
    await send("Runtime.enable");
    await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
    const loaded = new Promise(res => on("Page.loadEventFired", res));
    await send("Page.navigate", { url });
    await loaded;
    await wait(240);
    return await fn({ send, evaluate, wait, exceptions });
  } finally {
    try { ws.close(); } catch (_e) {}
    try { proc.kill(); } catch (_e) {}
  }
}

async function realClick(send, x, y) {
  await send("Input.dispatchMouseEvent", { type: "mouseMoved", x, y, button: "left", clickCount: 1 });
  await send("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button: "left", clickCount: 1 });
  await send("Input.dispatchMouseEvent", { type: "mouseReleased", x, y, button: "left", clickCount: 1 });
}

(async () => {
  const looks = [
    ["tactical-command", tacPath],
    ["atelier-ledger", atePath],
  ];
  const viewports = [[1366, 768], [1440, 900], [1920, 1080]];
  let idx = 0;
  for (const [look, htmlPath] of looks) {
    for (const [w, h] of viewports) {
      await withPage(fileUrl(htmlPath), w, h, path.join(profBase, "p" + (++idx)), async ({ send, evaluate, wait, exceptions }) => {
        const tag = `${look} ${w}x${h}`;
        const openCheck = await evaluate(`(() => {
          const drawer = document.getElementById("drawer-panel");
          const rail = document.querySelector(".rail-strip");
          const bottom = document.querySelector(".hud-bottom");
          const dr = drawer.getBoundingClientRect();
          const rr = rail.getBoundingClientRect();
          const br = bottom.getBoundingClientRect();
          const hitTest = (a, b) => a.left < b.right - 1 && a.right > b.left + 1 && a.top < b.bottom - 1 && a.bottom > b.top + 1;
          const nodes = [...document.querySelectorAll("#flow-svg .node-g")];
          const misses = [];
          const textBoxes = [];
          const badLabels = [];
          for (const g of nodes) {
            const id = g.getAttribute("data-node-id");
            const r = g.querySelector(".node-shape").getBoundingClientRect();
            const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            if (!el || !g.contains(el)) misses.push(id);
            for (const t of g.querySelectorAll("text")) {
              const tb = t.getBoundingClientRect();
              textBoxes.push({ id, tb });
              if (tb.left < 0 || tb.right > window.innerWidth || tb.top < 0 || tb.bottom > window.innerHeight
                  || hitTest(tb, dr) || hitTest(tb, rr) || hitTest(tb, br)) {
                badLabels.push(id + ":" + t.textContent);
              }
            }
          }
          let overlaps = 0;
          for (let i = 0; i < textBoxes.length; i++) {
            for (let j = i + 1; j < textBoxes.length; j++) {
              if (textBoxes[i].id !== textBoxes[j].id && hitTest(textBoxes[i].tb, textBoxes[j].tb)) overlaps++;
            }
          }
          return { count: nodes.length, misses, badLabels, overlaps };
        })()`);
        assert.strictEqual(openCheck.count, __NODES__, tag + ": expected __NODES__ graph nodes (every principal, group and capability)");
        assert.deepStrictEqual(openCheck.misses, [], tag + ": drawer/rail intercepted nodes");
        assert.deepStrictEqual(openCheck.badLabels, [], tag + ": labels clipped or covered");
        assert.strictEqual(openCheck.overlaps, 0, tag + ": overlapping labels");

        // Switch to Audit mode (keep drawer open), scrub to entry 1, real-click capability while audit readout stays visible
        await evaluate(`document.querySelector('.rail-tab[data-mode="audit"]').click()`);
        await wait(240);
        await evaluate(`(() => { const r = document.getElementById("audit-range"); r.value = "0"; r.dispatchEvent(new Event("input", { bubbles: true })); })()`);
        await wait(120);
        const capPt = await evaluate(`(() => {
          const r = document.querySelector('#flow-svg .node-g[data-node-id="cap:set_rights on rights"] .node-shape').getBoundingClientRect();
          return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
        })()`);
        await realClick(send, capPt.x, capPt.y);
        await wait(120);
        const auditState = await evaluate(`(() => {
          const cap = document.querySelector('#flow-svg .node-g[data-node-id="cap:set_rights on rights"]');
          const drawer = document.getElementById("drawer-panel");
          const dr = drawer.getBoundingClientRect();
          return {
            selected: cap.classList.contains("selected") && cap.getAttribute("aria-pressed") === "true",
            drawerVisible: !drawer.classList.contains("collapsed") && dr.width > 200 && dr.height > 200,
            badge: document.getElementById("drawer-badge").textContent,
            meta: document.getElementById("audit-active-meta").textContent,
          };
        })()`);
        assert.strictEqual(auditState.selected, true, tag + ": real click failed to select capability while audit open");
        assert.strictEqual(auditState.drawerVisible, true, tag + ": audit drawer should remain visible");
        assert.strictEqual(auditState.badge, "1 / 640", tag + ": audit badge should stay at 1 / 640");
        assert(auditState.meta.includes("grant:sam-rights"), tag + ": audit meta should stay on grant:sam-rights");

        // Also real-click user:sam while audit drawer remains open
        const samPt = await evaluate(`(() => {
          const r = document.querySelector('#flow-svg .node-g[data-node-id="user:sam"] .node-shape').getBoundingClientRect();
          return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
        })()`);
        await realClick(send, samPt.x, samPt.y);
        await wait(120);
        const samSel = await evaluate(`document.querySelector('#flow-svg .node-g[data-node-id="user:sam"]').classList.contains("selected")`);
        assert.strictEqual(samSel, true, tag + ": real click failed to select Sam while audit drawer open");
        assert.deepStrictEqual(exceptions, [], tag + ": runtime exceptions in browser");
      });
    }
  }
  console.log("HUD_BROWSER_CHECKS_OK");
})().catch(e => { console.error(e); process.exit(1); });
"""
        with tempfile.TemporaryDirectory() as td:
            rc = hud.main(["--both", "--out-dir", td])
            self.assertEqual(rc, 0)
            p_tac = os.path.join(td, "accounts-hud-tactical-command.html")
            p_ate = os.path.join(td, "accounts-hud-atelier-ledger.html")
            p_js = os.path.join(td, "browser_probe.js")
            prof = os.path.join(td, "profiles")
            os.makedirs(prof, exist_ok=True)
            with open(p_tac, encoding="utf-8") as f:
                built = json.loads(re.search(r'<script id="hud-data" type="application/json">(.*?)</script>',
                                             f.read(), re.S).group(1))
            nodes = sum(len(built[k]) for k in ("principals", "groups", "capabilities"))
            with open(p_js, "w", encoding="utf-8", newline="\n") as f:
                f.write(cdp_probe.replace("__NODES__", str(nodes)))
            r = subprocess.run(
                ["node", p_js, chrome, p_tac, p_ate, prof],
                capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(r.returncode, 0, "HUD browser checks failed:\nSTDOUT:\n%s\nSTDERR:\n%s" % (r.stdout, r.stderr))
            self.assertIn("HUD_BROWSER_CHECKS_OK", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
