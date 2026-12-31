"""Ventana de MooConvert: metes coches de FiveM (GTA V) y salen listos para VI:MP (GTA VI)."""
import ctypes, os, sys, threading, traceback
from pathlib import Path

from PySide6.QtCore import QEvent, QLockFile, QPointF, QRectF, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QFontDatabase, QFontMetrics, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QDialog, QFileDialog, QFrame, QGraphicsOpacityEffect, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMenu, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nucleo, textos
from textos import t

PAPEL, HOJA, TINTA, GRIS, LINEA, ROJO, ROJO_OSCURO = '#F6F4EF', '#FFFFFF', '#121214', '#6B6E76', '#E3DFD6', '#B5172F', '#961226'
SEGUIDAS = Qt.CursorShape.PointingHandCursor

ESTILO = f"""
* {{ font-family: 'Outfit'; color: {TINTA}; outline: none; }}
QWidget#fondo, QScrollArea, QScrollArea > QWidget > QWidget, QDialog {{ background: {PAPEL}; border: none; }}
QLabel {{ background: transparent; }}
QLabel[tipo='gris'] {{ color: {GRIS}; font-size: 13px; }}
QLabel[tipo='mini'] {{ color: {GRIS}; font-size: 11px; }}
QLabel[tipo='error'] {{ color: {ROJO}; font-size: 13px; }}
QFrame[tipo='linea'] {{ background: {LINEA}; border: none; max-height: 1px; min-height: 1px; }}
QPushButton {{ border: none; background: transparent; font-size: 14px; padding: 4px 0; text-align: left; }}
QPushButton:hover, QPushButton:focus {{ color: {ROJO}; }}
QPushButton:disabled {{ color: #A9A79F; }}
QPushButton::menu-indicator {{ width: 0; image: none; }}
QPushButton[tipo='subrayado'] {{ border-bottom: 1px solid {TINTA}; padding: 2px 0; font-size: 15px; }}
QPushButton[tipo='subrayado']:hover, QPushButton[tipo='subrayado']:focus {{ border-bottom-color: {ROJO}; }}
QPushButton[tipo='fuerte'] {{ background: {ROJO}; color: white; border-radius: 22px; min-height: 44px; max-height: 44px; padding: 0 28px; font-size: 15px; font-weight: 500; text-align: center; }}
QPushButton[tipo='fuerte']:hover, QPushButton[tipo='fuerte']:focus {{ background: {ROJO_OSCURO}; color: white; }}
QPushButton[tipo='fuerte']:disabled {{ background: {LINEA}; color: {GRIS}; }}
QPushButton[tipo='suave'] {{ border: 1px solid #CFCABF; border-radius: 17px; min-height: 32px; max-height: 32px; padding: 0 18px; font-size: 13px; text-align: center; }}
QPushButton[tipo='suave']:hover, QPushButton[tipo='suave']:focus {{ border-color: {ROJO}; }}
QLineEdit {{ background: transparent; border: none; border-bottom: 1px solid transparent; font-size: 17px; font-weight: 500; padding: 0 0 1px 0; selection-background-color: {ROJO}; selection-color: white; }}
QLineEdit:hover {{ border-bottom-color: #CFCABF; }}
QLineEdit:focus {{ border-bottom-color: {ROJO}; }}
QLineEdit[tipo='buscar'] {{ font-size: 16px; font-weight: 400; border-bottom-color: #CFCABF; padding: 6px 0; }}
QListWidget {{ background: transparent; border: none; font-size: 15px; }}
QListWidget::item {{ padding: 9px 4px; border-bottom: 1px solid {LINEA}; color: {TINTA}; }}
QListWidget::item:selected {{ background: transparent; color: {ROJO}; }}
QListWidget::item:hover {{ color: {ROJO}; }}
QMenu {{ background: {HOJA}; border: 1px solid {LINEA}; padding: 6px; }}
QMenu::item {{ padding: 8px 26px 8px 14px; font-size: 14px; }}
QMenu::item:selected {{ color: {ROJO}; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #D5D0C5; border-radius: 4px; min-height: 40px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; border: none; height: 0; }}
"""


def mis_archivos():
    """Donde se guardan los coches: junto al programa, o en AppData si ahi no se puede escribir."""
    junto = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent / 'MooConvert-archivos'
    for d in (junto, Path(os.environ['LOCALAPPDATA'], 'MooConvert')):
        try:
            d.mkdir(parents=True, exist_ok=True)
            (d / '.prueba').write_text(''); (d / '.prueba').unlink()
            return d
        except OSError:
            pass
    raise SystemExit('No writable folder')


def etiqueta(texto='', tipo=None, tam=None, peso=None, ajusta=False):
    e = QLabel(texto)
    if tipo:
        e.setProperty('tipo', tipo)
    if tam:
        e.setStyleSheet(f'font-size: {tam}px; font-weight: {peso or 400};')
    e.setWordWrap(ajusta)
    return e


def boton(texto, orden=None, tipo=None):
    b = QPushButton(texto); b.setCursor(SEGUIDAS); b.setFocusPolicy(Qt.FocusPolicy.TabFocus)
    if tipo:
        b.setProperty('tipo', tipo)
    if orden:
        b.clicked.connect(lambda *_: orden())
    return b


def linea():
    f = QFrame(); f.setProperty('tipo', 'linea')
    return f


def fila(*cosas, hueco=0, margen=(0, 0, 0, 0)):
    c = QHBoxLayout(); c.setSpacing(hueco); c.setContentsMargins(*margen)
    for x in cosas:
        c.addStretch() if x is None else c.addLayout(x) if isinstance(x, (QHBoxLayout, QVBoxLayout)) else c.addWidget(x)
    return c


