import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from interpreter import Interpreter  # noqa: E402
from main import analiziraj_program, izvrsi_kod  # noqa: E402


def izlaz(kod):
    # Izvršava kod za koji se očekuje da prođe bez grešaka. Vraća štampane redove.
    faza, poruke, redovi = izvrsi_kod(kod)
    if faza is not None:
        raise AssertionError(f"Program je prijavio grešku ({faza}): {poruke}")
    return redovi


def greska_izvrsavanja(kod):
    # Izvršava kod za koji se očekuje da padne pri izvršavanju.
    # Vraća par (poruka, izlaz pre greške).
    faza, poruke, redovi = izvrsi_kod(kod)
    if faza != "izvrsavanje" or len(poruke) != 1:
        raise AssertionError(
            f"Očekivana je jedna greška pri izvršavanju, a dobijeno je ({faza}): {poruke}")
    return poruke[0], redovi


def stablo(kod):
    # Vraća AST koda koji prolazi sve tri faze analize.
    program, faza, poruke = analiziraj_program(kod)
    if faza is not None:
        raise AssertionError(f"Kod je prijavio grešku ({faza}): {poruke}")
    return program


class TestIspisa(unittest.TestCase):
    def test_literali_svih_tipova(self):
        kod = ('ひょうじ(十);\nひょうじ(三.一四);\nひょうじ(ただしい);\n'
               'ひょうじ(いつわり);\nひょうじ(なし);\nひょうじ("zdravo");')
        self.assertEqual(izlaz(kod), ["10", "3.14", "ただしい", "いつわり", "なし", "zdravo"])

    def test_float_se_stampa_kao_u_pythonu(self):
        self.assertEqual(izlaz("ひょうじ(二.〇);\nひょうじ(十.一三);"), ["2.0", "10.13"])


class TestPromenljivih(unittest.TestCase):
    def test_deklaracija_pa_citanje(self):
        self.assertEqual(izlaz("せいすう a = 十;\nひょうじ(a);"), ["10"])

    def test_promenljive_svih_tipova(self):
        kod = ('じっすう p = 三.一四;\nぶーる b = ただしい;\nもじ c = "x";\nせいすう n = なし;\n'
               'ひょうじ(p);\nひょうじ(b);\nひょうじ(c);\nひょうじ(n);')
        self.assertEqual(izlaz(kod), ["3.14", "ただしい", "x", "なし"])

    def test_dodela(self):
        self.assertEqual(izlaz("せいすう a = 十;\na = 二十;\nひょうじ(a);"), ["20"])

    def test_int_u_float_promenljivoj_je_float(self):
        kod = "じっすう a = 二;\nひょうじ(a);\na = 三;\nひょうじ(a);"
        self.assertEqual(izlaz(kod), ["2.0", "3.0"])


class TestDosega(unittest.TestCase):
    def test_blok_zaklanja_spoljasnju_promenljivu(self):
        kod = "せいすう a = 一;\n{\n  せいすう a = 二;\n  ひょうじ(a);\n}\nひょうじ(a);"
        self.assertEqual(izlaz(kod), ["2", "1"])

    def test_dodela_iz_bloka_menja_spoljasnju_promenljivu(self):
        kod = "せいすう a = 一;\n{\n  a = 二;\n}\nひょうじ(a);"
        self.assertEqual(izlaz(kod), ["2"])

    def test_dodela_iz_ugnjezdenog_bloka_menja_spoljasnju_promenljivu(self):
        kod = "せいすう a = 一;\n{\n  {\n    a = 三;\n  }\n}\nひょうじ(a);"
        self.assertEqual(izlaz(kod), ["3"])


