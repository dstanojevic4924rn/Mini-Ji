from dataclasses import dataclass
from enum import Enum, auto
from typing import Any


class Vrsta(Enum):
    KLJUCNA_REC = auto()    # もし, もどす, ひょうじ
    TIP = auto()            # せいすう, じっすう, もじ
    IDENTIFIKATOR = auto()  # x, rez, かいじょう
    BROJ = auto()           # 十, 二十五, 三.一四
    STRING = auto()         # "こんにちは"
    OPERATOR = auto()       # + - * / == != < > <= >= && || !
    SEPARATOR = auto()      # ; { } ( ) ,
    KRAJ = auto()           # virtuelni token na kraju ulaza


@dataclass
class Token:
    vrsta: Vrsta
    tekst: str          # oblik kakav je stajao u izvornom kodu
    vrednost: Any = None  # BROJ: int/float; STRING: sadržaj bez navodnika
    red: int = 0        # broj reda, za poruke o greškama

    def __repr__(self) -> str:
        det = f" {self.vrednost!r}" if self.vrednost is not None else ""
        return f"Token({self.vrsta.name}, {self.tekst!r}{det}, red {self.red})"
