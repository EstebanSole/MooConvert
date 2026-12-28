"""Motor de MooConvert: de coche de GTA V (FiveM) a recurso para VI:MP. Sin ventana, para poder probarlo aparte."""
import concurrent.futures as cf
import hashlib, json, os, re, shutil, subprocess, sys, threading, urllib.request, zipfile, zlib
from datetime import datetime
from pathlib import Path

from textos import t

VERSION = '1.1.0'
AQUI = Path(getattr(sys, '_MEIPASS', None) or Path(__file__).resolve().parent)   # en el .exe, lo de dentro
MOTOR = AQUI / 'motor'
SUFIJO = '_gta5'                    # lo pone el conversor al nombre de cada coche
MAX_COCHES = 23                     # con mas, GTA VI se cierra al arrancar
MAX_ARCHIVO, MAX_TOTAL = 512 << 20, 8192 << 20  # lo mas que acepta el lanzador de VI:MP
SERIE = {'vimp_stream_max_file_mb': 64, 'vimp_stream_max_total_mb': 2048}   # limites de serie del servidor, se pueden subir
RECURSO = 'mooconvert'
MARCA = '.mooconvert'               # solo se borran carpetas que llevan esta marca
LISTA = 'lights_and_vehicleinfo.zmt'
CORTES = (0, 25, 50, 75)            # cuanto se aligeran las texturas, en %
VISTAS = ('quarter', 'side', 'rear', 'front')
ULTIMA = 'https://api.github.com/repos/EstebanSole/MooConvert/releases/latest'
DESCARGA = 'https://github.com/EstebanSole/MooConvert/releases/latest'      # fija: nunca se abre lo que diga la respuesta
BASES = json.loads((MOTOR / 'bases.json').read_text('utf-8'))


class Fallo(Exception):
    """Error para ensenar tal cual: una clave de textos.py y sus datos, asi cambia de idioma con la ventana."""

    def __init__(self, clave, **datos):
        super().__init__(clave)
        self.clave, self.datos = clave, datos

    def __str__(self):
        return t(self.clave, **self.datos)

    @property
    def par(self):
        return [self.clave, self.datos]


# lo que dice el motor -> lo que decimos
MOTIVOS = [('PROTEGIDO', 'e_cifrado'), ('No GTA V vehicle YFT', 'e_nada'), ('map placements', 'e_mapa'), ('Only unencrypted RPF7', 'e_rpf'),
           ('Encrypted RPF entry', 'e_rpf'), ('Password', 'e_clave'), ('password', 'e_clave'), ('Multi-part RAR', 'e_partes'), ('exceed', 'e_grande'),
           ('Multiple versions of', 'e_repetido'), ('Unsupported or incomplete GTA VI', 'e_version'), ('runcated', 'e_roto'), ('Empty file', 'e_roto'), ('Re-import the original', 'e_faltan')]

# lo que el importador deja fuera de un pack -> por que
AVISOS = (('cifrados', 'e_cifrado'), ('vacios', 'e_roto'), ('repetidos', 'e_repetido'), ('nombres', 'e_nombre'))


def motivo(texto):
    texto = (texto or '').strip()
    for frase, clave in MOTIVOS:
        if frase in texto:
            return Fallo(clave)
    return Fallo('e_motor', d=texto.splitlines()[-1][:200] if texto else '?')


_vivos, _cerrojo_vivos, _cerrando = set(), threading.Lock(), False
_registro, _cerrojo_registro = None, threading.Lock()       # el archivo lo pone Garaje
MAX_REGISTRO, SEPARA = 1 << 20, '\n==== '