class TestAritmetike(unittest.TestCase):
    def test_sabiranje_oduzimanje_mnozenje(self):
        kod = "せいすう a = 一 + 二 * 三;\nひょうじ(a);\nひょうじ(十 - 四);"
        self.assertEqual(izlaz(kod), ["7", "6"])

    def test_int_u_float_u_aritmetici(self):
        kod = "ひょうじ(一 + 二.五);\nひょうじ(三 * 二.五);"
        self.assertEqual(izlaz(kod), ["3.5", "7.5"])

    def test_celobrojno_deljenje(self):
        self.assertEqual(izlaz("ひょうじ(七 / 二);"), ["3"])

    def test_celobrojno_deljenje_odseca_ka_nuli(self):
        kod = "ひょうじ(-七 / 二);\nひょうじ(七 / -二);\nひょうじ(-七 / -二);"
        self.assertEqual(izlaz(kod), ["-3", "-3", "3"])

    def test_deljenje_sa_float(self):
        kod = "ひょうじ(七 / 二.五);\nひょうじ(一 / 四.〇);\nじっすう a = 二;\nひょうじ(a / 四);"
        self.assertEqual(izlaz(kod), ["2.8", "0.25", "0.5"])


class TestPoredjenja(unittest.TestCase):
    def test_poredjenje_brojeva(self):
        kod = ("ぶーる a = 三 < 五;\nぶーる b = 三 > 五;\nぶーる c = 三 <= 三;\n"
               "ぶーる d = 三 >= 四;\nひょうじ(a);\nひょうじ(b);\nひょうじ(c);\nひょうじ(d);")
        self.assertEqual(izlaz(kod), ["ただしい", "いつわり", "ただしい", "いつわり"])

    def test_jednakost_i_razlicitost_brojeva(self):
        kod = ("ぶーる a = 三 == 三;\nぶーる b = 三 != 三;\nぶーる c = 二 == 二.〇;\n"
               "ぶーる d = 二.五 != 二.五;\nひょうじ(a);\nひょうじ(b);\nひょうじ(c);\nひょうじ(d);")
        self.assertEqual(izlaz(kod), ["ただしい", "いつわり", "ただしい", "いつわり"])

    def test_jednakost_sa_nisi(self):
        kod = ("せいすう a = なし;\nぶーる b = a == なし;\nぶーる c = なし != a;\n"
               "ひょうじ(b);\nひょうじ(c);\na = 五;\nぶーる d = a == なし;\n"
               "ぶーる e = a != なし;\nひょうじ(d);\nひょうじ(e);")
        self.assertEqual(izlaz(kod), ["ただしい", "いつわり", "いつわり", "ただしい"])


class TestLogike(unittest.TestCase):
    def test_logicki_operatori(self):
        kod = ("ぶーる a = ただしい && いつわり;\nぶーる b = ただしい || いつわり;\n"
               "ぶーる c = ただしい && ただしい;\nぶーる d = いつわり || いつわり;\n"
               "ひょうじ(a);\nひょうじ(b);\nひょうじ(c);\nひょうじ(d);")
        self.assertEqual(izlaz(kod), ["いつわり", "ただしい", "ただしい", "いつわり"])

    def test_preskoceni_operand_se_ne_proverava(self):
        # いつわり već odlučuje rezultat logičkog "i", pa se desni operand uopšte ne dira.
        kod = "ぶーる b = なし;\nぶーる a = いつわり && b;\nひょうじ(a);"
        self.assertEqual(izlaz(kod), ["いつわり"])


class TestUnarnihOperatora(unittest.TestCase):
    def test_unarni_minus(self):
        kod = "せいすう a = -五;\nじっすう b = -二.五;\nひょうじ(a);\nひょうじ(b);\nひょうじ(- -三);"
        self.assertEqual(izlaz(kod), ["-5", "-2.5", "3"])

    def test_negacija(self):
        kod = "ぶーる a = !ただしい;\nひょうじ(a);\nひょうじ(!a);"
        self.assertEqual(izlaz(kod), ["いつわり", "ただしい"])


class TestPromenljivihBezVrednosti(unittest.TestCase):
    def test_citanje_bez_vrednosti_je_greska(self):
        poruka, redovi = greska_izvrsavanja("せいすう a;\nひょうじ(a);")
        self.assertIn("Promenljiva 'a' nema dodeljenu vrednost (red 2)", poruka)
        self.assertEqual(redovi, [])

    def test_zaklonjena_bez_vrednosti_ne_vidi_spoljasnju_vrednost(self):
        kod = "せいすう a = 五;\n{\n  せいすう a;\n  ひょうじ(a);\n}"
        poruka, redovi = greska_izvrsavanja(kod)
        self.assertIn("'a' nema dodeljenu vrednost (red 4)", poruka)

    def test_posle_dodele_citanje_radi(self):
        self.assertEqual(izlaz("せいすう a;\na = 三;\nひょうじ(a);"), ["3"])

    def test_u_inicijalizatoru_druge_promenljive(self):
        poruka, redovi = greska_izvrsavanja("せいすう a;\nせいすう b = a;\nひょうじ(b);")
        self.assertIn("'a' nema dodeljenu vrednost (red 2)", poruka)


