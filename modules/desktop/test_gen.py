"""Tests for the desktop shell's rows -> config generator, Rust invariants, HTML UX, and Linux CI (both faces).
Run: python modules/desktop/test_gen.py"""
import copy, json, os, re, shutil, subprocess, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen  # noqa: E402

HERE = Path(__file__).resolve().parent
MAIN_RS = HERE / "src-tauri" / "src" / "main.rs"
INDEX_HTML = HERE / "dist" / "index.html"
RECEIPT_HTML = HERE / "dist" / "receipt.html"
WORKFLOW_YML = HERE.parent.parent / ".github" / "workflows" / "desktop.yml"


def find_node():
    cand = shutil.which("node")
    if cand:
        return cand
    win_node = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "nodejs" / "node.exe"
    return str(win_node) if win_node.is_file() else None


class Gen(unittest.TestCase):
    def rows(self, face):
        return gen.merged(face)

    def test_links_never_go_through_a_shell(self):
        """Blind review run 1: `cmd /C start "" <url>` let a link holding & or | run a second command on Windows."""
        src = (Path(__file__).resolve().parent / "src-tauri" / "src" / "main.rs").read_text("utf-8")
        body = src[src.index("fn open_external"):src.index("fn port_of")]
        self.assertNotIn('Command::new("cmd")', body)
        self.assertIn("FileProtocolHandler", body)

    def test_committed_config_matches_rows(self):
        self.assertEqual(gen.main(["--check"]), 0, "run python modules/desktop/gen.py")

    def test_both_faces_build_from_rows(self):
        self.assertEqual(gen.faces(), ["derpy", "studio"])
        for face in gen.faces():
            rows = self.rows(face)
            conf, shell = gen.build(rows, face)
            self.assertEqual(sum(len(m["items"]) for m in shell["menus"]), sum(r["kind"] == "menu" for r in rows))
            self.assertEqual(conf["app"]["windows"], [])           # windows are made once Home answers
            self.assertFalse(conf["app"]["withGlobalTauri"])        # pages get no Tauri API
            self.assertEqual(shell["menus"][-1]["title"], "Help")
            self.assertEqual([s["label"] for s in shell["stages"]],
                             ["Private Python", "DERPYBase core", "Opening Derpy Home"])

    def test_faces_differ_where_they_should(self):
        s_conf, studio = gen.build(self.rows("studio"), "studio")
        conf, derpy = gen.build(self.rows("derpy"), "derpy")
        self.assertEqual((studio["close"], derpy["close"]), ("quit", "hide"))
        self.assertEqual(studio["tray"], [])
        self.assertTrue(any(i["action"] == "os:quit" for i in derpy["tray"]))
        self.assertEqual(conf["bundle"]["fileAssociations"], [])   # files open in Studio, not in Derpy Desktop
        self.assertNotEqual(conf["bundle"]["shortDescription"], s_conf["bundle"]["shortDescription"])
        derpy_patch = json.loads((HERE / "src-tauri" / "faces" / "derpy.conf.json").read_text("utf-8"))
        self.assertIn("shortDescription", derpy_patch["bundle"])
        self.assertIn("team", derpy["places"])
        self.assertIn("home", derpy["places"])
        self.assertEqual(set(derpy["caches"]), {"inbox", "connected", "voices"})

    def bad(self, face, change):
        rows = copy.deepcopy(self.rows(face))
        change(rows)
        with self.assertRaises(ValueError):
            gen.build(rows, face)

    def set_action(self, key, action, kind="menu"):
        def f(rows):
            next(r for r in rows if r["kind"] == kind and r["key"] == key)["value"] = action
        return f

    def test_refuses_actions_outside_the_allow_lists(self):
        for a in ("os:rm", "api:/api/upload", "url:http://example.com", "go:studio", "shell:calc",
                  "derpy:uninstall", "open:nowhere", "open:team/../..", "view:team", "view:../etc/passwd"):
            self.bad("derpy", self.set_action("Derpy/Home", a))
        self.bad("derpy", self.set_action("Quit", "derpy:nope", kind="tray"))

    def test_allow_rows_never_reach_dangerous_commands(self):
        for argv in ("uninstall", "update", "publish x", "say hi", "sandbox python", "connect --join",
                     "agents --wake off;rm", "voices `x`"):
            self.bad("derpy", lambda rows, a=argv: rows.append(
                {"kind": "allow", "key": "x", "label": "", "value": a, "note": ""}))

    def test_cache_and_stage_rows_are_validated(self):
        self.bad("derpy", lambda rows: rows.append(
            {"kind": "cache", "key": "not-allowed", "label": "x", "value": "home/link.log", "note": ""}))
        self.bad("derpy", lambda rows: rows.append(
            {"kind": "cache", "key": "doctor", "label": "x", "value": "home/../secret", "note": ""}))
        self.bad("derpy", lambda rows: rows.append(
            {"kind": "cache", "key": "doctor", "label": "x", "value": "nowhere/file", "note": ""}))
        self.bad("studio", lambda rows: rows.append(
            {"kind": "stage", "key": "4", "label": "  ", "value": "", "note": ""}))

    def test_hide_on_close_needs_a_way_out(self):
        self.bad("derpy", lambda rows: [rows.remove(r) for r in [r for r in rows if r["kind"] == "tray" and r["key"] == "Quit"]])

    def test_refuses_stray_accel_and_bad_policy(self):
        self.bad("studio", lambda rows: rows.append({"kind": "accel", "key": "Nope/Item", "label": "", "value": "F1", "note": ""}))
        self.bad("studio", lambda rows: next(r for r in rows if r["kind"] == "link" and r["key"] == "other").update(value="inside"))
        self.bad("studio", lambda rows: next(r for r in rows if r["kind"] == "save").update(value="../../etc"))

    def test_plain_text_eula_has_no_raw_markdown_or_non_ascii(self):
        lic = (HERE / "src-tauri" / "licence.txt").read_text("utf-8")
        self.assertTrue(lic.isascii())
        self.assertNotIn("**", lic)
        self.assertNotIn("`", lic)
        self.assertIsNone(re.search(r"(?m)^#+\s", lic))
        self.assertIsNone(re.search(r"\[[^\]]+\]\([^)]+\)", lic))
        self.assertIn("LICENCE AND CREDIT", lic)
        self.assertIn("(c) 2026", lic)

    def test_rust_menu_dedup_tooltip_and_linux_tray_guards(self):
        src = MAIN_RS.read_text("utf-8")
        # 1x menu execution: Builder registers on_menu_event once; TrayIconBuilder never registers one.
        self.assertEqual(src.count(".on_menu_event("), 1)
        tray_block = src[src.index("TrayIconBuilder::with_id"):src.index("let init = serde_json::json!")]
        self.assertNotIn(".on_menu_event(", tray_block)
        # Linux safe tray build (never crashes headless/GNOME sessions without StatusNotifierWatcher).
        self.assertIn("let tray_ok = tb.build(app).is_ok();", tray_block)
        self.assertIn('shell().close == "hide" && tray_ok', src)
        # In-flight deduplication focuses existing window or reopens attached to running slot.
        self.assertIn("running: HashMap<String, (String, Instant)>", src)
        self.assertIn("focus_window(&w);", src)
        # U9 cache preview wired before c.output().
        derpy_arm = src[src.index('("derpy", key)'):src.index("fn build_items")]
        self.assertLess(derpy_arm.index("cache_preview(&key)"), derpy_arm.index("c.output()"))
        self.assertLess(derpy_arm.index('open_receipt(&h, &win_label, &label, &what, "", true, "running"'),
                        derpy_arm.index("c.output()"))
        # Tooltip refreshes on Home ready and after derpy commands, supporting {home}, {awake}, {voices}.
        self.assertGreaterEqual(src.count("refresh_tooltip("), 4)
        for tok in ('tok == "home"', 'tok == "awake"', 'tok == "voices"'):
            self.assertIn(tok, src)

    def test_linux_ci_builds_and_smokes_both_faces(self):
        yml = WORKFLOW_YML.read_text("utf-8")
        build_derpy = yml[yml.index("build-derpy:"):yml.index("derpy-linux-smoke:")]
        self.assertIn("ubuntu-22.04", build_derpy)
        self.assertIn("windows-latest", build_derpy)
        self.assertIn("DERPY_FACE: derpy", build_derpy)
        self.assertIn("*.deb", build_derpy)
        self.assertIn("*.AppImage", build_derpy)
        smoke = yml[yml.index("derpy-linux-smoke:"):yml.index("derpy-windows-smoke:")]
        self.assertIn("xvfb-run -a derpy-desktop", smoke)
        self.assertIn("/api/status", smoke)
        prerelease = yml[yml.index("prerelease:"):yml.index("windows-first-run:")]
        self.assertIn("derpy-linux-smoke", prerelease)

    def test_html_first_run_and_receipt_ux_in_node(self):
        idx_html = INDEX_HTML.read_text("utf-8")
        rec_html = RECEIPT_HTML.read_text("utf-8")
        self.assertNotIn("<title>DERPYBase Studio</title>", idx_html)
        self.assertIn("prefers-reduced-motion:reduce", idx_html)
        self.assertIn("prefers-reduced-motion:reduce", rec_html)
        self.assertIn('id="copyLog"', idx_html)

        node = find_node()
        if not node:
            self.skipTest("node runtime not installed")

        probe = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');

