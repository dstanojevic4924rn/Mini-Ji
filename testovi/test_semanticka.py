import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import analiziraj_kod  # noqa: E402
from lexer import Lexer  # noqa: E402
from parser import Parser  # noqa: E402
from semanticka import SemantickiAnalizator  # noqa: E402

FOLDER_GRESAKA = Path(__file__).resolve().parent / "greske"

# Za svaki fajl: faza u kojoj se greška javlja, deo poruke i broj reda.
OCEKIVANE_GRESKE = {
    "leks_dve_cifre.miniji": ("leksicka", "Dve cifre zaredom", 2),
    "leks_nezatvoren_string.miniji": ("leksicka", "Nezatvoren string", 2),
    "leks_nepoznat_znak.miniji": ("leksicka", "Nepoznat znak", 2),
    "sint_nedostaje_tacka_zarez.miniji": ("sintaksna", "Očekivano ';', nađeno 'ひょうじ'", 2),
    "sint_fali_zagrada_u_if.miniji": ("sintaksna", "Očekivano ')', nađeno '{'", 2),
    "sint_nema_izraza_posle_jednako.miniji": ("sintaksna", "Očekivano izraz, nađeno ';'", 2),
    "sint_nezatvorena_velika_zagrada.miniji": ("sintaksna", "Očekivano '}', nađeno kraj fajla", 4),
    "sint_dva_operatora.miniji": ("sintaksna", "Očekivano izraz, nađeno '*'", 2),
    "sem_nedeklarisana_promenljiva.miniji": ("semanticka", "Promenljiva 'b' nije deklarisana", 2),
    "sem_int_plus_string.miniji": ("semanticka", "Operator '+' ne radi sa tipom STRING", 2),
    "sem_pogresan_broj_argumenata.miniji": ("semanticka", "očekuje 2 argumenata, a dato je 1", 4),
    "sem_pogresan_tip_argumenta.miniji": ("semanticka", "očekivan tip INT, a dat je FLOAT", 4),
    "sem_return_pogresan_tip.miniji": ("semanticka", "mora da vrati INT, a 'もどす' vraća BOOL", 2),
    "sem_uslov_nije_bool.miniji": ("semanticka", "mora biti tipa BOOL, a nađen je INT", 2),
    "sem_dupla_deklaracija.miniji": ("semanticka", "je već deklarisano", 2),
    "sem_float_u_int.miniji": ("semanticka", "Vrednost tipa FLOAT ne može se dodeliti", 2),
}

# Deset primera iz Project.md. Primeri 3, 4 i 9 u dokumentu koriste promenljive i
# funkcije iz prethodnih primera, pa su ovde dopunjeni onim što im treba.
SPOLJNI_X = "せいすう x = 十;\n"
FAKTORIJEL = """せいすう かいじょう(せいすう n) {
    もし (n <= 一) {
        もどす 一;
    }
    もどす n * かいじょう(n - 一);
}
"""

ISPRAVNI_PRIMERI = [
    'ひょうじ("こんにちは");',
    """せいすう x = 十;
じっすう y = 三.一四;
ぶーる b = ただしい;""",
    SPOLJNI_X + "せいすう z = x * 二 + 五;",
    SPOLJNI_X + """もし (x > 五) {
    ひょうじ("veće");
} でなければ {
    ひょうじ("manje");
}""",
    """せいすう i = 〇;
するあいだ (i < 五) {
    ひょうじ(i);
    i = i + 一;
}""",
    """について (せいすう i = 〇; i < 十; i = i + 一) {
    ひょうじ(i);
}""",
    """くう はろー() {
    ひょうじ("Hello from function");
}""",
    FAKTORIJEL,
    FAKTORIJEL + """せいすう rez = かいじょう(五);
ひょうじ(rez);""",
    """せいすう saberi(せいすう a, せいすう b) {
    もどす a + b;
}

せいすう rez = 〇;
について (せいすう i = 一; i <= 五; i = i + 一) {
    rez = saberi(rez, i);
ひょうじ(rez);
}""",
]


