from cvorovi import (Assign, BinaryExpr, Block, CallExpr, ForStmt, IfStmt, Literal,
                     PrintStmt, UnaryExpr, VarDecl, Variable, WhileStmt)

# Interpreter radi nad stablom posle semantičke analize, pa računa na to da su imena
# deklarisana i da se tipovi poklapaju. Tip izraza čita iz polja tip, koje je upisala
# semantička analiza.
# Vrednosti su Pythonovi int, float, bool i str, a なし je None.

# Izrazi čije polje tip popunjava semantička analiza. Literal ga već ima od parsera.
IZRAZI_SA_TIPOM = (BinaryExpr, UnaryExpr, Variable, CallExpr)

# Vrednost promenljive koja je deklarisana, a nema inicijalizator. Poseban objekat,
# da se ne pobrka ni sa jednom pravom vrednošću.
BEZ_VREDNOSTI = object()


class GreskaIzvrsavanja(Exception):
    def __init__(self, poruka: str, red: int):
        super().__init__(f"{poruka} (red {red})")
        self.poruka = poruka
        self.red = red


def formatiraj(vrednost):
    # Pretvara vrednost u tekst koji ispisuje ひょうじ.
    if vrednost is True:
        return "ただしい"
    if vrednost is False:
        return "いつわり"
    if vrednost is None:
        return "なし"
    return str(vrednost)


