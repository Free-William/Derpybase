// DERPYBase Studio desktop shell. Everything it shows is Derpy Home (derpy.py) and the pages Home serves;
// its name, window, menus, shortcuts, file types, link/download rules and first-run setup come from
// shell.csv via gen.py -> shell.json. No JS bridge: pages get no Tauri API, so a page can do nothing here
// a browser tab couldn't.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use serde::Deserialize;
use std::io::{Read, Write};
use std::net::TcpStream;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Mutex;
use std::time::{Duration, Instant};
use tauri::menu::{Menu, MenuItem, Submenu};
use tauri::{Manager, WebviewUrl, WebviewWindowBuilder};

#[derive(Deserialize, Clone)]
struct Item { id: String, label: String, action: String, accel: String }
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
    title: String, size: [f64; 2], min: [f64; 2], home_command: Vec<String>, bring_in: Vec<String>,
    wait_seconds: u64, menus: Vec<Top>, file_exts: Vec<String>, links: Links, save_folder: String,
    find: Find, setup: Setup,
}

/// Home's address once it answers: (port, token). Read by menus and new windows.
struct Addr(Mutex<Option<(u16, String)>>);

const SHELL_JSON: &str = include_str!("../shell.json");
static WINDOWS: AtomicUsize = AtomicUsize::new(1);

fn user_dir() -> PathBuf {
    PathBuf::from(std::env::var("USERPROFILE").or_else(|_| std::env::var("HOME")).unwrap_or_default())
}

fn expand(p: &str) -> PathBuf {
    let mut s = p.to_string();
    if let Some(rest) = s.strip_prefix("~/") { s = user_dir().join(rest).to_string_lossy().into_owned(); }
    if let Ok(l) = std::env::var("LOCALAPPDATA") { s = s.replace("%LOCALAPPDATA%", &l); }
    PathBuf::from(s)
}

fn derpy_home() -> PathBuf {
    if let Ok(h) = std::env::var("DERPY_HOME") { return PathBuf::from(h); }
    #[cfg(windows)]
    if let Ok(l) = std::env::var("LOCALAPPDATA") { return PathBuf::from(l).join("DERPYBase"); }
    user_dir().join(".derpybase")
}

/// Home keeps one port and token in config.json (readable only by you); we read them, never make our own.
fn home_addr() -> Option<(u16, String)> {
    let text = std::fs::read_to_string(derpy_home().join("config.json")).ok()?;
    let v: serde_json::Value = serde_json::from_str(text.trim_start_matches('\u{feff}')).ok()?;
    let token = v.get("home_token")?.as_str()?.to_string();
    let port = v.get("home_live_port").or(v.get("home_port"))?.as_u64()? as u16;
    Some((port, token))
}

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
    home_addr().filter(|(p, t)| home_http(*p, t, "GET", "/api/status", "") == Some(200))
}

fn quiet(cmd: &mut Command) -> &mut Command {
    #[cfg(windows)]
    { use std::os::windows::process::CommandExt; cmd.creation_flags(0x0800_0000); } // CREATE_NO_WINDOW
    cmd.stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null())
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

