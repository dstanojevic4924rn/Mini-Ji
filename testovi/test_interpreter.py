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


class TestGrananja(unittest.TestCase):
    def test_if_kad_je_uslov_istinit(self):
        kod = 'せいすう a = 五;\nもし (a > 三) {\n  ひょうじ("veće");\n}\nひょうじ("kraj");'
        self.assertEqual(izlaz(kod), ["veće", "kraj"])

    def test_if_kad_uslov_nije_istinit(self):
        kod = 'せいすう a = 二;\nもし (a > 三) {\n  ひょうじ("veće");\n}\nひょうじ("kraj");'
        self.assertEqual(izlaz(kod), ["kraj"])

    def test_if_else(self):
        kod = ('せいすう a = 二;\nもし (a > 三) {\n  ひょうじ("veće");\n'
               '} でなければ {\n  ひょうじ("manje");\n}')
        self.assertEqual(izlaz(kod), ["manje"])

    def test_else_if_lanac(self):
        kod = ("せいすう x = 三;\n"
               'もし (x > 五) { ひょうじ("prvi"); }\n'
               'でなければ もし (x > 二) { ひょうじ("drugi"); }\n'
               'でなければ { ひょうじ("treći"); }')
        self.assertEqual(izlaz(kod), ["drugi"])

    def test_else_if_lanac_se_zavrsava_poslednjim_else(self):
        kod = ("せいすう x = 一;\n"
               'もし (x > 五) { ひょうじ("prvi"); }\n'
               'でなければ もし (x > 二) { ひょうじ("drugi"); }\n'
               'でなければ { ひょうじ("treći"); }')
        self.assertEqual(izlaz(kod), ["treći"])

    def test_else_if_lanac_bez_poslednjeg_else(self):
        kod = ("せいすう x = 一;\n"
               'もし (x > 五) { ひょうじ("prvi"); }\n'
               'でなければ もし (x > 二) { ひょうじ("drugi"); }\n'
               'ひょうじ("kraj");')
        self.assertEqual(izlaz(kod), ["kraj"])

    def test_ugnjezdjeni_if(self):
        kod = ('せいすう a = 五;\nぶーる b = いつわり;\nもし (a > 三) {\n'
               '  もし (b) {\n    ひょうじ("oboje");\n'
               '  } でなければ {\n    ひょうじ("samo a");\n  }\n}\n'
               'ひょうじ("kraj");')
        self.assertEqual(izlaz(kod), ["samo a", "kraj"])

    def test_dodela_u_if_bloku_menja_spoljasnju_promenljivu(self):
        kod = "せいすう a = 一;\nもし (ただしい) {\n  a = 二;\n}\nひょうじ(a);"
        self.assertEqual(izlaz(kod), ["2"])


