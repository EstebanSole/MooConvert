# Construye MooConvert.exe desde cero. Hace falta: Rust, Visual Studio Build Tools (C++), Git y Python 3.10 o posterior.
# Uso: pwsh -File construir.ps1
$ErrorActionPreference = 'Stop'; $PSNativeCommandUseErrorActionPreference = $true
$aqui = $PSScriptRoot; $obra = if ($env:MOOCONVERT_OBRA) { $env:MOOCONVERT_OBRA } else { Join-Path $aqui 'obra' }
$commit = 'a5cf22227eb5b9f139c00bcbfc3018ca3c4fe4ff'   # Vehicle Workshop v0.1.7, con los parches de motor/
New-Item -ItemType Directory -Force $obra | Out-Null
$vw = Join-Path $obra "vehicle-workshop-$commit"
if (-not (Test-Path $vw)) {
    Invoke-WebRequest "https://github.com/joe85/vehicle-workshop/archive/$commit.zip" -OutFile "$obra/vw.zip"
    Expand-Archive "$obra/vw.zip" $obra -Force
}
# Nuestros cambios al conversor: texturas mas ligeras, carroceria a lo lejos, ventanillas dentro de la puerta y coche mas ligero de lejos. Con otros parches, o sin ellos, se vuelve a sacar limpio
$parches = "$aqui/motor/texturas.patch", "$aqui/motor/niveles.patch", "$aqui/motor/ventanillas.patch", "$aqui/motor/lejos.patch"; $marca = "$vw/parche.txt"; $huella = (Get-FileHash $parches).Hash -join ' '
if (-not (Test-Path $marca) -or (Get-Content $marca) -ne $huella) {
    Remove-Item -Recurse -Force $vw; Expand-Archive "$obra/vw.zip" $obra -Force
    $env:GIT_CEILING_DIRECTORIES = $obra      # que git no lo confunda con este repositorio
    Push-Location $vw; try { git -c core.autocrlf=false apply --whitespace=nowarn $parches } finally { Pop-Location }
    foreach ($nuevo in 'textures/cut.rs', 'convert/simplify.rs') { if (-not (Test-Path "$vw/crates/rageconv/src/$nuevo")) { throw "No se han aplicado los parches: falta $nuevo" } }
    Set-Content $marca $huella
}
# Sin rutas de quien lo construye, y sin necesitar Visual C++ en el PC de quien lo usa
$env:CARGO_ENCODED_RUSTFLAGS = @("--remap-path-prefix=$env:USERPROFILE=~", "--remap-path-prefix=$obra=obra", "--remap-path-prefix=$aqui=mooconvert",
    '-Ctarget-feature=+crt-static', '-Cstrip=symbols', '-Clink-arg=/PDBALTPATH:%_PDB%') -join [char]0x1f
$env:CARGO_TARGET_DIR = Join-Path $obra 'target'
cargo build --release --locked -p rageconv --manifest-path "$vw/Cargo.toml"
cargo build --release --locked --manifest-path "$aqui/importar/Cargo.toml"

$motor = Join-Path $obra 'motor'
if (Test-Path $motor) { Remove-Item -Recurse -Force $motor }
New-Item -ItemType Directory $motor | Out-Null
Copy-Item "$obra/target/release/rageconv.exe", "$obra/target/release/mooconvert-importar.exe", "$aqui/motor/bases.json" $motor
Copy-Item -Recurse "$vw/rageconv" "$motor/rageconv"

if (-not (Test-Path "$obra/venv")) { python -m venv "$obra/venv" }
& "$obra/venv/Scripts/python.exe" -m pip install --quiet --disable-pip-version-check pyinstaller==6.22.3 PySide6-Essentials==6.12.1
Remove-Item "$obra/venv/Lib/site-packages/PySide6/opengl32sw.dll" -ErrorAction Ignore   # 19 MB que esta ventana no usa
& "$obra/venv/Scripts/pyinstaller.exe" --noconfirm --clean --onefile --windowed --name MooConvert --icon "$aqui/icono.ico" `
    --version-file "$aqui/version.txt" --add-data "$motor;motor" --add-data "$aqui/icono.ico;." --add-data "$aqui/fuente;fuente" --add-data "$aqui/LICENCIAS-DE-TERCEROS.txt;." `
    --exclude-module tkinter --exclude-module _hashlib --exclude-module PySide6.QtNetwork --exclude-module PySide6.QtQml --exclude-module PySide6.QtOpenGL --paths $aqui `
    --distpath "$obra/dist" --workpath "$obra/pyi" --specpath $obra "$aqui/mooconvert.pyw"
Get-FileHash "$obra/dist/MooConvert.exe" | Format-List Hash, Path
