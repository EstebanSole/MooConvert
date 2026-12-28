"""Pruebas de las piezas de tuning sueltas: van con su coche y no cuentan. Uso: python -m unittest discover pruebas"""
import json, sys, tempfile, unittest, zlib
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import nucleo


def yft(ruedas):
    c = zlib.compressobj(wbits=-15)
    return b'RSC7' + bytes(12) + c.compress(b'chassis\0Wheel_LF\0' if ruedas else b'chassis\0wheel_rim\0') + c.flush()


class Piezas(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.raiz = Path(tmp.name)
        self.garaje = self.abre()

    def abre(self):
        return nucleo.Garaje(self.raiz / 'datos', self.raiz / 'salida', self.raiz / 'server', aviso=lambda _: None)

    def mete(self, *modelos, estaban=()):
        """Hace de importador: cada modelo es (nombre, con ruedas, otros archivos)."""
        def importa(*_, **__):
            for n, ruedas, *otros in modelos:
                d = self.garaje.imports / n; d.mkdir(); (d / f'{n}.yft').write_bytes(yft(ruedas) if ruedas is not None else b'raro')
                for o in otros:
                    (d / f'{n}{o}').write_bytes(b'x')
            return json.dumps({'nuevos': [m[0] for m in modelos], 'ya_estaban': list(estaban), **{k: [] for k in ('cifrados', 'vacios', 'repetidos', 'nombres', 'dudosos', 'textos')}})
        (self.raiz / 'pack').mkdir(exist_ok=True)
        with mock.patch.object(nucleo, 'ejecuta', importa):
            return self.garaje.mete([self.raiz / 'pack'])

    def test_las_piezas_van_con_su_coche_y_no_cuentan(self):
        nuevos, _, errores = self.mete(('gtr', True, '.ytd'), ('gtr_wing', False), ('gtr_bumper', False))
        self.assertEqual((nuevos, errores, list(self.garaje.coches), self.garaje.recogidas), (['gtr'], [], ['gtr'], 2))
        self.assertEqual(self.garaje.piezas('gtr'), ['gtr_bumper', 'gtr_wing'])
        self.assertEqual([d.name for d in self.garaje.imports.iterdir()], ['gtr'])

    def test_otro_coche_con_nombre_parecido_sigue_siendo_un_coche(self):
        self.mete(('gtr', True, '.ytd'), ('gtr_police', True), ('gtr_boat', False, '.ytd'), ('gtr_raro', None))
        self.assertEqual(sorted(self.garaje.coches), ['gtr', 'gtr_boat', 'gtr_police', 'gtr_raro'])

    def test_va_con_el_que_mas_se_parece(self):
        self.mete(('gtr', True), ('gtr_v2', True), ('gtr_v2_wing', False))
        self.assertEqual((self.garaje.piezas('gtr'), self.garaje.piezas('gtr_v2')), ([], ['gtr_v2_wing']))

    def test_con_otro_nombre_solo_si_no_hay_duda(self):
        self.mete(('gtr', True), ('wing', False)); self.assertEqual(self.garaje.piezas('gtr'), ['wing'])
        self.mete(('supra', True), ('evo', True), ('hood', False)); self.assertIn('hood', self.garaje.coches)

    def test_la_pieza_que_llega_despues(self):
        self.mete(('gtr', True)); self.garaje.coches['gtr']['estado'] = 'listo'
        self.assertEqual((self.mete(('gtr_wing', False))[0], self.garaje.recogidas), ([], 1))
        self.assertEqual((list(self.garaje.coches), self.garaje.coches['gtr']['estado']), (['gtr'], 'pendiente'))

    def test_arregla_la_lista_que_ya_habia(self):
        for n, r in (('gtr', True), ('gtr_wing', False)):
            d = self.garaje.imports / n; d.mkdir(); (d / f'{n}.yft').write_bytes(yft(r)); self.garaje._nuevo(n, {})
        self.garaje.cambia('gtr', nombre='Mi GTR', texturas=50)
        g = self.abre(); self.assertEqual((list(g.coches), g.coches['gtr']['nombre'], g.coches['gtr']['texturas'], g.piezas('gtr')), (['gtr'], 'Mi GTR', 50, ['gtr_wing']))
        self.assertEqual(list(self.abre().coches), ['gtr'])


if __name__ == '__main__':
    unittest.main()
