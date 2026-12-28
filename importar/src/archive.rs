//! Read loose assets and open GTA V RPF7 archives. No external unpacker.
#[path = "body_kit.rs"]
mod body_kit;
use super::{err, safe, Result, LIMIT};
use flate2::read::DeflateDecoder;
use sevenz_rust2::{ArchiveReader, BlockDecoder, Password};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    io::{Cursor, Read, Seek, Write},
    path::{Path, PathBuf},
};

const MAX_FILES: usize = 20_000;
const MAX_ENGINE_BYTES: usize = 32 * 1024 * 1024;
const MAX_NESTED_ENTRIES: usize = 65_536;
const MAX_SCRIPT_BYTES: u64 = 1024 * 1024;
const MAX_SCRIPTS_BYTES: usize = 16 * 1024 * 1024;

// Keep the original recordings and both GTA V routing tables together. These
// are import sources only. They cannot be mounted as GTA VI sound records.
const AUDIO_SUFFIXES: [&str; 4] = [".awc", "_npc.awc", "_game.dat151.rel", "_sounds.dat54.rel"];

fn audio_source(name: &str) -> bool {
    AUDIO_SUFFIXES.iter().any(|suffix| name.ends_with(suffix))
}

fn audio_key(model: &str, meta: Option<&&[u8]>) -> String {
    let Some(doc) = meta.and_then(|data| std::str::from_utf8(data).ok())
        .and_then(|text| roxmltree::Document::parse(text).ok()) else {
        return model.to_ascii_lowercase();
    };
    let Some(row) = doc.descendants().find(|n| n.has_tag_name("Item") && n.children()
        .any(|c| c.has_tag_name("modelName") && c.text().is_some_and(|s| s.trim().eq_ignore_ascii_case(model)))) else {
        return model.to_ascii_lowercase();
    };
    row.children().find(|n| n.has_tag_name("audioNameHash"))
        .and_then(|n| n.text())
        .map(str::trim).filter(|s| safe(s) && !s.eq_ignore_ascii_case("null")).unwrap_or(model).to_ascii_lowercase()
}

fn asset(name: &str) -> bool {
    [".yft", ".ytd", ".meta", ".gxt2"].iter().any(|s| name.ends_with(s))
        || audio_source(name)
}

fn wanted(name: &str) -> bool {
    asset(name) || name.ends_with(".rpf")
}

fn base(raw: &str) -> Result<String> {
    if raw.starts_with(['/', '\\'])
        || raw.contains(':')
        || raw.split(['/', '\\']).any(|s| s == "..")
    {
        return Err("Unsafe archive path.".into());
    }
    Ok(raw
        .rsplit(['/', '\\'])
        .next()
        .unwrap_or("")
        .to_ascii_lowercase())
}

fn script(name: &str) -> bool {
    name.to_ascii_lowercase().ends_with(".lua")
}

/// Coches cifrados por su autor (FiveM Asset Escrow): se avisa, no se tocan.
fn locked(data: &[u8]) -> bool {
    data.starts_with(b"FXAP")
}

fn read_exact_size(reader: &mut dyn Read, size: u64) -> Result<Vec<u8>> {
    if size == 0 || size > LIMIT {
        return Err("Empty or oversized asset.".into());
    }
    let mut data = Vec::new();
    reader.take(size + 1).read_to_end(&mut data).map_err(err)?;
    if data.len() as u64 != size {
        return Err("Unexpected archive entry length.".into());
    }
    Ok(data)
}

#[derive(Default)]
struct Assets {
    branch: Option<String>,
    files: BTreeMap<String, Vec<u8>>,
    attachments: BTreeMap<String, BTreeMap<String, Vec<u8>>>,
    // Names only. A nested archive can fail after publishing several entries.
    inserted: Vec<(Option<String>, String)>,
    size: u64,
}
impl Assets {
    // Language archives commonly all contain a file named global.gxt2.
    // Preserve their precedence without trusting the archive as a path.
    fn add_asset(&mut self, container: &str, name: String, data: Vec<u8>) -> Result<()> {
        if !safe(&name) {
            return Ok(());
        }
        if audio_source(&name) {
            let header: &[u8] = if name.ends_with(".awc") {
                b"ADAT"
            } else if name.ends_with(".dat151.rel") {
                &[151, 0, 0, 0]
            } else {
                &[54, 0, 0, 0]
            };
            if !safe(&name) || !data.starts_with(header) || data.len() > MAX_ENGINE_BYTES
                || self.files.contains_key(&name) {
                return Ok(());
            }
        }
        if name.ends_with(".gxt2") {
            let lower = container.to_ascii_lowercase();
            let rank = if lower.contains("american") || lower.contains("english") {
                0
            } else if lower.contains("lang/") || lower.ends_with("dlc.rpf") { 2 } else { 1 };
            let file = format!("labels-{rank}-{:04}.gxt2", self.files.len());
            return self.add(file, data);
        }
        self.add(name, data)
    }

    fn rollback(&mut self, checkpoint: usize) {
        for (owner, name) in self.inserted.drain(checkpoint..) {
            let files = match owner {
                Some(key) => self.attachments.get_mut(&key).unwrap(),
                None => &mut self.files,
            };
            if let Some(data) = files.remove(&name) {
                self.size -= data.len() as u64;
            }
        }
    }

    fn add(&mut self, name: String, data: Vec<u8>) -> Result<()> {
        self.size += data.len() as u64;
        if self.size > LIMIT || self.inserted.len() >= MAX_FILES {
            return Err("Too many extracted assets.".into());
        }
        if !safe(&name) || self.files.contains_key(&name) {
            return Err(format!("Unsafe or duplicate asset name — {name}"));
        }
        self.inserted.push((None, name.clone()));
        self.files.insert(name, data);
        Ok(())
    }

    fn add_attachment(&mut self, base: &str, name: String, data: Vec<u8>) -> Result<()> {
        self.size += data.len() as u64;
        let count = self.inserted.len();
        if self.size > LIMIT || count >= MAX_FILES {
            return Err("Too many extracted assets.".into());
        }
        let parts = self.attachments.entry(base.to_owned()).or_default();
        if !safe(base)
            || !safe(&name)
            || self.files.contains_key(&name)
            || parts.contains_key(&name)
        {
            return Err(format!("Unsafe or duplicate asset name — {name}"));
        }
        self.inserted.push((Some(base.to_owned()), name.clone()));
        parts.insert(name, data);
        Ok(())
    }
}

fn model(file: &str) -> Option<&str> {
    let stem = file.strip_suffix(".yft")?;
    Some(
        stem.strip_suffix("_hi")
            .or_else(|| stem.strip_suffix("_mid"))
            .unwrap_or(stem),
    )
}

/// The files that are only this model's, to tell a copy from another version.
fn own_files<'a>(group: &'a Assets, name: &str) -> BTreeMap<&'a str, &'a [u8]> {
    group.files.iter()
        .filter(|(file, _)| model(file) == Some(name)
            || file.strip_suffix(".ytd").is_some_and(|s| s.strip_suffix("+hi").unwrap_or(s) == name))
        .map(|(file, bytes)| (file.as_str(), bytes.as_slice())).collect()
}

fn extract_tag_texts(slice: &str, tag: &str, out: &mut BTreeSet<String>) {
    let open = format!("<{tag}>");
    let close = format!("</{tag}>");
    let mut rest = slice;
    while let Some(start) = rest.find(&open) {
        let after_open = &rest[start + open.len()..];
        let Some(end) = after_open.find(&close) else { break };
        let value = after_open[..end].trim().to_ascii_lowercase();
        if !value.is_empty() {
            out.insert(value);
        }
        rest = &after_open[end + close.len()..];
    }
}