function extractScript(html) {
  const m = /<script>([\s\S]*?)<\/script>/.exec(html);
  assert(m, 'missing <script>');
  return m[1];
}

function makeDom(ids, hash) {
  const els = {};
  const mkEl = (tag) => ({
    tagName: tag, id: '', className: '', textContent: '', _html: '', hidden: false,
    get innerHTML() { return this._html; },
    set innerHTML(v) { this._html = String(v); if (!v) this.children = []; },
    style: {}, dataset: {}, children: [], attrs: {}, scrollTop: 999, scrollHeight: 800,
    appendChild(c) { this.children.push(c); return c; },
    removeChild(c) { this.children = this.children.filter(x => x !== c); },
    setAttribute(k, v) { this.attrs[k] = v; },
    getAttribute(k) { return this.attrs[k]; },
    select() {},
    classList: {
      set: new Set(),
      toggle(c, on) { if (on) this.set.add(c); else this.set.delete(c); },
      contains(c) { return this.set.has(c); }
    }
  });
  for (const id of ids) { els[id] = mkEl('div'); els[id].id = id; }
  const mainEl = mkEl('main');
  const body = mkEl('body');
  let clipboardText = '';
  const timers = [];
  const ctx = {
    window: null,
    location: { hash },
    navigator: { clipboard: { writeText(t) { clipboardText = t; return Promise.resolve(); } } },
    localStorage: { _m: {}, getItem(k) { return this._m[k] || null; }, setItem(k, v) { this._m[k] = String(v); } },
    document: {
      title: '',
      body,
      getElementById(id) { if (!els[id]) { els[id] = mkEl('div'); els[id].id = id; } return els[id]; },
      querySelector(sel) { return sel === 'main' ? mainEl : mkEl(sel); },
      createElement(tag) { return mkEl(tag); },
      execCommand() { return true; }
    },
    setInterval(fn, ms) { timers.push(fn); return timers.length; },
    clearInterval() {},
    addEventListener() {},
    Date, Math, Number, String, Array, Object, Boolean, JSON, RegExp, Promise,
    decodeURIComponent, encodeURIComponent
  };
  ctx.window = ctx;
  return { ctx, els, mainEl, body, timers, getClipboard: () => clipboardText };
}