class TestGresakaURacunu(unittest.TestCase):
    def test_deljenje_nulom(self):
        kod = 'ひょうじ("pre");\nせいすう a = 一 / 〇;\nひょうじ("posle");'
        poruka, redovi = greska_izvrsavanja(kod)
        self.assertIn("Deljenje nulom (red 2)", poruka)
        self.assertEqual(redovi, ["pre"])

    def test_deljenje_nulom_iz_promenljive(self):
        poruka, _ = greska_izvrsavanja("せいすう a = 〇;\nせいすう b = 五 / a;")
        self.assertIn("Deljenje nulom (red 2)", poruka)

    def test_deljenje_float_nulom(self):
        poruka, _ = greska_izvrsavanja("じっすう a = 一 / 〇.〇;")
        self.assertIn("Deljenje nulom (red 1)", poruka)

    def test_nisi_u_sabiranju(self):
        kod = 'せいすう a = なし;\nひょうじ("pre");\nひょうじ(a + 一);'
        poruka, redovi = greska_izvrsavanja(kod)
        self.assertIn("Operator '+' ne radi sa vrednošću なし (red 3)", poruka)
        self.assertEqual(redovi, ["pre"])

    def test_nisi_u_poredjenju(self):
        poruka, _ = greska_izvrsavanja("せいすう a = なし;\nひょうじ(a < 一);")
        self.assertIn("Operator '<' ne radi sa vrednošću なし (red 2)", poruka)

    def test_nisi_u_logici(self):
        poruka, _ = greska_izvrsavanja("ぶーる b = なし;\nひょうじ(b && ただしい);")
        self.assertIn("Operator '&&' ne radi sa vrednošću なし (red 2)", poruka)

    def test_nisi_u_unarnom_izrazu(self):
        poruka, _ = greska_izvrsavanja("せいすう a = なし;\nひょうじ(-a);")
        self.assertIn("Operator '-' ne radi sa vrednošću なし (red 2)", poruka)
        poruka, _ = greska_izvrsavanja("ぶーる b = なし;\nひょうじ(!b);")
        self.assertIn("Operator '!' ne radi sa vrednošću なし (red 2)", poruka)


class TestPovezivanjaSaAnalizom(unittest.TestCase):
    def proveri_gresku_analize(self, kod, faza):
        dobijena_faza, poruke, redovi = izvrsi_kod(kod)
        self.assertEqual(dobijena_faza, faza)
        self.assertEqual(len(poruke), 1, poruke)
        self.assertEqual(redovi, [])

    def test_prazan_program(self):
        self.assertEqual(izvrsi_kod(""), (None, [], []))

    def test_samo_deklaracije(self):
        self.assertEqual(izlaz("せいすう a = 一;\nじっすう b = 二.五;"), [])

    def test_greska_u_analizi_sprečava_izvršavanje(self):
        self.proveri_gresku_analize("せいすう a = #;", "leksicka")
        self.proveri_gresku_analize("せいすう a = ;", "sintaksna")
        self.proveri_gresku_analize('せいすう a = b;\nひょうじ("zdravo");', "semanticka")

    def test_analiziraj_program_vraca_stablo(self):
        program = stablo("せいすう a = 一;")
        self.assertEqual(program.stavke[0].ime, "a")

    def test_analiziraj_program_uz_gresku_nema_stablo(self):
        program, faza, poruke = analiziraj_program("せいすう a = b;")
        self.assertIsNone(program)
        self.assertEqual(faza, "semanticka")

    def test_isti_interpreter_moze_da_se_koristi_dvaput(self):
        interpreter = Interpreter()
        self.assertEqual(interpreter.izvrsi(stablo("せいすう a = 一;\nひょうじ(a);")), ["1"])
        self.assertEqual(interpreter.izvrsi(stablo("せいすう a = 二;\nひょうじ(a);")), ["2"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