/// Windows hands back resource paths as \\?\C:\...; PowerShell 5.1 and cmd can't open those once a
/// forward slash is joined on (BEAST, 12-08). Strip the prefix, keep real UNC shares as \\server\share.
fn plain_path(p: &Path) -> String {
    let s = p.to_string_lossy().into_owned();
    if let Some(rest) = s.strip_prefix(r"\\?\UNC\") { return format!(r"\\{rest}"); }
    s.strip_prefix(r"\\?\").map(str::to_string).unwrap_or(s)
}

/// derpy where DERPY_HOME says, else where the installer puts it, else on PATH.
fn find_derpy(shell: &Shell) -> Option<PathBuf> {
    let (name, known) = if cfg!(windows) { ("derpy.cmd", &shell.find.windows) } else { ("derpy", &shell.find.unix) };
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

/// The last lines of the first-run log, without terminal colours, for the help page.
fn log_tail() -> String {
    let text = std::fs::read_to_string(setup_log()).unwrap_or_default();
    let mut clean = String::new();
    let mut esc = false;
    for ch in text.chars() {
        if ch == '\u{1b}' { esc = true; continue; }
        if esc { if ch.is_ascii_alphabetic() { esc = false; } continue; }
        clean.push(ch);
    }
    let lines: Vec<&str> = clean.lines().filter(|l| !l.trim().is_empty()).collect();
    lines[lines.len().saturating_sub(6)..].join("\n")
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
fn ensure_home(shell: &Shell, res: &Path, show: &dyn Fn(&str)) -> Option<((u16, String), PathBuf)> {
    if let (Some(a), Some(d)) = (live_home(), find_derpy(shell)) { return Some((a, d)); }
    let derpy = match find_derpy(shell) {
        Some(d) => d,
        None => {
            show("setup");
            let argv = if cfg!(windows) { &shell.setup.windows } else { &shell.setup.unix };
            // The installer's own words go to a log, so a failure can be shown, not just "it didn't work".
            let _ = std::fs::create_dir_all(derpy_home());
            let log = std::fs::File::create(setup_log()).ok()?;
            let mut c = command(argv, Path::new("derpy"), res);
            c.stdout(log.try_clone().ok()?).stderr(log);
            let mut child = c.spawn().ok()?;
            let until = Instant::now() + Duration::from_secs(shell.setup.wait_seconds);
            loop {
                if let Ok(Some(_)) = child.try_wait() { break; }
                if Instant::now() > until { let _ = child.kill(); return None; }
                std::thread::sleep(Duration::from_millis(500));
            }
            show("starting");
            find_derpy(shell)?
        }
    };
    if live_home().is_none() { command(&shell.home_command, &derpy, res).spawn().ok()?; }
    Some((wait_for_home(shell.wait_seconds)?, derpy))
}

fn open_external(url: &str) {
    #[cfg(windows)] let mut c = { let mut c = Command::new("cmd"); c.args(["/C", "start", "", url]); c };
    #[cfg(target_os = "macos")] let mut c = { let mut c = Command::new("open"); c.arg(url); c };
    #[cfg(all(unix, not(target_os = "macos")))] let mut c = { let mut c = Command::new("xdg-open"); c.arg(url); c };
    let _ = quiet(&mut c).spawn();
}

fn port_of<R: tauri::Runtime>(app: &tauri::AppHandle<R>) -> Option<u16> {
    app.state::<Addr>().0.lock().ok()?.as_ref().map(|a| a.0)
}

/// One window, built the same way for the first page and for every "open in a new tab" from Home.
fn home_window<R: tauri::Runtime>(app: &tauri::AppHandle<R>, shell: &Shell, url: WebviewUrl)
    -> tauri::Result<tauri::WebviewWindow<R>> {
    let n = WINDOWS.fetch_add(1, Ordering::SeqCst);
    let label = if n == 1 { "main".to_string() } else { format!("page{n}") };
    let (handle, s) = (app.clone(), shell.clone());
    let save = user_dir().join(&shell.save_folder);
    WebviewWindowBuilder::new(app, label, url)
        .title(&shell.title).inner_size(shell.size[0], shell.size[1]).min_inner_size(shell.min[0], shell.min[1])
        .on_document_title_changed(|w, t| { let _ = w.set_title(&t); })
        .on_new_window(move |u, _features| {
            let port = port_of(&handle);
            let ours = port.is_some() && u.host_str() == Some("127.0.0.1") && u.port() == port;
            if ours && s.links.home == "window" {
                // A fresh window (no opener link back), built off this callback so it can't block the page.
                let (h, s) = (handle.clone(), s.clone());
                std::thread::spawn(move || { let _ = home_window(&h, &s, WebviewUrl::External(u)); });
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
                let _ = std::fs::create_dir_all(&save);
                *destination = save.join(name);
            }
            true
        })
        .build()
}

fn main() {
    let shell: Shell = serde_json::from_str(SHELL_JSON).expect("shell.json (run gen.py)");
    let files: Vec<String> = std::env::args().skip(1)
        .filter(|a| shell.file_exts.iter().any(|e| a.to_lowercase().ends_with(&format!(".{e}"))))
        .filter(|a| Path::new(a).is_file()).collect();

    let s2 = shell.clone();
    tauri::Builder::default()
        .manage(Addr(Mutex::new(None)))
        .setup(move |app| {
            let mut tops = Vec::new();
            for m in &s2.menus {
                let mut items = Vec::new();
                for it in &m.items {
                    let accel = if it.accel.is_empty() { None } else { Some(it.accel.as_str()) };
                    items.push(MenuItem::with_id(app, &it.id, &it.label, true, accel)?);
                }
                let refs: Vec<&dyn tauri::menu::IsMenuItem<_>> = items.iter().map(|i| i as _).collect();
                tops.push(Submenu::with_items(app, &m.title, true, &refs)?);
            }
            let refs: Vec<&dyn tauri::menu::IsMenuItem<_>> = tops.iter().map(|i| i as _).collect();
            app.set_menu(Menu::with_items(app, &refs)?)?;

            // The window opens at once on a small local page, then moves to Home when Home answers.
            let win = home_window(app.handle(), &s2, WebviewUrl::App("index.html".into()))?;
            let res = app.path().resource_dir().unwrap_or_default();
            let (handle, s3, files) = (app.handle().clone(), s2.clone(), files.clone());
            std::thread::spawn(move || {
                let show = |state: &str| { let _ = win.eval(format!("show({state:?})")); };
                std::thread::sleep(Duration::from_millis(300)); // let the starting page load
                match ensure_home(&s3, &res, &show) {
                    Some(((p, t), derpy)) => {
                        // Files double-clicked in the OS go through the same door as everything else.
                        for f in &files {
                            let mut c = command(&s3.bring_in, &derpy, &res);
                            if let Ok(mut ch) = c.arg(f).spawn() { let _ = ch.wait(); }
                        }
                        *handle.state::<Addr>().0.lock().unwrap() = Some((p, t.clone()));
                        let _ = win.navigate(format!("http://127.0.0.1:{p}/?t={t}").parse().unwrap());
                    }
                    None => { let _ = win.eval(format!("show('help', {:?})", log_tail())); }
                }
            });
            Ok(())
        })
        .on_menu_event(move |app, ev| {
            let Some(it) = shell.menus.iter().flat_map(|m| m.items.iter()).find(|i| i.id == ev.id().0) else { return };
            let Some(win) = app.get_webview_window("main") else { return };
            let addr = app.state::<Addr>().0.lock().ok().and_then(|a| a.clone());
            let (kind, arg) = it.action.split_once(':').unwrap_or(("", ""));
            match (kind, arg) {
                ("go", path) => if let Some((p, _)) = addr { let _ = win.navigate(format!("http://127.0.0.1:{p}{path}").parse().unwrap()); },
                ("api", path) => if let Some((p, t)) = addr { home_http(p, &t, "POST", path, "{}"); },
                ("url", u) => open_external(u),
                ("os", "quit") => app.exit(0),
                ("os", "reload") => { let _ = win.eval("location.reload()"); }
                ("os", "fullscreen") => { let f = win.is_fullscreen().unwrap_or(false); let _ = win.set_fullscreen(!f); }
                _ => {}
            }
        })
        .run(tauri::generate_context!())
        .expect("DERPYBase Studio failed to start");
}
