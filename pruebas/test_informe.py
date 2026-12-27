"""Pruebas del registro y del informe de errores. Uso: python -m unittest discover pruebas"""
import sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import nucleo


def falla(*nombres, texto='primera linea\ncausa\nultima'):
    """Un programa que falla, llamado como el conversor."""
    try:
        nucleo.ejecuta(sys.executable, '-c', f"import sys; sys.stderr.write({texto!r}); sys.exit(3)", *nombres)
    except nucleo.Fallo as e:
        return e


class Informe(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name); self.garaje = nucleo.Garaje(self.raiz / 'datos', self.raiz / 'salida', self.raiz / 'server')
        self.addCleanup(setattr, nucleo, '_registro', None)
        for n in ('uno', 'dos'):
            (self.garaje.imports / n).mkdir(); (self.garaje.imports / n / f'{n}.yft').write_bytes(b'abc'); self.garaje._nuevo(n, {})

    def test_guarda_el_fallo_entero(self):
        e = falla('uno_gta5', 'prepare')
        self.assertEqual(e.datos, {'d': 'ultima'})
        self.garaje.coches['uno'].update(estado='error', error=e.par)
        falla('dos_gta5', 'prepare', texto='otra cosa')
        informe = self.garaje.informe('uno')
        for dato in ('primera linea\ncausa\nultima', 'Exit code: 3', 'e_motor', 'uno.yft (3 bytes)', nucleo.VERSION):
            self.assertIn(dato, informe)
        self.assertNotIn('otra cosa', informe)
        self.assertIn('otra cosa', self.garaje.informe())

    def test_no_lleva_la_carpeta_personal(self):
        with mock.patch.object(Path, 'home', return_value=Path('C:/Users/alguien')):
            nucleo.anota('x', r'C:\Users\alguien\a c:/users/ALGUIEN/b ' + repr(r'C:\Users\alguien\c'))
            self.assertNotIn('alguien', self.garaje.informe().lower())

    def test_que_no_haya_coches_no_se_apunta(self):
        falla(texto='No GTA V vehicle YFT was found in this archive.')
        self.assertFalse(self.garaje.registro.exists())

    def test_de_un_fallo_largo_se_queda_el_final(self):
        nucleo.anota('rageconv.exe uno_gta5', 'x' * 9000 + 'la causa')
        informe = self.garaje.informe('uno')
        self.assertIn('uno_gta5\n…', informe); self.assertIn('la causa', informe)
        self.assertLess(len(informe), 7000)

    def test_no_crece_sin_fin(self):
        with mock.patch.object(nucleo, 'MAX_REGISTRO', 1000):
            for i in range(50):
                nucleo.anota(f'fallo{i}', 'x' * 50)
        texto = self.garaje.registro.read_text('utf-8')
        self.assertLess(len(texto), 1200)
        self.assertIn('fallo49', texto)

    def test_sin_fallos(self):
        self.assertIn(nucleo.VERSION, self.garaje.informe())


if __name__ == '__main__':
    unittest.main()
