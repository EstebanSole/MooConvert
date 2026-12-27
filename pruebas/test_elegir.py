"""Pruebas de cuando hay mas coches de los que admite el juego. Uso: python -m unittest discover pruebas"""
import sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import nucleo


class Convertir(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        raiz = Path(tmp.name); self.hechos, self.rotos = [], set()
        self.garaje = nucleo.Garaje(raiz / 'datos', raiz / 'salida', raiz / 'server', aviso=lambda _: None)
        for cosa in (mock.patch.object(nucleo, 'carpeta_juego', return_value=raiz), mock.patch.object(nucleo, 'ejecuta', return_value=''),
                     mock.patch.object(self.garaje, '_motor', self.motor)):
            cosa.start(); self.addCleanup(cosa.stop)

    def coches(self, n):
        for i in range(n):
            nombre = f'c{i:02}'; (self.garaje.imports / nombre).mkdir(); self.garaje._nuevo(nombre, {})

    def motor(self, mods, n, accion):
        """Hace de conversor: deja los archivos que dejaria el de verdad."""
        if accion == 'prepare':
            self.hechos.append(n)
            if n in self.rotos:
                raise nucleo.Fallo('e_roto')
            return
        coche = mods / 'stream' / 'vehicles' / (n + nucleo.SUFIJO); (coche / 'addon').mkdir(parents=True)
        (coche / 'addon' / f'{n}.zft').write_bytes(b'x'); (coche / 'rvr-package.ini').write_text('template = banshee\n')
        comun = mods / 'stream' / 'rvr_generated'; comun.mkdir(exist_ok=True); (comun / nucleo.LISTA).write_bytes(b'x')

    def estados(self):
        return {n: c['estado'] for n, c in self.garaje.coches.items()}

    def test_solo_convierte_los_que_caben(self):
        self.coches(30)
        r = self.garaje.convierte()
        self.assertEqual(sorted(self.hechos), r['coches'])
        self.assertEqual(len(r['coches']), nucleo.MAX_COCHES)
        self.assertEqual(self.estados()['c29'], 'fuera')

    def test_entran_los_elegidos(self):
        self.coches(30); elegidos = [f'c{i:02}' for i in range(20, 30)]
        self.garaje.elige(elegidos)
        self.assertEqual(self.garaje.convierte()['coches'], elegidos)
        self.assertEqual(sorted(self.hechos), elegidos)
        self.assertEqual(self.estados()['c00'], 'fuera')

    def test_el_sitio_de_uno_que_falla_es_para_el_siguiente(self):
        self.coches(25); self.rotos = {'c00', 'c05'}
        r = self.garaje.convierte()
        self.assertEqual(len(r['coches']), nucleo.MAX_COCHES)
        self.assertEqual((self.estados()['c00'], self.estados()['c24']), ('error', 'listo'))

    def test_si_caben_todos_da_igual_lo_elegido(self):
        self.coches(24); self.garaje.elige(['c00']); self.garaje.quita(['c23'])
        self.assertEqual(len(self.garaje.convierte()['coches']), 23)

    def test_cambiar_los_elegidos_obliga_a_convertir(self):
        self.coches(24); self.garaje.elige([f'c{i:02}' for i in range(23)]); self.garaje.convierte()
        self.garaje.elige([f'c{i:02}' for i in range(23)]); self.assertTrue(self.garaje.montado)
        self.garaje.elige([f'c{i:02}' for i in range(1, 24)]); self.assertFalse(self.garaje.montado)


if __name__ == '__main__':
    unittest.main()