// 1. Test index.html: per-face <title>, 3-stage setup guide, and 1-click Copy setup log
const idxScript = extractScript(fs.readFileSync(process.argv[1], 'utf8'));
const initPayload = encodeURIComponent(JSON.stringify({
  title: 'Derpy Desktop',
  stages: [
    {id:'1', label:'Private Python', note:'Python 3.12'},
    {id:'2', label:'DERPYBase core', note:'Core files'},
    {id:'3', label:'Opening Derpy Home', note:'Local Home'}
  ]
}));
const idx = makeDom(['faceBadge', 'stageList', 'liveNote', 'why', 'helpTitle', 'copyLog'], '#' + initPayload);
vm.runInNewContext(idxScript, idx.ctx);
assert.strictEqual(idx.ctx.document.title, 'Derpy Desktop');
assert.strictEqual(idx.els.faceBadge.textContent, 'Derpy Desktop');
idx.ctx.showStage('setup', 2, 'downloading DERPYBase @ master');
assert.strictEqual(idx.body.dataset.state, 'setup');
assert.strictEqual(idx.els.stageList.children.length, 3);
assert.strictEqual(idx.els.stageList.children[0].className, 'done');
assert.strictEqual(idx.els.stageList.children[1].className, 'active');
assert(idx.els.liveNote.textContent.includes('Step 2/3'));
assert(idx.els.liveNote.textContent.includes('downloading DERPYBase @ master'));
idx.ctx.show('help', 'short error', 'full installer log line 1\nline 2');
assert.strictEqual(idx.body.dataset.state, 'help');
assert.strictEqual(idx.els.helpTitle.textContent, 'Setup stopped');
let copyBtn = { textContent: 'Copy setup log' };
idx.els.copyLog.onclick({ target: copyBtn });
setImmediate(() => {
  assert.strictEqual(idx.getClipboard(), 'full installer log line 1\nline 2');
  assert.strictEqual(copyBtn.textContent, 'Copied setup log ✓');
});

