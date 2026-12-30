"""Pruebas de ver el coche, aligerar sus texturas y avisar de versiones nuevas. Uso: python -m unittest discover pruebas"""
import io, json, os, sys, tempfile, unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from unittest import mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import nucleo, textos


class ConGaraje(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        raiz = Path(tmp.name); self.raiz, self.ordenes, self.lejos = raiz, [], []
        self.garaje = self.abre()
        for n in ('uno', 'dos'):
            (self.garaje.imports / n).mkdir(); self.garaje._nuevo(n, {})
        self.dice = 'preview\ntextures 1000 500\n'
        p = mock.patch.object(nucleo, 'ejecuta', self.motor); p.start(); self.addCleanup(p.stop)

    def abre(self):
        return nucleo.Garaje(self.raiz / 'datos', self.raiz / 'salida', self.raiz / 'server', aviso=lambda _: None)

    def motor(self, *orden, entorno=None, **_):
        """Hace de motor: apunta lo que se le pide y deja las imagenes."""
        self.ordenes.append((orden[1], entorno['RAGECONV_TEXTURE_CUT']))
        self.lejos.append(entorno.get('RAGECONV_LIGHT_FAR'))
        if orden[1] == 'gallery':
            (orden[2] / 'preview').mkdir()
            for v in nucleo.VISTAS:
                (orden[2] / 'preview' / f'{v}.png').write_bytes(b'x')
            (orden[2] / 'preview.png').write_bytes(b'x'); texturas = [['faro', [8, 8, 256], [4, 4, 16]]] if entorno['RAGECONV_TEXTURE_CUT'] != '0' else []
            for x in 'ab' if texturas else '':
                (orden[2] / 'preview' / f'texture-0-{x}.png').write_bytes(b'x')
            (orden[2] / 'preview' / 'textures.json').write_text(json.dumps(texturas))
        return self.dice


class Vista(ConGaraje):
    def test_se_dibuja_una_vez_por_nivel(self):
        for corte in (0, 50, 0, 50):
            d, pesos, texturas = self.garaje.vista('uno', corte)
            self.assertEqual((sorted(f.stem for f in d.glob('[!t]*.png')), pesos), (sorted(nucleo.VISTAS), [1000, 500]))
            self.assertEqual((len(texturas), len(list(d.glob('texture-*.png')))), (1, 2) if corte else (0, 0))
        self.assertEqual(self.ordenes, [('gallery', '0'), ('gallery', '50')])
        self.assertEqual(list((self.garaje.imports / 'uno').iterdir()), [])     # no deja nada con el coche

    def test_si_falla_no_se_guarda_a_medias(self):
        self.dice = 'otra cosa'
        with self.assertRaises(nucleo.Fallo) as e:
            self.garaje.vista('uno')
        self.assertEqual(e.exception.clave, 'e_vista')
        (self.garaje.imports / 'uno' / 'preview' / 'side.png').unlink(); import shutil; shutil.rmtree(self.garaje.imports / 'uno' / 'preview')
        self.dice = 'textures 10 10'
        self.assertEqual(self.garaje.vista('uno')[1], [10, 10])

    def test_al_quitar_el_coche_se_van_sus_vistas(self):
        d, *_ = self.garaje.vista('uno'); self.garaje.quita(['uno'])
        self.assertFalse(d.exists())


class Texturas(ConGaraje):
    def test_el_nivel_llega_al_conversor_en_los_dos_pasos(self):
        self.garaje.cambia('uno', texturas=75)
        for accion in ('prepare', 'install'):
            self.garaje._motor(self.raiz, 'uno', accion)
        self.garaje._motor(self.raiz, 'dos', 'prepare')
        self.assertEqual([c for _, c in self.ordenes], ['75', '75', '0'])

    def test_cambiarlo_obliga_a_convertir_y_se_guarda(self):
        for c in self.garaje.coches.values():
            c['estado'] = 'listo'
        self.garaje.montado = True
        self.garaje.cambia('uno', texturas=0)
        self.assertEqual((self.garaje.coches['uno']['estado'], self.garaje.montado), ('listo', True))
        self.garaje.cambia('uno', texturas=25)
        self.assertEqual((self.garaje.coches['uno']['estado'], self.garaje.coches['dos']['estado'], self.garaje.montado), ('pendiente', 'listo', False))
        self.assertEqual(self.abre().coches['uno']['texturas'], 25)

    def test_vale_con_los_coches_de_antes(self):
        c = self.garaje.coches['uno']; del c['texturas']; c['estado'] = 'listo'
        self.garaje._motor(self.raiz, 'uno', 'prepare'); self.assertEqual(self.ordenes, [('workshop', '0')])
        self.assertIn('texturas: -0 %', self.garaje.informe('uno'))
        self.garaje.cambia('uno', texturas=0); self.assertEqual(c['estado'], 'listo')
        self.garaje.cambia('uno', texturas=50); self.assertEqual(c['estado'], 'pendiente')


class DeLejos(ConGaraje):
    def test_llega_al_conversor_solo_en_el_coche_elegido(self):
        self.garaje.cambia('uno', lejos=True)
        for n in ('uno', 'dos'):
            for accion in ('prepare', 'install'):
                self.garaje._motor(self.raiz, n, accion)
        self.assertEqual(self.lejos, ['1', '1', '0', '0'])

    def test_cambiarlo_obliga_a_convertir_y_se_guarda(self):
        for c in self.garaje.coches.values():
            c['estado'] = 'listo'
        self.garaje.montado = True
        self.garaje.cambia('uno', lejos=False); self.assertEqual((self.garaje.coches['uno']['estado'], self.garaje.montado), ('listo', True))
        self.garaje.cambia('uno', lejos=True)
        self.assertEqual((self.garaje.coches['uno']['estado'], self.garaje.coches['dos']['estado'], self.garaje.montado), ('pendiente', 'listo', False))
        self.assertIs(self.abre().coches['uno']['lejos'], True)
        self.assertIn('lejos: ligero', self.garaje.informe('uno')); self.assertIn('lejos: original', self.garaje.informe('dos'))

    def test_vale_con_los_coches_de_antes(self):
        c = self.garaje.coches['uno']; del c['lejos']; c['estado'] = 'listo'
        self.garaje._motor(self.raiz, 'uno', 'prepare'); self.assertEqual(self.lejos, ['0'])
        self.garaje.cambia('uno', texturas=0, lejos=False); self.assertEqual(c['estado'], 'listo')


class Versiones(ConGaraje):
    def mira(self, etiqueta, mia='1.9.0'):
        cuerpo = etiqueta if isinstance(etiqueta, bytes) else json.dumps({'tag_name': etiqueta}).encode()
        with mock.patch.object(nucleo, 'VERSION', mia), mock.patch.object(nucleo.urllib.request, 'urlopen', return_value=io.BytesIO(cuerpo)) as abre:
            r = nucleo.version_nueva()
        self.assertEqual(abre.call_args[0][0].headers, {'User-agent': 'MooConvert'})    # no se dice nada mas
        return r

    def test_solo_avisa_si_es_mas_nueva(self):
        self.assertEqual([self.mira(v) for v in ('v1.10.0', '2.0.0', 'v1.9.0', 'v1.8.9')], ['1.10.0', '2.0.0', None, None])

    def test_una_respuesta_rara_no_es_un_error(self):
        self.assertEqual([self.mira(v) for v in ('nueva', '', None, b'<html>', b'[]')], [None] * 5)

    def test_sin_internet_no_pasa_nada(self):
        with mock.patch.object(nucleo.urllib.request, 'urlopen', side_effect=OSError):
            self.assertIsNone(nucleo.version_nueva())

    def test_apagarlo_se_recuerda(self):
        self.assertTrue(self.garaje.avisar); self.garaje.avisar = False; self.garaje.guarda()
        self.assertFalse(self.abre().avisar)


class LaVentana(ConGaraje):
    def setUp(self):
        super().setUp()
        carga = SourceFileLoader('mooconvert_ventana', str(RAIZ / 'mooconvert.pyw')); self.m = module_from_spec(spec_from_loader('mooconvert_ventana', carga)); carga.exec_module(self.m)
        self.app = self.m.prepara(); self.garaje.idioma = 'es'; self.v = self.m.Ventana([], self.garaje); self.addCleanup(self.v.deleteLater)
        # el trabajo, al momento y sin hilos
        self.v.trabaja = lambda orden, al_acabar, *_: al_acabar(orden())

    def dialogo(self):
        self.v.ve_coche('uno')
        return [d for d in self.v.findChildren(self.m.Dialogo) if d.abierto][-1]

    def test_elegir_nivel_para_uno_o_para_todos(self):
        d = self.dialogo(); d.cortes[50].click(); d.este.click()
        self.assertEqual([self.garaje.coches[n]['texturas'] for n in ('uno', 'dos')], [50, 0])
        self.assertIn('50 %', self.v.filas['uno'].ver.text())
        d = self.dialogo(); self.assertEqual(d.corte, 50); d.cortes[75].click(); d.todos.click()
        self.assertEqual([c['texturas'] for c in self.garaje.coches.values()], [75, 75])

    def test_de_lejos_para_uno_o_para_todos(self):
        d = self.dialogo(); self.assertFalse(d.lejos); d.lejanos[True].click(); d.este.click()
        self.assertEqual([(c['lejos'], c['texturas']) for c in self.garaje.coches.values()], [(True, 0), (False, 0)])
        self.assertIn(textos.t('lejos_fila'), self.v.filas['uno'].ver.text()); self.assertNotIn('(', self.v.filas['dos'].ver.text())
        d = self.dialogo(); self.assertTrue(d.lejos); d.cortes[25].click(); d.todos.click()
        self.assertEqual([(c['lejos'], c['texturas']) for c in self.garaje.coches.values()], [(True, 25)] * 2)
        d = self.dialogo(); d.lejanos[False].click(); d.reject(); self.assertTrue(self.garaje.coches['uno']['lejos'])

    def test_al_aligerar_se_ven_las_texturas(self):
        d = self.dialogo(); self.assertEqual((d.vista, d.vistas['texturas'].isEnabled()), ('quarter', False))
        d.cortes[50].click(); self.assertEqual(d.vista, 'texturas')
        self.assertTrue(any('faro' in e.text() and '8×8' in e.text() and '4×4' in e.text() for e in d.findChildren(self.m.QLabel)))
        d.cortes[0].click(); self.assertEqual(d.vista, 'quarter')

    def test_una_pieza_sin_texturas_lo_dice(self):
        self.dice = 'textures 0 0'; d = self.dialogo()
        self.assertIn(textos.t('sin_texturas'), [e.text() for e in d.findChildren(self.m.QLabel)])

    def test_cancelar_no_cambia_nada(self):
        d = self.dialogo(); d.cortes[75].click(); d.reject()
        self.assertEqual(self.garaje.coches['uno']['texturas'], 0)

    def test_un_fallo_al_dibujar_se_dice_en_el_dialogo(self):
        self.dice = ''; d = self.dialogo()
        self.assertIn(textos.t('e_vista'), [e.text() for e in d.findChildren(self.m.QLabel)])

    def test_el_aviso_sale_solo_si_hay_version_y_esta_encendido(self):
        self.assertTrue(self.v.b_nueva.isHidden())
        self.v.nueva = '9.0.0'; self.v.textos(); self.assertFalse(self.v.b_nueva.isHidden()); self.assertIn('9.0.0', self.v.b_nueva.text())
        with mock.patch.object(self.v, 'mira_version'):
            self.v.cambia_avisar()
        self.assertTrue(self.v.b_nueva.isHidden())


if __name__ == '__main__':
    unittest.main()