def anota(titulo, texto):
    """Guarda un fallo entero en registro.txt. No poder escribirlo no es otro fallo."""
    if not _registro:
        return
    with _cerrojo_registro:
        try:
            antes = _registro.read_text('utf-8', errors='replace') if _registro.is_file() else ''
            if len(antes) > MAX_REGISTRO:       # se queda la mitad mas nueva
                antes = SEPARA + antes[-MAX_REGISTRO // 2:].partition(SEPARA)[2]
            escribe(_registro, f'{antes}{SEPARA}{datetime.now():%Y-%m-%d %H:%M:%S} {titulo}\n{texto.strip()[-20000:]}\n')
        except OSError:
            pass


def corta():
    """Para lo que este en marcha y no deja empezar nada mas: es para cerrar el programa."""
    global _cerrando
    with _cerrojo_vivos:
        _cerrando = True
        for p in _vivos:
            p.kill()
        for p in _vivos:
            try:
                p.wait(5)
            except subprocess.TimeoutExpired:
                pass


def ejecuta(*orden, entorno=None, limite=600):
    env = {k: v for k, v in os.environ.items() if not k.startswith('RAGECONV_')}
    env.update(RAGECONV_ROOT=str(MOTOR), **(entorno or {}))
    que = ' '.join(Path(o).name for o in orden)     # sin las carpetas de quien lo usa
    with _cerrojo_vivos:
        if _cerrando:
            raise Fallo('e_motor', d='-')
        p = subprocess.Popen([str(o) for o in orden], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace',
                             env=env, cwd=MOTOR, stdin=subprocess.DEVNULL,
                             creationflags=0x08000000 | 0x00004000)   # sin ventana negra y con prioridad baja
        _vivos.add(p)
    try:
        salida, error = p.communicate(timeout=limite)
    except subprocess.TimeoutExpired:
        p.kill(); p.communicate()
        anota(que, f'Timeout: {limite} s')
        raise Fallo('e_tarda')
    finally:
        with _cerrojo_vivos:
            _vivos.discard(p)
    if p.returncode:
        fallo = motivo(error or salida)
        if fallo.clave not in ('e_nada', 'e_mapa', 'e_cifrado') and not _cerrando:     # eso no es un fallo del programa
            anota(que, f'Exit code: {p.returncode}\n{error}\n{salida}')
        raise fallo
    return salida


def en_marcha(*programas):
    out = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True, errors='replace',
                         creationflags=0x08000000).stdout.lower()
    return any(f'"{p}"' in out for p in programas)


def version_nueva():
    """La ultima version publicada si es mas nueva que esta. Sin internet, o si algo falla, None: no es un error."""
    try:
        with urllib.request.urlopen(urllib.request.Request(ULTIMA, headers={'User-Agent': 'MooConvert'}), timeout=10) as r:
            nueva = re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)', json.loads(r.read(1 << 20))['tag_name'])
        nueva = [int(x) for x in nueva.groups()]
        return '.'.join(map(str, nueva)) if nueva > [int(x) for x in VERSION.split('.')] else None
    except Exception:
        return None


def carpeta_juego():
    try:
        cfg = Path(os.environ['APPDATA'], 'app.skuza.vodka', 'launcher-config.json')
        juego = Path(json.loads(cfg.read_text('utf-8'))['paths']['gameDir'])
        return juego if es_juego(juego) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def es_servidor(p):
    return (Path(p) / 'server.cfg').is_file() and (Path(p) / 'resources').is_dir()


def es_juego(p):
    return all((Path(p) / f).is_file() for f in ('packs.rpf', 'levels.rpf', 'data.rpf'))


def busca_recurso(raiz, nombre):
    """La carpeta de un recurso, tambien dentro de [categorias], como la busca VI:MP."""
    directo = raiz / nombre
    if any((directo / f).is_file() for f in ('fxmanifest.lua', '__resource.lua')):
        return directo
    grupos = [d for d in raiz.iterdir() if d.name.startswith('[') and d.name.endswith(']') and d.is_dir()] if raiz.is_dir() else []
    return next((r for d in grupos if (r := busca_recurso(d, nombre))), None)


