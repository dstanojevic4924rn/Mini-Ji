import sys

from lexer import GreskaLeksickeAnalize, Lexer
from parser import GreskaSintaksneAnalize, Parser
from semanticka import SemantickiAnalizator

NAZIVI_FAZA = {
    "leksicka": "Leksička analiza",
    "sintaksna": "Sintaksna analiza",
    "semanticka": "Semantička analiza",
}


def analiziraj_kod(kod: str):
    # Vraća par (faza, poruke). Faza je "leksicka", "sintaksna" ili "semanticka",
    # a None ako sve faze prođu bez grešaka. Lexer i parser javljaju samo prvu grešku.
    try:
        tokeni = Lexer().tokenize(kod)
    except GreskaLeksickeAnalize as greska:
        return "leksicka", [str(greska)]

    try:
        program = Parser().parse(tokeni)
    except GreskaSintaksneAnalize as greska:
        return "sintaksna", [str(greska)]

    greske = SemantickiAnalizator().analiziraj(program)
    if greske:
        poruke = []
        for greska in greske:
            poruke.append(str(greska))
        return "semanticka", poruke
    return None, []


def main():
    if len(sys.argv) != 2:
        print("Upotreba: python3 main.py <fajl.miniji>")
        sys.exit(1)
    try:
        with open(sys.argv[1], encoding="utf-8") as f:
            kod = f.read()
    except FileNotFoundError:
        print(f"Fajl ne postoji: {sys.argv[1]}", file=sys.stderr)
        sys.exit(1)

    faza, poruke = analiziraj_kod(kod)
    if faza is None:
        print("sve faze prošle bez grešaka")
        return
    print(f"GREŠKE ({NAZIVI_FAZA[faza]}):", file=sys.stderr)
    for poruka in poruke:
        print(f"  {poruka}", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