class Interpreter:
    def __init__(self):
        self.slojevi = []       # stek rečnika ime -> vrednost, poslednji je trenutni blok
        self.izlaz = []         # redovi koje je ispisao ひょうじ
        # Za svaki tip čvora jedna metoda koja ga obrađuje.
        self.metode = {
            VarDecl: self.izvrsi_deklaraciju,
            Assign: self.izvrsi_dodelu,
            IfStmt: self.izvrsi_if,
            WhileStmt: self.izvrsi_while,
            ForStmt: self.izvrsi_for,
            Block: self.izvrsi_blok,
            PrintStmt: self.izvrsi_print,
            BinaryExpr: self.izvrsi_binarni,
            UnaryExpr: self.izvrsi_unarni,
            Literal: self.izvrsi_literal,
            Variable: self.izvrsi_promenljivu,
        }

    def izvrsi(self, program):
        # Izvršava program i vraća listu štampanih redova. Lista ostaje i u polju izlaz,
        # pa se vidi šta je odštampano i kad izvršavanje padne.
        self.slojevi = [{}]
        self.izlaz = []
        for stavka in program.stavke:
            self.izvrsi_cvor(stavka)
        return self.izlaz

    def izvrsi_cvor(self, cvor):
        # Zove metodu za dati čvor. Za izraze vraća vrednost izraza.
        vrednost = self.metode[type(cvor)](cvor)
        # int dodeljen float promenljivoj je od čitanja float, kao i njen statički tip.
        if type(cvor) in IZRAZI_SA_TIPOM and cvor.tip == "FLOAT" and type(vrednost) is int:
            return float(vrednost)
        return vrednost

    # Pomoćne metode

    def novi_sloj(self):
        self.slojevi.append({})

    def skini_sloj(self):
        self.slojevi.pop()

    def nadji_sloj(self, ime: str):
        # Traži sloj u kom je ime deklarisano, od najdubljeg ka globalnom.
        # Semantička analiza je već proverila da je ime deklarisano.
        for sloj in reversed(self.slojevi):
            if ime in sloj:
                return sloj

    def proveri_operand(self, vrednost, izraz):
        # Semantička analiza dozvoljava da なし završi u promenljivoj bilo kog tipa,
        # pa se ovde proverava da takva vrednost ne uđe u računanje.
        if vrednost is None:
            raise GreskaIzvrsavanja(
                f"Operator '{izraz.operator}' ne radi sa vrednošću なし", izraz.red)

    def proveri_uslov(self, uslov, naziv: str, red: int):
        # Računa uslov naredbe i vraća True ili False. Vrednost なし ne može da odluči
        # grananje, isto kao što semantička analiza ne dozvoljava なし za uslov.
        vrednost = self.izvrsi_cvor(uslov)
        if vrednost is None:
            raise GreskaIzvrsavanja(f"Uslov u naredbi '{naziv}' ima vrednost なし", red)
        return vrednost

    # Naredbe

    def izvrsi_deklaraciju(self, deklaracija):
        vrednost = BEZ_VREDNOSTI
        if deklaracija.inicijalizator is not None:
            vrednost = self.izvrsi_cvor(deklaracija.inicijalizator)
        self.slojevi[-1][deklaracija.ime] = vrednost

    def izvrsi_dodelu(self, dodela):
        vrednost = self.izvrsi_cvor(dodela.vrednost)
        # Menja se sloj u kom je ime deklarisano, a ne uvek najdublji.
        self.nadji_sloj(dodela.ime)[dodela.ime] = vrednost

    def izvrsi_if(self, naredba):
        if self.proveri_uslov(naredba.uslov, "もし", naredba.red):
            self.izvrsi_cvor(naredba.then_blok)
        elif naredba.else_blok is not None:
            self.izvrsi_cvor(naredba.else_blok)

    def izvrsi_while(self, naredba):
        while self.proveri_uslov(naredba.uslov, "するあいだ", naredba.red):
            self.izvrsi_cvor(naredba.telo)

    def izvrsi_for(self, naredba):
        # Promenljiva iz zaglavlja živi u svom sloju. Telo je blok, pa u svakoj iteraciji
        # dobija nov sloj, kao i svaki blok.
        self.novi_sloj()
        if naredba.inicijalizacija is not None:
            self.izvrsi_cvor(naredba.inicijalizacija)
        while naredba.uslov is None or self.proveri_uslov(naredba.uslov, "について", naredba.red):
            self.izvrsi_cvor(naredba.telo)
            if naredba.korak is not None:
                self.izvrsi_cvor(naredba.korak)
        self.skini_sloj()

    def izvrsi_blok(self, blok):
        self.novi_sloj()
        for naredba in blok.naredbe:
            self.izvrsi_cvor(naredba)
        self.skini_sloj()

    def izvrsi_print(self, naredba):
        self.izlaz.append(formatiraj(self.izvrsi_cvor(naredba.izraz)))

    # Izrazi, svaki vraća vrednost

    def izvrsi_binarni(self, izraz):
        # Levi operand se računa pre desnog, osim u logičkim izrazima sa kraćim spojem.
        operator = izraz.operator
        levo = self.izvrsi_cvor(izraz.levo)
        if operator in ("&&", "||"):
            return self.izvrsi_logicki(izraz, levo)
        desno = self.izvrsi_cvor(izraz.desno)
        if operator == "==":
            # なし sme da stoji sa jedne strane jednakosti, pa se operandi ne proveravaju.
            return levo == desno
        if operator == "!=":
            return levo != desno
        self.proveri_operand(levo, izraz)
        self.proveri_operand(desno, izraz)
        if operator == "+":
            return levo + desno
        if operator == "-":
            return levo - desno
        if operator == "*":
            return levo * desno
        if operator == "/":
            return self.podeli(izraz, levo, desno)
        if operator == "<":
            return levo < desno
        if operator == ">":
            return levo > desno
        if operator == "<=":
            return levo <= desno
        return levo >= desno

    def izvrsi_logicki(self, izraz, levo):
        # Kraći spoj kao u C-u: desni operand se ne računa kad levi već odlučuje rezultat.
        self.proveri_operand(levo, izraz)
        if izraz.operator == "&&" and not levo:
            return levo
        if izraz.operator == "||" and levo:
            return levo
        desno = self.izvrsi_cvor(izraz.desno)
        self.proveri_operand(desno, izraz)
        return desno

    def podeli(self, izraz, levo, desno):
        if desno == 0:
            raise GreskaIzvrsavanja("Deljenje nulom", izraz.red)
        if izraz.tip != "INT":
            return levo / desno
        # Celobrojno deljenje odseca ka nuli kao u C-u. Pythonov // bi za negativne brojeve
        # zaokružio ka minus beskonačnosti, pa bi -7 / 2 dalo -4.
        kolicnik = abs(levo) // abs(desno)
        if (levo < 0) != (desno < 0):
            return -kolicnik
        return kolicnik

    def izvrsi_unarni(self, izraz):
        vrednost = self.izvrsi_cvor(izraz.operand)
        self.proveri_operand(vrednost, izraz)
        if izraz.operator == "-":
            return -vrednost
        return not vrednost

    def izvrsi_literal(self, literal):
        # Vrednost literala je već u obliku u kom se računa: 5, 3.14, True, "x" ili None.
        return literal.vrednost

    def izvrsi_promenljivu(self, promenljiva):
        vrednost = self.nadji_sloj(promenljiva.ime)[promenljiva.ime]
        if vrednost is BEZ_VREDNOSTI:
            raise GreskaIzvrsavanja(
                f"Promenljiva '{promenljiva.ime}' nema dodeljenu vrednost",
                promenljiva.red)
        return vrednost
