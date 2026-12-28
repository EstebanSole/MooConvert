"""Pruebas de lo que MooConvert hace en el servidor. Uso: python -m unittest discover pruebas"""
import sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import nucleo, textos


class Servidor(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        raiz = Path(tmp.name)
        self.servidor = raiz / 'server'
        (self.servidor / 'resources').mkdir(parents=True)
        self.cfg = self.servidor / 'server.cfg'
        self.cfg.write_bytes(b'')
        self.garaje = nucleo.Garaje(raiz / 'datos', raiz / 'salida', self.servidor)
        hecho = raiz / 'salida' / nucleo.RECURSO
        (hecho / 'stream' / 'addon').mkdir(parents=True)
        (hecho / 'stream' / 'addon' / 'a.zft').write_bytes(b'x')
        (hecho / nucleo.MARCA).write_text('x')
        (hecho / 'coches.lua').write_text('return {\n}\n')
        self.destino = self.servidor / 'resources' / nucleo.RECURSO
        cerrado = mock.patch.object(nucleo, 'en_marcha', return_value=False)
        cerrado.start(); self.addCleanup(cerrado.stop)

    def recurso(self, ruta, lista=True):
        d = self.servidor / 'resources' / ruta
        (d / 'stream').mkdir(parents=True)
        (d / 'fxmanifest.lua').write_text('')
        if lista:
            (d / 'stream' / nucleo.LISTA).write_bytes(b'x')

    def test_cfg_que_no_es_utf8_no_toca_nada(self):
        antes = 'sv_hostname "España"\r\n'.encode('cp1252')
        self.cfg.write_bytes(antes)
        for orden in (self.garaje.pon_en_servidor, self.garaje.quita_del_servidor):
            with self.assertRaises(nucleo.Fallo) as e:
                orden()
            self.assertEqual(e.exception.clave, 'e_cfg')
        self.assertFalse(self.destino.exists())
        self.assertEqual(self.cfg.read_bytes(), antes)

    def test_poner_y_quitar_deja_el_cfg_igual(self):
        antes = 'sv_hostname "España"\r\nensure chat\r\n'.encode()
        self.cfg.write_bytes(antes)
        self.garaje.pon_en_servidor()
        self.assertEqual(self.cfg.read_bytes(), antes + b'ensure mooconvert\r\n')
        self.garaje.quita_del_servidor()
        self.assertEqual(self.cfg.read_bytes(), antes)
        self.assertFalse(self.destino.exists())

    def test_reconoce_su_linea(self):
        for linea in ('ensure mooconvert # coches', 'ensure "mooconvert"', "start 'mooconvert'", '  ENSURE mooconvert'):
            with self.subTest(linea):
                antes = f'{linea}\nensure chat\n'.encode()
                self.cfg.write_bytes(antes)
                self.garaje.pon_en_servidor()
                self.assertEqual(self.cfg.read_bytes(), antes)
                self.garaje.quita_del_servidor()
                self.assertEqual(self.cfg.read_bytes(), b'ensure chat\n')

    def test_no_confunde_otras_lineas(self):
        antes = b'# ensure mooconvert\nensure mooconvert-extra\n'
        self.cfg.write_bytes(antes)
        self.garaje.quita_del_servidor()
        self.assertEqual(self.cfg.read_bytes(), antes)
        self.garaje.pon_en_servidor()
        self.assertEqual(self.cfg.read_bytes(), antes + b'ensure mooconvert\n')

    def test_otra_lista_tambien_en_categorias(self):
        self.recurso('suelto'); self.recurso('[coches]/[suv]/metido'); self.recurso('sin.lista', lista=False); self.recurso('apagado')
        self.cfg.write_bytes(b'ensure suelto\nstart "metido" # nota\nensure sin.lista\nensure no_existe\n# ensure apagado\n')
        self.assertEqual(self.garaje._otros_con_lista(), ['metido', 'suelto'])
        with self.assertRaises(nucleo.Fallo) as e:
            self.garaje.pon_en_servidor()
        self.assertEqual(e.exception.clave, 'e_otra_lista')
        self.assertFalse(self.destino.exists())

    def test_limites(self):
        for antes, despues in ((b'', b'set vimp_stream_max_file_mb 100\n'),
                               (b'set vimp_stream_max_file_mb 64      # default\r\n', b'set vimp_stream_max_file_mb 100\r\n'),
                               (b'set vimp_stream_max_file_mb 200 # mucho\n', b'set vimp_stream_max_file_mb 100\n'),
                               (b'set vimp_stream_max_file_mb "200"\n', b'set vimp_stream_max_file_mb "200"\n')):
            with self.subTest(antes):
                self.cfg.write_bytes(antes)
                self.garaje._cfg(False, {'vimp_stream_max_file_mb': 100})
                self.assertEqual(self.cfg.read_bytes(), despues)

    def test_guarda_todas_las_copias(self):
        self.cfg.write_bytes(b'original\n')
        self.garaje.pon_en_servidor(); self.garaje.quita_del_servidor()
        copias = [f.read_bytes() for f in sorted(self.garaje.datos.glob('server.cfg.*.antes'))]
        self.assertEqual(copias, [b'original\n', b'original\nensure mooconvert\n'])

    def test_el_limite_cuenta_los_demas_recursos(self):
        def pesa(ruta, mb):
            with open(ruta, 'wb') as f:
                f.truncate(mb << 20)
        self.cfg.write_text('ensure mapa\n')
        for nombre in ('[mapas]/mapa', 'apagado'):
            self.recurso(nombre, lista=False); pesa(self.servidor / 'resources' / nombre / 'stream' / 'm.zdr', 60)
        with mock.patch.dict(nucleo.SERIE, {'vimp_stream_max_total_mb': 210}):
            self.garaje.pon_en_servidor()
        self.assertIn('set vimp_stream_max_total_mb 260\n', self.cfg.read_text())

    def con_limites(self, **limites):
        """Los mismos limites, mas pequenos, para no crear archivos de gigas."""
        for nombre, mb in limites.items():
            cosa = mock.patch.object(nucleo, nombre, mb << 20); cosa.start(); self.addCleanup(cosa.stop)

    def mapa(self, mb):
        self.cfg.write_text('ensure mapa\n'); self.recurso('mapa', lista=False)
        with open(self.servidor / 'resources' / 'mapa' / 'stream' / 'm.zdr', 'wb') as f:
            f.truncate(mb << 20)

    def test_si_el_servidor_se_pasa_no_toca_nada(self):
        self.con_limites(MAX_TOTAL=50); self.mapa(60)
        with self.assertRaises(nucleo.Fallo) as e:
            self.garaje.pon_en_servidor()
        self.assertEqual(e.exception.clave, 'e_total')
        self.assertFalse(self.destino.exists())
        self.assertEqual(self.cfg.read_text(), 'ensure mapa\n')

    def test_el_limite_no_pasa_del_maximo(self):
        self.con_limites(MAX_TOTAL=100); self.mapa(60)
        with mock.patch.dict(nucleo.SERIE, {'vimp_stream_max_total_mb': 10}):
            self.garaje.pon_en_servidor()
        self.assertIn('set vimp_stream_max_total_mb 100\n', self.cfg.read_text())

    def test_un_archivo_demasiado_grande_no_se_pone(self):
        self.con_limites(MAX_ARCHIVO=0)
        with self.assertRaises(nucleo.Fallo) as e:
            self.garaje.pon_en_servidor()
        self.assertEqual((e.exception.clave, e.exception.datos), ('a_archivo', {'d': 'a.zft'}))
        self.assertFalse(self.destino.exists())


class Textos(unittest.TestCase):
    def test_todos_los_idiomas(self):
        for clave, fila in textos.T.items():
            self.assertEqual(len(fila), len(textos.IDIOMAS), clave)


if __name__ == '__main__':
    unittest.main()