class TestPetlji(unittest.TestCase):
    def test_while_broji(self):
        kod = "せいすう i = 〇;\nするあいだ (i < 三) {\n  ひょうじ(i);\n  i = i + 一;\n}"
        self.assertEqual(izlaz(kod), ["0", "1", "2"])

    def test_while_sa_nula_iteracija(self):
        kod = 'するあいだ (いつわり) {\n  ひょうじ("ušao");\n}\nひょうじ("kraj");'
        self.assertEqual(izlaz(kod), ["kraj"])

    def test_while_sabira(self):
        kod = ("せいすう zbir = 〇;\nせいすう i = 一;\nするあいだ (i <= 五) {\n"
               "  zbir = zbir + i;\n  i = i + 一;\n}\nひょうじ(zbir);")
        self.assertEqual(izlaz(kod), ["15"])

    def test_for_sa_svim_delovima(self):
        kod = "について (せいすう i = 〇; i < 三; i = i + 一) {\n  ひょうじ(i);\n}"
        self.assertEqual(izlaz(kod), ["0", "1", "2"])

    def test_for_bez_koraka(self):
        kod = "について (せいすう i = 〇; i < 三;) {\n  ひょうじ(i);\n  i = i + 一;\n}"
        self.assertEqual(izlaz(kod), ["0", "1", "2"])

    def test_for_bez_zaglavlja_i_koraka(self):
        kod = "せいすう i = 〇;\nについて (; i < 二;) {\n  ひょうじ(i);\n  i = i + 一;\n}"
        self.assertEqual(izlaz(kod), ["0", "1"])

    def test_for_sa_dodelom_umesto_deklaracije(self):
        kod = ("せいすう i = 一;\nについて (i = 〇; i < 二; i = i + 一) {\n  ひょうじ(i);\n}\n"
               "ひょうじ(i);")
        self.assertEqual(izlaz(kod), ["0", "1", "2"])

    def test_for_ugnjezdjen(self):
        kod = ("について (せいすう i = 一; i <= 二; i = i + 一) {\n"
               "  について (せいすう j = 一; j <= 二; j = j + 一) {\n"
               "    ひょうじ(i * 十 + j);\n  }\n}")
        self.assertEqual(izlaz(kod), ["11", "12", "21", "22"])

    def test_for_ne_dira_istu_promenljivu_izvana(self):
        kod = ("せいすう i = 七;\n"
               "について (せいすう i = 〇; i < 二; i = i + 一) {\n  ひょうじ(i);\n}\n"
               "ひょうじ(i);")
        self.assertEqual(izlaz(kod), ["0", "1", "7"])

    def test_for_deklaracija_u_telu_ne_dira_brojac(self):
        kod = ("について (せいすう i = 〇; i < 二; i = i + 一) {\n"
               "  せいすう i = 十;\n  ひょうじ(i);\n}")
        self.assertEqual(izlaz(kod), ["10", "10"])

    def test_for_promenljiva_iz_tela_je_bez_vrednosti_u_svakoj_iteraciji(self):
        kod = ("について (せいすう i = 〇; i < 二; i = i + 一) {\n"
               "  せいすう a;\n"
               "  もし (i == 一) {\n    ひょうじ(a);\n  }\n"
               "  a = 五;\n}")
        poruka, redovi = greska_izvrsavanja(kod)
        self.assertIn("'a' nema dodeljenu vrednost (red 4)", poruka)
        self.assertEqual(redovi, [])