class TestFajlovaSaGreskama(unittest.TestCase):
    def test_svaki_fajl_javlja_tacno_jednu_gresku_u_pravoj_fazi(self):
        for ime, (faza, deo_poruke, red) in OCEKIVANE_GRESKE.items():
            with self.subTest(fajl=ime):
                with open(FOLDER_GRESAKA / ime, encoding="utf-8") as f:
                    kod = f.read()
                stvarna_faza, poruke = analiziraj_kod(kod)
                self.assertEqual(stvarna_faza, faza)
                self.assertEqual(len(poruke), 1, poruke)
                self.assertIn(deo_poruke, poruke[0])
                self.assertIn(f"(red {red})", poruke[0])

    def test_nijedan_fajl_nije_zaboravljen_u_mapi(self):
        fajlovi = sorted(os.listdir(FOLDER_GRESAKA))
        self.assertEqual(fajlovi, sorted(OCEKIVANE_GRESKE.keys()))


class TestIspravnihPrimera(unittest.TestCase):
    def test_svih_deset_primera_prolazi_sve_tri_faze(self):
        self.assertEqual(len(ISPRAVNI_PRIMERI), 10)
        for broj, kod in enumerate(ISPRAVNI_PRIMERI, start=1):
            with self.subTest(primer=broj):
                faza, poruke = analiziraj_kod(kod)
                self.assertIsNone(faza, poruke)
                self.assertEqual(poruke, [])