fn parse_carcols_mod_names(bytes: &[u8]) -> BTreeSet<String> {
    let text = String::from_utf8_lossy(bytes);
    let mut stripped = String::with_capacity(text.len());
    let mut rest = text.trim_start_matches('\u{feff}');
    while let Some(start) = rest.find("<!--") {
        stripped.push_str(&rest[..start]);
        if let Some(end) = rest[start + 4..].find("-->") {
            rest = &rest[start + 4 + end + 3..];
        } else {
            rest = "";
            break;
        }
    }
    stripped.push_str(rest);

    let mut out = BTreeSet::new();
    for section in ["visibleMods", "linkMods"] {
        let open = format!("<{section}>");
        let close = format!("</{section}>");
        let mut s = stripped.as_str();
        while let Some(start) = s.find(&open) {
            let after_open = &s[start + open.len()..];
            let Some(end) = after_open.find(&close) else { break };
            extract_tag_texts(&after_open[..end], "modelName", &mut out);
            s = &after_open[end + close.len()..];
        }
    }
    let mut s = stripped.as_str();
    while let Some(start) = s.find("<linkedModels>") {
        let after_open = &s[start + "<linkedModels>".len()..];
        let Some(end) = after_open.find("</linkedModels>") else { break };
        extract_tag_texts(&after_open[..end], "Item", &mut out);
        s = &after_open[end + "</linkedModels>".len()..];
    }
    out
}

fn carcols_kit_parts(model: &str, variations: &[u8], carcols: &[u8]) -> BTreeSet<String> {
    let mut kits = BTreeSet::new();
    if let Ok(text) = std::str::from_utf8(variations) {
        if let Ok(doc) = roxmltree::Document::parse(text) {
            for item in doc.descendants().filter(|n| n.has_tag_name("Item")) {
                let Some(m) = item
                    .children()
                    .find(|n| n.has_tag_name("modelName"))
                    .and_then(|n| n.text())
                else {
                    continue;
                };
                if !m.trim().eq_ignore_ascii_case(model) {
                    continue;
                }
                if let Some(knode) = item.children().find(|n| n.has_tag_name("kits")) {
                    for k in knode.descendants().filter(|n| n.has_tag_name("Item")) {
                        if let Some(t) = k.text().map(str::trim).filter(|t| !t.is_empty()) {
                            kits.insert(t.to_ascii_lowercase());
                        }
                    }
                }
            }
        }
    }
    if kits.is_empty() {
        return BTreeSet::new();
    }
    let mut out = BTreeSet::new();
    let Ok(text) = std::str::from_utf8(carcols) else {
        return out;
    };
    let Ok(doc) = roxmltree::Document::parse(text) else {
        return out;
    };
    for kit in doc.descendants().filter(|n| n.has_tag_name("Item")) {
        let Some(kname) = kit
            .children()
            .find(|n| n.has_tag_name("kitName"))
            .and_then(|n| n.text())
            .map(|s| s.trim().to_ascii_lowercase())
        else {
            continue;
        };
        if !kits.is_empty() && !kits.contains(&kname) {
            continue;
        }
        for section in ["visibleMods", "linkMods"] {
            if let Some(sec) = kit.children().find(|n| n.has_tag_name(section)) {
                for node in sec.descendants() {
                    if node.has_tag_name("modelName") || node.parent().is_some_and(|p| p.has_tag_name("linkedModels")) && node.has_tag_name("Item") {
                        if let Some(t) = node.text().map(str::trim).filter(|t| !t.is_empty()) {
                            out.insert(t.to_ascii_lowercase());
                        }
                    }
                }
            }
        }
    }
    out
}

// Scope identical metadata names to their source folder or top-level DLC.
// Archive paths are only keys here, never filesystem destinations.
#[derive(Default)]
struct Package {
    groups: BTreeMap<String, Assets>,
    models: BTreeMap<String, String>,
    // Models found with different files in several folders: none of them is taken.
    repeated: BTreeSet<String>,
    mod_parts: BTreeSet<String>,
}

impl Package {
    fn index(&mut self) -> Result<()> {
        let mut copies: Vec<(String, String)> = Vec::new();
        for (scope, assets) in &self.groups {
            for name in assets.files.keys().filter_map(|f| model(f)) {
                if !safe(name) {
                    return Err("Invalid model name.".into());
                }
                // The first folder is kept. Its copies are compared below.
                let first = self.models.entry(name.into()).or_insert_with(|| scope.clone());
                if first != scope && copies.last().is_none_or(|(n, s)| n != name || s != scope) {
                    copies.push((name.into(), scope.clone()));
                }
            }
        }
        if self.models.len() > 1 {
            let mut mod_names = BTreeSet::new();
            for group in self.groups.values() {
                if let Some(bytes) = group.files.get("carcols.meta") {
                    mod_names.extend(parse_carcols_mod_names(bytes));
                }
            }
            if !mod_names.is_empty() {
                for name in self.models.keys().cloned().collect::<Vec<_>>() {
                    if mod_names.contains(&name) {
                        self.models.remove(&name);
                        self.mod_parts.insert(name);
                    }
                }
            }
        }
        self.keep_loose_props();
        // Associate data/ with its sibling stream/ using the nearest common
        // ancestor. A folder outside all vehicle branches is shared.
        let mut scopes: BTreeSet<_> = self.models.values().cloned().collect();
        // Two cars may use the same name for a tuning part. That is not a repeated car.
        copies.retain(|(name, _)| self.models.contains_key(name));
        for (name, scope) in copies {
            if own_files(&self.groups[&self.models[&name]], &name) != own_files(&self.groups[&scope], &name) {
                self.repeated.insert(name);
            }
            scopes.insert(scope);
        }
        self.models.retain(|name, _| !self.repeated.contains(name));
        let mut branches = BTreeSet::new();
        for scope in &scopes {
            branches.insert(scope.as_str());
            let mut parent = scope.as_str();
            while let Some((prefix, _)) = parent.rsplit_once('/') {
                if !branches.insert(prefix) {
                    break;
                }
                parent = prefix;
            }
        }
        for (folder, group) in &mut self.groups {
            if scopes.contains(folder) {
                continue;
            }
            let mut prefix = folder.as_str();
            while !prefix.is_empty() && !branches.contains(prefix) {
                prefix = prefix.rsplit_once('/').map_or("", |(dir, _)| dir);
            }
            if !prefix.is_empty() {
                group.branch = Some(prefix.to_owned());
            }
        }
        Ok(())
    }

    /// Some cars ship loose props, such as air fresheners, beside their body. A model is one of these when a car in the
    /// same folder is in vehicles.meta, the model is not, and it has no textures or high detail file of its own.
    fn keep_loose_props(&mut self) {
        let mut declared = BTreeSet::new();
        for bytes in self.groups.values().filter_map(|g| g.files.get("vehicles.meta")) {
            extract_tag_texts(&String::from_utf8_lossy(bytes), "modelName", &mut declared);
        }
        let cars: BTreeSet<_> = self.models.iter()
            .filter(|(name, _)| declared.contains(*name))
            .map(|(_, scope)| scope.clone()).collect();
        let props: Vec<_> = self.models.iter()
            .filter(|(name, scope)| {
                let files = &self.groups[*scope].files;
                cars.contains(*scope) && !declared.contains(*name)
                    && ![".ytd", "+hi.ytd", "_hi.yft"].iter().any(|end| files.contains_key(&format!("{name}{end}")))
            })
            .map(|(name, _)| name.clone()).collect();
        for name in props {
            self.models.remove(&name);
            self.mod_parts.insert(name);
        }
    }

