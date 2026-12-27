"""Pruebas de lo que cuenta MooConvert al meter coches. Uso: python -m unittest discover pruebas"""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import nucleo


class Meter(unittest.TestCase):
    def test_dice_cuales_no_han_entrado(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp); pack = raiz / 'pack.zip'; pack.write_bytes(b'')
            garaje = nucleo.Garaje(raiz / 'datos', raiz / 'salida', raiz / 'server')

            def importa(*_):
                (garaje.imports / 'uno').mkdir()
                return json.dumps({'nuevos': ['uno'], 'ya_estaban': [], 'cifrados': ['dos'], 'vacios': ['tres']})
            with mock.patch.object(nucleo, 'ejecuta', importa):
                nuevos, _, errores = garaje.mete([pack])
            self.assertEqual(nuevos, ['uno'])
            self.assertEqual(errores, [('dos', ['e_cifrado', {}]), ('tres', ['e_roto', {}])])


if __name__ == '__main__':
    unittest.main()