def columna(*cosas, hueco=0, margen=(0, 0, 0, 0)):
    c = QVBoxLayout(); c.setSpacing(hueco); c.setContentsMargins(*margen)
    for x in cosas:
        c.addStretch() if x is None else c.addSpacing(x) if isinstance(x, int) else c.addLayout(x) if isinstance(x, (QHBoxLayout, QVBoxLayout)) else c.addWidget(x)
    return c


def dibuja_coche(p, r, color, grosor):
    """El dibujo de la casa: un coche de un solo trazo."""
    e = r.width() / 200
    x = lambda a, b: QPointF(r.x() + a * e, r.y() + b * e)
    c = QPainterPath(x(2, 62))
    c.lineTo(x(16, 62)); c.moveTo(x(56, 62)); c.lineTo(x(138, 62)); c.moveTo(x(178, 62)); c.lineTo(x(188, 62))
    c.cubicTo(x(198, 62), x(199, 50), x(192, 43)); c.cubicTo(x(182, 34), x(164, 30), x(144, 28))
    c.cubicTo(x(126, 12), x(112, 6), x(88, 6)); c.cubicTo(x(62, 6), x(46, 14), x(32, 28))
    c.cubicTo(x(14, 31), x(6, 36), x(5, 48)); c.lineTo(x(2, 62))
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(color), grosor, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)); p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(c)
    for cx in (36, 158):
        p.drawEllipse(x(cx, 62), 14 * e, 14 * e)


class Coche(QWidget):
    def __init__(self, ancho=200):
        super().__init__(); self.setFixedSize(ancho + 8, int(ancho * .4) + 8); self.color = TINTA

    def paintEvent(self, _):
        p = QPainter(self); dibuja_coche(p, QRectF(4, 4, self.width() - 8, self.height() - 8), self.color, 2)


class Hilo(QWidget):
    """Linea fina de progreso."""

    def __init__(self):
        super().__init__(); self.setFixedHeight(2); self.valor, self.paso = 0.0, 0
        self.reloj = QTimer(self); self.reloj.timeout.connect(self.anda)

    def pon(self, valor):
        self.valor = valor
        self.reloj.start(16) if valor < 0 else self.reloj.stop()
        self.update()

    def anda(self):
        self.paso = (self.paso + 1) % 140; self.update()

    def paintEvent(self, _):
        p = QPainter(self); a = self.width(); p.fillRect(0, 0, a, 1, QColor(LINEA))
        if self.valor < 0:
            p.fillRect(QRectF((self.paso / 140 * 1.3 - .3) * a, 0, a * .3, 2), QColor(ROJO))
        elif self.valor > 0:
            p.fillRect(QRectF(0, 0, a * self.valor, 2), QColor(ROJO))


class Punto(QWidget):
    def __init__(self):
        super().__init__(); self.setFixedSize(8, 8); self.color = '#CFCABF'

    def pon(self, color):
        self.color = color; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(self.color)); p.drawEllipse(0, 0, 8, 8)


class Imagen(QWidget):
    """Una vista del coche, o una textura antes y despues. Con el raton pulsado se ve a tamano real."""

    def __init__(self):
        super().__init__(); self.setFixedSize(836, 418); self.setCursor(Qt.CursorShape.CrossCursor); self.foto, self.otra, self.lupa = QPixmap(), None, None

    def pon(self, ruta, otra=None):
        self.foto, self.otra = QPixmap(str(ruta)) if ruta else QPixmap(), QPixmap(str(otra)) if otra else None; self.update()

    def mousePressEvent(self, e):
        self.lupa = e.position(); self.update()

    def mouseMoveEvent(self, e):
        self.mousePressEvent(e)

    def mouseReleaseEvent(self, _):
        self.lupa = None; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.fillRect(self.rect(), QColor(HOJA)); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.foto.isNull():
            return dibuja_coche(p, QRectF(self.width() / 2 - 80, self.height() / 2 - 36, 160, 64), LINEA, 2)
        if self.otra:
            return self.pinta_dos(p)
        if self.lupa is None:
            return p.drawPixmap(QRectF(self.rect()), self.foto, QRectF(self.foto.rect()))
        e = self.devicePixelRatioF(); a, h = self.width() * e, self.height() * e      # un punto de la foto, un punto de la pantalla
        x = min(1, max(0, self.lupa.x() / self.width())) * max(0, self.foto.width() - a); y = min(1, max(0, self.lupa.y() / self.height())) * max(0, self.foto.height() - h)
        p.drawPixmap(QRectF(self.rect()), self.foto, QRectF(x, y, a, h))

    def pinta_dos(self, p):
        """El mismo trozo de las dos, al mismo tamano: la de despues tiene menos puntos y se estira, como en el juego."""
        lado, ancho, alto = (self.width() - 8) / 2, self.foto.width(), self.foto.height(); e = self.devicePixelRatioF()
        if self.lupa is None:
            escala = min(lado / ancho, self.height() / alto); trozo = QRectF(0, 0, ancho, alto)
        else:
            escala = max(1 / e, min(lado / ancho, self.height() / alto) * 2); a, h = min(ancho, lado / escala), min(alto, self.height() / escala)
            x = min(1, max(0, self.lupa.x() % (lado + 8) / lado)); y = min(1, max(0, self.lupa.y() / self.height())); trozo = QRectF(x * (ancho - a), y * (alto - h), a, h)
        w, h = trozo.width() * escala, trozo.height() * escala
        for k, foto in enumerate((self.foto, self.otra)):
            r = foto.width() / ancho; q = foto.height() / alto
            p.drawPixmap(QRectF(k * (lado + 8) + (lado - w) / 2, (self.height() - h) / 2, w, h), foto, QRectF(trozo.x() * r, trozo.y() * q, trozo.width() * r, trozo.height() * q))