    fn files(&self, name: &str) -> Result<BTreeMap<&str, &[u8]>> {
        let scope = self.models.get(name).ok_or("Unknown vehicle selection.")?;
        let mut files = BTreeMap::new();
        let mut attachments = Vec::new();
        let mut metas: BTreeMap<&str, Vec<&[u8]>> = BTreeMap::new();
        for (folder, group) in &self.groups {
            // Include shared data folders and tuning-only folders, but never take a sibling vehicle's metadata.
            if folder != scope
                && group
                    .files
                    .keys()
                    .filter_map(|f| model(f))
                    .any(|m| !self.mod_parts.contains(m))
            {
                continue;
            }
            if let Some(branch) = &group.branch {
                if scope != branch
                    && !scope
                        .strip_prefix(branch)
                        .is_some_and(|s| s.starts_with('/'))
                {
                    continue;
                }
            }
            attachments.extend(&group.attachments);
            for (file, bytes) in &group.files {
                if model(file).is_some_and(|owner| owner != name && !self.mod_parts.contains(owner)) {
                    continue;
                }
                if let Some(stem) = file.strip_suffix(".ytd") {
                    let owner = stem.strip_suffix("+hi").unwrap_or(stem);
                    if owner != name && (self.models.contains_key(owner) || self.repeated.contains(owner)) {
                        continue;
                    }
                }
                if folder != scope && self.groups[scope].files.contains_key(file) {
                    continue;
                }
                if file.ends_with(".meta") {
                    metas.entry(file.as_str()).or_default().push(bytes.as_slice());
                    continue;
                }
                if (file.ends_with(".gxt2") || audio_source(file)) && files.contains_key(file.as_str()) {
                    continue;
                }
                if files.insert(file.as_str(), bytes.as_slice()).is_some_and(|other| other != bytes.as_slice()) {
                    return Err(format!("Ambiguous shared asset: {file}"));
                }
            }
        }
        for (file, options) in &metas {
            if let Some(one) = own_meta(options, &[name.to_owned()]) {
                files.insert(file, one);
            }
        }
        if let Some(options) = metas.get("carcols.meta").filter(|o| o.len() > 1) {
            let kits = files.get("carvariations.meta").map(|v| kit_names(name, v)).unwrap_or_default();
            files.remove("carcols.meta");
            if let Some(one) = own_meta(options, &kits) {
                files.insert("carcols.meta", one);
            }
        }
        if files.keys().any(|file| audio_source(file)) {
            let key = audio_key(name, files.get("vehicles.meta"));
            files.retain(|file, _| !audio_source(file) ||
                file.strip_prefix(&key).is_some_and(|suffix| AUDIO_SUFFIXES.contains(&suffix)));
        }
        if !attachments.is_empty() {
            let variations = files.get("carvariations.meta").copied().unwrap_or_default();
            let carcols = files.get("carcols.meta").copied().unwrap_or_default();
            let declared = body_kit::body_parts(name, variations, carcols);
            let kit_parts = carcols_kit_parts(name, variations, carcols);
            for (owner, parts) in attachments {
                for (file, bytes) in parts {
                    let stem = file.strip_suffix(".yft").unwrap_or(file);
                    if owner != name && !declared.values().any(|part| part == file) && !kit_parts.contains(stem) {
                        continue;
                    }
                    if files.insert(file.as_str(), bytes.as_slice()).is_some() {
                        return Err(format!("Ambiguous shared asset: {file}"));
                    }
                }
            }
        }
        Ok(files)
    }
}

// Each ZIP has its own DLC precedence, tuning parts and shared metadata.
// Selection and publication limits still apply to the entire drop.
#[derive(Default)]
pub(super) struct Catalog {
    packages: Vec<Package>,
    models: BTreeMap<String, usize>,
    // Models left out because their file is empty.
    pub(super) empty: BTreeSet<String>,
    // Models left out because there are several different versions of them.
    pub(super) repeated: BTreeSet<String>,
    // Models left out because their file name cannot be used.
    pub(super) unnamed: BTreeSet<String>,
    // Scripts that may hold the names of the cars.
    pub(super) scripts: Vec<String>,
}

impl Catalog {
    fn add(&mut self, package: Package) {
        self.repeated.extend(package.repeated.iter().cloned());
        for name in package.models.keys() {
            match self.models.get(name) {
                None => {
                    self.models.insert(name.clone(), self.packages.len());
                }
                Some(&other) => {
                    let other = &self.packages[other];
                    if own_files(&other.groups[&other.models[name]], name) != own_files(&package.groups[&package.models[name]], name) {
                        self.repeated.insert(name.clone());
                    }
                }
            }
        }
        self.packages.push(package);
        self.models.retain(|name, _| !self.repeated.contains(name));
    }

    pub(super) fn names(&self) -> Vec<String> {
        self.models.keys().cloned().collect()
    }

    fn files(&self, name: &str) -> Result<BTreeMap<&str, &[u8]>> {
        let index = self.models.get(name).ok_or("Unknown vehicle selection.")?;
        self.packages[*index].files(name)
    }

    /// One encrypted file is enough to leave its car out, never the rest of the pack.
    pub(super) fn is_locked(&self, name: &str) -> Result<bool> {
        Ok(self.files(name)?.values().any(|data| locked(data)))
    }

    pub(super) fn publish(self, library: &Path, selected: Vec<String>) -> Result<Vec<String>> {
        let mut unique = BTreeSet::new();
        let mut remaining = LIMIT;
        let mut plans = Vec::new();
        let mut remaining_files = MAX_FILES;
        for name in &selected {
            if !self.models.contains_key(name) || !unique.insert(name) {
                return Err("Invalid vehicle selection.".into());
            }
            if library.join(name).exists() {
                return Err(format!("{name} is already in Imports."));
            }
            let files = self.files(name)?;
            remaining_files = remaining_files
                .checked_sub(files.len())
                .ok_or("Too many output files. Import fewer vehicles at a time.")?;
            for bytes in files.values() {
                remaining = remaining
                    .checked_sub(bytes.len() as u64)
                    .ok_or("Selected vehicles exceed 1 GiB. Import fewer at a time.")?;
            }
            plans.push(files);
        }
        if selected.is_empty() {
            return Ok(selected);
        }
        fs::create_dir_all(library).map_err(err)?;
        let stage = tempfile::tempdir_in(library).map_err(err)?;
        for (name, files) in selected.iter().zip(plans) {
            let dir = stage.path().join(name);
            fs::create_dir(&dir).map_err(err)?;
            for (file, bytes) in files {
                fs::File::create_new(dir.join(file))
                    .map_err(err)?
                    .write_all(bytes)
                    .map_err(err)?;
            }
        }
        for (i, name) in selected.iter().enumerate() {
            if let Err(e) = fs::rename(stage.path().join(name), library.join(name)) {
                for previous in &selected[..i] {
                    fs::rename(library.join(previous), stage.path().join(previous)).map_err(err)?;
                }
                return Err(err(e));
            }
        }
        Ok(selected)
    }
}