class TestFunkcija(unittest.TestCase):
    def test_poziv_kao_naredba(self):
        kod = 'くう はろー() {\n  ひょうじ("zdravo");\n}\nはろー();'
        self.assertEqual(izlaz(kod), ["zdravo"])

    def test_poziv_u_izrazu(self):
        kod = ("せいすう saberi(せいすう a, せいすう b) {\n  もどす a + b;\n}\n"
               "せいすう rez = saberi(二, 三) * 二;\nひょうじ(rez);")
        self.assertEqual(izlaz(kod), ["10"])

    def test_poziv_pre_deklaracije(self):
        kod = 'はろー();\nくう はろー() {\n  ひょうじ("zdravo");\n}'
        self.assertEqual(izlaz(kod), ["zdravo"])

    def test_int_argument_u_float_parametar(self):
        kod = "じっすう pola(じっすう a) {\n  ひょうじ(a);\n  もどす a / 二;\n}\nひょうじ(pola(五));"
        self.assertEqual(izlaz(kod), ["5.0", "2.5"])

    def test_parametar_zaklanja_globalnu_promenljivu(self):
        kod = "せいすう a = 五;\nくう f(せいすう a) {\n  ひょうじ(a);\n}\nf(七);\nひょうじ(a);"
        self.assertEqual(izlaz(kod), ["7", "5"])

    def test_lokalne_promenljive_ne_diraju_iste_u_pozivaocu(self):
        kod = ("せいすう a = 一;\nくう f(せいすう a) {\n  a = 十;\n  せいすう b = 百;\n}\n"
               "f(五);\nひょうじ(a);")
        self.assertEqual(izlaz(kod), ["1"])

    def test_funkcija_menja_globalnu_promenljivu(self):
        kod = ("せいすう brojac = 〇;\nくう uvecaj() {\n  brojac = brojac + 一;\n}\n"
               "uvecaj();\nuvecaj();\nひょうじ(brojac);")
        self.assertEqual(izlaz(kod), ["2"])

    def test_funkcija_ne_vidi_lokalne_promenljive_pozivaoca(self):
        kod = ("せいすう a = 一;\n"
               "せいすう unutrasnja() {\n  もどす a;\n}\n"
               "せいすう spoljasnja(せいすう a) {\n  もどす unutrasnja();\n}\n"
               "ひょうじ(spoljasnja(五));")
        self.assertEqual(izlaz(kod), ["1"])

    def test_funkcija_ne_vidi_promenljivu_iz_bloka_pozivaoca(self):
        kod = ("せいすう g = 一;\n"
               "せいすう f() {\n  もどす g;\n}\n"
               "{\n  せいすう g = 二;\n  ひょうじ(f());\n}")
        self.assertEqual(izlaz(kod), ["1"])

    def test_modos_iz_petlje_zavrsava_funkciju(self):
        kod = ("せいすう prvi() {\n"
               "  について (せいすう i = 〇; i < 十; i = i + 一) {\n"
               "    もし (i == 三) {\n      もどす i;\n    }\n"
               "  }\n"
               "  もどす -一;\n"
               "}\n"
               "ひょうじ(prvi());")
        self.assertEqual(izlaz(kod), ["3"])

    def test_modos_iz_ugnjezdjenog_bloka_preskace_ostatak_tela(self):
        kod = ('くう f() {\n  {\n    {\n      もどす;\n    }\n  }\n  ひょうじ("preskočeno");\n}\n'
               'f();\nひょうじ("kraj");')
        self.assertEqual(izlaz(kod), ["kraj"])

    def test_void_funkcija_sa_modos_bez_izraza(self):
        kod = ('くう f(せいすう n) {\n'
               '  もし (n > 〇) {\n    ひょうじ("ima");\n    もどす;\n  }\n'
               '  ひょうじ("nema");\n'
               '}\n'
               'f(一);\nf(〇);')
        self.assertEqual(izlaz(kod), ["ima", "nema"])

    def test_kraci_spoj_ne_zove_funkciju(self):
        kod = ('ぶーる stampaj() {\n  ひょうじ("zvana");\n  もどす ただしい;\n}\n'
               "ぶーる a = いつわり && stampaj();\n"
               "ぶーる b = ただしい || stampaj();\n"
               "ぶーる c = ただしい && stampaj();\n"
               "ひょうじ(a);\nひょうじ(b);\nひょうじ(c);")
        self.assertEqual(izlaz(kod), ["zvana", "いつわり", "ただしい", "ただしい"])

    def test_argumenti_se_racunaju_sleva_nadesno(self):
        kod = ('せいすう stampaj(せいすう vrednost) {\n  ひょうじ(vrednost);\n  もどす vrednost;\n}\n'
               "せいすう saberi(せいすう a, せいすう b) {\n  もどす a + b;\n}\n"
               "saberi(stampaj(一), stampaj(二));")
        self.assertEqual(izlaz(kod), ["1", "2"])


class TestRekurzije(unittest.TestCase):
    FAKTORIJEL = ("せいすう かいじょう(せいすう n) {\n"
                  "  もし (n <= 一) {\n    もどす 一;\n  }\n"
                  "  もどす n * かいじょう(n - 一);\n"
                  "}\n")
    BROJI = ("せいすう broji(せいすう n) {\n"
             "  もし (n == 〇) {\n    もどす 〇;\n  }\n"
             "  もどす broji(n - 一) + 一;\n"
             "}\n")
    # Cela funkcija je u jednom redu, da greška previše duboke rekurzije sigurno javlja taj red.
    BROJI_U_JEDNOM_REDU = ("せいすう broji(せいすう n) { もし (n == 〇) { もどす 〇; } "
                           "もどす broji(n - 一); }\n")

    def test_faktorijel(self):
        kod = self.FAKTORIJEL + "ひょうじ(かいじょう(五));\nひょうじ(かいじょう(十));"
        self.assertEqual(izlaz(kod), ["120", "3628800"])

    def test_fibonaci(self):
        kod = ("せいすう fib(せいすう n) {\n"
               "  もし (n < 二) {\n    もどす n;\n  }\n"
               "  もどす fib(n - 一) + fib(n - 二);\n"
               "}\n"
               "ひょうじ(fib(十));")
        self.assertEqual(izlaz(kod), ["55"])

    def test_uzajamna_rekurzija(self):
        kod = ("ぶーる paran(せいすう n) {\n"
               "  もし (n == 〇) {\n    もどす ただしい;\n  }\n"
               "  もどす neparan(n - 一);\n"
               "}\n"
               "ぶーる neparan(せいすう n) {\n"
               "  もし (n == 〇) {\n    もどす いつわり;\n  }\n"
               "  もどす paran(n - 一);\n"
               "}\n"
               "ぶーる p = paran(七);\nぶーる q = paran(十);\nひょうじ(p);\nひょうじ(q);")
        self.assertEqual(izlaz(kod), ["いつわり", "ただしい"])

    def test_dubina_500_prolazi(self):
        self.assertEqual(izlaz(self.BROJI + "ひょうじ(broji(五百));"), ["500"])

    def test_previse_duboka_rekurzija_je_greska(self):
        kod = ('ひょうじ("pre");\n' + self.BROJI_U_JEDNOM_REDU +
               "ひょうじ(broji(九万九千九百九十九));")
        poruka, redovi = greska_izvrsavanja(kod)
        self.assertIn("Previše duboka rekurzija (red 2)", poruka)
        self.assertEqual(redovi, ["pre"])

    def test_pythonov_limit_se_vraca_posle_izvrsavanja(self):
        # Limit se postavlja na poznatu vrednost, jer ga je neki raniji test možda već
        # promenio, pa bi poređenje sa vrednošću sa početka testa prolazilo i bez vraćanja.
        pocetno = sys.getrecursionlimit()
        sys.setrecursionlimit(1000)
        try:
            izvrsi_kod(self.BROJI_U_JEDNOM_REDU + "ひょうじ(broji(九万九千九百九十九));")
            self.assertEqual(sys.getrecursionlimit(), 1000)
            izvrsi_kod(self.BROJI_U_JEDNOM_REDU + "ひょうじ(broji(三));")
            self.assertEqual(sys.getrecursionlimit(), 1000)
        finally:
            sys.setrecursionlimit(pocetno)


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


