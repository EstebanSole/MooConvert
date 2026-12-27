"""Pruebas de cambiar el nombre de un coche ya convertido. Uso: python -m unittest discover pruebas"""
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

    def test_cambiar_el_nombre_no_obliga_a_convertir(self):
        self.coches(2); self.garaje.convierte(); self.garaje.puesto = True
        self.garaje.cambia('c00', nombre="L'auto")
        self.assertTrue(self.garaje.montado)
        self.assertFalse(self.garaje.puesto)        # hay que volver a ponerlo en el servidor
        lista = (self.garaje.salida / nucleo.RECURSO / 'coches.lua').read_text('utf-8')
        self.assertIn("['c00_gta5'] = 'L\\'auto',", lista)
        self.assertEqual(self.garaje._dentro(), ['c00', 'c01'])

    def test_un_coche_que_no_ha_entrado_no_cambia_nada(self):
        self.coches(2); self.rotos = {'c01'}; self.garaje.convierte(); self.garaje.puesto = True
        self.garaje.cambia('c01', nombre='Otro')
        self.assertTrue(self.garaje.montado and self.garaje.puesto)

    def test_sin_la_carpeta_hay_que_convertir(self):
        self.coches(1); self.garaje.convierte()
        (self.garaje.salida / nucleo.RECURSO / 'coches.lua').unlink()
        self.garaje.cambia('c00', nombre='Otro')
        self.assertFalse(self.garaje.montado)

    def test_las_llantas_si_obligan(self):
        self.coches(1); self.garaje.convierte()
        self.garaje.cambia('c00', nombre='Otro', llantas='propias')
        self.assertFalse(self.garaje.montado)


if __name__ == '__main__':
    unittest.main()
