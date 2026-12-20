import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cvorovi import (Assign, BinaryExpr, Block, CallExpr, ForStmt, FunctionDecl,  # noqa: E402
                     IfStmt, Literal, PrintStmt, Program, ReturnStmt, UnaryExpr,
                     VarDecl, Variable, WhileStmt)
from lexer import Lexer  # noqa: E402
from parser import GreskaSintaksneAnalize, Parser  # noqa: E402

# Deset primera iz Project.md, onako kako su tamo napisani.
PRIMERI = [
    'ひょうじ("こんにちは");',
    """せいすう x = 十;
じっすう y = 三.一四;
ぶーる b = ただしい;""",
    "せいすう z = x * 二 + 五;",
    """もし (x > 五) {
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
    """せいすう かいじょう(せいすう n) {
    もし (n <= 一) {
        もどす 一;
    }
    もどす n * かいじょう(n - 一);
}""",
    """せいすう rez = かいじょう(五);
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


def parsiraj(kod):
    return Parser().parse(Lexer().tokenize(kod))


class TestPrimera(unittest.TestCase):
    def test_svih_deset_primera_se_parsira(self):
        for broj, kod in enumerate(PRIMERI, start=1):
            with self.subTest(primer=broj):
                program = parsiraj(kod)
                self.assertIsInstance(program, Program)
                self.assertGreater(len(program.stavke), 0)

    def test_primer10_ima_funkciju_i_naredbe_na_vrhu(self):
        program = parsiraj(PRIMERI[9])
        self.assertIsInstance(program.stavke[0], FunctionDecl)
        self.assertIsInstance(program.stavke[1], VarDecl)
        self.assertIsInstance(program.stavke[2], ForStmt)


class TestOblikaStabla(unittest.TestCase):
    def test_mnozenje_je_dublje_od_sabiranja(self):
        # x * 二 + 五 je (x * 二) + 五, pa je koren plus a mnozenje levo
        program = parsiraj("せいすう z = x * 二 + 五;")
        izraz = program.stavke[0].inicijalizator
        self.assertIsInstance(izraz, BinaryExpr)
        self.assertEqual(izraz.operator, "+")
        self.assertIsInstance(izraz.levo, BinaryExpr)
        self.assertEqual(izraz.levo.operator, "*")
        self.assertEqual(izraz.levo.levo, Variable("x", 1))
        self.assertEqual(izraz.levo.desno, Literal("INT", 2, 1))
        self.assertEqual(izraz.desno, Literal("INT", 5, 1))

    def test_oduzimanje_je_levo_asocijativno(self):
        # oduzimanje ide sleva, pa je a oduzeto b oduzeto c isto što i (a oduzeto b) oduzeto c
        izraz = parsiraj("せいすう z = a - b - c;").stavke[0].inicijalizator
        self.assertEqual(izraz.operator, "-")
        self.assertEqual(izraz.levo.operator, "-")
        self.assertEqual(izraz.desno, Variable("c", 1))

    def test_zagrade_menjaju_prioritet(self):
        izraz = parsiraj("せいすう z = x * (二 + 五);").stavke[0].inicijalizator
        self.assertEqual(izraz.operator, "*")
        self.assertEqual(izraz.desno.operator, "+")

    def test_i_je_jace_od_ili(self):
        # logičko i je jače od logičkog ili, pa se prvo spajaju b i c
        izraz = parsiraj("ぶーる r = a || b && c;").stavke[0].inicijalizator
        self.assertEqual(izraz.operator, "||")
        self.assertEqual(izraz.desno.operator, "&&")

    def test_poredjenje_je_slabije_od_sabiranja(self):
        izraz = parsiraj("ぶーる r = a + 一 < b;").stavke[0].inicijalizator
        self.assertEqual(izraz.operator, "<")
        self.assertEqual(izraz.levo.operator, "+")

    def test_unarni_operatori(self):
        izraz = parsiraj("ぶーる r = !a;").stavke[0].inicijalizator
        self.assertEqual(izraz, UnaryExpr("!", Variable("a", 1), 1))
        izraz = parsiraj("せいすう r = - - 五;").stavke[0].inicijalizator
        self.assertEqual(izraz.operator, "-")
        self.assertEqual(izraz.operand.operator, "-")

    def test_literali(self):
        program = parsiraj('じっすう a = 三.一四;\nぶーる b = ただしい;\n'
                           'ぶーる c = いつわり;\nせいすう d = なし;\nもじ e = "x";')
        tipovi = [(s.inicijalizator.tip, s.inicijalizator.vrednost) for s in program.stavke]
        self.assertEqual(tipovi, [("FLOAT", 3.14), ("BOOL", True), ("BOOL", False),
                                  ("NULL", None), ("STRING", "x")])

    def test_if_ima_uslov_i_oba_bloka(self):
        program = parsiraj(PRIMERI[3])
        naredba = program.stavke[0]
        self.assertIsInstance(naredba, IfStmt)
        self.assertEqual(naredba.uslov.operator, ">")
        self.assertIsInstance(naredba.then_blok, Block)
        self.assertIsInstance(naredba.else_blok, Block)
        self.assertEqual(naredba.then_blok.naredbe[0], PrintStmt(Literal("STRING", "veće", 2), 2))
        self.assertEqual(naredba.else_blok.naredbe[0], PrintStmt(Literal("STRING", "manje", 4), 4))

    def test_if_bez_else_ima_else_blok_none(self):
        naredba = parsiraj("もし (a) { ひょうじ(a); }").stavke[0]
        self.assertIsNone(naredba.else_blok)

    def test_else_if_je_if_u_else_bloku(self):
        kod = ("もし (a) { ひょうじ(一); }\n"
               "でなければ もし (b) { ひょうじ(二); }\n"
               "でなければ { ひょうじ(三); }")
        spoljni = parsiraj(kod).stavke[0]
        self.assertIsInstance(spoljni.else_blok, Block)
        self.assertEqual(len(spoljni.else_blok.naredbe), 1)
        srednji = spoljni.else_blok.naredbe[0]
        self.assertIsInstance(srednji, IfStmt)
        self.assertEqual(srednji.uslov, Variable("b", 2))
        self.assertEqual(srednji.else_blok.naredbe[0], PrintStmt(Literal("INT", 3, 3), 3))

    def test_else_if_bez_poslednjeg_else(self):
        spoljni = parsiraj("もし (a) { } でなければ もし (b) { }").stavke[0]
        unutrasnji = spoljni.else_blok.naredbe[0]
        self.assertIsInstance(unutrasnji, IfStmt)
        self.assertIsNone(unutrasnji.else_blok)

    def test_while_ima_uslov_i_telo(self):
        naredba = parsiraj(PRIMERI[4]).stavke[1]
        self.assertIsInstance(naredba, WhileStmt)
        self.assertEqual(naredba.uslov.operator, "<")
        self.assertEqual(len(naredba.telo.naredbe), 2)
        self.assertIsInstance(naredba.telo.naredbe[1], Assign)

    def test_for_ima_sva_tri_dela(self):
        naredba = parsiraj(PRIMERI[5]).stavke[0]
        self.assertIsInstance(naredba, ForStmt)
        self.assertIsInstance(naredba.inicijalizacija, VarDecl)
        self.assertEqual(naredba.uslov.operator, "<")
        self.assertIsInstance(naredba.korak, Assign)

    def test_for_sa_praznim_delovima(self):
        naredba = parsiraj("について (;;) { }").stavke[0]
        self.assertIsNone(naredba.inicijalizacija)
        self.assertIsNone(naredba.uslov)
        self.assertIsNone(naredba.korak)

    def test_for_sa_dodelom_umesto_deklaracije(self):
        naredba = parsiraj("について (i = 〇; i < 五; i = i + 一) { }").stavke[0]
        self.assertIsInstance(naredba.inicijalizacija, Assign)

    def test_funkcija_sa_parametrima(self):
        funkcija = parsiraj(PRIMERI[9]).stavke[0]
        self.assertEqual(funkcija.povratni_tip, "INT")
        self.assertEqual(funkcija.ime, "saberi")
        self.assertEqual(funkcija.parametri, [("INT", "a"), ("INT", "b")])
        self.assertIsInstance(funkcija.telo.naredbe[0], ReturnStmt)

    def test_void_funkcija_bez_parametara(self):
        funkcija = parsiraj(PRIMERI[6]).stavke[0]
        self.assertEqual(funkcija.povratni_tip, "VOID")
        self.assertEqual(funkcija.parametri, [])

    def test_poziv_kao_samostalna_naredba(self):
        program = parsiraj("はろー();\nsaberi(一, 二);")
        self.assertEqual(program.stavke[0], CallExpr("はろー", [], 1))
        self.assertEqual(len(program.stavke[1].argumenti), 2)

    def test_rekurzivni_poziv_u_izrazu(self):
        povratak = parsiraj(PRIMERI[7]).stavke[0].telo.naredbe[1]
        self.assertEqual(povratak.izraz.operator, "*")
        self.assertIsInstance(povratak.izraz.desno, CallExpr)

    def test_return_bez_izraza(self):
        funkcija = parsiraj("くう f() { もどす; }").stavke[0]
        self.assertIsNone(funkcija.telo.naredbe[0].izraz)

    def test_samostalni_blok(self):
        program = parsiraj("{ せいすう a = 一; }")
        self.assertIsInstance(program.stavke[0], Block)

    def test_deklaracija_bez_inicijalizacije(self):
        naredba = parsiraj("せいすう a;").stavke[0]
        self.assertIsNone(naredba.inicijalizator)

    def test_redovi_u_cvorovima(self):
        program = parsiraj("せいすう a = 一;\n\nもし (a) {\n  ひょうじ(a);\n}")
        self.assertEqual(program.stavke[0].red, 1)
        self.assertEqual(program.stavke[1].red, 3)
        self.assertEqual(program.stavke[1].then_blok.naredbe[0].red, 4)

    def test_prazan_program(self):
        self.assertEqual(parsiraj("").stavke, [])


class TestGresaka(unittest.TestCase):
    def proveri_gresku(self, kod, deo_poruke, red):
        with self.assertRaises(GreskaSintaksneAnalize) as kontekst:
            parsiraj(kod)
        self.assertIn(deo_poruke, str(kontekst.exception))
        self.assertIn(f"(red {red})", str(kontekst.exception))

    def test_nedostaje_tacka_zarez(self):
        # greška se javlja u redu 1, gde ; stvarno fali, a ne u redu 2
        self.proveri_gresku("せいすう x = 五\nせいすう y = 二;",
                            "Očekivano ';', nađeno 'せいすう'", 1)

    def test_fali_zatvorena_zagrada_u_if(self):
        self.proveri_gresku("もし (x > 五 {\n}", "Očekivano ')', nađeno '{'", 1)

    def test_nema_izraza_posle_jednako(self):
        self.proveri_gresku("せいすう x = ;", "Očekivano izraz, nađeno ';'", 1)

    def test_nezatvorena_velika_zagrada(self):
        self.proveri_gresku("くう f() {\n  ひょうじ(x);\n",
                            "Očekivano '}', nađeno kraj fajla", 2)

    def test_dva_operatora_zaredom(self):
        self.proveri_gresku("せいすう x = 五 + * 三;", "Očekivano izraz, nađeno '*'", 1)

    def test_poziv_bez_zatvorene_zagrade(self):
        self.proveri_gresku("f(一, 二;", "Očekivano ')', nađeno ';'", 1)

    def test_naredba_koja_pocinje_neocekivanim_tokenom(self):
        self.proveri_gresku("せいすう a = 一;\n}", "Očekivano naredba, nađeno '}'", 2)

    def test_ime_bez_dodele_i_poziva(self):
        self.proveri_gresku("x;", "Očekivano '=' ili '(', nađeno ';'", 1)

    def test_deklaracija_bez_imena(self):
        self.proveri_gresku("せいすう = 五;", "Očekivano ime, nađeno '='", 1)

    def test_parametar_bez_tipa(self):
        self.proveri_gresku("くう f(a) { }", "Očekivano tip, nađeno 'a'", 1)

    def test_funkcija_unutar_bloka_nije_dozvoljena(self):
        self.proveri_gresku("{\n  くう f() { }\n}", "samo na vrhu programa", 2)

    def test_if_zahteva_blok(self):
        self.proveri_gresku("もし (a) ひょうじ(a);", "Očekivano '{', nađeno 'ひょうじ'", 1)

    def test_return_bez_tacke_zareza(self):
        self.proveri_gresku("くう f() {\n  もどす 一\n}", "Očekivano ';', nađeno '}'", 2)

    def test_prazne_zagrade_nisu_izraz(self):
        self.proveri_gresku("せいすう a = ();", "Očekivano izraz, nađeno ')'", 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
