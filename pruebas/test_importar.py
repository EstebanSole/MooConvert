"""Pruebas de lo que cuenta MooConvert al meter coches. Uso: python -m unittest discover pruebas"""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import nucleo
from textos import t


class Meter(unittest.TestCase):
    def test_dice_cuales_no_han_entrado(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp); pack = raiz / 'pack.zip'; pack.write_bytes(b'')
            garaje = nucleo.Garaje(raiz / 'datos', raiz / 'salida', raiz / 'server')

            def importa(*_):
                (garaje.imports / 'uno').mkdir()
                return json.dumps({'nuevos': ['uno'], 'ya_estaban': [], 'cifrados': ['dos'], 'vacios': ['tres'],
                                   'repetidos': ['cuatro'], 'dudosos': ['cinco'], 'nombres': ['mi coche'], 'textos': ["AddTextEntry('uno', 'Audi R8')"]})
            with mock.patch.object(nucleo, 'ejecuta', importa):
                nuevos, _, errores = garaje.mete([pack])
            self.assertEqual(nuevos, ['uno'])
            self.assertEqual(garaje.coches['uno']['nombre'], 'Audi R8')
            self.assertEqual(errores, [('dos', ['e_cifrado', {}]), ('tres', ['e_roto', {}]),
                                       ('cuatro', ['e_repetido', {}]), ('mi coche', ['e_nombre', {}]), ('cinco', ['e_dudoso', {}])])
            self.assertTrue(all(t(e[0], **e[1]) for _, e in errores))

    def test_una_carpeta_con_dudas_se_prueba_por_partes(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp); garaje = nucleo.Garaje(raiz / 'datos', raiz / 'salida', raiz / 'server')
            for n in ('uno', 'dos'):
                (raiz / 'pack' / n).mkdir(parents=True)

            def importa(*orden):
                r = dict.fromkeys(('nuevos', 'ya_estaban', 'cifrados', 'vacios', 'repetidos', 'dudosos', 'nombres', 'textos'), [])
                if orden[-1].name == 'pack':
                    return json.dumps(r | {'dudosos': ['uno', 'dos'], 'nombres': ['mi coche']})
                if orden[-1].name == 'dos':
                    return json.dumps(r | {'dudosos': ['dos'], 'nombres': ['mi coche']})
                (garaje.imports / 'uno').mkdir()
                return json.dumps(r | {'nuevos': ['uno']})
            with mock.patch.object(nucleo, 'ejecuta', importa):
                nuevos, _, errores = garaje.mete([raiz / 'pack'])
            self.assertEqual(nuevos, ['uno'])
            self.assertEqual(errores, [('mi coche', ['e_nombre', {}]), ('dos', ['e_dudoso', {}])])


if __name__ == '__main__':
    unittest.main()
