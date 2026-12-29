import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lexer import GreskaLeksickeAnalize, Lexer  # noqa: E402
from tokeni import Vrsta  # noqa: E402


def lexiraj(kod):
    return Lexer().tokenize(kod)


def vrednosti_brojeva(kod):
    return [t.vrednost for t in lexiraj(kod) if t.vrsta == Vrsta.BROJ]


class TestPrimera(unittest.TestCase):
    def test_primer1_tacan_niz_tokena(self):
        tokeni = lexiraj('ひょうじ("こんにちは");')
        self.assertEqual([t.vrsta for t in tokeni],
                         [Vrsta.KLJUCNA_REC, Vrsta.SEPARATOR,
                          Vrsta.STRING, Vrsta.SEPARATOR,
                          Vrsta.SEPARATOR, Vrsta.KRAJ])
        self.assertEqual(tokeni[0].vrednost, "PRINT")
        self.assertEqual(tokeni[2].vrednost, "こんにちは")

    def test_primer9_poziv_funkcije(self):
        kod = "せいすう rez = かいじょう(五);\nひょうじ(rez);"
        tokeni = lexiraj(kod)
        vrste = [t.vrsta for t in tokeni]
        self.assertIn(Vrsta.TIP, vrste)
        self.assertIn(Vrsta.IDENTIFIKATOR, vrste)
        brojevi = [t.vrednost for t in tokeni if t.vrsta == Vrsta.BROJ]
        self.assertEqual(brojevi, [5])


class TestBrojeva(unittest.TestCase):
    def test_jednocifreni(self):
        self.assertEqual(vrednosti_brojeva("五"), [5])

    def test_nula_samostalna(self):
        self.assertEqual(vrednosti_brojeva("〇"), [0])

    def test_potencije_same(self):
        self.assertEqual(vrednosti_brojeva("十"), [10])
        self.assertEqual(vrednosti_brojeva("百"), [100])
        self.assertEqual(vrednosti_brojeva("千"), [1000])
        self.assertEqual(vrednosti_brojeva("万"), [10000])

    def test_slozeni_brojevi(self):
        self.assertEqual(vrednosti_brojeva("十五"), [15])
        self.assertEqual(vrednosti_brojeva("二十五"), [25])
        self.assertEqual(vrednosti_brojeva("百二十"), [120])
        self.assertEqual(vrednosti_brojeva("百二十三"), [123])
        self.assertEqual(vrednosti_brojeva("千五"), [1005])
        self.assertEqual(vrednosti_brojeva("千九百八十"), [1980])
        self.assertEqual(vrednosti_brojeva("二千二十五"), [2025])
        self.assertEqual(vrednosti_brojeva("二万五千"), [25000])

    def test_decimalni(self):
        self.assertAlmostEqual(vrednosti_brojeva("三.一四")[0], 3.14)
        self.assertAlmostEqual(vrednosti_brojeva("〇.五")[0], 0.5)
        self.assertIsInstance(vrednosti_brojeva("三.一四")[0], float)
        self.assertIsInstance(vrednosti_brojeva("十")[0], int)

    def test_decimalni_se_upisuju_tačno(self):
        # vrednost je najbliži double, pa se štampa isto kao u izvornom kodu
        self.assertEqual(str(vrednosti_brojeva("〇.一二")[0]), "0.12")
        self.assertEqual(str(vrednosti_brojeva("十.一三")[0]), "10.13")
        self.assertEqual(str(vrednosti_brojeva("二万五千.五")[0]), "25000.5")