// A bad payload can be skipped. Path, duplicate and budget violations must
// still stop the whole import, even if another vehicle has already been found.
#[derive(Debug)]
enum RpfError {
    Unreadable(String),
    Fatal(String),
}

impl From<&str> for RpfError {
    fn from(message: &str) -> Self {
        Self::Unreadable(message.into())
    }
}

#[derive(Default)]
struct Sources {
    loose: Package,
    addons: Package,
}

#[derive(Default)]
struct Import {
    sources: Sources,
    catalog: Catalog,
    entries: usize,
    packed: Assets,
    packed_bytes: u64,
    outer_bytes: u64,
    expanded: u64,
    records: usize,
    has_map: bool,
    first_unreadable: Option<String>,
    empty: BTreeSet<String>,
    unnamed: BTreeSet<String>,
    scripts: Vec<String>,
}
impl Import {
    fn skip(&mut self, name: &str, reason: impl std::fmt::Display) {
        // A damaged script only loses a name: it is never why there are no cars.
        if script(name) {
            return;
        }
        self.first_unreadable
            .get_or_insert_with(|| format!("{name} — {reason}"));
    }

    /// An empty file never stops the import. An empty model is reported as a missing car.
    fn skip_empty(&mut self, raw: &str, name: &str) {
        self.empty.extend(model(name).map(str::to_owned));
        self.skip(raw, "Empty file.");
    }

    /// A model with an unusable name is reported. Hidden files, such as the ones macOS adds to a ZIP, are not cars.
    fn check_name(&mut self, name: &str) {
        if let Some(model) = model(name).filter(|m| !m.starts_with('.') && !super::usable(m)) {
            self.unnamed.insert(model.to_owned());
        }
    }

    fn select(&mut self, raw: &str, size: u64) -> Result<Option<String>> {
        let name = base(raw)?;
        self.has_map |= name.ends_with(".ymap");
        let script = script(&name) && (1..=MAX_SCRIPT_BYTES).contains(&size);
        if (!wanted(&name) && !name.ends_with(".zip") && !script)
            || (audio_source(&name) && (size == 0 || size > MAX_ENGINE_BYTES as u64)) {
            return Ok(None);
        }
        if size > LIMIT - self.outer_bytes {
            return Err("Selected archive files exceed 1 GiB.".into());
        }
        self.outer_bytes += size;
        Ok(Some(name))
    }

    fn entry(&mut self, raw: &str, size: u64, reader: &mut dyn Read) -> Result<()> {
        let Some(name) = self.select(raw, size)? else {
            return Ok(());
        };
        if size == 0 {
            self.skip_empty(raw, &name);
            return Ok(());
        }
        let data = read_exact_size(reader, size)?;
        self.ingest(raw, name, data)
    }

    fn entry_7z(&mut self, e: &sevenz_rust2::ArchiveEntry, reader: &mut dyn Read) -> Result<()> {
        if !script(e.name()) {
            return self.entry(e.name(), e.size(), reader);
        }
        let Some(name) = self.select(e.name(), e.size())? else {
            return Ok(());
        };
        let data = read_exact_size(reader, e.size())?;
        let mut crc = flate2::Crc::new();
        crc.update(&data);
        // Zero is a file without checksum.
        if e.crc != 0 && e.crc != u64::from(crc.sum()) {
            return Ok(());
        }
        self.ingest(e.name(), name, data)
    }

    fn ingest(&mut self, raw: &str, name: String, data: Vec<u8>) -> Result<()> {
        if script(&name) {
            // A name can take several lines, so the scripts that have one are kept whole.
            let text = String::from_utf8_lossy(&data);
            let kept: usize = self.scripts.iter().map(String::len).sum();
            if text.contains("AddTextEntry") && kept + text.len() <= MAX_SCRIPTS_BYTES {
                self.scripts.push(text.into_owned());
            }
            return Ok(());
        }
        if name.ends_with(".zip") {
            let zip = match zip::ZipArchive::new(Cursor::new(data)) {
                Ok(zip) => zip,
                Err(e) => {
                    self.skip(raw, e);
                    return Ok(());
                }
            };
            // Only isolate the files. Never reset expansion or entry counters.
            let outer = std::mem::take(&mut self.sources);
            read_zip(zip, self, true).map_err(|e| format!("{raw} — {e}"))?;
            let inner = std::mem::replace(&mut self.sources, outer);
            self.catalog.add(inner.index()?);
            return Ok(());
        }
        if name.ends_with(".rpf") {
            // Discard partial results from a failed DLC without refunding its
            // entries or expanded bytes against the archive-wide limits.
            let result = self.rpf_named(&data, 0, &name);
            let packed = std::mem::take(&mut self.packed);
            match result {
                Ok(()) => {}
                Err(RpfError::Unreadable(reason)) => {
                    self.skip(raw, reason);
                    return Ok(());
                }
                Err(RpfError::Fatal(reason)) => return Err(format!("{raw} — {reason}")),
            }
            if self
                .sources
                .addons
                .groups
                .insert(raw.replace('\\', "/").to_ascii_lowercase(), packed)
                .is_some()
            {
                return Err("Duplicate RPF path.".into());
            }
            Ok(())
        } else {
            self.check_name(&name);
            let folder = raw.rsplit_once(['/', '\\']).map_or("", |(dir, _)| dir);
            self.sources
                .loose
                .groups
                .entry(folder.replace('\\', "/").to_ascii_lowercase())
                .or_default()
                .add_asset(raw, name, data)
        }
    }

    #[cfg(test)]
    fn rpf(&mut self, data: &[u8], depth: usize) -> std::result::Result<(), RpfError> {
        self.rpf_named(data, depth, "")
    }

    fn rpf_named(&mut self, data: &[u8], depth: usize, container: &str) -> std::result::Result<(), RpfError> {
        use RpfError::{Fatal, Unreadable};
        if depth > 6 {
            return Err(Fatal("Too many nested RPF archives.".into()));
        }
        if data.len() < 16 || &data[..4] != b"7FPR" {
            return Err("Expected a GTA V RPF7 archive.".into());
        }
        if !matches!(word(data, 12), 0 | 0x4e45504f) {
            return Err("Only unencrypted RPF7 add-ons are supported.".into());
        }
        let count = word(data, 4) as usize;
        if count > MAX_NESTED_ENTRIES - self.records {
            return Err(Fatal("RPF entry limit exceeded.".into()));
        }
        self.records += count;
        let end = 16 + 16 * count;
        let names_end = end + word(data, 8) as usize;
        let names = data.get(end..names_end).ok_or("Truncated RPF directory.")?;
        let start = self.packed.inserted.len();
        let mut skipped = None;
        for row in data[16..end].chunks_exact(16) {
            let flags = word(row, 4);
            if flags == 0x7fffff00 {
                continue;
            }
            let at = (word(row, 0) & 0xffff) as usize;
            let tail = names.get(at..).ok_or("Invalid RPF name offset.")?;
            let len = tail
                .iter()
                .take(1024)
                .position(|&b| b == 0)
                .ok_or("Invalid RPF name.")?;
            let name = base(&String::from_utf8_lossy(&tail[..len])).map_err(Fatal)?;
            self.has_map |= name.ends_with(".ymap");
            if !wanted(&name) {
                continue;
            }
            let checkpoint = self.packed.inserted.len();
            let had_map = self.has_map;
            match self.rpf_entry(data, row, names_end, depth, container, &name) {
                Ok(()) => {}
                Err(Unreadable(reason)) if name.ends_with(".rpf") => {
                    // Keep the sibling archives, never a partial child. The import-wide
                    // record, expansion and payload budgets remain charged.
                    self.packed.rollback(checkpoint);
                    self.has_map = had_map;
                    skipped.get_or_insert_with(|| format!("{name} — {reason}"));
                }
                Err(Fatal(reason)) if name.ends_with(".rpf") => {
                    return Err(Fatal(format!("{name} — {reason}")));
                }
                Err(error) => return Err(error),
            }
        }
        if let Some(reason) = skipped {
            if self.packed.inserted.len() == start {
                return Err(Unreadable(reason));
            }
            // Surface the failure if no usable model was found anywhere.
            self.skip(container, reason);
        }
        Ok(())
    }