def resumen(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def con_ruedas(yft):
    """Si el modelo lleva huesos de rueda: los llevan los coches y no las piezas de tuning. None si no se puede saber."""
    try:
        b = Path(yft).read_bytes()
        if b[:4] != b'RSC7':
            return None
        return bool(re.search(rb'(?i)wheel_[lr][fmr]\d?\0', zlib.decompressobj(-15).decompress(b[16:], 512 << 20)))
    except (OSError, zlib.error):
        return None


def lua(texto):
    texto = ''.join(c for c in texto if c.isprintable())
    return "'" + texto.replace('\\', '\\\\').replace("'", "\\'") + "'"


def escribe(ruta, texto):
    """Escribe entero o no escribe: nunca deja un archivo a medias."""
    tmp = Path(str(ruta) + '.tmp')
    tmp.write_text(texto, 'utf-8', newline='')
    os.replace(tmp, ruta)


class Garaje:
    """La coleccion de coches: lo que hay metido, sus opciones y el recurso que sale."""

    def __init__(self, datos, salida, servidor=None, aviso=print):
        self.datos, self.salida = Path(datos), Path(salida)
        self.servidor = Path(servidor or Path(os.environ['APPDATA'], 'ViMP', 'server'))
        self.cache_vimp = Path(os.environ['LOCALAPPDATA'], 'ViMP', 'cache', 'stream', 'servers')
        self.aviso, self.cerrojo = aviso, threading.RLock()
        self.imports, self.ref = self.datos / 'imports', self.datos / 'referencias'
        for d in (self.imports, self.datos / 'prepared', self.salida):
            d.mkdir(parents=True, exist_ok=True)
        global _registro
        _registro = self.registro = self.datos / 'registro.txt'
        self.ficha = self.datos / 'coches.json'
        try:
            guardado = json.loads(self.ficha.read_text('utf-8'))
        except (OSError, ValueError):
            guardado = {}
        self.juego = guardado.get('juego') or ''
        self.idioma = guardado.get('idioma') or ''
        self.montado = bool(guardado.get('montado')) and (self.salida / RECURSO / MARCA).is_file()
        self.puesto = self.montado and bool(guardado.get('puesto'))
        self.avisar = guardado.get('avisar') is not False       # de versiones nuevas
        if guardado.get('servidor'):
            self.servidor = Path(guardado['servidor'])
        self.coches = {n: c for n, c in guardado.get('coches', {}).items() if (self.imports / n).is_dir()}
        for d in self.imports.iterdir():
            if d.is_dir() and not d.name.startswith('.') and d.name not in self.coches:
                self._nuevo(d.name, {})
        if self._agrupa():
            self.guarda()

    def guarda(self):
        with self.cerrojo:
            escribe(self.ficha, json.dumps({'juego': self.juego, 'idioma': self.idioma, 'montado': self.montado, 'puesto': self.puesto, 'servidor': str(self.servidor), 'avisar': self.avisar, 'coches': self.coches}, ensure_ascii=False, indent=1))

    def informe(self, n=None):
        """Lo que hace falta para avisar de un fallo: de un coche, o de todos los que han fallado."""
        try:
            apuntes = self.registro.read_text('utf-8', errors='replace').split(SEPARA)[1:]
        except OSError:
            apuntes = []
        lineas = [f'MooConvert {VERSION} | Windows {".".join(map(str, sys.getwindowsversion()[:3]))} | {self.idioma or "-"}']
        for k in [n] if n else [k for k, c in self.coches.items() if c['estado'] == 'error']:
            c = self.coches[k]
            lineas.append(f"\n{k + SUFIJO} | {c['estado']} | base: {c['base'] or 'auto'} | llantas: {c['llantas']} | texturas: -{c.get('texturas', 0)} %")
            if c['error']:
                lineas.append(f"{c['error'][0]}: {t(c['error'][0], **c['error'][1])}")
            carpeta = self.imports / k
            if carpeta.is_dir():
                lineas += [f'  {f.name} ({f.stat().st_size} bytes)' for f in sorted(carpeta.iterdir()) if f.is_file()][:60]
        if n:
            apuntes = [a for a in apuntes if n + SUFIJO in a.partition('\n')[0].split()][-1:]
        texto = '\n'.join(lineas) + '\n' + ''.join(SEPARA + (a if len(a) < 6000 else f"{a.partition(chr(10))[0]}\n…{a[-6000:]}") for a in apuntes[-5:])     # la causa va al final
        for ruta in {str(Path.home()), Path.home().as_posix(), str(Path.home()).replace('\\', '\\\\')}:
            texto = re.sub(re.escape(ruta), '~', texto, flags=re.I)
        return texto.strip() + '\n'

    # ---- meter coches

    def _nuevo(self, n, nombres):
        d = self.imports / n
        h = d / 'handling.meta'
        if h.is_file():     # VI:MP no reparte la conduccion: se guarda para cuando se pueda
            os.replace(h, d / 'handling.meta.txt')
        self.montado = False
        shutil.rmtree(self.datos / 'vistas' / n, ignore_errors=True)
        self.coches[n] = {'nombre': nombre_bonito(d, n, nombres), 'base': '', 'llantas': 'juego', 'texturas': 0, 'estado': 'pendiente', 'error': ''}

    def piezas(self, n):
        """Las piezas de tuning que van con un coche."""
        return sorted(f.stem for f in (self.imports / n).glob('*.yft') if f.stem.lower() not in (n.lower(), n.lower() + '_hi'))

    def _agrupa(self, juntos=()):
        """Sin los datos del pack, cada pieza de tuning entra como un coche: se guarda con el suyo. Devuelve las que eran piezas.
        El suyo es el que empieza igual o, si no, el unico coche que ha entrado con ella (juntos). Ante la duda se deja como esta."""
        def suelta(n):
            d = self.imports / n
            return [f.name.lower() for f in d.iterdir() if f.suffix.lower() in ('.yft', '.ytd', '.meta')] == [n.lower() + '.yft']
        sueltas = [n for n in self.coches if suelta(n)]
        if not sueltas:
            return []
        ruedas = {n: con_ruedas(self.imports / n / f'{n}.yft') for n in self.coches if n in sueltas or n in juntos or any(s.lower().startswith(n.lower()) for s in sueltas)}
        coches, hechas = [n for n, r in ruedas.items() if r], []
        solo = [n for n in juntos if n not in sueltas or ruedas.get(n) is not False]
        for s in sueltas:
            if ruedas[s] is not False:
                continue
            suyos = [n for n in coches if s.lower().startswith(n.lower())] or (solo if s in juntos and len(solo) == 1 and solo[0] in coches else [])
            if not suyos:
                continue
            n = max(suyos, key=len)
            try:
                os.replace(self.imports / s / f'{s}.yft', self.imports / n / f'{s}.yft')
            except OSError:
                continue
            for d in (self.imports / s, self.datos / 'prepared' / (s + SUFIJO), self.datos / 'vistas' / s):
                shutil.rmtree(d, ignore_errors=True)
            self.coches.pop(s); self.coches[n].update(estado='pendiente', error=''); self.montado = False; hechas.append(s)
        return hechas

    def mete(self, rutas):
        """Coche suelto o pack. Devuelve (nuevos, ya_estaban, errores). Un coche malo no estropea el resto."""
        nuevos, estaban, errores, self.recogidas = [], [], [], 0

        def prueba(ruta, hondo=0):
            dudosos, fallo = [], None
            try:
                r = json.loads(ejecuta(MOTOR / 'mooconvert-importar.exe', 'importar', self.imports, ruta))
                nuevos.extend(r['nuevos']); estaban.extend(r['ya_estaban'])
                errores.extend((n, [clave, {}]) for grupo, clave in AVISOS for n in r[grupo])
                dudosos = [(n, ['e_dudoso', {}]) for n in r['dudosos']]
            except Fallo as e:
                fallo = e
            if not fallo and not dudosos:
                return
            # en una carpeta aun se puede probar cada subcarpeta por separado
            hijos = []
            if ruta.is_dir() and hondo < 4:
                hijos = sorted(h for h in ruta.iterdir() if h.is_dir() or h.suffix.lower() in ('.zip', '.7z', '.rar', '.rpf'))
            # stream/ y data/ van juntas: ahi dentro ya no se puede separar
            if not hijos or any(h.name.lower() in ('stream', 'data') for h in hijos):
                errores.extend(dudosos or [(ruta.name, fallo.par)])
                return
            antes = len(errores)
            for h in hijos:
                prueba(h, hondo + 1)
            errores.extend(dudosos)
            # carpetas sin coches dentro de un pack: no son un error si lo demas ha entrado
            if nuevos or estaban:
                errores[antes:] = [x for x in errores[antes:] if x[1][0] != 'e_nada']

        for r in map(Path, rutas):
            antes_nuevos, antes_estaban = len(nuevos), len(estaban)
            if r.exists():
                # los comprimidos van solos; una carpeta llena de ellos se abre uno a uno
                sueltos = [h for h in r.iterdir() if h.suffix.lower() in ('.zip', '.7z', '.rar')] if r.is_dir() else []
                prueba(r)
                for z in sueltos:
                    prueba(z, 9)
                if sueltos:
                    errores[:] = [x for x in errores if x[0] != r.name or x[1][0] != 'e_nada']
            else:
                errores.append((r.name, ['e_ruta', {}]))
            nombres = lee_nombres(r)
            for n in nuevos:
                if n not in self.coches:
                    self._nuevo(n, nombres)
            piezas = self._agrupa({*nuevos[antes_nuevos:], *estaban[antes_estaban:]})
            nuevos[:] = [n for n in nuevos if n not in piezas]; self.recogidas += len(piezas)
        self.guarda()
        # al probar las subcarpetas, un aviso puede salir dos veces o ser de un coche que al final ha entrado
        avisos = {clave for _, clave in AVISOS} | {'e_dudoso'}
        errores = [x for i, x in enumerate(errores) if x not in errores[:i] and not (x[1][0] in avisos and x[0] in nuevos)]
        return nuevos, sorted(set(estaban) - set(nuevos)), errores

    def quita(self, nombres):
        for n in nombres:
            if n in self.coches:
                for d in (self.imports / n, self.datos / 'prepared' / (n + SUFIJO), self.datos / 'vistas' / n):
                    shutil.rmtree(d, ignore_errors=True)
                self.coches.pop(n)
                self.montado = False
        self.guarda()

    def cambia(self, n, **opciones):
        c = self.coches[n]
        c.setdefault('texturas', 0)     # los de antes de la 1.1 no lo llevan
        rehacer = any(k in opciones and opciones[k] != c[k] for k in ('base', 'llantas', 'texturas'))
        nombre = opciones.get('nombre', c['nombre']) != c['nombre']
        self.montado = self.montado and all(c[k] == v for k, v in opciones.items() if k != 'nombre')
        c.update(opciones)
        if nombre and self.montado:     # el nombre solo esta en la lista: no hace falta convertir
            try:
                if n in (dentro := self._dentro()):
                    self._lista(self.salida / RECURSO, dentro)
                    self.puesto = False
            except OSError:             # ya no esta la carpeta, o no se puede escribir
                self.montado = False
        if rehacer:
            c.update(estado='pendiente', error='')
        self.guarda()

    def elegidos(self):
        """Los coches que entran en el recurso. Con mas de los que caben, los que se hayan elegido."""
        todos = sorted(self.coches)
        return todos if len(todos) <= MAX_COCHES else [n for n in todos if not self.coches[n].get('aparte')]

    def elige(self, nombres):
        cambian = [n for n, c in self.coches.items() if bool(c.get('aparte')) != (n not in nombres)]
        for n in cambian:
            self.coches[n]['aparte'] = n not in nombres
        self.montado = self.montado and not cambian
        self.guarda()

    # ---- convertir

    def _opciones(self, n):
        d, c = self.imports / n, self.coches[n]
        for archivo, valor in (('workshop-tune.json', {'donor': c['base']} if c['base'] else None),
                               ('workshop-wheels.json', {'wheels': 'stock'} if c['llantas'] == 'juego' else None)):
            if valor:
                escribe(d / archivo, json.dumps(valor))
            else:
                (d / archivo).unlink(missing_ok=True)

    def _motor(self, mods, n, accion):
        return ejecuta(MOTOR / 'rageconv.exe', 'workshop', mods / 'stream' / 'vehicles', self.imports, n + SUFIJO, accion, self.ref,
                       entorno={'RAGECONV_TEXTURE_CUT': str(self.coches[n].get('texturas', 0))})

    def vista(self, n, corte=0):
        """Dibuja el coche con las texturas asi de aligeradas. Devuelve la carpeta de las imagenes, lo que pesan las texturas
        (antes y despues) y las que mas cambian: [nombre, [ancho, alto, bytes] de antes, lo mismo de despues], en texture-N-a.png y texture-N-b.png."""
        final, d = self.datos / 'vistas' / n / str(corte), self.imports / n
        ficha = final / 'vista.json'
        if not ficha.is_file():
            salida = ejecuta(MOTOR / 'rageconv.exe', 'gallery', d, entorno={'RAGECONV_TEXTURE_CUT': str(corte)})
            m = re.search(r'(?m)^textures (\d+) (\d+)\s*$', salida)
            (d / 'preview.png').unlink(missing_ok=True)
            if not m or not all((d / 'preview' / f'{v}.png').is_file() for v in VISTAS):
                raise Fallo('e_vista')
            texturas = json.loads((d / 'preview' / 'textures.json').read_text('utf-8'))
            shutil.rmtree(final, ignore_errors=True); final.mkdir(parents=True)
            for v in (*VISTAS, *(f'texture-{i}-{x}' for i in range(len(texturas)) for x in 'ab')):
                os.replace(d / 'preview' / f'{v}.png', final / f'{v}.png')
            shutil.rmtree(d / 'preview', ignore_errors=True)
            escribe(ficha, json.dumps([[int(m[1]), int(m[2])], texturas]))      # lo ultimo: sin esto, la vista no vale
        return final, *json.loads(ficha.read_text('utf-8'))

    def convierte(self, avance=lambda n: None, a_la_vez=3):
        """Convierte lo pendiente y monta un unico recurso con todos. Devuelve el resumen."""
        if not self.coches:
            raise Fallo('e_vacio')
        juego = Path(self.juego) if self.juego and es_juego(self.juego) else carpeta_juego()
        if not juego:
            raise Fallo('e_juego')
        self.aviso('f_datos')
        self.ref.mkdir(exist_ok=True)
        for b in sorted({c['base'] for c in self.coches.values()}):
            ejecuta(MOTOR / 'mooconvert-importar.exe', 'referencias', juego, self.ref, *([b] if b else []))
        taller = self.datos / 'taller'
        shutil.rmtree(taller, ignore_errors=True)
        mods = taller / 'mods'
        (mods / 'stream' / 'vehicles').mkdir(parents=True)

        def uno(n):
            c = self.coches[n]
            c.update(estado='convirtiendo', error=''); avance(n)
            try:
                self._opciones(n)
                self._motor(mods, n, 'prepare')
                c['estado'] = 'convertido'
            except (Fallo, OSError) as e:
                c.update(estado='error', error=e.par if isinstance(e, Fallo) else ['e_raro', {'d': str(e)}])
            avance(n)

        elegidos = self.elegidos()
        for n in set(self.coches) - set(elegidos[:MAX_COCHES]):
            self.coches[n].update(estado='fuera', error=['e_cabe', {'n': MAX_COCHES}])
            avance(n)
        # solo se convierten los que caben; si alguno falla, su sitio es para el siguiente
        cola, buenos = elegidos[:], []
        with cf.ThreadPoolExecutor(a_la_vez) as ex:
            while cola and len(buenos) < MAX_COCHES:
                tanda, cola = cola[:MAX_COCHES - len(buenos)], cola[MAX_COCHES - len(buenos):]
                list(ex.map(uno, tanda))
                buenos += [n for n in tanda if self.coches[n]['estado'] == 'convertido']
        self.aviso('f_montando')
        dentro = []
        for n in buenos:
            c = self.coches[n]
            try:
                self._motor(mods, n, 'install')
                ini = (mods / 'stream' / 'vehicles' / (n + SUFIJO) / 'rvr-package.ini').read_text('utf-8')
                c['base_usada'] = re.search(r'(?m)^template = (\S+)', ini)[1]
                c['estado'] = 'listo'; dentro.append(n)
            except (Fallo, OSError, TypeError) as e:
                c.update(estado='error', error=e.par if isinstance(e, Fallo) else ['e_raro', {'d': str(e)}])
            avance(n)
        try:
            if not dentro:
                raise Fallo('e_ninguno')
            return self._monta(mods, dentro)
        finally:
            shutil.rmtree(taller, ignore_errors=True)
            self.guarda()

    def _dentro(self):
        """Los coches que lleva el recurso ya montado."""
        modelos = re.findall(r"(?m)^    \['([^']+)'\]", (self.salida / RECURSO / 'coches.lua').read_text('utf-8'))
        return [m[:-len(SUFIJO)] for m in modelos if m[:-len(SUFIJO)] in self.coches]

    def _lista(self, recurso, dentro):
        filas = ''.join(f"    [{lua(n + SUFIJO)}] = {lua(self.coches[n]['nombre'])},\n" for n in dentro)
        escribe(recurso / 'coches.lua', '-- Cars in this resource: model = name. Written by MooConvert.\nreturn {\n' + filas + '}\n')

    def _monta(self, mods, dentro):
        nuevo, final = self.salida / (RECURSO + '.nuevo'), self.salida / RECURSO
        shutil.rmtree(nuevo, ignore_errors=True)
        (nuevo / 'stream' / 'addon').mkdir(parents=True)
        for n in dentro:
            peso = 0
            for f in (mods / 'stream' / 'vehicles' / (n + SUFIJO) / 'addon').iterdir():
                peso += f.stat().st_size
                os.replace(f, nuevo / 'stream' / 'addon' / f.name)
            self.coches[n]['peso'] = peso
        for f in (mods / 'stream' / 'rvr_generated').iterdir():
            if f.suffix.lower() != '.txt':
                os.replace(f, nuevo / 'stream' / f.name)
        self._lista(nuevo, dentro)
        (nuevo / 'fxmanifest.lua').write_text(MANIFIESTO.format(n=len(dentro)), 'utf-8', newline='\n')
        (nuevo / MARCA).write_text('Folder made by MooConvert: it is rebuilt from scratch every time.\n', 'utf-8')
        archivos = [f for f in (nuevo / 'stream').rglob('*') if f.is_file()]
        total = sum(f.stat().st_size for f in archivos)
        cambia_carpeta(nuevo, final)
        avisos = [['a_archivo', {'d': f.name}] for f in (final / 'stream').rglob('*') if f.is_file() and f.stat().st_size > MAX_ARCHIVO]
        if total > MAX_TOTAL:
            avisos.append(['a_total', {}])
        self.montado, self.puesto = True, False
        return {'coches': dentro, 'total': total, 'avisos': avisos, 'carpeta': final}

    # ---- servidor del PC

    def _con_todo_cerrado(self):
        if en_marcha('vimp.exe', 'vimp-server.exe'):
            raise Fallo('e_cerrar')
        if not (self.servidor / 'server.cfg').is_file():
            raise Fallo('e_servidor')
        self._lee_cfg()     # si no se puede leer, se dice antes de tocar nada

    def _lee_cfg(self):
        """VI:MP solo lee server.cfg en UTF-8: en otra codificacion lo ignora entero."""
        try:
            with open(self.servidor / 'server.cfg', encoding='utf-8', newline='') as f:
                return f.read()
        except UnicodeDecodeError:
            raise Fallo('e_cfg')

    def _otros(self):
        """Las carpetas de los demas recursos encendidos."""
        lineas = re.findall(r"""(?mi)^[ \t]*(?:ensure|start|restart)[ \t]+(?:"([^"\r\n]+)"|'([^'\r\n]+)'|([^\s"']+))""", self._lee_cfg())
        activos = {''.join(x) for x in lineas} - {RECURSO}
        carpetas = {a: busca_recurso(self.servidor / 'resources', a) for a in sorted(activos)}
        return {a: d for a, d in carpetas.items() if d}

    def _reparte(self, recurso):
        """Los archivos que un recurso manda a los jugadores."""
        return [f for f in (recurso / 'stream').rglob('*') if f.is_file() and f.suffix.lower() not in ('.md', '.txt', '.ini')]

    def _otros_con_lista(self):
        """Los que traen su propia lista de vehiculos: solo puede haber una."""
        return [a for a, d in self._otros().items() if next(d.glob(f'stream/**/{LISTA}'), None)]

    def _menu(self, coches):
        admin = self.servidor / 'resources' / 'nox-admin'
        if admin.is_dir():
            filas = ''.join(f"Vehicles[{lua(n + SUFIJO)}] = {lua(self.coches[n]['nombre'])}\n" for n in coches)
            escribe(admin / 'addon_vehicles.lua', '-- Coches anadidos, para /car y el menu. Lo escribe el programa MooConvert: no lo cambies a mano.\n' + filas)

    def _cfg(self, poner, hacen_falta={}):
        ruta = self.servidor / 'server.cfg'
        texto = self._lee_cfg()
        # VI:MP no mira lo que va detras del nombre: puede haber un comentario
        linea = re.compile(rf"""(?mi)^[ \t]*(?:ensure|start|restart)[ \t]+(["']?){RECURSO}\1(?!\S)[^\r\n]*(?:\r?\n|\Z)""")
        antes, nl = texto, '\r\n' if '\r\n' in texto else '\n'
        final = lambda t: t + ('' if t.endswith('\n') or not t else nl)
        for ajuste, mb in hacen_falta.items():      # solo se suben, nunca se bajan
            m = re.search(rf'(?mi)^[ \t]*setr?[ \t]+{ajuste}[ \t]+"?(\d+)"?[ \t]*([^\r\n]*)', texto)
            # con algo detras del numero, aunque sea un comentario, VI:MP no lo acepta y usa el de serie
            if mb <= (int(m[1]) if m and not m[2] else SERIE[ajuste]):
                continue
            nuevo = f'set {ajuste} {mb}'
            texto = texto[:m.start()] + nuevo + texto[m.end():] if m else final(texto) + nuevo + nl
        if poner and not linea.search(texto):
            texto = final(texto) + f'ensure {RECURSO}{nl}'
        elif not poner:
            texto = linea.sub('', texto)
        if texto != antes:
            # una copia por cambio, para no perder nunca el original
            shutil.copy2(ruta, self.datos / f'server.cfg.{datetime.now():%Y-%m-%d_%H%M%S_%f}.antes')
            escribe(ruta, texto)

    def pon_en_servidor(self):
        self._con_todo_cerrado()
        hecho = self.salida / RECURSO
        if not (hecho / MARCA).is_file():
            raise Fallo('e_convierte_antes')
        if otros := self._otros_con_lista():
            raise Fallo('e_otra_lista', d=otros[0])
        destino = self.servidor / 'resources' / RECURSO
        if destino.exists() and not (destino / MARCA).is_file():
            raise Fallo('e_ajena', d=str(destino))
        # si algo se pasa de lo que acepta el lanzador de VI:MP, no puede entrar nadie: se dice antes de tocar nada
        mios = self._reparte(hecho)
        pesos = [f.stat().st_size for f in mios]
        if max(pesos) > MAX_ARCHIVO:
            raise Fallo('a_archivo', d=mios[pesos.index(max(pesos))].name)
        # el total es el de todo el servidor: si no llega, VI:MP deja fuera lo ultimo, que son estos coches
        total = sum(pesos) + sum(f.stat().st_size for d in self._otros().values() for f in self._reparte(d))
        if total > MAX_TOTAL:
            raise Fallo('e_total', gb=f'{total / (1 << 30):.1f}', m=MAX_TOTAL >> 30)
        nuevo = self.datos / 'para-el-servidor'
        shutil.rmtree(nuevo, ignore_errors=True)
        shutil.copytree(hecho, nuevo)
        cambia_carpeta(nuevo, destino)
        dentro = self._dentro()
        self._menu(dentro)
        self._cfg(True, {'vimp_stream_max_file_mb': min((max(pesos) >> 20) + 1, MAX_ARCHIVO >> 20),
                         'vimp_stream_max_total_mb': min((total >> 20) + 200, MAX_TOTAL >> 20)})
        self.puesto = True
        self.guarda()
        return dentro

    def quita_del_servidor(self):
        self._con_todo_cerrado()
        destino = self.servidor / 'resources' / RECURSO
        if destino.exists():
            if not (destino / MARCA).is_file():
                raise Fallo('e_ajena', d=str(destino))
            shutil.rmtree(destino)
        self._menu([])
        self._cfg(False)
        self.puesto = False
        self.guarda()

    def arregla_pc(self):
        """VI:MP 0.3.9 pierde la carpeta addon al descargar: se rehace en la descarga ya hecha, con enlaces."""
        if en_marcha('vimp.exe', 'vodka-native.exe'):
            raise Fallo('e_cerrar_juego')
        origen = self.servidor / 'resources' / RECURSO / 'stream' / 'addon'
        archivos = [f for f in origen.iterdir()] if origen.is_dir() else []
        if not archivos:
            raise Fallo('e_pon_antes')
        arreglados = 0
        for rev in self.cache_vimp.glob('*/*'):
            if not rev.is_dir() or not all((rev / f.name.lower()).is_file() for f in archivos):
                continue
            if any((rev / f.name.lower()).stat().st_size != f.stat().st_size or resumen(rev / f.name.lower()) != resumen(f) for f in archivos):
                continue
            (rev / 'addon').mkdir(exist_ok=True)
            for f in archivos:
                enlace = rev / 'addon' / f.name.lower()
                enlace.unlink(missing_ok=True)
                os.link(rev / f.name.lower(), enlace)
            arreglados += 1
        if not arreglados:
            raise Fallo('e_sin_descargar')
        return arreglados


def cambia_carpeta(nuevo, final):
    """Sustituye una carpeta por otra; si algo falla, deja la que habia."""
    viejo = Path(str(final) + '.viejo')
    shutil.rmtree(viejo, ignore_errors=True)
    if final.exists():
        os.replace(final, viejo)
    try:
        shutil.move(nuevo, final)
    except OSError:
        shutil.rmtree(final, ignore_errors=True)
        if viejo.exists():
            os.replace(viejo, final)
        raise
    shutil.rmtree(viejo, ignore_errors=True)


def lee_nombres(ruta):
    """Nombres que el autor puso con AddTextEntry('codigo', 'Nombre')."""
    textos = []
    try:
        if ruta.is_dir():
            textos = [f.read_text('utf-8', errors='replace') for f in ruta.rglob('*.lua') if f.is_file() and f.stat().st_size < 1 << 20]
        elif ruta.suffix.lower() == '.zip':
            with zipfile.ZipFile(ruta) as z:
                textos = [z.read(i).decode('utf-8', 'replace') for i in z.infolist() if i.filename.lower().endswith('.lua') and i.file_size < 1 << 20]
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError):
        pass
    rx = re.compile(r"""AddTextEntry\(\s*(["'])(.+?)\1\s*,\s*(["'])((?:\\.|(?!\3).)+)\3\s*\)""")
    return {m[1].lower(): re.sub(r'\\(.)', r'\1', m[3]).strip()[:60] for t in textos for m in rx.findall(t) if m[3].strip()}


