// DERPYBase desktop shell: one program, two faces (DERPYBase Studio, Derpy Desktop), both made of rows.
// Everything a window shows is Derpy Home (derpy.py) and the pages Home serves, or this app's own small local
// pages (starting/setup/help, receipts). Name, window, menus, tray, places, allowed derpy commands, link and
// download rules and first-run setup come from shell.csv + faces/<face>.csv via gen.py, baked in at build time.
// No JS bridge: pages get no Tauri API, so a page can do nothing here a browser tab couldn't.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use serde::Deserialize;
use std::collections::{HashMap, HashSet};
use std::io::{Read, Write};
use std::net::TcpStream;
use std::path::{Component, Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Mutex;
use std::time::{Duration, Instant};
use tauri::menu::{IsMenuItem, Menu, MenuItem, PredefinedMenuItem, Submenu};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Manager, Runtime, WebviewUrl, WebviewWindowBuilder, WindowEvent};

#[derive(Deserialize, Clone)]
struct Item { id: String, label: String, action: String, #[serde(default)] accel: String }
#[derive(Deserialize, Clone)]
struct Top { title: String, items: Vec<Item> }
#[derive(Deserialize, Clone)]
struct Links { home: String, other: String }
#[derive(Deserialize, Clone)]
struct Find { unix: String, windows: String }
#[derive(Deserialize, Clone)]
struct Setup { unix: Vec<String>, windows: Vec<String>, wait_seconds: u64 }
#[derive(Deserialize, Clone)]
struct Shell {
    #[allow(dead_code)] face: String, title: String, size: [f64; 2], min: [f64; 2], close: String,
    home_command: Vec<String>, bring_in: Vec<String>, wait_seconds: u64, find: Find, setup: Setup,
    links: Links, save_folder: String, places: HashMap<String, Vec<String>>, allow: HashMap<String, Vec<String>>,
    menus: Vec<Top>, tray: Vec<Item>, tooltip: String, tooltip_seconds: u64, file_exts: Vec<String>,
}

/// Home's address once it answers: (port, token), and the derpy we found. Read by menus and new windows.
#[derive(Default)]
struct Live { addr: Option<(u16, String)>, derpy: Option<PathBuf> }
struct State(Mutex<Live>);

const SHELL_JSON: &str = include_str!(concat!(env!("OUT_DIR"), "/shell.json"));
static WINDOWS: AtomicUsize = AtomicUsize::new(1);
/// Menu actions still running, so a second click on the same one brings its window forward instead of running it twice.
static RUNNING: Mutex<Option<HashSet<String>>> = Mutex::new(None);

fn shell() -> &'static Shell {
    static S: std::sync::OnceLock<Shell> = std::sync::OnceLock::new();
    S.get_or_init(|| serde_json::from_str(SHELL_JSON).expect("shell.json (run gen.py)"))
}

// ------------------------------------------------------------------------------------------------ places

fn user_dir() -> PathBuf {
    PathBuf::from(std::env::var("USERPROFILE").or_else(|_| std::env::var("HOME")).unwrap_or_default())
}

fn expand(p: &str) -> PathBuf {
    let mut s = p.to_string();
    if let Some(rest) = s.strip_prefix("~/") { s = user_dir().join(rest).to_string_lossy().into_owned(); }
    if let Ok(l) = std::env::var("LOCALAPPDATA") { s = s.replace("%LOCALAPPDATA%", &l); }
    PathBuf::from(s)
}

/// a/b/../c -> a/c, without touching the disk (Explorer won't open a path with .. in it).
fn tidy(p: &Path) -> PathBuf {
    let mut out = PathBuf::new();
    for c in p.components() {
        match c { Component::ParentDir => { out.pop(); } Component::CurDir => {} c => out.push(c) }
    }
    out
}

fn derpy_home() -> PathBuf {
    if let Ok(h) = std::env::var("DERPY_HOME") { return PathBuf::from(h); }
    #[cfg(windows)]
    if let Ok(l) = std::env::var("LOCALAPPDATA") { return PathBuf::from(l).join("DERPYBase"); }
    user_dir().join(".derpybase")
}

