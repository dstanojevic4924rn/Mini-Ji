from cvorovi import (Assign, BinaryExpr, Block, CallExpr, ForStmt, FunctionDecl,
                     IfStmt, Literal, PrintStmt, Program, ReturnStmt, UnaryExpr,
                     VarDecl, Variable, WhileStmt)
from tokeni import Vrsta

# Nazivi koji se koriste u poruci kad se očekuje vrsta tokena, a ne tačan tekst.
IMENA_VRSTA = {
    Vrsta.IDENTIFIKATOR: "ime",
    Vrsta.TIP: "tip",
    Vrsta.BROJ: "broj",
    Vrsta.STRING: "string",
}


class GreskaSintaksneAnalize(Exception):
    def __init__(self, poruka: str, red: int):
        super().__init__(f"{poruka} (red {red})")
        self.poruka = poruka
        self.red = red


def opisi_token(token) -> str:
    if token.vrsta == Vrsta.KRAJ:
        return "kraj fajla"
    return f"'{token.tekst}'"


class Parser:
    def __init__(self):
        self.tokeni = []
        self.pozicija = 0

    def parse(self, tokeni):
        self.tokeni = tokeni
        self.pozicija = 0
        return self.program()

    # Pomoćne metode za rad sa tokenima

    def trenutni(self):
        return self.tokeni[self.pozicija]

    def pogledaj(self, pomak: int):
        # Gleda unapred bez pomeranja. Ako nema toliko tokena, vraća poslednji (KRAJ).
        mesto = self.pozicija + pomak
        if mesto >= len(self.tokeni):
            mesto = len(self.tokeni) - 1
        return self.tokeni[mesto]

    def sledeci(self):
        # Vraća trenutni token i prelazi na sledeći. Kraj ulaza se ne preskače.
        token = self.tokeni[self.pozicija]
        if token.vrsta != Vrsta.KRAJ:
            self.pozicija += 1
        return token

    def proveri(self, vrsta, tekst=None) -> bool:
        token = self.trenutni()
        if token.vrsta != vrsta:
            return False
        return tekst is None or token.tekst == tekst

    def proveri_rec(self, naziv: str) -> bool:
        # Ključne reči se prepoznaju po neutralnom nazivu, npr. "IF" ili "RETURN".
        token = self.trenutni()
        return token.vrsta == Vrsta.KLJUCNA_REC and token.vrednost == naziv

    def proveri_operator(self, operatori) -> bool:
        token = self.trenutni()
        return token.vrsta == Vrsta.OPERATOR and token.tekst in operatori

    def prihvati(self, vrsta, tekst=None) -> bool:
        if self.proveri(vrsta, tekst):
            self.sledeci()
            return True
        return False

    def ocekuj(self, vrsta, tekst=None):
        if self.proveri(vrsta, tekst):
            return self.sledeci()
        if tekst is not None:
            self.greska(f"'{tekst}'", self.red_ispustenog())
        self.greska(IMENA_VRSTA[vrsta], self.red_ispustenog())

    def red_ispustenog(self) -> int:
        # Kad nešto fali (npr. tačka zarez) a nađeni token je u novom redu, ispuštena
        # stvar je najverovatnije na kraju prethodnog reda, pa javljamo taj red.
        token = self.trenutni()
        if self.pozicija > 0:
            prethodni = self.tokeni[self.pozicija - 1]
            if prethodni.red < token.red:
                return prethodni.red
        return token.red

    def greska(self, ocekivano: str, red: int):
        nadjeno = opisi_token(self.trenutni())
        raise GreskaSintaksneAnalize(
            f"Očekivano {ocekivano}, nađeno {nadjeno}", red)

    # Program i funkcije

    def program(self):
        stavke = []
        while not self.proveri(Vrsta.KRAJ):
            if self.je_funkcija():
                stavke.append(self.funkcija())
            else:
                stavke.append(self.naredba())
        return Program(stavke, 1)

    def je_funkcija(self) -> bool:
        # Funkcija počinje sa: tip, ime, otvorena zagrada.
        drugi = self.pogledaj(1)
        treci = self.pogledaj(2)
        return (self.proveri(Vrsta.TIP)
                and drugi.vrsta == Vrsta.IDENTIFIKATOR
                and treci.vrsta == Vrsta.SEPARATOR and treci.tekst == "(")

    def funkcija(self):
        tip = self.ocekuj(Vrsta.TIP)
        ime = self.ocekuj(Vrsta.IDENTIFIKATOR)
        self.ocekuj(Vrsta.SEPARATOR, "(")
        parametri = self.parametri()
        self.ocekuj(Vrsta.SEPARATOR, ")")
        telo = self.blok()
        return FunctionDecl(tip.vrednost, ime.tekst, parametri, telo, tip.red)

    def parametri(self):
        parametri = []
        if self.proveri(Vrsta.SEPARATOR, ")"):
            return parametri
        parametri.append(self.parametar())
        while self.prihvati(Vrsta.SEPARATOR, ","):
            parametri.append(self.parametar())
        return parametri

    def parametar(self):
        tip = self.ocekuj(Vrsta.TIP)
        ime = self.ocekuj(Vrsta.IDENTIFIKATOR)
        return (tip.vrednost, ime.tekst)

    # Blok i naredbe

    def blok(self):
        otvorena = self.ocekuj(Vrsta.SEPARATOR, "{")
        naredbe = []
        while not self.proveri(Vrsta.SEPARATOR, "}") and not self.proveri(Vrsta.KRAJ):
            naredbe.append(self.naredba())
        self.ocekuj(Vrsta.SEPARATOR, "}")
        return Block(naredbe, otvorena.red)

    def naredba(self):
        token = self.trenutni()
        if token.vrsta == Vrsta.TIP:
            deklaracija = self.deklaracija()
            self.ocekuj(Vrsta.SEPARATOR, ";")
            return deklaracija
        if token.vrsta == Vrsta.IDENTIFIKATOR:
            return self.naredba_sa_imenom()
        if self.proveri_rec("IF"):
            return self.if_naredba()
        if self.proveri_rec("WHILE"):
            return self.while_naredba()
        if self.proveri_rec("FOR"):
            return self.for_naredba()
        if self.proveri_rec("PRINT"):
            return self.print_naredba()
        if self.proveri_rec("RETURN"):
            return self.return_naredba()
        if self.proveri(Vrsta.SEPARATOR, "{"):
            return self.blok()
        self.greska("naredba", self.trenutni().red)

    def deklaracija(self):
        # Deklaracija bez tačke zareza, jer je koristi i petlja for.
        tip = self.ocekuj(Vrsta.TIP)
        ime = self.ocekuj(Vrsta.IDENTIFIKATOR)
        if self.proveri(Vrsta.SEPARATOR, "("):
            raise GreskaSintaksneAnalize(
                "Funkcija se može deklarisati samo na vrhu programa", ime.red)
        inicijalizator = None
        if self.prihvati(Vrsta.OPERATOR, "="):
            inicijalizator = self.izraz()
        return VarDecl(tip.vrednost, ime.tekst, inicijalizator, tip.red)

    def dodela(self):
        # Dodela bez tačke zareza, jer je koristi i petlja for.
        ime = self.ocekuj(Vrsta.IDENTIFIKATOR)
        self.ocekuj(Vrsta.OPERATOR, "=")
        vrednost = self.izraz()
        return Assign(ime.tekst, vrednost, ime.red)

    def naredba_sa_imenom(self):
        # Naredba koja počinje imenom je ili dodela ili poziv funkcije.
        sledeci = self.pogledaj(1)
        if sledeci.vrsta == Vrsta.SEPARATOR and sledeci.tekst == "(":
            poziv = self.poziv()
            self.ocekuj(Vrsta.SEPARATOR, ";")
            return poziv
        if sledeci.vrsta == Vrsta.OPERATOR and sledeci.tekst == "=":
            dodela = self.dodela()
            self.ocekuj(Vrsta.SEPARATOR, ";")
            return dodela
        self.sledeci()
        self.greska("'=' ili '('", self.trenutni().red)

    def if_naredba(self):
        ako = self.sledeci()
        self.ocekuj(Vrsta.SEPARATOR, "(")
        uslov = self.izraz()
        self.ocekuj(Vrsta.SEPARATOR, ")")
        then_blok = self.blok()
        else_blok = None
        if self.proveri_rec("ELSE"):
            self.sledeci()
            if self.proveri_rec("IF"):
                # else if: ugnježdeni if se pakuje u blok, pa AST ostaje isti
                ugnjezdeni = self.if_naredba()
                else_blok = Block([ugnjezdeni], ugnjezdeni.red)
            else:
                else_blok = self.blok()
        return IfStmt(uslov, then_blok, else_blok, ako.red)

    def while_naredba(self):
        dok = self.sledeci()
        self.ocekuj(Vrsta.SEPARATOR, "(")
        uslov = self.izraz()
        self.ocekuj(Vrsta.SEPARATOR, ")")
        telo = self.blok()
        return WhileStmt(uslov, telo, dok.red)

    def for_naredba(self):
        za = self.sledeci()
        self.ocekuj(Vrsta.SEPARATOR, "(")
        inicijalizacija = None
        if self.proveri(Vrsta.TIP):
            inicijalizacija = self.deklaracija()
        elif self.proveri(Vrsta.IDENTIFIKATOR):
            inicijalizacija = self.dodela()
        self.ocekuj(Vrsta.SEPARATOR, ";")
        uslov = None
        if not self.proveri(Vrsta.SEPARATOR, ";"):
            uslov = self.izraz()
        self.ocekuj(Vrsta.SEPARATOR, ";")
        korak = None
        if self.proveri(Vrsta.IDENTIFIKATOR):
            korak = self.dodela()
        self.ocekuj(Vrsta.SEPARATOR, ")")
        telo = self.blok()
        return ForStmt(inicijalizacija, uslov, korak, telo, za.red)

    def print_naredba(self):
        ispis = self.sledeci()
        self.ocekuj(Vrsta.SEPARATOR, "(")
        izraz = self.izraz()
        self.ocekuj(Vrsta.SEPARATOR, ")")
        self.ocekuj(Vrsta.SEPARATOR, ";")
        return PrintStmt(izraz, ispis.red)

    def return_naredba(self):
        vrati = self.sledeci()
        izraz = None
        if not self.proveri(Vrsta.SEPARATOR, ";"):
            izraz = self.izraz()
        self.ocekuj(Vrsta.SEPARATOR, ";")
        return ReturnStmt(izraz, vrati.red)

    def poziv(self):
        ime = self.ocekuj(Vrsta.IDENTIFIKATOR)
        self.ocekuj(Vrsta.SEPARATOR, "(")
        argumenti = []
        if not self.proveri(Vrsta.SEPARATOR, ")"):
            argumenti.append(self.izraz())
            while self.prihvati(Vrsta.SEPARATOR, ","):
                argumenti.append(self.izraz())
        self.ocekuj(Vrsta.SEPARATOR, ")")
        return CallExpr(ime.tekst, argumenti, ime.red)

    # Izrazi, od najslabijeg do najjačeg prioriteta

    def izraz(self):
        return self.logicko_ili()

    def logicko_ili(self):
        levo = self.logicko_i()
        while self.proveri_operator(("||",)):
            operator = self.sledeci()
            desno = self.logicko_i()
            levo = BinaryExpr(operator.tekst, levo, desno, operator.red)
        return levo

    def logicko_i(self):
        levo = self.poredjenje()
        while self.proveri_operator(("&&",)):
            operator = self.sledeci()
            desno = self.poredjenje()
            levo = BinaryExpr(operator.tekst, levo, desno, operator.red)
        return levo

    def poredjenje(self):
        levo = self.sabiranje()
        while self.proveri_operator(("==", "!=", "<", ">", "<=", ">=")):
            operator = self.sledeci()
            desno = self.sabiranje()
            levo = BinaryExpr(operator.tekst, levo, desno, operator.red)
        return levo

    def sabiranje(self):
        levo = self.mnozenje()
        while self.proveri_operator(("+", "-")):
            operator = self.sledeci()
            desno = self.mnozenje()
            levo = BinaryExpr(operator.tekst, levo, desno, operator.red)
        return levo

    def mnozenje(self):
        levo = self.unarni()
        while self.proveri_operator(("*", "/")):
            operator = self.sledeci()
            desno = self.unarni()
            levo = BinaryExpr(operator.tekst, levo, desno, operator.red)
        return levo

    def unarni(self):
        if self.proveri_operator(("-", "!")):
            operator = self.sledeci()
            operand = self.unarni()
            return UnaryExpr(operator.tekst, operand, operator.red)
        return self.primarni()

    def primarni(self):
        token = self.trenutni()
        if token.vrsta == Vrsta.BROJ:
            self.sledeci()
            if isinstance(token.vrednost, int):
                return Literal("INT", token.vrednost, token.red)
            return Literal("FLOAT", token.vrednost, token.red)
        if token.vrsta == Vrsta.STRING:
            self.sledeci()
            return Literal("STRING", token.vrednost, token.red)
        if self.proveri_rec("TRUE"):
            self.sledeci()
            return Literal("BOOL", True, token.red)
        if self.proveri_rec("FALSE"):
            self.sledeci()
            return Literal("BOOL", False, token.red)
        if self.proveri_rec("NULL"):
            self.sledeci()
            return Literal("NULL", None, token.red)
        if token.vrsta == Vrsta.IDENTIFIKATOR:
            sledeci = self.pogledaj(1)
            if sledeci.vrsta == Vrsta.SEPARATOR and sledeci.tekst == "(":
                return self.poziv()
            self.sledeci()
            return Variable(token.tekst, token.red)
        if self.proveri(Vrsta.SEPARATOR, "("):
            self.sledeci()
            izraz = self.izraz()
            self.ocekuj(Vrsta.SEPARATOR, ")")
            return izraz
        self.greska("izraz", self.trenutni().red)