def nombre_bonito(carpeta, n, nombres):
    try:
        meta = (carpeta / 'vehicles.meta').read_text('utf-8', errors='replace')
    except OSError:
        meta = ''
    fila = re.search(rf'(?is)<modelName>\s*{re.escape(n)}\s*</modelName>(.*?)(?=<modelName>|\Z)', meta)
    dato = lambda k: (m[1].strip() if fila and (m := re.search(rf'(?i)<{k}>([^<]*)</{k}>', fila[1])) else '')
    codigo, marca = dato('gameName'), dato('vehicleMakeName')
    puesto = nombres.get(codigo.lower()) or nombres.get(n.lower())
    marca = nombres.get(marca.lower(), marca.title() if len(marca) > 3 else marca.upper())
    if puesto:
        return puesto if not marca or marca.lower() in puesto.lower() else f'{marca} {puesto}'
    return (marca if ' ' in marca else f'{marca} {n}'.strip())[:60]


MANIFIESTO = """fx_version 'cerulean'
game 'common'

description '{n} GTA V cars converted for GTA VI (1.0.2.1)'
version '1.0.1'

-- Made by MooConvert. Do not edit: it is rebuilt from scratch every time.
-- stream/addon/ holds the cars. The folder must be called addon, or the game loads them too late.
-- stream/lights_and_vehicleinfo.zmt is the game's vehicle list plus these cars. A server can only have one.
"""
