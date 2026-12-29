import sys

from tokeni import Token, Vrsta

KLJUCNE_RECI = {  # hiragana -> neutralni koncept (naziv u AST-u)
    "もし": "IF",
    "でなければ": "ELSE",
    "するあいだ": "WHILE",
    "について": "FOR",
    "かんすう": "FUNCTION",
    "もどす": "RETURN",
    "ひょうじ": "PRINT",
    "ただしい": "TRUE",
    "いつわり": "FALSE",
    "なし": "NULL",
}

TIPOVI = {
    "せいすう": "INT",
    "じっすう": "FLOAT",
    "もじ": "CHAR",
    "ぶーる": "BOOL",
    "くう": "VOID",
}

CIFRE = {
    "〇": 0, "一": 1, "二": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}

POTENCIJE = {"十": 10, "百": 100, "千": 1_000, "万": 10_000}

DVOSLNI_OPERATORI = ("==", "!=", "<=", ">=", "&&", "||")  # imaju prednost pri sparivanju
JEDNOSLNI_OPERATORI = set("+-*/=<>!")

SEPARATORI = set(";{}(),")


def je_hiragana(ch: str) -> bool:
    return "\u3040" <= ch <= "\u309F"


def je_recni_znak(ch: str) -> bool:
    return je_hiragana(ch) or ch == "\u30FC"  # uključuje produžnik ー


def je_latinski_pocetak(ch: str) -> bool:
    return ch.isascii() and (ch.isalpha() or ch == "_")


def je_latinski_nastavak(ch: str) -> bool:
    return ch.isascii() and (ch.isalnum() or ch == "_")


def je_cifra(ch: str) -> bool:
    return ch in CIFRE


def je_potencija(ch: str) -> bool:
    return ch in POTENCIJE


def je_brojevni_znak(ch: str) -> bool:
    return je_cifra(ch) or je_potencija(ch)


class GreskaLeksickeAnalize(Exception):
    def __init__(self, poruka: str, red: int):
        super().__init__(f"{poruka} (red {red})")
        self.poruka = poruka
        self.red = red


def izracunaj_broj(znakovi: str, red: int):
    #Pretvara kanji broj u vrednost: 二十=20, 百二十三=123, 三.一四=3.14.
    if "." in znakovi:
        celo, _, razlomak = znakovi.partition(".")
        if not razlomak or not all(je_cifra(z) for z in razlomak):
            raise GreskaLeksickeAnalize(
                f"Neispravan decimalni deo broja: {znakovi}", red)
        # Sastavi se decimalni zapis i jednom pozove float, pa je vrednost najbliži
        # double. Cifra po cifra bi ostavila grešku u zapisu (十.一三 bi bilo 10.129999999999999).
        cifre_razlomka = "".join(str(CIFRE[z]) for z in razlomak)
        return float(f"{_izracunaj_celobrojni_deo(celo, red)}.{cifre_razlomka}")
    return _izracunaj_celobrojni_deo(znakovi, red)


def _izracunaj_celobrojni_deo(znakovi: str, red: int) -> int:
    if not znakovi:
        raise GreskaLeksickeAnalize("Prazan broj", red)

    if "〇" in znakovi:
        if znakovi == "〇":
            return 0
        raise GreskaLeksickeAnalize(
            f"Nula (〇) se koristi samo samostalno: {znakovi}", red)

    ukupno = 0
    trenutna_cifra = None      # cifra koja čeka svoju potenciju
    posljednja_potencja = None  # potencije moraju strogo opadati
    visak = False              # je li viđena krajnja cifra jedinica

    for z in znakovi:
        if je_cifra(z):
            if trenutna_cifra is not None or visak:
                raise GreskaLeksickeAnalize(
                    f"Dve cifre zaredom bez potencije: {znakovi}", red)
            trenutna_cifra = CIFRE[z]
        else:
            if visak:
                raise GreskaLeksickeAnalize(
                    f"Potencija posle krajnje cifre: {znakovi}", red)
            if posljednja_potencja is not None and POTENCIJE[z] >= posljednja_potencja:
                raise GreskaLeksickeAnalize(
                    f"Potencije moraju ići od najveće ka najmanjoj: {znakovi}", red)
            mnozilac = trenutna_cifra if trenutna_cifra is not None else 1
            ukupno += mnozilac * POTENCIJE[z]
            trenutna_cifra = None
            posljednja_potencja = POTENCIJE[z]

    if trenutna_cifra is not None:
        ukupno += trenutna_cifra
    return ukupno