class TestNisiUUslovu(unittest.TestCase):
    def test_nisi_kao_uslov_u_if(self):
        kod = 'ぶーる b = なし;\nもし (b) {\n  ひょうじ("ušao");\n}\nひょうじ("kraj");'
        poruka, redovi = greska_izvrsavanja(kod)
        self.assertIn("Uslov u naredbi 'もし' ima vrednost なし (red 2)", poruka)
        self.assertEqual(redovi, [])

    def test_nisi_kao_uslov_u_while(self):
        kod = ("ぶーる b = ただしい;\nせいすう i = 〇;\nするあいだ (b) {\n  ひょうじ(i);\n"
               "  i = i + 一;\n  もし (i == 二) {\n    b = なし;\n  }\n}")
        poruka, redovi = greska_izvrsavanja(kod)
        self.assertIn("Uslov u naredbi 'するあいだ' ima vrednost なし (red 3)", poruka)
        self.assertEqual(redovi, ["0", "1"])

    def test_nisi_kao_uslov_u_for(self):
        poruka, redovi = greska_izvrsavanja("ぶーる b = なし;\nについて (; b; ) {\n}")
        self.assertIn("Uslov u naredbi 'について' ima vrednost なし (red 2)", poruka)
        self.assertEqual(redovi, [])


class TestGresakaFunkcija(unittest.TestCase):
    def test_nedostajuci_modos(self):
        kod = ('せいすう f() {\n  ひょうじ("u f");\n}\n'
               'ひょうじ("pre");\nせいすう a = f();\nひょうじ(a);')
        poruka, redovi = greska_izvrsavanja(kod)
        self.assertIn("Funkcija 'f' se završila bez naredbe 'もどす' (red 1)", poruka)
        self.assertEqual(redovi, ["pre", "u f"])

    def test_nedostajuci_modos_samo_kad_se_taj_put_predje(self):
        kod = ("せいすう f(せいすう n) {\n  もし (n > 〇) {\n    もどす n;\n  }\n}\n"
               "ひょうじ(f(五));\nひょうじ(f(〇));")
        poruka, redovi = greska_izvrsavanja(kod)
        self.assertIn("Funkcija 'f' se završila bez naredbe 'もどす' (red 1)", poruka)
        self.assertEqual(redovi, ["5"])

    def test_greska_u_funkciji_javlja_red_u_funkciji(self):
        kod = ('くう podeli(せいすう a) {\n  ひょうじ(a / 〇);\n}\n'
               'ひょうじ("pre");\npodeli(五);')
        poruka, redovi = greska_izvrsavanja(kod)
        self.assertIn("Deljenje nulom (red 2)", poruka)
        self.assertEqual(redovi, ["pre"])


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