class Fila(QWidget):
    """Un coche de la lista."""

    def __init__(self, v, n):
        super().__init__(); self.v, self.n = v, n
        self.nombre = QLineEdit(); self.nombre.setMaxLength(60); self.nombre.setTextMargins(-2, 0, 0, 0); self.nombre.setCursorPosition(0)
        self.nombre.editingFinished.connect(self.renombra)
        self.modelo, self.motivo = etiqueta(n + nucleo.SUFIJO, 'gris'), etiqueta('', 'error', ajusta=True)
        self.ver = boton('', lambda: v.ve_coche(n)); self.ver.setStyleSheet('font-size: 13px;')
        self.b_piezas = boton('', self.abre_piezas); self.b_piezas.setStyleSheet(f'color: {GRIS}; font-size: 13px;'); self.piezas, self.caja_piezas = [], None
        self.motivo.hide(); self.copiar = boton('', lambda: v.copia_informe(n)); self.copiar.setStyleSheet(f'color: {GRIS}; font-size: 13px;'); self.copiar.hide()
        izquierda = QWidget(); izquierda.setLayout(columna(self.nombre, self.modelo, fila(self.ver, None), fila(self.b_piezas, None), self.motivo, fila(self.copiar, None), hueco=1)); izquierda.setMinimumWidth(180)
        self.t_base, self.t_llantas = etiqueta('', 'mini'), etiqueta('', 'mini')
        self.base, self.llantas = boton('', lambda: v.elige_base(n)), boton('', self.cambia_llantas)
        a, b = QWidget(), QWidget(); a.setFixedWidth(210); b.setFixedWidth(120)
        a.setLayout(columna(self.t_base, self.base)); b.setLayout(columna(self.t_llantas, self.llantas))
        self.punto, self.estado, self.peso = Punto(), etiqueta('', tam=14), etiqueta('', 'mini')
        c = QWidget(); c.setFixedWidth(140); c.setLayout(columna(fila(self.punto, self.estado, None, hueco=8), fila(self.peso, None, margen=(16, 0, 0, 0)), hueco=2))
        self.quitar = boton('', lambda: v.quita(n)); self.quitar.setStyleSheet(f'color: {GRIS}; font-size: 13px;')
        self.velo = QGraphicsOpacityEffect(self.quitar); self.velo.setOpacity(0); self.quitar.setGraphicsEffect(self.velo)
        self.quitar.installEventFilter(self)
        arriba = Qt.AlignmentFlag.AlignVCenter
        f = QHBoxLayout(); f.setContentsMargins(0, 16, 14, 16); f.setSpacing(18)
        f.addWidget(izquierda, 1, arriba)
        for w in (a, b, c, self.quitar):
            f.addWidget(w, 0, arriba)
        self.hueco = QVBoxLayout(); self.setLayout(columna(f, self.hueco, linea())); self.pinta()

    def abre_piezas(self):
        if self.caja_piezas:
            self.caja_piezas.hide(); self.caja_piezas.deleteLater(); self.caja_piezas = None
        else:
            g, n = QGridLayout(), len(self.n); g.setHorizontalSpacing(18); g.setVerticalSpacing(6); g.setContentsMargins(0, 8, 0, 0)
            for i, p in enumerate(self.piezas):
                nombre = p[n:] if p.lower().startswith(self.n.lower()) else p
                e = etiqueta(nombre.strip('_').replace('_', ' ') or p); e.setStyleSheet('font-size: 13px;'); e.setToolTip(p); g.addWidget(e, i // 4, i % 4)
            for k in range(4):
                g.setColumnStretch(k, 1)
            self.caja_piezas = QWidget(); caja = columna(etiqueta(t('piezas_sub'), 'gris', ajusta=True), margen=(16, 0, 14, 18)); caja.addLayout(g); self.caja_piezas.setLayout(caja); self.hueco.addWidget(self.caja_piezas)
        self.pinta()

    def eventFilter(self, o, e):
        if e.type() in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):     # tambien se llega con el tabulador
            self.velo.setOpacity(1 if e.type() == QEvent.Type.FocusIn else 0)
        return False

    def enterEvent(self, _):
        self.velo.setOpacity(1)

    def leaveEvent(self, _):
        self.velo.setOpacity(0)

    def renombra(self):
        c, nuevo = self.v.garaje.coches.get(self.n), self.nombre.text().strip()
        if c and nuevo and nuevo != c['nombre'] and not self.v.ocupado:
            self.v.garaje.cambia(self.n, nombre=nuevo); self.v.pie()
        elif c:
            self.nombre.setText(c['nombre'])
        self.nombre.setCursorPosition(0)

    def cambia_llantas(self):
        c = self.v.garaje.coches[self.n]
        self.v.garaje.cambia(self.n, llantas='propias' if c['llantas'] == 'juego' else 'juego'); self.pinta(); self.v.pie()

    def pinta(self):
        c = self.v.garaje.coches[self.n]
        if not self.nombre.hasFocus():
            self.nombre.setText(c['nombre']); self.nombre.setCursorPosition(0)
        self.t_base.setText(t('conduccion')); self.t_llantas.setText(t('llantas')); self.quitar.setText(t('quitar'))
        piezas = self.v.garaje.piezas(self.n)
        if piezas != self.piezas:
            self.piezas = piezas
            if self.caja_piezas:        # se cierra: ya no ensena lo que hay
                return self.abre_piezas()
        self.b_piezas.setText(('− ' if self.caja_piezas else '+ ') + (t('una_pieza') if len(piezas) == 1 else t('piezas', n=len(piezas)))); self.b_piezas.setVisible(bool(piezas))
        hecho = [f'−{c["texturas"]} %'] * bool(c.get('texturas')) + [t('lejos_fila')] * bool(c.get('lejos')); self.ver.setText(t('ver') + (f' ({", ".join(hecho)})' if hecho else ''))
        base = c['base'] or (c.get('base_usada') if c['estado'] == 'listo' else '')
        nombre = nucleo.BASES.get(base, base) if base else t('auto')
        self.base.setText(QFontMetrics(self.base.font()).elidedText(nombre, Qt.TextElideMode.ElideRight, 200)); self.base.setToolTip(nombre)
        self.llantas.setText(t('del_juego' if c['llantas'] == 'juego' else 'suyas'))
        self.estado.setText(t(c['estado'])); mal = c['estado'] in ('error', 'fuera')
        self.punto.pon(ROJO if mal or c['estado'] == 'convirtiendo' else TINTA if c['estado'] in ('listo', 'convertido') else '#CFCABF')
        self.peso.setText(f"{c['peso'] >> 20} MB" if c['estado'] == 'listo' and c.get('peso') else '')
        self.motivo.setText(t(c['error'][0], **c['error'][1]) if mal and c['error'] else ''); self.motivo.setVisible(bool(mal and c['error']))
        self.copiar.setText(t('copiar')); self.copiar.setVisible(c['estado'] == 'error')
        for w in (self.nombre, self.ver, self.base, self.llantas, self.quitar):
            w.setEnabled(not self.v.ocupado)