class Lexer:
    def __init__(self):
        self.kod = ""
        self.pozicija = 0
        self.red = 1

    def tokenize(self, kod: str):
        self.kod = kod
        self.pozicija = 0
        self.red = 1
        tokeni = []
        while self.pozicija < len(self.kod):
            ch = self.kod[self.pozicija]
            if ch in " \t\r":
                self.pozicija += 1
            elif ch == "\n":
                self.red += 1
                self.pozicija += 1
            elif self.kod[self.pozicija:self.pozicija + 2] == "//":
                self._preskoci_komentar()
            elif ch == '"':
                tokeni.append(self._procitaj_string())
            elif je_recni_znak(ch):
                tokeni.append(self._procitaj_rec())
            elif je_latinski_pocetak(ch):
                tokeni.append(self._procitaj_latinsku_rec())
            elif je_brojevni_znak(ch):
                tokeni.append(self._procitaj_broj())
            elif self.kod[self.pozicija:self.pozicija + 2] in DVOSLNI_OPERATORI:
                op = self.kod[self.pozicija:self.pozicija + 2]
                tokeni.append(Token(Vrsta.OPERATOR, op, red=self.red))
                self.pozicija += 2
            elif ch in JEDNOSLNI_OPERATORI:
                tokeni.append(Token(Vrsta.OPERATOR, ch, red=self.red))
                self.pozicija += 1
            elif ch in SEPARATORI:
                tokeni.append(Token(Vrsta.SEPARATOR, ch, red=self.red))
                self.pozicija += 1
            else:
                raise GreskaLeksickeAnalize(f"Nepoznat znak: {ch!r}", self.red)
        tokeni.append(Token(Vrsta.KRAJ, "", red=self.red))
        return tokeni

    def _preskoci_komentar(self):
        # Komentar ide do kraja reda. Novi red ostaje, da se brojanje redova ne pokvari.
        while self.pozicija < len(self.kod) and self.kod[self.pozicija] != "\n":
            self.pozicija += 1

    def _procitaj_string(self) -> Token:
        red = self.red
        self.pozicija += 1
        sadrzaj = []
        while True:
            if self.pozicija >= len(self.kod):
                raise GreskaLeksickeAnalize("Nezatvoren string", red)
            ch = self.kod[self.pozicija]
            if ch == "\n":
                raise GreskaLeksickeAnalize("Nezatvoren string (novi red)", red)
            if ch == '"':
                self.pozicija += 1
                break
            sadrzaj.append(ch)
            self.pozicija += 1
        tekst = "".join(sadrzaj)
        return Token(Vrsta.STRING, f'"{tekst}"', vrednost=tekst, red=red)

    def _procitaj_rec(self) -> Token:
        red = self.red
        pocetak = self.pozicija
        while self.pozicija < len(self.kod) and je_recni_znak(self.kod[self.pozicija]):
            self.pozicija += 1
        tekst = self.kod[pocetak:self.pozicija]
        if tekst in KLJUCNE_RECI:
            return Token(Vrsta.KLJUCNA_REC, tekst, vrednost=KLJUCNE_RECI[tekst], red=red)
        if tekst in TIPOVI:
            return Token(Vrsta.TIP, tekst, vrednost=TIPOVI[tekst], red=red)
        return Token(Vrsta.IDENTIFIKATOR, tekst, red=red)

    def _procitaj_latinsku_rec(self) -> Token:
        red = self.red
        pocetak = self.pozicija
        while self.pozicija < len(self.kod) and je_latinski_nastavak(self.kod[self.pozicija]):
            self.pozicija += 1
        return Token(Vrsta.IDENTIFIKATOR, self.kod[pocetak:self.pozicija], red=red)

    def _procitaj_broj(self) -> Token:
        red = self.red
        pocetak = self.pozicija
        while self.pozicija < len(self.kod) and je_brojevni_znak(self.kod[self.pozicija]):
            self.pozicija += 1
        # tačka važi samo ako posle nje ide kanji cifra
        if (self.pozicija + 1 < len(self.kod)
                and self.kod[self.pozicija] == "."
                and je_cifra(self.kod[self.pozicija + 1])):
            self.pozicija += 1
            while self.pozicija < len(self.kod) and je_cifra(self.kod[self.pozicija]):
                self.pozicija += 1
        elif (self.pozicija < len(self.kod) and self.kod[self.pozicija] == "."):
            raise GreskaLeksickeAnalize(
                "Decimalna tačka mora biti praćena ciframa", red)
        tekst = self.kod[pocetak:self.pozicija]
        return Token(Vrsta.BROJ, tekst, vrednost=izracunaj_broj(tekst, red), red=red)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Upotreba: python3 lexer.py <fajl-sa-kodom>")
        sys.exit(1)
    with open(sys.argv[1], encoding="utf-8") as f:
        izvorni_kod = f.read()
    try:
        for t in Lexer().tokenize(izvorni_kod):
            print(t)
    except GreskaLeksickeAnalize as g:
        print(f"GREŠKA: {g}", file=sys.stderr)
        sys.exit(2)
