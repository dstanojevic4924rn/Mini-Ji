from dataclasses import dataclass

from cvorovi import (Assign, BinaryExpr, Block, CallExpr, ForStmt, FunctionDecl,
                     IfStmt, Literal, PrintStmt, Program, ReturnStmt, UnaryExpr,
                     VarDecl, Variable, WhileStmt)

BROJEVI = ("INT", "FLOAT")
LOGICKI = ("BOOL",)

# Tip izraza koji je već prijavljen kao greška. Služi da se ista greška ne ponavlja
# na svakom izrazu koji je okružuje.
GRESKA = "GRESKA"

# Čvorovi u koje se upisuje izračunati tip. Literal ga već ima od parsera.
IZRAZI_SA_TIPOM = (BinaryExpr, UnaryExpr, Variable, CallExpr)


@dataclass
class SemantickaGreska:
    poruka: str
    red: int

    def __str__(self) -> str:
        return f"{self.poruka} (red {self.red})"


def red_greske(greska):
    return greska.red


class SemantickiAnalizator:
    def __init__(self):
        self.slojevi = []           # stek rečnika, poslednji je trenutni blok
        self.greske = []
        self.povratni_tip = None    # povratni tip funkcije čije se telo proverava
        # Za svaki tip čvora jedna metoda koja ga obrađuje.
        self.metode = {
            Program: self.poseti_program,
            FunctionDecl: self.poseti_funkciju,
            VarDecl: self.poseti_deklaraciju,
            Assign: self.poseti_dodelu,
            IfStmt: self.poseti_if,
            WhileStmt: self.poseti_while,
            ForStmt: self.poseti_for,
            PrintStmt: self.poseti_print,
            ReturnStmt: self.poseti_return,
            Block: self.poseti_blok,
            BinaryExpr: self.poseti_binarni,
            UnaryExpr: self.poseti_unarni,
            Literal: self.poseti_literal,
            Variable: self.poseti_promenljivu,
            CallExpr: self.poseti_poziv,
        }

    def analiziraj(self, program):
        self.slojevi = [{}]
        self.greske = []
        self.povratni_tip = None
        self.poseti(program)
        self.greske.sort(key=red_greske)
        return self.greske

    def poseti(self, cvor):
        tip = self.metode[type(cvor)](cvor)
        if type(cvor) in IZRAZI_SA_TIPOM:
            cvor.tip = tip
        return tip

    # Pomoćne metode

    def prijavi(self, poruka: str, red: int):
        self.greske.append(SemantickaGreska(poruka, red))

    def novi_sloj(self):
        self.slojevi.append({})

    def skini_sloj(self):
        self.slojevi.pop()

    def nadji(self, ime: str):
        # Traži ime od najdubljeg sloja ka globalnom. Vraća None ako ga nema.
        for sloj in reversed(self.slojevi):
            if ime in sloj:
                return sloj[ime]
        return None

    def deklarisi(self, ime: str, simbol, red: int):
        if ime in self.slojevi[-1]:
            self.prijavi(f"Ime '{ime}' je već deklarisano u ovom bloku", red)
            return
        self.slojevi[-1][ime] = simbol

    def moze_dodela(self, ciljni: str, izvorni: str) -> bool:
        # Pravila za deklaraciju sa vrednošću i za dodelu.
        if ciljni == GRESKA or izvorni == GRESKA:
            return True
        if ciljni == izvorni:
            return True
        if ciljni == "FLOAT" and izvorni == "INT":
            return True
        if izvorni == "NULL":
            return True
        if ciljni == "CHAR" and izvorni == "STRING":
            return True
        return False

    def moze_proslediti(self, ciljni: str, izvorni: str) -> bool:
        # Pravila za argumente funkcije i za vrednost iza もどす.
        if ciljni == GRESKA or izvorni == GRESKA:
            return True
        if ciljni == izvorni:
            return True
        if izvorni == "NULL":
            return True
        return ciljni == "FLOAT" and izvorni == "INT"

    def proveri_dodelu(self, ime, ciljni_tip, tip_vrednosti, vrednost, red):
        if not self.moze_dodela(ciljni_tip, tip_vrednosti):
            self.prijavi(f"Vrednost tipa {tip_vrednosti} ne može se dodeliti "
                         f"promenljivoj '{ime}' tipa {ciljni_tip}", red)
        elif ciljni_tip == "CHAR" and tip_vrednosti == "STRING":
            # Jedini izraz tipa STRING je string literal, pa on sigurno ima vrednost.
            if len(vrednost.vrednost) != 1:
                self.prijavi(f"Tip CHAR mora biti string od tačno jednog znaka, "
                             f"a dat je string dužine {len(vrednost.vrednost)}", red)

    def proveri_uslov(self, uslov, naziv: str, red: int):
        tip = self.poseti(uslov)
        if tip != "BOOL" and tip != GRESKA:
            self.prijavi(f"Uslov u naredbi '{naziv}' mora biti tipa BOOL, a nađen je {tip}", red)

    def proveri_operande(self, binarni, levo, desno, dozvoljeni) -> bool:
        # Prijavljuje prvi operand koji nije dozvoljenog tipa, jedna poruka po operatoru.
        # Vraća True samo ako su oba operanda u redu.
        sve_u_redu = True
        for tip in (levo, desno):
            if tip == GRESKA:
                sve_u_redu = False
            elif tip not in dozvoljeni:
                ocekivano = " ili ".join(dozvoljeni)
                self.prijavi(f"Operator '{binarni.operator}' ne radi sa tipom {tip}, "
                             f"očekivano je {ocekivano}", binarni.red)
                sve_u_redu = False
                break
        return sve_u_redu

    # Program, funkcije i naredbe

    def poseti_program(self, program):
        # Prvi prolaz: sve funkcije u tabelu, da mogu da se pozivaju bez obzira na redosled.
        for stavka in program.stavke:
            if isinstance(stavka, FunctionDecl):
                self.registruj_funkciju(stavka)
        # Drugi prolaz: provera tela funkcija i naredbi, redom kojim stoje u fajlu.
        for stavka in program.stavke:
            self.poseti(stavka)

    def registruj_funkciju(self, funkcija):
        tipovi_parametara = []
        for tip, ime in funkcija.parametri:
            tipovi_parametara.append(tip)
        simbol = {"vrsta": "funkcija", "tip": funkcija.povratni_tip,
                  "parametri": tipovi_parametara}
        self.deklarisi(funkcija.ime, simbol, funkcija.red)

    def poseti_funkciju(self, funkcija):
        self.povratni_tip = funkcija.povratni_tip
        # Parametri i lokalne promenljive dele isti sloj, pa telo ne dobija svoj.
        self.novi_sloj()
        for tip, ime in funkcija.parametri:
            if tip == "VOID":
                self.prijavi(f"Parametar '{ime}' ne može biti tipa VOID", funkcija.red)
                tip = GRESKA
            self.deklarisi(ime, {"vrsta": "promenljiva", "tip": tip}, funkcija.red)
        for naredba in funkcija.telo.naredbe:
            self.poseti(naredba)
        self.skini_sloj()
        self.povratni_tip = None

    def poseti_deklaraciju(self, deklaracija):
        # Inicijalizator se proverava pre deklaracije, pa promenljiva ne vidi samu sebe.
        tip_vrednosti = None
        if deklaracija.inicijalizator is not None:
            tip_vrednosti = self.poseti(deklaracija.inicijalizator)
        tip = deklaracija.tip
        if tip == "VOID":
            self.prijavi(f"Promenljiva '{deklaracija.ime}' ne može biti tipa VOID",
                         deklaracija.red)
            tip = GRESKA
        self.deklarisi(deklaracija.ime, {"vrsta": "promenljiva", "tip": tip}, deklaracija.red)
        if tip_vrednosti is not None:
            self.proveri_dodelu(deklaracija.ime, tip, tip_vrednosti,
                                deklaracija.inicijalizator, deklaracija.red)

    def poseti_dodelu(self, dodela):
        tip_vrednosti = self.poseti(dodela.vrednost)
        simbol = self.nadji(dodela.ime)
        if simbol is None:
            self.prijavi(f"Promenljiva '{dodela.ime}' nije deklarisana", dodela.red)
        elif simbol["vrsta"] == "funkcija":
            self.prijavi(f"'{dodela.ime}' je funkcija, a ne promenljiva", dodela.red)
        else:
            self.proveri_dodelu(dodela.ime, simbol["tip"], tip_vrednosti,
                                dodela.vrednost, dodela.red)

    def poseti_if(self, naredba):
        self.proveri_uslov(naredba.uslov, "もし", naredba.red)
        self.poseti(naredba.then_blok)
        if naredba.else_blok is not None:
            self.poseti(naredba.else_blok)

    def poseti_while(self, naredba):
        self.proveri_uslov(naredba.uslov, "するあいだ", naredba.red)
        self.poseti(naredba.telo)

    def poseti_for(self, naredba):
        # Promenljiva iz petlje živi u svom sloju, pa nije vidljiva posle petlje.
        self.novi_sloj()
        if naredba.inicijalizacija is not None:
            self.poseti(naredba.inicijalizacija)
        if naredba.uslov is not None:
            self.proveri_uslov(naredba.uslov, "について", naredba.red)
        if naredba.korak is not None:
            self.poseti(naredba.korak)
        self.poseti(naredba.telo)
        self.skini_sloj()

    def poseti_print(self, naredba):
        tip = self.poseti(naredba.izraz)
        if tip == "VOID":
            self.prijavi("Poziv funkcije tipa VOID nema vrednost koja bi se ispisala",
                         naredba.red)

    def poseti_return(self, naredba):
        tip = None
        if naredba.izraz is not None:
            tip = self.poseti(naredba.izraz)
        if self.povratni_tip is None:
            self.prijavi("Naredba 'もどす' može se koristiti samo unutar funkcije", naredba.red)
        elif self.povratni_tip == "VOID":
            if tip is not None:
                self.prijavi("Funkcija tipa VOID ne sme da vrati vrednost", naredba.red)
        elif tip is None:
            self.prijavi(f"Funkcija mora da vrati vrednost tipa {self.povratni_tip}, "
                         f"a 'もどす' nema izraz", naredba.red)
        elif not self.moze_proslediti(self.povratni_tip, tip):
            self.prijavi(f"Funkcija mora da vrati {self.povratni_tip}, "
                         f"a 'もどす' vraća {tip}", naredba.red)

    def poseti_blok(self, blok):
        self.novi_sloj()
        for naredba in blok.naredbe:
            self.poseti(naredba)
        self.skini_sloj()

    # Izrazi, svaki vraća tip izraza

    def poseti_binarni(self, izraz):
        levo = self.poseti(izraz.levo)
        desno = self.poseti(izraz.desno)
        operator = izraz.operator
        if operator in ("+", "-", "*", "/"):
            if not self.proveri_operande(izraz, levo, desno, BROJEVI):
                return GRESKA
            if levo == "FLOAT" or desno == "FLOAT":
                return "FLOAT"
            return "INT"
        if operator in ("<", ">", "<=", ">="):
            self.proveri_operande(izraz, levo, desno, BROJEVI)
            return "BOOL"
        if operator in ("&&", "||"):
            self.proveri_operande(izraz, levo, desno, LOGICKI)
            return "BOOL"
        # Ostaju == i != koji rade na dva broja, na dva BOOL ili sa なし na jednoj strani.
        if levo != GRESKA and desno != GRESKA:
            dva_broja = levo in BROJEVI and desno in BROJEVI
            dva_bool = levo == "BOOL" and desno == "BOOL"
            sa_null = ((levo == "NULL" or desno == "NULL")
                       and levo != "VOID" and desno != "VOID")
            if not dva_broja and not dva_bool and not sa_null:
                self.prijavi(f"Operator '{operator}' ne može da poredi tipove "
                             f"{levo} i {desno}", izraz.red)
        return "BOOL"

    def poseti_unarni(self, izraz):
        tip = self.poseti(izraz.operand)
        if tip == GRESKA:
            return GRESKA
        if izraz.operator == "-":
            if tip in BROJEVI:
                return tip
            self.prijavi(f"Unarni '-' ne radi sa tipom {tip}, očekivano je INT ili FLOAT",
                         izraz.red)
            return GRESKA
        if tip == "BOOL":
            return "BOOL"
        self.prijavi(f"Operator '!' ne radi sa tipom {tip}, očekivano je BOOL", izraz.red)
        return GRESKA

    def poseti_literal(self, literal):
        return literal.tip

    def poseti_promenljivu(self, promenljiva):
        simbol = self.nadji(promenljiva.ime)
        if simbol is None:
            self.prijavi(f"Promenljiva '{promenljiva.ime}' nije deklarisana", promenljiva.red)
            return GRESKA
        if simbol["vrsta"] == "funkcija":
            self.prijavi(f"'{promenljiva.ime}' je funkcija, a ne promenljiva", promenljiva.red)
            return GRESKA
        return simbol["tip"]

    def poseti_poziv(self, poziv):
        tipovi = []
        for argument in poziv.argumenti:
            tipovi.append(self.poseti(argument))
        simbol = self.nadji(poziv.ime)
        if simbol is None:
            self.prijavi(f"Funkcija '{poziv.ime}' nije deklarisana", poziv.red)
            return GRESKA
        if simbol["vrsta"] != "funkcija":
            self.prijavi(f"'{poziv.ime}' nije funkcija, pa se ne može pozvati", poziv.red)
            return GRESKA
        ocekivani = simbol["parametri"]
        if len(ocekivani) != len(tipovi):
            self.prijavi(f"Funkcija '{poziv.ime}' očekuje {len(ocekivani)} argumenata, "
                         f"a dato je {len(tipovi)}", poziv.red)
        else:
            for broj in range(len(tipovi)):
                if not self.moze_proslediti(ocekivani[broj], tipovi[broj]):
                    self.prijavi(f"Argument {broj + 1} funkcije '{poziv.ime}': "
                                 f"očekivan tip {ocekivani[broj]}, a dat je {tipovi[broj]}",
                                 poziv.red)
        return simbol["tip"]