    fn rpf_entry(
        &mut self,
        data: &[u8],
        row: &[u8],
        names_end: usize,
        depth: usize,
        container: &str,
        name: &str,
    ) -> std::result::Result<(), RpfError> {
        use RpfError::{Fatal, Unreadable};
        let flags = word(row, 4);
        let resource = flags & 0x80000000 != 0;
        if !resource && word(row, 0) >> 16 | (flags & 255) << 16 == 0 && word(row, 8) == 0 && !name.ends_with(".rpf") {
            self.skip_empty(name, name);
            return Ok(());
        }
        let offset = ((flags >> 8) & 0x7fffff) as usize * 512;
        if offset < names_end {
            return Err("RPF entry overlaps its directory.".into());
        }
        let stored = (word(row, 0) >> 16 | (flags & 255) << 16) as usize;
        let mut size = stored;
        let sys = word(row, 8);
        let gfx = word(row, 12);
        // A DLC may mix usable models with unsupported optional sound banks.
        let audio = audio_source(name);
        if audio && (resource || gfx != 0 || sys == 0 || sys as usize > MAX_ENGINE_BYTES) {
            return Ok(());
        }
        if !resource {
            if gfx != 0 {
                return Err(Unreadable(format!(
                    "Encrypted RPF entry {name} is unsupported."
                )));
            }
            if stored == 0 {
                size = sys as usize
            }
        } else if stored == 0xffffff {
            // Large resources repurpose four RSC7 header bytes for the true length.
            let h = data
                .get(offset..offset + 16)
                .ok_or("Missing large resource header.")?;
            size = u32::from_le_bytes([h[7], h[14], h[5], h[2]]) as usize;
        }
        if audio && data.get(offset..offset + size).is_none() {
            return Ok(());
        }
        let raw = data
            .get(offset..offset + size)
            .ok_or_else(|| Unreadable(format!("Truncated RPF entry {name}")))?;
        if raw.is_empty() {
            return Err(Unreadable(format!("Empty RPF entry {name}")));
        }
        let decoded;
        let bytes = if !resource && stored != 0 {
            if u64::from(sys) > LIMIT - self.expanded {
                return Err(Fatal("RPF expansion exceeds 1 GiB.".into()));
            }
            self.expanded += u64::from(sys);
            decoded = match read_exact_size(&mut DeflateDecoder::new(raw), sys.into()) {
                Ok(bytes) => bytes,
                Err(_) if audio => return Ok(()),
                Err(e) => return Err(Unreadable(e)),
            };
            &decoded[..]
        } else {
            raw
        };
        if name.ends_with(".rpf") {
            self.rpf_named(bytes, depth + 1, name)?;
        } else {
            if bytes.len() as u64 > LIMIT - self.packed_bytes {
                return Err(Fatal("RPF output exceeds 1 GiB.".into()));
            }
            self.packed_bytes += bytes.len() as u64;
            let mut payload = bytes.to_vec();
            if resource {
                if size < 16 {
                    return Err(Unreadable(format!("Truncated resource {name}")));
                }
                let version = ((sys >> 28) << 4) | (gfx >> 28);
                payload[..4].copy_from_slice(b"RSC7");
                payload[4..8].copy_from_slice(&version.to_le_bytes());
                payload[8..12].copy_from_slice(&sys.to_le_bytes());
                payload[12..16].copy_from_slice(&gfx.to_le_bytes());
            }
            if let Some(owner) = container.strip_suffix("_mods.rpf") {
                self.packed.add_attachment(owner, name.to_owned(), payload).map_err(Fatal)?;
            } else {
                self.check_name(name);
                self.packed.add_asset(container, name.to_owned(), payload).map_err(Fatal)?;
            }
        }
        Ok(())
    }

    fn finish(mut self) -> Result<Catalog> {
        self.catalog.add(self.sources.index()?);
        self.catalog.unnamed = self.unnamed;
        self.catalog.scripts = self.scripts;
        if self.catalog.models.is_empty() && self.catalog.repeated.is_empty() && self.catalog.unnamed.is_empty() {
            if let Some(reason) = self.first_unreadable {
                return Err(reason);
            }
            if self.has_map {
                return Err("This archive contains map placements (.ymap) but no vehicle model (.yft). Workshop can only import drivable vehicles.".into());
            }
            return Err("No GTA V vehicle YFT was found in this archive.".into());
        }
        self.empty.retain(|name| !self.catalog.models.contains_key(name));
        self.catalog.empty = self.empty;
        Ok(self.catalog)
    }
}

impl Sources {
    fn index(mut self) -> Result<Package> {
        self.addons.index()?;
        if !self.addons.models.is_empty() || !self.addons.repeated.is_empty() {
            return Ok(self.addons);
        }
        // A loose base still owns the shell kept in a top-level `<base>_mods.rpf`.
        for (folder, assets) in std::mem::take(&mut self.addons.groups) {
            let group = self.loose.groups.entry(folder).or_default();
            for (base, parts) in assets.attachments {
                for (name, data) in parts {
                    group.add_attachment(&base, name, data)?;
                }
            }
        }
        self.loose.index()?;
        Ok(self.loose)
    }
}

fn word(bytes: &[u8], at: usize) -> u32 {
    u32::from_le_bytes(bytes[at..at + 4].try_into().unwrap())
}

fn read_zip<R: Read + Seek>(
    mut zip: zip::ZipArchive<R>,
    job: &mut Import,
    nested: bool,
) -> Result<()> {
    if zip.len() > MAX_FILES - job.entries {
        return Err("Too many ZIP entries.".into());
    }
    job.entries += zip.len();
    for i in 0..zip.len() {
        // Check paths, link types and sizes before opening a decoder.
        let raw = zip
            .name_for_index(i)
            .ok_or("Missing ZIP entry name.")?
            .to_owned();
        let entry = match zip.by_index_raw(i) {
            Ok(entry) => entry,
            Err(e) => {
                base(&raw)?;
                job.skip(&raw, e);
                continue;
            }
        };
        if entry.is_symlink() {
            return Err("Archive links are unsupported.".into());
        }
        if entry.is_dir() {
            continue;
        }
        let size = entry.size();
        drop(entry);
        if nested && base(&raw)?.ends_with(".zip") {
            job.skip(&raw, "Only one level of nested ZIP files is supported.");
            continue;
        }
        let Some(name) = job.select(&raw, size)? else {
            continue;
        };
        if size == 0 {
            job.skip_empty(&raw, &name);
            continue;
        }
        let data = zip
            .by_index(i)
            .map_err(err)
            .and_then(|mut entry| read_exact_size(&mut entry, size));
        match data {
            Ok(data) => job.ingest(&raw, name, data)?,
            Err(reason) => job.skip(&raw, reason),
        }
    }
    Ok(())
}