class Dialogo(QDialog):
    def __init__(self, v, titulo, sub=''):
        super().__init__(v); self.setWindowTitle('MooConvert'); self.setMinimumWidth(460); barra_clara(self)
        self.caja = columna(etiqueta(titulo, tam=24, peso=400, ajusta=True), 6, etiqueta(sub, 'gris', ajusta=True), 16, margen=(32, 28, 32, 26)); self.setLayout(self.caja)


class Ventana(QWidget):
    haz = Signal(object)

    def __init__(self, rutas, garaje=None):
        super().__init__(); self.setObjectName('fondo'); self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setWindowTitle('MooConvert'); self.resize(1040, 700); self.setMinimumSize(900, 560); self.setAcceptDrops(True)
        self.haz.connect(lambda f: f()); self.ocupado, self.filas, self.dicho = False, {}, None
        mios = mis_archivos() if garaje is None else None
        self.garaje = garaje or nucleo.Garaje(mios / 'datos', mios / 'salida')
        self.garaje.aviso = lambda clave: self.haz.emit(lambda: self.dice(clave))
        textos.pon_idioma(self.garaje.idioma)
        self.dibuja(); self.textos(); self.lista()
        if rutas:
            QTimer.singleShot(150, lambda: self.mete(rutas))

    # ---- piezas

    def dibuja(self):
        marca = QLabel("<span style='font-weight:600'>Moo</span><span style='font-weight:300'>Convert</span>"); marca.setStyleSheet('font-size: 24px;')
        self.b_idioma, self.b_ajustes = boton('', self.menu_idioma), boton('', self.ve_ajustes)
        self.b_nueva, self.nueva = boton('', lambda: QDesktopServices.openUrl(QUrl(nucleo.DESCARGA)), 'suave'), None; self.b_nueva.hide()
        self.cuerpo = QStackedWidget()
        # sin coches
        self.coche, self.l_suelta, self.l_sub = Coche(), etiqueta('', tam=38, peso=300), etiqueta('', 'gris')
        self.l_sub.setStyleSheet(f'font-size: 16px; color: {GRIS};')
        self.b_carpeta, self.b_archivo = boton('', self.elige_carpeta, 'subrayado'), boton('', self.elige_archivos, 'subrayado')
        centro = lambda w: fila(None, w, None)
        vacio = QWidget(); vacio.setLayout(columna(None, centro(self.coche), 34, centro(self.l_suelta), 10, centro(self.l_sub), 34, fila(None, self.b_carpeta, self.b_archivo, None, hueco=34), None, 20))
        # lista
        self.l_cuantos, self.b_elegir, self.b_anadir = etiqueta('', tam=28, peso=300), boton('', self.elige_coches, 'suave'), boton('', self.menu_anadir, 'suave')
        self.zona = QVBoxLayout(); self.zona.setContentsMargins(0, 0, 0, 0); self.zona.setSpacing(0)
        dentro = QWidget(); dentro.setLayout(columna(self.zona, None)); rollo = self.rollo(dentro)
        coches = QWidget(); coches.setLayout(columna(fila(self.l_cuantos, None, self.b_elegir, self.b_anadir, hueco=26, margen=(48, 8, 48, 14)), rollo))
        self.ajustes = QWidget(); self.caja_ajustes = QVBoxLayout(self.ajustes); self.caja_ajustes.setContentsMargins(0, 0, 0, 0)
        for w in (vacio, coches, self.ajustes):
            self.cuerpo.addWidget(w)
        # pie
        self.hilo, self.mensaje = Hilo(), etiqueta('', 'gris', ajusta=True); self.mensaje.setStyleSheet(f'font-size: 14px; color: {GRIS};')
        self.b_abrir, self.b_fuerte = boton('', lambda: os.startfile(self.garaje.salida / nucleo.RECURSO), None), boton('', self.siguiente, 'fuerte')
        abajo = QHBoxLayout(); abajo.setContentsMargins(48, 18, 48, 22); abajo.setSpacing(26)
        self.b_reintentar = boton('', self.convierte)
        abajo.addWidget(self.mensaje, 1); abajo.addWidget(self.b_reintentar); abajo.addWidget(self.b_abrir); abajo.addWidget(self.b_fuerte)
        self.abajo = QWidget(); self.abajo.setLayout(columna(self.hilo, abajo)); self.abajo.setMinimumHeight(88)
        self.setLayout(columna(fila(marca, None, self.b_nueva, self.b_idioma, self.b_ajustes, hueco=28, margen=(48, 28, 48, 18)), self.cuerpo, self.abajo))

    def rollo(self, dentro):
        r = QScrollArea(); r.setWidget(dentro); r.setWidgetResizable(True); r.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        dentro.layout().setContentsMargins(48, 0, 40, 10)
        return r

    def textos(self):
        self.b_nueva.setText(t('nueva', v=self.nueva)); self.b_nueva.setVisible(bool(self.nueva) and self.garaje.avisar)
        self.b_idioma.setText(textos.IDIOMAS[textos._idioma]); self.l_suelta.setText(t('suelta')); self.l_sub.setText(t('suelta_sub'))
        self.b_carpeta.setText(t('carpeta')); self.b_archivo.setText(t('archivo')); self.b_anadir.setText(t('anadir')); self.b_elegir.setText(t('elegir')); self.b_abrir.setText(t('abrir')); self.b_reintentar.setText(t('reintentar'))
        for f in self.filas.values():
            f.pinta()
            if f.caja_piezas:       # se vuelve a hacer, en el idioma nuevo
                f.abre_piezas(); f.abre_piezas()
        if self.cuerpo.currentWidget() is self.ajustes:
            self.monta_ajustes()
        self.dice(*(self.dicho or [None])); self.pie()

    def mira_version(self):
        """Pregunta a GitHub si hay una version mas nueva. No descarga nada ni manda nada de los coches."""
        def hilo():
            nueva = nucleo.version_nueva()
            self.haz.emit(lambda: (setattr(self, 'nueva', nueva), self.textos()) if nueva else None)
        if self.garaje.avisar:
            threading.Thread(target=hilo, daemon=True).start()

    def cambia_avisar(self):
        self.garaje.avisar = not self.garaje.avisar; self.garaje.guarda(); self.textos(); self.mira_version()

    # ---- estado

    def lista(self):
        for n in [n for n in self.filas if n not in self.garaje.coches]:
            self.filas.pop(n).deleteLater()
        orden = sorted(self.garaje.coches, key=lambda n: (self.garaje.coches[n]['nombre'].lower(), n))
        for i, n in enumerate(orden):
            if n not in self.filas:
                self.filas[n] = Fila(self, n)
            self.zona.removeWidget(self.filas[n]); self.zona.insertWidget(i, self.filas[n]); self.filas[n].pinta()
        if self.cuerpo.currentWidget() is not self.ajustes:
            self.cuerpo.setCurrentIndex(1 if orden else 0)
        self.pie()

    def pie(self):
        """El boton grande dice siempre cual es el paso siguiente."""
        n, g, en_ajustes = len(self.garaje.coches), self.garaje, self.cuerpo.currentWidget() is self.ajustes
        self.l_cuantos.setText(t('un_coche') if n == 1 else t('coches', n=n))
        self.b_elegir.setVisible(n > nucleo.MAX_COCHES)
        self.b_ajustes.setText(t('volver' if en_ajustes else 'ajustes'))
        self.paso = None if not n else self.convierte if not g.montado else None if g.puesto else self.pon
        self.b_fuerte.setText(t('convirtiendo') if self.ocupado == 'convierte' else t('poner') if g.montado else t('convertir'))
        self.b_fuerte.setVisible(bool(self.paso) and not en_ajustes); self.b_abrir.setVisible(g.montado and not en_ajustes and not self.ocupado)
        # con el recurso ya montado, los que fallaron necesitan su propio boton
        self.b_reintentar.setVisible(g.montado and not en_ajustes and not self.ocupado and any(c['estado'] == 'error' for c in g.coches.values()))
        for b in (self.b_fuerte, self.b_ajustes, self.b_elegir, self.b_anadir, self.b_carpeta, self.b_archivo):
            b.setEnabled(not self.ocupado)

    def siguiente(self):
        if self.paso and not self.ocupado:
            self.paso()

    def dice(self, clave=None, datos=None):
        self.dicho = [clave, datos] if clave else None
        self.mensaje.setText(t(clave, **(datos or {})) if clave else '')
        self.mensaje.setStyleSheet(f"font-size: 14px; color: {ROJO if clave and clave[:2] in ('e_', 'a_') else GRIS};")

    def trabaja(self, orden, al_acabar, nombre='lee', avance=-1):
        if self.ocupado:
            return
        self.ocupado = nombre; self.hilo.pon(avance); self.lista()

        def hilo():
            try:
                r, e = orden(), None
            except nucleo.Fallo as x:
                r, e = None, x.par
            except Exception as x:
                nucleo.anota(nombre, traceback.format_exc()); r, e = None, ['e_raro', {'d': str(x)}]
            self.haz.emit(lambda: self.acaba(al_acabar, r, e))
        threading.Thread(target=hilo, daemon=True).start()

    def acaba(self, al_acabar, r, e):
        self.ocupado = False; self.hilo.pon(0); self.lista()
        if self.cuerpo.currentWidget() is self.ajustes:
            self.monta_ajustes()
        self.dice(*e) if e else al_acabar(r)

    # ---- acciones

    def mete(self, rutas):
        self.dice('leyendo'); self.trabaja(lambda: self.garaje.mete(rutas), self.metidos)

    def metidos(self, r):
        nuevos, estaban, errores = r
        if self.garaje.recogidas and not nuevos:
            self.dice('piezas_metidas', {'n': self.garaje.recogidas})
        elif nuevos or not estaban:
            self.dice('metidos', {'n': len(nuevos)})
        else:
            self.dice('estaban', {'d': ', '.join(estaban[:6]) + ('…' if len(estaban) > 6 else '')})
        if len(errores) == 1 and not nuevos and not estaban:
            self.dice(*errores[0][1])
        elif errores:
            d = Dialogo(self, t('no_entraron')); dentro = QWidget()
            dentro.setLayout(columna(*[columna(etiqueta(n, tam=15, peso=500), etiqueta(t(e[0], **e[1]), 'gris', ajusta=True), hueco=2, margen=(0, 0, 0, 14)) for n, e in errores[:60]], None))
            r = self.rollo(dentro); dentro.layout().setContentsMargins(0, 0, 12, 0); r.setMinimumHeight(min(320, 62 * len(errores))); d.caja.addWidget(r); d.caja.addSpacing(16)
            d.caja.addLayout(fila(boton(t('copiar'), self.copia_informe), None, boton(t('entendido'), d.accept, 'fuerte'))); d.open()

    def convierte(self):
        if len(self.garaje.elegidos()) > nucleo.MAX_COCHES:
            return self.elige_coches(self.convierte)
        total, hechos = max(1, len(self.garaje.coches)), set()

        def avance(n):
            if self.garaje.coches[n]['estado'] != 'convirtiendo':
                hechos.add(n)
            self.haz.emit(lambda: (self.filas[n].pinta(), self.hilo.pon(max(.02, len(hechos) / total)), self.dice('avance', {'n': len(hechos), 't': total})))
        self.trabaja(lambda: self.garaje.convierte(avance), lambda r: self.dice(*(r['avisos'][0] if r['avisos'] else ['hecho', {'n': len(r['coches']), 'mb': r['total'] >> 20}])), 'convierte')

    def pon(self):
        self.trabaja(self.garaje.pon_en_servidor, lambda r: self.dice('puestos'))

    def copia_informe(self, n=None):
        QApplication.clipboard().setText(self.garaje.informe(n)); self.dice('copiado')

    def quita(self, n):
        if not self.ocupado:
            self.garaje.quita([n]); self.dice(); self.lista()

    def elige_carpeta(self):
        if d := QFileDialog.getExistingDirectory(self, t('carpeta')):
            self.mete([d])

    def elige_archivos(self):
        f, _ = QFileDialog.getOpenFileNames(self, t('archivo'), '', 'ZIP, RAR, 7z, RPF (*.zip *.rar *.7z *.rpf)')
        if f:
            self.mete(f)

    def menu(self, b, cosas):
        m = QMenu(self)
        for texto, orden in cosas:
            m.addAction(texto).triggered.connect(lambda *_, o=orden: o())
        m.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose); m.popup(b.mapToGlobal(b.rect().bottomLeft()) + QPointF(-12, 6).toPoint())

    def menu_anadir(self):
        self.menu(self.b_anadir, [(t('carpeta'), self.elige_carpeta), (t('archivo'), self.elige_archivos)])

    def menu_idioma(self):
        self.menu(self.b_idioma, [(nombre, lambda c=c: self.idioma(c)) for c, nombre in textos.IDIOMAS.items()])

    def idioma(self, c):
        self.garaje.idioma = textos.pon_idioma(c); self.garaje.guarda(); self.textos()

    def elige_base(self, n):
        d = Dialogo(self, t('elige_base'), t('elige_base_sub')); d.setFixedSize(480, 600)
        busca, caja = QLineEdit(), QListWidget(); busca.setProperty('tipo', 'buscar'); busca.setPlaceholderText(t('buscar'))
        caja.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel); caja.setCursor(SEGUIDAS)
        todos = [('', t('auto'))] + sorted(nucleo.BASES.items(), key=lambda x: x[1].lower())
        for clave, nombre in todos:
            i = QListWidgetItem(nombre); i.setData(Qt.ItemDataRole.UserRole, clave); caja.addItem(i)
            if clave == self.garaje.coches[n]['base']:
                caja.setCurrentItem(i)

        def filtra(q):
            q = q.lower().strip(); primero = None
            for k in range(caja.count()):
                i = caja.item(k); ve = q in i.text().lower() or q in i.data(Qt.ItemDataRole.UserRole); i.setHidden(not ve)
                primero = primero or (i if ve else None)
            caja.setCurrentItem(primero)

        def usa(i):
            if i:
                self.garaje.cambia(n, base=i.data(Qt.ItemDataRole.UserRole)); d.accept(); self.filas[n].pinta(); self.dice(); self.pie()
        busca.textChanged.connect(filtra); busca.returnPressed.connect(lambda: usa(caja.currentItem())); caja.itemClicked.connect(usa); caja.itemActivated.connect(lambda i: d.isVisible() and usa(i))
        d.caja.addWidget(busca); d.caja.addSpacing(6); d.caja.addWidget(caja); busca.setFocus(); d.open()

    def ve_coche(self, n):
        """El coche dibujado, cuanto se aligeran sus texturas y si se aligera de lejos."""
        if self.ocupado:
            return
        g = self.garaje; d = Dialogo(self, g.coches[n]['nombre'], t('ver_sub')); foto, texto = Imagen(), etiqueta('', 'gris', ajusta=True); texto.setMinimumHeight(36)
        d.vista, d.corte, d.carpeta, d.abierto = nucleo.VISTAS[0], g.coches[n].get('texturas', 0), None, True; d.texturas, d.cual, d.lejos = [], 0, bool(g.coches[n].get('lejos'))

        def cierra(*_):
            d.abierto = False; d.deleteLater()
        d.finished.connect(cierra)

        def marca():
            for grupo, puesto in ((d.vistas, d.vista), (d.cortes, d.corte), (d.lejanos, d.lejos)):
                for clave, b in grupo.items():
                    b.setStyleSheet(f"color: {ROJO if clave == puesto else TINTA};")
            for b in (*d.cortes.values(), *d.lejanos.values(), d.este, d.todos):
                b.setEnabled(not self.ocupado)
            d.vistas['texturas'].setEnabled(bool(d.texturas)); en_texturas = d.vista == 'texturas'
            for b in (d.antes, d.despues):
                b.setVisible(en_texturas); b.setEnabled(len(d.texturas) > 1)

        def mira(vista):
            d.vista = vista; marca()
            if vista != 'texturas':
                pie.setText(''); return foto.pon(d.carpeta and d.carpeta / f'{vista}.png')
            nombre, a, b = d.texturas[d.cual]; mb = lambda x: f'{x[0]}×{x[1]}, {x[2] / (1 << 20):.1f} MB'
            pie.setText(t('antes_despues', n=nombre, i=d.cual + 1, t=len(d.texturas), a=mb(a), b=mb(b)))
            foto.pon(*(d.carpeta / f'texture-{d.cual}-{x}.png' for x in 'ab'))

        def pasa(k):
            d.cual = (d.cual + k) % len(d.texturas); mira('texturas')

        def orden(corte):
            try:
                return g.vista(n, corte)
            except nucleo.Fallo as e:       # se dice aqui, no detras de este dialogo
                return e
            except (OSError, ValueError) as e:      # disco lleno, un archivo en uso...
                nucleo.anota('vista', repr(e)); return nucleo.Fallo('e_raro', d=str(e))

        def llega(r):
            if not d.abierto:
                return
            if isinstance(r, nucleo.Fallo):
                d.carpeta, d.texturas = None, []; texto.setText(str(r))
            else:
                d.carpeta, (antes, despues), d.texturas = r; mb = lambda x: f'{x / (1 << 20):.0f}'
                texto.setText(t('sin_texturas') if not antes else t('texturas_pesan', a=mb(antes), b=mb(despues), p=round(100 - 100 * despues / antes)) if d.corte else t('texturas_ahora', a=mb(antes)))
            # en el coche casi no se nota: al aligerar se ensenan las texturas
            d.cual = 0; mira('texturas' if d.texturas else nucleo.VISTAS[0] if d.vista == 'texturas' else d.vista)

        def corta(corte):
            d.corte = corte; texto.setText(t('dibujando')); self.trabaja(lambda: orden(corte), llega, 'vista'); marca()

        def aleja(si):
            d.lejos = si; texto.setText(t('lejos_sub')); marca()

        def usa(nombres):
            for k in nombres:
                g.cambia(k, texturas=d.corte, lejos=d.lejos)
            d.accept(); self.dice(); self.lista()
        d.vistas = {v: boton(t('v_' + v), lambda v=v: mira(v)) for v in (*nucleo.VISTAS, 'texturas')}; d.antes, d.despues = boton('‹', lambda: pasa(-1)), boton('›', lambda: pasa(1)); pie = etiqueta('', 'mini'); pie.setMinimumHeight(16)
        d.cortes = {c: boton(f'−{c} %' if c else t('sin_tocar'), lambda c=c: corta(c)) for c in nucleo.CORTES}
        d.lejanos = {x: boton(t('lejos_ligero' if x else 'sin_tocar'), lambda x=x: aleja(x)) for x in (False, True)}
        d.este, d.todos = boton(t('usar_este'), lambda: usa([n]), 'fuerte'), boton(t('usar_todos'), lambda: usa(list(g.coches)))
        d.caja.addWidget(foto); d.caja.addSpacing(6); d.caja.addLayout(fila(None, d.antes, pie, d.despues, None, hueco=14)); d.caja.addSpacing(4); d.caja.addLayout(fila(None, *d.vistas.values(), None, hueco=30)); d.caja.addSpacing(14); d.caja.addWidget(linea()); d.caja.addSpacing(14)
        d.caja.addLayout(fila(etiqueta(t('optimizar'), tam=15, peso=500), *d.cortes.values(), None, etiqueta(t('lejos'), tam=15, peso=500), *d.lejanos.values(), hueco=22)); d.caja.addSpacing(6); d.caja.addWidget(texto); d.caja.addSpacing(12)
        d.caja.addLayout(fila(None, boton(t('cancelar'), d.reject), d.todos, d.este, hueco=26)); d.caja.setSizeConstraint(QVBoxLayout.SizeConstraint.SetFixedSize); d.open(); corta(d.corte)

    def elige_coches(self, despues=None):
        """Hay mas coches de los que admite el juego: se marca cuales entran."""
        g, caben = self.garaje, nucleo.MAX_COCHES
        d = Dialogo(self, t('elige_coches', n=caben)); d.setFixedSize(480, 600)
        cuenta, caja, dentro = etiqueta('', 'gris'), QListWidget(), set(g.elegidos()[:caben])
        caja.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        caja.setStyleSheet(f'QListWidget::indicator {{ width: 13px; height: 13px; border: 1px solid {GRIS}; border-radius: 3px; background: {HOJA}; }}'
                           f'QListWidget::indicator:checked {{ background: {ROJO}; border-color: {ROJO}; }}')
        for n, c in sorted(g.coches.items(), key=lambda x: (x[1]['nombre'].lower(), x[0])):
            i = QListWidgetItem(c['nombre']); i.setData(Qt.ItemDataRole.UserRole, n); i.setToolTip(n + nucleo.SUFIJO)
            i.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsUserCheckable)
            i.setCheckState(Qt.CheckState.Checked if n in dentro else Qt.CheckState.Unchecked); caja.addItem(i)
        marcados = lambda: {i.data(Qt.ItemDataRole.UserRole) for i in map(caja.item, range(caja.count())) if i.checkState() == Qt.CheckState.Checked}

        def usa():
            g.elige(marcados()); d.accept(); self.dice(); self.lista()
            if despues:
                despues()
        vale = boton(t('convertir' if despues else 'entendido'), usa, 'fuerte')

        def mira(*_):
            n = len(marcados()); cuenta.setText(t('elegidos', n=n, t=caben)); vale.setEnabled(0 < n <= caben)
        caja.itemChanged.connect(mira); mira()
        d.caja.addWidget(cuenta); d.caja.addSpacing(6); d.caja.addWidget(caja); d.caja.addSpacing(16)
        d.caja.addLayout(fila(None, boton(t('cancelar'), d.reject), vale, hueco=26)); caja.setFocus(); d.open()

    # ---- ajustes

    def ve_ajustes(self):
        if self.cuerpo.currentWidget() is self.ajustes:
            self.cuerpo.setCurrentIndex(1 if self.garaje.coches else 0)
        else:
            self.monta_ajustes(); self.cuerpo.setCurrentWidget(self.ajustes)
        self.dice(); self.pie()

    def monta_ajustes(self):
        while self.caja_ajustes.count():
            self.caja_ajustes.takeAt(0).widget().deleteLater()
        g = self.garaje; juego = g.juego if g.juego and nucleo.es_juego(g.juego) else nucleo.carpeta_juego()
        servidor = g.servidor if nucleo.es_servidor(g.servidor) else None

        def parte(titulo, sub, texto, orden, ruta=None):
            izq = columna(etiqueta(titulo, tam=17, peso=500), etiqueta(sub, 'gris', ajusta=True), hueco=3)
            if ruta is not None:
                r = etiqueta(str(ruta) if ruta else t('sin_elegir'), ajusta=True); r.setStyleSheet(f'font-size: 13px; color: {TINTA if ruta else ROJO};'); izq.addSpacing(4); izq.addWidget(r)
            b = boton(texto, orden, 'suave'); b.setEnabled(not self.ocupado)
            f = QHBoxLayout(); f.setContentsMargins(0, 20, 14, 20); f.setSpacing(40); f.addLayout(izq, 1); f.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
            w = QWidget(); w.setLayout(columna(f, linea())); return w
        dentro = QWidget(); dentro.setLayout(columna(
            fila(etiqueta(t('ajustes'), tam=28, peso=300), margen=(0, 8, 0, 0)),
            parte(t('s_juego'), t('s_juego_sub'), t('cambiar'), self.cambia_juego, juego or ''),
            parte(t('s_servidor'), t('s_servidor_sub'), t('cambiar'), self.cambia_servidor, servidor or ''),
            parte(t('s_ver'), t('s_ver_sub'), t('s_preparar'), lambda: self.trabaja(g.arregla_pc, lambda r: self.dice('arreglado'))),
            parte(t('s_quitar'), t('s_quitar_sub'), t('quitar'), lambda: self.trabaja(g.quita_del_servidor, lambda r: self.dice('quitados'))),
            parte(t('s_version'), t('s_version_sub'), t('desactivar' if g.avisar else 'activar'), self.cambia_avisar),
            parte(t('s_informe'), t('s_informe_sub'), t('copiar'), self.copia_informe),
            20, etiqueta(f"MooConvert {nucleo.VERSION}. {t('creditos')}", 'mini', ajusta=True), None))
        self.caja_ajustes.addWidget(self.rollo(dentro))

    def cambia_juego(self):
        if d := QFileDialog.getExistingDirectory(self, t('s_juego')):
            if nucleo.es_juego(d):
                self.garaje.juego = d; self.garaje.guarda(); self.monta_ajustes(); self.dice('guardada')
            else:
                self.dice('e_juego_mal')

    def cambia_servidor(self):
        if d := QFileDialog.getExistingDirectory(self, t('s_servidor'), str(self.garaje.servidor)):
            if nucleo.es_servidor(d):
                self.garaje.servidor, self.garaje.puesto = Path(d), False; self.garaje.guarda(); self.monta_ajustes(); self.dice('guardada')
            else:
                self.dice('e_servidor_mal')

    # ---- soltar encima y cerrar

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and not self.ocupado:
            e.acceptProposedAction(); self.coche.color = ROJO; self.coche.update(); self.hilo.pon(1)

    def dragLeaveEvent(self, _):
        self.coche.color = TINTA; self.coche.update(); self.hilo.pon(0)

    def dropEvent(self, e):
        self.dragLeaveEvent(None)
        if rutas := [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]:
            if self.cuerpo.currentWidget() is self.ajustes:
                self.ve_ajustes()
            self.mete(rutas)

    def closeEvent(self, e):
        if self.ocupado:
            d = Dialogo(self, t('trabajando')); d.caja.addLayout(fila(None, boton(t('cerrar'), d.accept), boton(t('cancelar'), d.reject, 'fuerte'), hueco=26))
            if not d.exec():
                return e.ignore()
            e.accept(); nucleo.corta(); os._exit(0)     # corta tambien el trabajo a medias


