import json
import sys
import unittest
from dataclasses import is_dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cvorovi  # noqa: E402
from izvoz import json_tekst, u_recnik  # noqa: E402
from lexer import Lexer  # noqa: E402
from parser import Parser  # noqa: E402
from semanticka import SemantickiAnalizator  # noqa: E402

# Program u kom se pojavljuje svaka vrsta čvora. Izvršava se samo analiza, ne i on.
PROGRAM_SA_SVIM_CVOROVIMA = """くう はろー() {
    ひょうじ("zdravo");
    もどす;
}

せいすう saberi(せいすう a, せいすう b) {
    もどす a + b;
}

せいすう n;
n = 五;
もし (n > 三 && !ただしい) {
    せいすう i = 〇;
} でなければ {
    ひょうじ(-n);
}
するあいだ (n < 十) {
    n = n + 一;
}
について (せいすう j = 〇; j < 二; j = j + 一) {
    ひょうじ(saberi(j, 三) < 五);
}
{
    じっすう p = 二.五;
    もじ c = "x";
    ぶーる b = なし == なし;
}
はろー();
"""


def stablo(kod):
    # Vraća AST koda posle semantičke analize, uz proveru da analiza nema grešaka.
    program = Parser().parse(Lexer().tokenize(kod))
    greske = SemantickiAnalizator().analiziraj(program)
    if greske:
        raise AssertionError(f"Kod je prijavio greške: {greske}")
    return program


def vrste(nesto):
    # Nazivi vrsta svih čvorova u izvezenom stablu, redom kojim se sreću.
    if isinstance(nesto, dict):
        return [nesto["vrsta"]] + vrste(list(nesto.values()))
    if isinstance(nesto, list):
        return [vrsta for element in nesto for vrsta in vrste(element)]
    return []


class TestIzvoza(unittest.TestCase):
    def test_prost_program_u_recnik(self):
        recnik = u_recnik(stablo("せいすう a = 十;"))
        self.assertEqual(recnik, {
            "vrsta": "Program",
            "stavke": [{
                "vrsta": "VarDecl",
                "tip": "INT",
                "ime": "a",
                "inicijalizator": {"vrsta": "Literal", "tip": "INT", "vrednost": 10, "red": 1},
                "red": 1,
            }],
            "red": 1,
        })

    def test_literali_svih_tipova(self):
        kod = ('ひょうじ(十);\nひょうじ(三.一四);\nひょうじ(ただしい);\n'
               'ひょうじ(いつわり);\nひょうじ(なし);')
        vrednosti = [stavka["izraz"]["vrednost"] for stavka in u_recnik(stablo(kod))["stavke"]]
        self.assertEqual(vrednosti, [10, 3.14, True, False, None])

    def test_funkcija_sa_parametrima(self):
        program = stablo("せいすう saberi(せいすう a, じっすう b) {\n    もどす a;\n}")
        funkcija = u_recnik(program)["stavke"][0]
        self.assertEqual(funkcija["vrsta"], "FunctionDecl")
        self.assertEqual(funkcija["povratni_tip"], "INT")
        self.assertEqual(funkcija["ime"], "saberi")
        self.assertEqual(funkcija["parametri"], [["INT", "a"], ["FLOAT", "b"]])
        self.assertEqual(funkcija["telo"]["vrsta"], "Block")

    def test_sve_vrste_cvorova_se_izvoze(self):
        # Svaka dataklasa iz cvorovi.py treba da se nađe u PROGRAM_SA_SVIM_CVOROVIMA.
        ocekivane = {naziv for naziv, klasa in vars(cvorovi).items() if is_dataclass(klasa)}
        self.assertEqual(set(vrste(u_recnik(stablo(PROGRAM_SA_SVIM_CVOROVIMA)))), ocekivane)

    def test_json_tekst_se_vraca_u_isti_recnik(self):
        program = stablo(PROGRAM_SA_SVIM_CVOROVIMA)
        self.assertEqual(json.loads(json_tekst(program)), u_recnik(program))

    def test_json_tekst_je_uvucen(self):
        tekst = json_tekst(stablo("せいすう a = 十;"))
        self.assertTrue(tekst.startswith('{\n  "vrsta": "Program",\n  "stavke": ['))

    def test_japanski_tekst_ostaje_kakav_je(self):
        tekst = json_tekst(stablo("せいすう かいじょう(せいすう n) {\n    もどす n;\n}"))
        self.assertIn("かいじょう", tekst)
        self.assertNotIn("\\u", tekst)

    def test_string_sa_posebnim_znakovima_se_vraca_isti(self):
        program = stablo('ひょうじ("a\\b <c> &d");')
        ucitan = json.loads(json_tekst(program))
        self.assertEqual(ucitan["stavke"][0]["izraz"]["vrednost"], "a\\b <c> &d")

    def test_tip_je_upisan_posle_analize(self):
        program = stablo("せいすう a = 一 + 二;")
        self.assertEqual(u_recnik(program)["stavke"][0]["inicijalizator"]["tip"], "INT")
        bez_analize = Parser().parse(Lexer().tokenize("せいすう a = 一 + 二;"))
        self.assertIsNone(u_recnik(bez_analize)["stavke"][0]["inicijalizator"]["tip"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
