// DERPYBase Studio desktop shell. Everything it shows is Derpy Home (derpy.py) and the pages Home serves;
// its name, window, menus, shortcuts and file types come from shell.csv via gen.py -> shell.json.
// No JS bridge: the pages get no Tauri API, so a page can do nothing here a browser tab couldn't.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use serde::Deserialize;
use std::io::{Read, Write};
use std::net::TcpStream;
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};
use tauri::menu::{Menu, MenuItem, Submenu};
use tauri::{Manager, WebviewUrl, WebviewWindowBuilder};

#[derive(Deserialize, Clone)]
struct Item { id: String, label: String, action: String, accel: String }
#[derive(Deserialize, Clone)]
struct Top { title: String, items: Vec<Item> }
#[derive(Deserialize, Clone)]
struct Shell {
    title: String, size: [f64; 2], min: [f64; 2], home_command: Vec<String>, bring_in: Vec<String>,
    wait_seconds: u64, menus: Vec<Top>, file_exts: Vec<String>, links: Links, save_folder: String,
}
#[derive(Deserialize, Clone)]
struct Links { home: String, other: String }

static WINDOWS: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(1);

fn user_dir() -> PathBuf {
    PathBuf::from(std::env::var("USERPROFILE").or_else(|_| std::env::var("HOME")).unwrap_or_default())
}

/// One window, built the same way for the first page and for every "open in a new tab" from Home.
fn home_window<R: tauri::Runtime, M: Manager<R>>(app: &M, shell: &Shell, port: Option<u16>, url: WebviewUrl)
    -> tauri::Result<tauri::WebviewWindow<R>> {
    let n = WINDOWS.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
    let label = if n == 1 { "main".to_string() } else { format!("page{n}") };
    let (handle, s) = (app.app_handle().clone(), shell.clone());
    let save = user_dir().join(&shell.save_folder);
    WebviewWindowBuilder::new(app, label, url)
        .title(&shell.title).inner_size(shell.size[0], shell.size[1]).min_inner_size(shell.min[0], shell.min[1])
        .on_document_title_changed(|w, t| { let _ = w.set_title(&t); })
        .on_new_window(move |u, _features| {
            let ours = port.is_some() && u.host_str() == Some("127.0.0.1") && u.port() == port;
            if ours && s.links.home == "window" {
                // A fresh window (no opener link back), built off this callback so it can't block the page.
                let (h, s) = (handle.clone(), s.clone());
                std::thread::spawn(move || { let _ = home_window(&h, &s, port, WebviewUrl::External(u)); });
            } else if !ours && s.links.other == "browser" && u.scheme() == "https" {
                open_external(u.as_str());
            }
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

const SHELL_JSON: &str = include_str!("../shell.json");

fn derpy_home() -> PathBuf {
    if let Ok(h) = std::env::var("DERPY_HOME") { return PathBuf::from(h); }
    #[cfg(windows)]
    if let Ok(l) = std::env::var("LOCALAPPDATA") { return PathBuf::from(l).join("DERPYBase"); }
    let home = std::env::var("HOME").or_else(|_| std::env::var("USERPROFILE")).unwrap_or_default();
    PathBuf::from(home).join(".derpybase")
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

fn quiet(cmd: &mut Command) -> &mut Command {
    #[cfg(windows)]
    { use std::os::windows::process::CommandExt; cmd.creation_flags(0x0800_0000); } // CREATE_NO_WINDOW
    cmd.stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null())
}

fn run(argv: &[String], extra: Option<&str>) -> std::io::Result<std::process::Child> {
    let mut c = Command::new(&argv[0]);
    c.args(&argv[1..]);
    if let Some(e) = extra { c.arg(e); }
    quiet(&mut c).spawn()
}

/// Reuse a running Home, or start one with home_command and wait for it.
fn ensure_home(shell: &Shell) -> Option<(u16, String)> {
    if let Some((p, t)) = home_addr() { if home_http(p, &t, "GET", "/api/status", "") == Some(200) { return Some((p, t)); } }
    run(&shell.home_command, None).ok()?;
    let until = Instant::now() + Duration::from_secs(shell.wait_seconds);
    while Instant::now() < until {
        std::thread::sleep(Duration::from_millis(250));
        if let Some((p, t)) = home_addr() { if home_http(p, &t, "GET", "/api/status", "") == Some(200) { return Some((p, t)); } }
    }
    None
}

fn open_external(url: &str) {
    #[cfg(windows)] let mut c = { let mut c = Command::new("cmd"); c.args(["/C", "start", "", url]); c };
    #[cfg(target_os = "macos")] let mut c = { let mut c = Command::new("open"); c.arg(url); c };
    #[cfg(all(unix, not(target_os = "macos")))] let mut c = { let mut c = Command::new("xdg-open"); c.arg(url); c };
    let _ = quiet(&mut c).spawn();
}

fn main() {
    let shell: Shell = serde_json::from_str(SHELL_JSON).expect("shell.json (run gen.py)");
    let files: Vec<String> = std::env::args().skip(1)
        .filter(|a| shell.file_exts.iter().any(|e| a.to_lowercase().ends_with(&format!(".{e}"))))
        .filter(|a| std::path::Path::new(a).is_file()).collect();
    let addr = ensure_home(&shell);
    // Files double-clicked in the OS go through the same door as everything else: derpy bring-in.
    for f in &files { if let Ok(mut ch) = run(&shell.bring_in, Some(f)) { let _ = ch.wait(); } }

    let s2 = shell.clone();
    tauri::Builder::default()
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

            let url = match &addr {
                Some((p, t)) => WebviewUrl::External(format!("http://127.0.0.1:{p}/?t={t}").parse().unwrap()),
                None => WebviewUrl::App("index.html".into()),
            };
            home_window(app, &s2, addr.as_ref().map(|a| a.0), url)?;
            app.manage(addr.clone());
            Ok(())
        })
        .on_menu_event(move |app, ev| {
            let Some(it) = shell.menus.iter().flat_map(|m| m.items.iter()).find(|i| i.id == ev.id().0) else { return };
            let Some(win) = app.get_webview_window("main") else { return };
            let addr = app.state::<Option<(u16, String)>>().inner().clone();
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
