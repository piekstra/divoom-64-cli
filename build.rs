use std::fmt::Write as _;

fn main() {
    // Bake in the target triple for self-update asset selection.
    println!(
        "cargo:rustc-env=BUILD_TARGET={}",
        std::env::var("TARGET").unwrap()
    );
    scenes();
}

/// Lists every built-in design in src/render/scenes/ as SCENES, (name,
/// scene JSON) sorted by name, so a design is built in by adding its file.
fn scenes() {
    let dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("src/render/scenes");
    println!("cargo:rerun-if-changed={}", dir.display());
    let mut files: Vec<_> = std::fs::read_dir(&dir)
        .expect("src/render/scenes")
        .map(|e| e.expect("scene entry").path())
        .filter(|p| p.extension().is_some_and(|x| x == "json"))
        .collect();
    files.sort();
    let mut out = String::from("/// The built-in designs: (name, scene JSON), from src/render/scenes/.\npub const SCENES: &[(&str, &str)] = &[\n");
    for p in files {
        let name = p
            .file_stem()
            .and_then(|s| s.to_str())
            .expect("scene file name");
        assert!(
            name.chars()
                .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '-'),
            "scene file name `{name}` must be lowercase letters, digits and hyphens"
        );
        writeln!(
            out,
            "    ({name:?}, include_str!({:?})),",
            p.display().to_string()
        )
        .unwrap();
    }
    out.push_str("];\n");
    let dest = std::path::Path::new(&std::env::var("OUT_DIR").unwrap()).join("scenes.rs");
    std::fs::write(dest, out).expect("writing scenes.rs");
}