fn read_7z(mut file: fs::File, job: &mut Import) -> Result<()> {
    const MEMORY_KB: usize = 256 * 1024;
    let password = Password::empty();
    let mut archive = ArchiveReader::new_with_memory_limit(&mut file, password.clone(), MEMORY_KB)
        .map_err(err)?
        .archive()
        .clone();
    if archive.files.len() > MAX_FILES
        || archive
            .files
            .iter()
            .try_fold(0u64, |n, e| n.checked_add(e.size()))
            .is_none_or(|n| n > LIMIT)
    {
        return Err("7z exceeds 4096 entries or 1 GiB unpacked.".into());
    }
    job.entries = archive.files.len();
    // The reader stops at the first wrong checksum. The ones of the scripts are checked here, so a damaged one does not stop the cars.
    for e in archive.files.iter_mut().filter(|e| script(&e.name)) {
        e.has_crc = false;
    }
    let threads = std::thread::available_parallelism().map_or(1, |n| n.get() as u32);
    for i in 0..archive.blocks.len() {
        let block = BlockDecoder::new_with_memory_limit(threads, MEMORY_KB, i, &archive, &password, &mut file);
        let mut seen = 0;
        let result = block.for_each_entries(&mut |e, input| {
            seen += usize::from(e.has_stream());
            if !e.is_directory() {
                job.entry_7z(e, input).map_err(|s| sevenz_rust2::Error::Other(s.into()))?;
            }
            Ok(true)
        });
        // A block that cannot be read any further is fine if only scripts were left in it.
        if let Err(e) = result {
            let blocks = &archive.stream_map.file_block_index;
            let mut files = archive.files.iter().zip(blocks).filter(|(_, block)| **block == Some(i)).skip(seen.max(1) - 1);
            if !files.all(|(e, _)| script(e.name())) {
                return Err(err(e));
            }
        }
    }
    // Empty files are in no block.
    for (e, block) in archive.files.iter().zip(&archive.stream_map.file_block_index) {
        if block.is_none() && !e.is_directory() {
            job.entry(e.name(), e.size(), &mut std::io::empty())?;
        }
    }
    Ok(())
}

pub(super) fn inspect(path: &Path) -> Result<Catalog> {
    let file = fs::File::open(path).map_err(err)?;
    if file.metadata().map_err(err)?.len() > LIMIT {
        return Err("Archive exceeds 1 GiB.".into());
    }
    let mut job = Import::default();
    match path
        .extension()
        .and_then(|x| x.to_str())
        .unwrap_or("")
        .to_ascii_lowercase()
        .as_str()
    {
        "zip" => read_zip(zip::ZipArchive::new(file).map_err(err)?, &mut job, false)?,
        "7z" => read_7z(file, &mut job)?,
        "rar" => {
            // Read selected entries in memory. Never let UnRAR write archive paths.
            let open = || unrar::Archive::new(path).open_for_processing().map_err(err);
            let mut reader = open()?;
            if !matches!(reader.volume_info(), unrar::VolumeInfo::None) {
                return Err("Multi-part RAR archives are unsupported.".into());
            }
            if reader.has_encrypted_headers() {
                return Err("Password-protected RAR archives are unsupported.".into());
            }
            let (mut total, mut read) = (0, 0);
            while let Some(file) = reader.read_header().map_err(err)? {
                let header = file.entry();
                job.entries += 1;
                read += 1;
                let size = header.unpacked_size;
                if job.entries > MAX_FILES || size > LIMIT - total {
                    return Err("RAR exceeds 4096 entries or 1 GiB unpacked.".into());
                }
                total += size;
                if header.is_encrypted() || header.is_split() {
                    return Err("Password-protected or split RAR entries are unsupported.".into());
                }
                let raw = header.filename.to_string_lossy().into_owned();
                if header.is_directory() {
                    base(&raw)?;
                    reader = file.skip().map_err(err)?;
                    continue;
                }
                let Some(name) = job.select(&raw, size)? else {
                    reader = file.skip().map_err(err)?;
                    continue;
                };
                if size == 0 {
                    job.skip_empty(&raw, &name);
                    reader = file.skip().map_err(err)?;
                    continue;
                }
                let (data, next) = match file.read() {
                    Ok(done) => done,
                    // A damaged script does not stop the cars. The error closes the archive, so go on from the next file.
                    Err(_) if script(&name) => {
                        reader = open()?;
                        for _ in 0..read {
                            let file = reader.read_header().map_err(err)?.ok_or("Truncated RAR archive.")?;
                            reader = file.skip().map_err(err)?;
                        }
                        continue;
                    }
                    Err(e) => return Err(err(e)),
                };
                reader = next;
                if data.is_empty() || data.len() as u64 != size {
                    if script(&name) {
                        continue;
                    }
                    return Err(format!("Empty or truncated RAR entry — {name}"));
                }
                job.ingest(&raw, name, data)?;
            }
        }
        _ => return Err("Choose a ZIP, 7z or RAR vehicle archive.".into()),
    }
    job.finish()
}

fn is_archive(path: &Path) -> bool {
    matches!(
        path.extension()
            .and_then(|x| x.to_str())
            .unwrap_or("")
            .to_ascii_lowercase()
            .as_str(),
        "zip" | "7z" | "rar"
    )
}

fn collect_path(
    path: &Path,
    label: &str,
    depth: usize,
    walked: &mut usize,
    job: &mut Import,
) -> Result<()> {
    if depth > 16 {
        return Err("Folder nesting is too deep.".into());
    }
    let meta = fs::symlink_metadata(path).map_err(err)?;
    if meta.file_type().is_symlink() {
        return Ok(());
    }
    if meta.is_file() {
        *walked += 1;
        if *walked > MAX_FILES * 4 {
            return Err("Too many files selected.".into());
        }
        let lower = label.to_ascii_lowercase();
        if !asset(&lower) && !lower.ends_with(".rpf") && !lower.ends_with(".ymap") {
            return Ok(());
        }
        let mut file = fs::File::open(path).map_err(err)?;
        return job.entry(label, meta.len(), &mut file);
    }
    if meta.is_dir() {
        for entry in fs::read_dir(path).map_err(err)? {
            let entry = entry.map_err(err)?;
            let name = entry.file_name();
            let name = name.to_str().ok_or("Invalid file name.")?;
            let child = if label.is_empty() {
                name.to_owned()
            } else {
                format!("{label}/{name}")
            };
            collect_path(&entry.path(), &child, depth + 1, walked, job)?;
        }
    }
    Ok(())
}

pub(super) fn inspect_paths(paths: &[PathBuf]) -> Result<Catalog> {
    if paths.is_empty() {
        return Err("No files selected.".into());
    }
    if paths.len() == 1 && paths[0].is_file() && is_archive(&paths[0]) {
        return inspect(&paths[0]);
    }
    if paths.iter().any(|p| p.is_file() && is_archive(p)) {
        return Err("Drop one ZIP, 7z or RAR archive at a time.".into());
    }
    let mut job = Import::default();
    let mut walked = 0;
    for path in paths {
        let name = path
            .file_name()
            .and_then(|n| n.to_str())
            .ok_or("Invalid file name.")?;
        collect_path(path, name, 0, &mut walked, &mut job)?;
    }
    job.finish()
}