class TestPravila(unittest.TestCase):
    def proveri_ispravno(self, kod):
        faza, poruke = analiziraj_kod(kod)
        self.assertIsNone(faza, poruke)

    def proveri_gresku(self, kod, deo_poruke, red=1):
        faza, poruke = analiziraj_kod(kod)
        self.assertEqual(faza, "semanticka", poruke)
        self.assertEqual(len(poruke), 1, poruke)
        self.assertIn(deo_poruke, poruke[0])
        self.assertIn(f"(red {red})", poruke[0])

    # Tabela simbola i dosegi

    def test_promenljiva_iz_bloka_nije_vidljiva_posle_bloka(self):
        self.proveri_gresku("{ せいすう a = 一; }\nひょうじ(a);", "'a' nije deklarisana", 2)

    def test_promenljiva_iz_for_petlje_nije_vidljiva_posle_petlje(self):
        kod = "について (せいすう i = 〇; i < 五; i = i + 一) { }\nひょうじ(i);"
        self.proveri_gresku(kod, "'i' nije deklarisana", 2)

    def test_dve_petlje_mogu_imati_isto_ime_brojaca(self):
        kod = ("について (せいすう i = 〇; i < 五; i = i + 一) { }\n"
               "について (せいすう i = 〇; i < 五; i = i + 一) { }")
        self.proveri_ispravno(kod)

    def test_lokalna_promenljiva_zaklanja_globalnu(self):
        self.proveri_ispravno("せいすう a = 一;\n{ ぶーる a = ただしい; }")

    def test_parametar_i_lokalna_promenljiva_dele_sloj(self):
        kod = "せいすう f(せいすう a) {\n  せいすう a = 一;\n}"
        self.proveri_gresku(kod, "Ime 'a' je već deklarisano", 2)

    def test_dva_ista_parametra(self):
        self.proveri_gresku("くう f(せいすう a, せいすう a) { }", "Ime 'a' je već deklarisano")

    def test_promenljiva_ne_vidi_sama_sebe_u_inicijalizatoru(self):
        self.proveri_gresku("せいすう x = x;", "Promenljiva 'x' nije deklarisana")

    def test_promenljiva_i_funkcija_ne_mogu_imati_isto_ime(self):
        self.proveri_gresku("くう f() { }\nせいすう f = 一;", "Ime 'f' je već deklarisano", 2)

    def test_dve_funkcije_istog_imena(self):
        self.proveri_gresku("くう f() { }\nくう f() { }", "Ime 'f' je već deklarisano", 2)

    def test_promenljiva_tipa_void(self):
        self.proveri_gresku("くう x;", "ne može biti tipa VOID")

    def test_dodela_nedeklarisanoj_promenljivoj(self):
        self.proveri_gresku("x = 一;", "Promenljiva 'x' nije deklarisana")

    def test_dodela_imenu_funkcije(self):
        self.proveri_gresku("くう f() { }\nf = 一;", "'f' je funkcija, a ne promenljiva", 2)

    def test_funkcija_kao_promenljiva(self):
        self.proveri_gresku("くう f() { }\nせいすう a = f;", "'f' je funkcija, a ne promenljiva", 2)

    # Funkcije

    def test_funkcija_se_moze_pozvati_pre_definicije(self):
        self.proveri_ispravno("せいすう a = dvaput(五);\nせいすう dvaput(せいすう n) { もどす n * 二; }")

    def test_uzajamna_rekurzija_bez_obzira_na_redosled(self):
        kod = """ぶーる paran(せいすう n) {
    もし (n == 〇) { もどす ただしい; }
    もどす neparan(n - 一);
}
ぶーる neparan(せいすう n) {
    もし (n == 〇) { もどす いつわり; }
    もどす paran(n - 一);
}"""
        self.proveri_ispravno(kod)

    def test_poziv_nedeklarisane_funkcije(self):
        self.proveri_gresku("せいすう a = nema(一);", "Funkcija 'nema' nije deklarisana")

    def test_poziv_necega_sto_nije_funkcija(self):
        self.proveri_gresku("せいすう x = 一;\nx();", "'x' nije funkcija", 2)

    def test_int_argument_ide_u_float_parametar(self):
        self.proveri_ispravno("くう f(じっすう a) { }\nf(五);")

    def test_poziv_sa_previse_argumenata(self):
        self.proveri_gresku("くう f() { }\nf(一);", "očekuje 0 argumenata, a dato je 1", 2)

    def test_string_literal_nije_dozvoljen_kao_argument(self):
        self.proveri_gresku('くう f(もじ c) { }\nf("a");', "očekivan tip CHAR, a dat je STRING", 2)

    def test_void_funkcija_kao_naredba_je_u_redu(self):
        self.proveri_ispravno("くう f() { }\nf();")

    def test_void_poziv_kao_vrednost(self):
        self.proveri_gresku("くう f() { }\nせいすう a = f();", "ne može se dodeliti", 2)

    def test_ispis_void_poziva(self):
        self.proveri_gresku("くう f() { }\nひょうじ(f());", "nema vrednost", 2)

    # もどす

    def test_return_int_u_float_funkciji(self):
        self.proveri_ispravno("じっすう f() { もどす 五; }")

    def test_return_float_u_int_funkciji(self):
        self.proveri_gresku("せいすう f() { もどす 三.一四; }", "'もどす' vraća FLOAT")

    def test_void_funkcija_sme_samo_return_bez_izraza(self):
        self.proveri_ispravno("くう f() { もどす; }")
        self.proveri_gresku("くう f() { もどす 一; }", "VOID ne sme da vrati vrednost")

    def test_return_bez_izraza_u_int_funkciji(self):
        self.proveri_gresku("せいすう f() { もどす; }", "'もどす' nema izraz")

    def test_return_van_funkcije(self):
        self.proveri_gresku("もどす 一;", "samo unutar funkcije")

    def test_funkcija_bez_return_na_kraju_nije_greska(self):
        self.proveri_ispravno("せいすう f() { }")

    # もじ, string i なし

    def test_char_od_jednog_znaka(self):
        self.proveri_ispravno('もじ c = "a";\nc = "b";\nひょうじ(c);')

    def test_char_od_dva_znaka(self):
        self.proveri_gresku('もじ c = "ab";', "tačno jednog znaka")

    def test_prazan_string_u_char(self):
        self.proveri_gresku('もじ c = "";', "tačno jednog znaka")

    def test_dodela_predugog_stringa_u_char(self):
        self.proveri_gresku('もじ c = "a";\nc = "abc";', "tačno jednog znaka", 2)

    def test_string_u_int_promenljivu(self):
        self.proveri_gresku('せいすう x = "a";', "STRING ne može se dodeliti")

    def test_string_literal_u_aritmetici(self):
        self.proveri_gresku('ひょうじ("a" + "b");', "ne radi sa tipom STRING")

    def test_string_literal_kao_uslov(self):
        self.proveri_gresku('もし ("a") { }', "a nađen je STRING")

    def test_null_u_promenljivu_bilo_kog_tipa(self):
        self.proveri_ispravno("せいすう a = なし;\nじっすう b = なし;\nぶーる c = なし;\nもじ d = なし;\na = なし;")

    def test_null_u_aritmetici(self):
        self.proveri_gresku("せいすう a = なし + 一;", "ne radi sa tipom NULL")

    def test_null_u_jednakosti_je_dozvoljen(self):
        self.proveri_ispravno("せいすう a = 一;\nぶーる b = a == なし;\nぶーる c = なし != a;")

    def test_null_u_jednakosti_sa_void_pozivom(self):
        kod = "くう h() { }\nぶーる b = h() == なし;"
        self.proveri_gresku(kod, "ne može da poredi tipove VOID i NULL", 2)

    def test_null_u_nejednakosti_manje_od(self):
        self.proveri_gresku("ぶーる b = なし < 一;", "ne radi sa tipom NULL")

    def test_null_kao_argument_i_povratna_vrednost(self):
        kod = ("せいすう f(せいすう a) { もどす なし; }\n"
               "せいすう x = f(なし);")
        self.proveri_ispravno(kod)

    def test_null_iz_void_funkcije_nije_dozvoljen(self):
        self.proveri_gresku("くう f() { もどす なし; }", "VOID ne sme da vrati vrednost")

    def test_null_u_logici(self):
        self.proveri_gresku("ぶーる b = なし && ただしい;", "ne radi sa tipom NULL")

    # Aritmetika, poređenja i logika

    def test_int_i_float_aritmetika(self):
        self.proveri_ispravno("じっすう a = 五 + 二.五;\nせいすう b = 五 / 二;\nじっすう c = 五 * 二;")

    def test_float_rezultat_ne_ide_u_int(self):
        self.proveri_gresku("せいすう a = 五 + 二.五;", "FLOAT ne može se dodeliti promenljivoj 'a' tipa INT")

    def test_bool_u_aritmetici(self):
        self.proveri_gresku("せいすう a = ただしい + 一;", "ne radi sa tipom BOOL")

    def test_char_u_aritmetici(self):
        self.proveri_gresku('もじ c = "a";\nせいすう a = c + 一;', "ne radi sa tipom CHAR", 2)

    def test_unarni_minus(self):
        self.proveri_ispravno("せいすう a = -五;\nじっすう b = -二.五;")
        self.proveri_gresku("せいすう a = -ただしい;", "Unarni '-' ne radi sa tipom BOOL")

    def test_unarni_not(self):
        self.proveri_ispravno("ぶーる a = !ただしい;")
        self.proveri_gresku("ぶーる a = !五;", "Operator '!' ne radi sa tipom INT")

    def test_poredjenja_daju_bool(self):
        self.proveri_ispravno("ぶーる a = 五 < 二.五;\nぶーる b = 一 >= 一;\nぶーる c = 三 != 二;")

    def test_poredjenje_bool_vrednosti_sa_manje_od(self):
        self.proveri_gresku("ぶーる a = ただしい < いつわり;", "ne radi sa tipom BOOL")

    def test_jednakost_radi_na_bool(self):
        self.proveri_ispravno("ぶーる a = ただしい == いつわり;\nぶーる b = ただしい != ただしい;")

    def test_jednakost_broja_i_boola(self):
        self.proveri_gresku("ぶーる a = 五 == ただしい;", "ne može da poredi tipove INT i BOOL")

    def test_logika_samo_na_bool(self):
        self.proveri_ispravno("ぶーる a = ただしい && いつわり || ただしい;")
        self.proveri_gresku("ぶーる a = 五 && ただしい;", "Operator '&&' ne radi sa tipom INT")

    # Uslovi

    def test_uslov_u_while_i_for(self):
        self.proveri_gresku("するあいだ (五) { }", "'するあいだ' mora biti tipa BOOL")
        self.proveri_gresku("について (; 五; ) { }", "'について' mora biti tipa BOOL")

    def test_else_if_lanac_je_ispravan(self):
        kod = ("せいすう x = 三;\n"
               "もし (x > 五) { ひょうじ(一); }\n"
               "でなければ もし (x > 二) { ひょうじ(二); }\n"
               "でなければ { ひょうじ(三); }")
        self.proveri_ispravno(kod)

    def test_uslov_u_else_if_mora_biti_bool(self):
        kod = ("せいすう x = 三;\n"
               "もし (x > 五) { }\n"
               "でなければ もし (x) { }")
        self.proveri_gresku(kod, "'もし' mora biti tipa BOOL", 3)

    def test_for_bez_uslova_je_u_redu(self):
        self.proveri_ispravno("について (;;) { }")

    # Tipovi upisani u stablo

    def obogati(self, kod):
        # Vraća stablo posle semantičke analize, uz proveru da nema grešaka.
        ast = Parser().parse(Lexer().tokenize(kod))
        self.assertEqual(SemantickiAnalizator().analiziraj(ast), [])
        return ast

    def test_parser_ostavlja_tipove_prazne(self):
        ast = Parser().parse(Lexer().tokenize("せいすう a = 一;\nせいすう z = a + 二;"))
        izraz = ast.stavke[1].inicijalizator
        self.assertIsNone(izraz.tip)
        self.assertIsNone(izraz.levo.tip)

    def test_tipovi_u_aritmetickom_izrazu(self):
        ast = self.obogati("せいすう x = 三;\nせいすう z = x * 二 + 五;")
        zbir = ast.stavke[1].inicijalizator
        self.assertEqual(zbir.tip, "INT")
        self.assertEqual(zbir.levo.tip, "INT")
        self.assertEqual(zbir.levo.levo.tip, "INT")

    def test_float_u_izrazu_daje_float_tip(self):
        ast = self.obogati("せいすう x = 三;\nじっすう y = x * 二.五;")
        izraz = ast.stavke[1].inicijalizator
        self.assertEqual(izraz.tip, "FLOAT")
        self.assertEqual(izraz.levo.tip, "INT")
        self.assertEqual(izraz.desno.tip, "FLOAT")

    def test_poredjenje_i_negacija_daju_bool(self):
        ast = self.obogati("せいすう a = 一;\nぶーる b = a < 五;\nぶーる c = !b;")
        self.assertEqual(ast.stavke[1].inicijalizator.tip, "BOOL")
        self.assertEqual(ast.stavke[2].inicijalizator.tip, "BOOL")
        self.assertEqual(ast.stavke[2].inicijalizator.operand.tip, "BOOL")

    def test_unarni_minus_zadrzava_tip(self):
        ast = self.obogati("じっすう a = 一.五;\nじっすう b = -a;")
        self.assertEqual(ast.stavke[1].inicijalizator.tip, "FLOAT")

    def test_poziv_funkcije_ima_povratni_tip(self):
        kod = "じっすう pola(じっすう a) { もどす a; }\nじっすう r = pola(五);"
        ast = self.obogati(kod)
        poziv = ast.stavke[1].inicijalizator
        self.assertEqual(poziv.tip, "FLOAT")

    def test_tipovi_unutar_tela_funkcije_i_if_uslova(self):
        kod = "せいすう f(せいすう n) {\n  もし (n <= 一) { もどす 一; }\n  もどす n * f(n - 一);\n}"
        ast = self.obogati(kod)
        uslov = ast.stavke[0].telo.naredbe[0].uslov
        self.assertEqual(uslov.tip, "BOOL")
        povratak = ast.stavke[0].telo.naredbe[1].izraz
        self.assertEqual(povratak.tip, "INT")
        self.assertEqual(povratak.desno.tip, "INT")

    # Skupljanje svih grešaka

    def test_skupljaju_se_sve_greske_poredjane_po_redovima(self):
        kod = "せいすう a = b;\nぶーる c = 五;\nひょうじ(d);"
        ast = Parser().parse(Lexer().tokenize(kod))
        greske = SemantickiAnalizator().analiziraj(ast)
        self.assertEqual([g.red for g in greske], [1, 2, 3])
        self.assertIn("'b' nije deklarisana", greske[0].poruka)
        self.assertIn("INT ne može se dodeliti promenljivoj 'c' tipa BOOL", greske[1].poruka)
        self.assertIn("'d' nije deklarisana", greske[2].poruka)

    def test_greska_u_jednom_izrazu_se_ne_umnozava(self):
        # nedeklarisano b se prijavljuje jednom, a ne i kod sabiranja i kod dodele
        self.proveri_gresku("せいすう a = b + 一;", "'b' nije deklarisana")

    def test_isti_analizator_moze_da_se_koristi_dvaput(self):
        analizator = SemantickiAnalizator()
        lose = Parser().parse(Lexer().tokenize("せいすう a = b;"))
        dobro = Parser().parse(Lexer().tokenize("せいすう a = 一;"))
        self.assertEqual(len(analizator.analiziraj(lose)), 1)
        self.assertEqual(analizator.analiziraj(dobro), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
