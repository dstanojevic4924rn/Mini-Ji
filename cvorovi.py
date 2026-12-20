from dataclasses import dataclass
from typing import Any, List, Optional, Tuple

# Tipovi su neutralni nazivi iz lexera: "INT", "FLOAT", "CHAR", "BOOL", "VOID".
# Svaki čvor na kraju nosi red, to jest broj reda iz izvornog koda.
# Izrazi (osim Literal koji već ima svoj tip) imaju polje tip koje popunjava semantička analiza.


@dataclass
class Program:
    stavke: List[Any]                   # FunctionDecl i naredbe, redom kojim stoje u fajlu
    red: int = 1


@dataclass
class FunctionDecl:
    povratni_tip: str
    ime: str
    parametri: List[Tuple[str, str]]    # lista parova (tip, ime)
    telo: "Block"
    red: int = 0


@dataclass
class VarDecl:
    tip: str
    ime: str
    inicijalizator: Optional[Any]       # izraz ili None ako nema "= izraz"
    red: int = 0


@dataclass
class Assign:
    ime: str
    vrednost: Any
    red: int = 0


@dataclass
class IfStmt:                           #if sa else blokom
    uslov: Any
    then_blok: "Block"
    else_blok: Optional["Block"]        # None ako nema "でなければ"
    red: int = 0


@dataclass
class WhileStmt:
    uslov: Any
    telo: "Block"
    red: int = 0


@dataclass
class ForStmt:
    inicijalizacija: Optional[Any]      # VarDecl, Assign ili None
    uslov: Optional[Any]                # izraz ili None
    korak: Optional[Any]                # Assign ili None
    telo: "Block"
    red: int = 0


@dataclass
class PrintStmt:
    izraz: Any
    red: int = 0


@dataclass
class ReturnStmt:
    izraz: Optional[Any]                # None za "もどす;"
    red: int = 0


@dataclass
class Block:            #lista naredbi izmedju {}
    naredbe: List[Any]
    red: int = 0


@dataclass
class BinaryExpr:
    operator: str                       # tekst operatora, npr. plus, puta, dvostruko jednako ili logičko i
    levo: Any
    desno: Any
    red: int = 0
    tip: Optional[str] = None           # popunjava semantička analiza


@dataclass
class UnaryExpr:
    operator: str                       # minus ili uzvičnik
    operand: Any
    red: int = 0
    tip: Optional[str] = None           # popunjava semantička analiza


@dataclass
class Literal:
    tip: str                            # "INT", "FLOAT", "STRING", "BOOL" ili "NULL"
    vrednost: Any                       # int, float, str, True ili False, a za NULL None
    red: int = 0


@dataclass
class Variable:                         #upotreba imena promenljive u izrazu
    ime: str
    red: int = 0
    tip: Optional[str] = None           # popunjava semantička analiza


@dataclass                              #poziv funkcije sa argumentima
class CallExpr:
    ime: str
    argumenti: List[Any]
    red: int = 0
    tip: Optional[str] = None           # popunjava semantička analiza, povratni tip funkcije