/// Con un solo candidato vale ese; con varios, el que nombra al coche (o a sus kits).
fn own_meta<'a>(options: &[&'a [u8]], names: &[String]) -> Option<&'a [u8]> {
    if let [one] = options {
        return Some(one);
    }
    options.iter().copied().find(|bytes| {
        let text: String = String::from_utf8_lossy(bytes).to_ascii_lowercase().split_whitespace().collect();
        names.iter().any(|n| text.contains(&format!(">{}<", n.to_ascii_lowercase())))
    })
    // Si ninguno lo nombra y hay uno cifrado, puede ser el suyo
    .or_else(|| options.iter().copied().find(|bytes| locked(bytes)))
}

fn kit_names(model: &str, variations: &[u8]) -> Vec<String> {
    let text = String::from_utf8_lossy(variations);
    let Ok(doc) = roxmltree::Document::parse(text.trim_start_matches('\u{feff}')) else { return vec![] };
    doc.descendants()
        .filter(|n| n.has_tag_name("Item") && n.children().any(|c| c.has_tag_name("modelName")
            && c.text().is_some_and(|t| t.trim().eq_ignore_ascii_case(model))))
        .flat_map(|n| n.children().filter(|c| c.has_tag_name("kits")).collect::<Vec<_>>())
        .flat_map(|k| k.descendants().filter(|c| c.has_tag_name("Item")).collect::<Vec<_>>())
        .filter_map(|c| c.text().map(|t| t.trim().to_owned()))
        .filter(|t| !t.is_empty())
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    const GOOD: &[u8] = b"RSC7 model";
    const LOCKED: &[u8] = b"FXAP model";

    fn pack(second: &[u8]) -> Vec<(&'static str, Vec<u8>)> {
        vec![
            ("pack/one/stream/one.yft", GOOD.to_vec()),
            ("pack/one/stream/one.ytd", GOOD.to_vec()),
            ("pack/one/data/handling.meta", Vec::new()),
            ("pack/two/stream/two.yft", second.to_vec()),
            ("pack/two/stream/two.ytd", GOOD.to_vec()),
        ]
    }

    /// The same pack read as a folder and as a ZIP.
    fn read(files: &[(&str, Vec<u8>)]) -> [Result<Catalog>; 2] {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("pack.zip");
        let mut zip = zip::ZipWriter::new(fs::File::create(&path).unwrap());
        for (name, data) in files {
            zip.start_file(*name, zip::write::SimpleFileOptions::default()).unwrap();
            zip.write_all(data).unwrap();
            let file = dir.path().join(name);
            fs::create_dir_all(file.parent().unwrap()).unwrap();
            fs::write(file, data).unwrap();
        }
        zip.finish().unwrap();
        [inspect_paths(&[dir.path().join("pack")]), inspect_paths(&[path])]
    }

    #[test]
    fn a_locked_car_leaves_the_others_alone() {
        for catalog in read(&pack(LOCKED)) {
            let catalog = catalog.unwrap();
            assert_eq!(catalog.names(), ["one", "two"]);
            assert!(!catalog.is_locked("one").unwrap());
            assert!(catalog.is_locked("two").unwrap());
        }
    }

    #[test]
    fn a_locked_texture_locks_its_car() {
        let mut files = pack(GOOD);
        files[4].1 = LOCKED.to_vec();
        for catalog in read(&files) {
            let catalog = catalog.unwrap();
            assert!(!catalog.is_locked("one").unwrap() && catalog.is_locked("two").unwrap());
        }
    }

    #[test]
    fn empty_files_are_skipped_and_empty_models_reported() {
        for catalog in read(&pack(b"")) {
            let catalog = catalog.unwrap();
            assert_eq!(catalog.names(), ["one"]);
            assert!(catalog.empty.iter().eq(["two"]));
            assert!(!catalog.files("one").unwrap().contains_key("handling.meta"));
        }
    }

    #[test]
    fn different_versions_of_a_car_leave_the_others_alone() {
        let mut files = pack(GOOD);
        files.push(("pack/three/stream/two.yft", b"RSC7 other".to_vec()));
        files.push(("pack/three/data/shared.ytd", GOOD.to_vec()));
        for catalog in read(&files) {
            let catalog = catalog.unwrap();
            assert_eq!(catalog.names(), ["one"]);
            assert!(catalog.repeated.iter().eq(["two"]));
            assert!(catalog.files("one").unwrap().keys().eq(["one.yft", "one.ytd"].iter()));
        }
    }

    #[test]
    fn a_repeated_car_does_not_leave_its_textures_in_another() {
        let mut files = pack(GOOD);
        files.push(("pack/one/stream/two.yft", b"RSC7 other".to_vec()));
        files.push(("pack/one/stream/two.ytd", GOOD.to_vec()));
        for catalog in read(&files) {
            assert!(!catalog.unwrap().files("one").unwrap().contains_key("two.ytd"));
        }
    }

    #[test]
    fn exact_copies_are_one_car() {
        let mut files = pack(GOOD);
        files.push(("pack/copy/stream/two.yft", GOOD.to_vec()));
        files.push(("pack/copy/stream/two.ytd", GOOD.to_vec()));
        for catalog in read(&files) {
            let catalog = catalog.unwrap();
            assert_eq!(catalog.names(), ["one", "two"]);
            assert!(catalog.repeated.is_empty());
        }
    }

    #[test]
    fn a_tuning_part_with_the_same_name_is_not_a_repeated_car() {
        let mut files = pack(GOOD);
        let kit = b"<X><Kits><Item><visibleMods><Item><modelName>wing</modelName></Item></visibleMods></Item></Kits></X>";
        files.push(("pack/one/data/carcols.meta", kit.to_vec()));
        files.push(("pack/one/stream/wing.yft", GOOD.to_vec()));
        files.push(("pack/two/stream/wing.yft", b"RSC7 other".to_vec()));
        for catalog in read(&files) {
            let catalog = catalog.unwrap();
            assert_eq!(catalog.names(), ["one", "two"]);
            assert!(catalog.repeated.is_empty());
            assert_eq!(catalog.files("two").unwrap()["wing.yft"], b"RSC7 other");
        }
    }

    #[test]
    fn a_zip_inside_with_another_version_leaves_the_others_alone() {
        let inner = |files: &[(&str, &[u8])]| {
            let mut zip = zip::ZipWriter::new(Cursor::new(Vec::new()));
            for (name, data) in files {
                zip.start_file(*name, zip::write::SimpleFileOptions::default()).unwrap();
                zip.write_all(data).unwrap();
            }
            zip.finish().unwrap().into_inner()
        };
        let files = [("a.zip", inner(&[("one.yft", GOOD), ("two.yft", GOOD)])),
            ("b.zip", inner(&[("two.yft", b"RSC7 other")])), ("c.zip", inner(&[("two.yft", GOOD), ("one.yft", GOOD)]))];
        let catalog = read(&files)[1].as_ref().unwrap().names();
        assert_eq!(catalog, ["one"]);
    }

    /// An open RPF7 with stored files, one after another.
    fn rpf(files: &[(&str, &[u8])]) -> Vec<u8> {
        let (mut rows, mut names, mut body) = (Vec::new(), Vec::new(), Vec::new());
        for (name, data) in files {
            let sector = 8 + body.len() as u32 / 512;
            rows.extend((names.len() as u32).to_le_bytes());
            rows.extend((sector << 8).to_le_bytes());
            rows.extend((data.len() as u32).to_le_bytes());
            rows.extend(0u32.to_le_bytes());
            names.extend(name.as_bytes());
            names.push(0);
            body.extend(*data);
            body.resize(body.len().next_multiple_of(512), 0);
        }
        let mut out = b"7FPR".to_vec();
        out.extend((files.len() as u32).to_le_bytes());
        out.extend((names.len() as u32).to_le_bytes());
        out.extend(0u32.to_le_bytes());
        out.extend(rows);
        out.extend(names);
        out.resize(8 * 512, 0);
        out.extend(body);
        out
    }

    #[test]
    fn an_empty_or_unnamed_file_in_a_rpf_leaves_the_others_alone() {
        let dlc = rpf(&[("one.yft", GOOD), ("handling.meta", b""), ("two.yft", b""), ("my car.yft", GOOD)]);
        for catalog in read(&[("pack/dlc.rpf", dlc)]) {
            let catalog = catalog.unwrap();
            assert_eq!(catalog.names(), ["one"]);
            assert!(catalog.empty.iter().eq(["two"]) && catalog.unnamed.iter().eq(["my car"]));
        }
    }

    /// A RAR 4 with stored files.
    fn rar(files: &[(&str, &[u8])]) -> Vec<u8> {
        fn crc(data: &[u8]) -> u32 {
            let mut crc = flate2::Crc::new();
            crc.update(data);
            crc.sum()
        }
        fn block(out: &mut Vec<u8>, head: Vec<u8>) {
            out.extend((crc(&head) as u16).to_le_bytes());
            out.extend(head);
        }
        let mut out = b"Rar!\x1a\x07\0".to_vec();
        block(&mut out, vec![0x73, 0, 0, 13, 0, 0, 0, 0, 0, 0, 0]);
        for (name, data) in files {
            let mut head = vec![0x74, 0, 0x80];
            head.extend((32 + name.len() as u16).to_le_bytes());
            head.extend((data.len() as u32).to_le_bytes());
            head.extend((data.len() as u32).to_le_bytes());
            head.push(2);
            head.extend(crc(data).to_le_bytes());
            head.extend([0, 0, 0x21, 0x5a, 20, 0x30]);
            head.extend((name.len() as u16).to_le_bytes());
            head.extend(0x20u32.to_le_bytes());
            head.extend(name.as_bytes());
            block(&mut out, head);
            out.extend(*data);
        }
        block(&mut out, vec![0x7b, 0, 0x40, 7, 0]);
        out
    }

    /// A 7z with stored files, each one apart or all together.
    fn seven(files: &[(&str, &[u8])], solid: bool) -> Vec<u8> {
        use sevenz_rust2::{ArchiveEntry, ArchiveWriter, EncoderConfiguration, EncoderMethod};
        let mut out = ArchiveWriter::new(Cursor::new(Vec::new())).unwrap();
        out.set_content_methods(vec![EncoderConfiguration::new(EncoderMethod::COPY)]);
        for files in files.chunks(if solid { files.len() } else { 1 }) {
            let entries = files.iter().map(|(name, _)| ArchiveEntry::new_file(name)).collect();
            out.push_archive_entries(entries, files.iter().map(|(_, data)| (*data).into()).collect()).unwrap();
        }
        out.finish().unwrap().into_inner()
    }

    #[test]
    fn names_are_read_from_the_scripts_of_an_archive() {
        let script: &[u8] = b"AddTextEntry(\n  'one',\n  'Audi R8')";
        let files: [(&str, &[u8]); 4] = [("one/one.yft", GOOD), ("one/client.lua", script), ("one/empty.lua", b""), ("one/other.lua", b"local b")];
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("pack.rar");
        fs::write(&path, rar(&files)).unwrap();
        let [_, zip] = read(&files.map(|(name, data)| (name, data.to_vec())));
        for catalog in [inspect(&path), zip] {
            let catalog = catalog.unwrap();
            assert_eq!(catalog.names(), ["one"]);
            assert_eq!(catalog.scripts, [std::str::from_utf8(script).unwrap()]);
            assert!(!catalog.files("one").unwrap().contains_key("client.lua"));
        }
    }

    #[test]
    fn a_damaged_script_leaves_the_cars_alone() {
        for (kind, pack) in [("rar", rar as fn(&[(&str, &[u8])]) -> Vec<u8>), ("7z", |files| seven(files, false)), ("7z", |files| seven(files, true))] {
            let inspect_damaged = |files: &[(&str, &[u8])]| {
                let mut data = pack(files);
                for i in 0..data.len() - 7 {
                    if data[i..].starts_with(b"damaged") {
                        data[i] = b'D';
                    }
                }
                let dir = tempfile::tempdir().unwrap();
                let path = dir.path().join("pack").with_extension(kind);
                fs::write(&path, data).unwrap();
                inspect(&path)
            };
            let name: &[u8] = b"AddTextEntry('two', 'Audi R8')";
            let catalog = inspect_damaged(&[("one/one.yft", GOOD), ("one/a.lua", b"damaged"), ("one/b.LUA", b"damaged"),
                ("two/two.yft", GOOD), ("two/names.lua", name), ("two/last.lua", b"damaged")]).unwrap();
            assert_eq!(catalog.names(), ["one", "two"]);
            assert_eq!(catalog.scripts, [std::str::from_utf8(name).unwrap()]);
            // A damaged car is still an error, and a script is not the reason for having no cars.
            assert!(inspect_damaged(&[("one/one.yft", b"damaged")]).is_err_and(|e| e.contains("CRC") || e.contains("Checksum")));
            assert!(inspect_damaged(&[("one/a.lua", b"damaged")]).is_err_and(|e| e.starts_with("No GTA V vehicle")));
        }
    }

    #[test]
    fn a_7z_block_that_cannot_be_read_only_matters_if_it_has_cars() {
        use sevenz_rust2::{ArchiveEntry, ArchiveWriter};
        for (second, names) in [("names.lua", Some(["one", "two"])), ("three.yft", None)] {
            let mut out = ArchiveWriter::new(Cursor::new(Vec::new())).unwrap();
            for name in ["one.yft", second, "two.yft"] {
                out.push_archive_entry(ArchiveEntry::new_file(name), Some(name.as_bytes())).unwrap();
            }
            let mut data = out.finish().unwrap().into_inner();
            // An LZMA2 block starts with its kind and size. 0x7f is no kind.
            let at = data.windows(second.len()).position(|w| w == second.as_bytes()).unwrap() - 3;
            data[at] = 0x7f;
            let dir = tempfile::tempdir().unwrap();
            let path = dir.path().join("pack.7z");
            fs::write(&path, data).unwrap();
            assert_eq!(inspect(&path).ok().map(|c| c.names()), names.map(|n| n.map(str::to_owned).to_vec()));
        }
    }

    #[test]
    fn unusable_names_are_reported() {
        let mut files = pack(GOOD);
        for name in ["pack/three/my car.yft", "pack/three/my car_hi.yft", "pack/four/car.v2.yft", "pack/__MACOSX/._one.yft"] {
            files.push((name, GOOD.to_vec()));
        }
        for catalog in read(&files) {
            assert!(catalog.unwrap().unnamed.iter().eq(["car.v2", "my car"]));
        }
        for catalog in read(&[("pack/my car.yft", GOOD.to_vec())]) {
            assert!(catalog.unwrap().names().is_empty());
        }
    }

    #[test]
    fn only_empty_models_is_an_error() {
        for catalog in read(&[("pack/two.yft", Vec::new())]) {
            assert!(catalog.err().unwrap().contains("Empty file."));
        }
    }
}
