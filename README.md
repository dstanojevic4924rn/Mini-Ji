 MiniJI Japanski MiniC sa vizuelizacijom AST-a

Kompajler i interpreter za podskup C jezika (MiniC) čije su ključne reči i tipovi
podataka na japanskom (hiragana), a brojevi u tradicionalnom kanji zapisu.
tim: Krstinja Kostić i Dimitrije Stanojević.
Jezik implementacije: **Python**.

 Struktura


lexer.py            Leksička analiza: kod (str) -> list[Token]
tokeni.py           Token i Vrsta (vrste tokena)
testovi/            Unit testovi (unittest)


 Jezik ukratko

  Koncept                      MiniJI                     Tip     MiniJI
  `if` / `else`               もし / でなければ             `int`   せいすう 
  `while` / `for`             するあいだ / について          `float`   じっすう 
  `function` / `return`       かんすう / もどす             `char`   もじ 
  `print`                      ひょうじ                    `bool`   ぶーる 
  `true` / `false` / `null`   ただしい / いつわり / なし     `void`   くう 

- Operatori i separatori ostaju standardni ASCII (`+ - * / = == < ; { }` ...).
- Brojevi: tradicionalni kanji zapis (二十五 = 25, 百二十 = 120, 千五 = 1005);
  〇 samo samostalno za 0; decimalni deo pozicijski uz tačku (三.一四 = 3.14).
- Identifikatori: latinica ili hiragana (`x`, `rez`, `かいじょう`).
- Preporučuju se razmaci između japanskih ključnih reči i susednih tokena
  (spojene hiragana reči leksiraju se kao jedan identifikator).

 Upotreba

bash
# Ispis tokena za fajl sa MiniJI kodom
python3 lexer.py fajl.txt

# Svi testovi
python3 testovi/test_lexer.py


python
from lexer import Lexer
tokeni = Lexer().tokenize('せいすう x = 十;')


 Plan faza

1.  Leksička analiza (lexer)
2.  Sintaksna analiza (rekurzivni spust → jezički neutralan AST)
3.  Semantička analiza (Visitor, tabela simbola, provera tipova)
4.  Interpreter (tree-walk)
5.  Vizuelizacija AST-a (JSON + Mermaid.js)