class TestGresaka(unittest.TestCase):
    def proveri_gresku(self, kod, deo_poruke):
        with self.assertRaises(GreskaLeksickeAnalize) as kontekst:
            lexiraj(kod)
        self.assertIn(deo_poruke, str(kontekst.exception))
        self.assertIn("red", str(kontekst.exception))

    def test_dve_cifre_zaredom(self):
        self.proveri_gresku("せいすう x = 二五;", "Dve cifre zaredom")

    def test_pogresan_redosled_potencija(self):
        self.proveri_gresku("せいすう x = 五十百;", "od najveće ka najmanjoj")

    def test_ponovljena_potencija(self):
        self.proveri_gresku("せいすう x = 十十;", "od najveće ka najmanjoj")

    def test_nula_u_slozenom_broju(self):
        self.proveri_gresku("せいすう x = 〇五;", "samo samostalno")

    def test_nezatvoren_string(self):
        self.proveri_gresku('ひょうじ("abc);', "Nezatvoren string")

    def test_komentar_do_kraja_reda_se_preskace(self):
        tokeni = lexiraj("せいすう x = 一; // ovo je komentar\nひょうじ(x);")
        self.assertEqual(tokeni[4].tekst, ";")
        self.assertEqual(tokeni[5].tekst, "ひょうじ")
        self.assertEqual(tokeni[5].red, 2)

    def test_komentar_u_poslednjem_redu_bez_novog_reda(self):
        tokeni = lexiraj("せいすう x = 一; // kraj")
        self.assertEqual(len(tokeni), 6)

    def test_dve_kose_crte_u_stringu_nisu_komentar(self):
        tokeni = lexiraj('ひょうじ("a // b");')
        self.assertEqual(tokeni[2].vrednost, "a // b")

    def test_jedna_kosa_crta_je_i_dalje_deljenje(self):
        tokeni = lexiraj("x / y")
        self.assertEqual(tokeni[1].tekst, "/")

    def test_nepoznat_znak(self):
        self.proveri_gresku("せいすう x = #;", "Nepoznat znak")

    def test_arapska_cifra_nije_dozvoljena(self):
        self.proveri_gresku("せいすう x = 10;", "Nepoznat znak")

    def test_tačka_bez_cifara(self):
        self.proveri_gresku("せいすう x = 十.;", "praćena ciframa")

    def test_broj_reda_u_gresci(self):
        with self.assertRaises(GreskaLeksickeAnalize) as kontekst:
            lexiraj("せいすう x = 十;\nせいすう y = #;")
        self.assertIn("red 2", str(kontekst.exception))


class TestIdentifikatora(unittest.TestCase):
    def test_latinski_identifikator(self):
        tokeni = lexiraj("せいすう rez = 十;")
        self.assertEqual(tokeni[1].tekst, "rez")
        self.assertEqual(tokeni[1].vrsta, Vrsta.IDENTIFIKATOR)

    def test_hiragana_identifikator_sa_produznikom(self):
        tokeni = lexiraj("はろー")
        self.assertEqual(tokeni[0].tekst, "はろー")
        self.assertEqual(tokeni[0].vrsta, Vrsta.IDENTIFIKATOR)

    def test_spojene_reci_postaju_jedan_identifikator(self):
        # dokumentovano ponašanje: せいすうかいじょう bez razmaka = jedan identifikator
        tokeni = lexiraj("せいすうかいじょう")
        self.assertEqual(len([t for t in tokeni if t.vrsta != Vrsta.KRAJ]), 1)
        self.assertEqual(tokeni[0].vrsta, Vrsta.IDENTIFIKATOR)

    def test_granica_pisama_bez_razmaka(self):
        # različita pisma => dva tokena i bez razmaka
        tokeni = lexiraj("もどす一")
        self.assertEqual([t.vrsta for t in tokeni[:2]],
                         [Vrsta.KLJUCNA_REC, Vrsta.BROJ])


class TestOperatora(unittest.TestCase):
    def test_dvoznacni_operatori(self):
        kod = "a == b != c <= d >= e && f || g ! h = i"
        tekstovi = [t.tekst for t in lexiraj(kod) if t.vrsta == Vrsta.OPERATOR]
        self.assertEqual(tekstovi, ["==", "!=", "<=", ">=", "&&", "||", "!", "="])

    def test_broj_reda_se_prati_kroz_redove(self):
        tokeni = lexiraj("せいすう a = 一;\nせいすう b = 二;")
        self.assertEqual(tokeni[0].red, 1)
        self.assertEqual(tokeni[6].red, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
