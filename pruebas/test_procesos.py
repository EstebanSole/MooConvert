"""Pruebas de los programas que lanza MooConvert. Uso: python -m unittest discover pruebas"""
import sys, threading, time, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import nucleo


class Procesos(unittest.TestCase):
    def test_salida_y_error(self):
        self.assertEqual(nucleo.ejecuta(sys.executable, '-c', 'print("hola")').strip(), 'hola')
        with self.assertRaises(nucleo.Fallo) as e:
            nucleo.ejecuta(sys.executable, '-c', 'import sys; sys.exit("PROTEGIDO")')
        self.assertEqual(e.exception.clave, 'e_cifrado')

    def test_limite(self):
        with self.assertRaises(nucleo.Fallo) as e:
            nucleo.ejecuta(sys.executable, '-c', 'import time; time.sleep(60)', limite=1)
        self.assertEqual(e.exception.clave, 'e_tarda')
        self.assertFalse(nucleo._vivos)

    def test_cortar_mata_lo_que_hay_y_no_deja_empezar_mas(self):
        self.addCleanup(setattr, nucleo, '_cerrando', False)
        fallos = []

        def trabajo():
            try:
                nucleo.ejecuta(sys.executable, '-c', 'import time; time.sleep(60)')
            except nucleo.Fallo as e:
                fallos.append(e)
        hilos = [threading.Thread(target=trabajo) for _ in range(3)]
        for h in hilos:
            h.start()
        fin = time.monotonic() + 20
        while len(nucleo._vivos) < 3 and time.monotonic() < fin:
            time.sleep(.02)
        procesos = list(nucleo._vivos)
        self.assertEqual(len(procesos), 3)
        nucleo.corta()
        self.assertTrue(all(p.poll() is not None for p in procesos))
        for h in hilos:
            h.join(10)
        self.assertEqual(len(fallos), 3)
        with self.assertRaises(nucleo.Fallo):
            nucleo.ejecuta(sys.executable, '-c', '')


if __name__ == '__main__':
    unittest.main()
