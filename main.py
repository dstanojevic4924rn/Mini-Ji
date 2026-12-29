import sys

from interpreter import GreskaIzvrsavanja, Interpreter
from lexer import GreskaLeksickeAnalize, Lexer
from parser import GreskaSintaksneAnalize, Parser
from semanticka import SemantickiAnalizator

NAZIVI_FAZA = {
    "leksicka": "Leksička analiza",
    "sintaksna": "Sintaksna analiza",
    "semanticka": "Semantička analiza",
    "izvrsavanje": "Izvršavanje",
}


def analiziraj_program(kod: str):
    # Vraća trojku (program, faza, poruke). Faza je "leksicka", "sintaksna" ili
    # "semanticka", a None ako sve faze prođu bez grešaka. Program je tada stablo posle
    # semantičke analize, a inače je None. Lexer i parser javljaju samo prvu grešku.
    try:
        tokeni = Lexer().tokenize(kod)
    except GreskaLeksickeAnalize as greska:
        return None, "leksicka", [str(greska)]

    try:
        program = Parser().parse(tokeni)
    except GreskaSintaksneAnalize as greska:
        return None, "sintaksna", [str(greska)]

    greske = SemantickiAnalizator().analiziraj(program)
    if greske:
        poruke = []
        for greska in greske:
            poruke.append(str(greska))
        return None, "semanticka", poruke
    return program, None, []


def analiziraj_kod(kod: str):
    # Vraća par (faza, poruke) iz analiziraj_program, bez stabla.
    _, faza, poruke = analiziraj_program(kod)
    return faza, poruke


def izvrsi_kod(kod: str):
    # Vraća trojku (faza, poruke, izlaz). Program se izvršava samo ako prođe sve tri faze
    # analize. Izlaz je lista redova koje je ispisao ひょうじ, računajući i one odštampane
    # pre greške pri izvršavanju. Faza je tada "izvrsavanje".
    program, faza, poruke = analiziraj_program(kod)
    if faza is not None:
        return faza, poruke, []

    interpreter = Interpreter()
    try:
        interpreter.izvrsi(program)
    except GreskaIzvrsavanja as greska:
        return "izvrsavanje", [str(greska)], interpreter.izlaz
    return None, [], interpreter.izlaz


def main():
    if len(sys.argv) != 2:
        print("Upotreba: python3 main.py <fajl.miniji>", file=sys.stderr)
        sys.exit(1)
    try:
        with open(sys.argv[1], encoding="utf-8") as f:
            kod = f.read()
    except FileNotFoundError:
        print(f"Fajl ne postoji: {sys.argv[1]}", file=sys.stderr)
        sys.exit(1)

    faza, poruke, izlaz = izvrsi_kod(kod)
    # Izlaz programa se štampa i kad program padne, jer je do greške stvarno odštampan.
    # stdout se prazni pre grešaka, da redosled bude isti i kad je izlaz preusmeren.
    for red in izlaz:
        print(red)
    sys.stdout.flush()
    if faza is None:
        return
    print(f"GREŠKE ({NAZIVI_FAZA[faza]}):", file=sys.stderr)
    for poruka in poruke:
        print(f"  {poruka}", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