// 2. Test receipt.html: immediate running state + U9 cached snapshot + live fill swap
const recScript = extractScript(fs.readFileSync(process.argv[2], 'utf8'));
const runPayload = encodeURIComponent(JSON.stringify({
  face: 'Derpy Desktop', title: 'Linked computers', what: 'derpy connected',
  text: '', ok: true, kind: 'running',
  cacheLabel: 'link.log', cache: '2026-12-13T05:00:00 {"writer":"box-derpy"}', elapsed: 4
}));
const rec = makeDom(['t', 'w', 'x', 'runMsg', 'cacheTag', 'cacheHead', 'mute', 'copy', 'close'], '#' + runPayload);
vm.runInNewContext(recScript, rec.ctx);
assert.strictEqual(rec.ctx.document.title, 'Linked computers · Derpy Desktop');
assert(rec.body.classList.contains('run'));
assert(rec.body.classList.contains('has-cache'));
assert.strictEqual(rec.els.runMsg.textContent, 'Running derpy connected… 4s');
assert(rec.els.cacheHead.textContent.includes('Last cached snapshot (refreshing live…)'));
assert(rec.els.x.innerHTML.includes('box-derpy'));
rec.ctx.window.fill({ what: 'derpy connected', text: 'Linked: box-derpy, box-beast (digest match)', ok: true, kind: 'output', cache: '', cacheLabel: '' });
assert(!rec.body.classList.contains('run'));
assert(!rec.body.classList.contains('has-cache'));
assert.strictEqual(rec.els.x.textContent, 'Linked: box-derpy, box-beast (digest match)');

// 3. Test receipt.html: file Markdown formatting (**bold**, `code`, links, headings, XSS safety)
const filePayload = encodeURIComponent(JSON.stringify({
  face: 'Derpy Desktop', title: 'Team talk', what: 'TEAM-TALK.md',
  text: '# Team **Talk** `v2`\n- **bold** and `code` and [JOBS](Process/JOBS.md) <script>alert(1)</script>',
  ok: true, kind: 'file'
}));
const frec = makeDom(['t', 'w', 'x', 'runMsg', 'cacheTag', 'cacheHead', 'mute', 'copy', 'close'], '#' + filePayload);
vm.runInNewContext(recScript, frec.ctx);
assert(frec.els.x.innerHTML.includes('<b class="h1">Team <b>Talk</b> <code>v2</code></b>'));
assert(frec.els.x.innerHTML.includes('• <b>bold</b> and <code>code</code> and <b>JOBS</b>'));
assert(!frec.els.x.innerHTML.includes('<script>'));

// 4. Test receipt.html: doctor top-scroll preserved even when ok === false
const docPayload = encodeURIComponent(JSON.stringify({
  face: 'Derpy Desktop', title: 'Check my install', what: 'derpy doctor',
  text: '  /\\_/\\\n ( o.O ) DERPYBase doctor\nmissing optional duckdb', ok: false, kind: 'output'
}));
const drec = makeDom(['t', 'w', 'x', 'runMsg', 'cacheTag', 'cacheHead', 'mute', 'copy', 'close'], '#' + docPayload);
vm.runInNewContext(recScript, drec.ctx);
assert.strictEqual(drec.mainEl.scrollTop, 0);

// Non-doctor failure still jumps to error tail at bottom
const failPayload = encodeURIComponent(JSON.stringify({
  face: 'Derpy Desktop', title: 'Linked computers', what: 'derpy connected',
  text: 'line 1\nerror: bus offline', ok: false, kind: 'output'
}));
const erec = makeDom(['t', 'w', 'x', 'runMsg', 'cacheTag', 'cacheHead', 'mute', 'copy', 'close'], '#' + failPayload);
vm.runInNewContext(recScript, erec.ctx);
assert.strictEqual(erec.mainEl.scrollTop, 800);
console.log('NODE_UX_CHECKS_OK');
"""
        res = subprocess.run([node, "-e", probe, str(INDEX_HTML), str(RECEIPT_HTML)],
                             capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, f"Node UX check failed:\n{res.stdout}\n{res.stderr}")
        self.assertIn("NODE_UX_CHECKS_OK", res.stdout)


    def test_pr271_url_control_and_quote_rejection(self):
        src = MAIN_RS.read_text("utf-8")
        body = src[src.index("fn open_external"):src.index("fn port_of")]
        self.assertIn('ch.is_control() || ch.is_whitespace() || ch == \'"\'', body)

    def test_per_window_menu_isolation(self):
        src = MAIN_RS.read_text("utf-8")
        home_fn = src[src.index("fn home_window"):src.index("fn enc(")]
        receipt_fn = src[src.index("fn open_receipt"):src.index("fn fill_receipt")]
        self.assertIn("b.menu(m)", home_fn)
        self.assertNotIn(".menu(", receipt_fn)

    def test_sound_mute_remembered_in_receipt(self):
        rec_html = RECEIPT_HTML.read_text("utf-8")
        self.assertIn("derpy_receipt_sound", rec_html)
        self.assertIn('id="mute"', rec_html)
        self.assertIn("aria-pressed", rec_html)


if __name__ == "__main__":
    unittest.main()
