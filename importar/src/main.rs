//! Pieza de MooConvert: saca los coches de GTA V de una carpeta, ZIP, 7z, RAR o dlc.rpf, y copia del juego los datos
//! de referencia que pide el conversor. Hecho a partir de Vehicle Workshop (Joe Jungmann, 0BSD).
mod archive;
mod references;
use std::path::{Path, PathBuf};

// la pide el lector de RAR
#[link(name = "advapi32")]
extern "system" {}

type Result<T> = std::result::Result<T, String>;
const LIMIT: u64 = 3 * 1024 * 1024 * 1024;

fn err(e: impl std::fmt::Display) -> String {
    e.to_string()
}
fn safe(s: &str) -> bool {
    let stem = s.split('.').next().unwrap_or("").to_ascii_lowercase();
    !s.is_empty()
        && s.len() <= 128
        && !s.starts_with('.')
        && !s.ends_with('.')
        && s.bytes().all(|c| c.is_ascii_alphanumeric() || b"_-+.".contains(&c))
        && !matches!(stem.as_str(), "con" | "prn" | "aux" | "nul")
        && !(stem.len() == 4 && (stem.starts_with("com") || stem.starts_with("lpt")) && stem.as_bytes()[3].is_ascii_digit())
}
/// The converter only takes these names for a car.
fn usable(model: &str) -> bool {
    safe(model) && model.bytes().all(|c| c.is_ascii_alphanumeric() || b"_-".contains(&c))
}

fn run(args: &[String]) -> Result<serde_json::Value> {
    match args {
        // importar <carpeta de coches> <rutas...>: los que ya estaban y los que no pueden entrar se dicen aparte
        [cmd, library, paths @ ..] if cmd == "importar" => {
            let library = Path::new(library);
            let paths: Vec<PathBuf> = paths.iter().map(PathBuf::from).collect();
            let catalog = archive::inspect_paths(&paths)?;
            let (old, new): (Vec<_>, Vec<_>) = catalog.names().into_iter().partition(|n| library.join(n).exists());
            let mut locked = Vec::new();
            let mut open = Vec::new();
            let mut unclear = Vec::new();
            for name in new {
                if !usable(&name) {
                    continue; // ya esta en unnamed
                }
                match catalog.is_locked(&name) {
                    Ok(true) => locked.push(name),
                    Ok(false) => open.push(name),
                    Err(_) => unclear.push(name),
                }
            }
            let (empty, repeated, unnamed, scripts) = (catalog.empty.clone(), catalog.repeated.clone(), catalog.unnamed.clone(), catalog.scripts.clone());
            if open.is_empty() && old.is_empty() && !locked.is_empty()
                && unclear.is_empty() && repeated.is_empty() && unnamed.is_empty() {
                return Err("PROTEGIDO".into());
            }
            Ok(serde_json::json!({"nuevos": catalog.publish(library, open)?, "ya_estaban": old, "cifrados": locked, "vacios": empty,
                "repetidos": repeated, "dudosos": unclear, "nombres": unnamed, "textos": scripts}))
        }
        [cmd, game, folder] if cmd == "referencias" => {
            references::extract(Path::new(game), Path::new(folder), None, true).map(|_| true.into())
        }
        [cmd, game, folder, donor] if cmd == "referencias" => {
            references::extract(Path::new(game), Path::new(folder), Some(donor), true).map(|_| true.into())
        }
        _ => Err("Orden desconocida".into()),
    }
}

fn main() {
    match run(&std::env::args().skip(1).collect::<Vec<_>>()) {
        Ok(v) => println!("{v}"),
        Err(e) => {
            eprintln!("{e}");
            std::process::exit(1)
        }
    }
}
