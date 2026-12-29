from cvorovi import (Assign, BinaryExpr, Block, CallExpr, Literal, PrintStmt,
                     UnaryExpr, VarDecl, Variable)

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
            Block: self.izvrsi_blok,
            PrintStmt: self.izvrsi_print,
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

    def izvrsi_blok(self, blok):
        self.novi_sloj()
        for naredba in blok.naredbe:
            self.izvrsi_cvor(naredba)
        self.skini_sloj()

    def izvrsi_print(self, naredba):
        self.izlaz.append(formatiraj(self.izvrsi_cvor(naredba.izraz)))

    # Izrazi, svaki vraća vrednost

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
