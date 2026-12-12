// Bake the chosen face's rows (faces/<face>.json, made by gen.py) into the program: DERPY_FACE=derpy for Derpy
// Desktop, studio by default.
fn main() {
    println!("cargo:rerun-if-env-changed=DERPY_FACE");
    let face = std::env::var("DERPY_FACE").unwrap_or_else(|_| "studio".into());
    let src = format!("../faces/{face}.json");
    println!("cargo:rerun-if-changed={src}");
    let out = std::path::Path::new(&std::env::var("OUT_DIR").unwrap()).join("shell.json");
    std::fs::copy(&src, out).unwrap_or_else(|e| panic!("{src}: {e} (run python modules/desktop/gen.py)"));
    tauri_build::build()
}
