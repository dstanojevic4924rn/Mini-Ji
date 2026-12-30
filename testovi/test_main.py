import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KOREN = Path(__file__).resolve().parent.parent


def pokreni(*argumenti):
    # Pokreće main.py kao korisnik sa komandne linije i vraća završeni proces.
    # PYTHONUTF8 čini ispis pokrenutog programa UTF-8 bez obzira na podešavanja sistema.
    okruzenje = dict(os.environ, PYTHONUTF8="1")
    return subprocess.run([sys.executable, str(KOREN / "main.py"), *map(str, argumenti)],
                          capture_output=True, encoding="utf-8", env=okruzenje)


class TestKomandneLinije(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def napisi(self, kod):
        # Upisuje kod u privremeni .miniji fajl i vraća njegovu putanju.
        putanja = Path(self.folder.name) / "program.miniji"
        putanja.write_text(kod, encoding="utf-8")
        return putanja

    def test_ispravan_program_stampa_izlaz(self):
        putanja = self.napisi('せいすう a = 十;\nひょうじ(a);\nひょうじ("zdravo");\n')
        proces = pokreni(putanja)
        self.assertEqual(proces.returncode, 0, proces.stderr)
        self.assertEqual(proces.stdout, "10\nzdravo\n")
        self.assertEqual(proces.stderr, "")

    def test_program_bez_ispisa_ne_stampa_nista(self):
        # stdout je samo izlaz programa, bez poruke da su sve faze prošle.
        proces = pokreni(self.napisi("せいすう a = 一;"))
        self.assertEqual(proces.returncode, 0, proces.stderr)
        self.assertEqual(proces.stdout, "")

    def test_greska_u_analizi(self):
        primeri = (("leks_nepoznat_znak", "Leksička analiza"),
                   ("sint_dva_operatora", "Sintaksna analiza"),
                   ("sem_float_u_int", "Semantička analiza"))
        for fajl, faza in primeri:
            with self.subTest(fajl=fajl):
                proces = pokreni(KOREN / "testovi" / "greske" / f"{fajl}.miniji")
                self.assertEqual(proces.returncode, 2)
                self.assertEqual(proces.stdout, "")
                self.assertIn(f"GREŠKE ({faza}):", proces.stderr)
                self.assertIn("(red 2)", proces.stderr)

    def test_greska_pri_izvrsavanju(self):
        putanja = self.napisi('ひょうじ("pre");\nせいすう a = 一 / 〇;\nひょうじ("posle");\n')
        proces = pokreni(putanja)
        self.assertEqual(proces.returncode, 2)
        self.assertEqual(proces.stdout, "pre\n")
        self.assertIn("GREŠKE (Izvršavanje):", proces.stderr)
        self.assertIn("Deljenje nulom (red 2)", proces.stderr)

    def test_bez_argumenata(self):
        # argparse za pogrešan poziv vraća kod 2, a ne 1.
        proces = pokreni()
        self.assertEqual(proces.returncode, 2)
        self.assertEqual(proces.stdout, "")
        self.assertIn("usage:", proces.stderr)

    def test_previse_argumenata(self):
        proces = pokreni("a.miniji", "b.miniji")
        self.assertEqual(proces.returncode, 2)
        self.assertIn("usage:", proces.stderr)

    def test_nepostojeci_fajl(self):
        proces = pokreni(Path(self.folder.name) / "nema.miniji")
        self.assertEqual(proces.returncode, 1)
        self.assertEqual(proces.stdout, "")
        self.assertIn("Fajl ne postoji", proces.stderr)

    def test_ast_upisuje_json_bez_izvrsavanja(self):
        # Program bi pao pri izvršavanju, ali --ast radi samo analizu.
        putanja = self.napisi('ひょうじ("pre");\nせいすう a = 一 / 〇;\n')
        izlaz = Path(self.folder.name) / "stablo.json"
        proces = pokreni("--ast", izlaz, putanja)
        self.assertEqual(proces.returncode, 0, proces.stderr)
        self.assertEqual(proces.stdout, "")
        self.assertEqual(proces.stderr, "")
        ucitan = json.loads(izlaz.read_text(encoding="utf-8"))
        self.assertEqual(ucitan["vrsta"], "Program")
        self.assertEqual(ucitan["stavke"][1]["inicijalizator"]["tip"], "INT")

    def test_ast_moze_i_posle_imena_fajla(self):
        izlaz = Path(self.folder.name) / "stablo.json"
        proces = pokreni(self.napisi("せいすう a = 一;"), "--ast", izlaz)
        self.assertEqual(proces.returncode, 0, proces.stderr)
        self.assertTrue(izlaz.exists())

    def test_ast_za_program_sa_greskom_u_analizi(self):
        izlaz = Path(self.folder.name) / "stablo.json"
        proces = pokreni("--ast", izlaz, self.napisi("せいすう a = b;\n"))
        self.assertEqual(proces.returncode, 2)
        self.assertIn("GREŠKE (Semantička analiza):", proces.stderr)
        self.assertFalse(izlaz.exists())

    def test_ast_u_nepostojeci_folder(self):
        putanja = self.napisi("せいすう a = 一;")
        izlaz = Path(self.folder.name) / "nema" / "stablo.json"
        proces = pokreni("--ast", izlaz, putanja)
        self.assertEqual(proces.returncode, 1)
        self.assertIn("Izlaz nije moguće upisati", proces.stderr)


class TestDesetPrimera(unittest.TestCase):
    # Deset primera iz Project.md, dopunjeni deklaracijama da budu samostalni programi.
    # Uz svaki ide .out datoteka sa izlazom koji program mora da štampa.
    FOLDER = KOREN / "testovi" / "primeri"

    def test_svaki_primer_daje_ocekivani_izlaz(self):
        for broj in range(1, 11):
            with self.subTest(primer=broj):
                proces = pokreni(self.FOLDER / f"primer{broj}.miniji")
                ocekivano = (self.FOLDER / f"primer{broj}.out").read_text(encoding="utf-8")
                self.assertEqual(proces.returncode, 0, proces.stderr)
                self.assertEqual(proces.stderr, "")
                # Porede se redovi, pa test ne zavisi od toga kako se završava poslednji red.
                self.assertEqual(proces.stdout.splitlines(), ocekivano.splitlines())

    def test_ima_tacno_deset_primera_sa_izlazima(self):
        ocekivani = sorted(f"primer{broj}.{nastavak}"
                           for broj in range(1, 11) for nastavak in ("miniji", "out"))
        stvarni = sorted(putanja.name for putanja in self.FOLDER.glob("primer*"))
        self.assertEqual(stvarni, ocekivani)


if __name__ == "__main__":
    unittest.main(verbosity=2)