/// Home's config.json (readable only by you): port and token, the link, the helpers' wake switches.
fn config() -> serde_json::Value {
    let text = std::fs::read_to_string(derpy_home().join("config.json")).unwrap_or_default();
    serde_json::from_str(text.trim_start_matches('\u{feff}')).unwrap_or(serde_json::Value::Null)
}

fn cfg_str(cfg: &serde_json::Value, key: &str) -> Option<String> {
    cfg.get(key).and_then(|v| v.as_str()).filter(|s| !s.is_empty()).map(str::to_string)
}

/// A place row is candidates split by |, each with {cfg:key} and {place:name}; the first that resolves and
/// exists wins, else the last that resolves (so "open" can say where it will appear).
fn place(name: &str, cfg: &serde_json::Value, depth: u8) -> Option<PathBuf> {
    let cands = shell().places.get(name)?;
    let mut last = None;
    'next: for c in cands {
        let mut s = c.clone();
        while let Some(i) = s.find('{') {
            let Some(j) = s[i..].find('}') else { continue 'next };
            let tok = &s[i + 1..i + j];
            let val = if let Some(k) = tok.strip_prefix("cfg:") { cfg_str(cfg, k) }
                else if let Some(p) = tok.strip_prefix("place:") {
                    if depth > 4 { None } else { place(p, cfg, depth + 1).map(|p| p.to_string_lossy().into_owned()) }
                } else { None };
            let Some(val) = val else { continue 'next };
            if val.contains('{') || val.contains('}') { continue 'next; }
            s = format!("{}{}{}", &s[..i], val, &s[i + j + 1..]);
        }
        let p = tidy(&expand(&s));
        if p.exists() { return Some(p); }
        last = Some(p);
    }
    last
}

fn safe_segment(s: &str) -> bool {
    !s.is_empty() && s != "." && s != ".." && !s.ends_with('.') && !s.ends_with(' ')
        && !s.chars().any(|c| c.is_control() || matches!(c, '/' | '\\' | ':'))
}

fn place_path(spec: &str) -> Option<PathBuf> {
    let (name, rest) = spec.split_once('/').unwrap_or((spec, ""));
    if !rest.is_empty() && !rest.split('/').all(safe_segment) { return None; }
    let base = place(name, &config(), 0)?.canonicalize().ok()?;
    let path = base.join(rest).canonicalize().ok()?;
    path.starts_with(&base).then_some(path)
}

// ------------------------------------------------------------------------------------------------ Home

/// A tiny HTTP/1.0 request to Home on 127.0.0.1 (no proxy, no crates). Returns the status code.
fn home_http(port: u16, token: &str, method: &str, path: &str, body: &str) -> Option<u16> {
    let mut s = TcpStream::connect_timeout(&([127, 0, 0, 1], port).into(), Duration::from_millis(800)).ok()?;
    s.set_read_timeout(Some(Duration::from_secs(3))).ok()?;
    let req = format!("{method} {path} HTTP/1.0\r\nHost: 127.0.0.1:{port}\r\nX-Derpy-Token: {token}\r\n\
                       Content-Type: application/json\r\nContent-Length: {}\r\n\r\n{body}", body.len());
    s.write_all(req.as_bytes()).ok()?;
    let mut head = [0u8; 16];
    s.read(&mut head).ok()?;
    std::str::from_utf8(&head).ok()?.split_whitespace().nth(1)?.parse().ok()
}

fn live_home() -> Option<(u16, String)> {
    let cfg = config();
    let token = cfg_str(&cfg, "home_token")?;
    let port = cfg.get("home_live_port").or(cfg.get("home_port"))?.as_u64()? as u16;
    (home_http(port, &token, "GET", "/api/status", "") == Some(200)).then_some((port, token))
}

fn quiet(cmd: &mut Command) -> &mut Command {
    #[cfg(windows)]
    { use std::os::windows::process::CommandExt; cmd.creation_flags(0x0800_0000); } // CREATE_NO_WINDOW
    cmd.stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null())
}

/// Windows hands back resource paths as \\?\C:\...; PowerShell 5.1 and cmd can't open those once a
/// forward slash is joined on (BEAST, 12-08). Strip the prefix, keep real UNC shares as \\server\share.
fn plain_path(p: &Path) -> String {
    let s = p.to_string_lossy().into_owned();
    if let Some(rest) = s.strip_prefix(r"\\?\UNC\") { return format!(r"\\{rest}"); }
    s.strip_prefix(r"\\?\").map(str::to_string).unwrap_or(s)
}

/// argv with its first word swapped for the derpy we found, and {res} for the app's resource folder.
fn command(argv: &[String], derpy: &Path, res: &Path) -> Command {
    let res = plain_path(res);
    let words: Vec<String> = argv.iter().map(|a| {
        if !a.contains("{res}") { return a.clone(); }
        let w = a.replace("{res}", &res);
        if cfg!(windows) { w.replace('/', "\\") } else { w }
    }).collect();
    let mut c = if words[0] == "derpy" { Command::new(derpy) } else { Command::new(&words[0]) };
    c.args(&words[1..]);
    // Started from PowerShell 7, we'd pass on its PSModulePath, and Windows PowerShell 5.1 then can't load
    // its own modules (Get-ExecutionPolicy "could not be loaded"; CI first run, 12-08). Let 5.1 use its own.
    #[cfg(windows)]
    c.env_remove("PSModulePath");
    quiet(&mut c);
    c
}

/// derpy where DERPY_HOME says, else where the installer puts it, else on PATH.
fn find_derpy() -> Option<PathBuf> {
    let s = shell();
    let (name, known) = if cfg!(windows) { ("derpy.cmd", &s.find.windows) } else { ("derpy", &s.find.unix) };
    if let Ok(h) = std::env::var("DERPY_HOME") {
        let p = PathBuf::from(h).join("bin").join(name);
        if p.is_file() { return Some(p); }
    }
    let k = expand(known);
    if k.is_file() { return Some(k); }
    let path = std::env::var_os("PATH")?;
    std::env::split_paths(&path).map(|d| d.join(name)).find(|p| p.is_file())
}

fn setup_log() -> PathBuf { derpy_home().join("desktop-setup.log") }

/// The last lines of a text, without terminal colours.
fn tail(text: &str, n: usize) -> String {
    let mut clean = String::new();
    let mut esc = false;
    for ch in text.chars() {
        if ch == '\u{1b}' { esc = true; continue; }
        if esc { if ch.is_ascii_alphabetic() { esc = false; } continue; }
        clean.push(ch);
    }
    let lines: Vec<&str> = clean.lines().collect();
    lines[lines.len().saturating_sub(n)..].join("\n").trim_matches(|c| c == '\n' || c == '\r').trim_end().to_string()
}

fn wait_for_home(secs: u64) -> Option<(u16, String)> {
    let until = Instant::now() + Duration::from_secs(secs);
    while Instant::now() < until {
        if let Some(a) = live_home() { return Some(a); }
        std::thread::sleep(Duration::from_millis(300));
    }
    None
}

/// Reuse a running Home; else start one; else (first run, no derpy anywhere) run the normal installer.
fn ensure_home(res: &Path, show: &dyn Fn(&str)) -> Option<((u16, String), PathBuf)> {
    let s = shell();
    if let (Some(a), Some(d)) = (live_home(), find_derpy()) { return Some((a, d)); }
    let derpy = match find_derpy() {
        Some(d) => d,
        None => {
            show("setup");
            let argv = if cfg!(windows) { &s.setup.windows } else { &s.setup.unix };
            // The installer's own words go to a log, so a failure can be shown, not just "it didn't work".
            let _ = std::fs::create_dir_all(derpy_home());
            let log = std::fs::File::create(setup_log()).ok()?;
            let mut c = command(argv, Path::new("derpy"), res);
            c.stdout(log.try_clone().ok()?).stderr(log);
            let mut child = c.spawn().ok()?;
            let until = Instant::now() + Duration::from_secs(s.setup.wait_seconds);
            loop {
                if let Ok(Some(_)) = child.try_wait() { break; }
                if Instant::now() > until { let _ = child.kill(); return None; }
                std::thread::sleep(Duration::from_millis(500));
            }
            show("starting");
            find_derpy()?
        }
    };
    if live_home().is_none() { command(&s.home_command, &derpy, res).spawn().ok()?; }
    Some((wait_for_home(s.wait_seconds)?, derpy))
}

// ------------------------------------------------------------------------------------------------ windows

fn open_external(target: &str) {
    // A link is handed to the system as one argument, never through a shell: `cmd /C start` reparsed it, so a URL
    // holding `&` or `|` ran a second command (blind review run 1). Control characters, spaces and quotes have no place
    // in a link we open, so such a link is dropped rather than escaped. (Folder paths may hold spaces; they go to
    // explorer, open or xdg-open as one argument, also without a shell.)
    if target.starts_with("https://") && target.chars().any(|ch| ch.is_control() || ch.is_whitespace() || ch == '"') {
        return;
    }
    #[cfg(windows)] let mut c = if target.starts_with("https://") {
        let mut c = Command::new("rundll32"); c.args(["url.dll,FileProtocolHandler", target]); c
    } else { let mut c = Command::new("explorer"); c.arg(plain_path(Path::new(target))); c };
    #[cfg(target_os = "macos")] let mut c = { let mut c = Command::new("open"); c.arg(target); c };
    #[cfg(all(unix, not(target_os = "macos")))] let mut c = { let mut c = Command::new("xdg-open"); c.arg(target); c };
    let _ = quiet(&mut c).spawn();
}

fn port_of<R: Runtime>(app: &AppHandle<R>) -> Option<u16> {
    app.state::<State>().0.lock().ok()?.addr.as_ref().map(|a| a.0)
}

/// Where a window may go (shell.csv link,navigate = app-and-home): this app's own pages and Derpy Home on its port.
/// A page that tries to go anywhere else stays put (AG-P1-13c); an https link goes to the browser when link,other says so.
fn nav_ok(u: &tauri::Url, port: Option<u16>) -> bool {
    match (u.scheme(), u.host_str()) {
        ("tauri", Some("localhost")) => true,                                // this app's pages on macOS and Linux
        ("http" | "https", Some("tauri.localhost")) => u.port().is_none(),   // ... and on Windows (no other local port)
        ("http", Some("127.0.0.1")) => port.is_some() && u.port() == port,   // Derpy Home, once it answered
        ("about", None) => u.path() == "blank",
        _ => false,
    }
}

/// One window, built the same way for the first page and for every "open in a new tab" from Home.
fn home_window<R: Runtime>(app: &AppHandle<R>, url: WebviewUrl) -> tauri::Result<tauri::WebviewWindow<R>> {
    let s = shell();
    let n = WINDOWS.fetch_add(1, Ordering::SeqCst);
    let label = if n == 1 { "main".to_string() } else { format!("page{n}") };
    let handle = app.clone();
    let nav = app.clone();
    let save = user_dir().join(if safe_segment(&s.save_folder) { s.save_folder.as_str() } else { "Downloads" });
    let mut b = WebviewWindowBuilder::new(app, label, url);
    if !cfg!(target_os = "macos") { if let Ok(m) = app_menu(app) { b = b.menu(m); } }
    b.title(&s.title).inner_size(s.size[0], s.size[1]).min_inner_size(s.min[0], s.min[1])
        .on_document_title_changed(|w, t| {
            // Only Home's pages name the window; the local starting page leaves the face's own title alone.
            let local = w.url().map(|u| u.host_str() != Some("127.0.0.1")).unwrap_or(true);
            if !local && !t.trim().is_empty() { let _ = w.set_title(&t); }
        })
        .on_navigation(move |u| {
            let ok = nav_ok(u, port_of(&nav));
            if !ok && s.links.other == "browser" && u.scheme() == "https" { open_external(u.as_str()); }
            ok
        })
        .on_new_window(move |u, _features| {
            let port = port_of(&handle);
            let ours = port.is_some() && u.scheme() == "http" && u.host_str() == Some("127.0.0.1") && u.port() == port;
            if ours && s.links.home == "window" {
                // A fresh window (no opener link back), built off this callback so it can't block the page.
                let h = handle.clone();
                std::thread::spawn(move || { let _ = home_window(&h, WebviewUrl::External(u)); });
            } else if !ours && s.links.other == "browser" && u.scheme() == "https" {
                open_external(u.as_str());
            }
            // Denied, window.open() returns null, and Home then opens the page in this window instead.
            tauri::webview::NewWindowResponse::Deny
        })
        .on_download(move |_w, ev| {
            if let tauri::webview::DownloadEvent::Requested { url, destination } = ev {
                let name = destination.file_name().map(|n| n.to_owned())
                    .or_else(|| url.path_segments().and_then(|mut p| p.next_back()).map(Into::into))
                    .unwrap_or_else(|| "download".into());
                if !name.to_str().is_some_and(safe_segment) { return false; }
                let _ = std::fs::create_dir_all(&save);
                *destination = save.join(name);
            }
            true
        })
        .build()
}

fn enc(s: &str) -> String {
    s.bytes().map(|b| if b.is_ascii_alphanumeric() || b"-_.~".contains(&b) { (b as char).to_string() }
                      else { format!("%{b:02X}") }).collect()
}

/// A small window of this app's own (receipt.html) showing what a command said or what a file holds.
fn receipt<R: Runtime>(app: &AppHandle<R>, title: &str, what: &str, text: &str, ok: bool) { receipt_kind(app, title, what, text, ok, "output") }

fn receipt_kind<R: Runtime>(app: &AppHandle<R>, title: &str, what: &str, text: &str, ok: bool, kind: &str) {
    let (h, title, what, text, kind) = (app.clone(), title.to_string(), what.to_string(), text.to_string(), kind.to_string());
    std::thread::spawn(move || { open_receipt(&h, &title, &what, &text, ok, &kind); });
}

/// Builds a receipt window (call off the main thread). kind "running" shows a progress bar until fill_receipt.
fn open_receipt<R: Runtime>(app: &AppHandle<R>, title: &str, what: &str, text: &str, ok: bool, kind: &str)
    -> Option<tauri::WebviewWindow<R>> {
    let body = serde_json::json!({"title": title, "what": what, "text": text, "ok": ok, "kind": kind}).to_string();
    let n = WINDOWS.fetch_add(1, Ordering::SeqCst);
    let url = WebviewUrl::App(format!("receipt.html#{}", enc(&body)).into());
    WebviewWindowBuilder::new(app, format!("receipt{n}"), url).title(format!("{title} · {}", shell().title))
        .inner_size(760.0, 560.0).min_inner_size(420.0, 300.0)
        .on_navigation(|u| nav_ok(u, None))   // a receipt only ever shows receipt.html
        .build().ok()
}

/// Hands a running receipt its result. Sent twice, a moment apart, in case the page was still loading the first time.
fn fill_receipt<R: Runtime>(w: &tauri::WebviewWindow<R>, what: &str, text: &str, ok: bool) {
    let d = serde_json::json!({"what": what, "text": text, "ok": ok, "kind": "output"}).to_string();
    let js = format!("window.fill ? fill({d}) : (window.pending = {d})");
    let _ = w.eval(&js);
    std::thread::sleep(Duration::from_millis(1200));
    let _ = w.eval(&js);
}

fn show_main<R: Runtime>(app: &AppHandle<R>) {
    if let Some(w) = app.get_webview_window("main") { let _ = w.unminimize(); let _ = w.show(); let _ = w.set_focus(); }
}

// ------------------------------------------------------------------------------------------------ actions

fn run_action<R: Runtime>(app: &AppHandle<R>, label: &str, action: &str) {
    let s = shell();
    let win = app.get_webview_window("main");
    let (addr, derpy) = app.state::<State>().0.lock().map(|l| (l.addr.clone(), l.derpy.clone())).unwrap_or_default();
    let (kind, arg) = action.split_once(':').unwrap_or(("", ""));
    match (kind, arg) {
        ("go", path) => {
            show_main(app);
            if let (Some((p, _)), Some(w)) = (addr, win) {
                if let Ok(url) = format!("http://127.0.0.1:{p}{path}").parse::<tauri::Url>() {
                    if url.host_str() == Some("127.0.0.1") && url.port() == Some(p) { let _ = w.navigate(url); }
                }
            }
        }
        ("api", path) => if let Some((p, t)) = addr { home_http(p, &t, "POST", path, "{}"); },
        ("url", u) => open_external(u),
        ("os", "quit") => app.exit(0),
        ("os", "show") => show_main(app),
        ("os", "hide") => if let Some(w) = win { let _ = w.hide(); },
        ("os", "reload") => if let Some(w) = win { let _ = w.eval("location.reload()"); },
        ("os", "fullscreen") => if let Some(w) = win { let f = w.is_fullscreen().unwrap_or(false); let _ = w.set_fullscreen(!f); },
        ("open", spec) => match place_path(spec) {
            Some(p) if p.is_dir() => open_external(&p.to_string_lossy()),
            Some(p) => receipt(app, label, &p.to_string_lossy(),
                "This folder isn't there yet. It appears once this computer is linked or the team folder has synced \
                 (the five-minute check makes it).", false),
            None => receipt(app, label, spec, "No place for this on this computer yet.", false),
        },
        ("view", spec) => match place_path(spec) {
            Some(p) => match std::fs::read_to_string(&p) {
                Ok(t) => receipt_kind(app, label, &p.to_string_lossy(), &tail(&t, 400), true, "file"),
                Err(_) => receipt(app, label, &p.to_string_lossy(),
                    "Nothing here yet. The team folder's five-minute check writes it once this computer is linked.", false),
            },
            None => receipt(app, label, spec, "No place for this on this computer yet.", false),
        },
        ("derpy", key) => {
            let (Some(argv), Some(derpy)) = (s.allow.get(key), derpy.or_else(find_derpy)) else {
                return receipt(app, label, key, "derpy isn't installed on this computer yet.", false);
            };
            let busy = { let mut r = RUNNING.lock().unwrap(); !r.get_or_insert_with(HashSet::new).insert(key.to_string()) };
            if busy { return; }   // already running: its window is open and filling
            let (h, label, argv, key) = (app.clone(), label.to_string(), argv.clone(), key.to_string());
            std::thread::spawn(move || {
                let what = format!("derpy {}", argv.join(" "));
                // The window comes up at once with a progress bar; some of these read the whole shared folder.
                let w = open_receipt(&h, &label, &what, "", true, "running");
                let mut c = Command::new(&derpy);
                c.args(&argv);
                quiet(&mut c).stdout(Stdio::piped()).stderr(Stdio::piped());
                let (text, ok) = match c.output() {
                    Ok(o) => (tail(&format!("{}{}", String::from_utf8_lossy(&o.stdout), String::from_utf8_lossy(&o.stderr)), 200),
                              o.status.success()),
                    Err(e) => (e.to_string(), false),
                };
                if let Some(r) = RUNNING.lock().unwrap().as_mut() { r.remove(&key); }
                refresh_tooltip(&h);
                match w { Some(w) => fill_receipt(&w, &what, &text, ok), None => receipt(&h, &label, &what, &text, ok) }
            });
        }
        _ => {}
    }
}

fn build_items<R: Runtime, M: Manager<R>>(app: &M, items: &[Item], prefix: &str)
    -> tauri::Result<Vec<Box<dyn IsMenuItem<R>>>> {
    let mut out: Vec<Box<dyn IsMenuItem<R>>> = Vec::new();
    for it in items {
        if it.action == "sep:" { out.push(Box::new(PredefinedMenuItem::separator(app)?)); continue; }
        let accel = if it.accel.is_empty() { None } else { Some(it.accel.as_str()) };
        out.push(Box::new(MenuItem::with_id(app, format!("{prefix}{}", it.id), &it.label, true, accel)?));
    }
    Ok(out)
}

fn on_menu<R: Runtime>(app: &AppHandle<R>, id: &str) {
    let s = shell();
    let found = if let Some(t) = id.strip_prefix("tray:") { s.tray.iter().find(|i| i.id == t) }
                else { s.menus.iter().flat_map(|m| m.items.iter()).find(|i| i.id == id) };
    if let Some(it) = found { run_action(app, &it.label, &it.action); }
}

fn refresh_tooltip<R: Runtime>(app: &AppHandle<R>) {
    if let Some(t) = app.tray_by_id("main") { let _ = t.set_tooltip(Some(tooltip_text())); }
}

/// The window menu, from the rows; each Home window gets its own copy (receipts get none).
fn app_menu<R: Runtime, M: Manager<R>>(app: &M) -> tauri::Result<Menu<R>> {
    let mut tops = Vec::new();
    for m in &shell().menus {
        let items = build_items(app, &m.items, "")?;
        let refs: Vec<&dyn IsMenuItem<R>> = items.iter().map(|b| b.as_ref()).collect();
        tops.push(Submenu::with_items(app, &m.title, true, &refs)?);
    }
    let refs: Vec<&dyn IsMenuItem<R>> = tops.iter().map(|i| i as _).collect();
    Menu::with_items(app, &refs)
}

/// The tray's hover text, from a row: {cfg:key|fallback}, {home} (up/off), {awake} (helpers that wake).
fn tooltip_text() -> String {
    let cfg = config();
    render_tooltip(&shell().tooltip, &cfg)
}

fn render_tooltip(template: &str, cfg: &serde_json::Value) -> String {
    let mut s = template.to_owned();
    // Inserted values are literal text. Only scan the remaining template.
    let mut cursor = 0;
    while let Some(offset) = s[cursor..].find('{') {
        let i = cursor + offset;
        let Some(j) = s[i..].find('}') else { break };
        let tok = &s[i + 1..i + j];
        let val = if tok == "home" { if live_home().is_some() { "up".into() } else { "off".into() } }
            else if tok == "awake" {
                let on: Vec<&str> = cfg.get("wake_apps").and_then(|v| v.as_array()).map(|a| a.iter().filter_map(|x| x.as_str()).collect()).unwrap_or_default();
                let off: Vec<&str> = cfg.get("wake_off").and_then(|v| v.as_array()).map(|a| a.iter().filter_map(|x| x.as_str()).collect()).unwrap_or_default();
                let awake: Vec<&str> = on.into_iter().filter(|a| !off.contains(a)).collect();
                if awake.is_empty() { "paused".into() } else { awake.join(", ") }
            } else if let Some(rest) = tok.strip_prefix("cfg:") {
                let (k, dflt) = rest.split_once('|').unwrap_or((rest, ""));
                cfg_str(cfg, k).unwrap_or_else(|| dflt.to_string())
            } else { String::new() };
        s.replace_range(i..=i + j, &val);
        cursor = i + val.len();
    }
    s
}

#[test]
fn tooltip_values_are_literal() {
    let cfg = serde_json::json!({"name": "É{cfg:name}", "empty": ""});
    assert_eq!(render_tooltip("{cfg:name}{cfg:empty}{cfg:none|ok}", &cfg), "É{cfg:name}ok");
}

fn bring_in<R: Runtime>(app: &AppHandle<R>, files: Vec<String>) {
    let (h, s) = (app.clone(), shell());
    std::thread::spawn(move || {
        let (derpy, addr) = h.state::<State>().0.lock().map(|l| (l.derpy.clone(), l.addr.clone())).unwrap_or_default();
        let Some(derpy) = derpy else { return };
        let res = h.path().resource_dir().unwrap_or_default();
        for f in &files { if let Ok(mut ch) = command(&s.bring_in, &derpy, &res).arg(f).spawn() { let _ = ch.wait(); } }
        if let (Some((p, t)), Some(w)) = (addr, h.get_webview_window("main")) {
            let _ = w.navigate(format!("http://127.0.0.1:{p}/?t={t}").parse().unwrap());
        }
        show_main(&h);
    });
}

fn file_args(args: impl Iterator<Item = String>) -> Vec<String> {
    let s = shell();
    args.filter(|a| s.file_exts.iter().any(|e| a.to_lowercase().ends_with(&format!(".{e}"))))
        .filter(|a| Path::new(a).is_file()).collect()
}

fn main() {
    let s = shell();
    let files = file_args(std::env::args().skip(1));

    tauri::Builder::default()
        // A second launch (another double-click, a file opened with the app) comes here instead.
        .plugin(tauri_plugin_single_instance::init(|app, args, _cwd| {
            let f = file_args(args.into_iter().skip(1));
            if f.is_empty() { show_main(app) } else { bring_in(app, f) }
        }))
        .manage(State(Mutex::new(Live::default())))
        .setup(move |app| {
            // macOS has one menu bar for the app; elsewhere each Home window carries its own (see home_window).
            if cfg!(target_os = "macos") { app.set_menu(app_menu(app)?)?; }

            if !s.tray.is_empty() {
                let items = build_items(app, &s.tray, "tray:")?;
                let refs: Vec<&dyn IsMenuItem<_>> = items.iter().map(|b| b.as_ref()).collect();
                let menu = Menu::with_items(app, &refs)?;
                let mut tb = TrayIconBuilder::with_id("main").menu(&menu).show_menu_on_left_click(false)
                    .tooltip(&s.title)
                    // No on_menu_event here: menu events are app-wide, and the Builder's handler already takes "tray:" ids.
                    .on_tray_icon_event(|tray, ev| {
                        if let TrayIconEvent::Click { button: MouseButton::Left, button_state: MouseButtonState::Up, .. } = ev {
                            show_main(tray.app_handle());
                        }
                    });
                if let Some(icon) = app.default_window_icon() { tb = tb.icon(icon.clone()); }
                tb.build(app)?;
                let h = app.handle().clone();
                std::thread::spawn(move || loop {
                    refresh_tooltip(&h);
                    std::thread::sleep(Duration::from_secs(s.tooltip_seconds.max(5)));
                });
            }

            // The window opens at once on a small local page, then moves to Home when Home answers.
            let win = home_window(app.handle(), WebviewUrl::App("index.html".into()))?;
            let res = app.path().resource_dir().unwrap_or_default();
            let (handle, files) = (app.handle().clone(), files.clone());
            std::thread::spawn(move || {
                let show = |state: &str| { let _ = win.eval(format!("show({state:?})")); };
                std::thread::sleep(Duration::from_millis(300)); // let the starting page load
                match ensure_home(&res, &show) {
                    Some(((p, t), derpy)) => {
                        *handle.state::<State>().0.lock().unwrap() = Live { addr: Some((p, t.clone())), derpy: Some(derpy) };
                        refresh_tooltip(&handle);   // "Home up" now, not at the next half-minute tick
                        if files.is_empty() {
                            let _ = win.navigate(format!("http://127.0.0.1:{p}/?t={t}").parse().unwrap());
                        } else {
                            // Files double-clicked in the OS go through the same door as everything else.
                            bring_in(&handle, files);
                        }
                    }
                    None => {
                        let why = tail(&std::fs::read_to_string(setup_log()).unwrap_or_default(), 6);
                        let _ = win.eval(format!("show('help', {why:?})"));
                    }
                }
            });
            Ok(())
        })
        .on_menu_event(|app, ev| on_menu(app, &ev.id().0))
        .on_window_event(|w, ev| {
            // Derpy Desktop keeps living in the tray when its window closes; Studio quits.
            if let WindowEvent::CloseRequested { api, .. } = ev {
                if w.label() == "main" && shell().close == "hide" { api.prevent_close(); let _ = w.hide(); }
            }
        })
        .run(tauri::generate_context!())
        .expect("DERPYBase desktop failed to start");
}