def barra_clara(w):
    """La barra de Windows, del color de la ventana (Windows 11)."""
    try:
        color = lambda h: ctypes.byref(ctypes.c_int(int(h[5:7] + h[3:5] + h[1:3], 16)))
        for que, c in ((35, PAPEL), (36, TINTA), (34, LINEA)):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(w.winId())), que, color(c), 4)
    except (OSError, AttributeError):
        pass


def prepara():
    app = QApplication.instance() or QApplication(sys.argv[:1])
    QFontDatabase.addApplicationFont(str(nucleo.AQUI / 'fuente' / 'Outfit.ttf')); app.setFont(QFont('Outfit', 10)); app.setStyle('Fusion'); app.setStyleSheet(ESTILO)
    app.setWindowIcon(QIcon(str(nucleo.AQUI / 'icono.ico')))
    return app


def unica():
    """Dos ventanas con los mismos archivos se pisarian. Devuelve el cerrojo, que hay que guardar, o None si ya hay otra."""
    c = QLockFile(str(mis_archivos() / '.abierto')); c.setStaleLockTime(0)     # si se cerro de golpe, Qt ve que ya no esta
    return c if c.tryLock(100) or c.error() != QLockFile.LockError.LockFailedError else None


if __name__ == '__main__':
    app = prepara(); cerrojo = unica()
    if not cerrojo:
        textos.pon_idioma('')
        d = Dialogo(None, t('ya_abierto')); d.caja.addLayout(fila(None, boton(t('entendido'), d.accept, 'fuerte'))); d.exec()
        sys.exit()
    v = Ventana(sys.argv[1:]); barra_clara(v); v.show(); v.mira_version()
    sys.exit(app.exec())
