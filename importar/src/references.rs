//! Only read the individually verified, non-encrypted resources used for
//! Workshop registration. Each archive offset is specific to title 1.0.2.1.
use super::{err, Result};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs,
    io::{Read, Seek, SeekFrom},
    path::Path,
};
type Entry = (String, u64, usize, String);
fn digest(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}
fn inflate(raw: &[u8], size: usize) -> Option<Vec<u8>> {
    let mut bytes = Vec::with_capacity(size);
    let mut at = 0;
    while bytes.len() < size {
        let len = (size - bytes.len()).min(65536);
        let chunk = raw.get(at..)?;
        let mut z = flate2::bufread::ZlibDecoder::new(chunk);
        let start = bytes.len();
        let decoded = z
            .by_ref()
            .take((size - start) as u64 + 1)
            .read_to_end(&mut bytes);
        if decoded.is_ok_and(|n| n > 0 && n <= size - start) {
            at += z.total_in() as usize;
        } else {
            // Some pages are stored uncompressed. The whole resource must
            // still match the pinned digest before it can be used.
            bytes.truncate(start);
            bytes.extend_from_slice(chunk.get(..len)?);
            at += len;
        }
        at = at.next_multiple_of(16);
    }
    Some(bytes)
}
type Index = BTreeMap<String, Entry>;

fn manual_index() -> Result<BTreeMap<String, Index>> {
    serde_json::from_str(include_str!("donors-1.0.2.1.json")).map_err(err)
}

fn extract_entries(game: &Path, folder: &Path, index: Index) -> Result<()> {
    for (rel, (archive, offset, len, expected)) in index {
        let p = folder.join(&rel);
        if p.metadata().is_ok_and(|m| m.len() == len as u64)
            && digest(&fs::read(&p).map_err(err)?) == expected
        {
            continue;
        }
        let mut f = fs::File::open(game.join(format!("{archive}.rpf"))).map_err(err)?;
        f.seek(SeekFrom::Start(offset)).map_err(err)?;
        let mut raw = Vec::new();
        f.take(len as u64 + 500000)
            .read_to_end(&mut raw)
            .map_err(err)?;
        let bytes=inflate(&raw,len).filter(|b|digest(b)==expected).ok_or_else(||format!("Unsupported or incomplete GTA VI files. Expected 1.0.2.1 ({archive}.rpf, {rel})."))?;
        let parent = p.parent().unwrap();
        fs::create_dir_all(parent).map_err(err)?;
        let mut file = tempfile::NamedTempFile::new_in(parent).map_err(err)?;
        std::io::Write::write_all(&mut file, &bytes).map_err(err)?;
        file.persist(&p).map_err(err)?;
    }
    Ok(())
}

pub fn extract(game: &Path, folder: &Path, donor: Option<&str>, registering: bool) -> Result<()> {
    let mut index: Index =
        serde_json::from_str(include_str!("stock-1.0.2.1.json")).map_err(err)?;
    // Rebuilding the shared document needs every active class registry.
    // Only converting a model needs its individual skeleton and private records.
    let mut manual = manual_index()?;
    let selected = donor.filter(|&n| n != "shared").and_then(|n| manual.remove(n));
    if registering || selected.is_some() {
        index.extend(manual.remove("shared").ok_or("Missing class registry index")?);
    }
    if let Some(entries) = selected {
        index.extend(entries);
    }
    extract_entries(game, folder, index)?;
    for (class, name) in [
        ("cars_sport", "hash_9191815442ab1459.zmt"),
        ("flyers", "hash_1b2625ac358ca213.zmt"),
    ] {
        let src = folder.join("native").join(class).join(name);
        let dst = folder.join(format!("vehicles_{class}.psin"));
        if fs::read(&dst).ok() != Some(fs::read(&src).map_err(err)?) {
            fs::copy(src, dst).map_err(err)?;
        }
    }
    Ok(())
}
