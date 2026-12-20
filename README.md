MiniJI Japanski MiniC sa vizuelizacijom AST-a

Kompajler i interpreter za podskup C jezika (MiniC) čije su ključne reči i tipovi
podataka na japanskom (hiragana), a brojevi u tradicionalnom kanji zapisu.
Tim: Krstinja Kostić i Dimitrije Stanojević.
Jezik implementacije: **Python 3** (testirano na 3.14), bez spoljnih biblioteka.

Stanje projekta

Gotove su faze 1, 2 i 3: leksička, sintaksna i semantička analiza.
Interpreter (faza 4) i vizuelizacija AST-a (faza 5) još nisu urađeni.
Ukupno 138 unit testova prolazi (26 lexer, 40 parser, 72 semantička analiza).

Struktura

main.py             Pokreće sve tri faze nad jednim fajlom i ispisuje greške
tokeni.py           Token i Vrsta (vrste tokena)
lexer.py            Leksička analiza: tekst koda u listu tokena
cvorovi.py          Čvorovi AST-a (jezički neutralni, svaki nosi broj reda)
parser.py           Sintaksna analiza: rekurzivni spust, gradi AST
semanticka.py       Semantička analiza: tabela simbola i provera tipova
testovi/            Unit testovi (unittest)
testovi/greske/     Primeri programa sa po jednom greškom (.miniji), po fazama:
                    leks_ (leksičke), sint_ (sintaksne), sem_ (semantičke)

Jezik ukratko

  Koncept             MiniJI                    Tip      MiniJI
  if / else           もし / でなければ           int      せいすう
  while / for         するあいだ / について        float    じっすう
  return              もどす                     char     もじ
  print               ひょうじ                   bool     ぶーる
  true / false / null ただしい / いつわり / なし   void     くう

- Operatori i separatori ostaju standardni ASCII: + - * / = == != < > <= >= && || ! ; { } ( ) ,
- Brojevi: tradicionalni kanji zapis (二十五 = 25, 百二十 = 120, 千五 = 1005).
  〇 samo samostalno za 0, decimalni deo pozicijski uz tačku (三.一四 = 3.14).
  Potencije moraju da idu od najveće ka najmanjoj, pa je najveći broj koji može
  da se napiše 九万九千九百九十九 (99999). Brojevi kao 十万 i 百万 nisu dozvoljeni.
- Komentar počinje sa // i traje do kraja reda.
- Identifikatori: latinica ili hiragana (x, rez, かいじょう).
- Stringovi idu pod dvostruke navodnike i ne mogu da pređu u novi red.
- Razmaci između japanskih reči su obavezni, jer se spojene hiragana reči
  leksiraju kao jedan identifikator.
- Funkcije se deklarišu kao u C-u: tip ime(parametri) blok. Reč かんすう postoji
  u rečniku, ali se u deklaraciji ne koristi.
- Program je mešavina deklaracija funkcija i naredbi na vrhu fajla.
- Funkcije se ne mogu deklarisati unutar drugih funkcija.

Primer programa

  せいすう かいじょう(せいすう n) {
      もし (n <= 一) {
          もどす 一;
      }
      もどす n * かいじょう(n - 一);
  }
  せいすう rez = かいじょう(五);
  ひょうじ(rez);

Upotreba

Provera jednog fajla kroz sve tri faze:

  python3 main.py fajl.miniji

Ako nema grešaka ispisuje se "sve faze prošle bez grešaka". Inače se ispisuje
faza u kojoj je greška nađena i poruke sa brojem reda, a izlazni kod je 2.
Lexer i parser javljaju samo prvu grešku, a semantička analiza skuplja sve.

Primeri grešaka:

  python3 main.py testovi/greske/sint_nedostaje_tacka_zarez.miniji
  python3 main.py testovi/greske/sem_pogresan_tip_argumenta.miniji

Samo tokeni nekog fajla:

  python3 lexer.py fajl.miniji

Svi testovi:

  python3 -m unittest discover -s testovi

Jedan fajl sa testovima:

  python3 testovi/test_parser.py

Korišćenje iz koda:

  from main import analiziraj_kod
  faza, poruke = analiziraj_kod("せいすう x = 十;")

Funkcija vraća par: fazu u kojoj je nađena greška ("leksicka", "sintaksna" ili
"semanticka", odnosno None ako je sve u redu) i listu poruka.

Sintaksna analiza

Rekurzivni spust, ručno pisan. Prioritet operatora od najslabijeg ka najjačem:
||, &&, poređenja, + i -, * i /, unarni - i !, pa literali, imena, pozivi i zagrade.
Podržane naredbe: deklaracija, dodela, poziv funkcije, もし / でなければ
(uključujući lanac でなければ もし), するあいだ, について (delovi su opcioni), ひょうじ, もどす i blok.

Semantička analiza

Prolazi kroz AST i za svaki tip čvora ima po jednu metodu. Tabela simbola je stek
rečnika: svaki blok dobija svoj sloj, a parametri i lokalne promenljive funkcije
dele isti sloj. Promenljiva iz petlje za nije vidljiva posle petlje.
Radi u dva prolaza, pa funkcije mogu da se pozivaju bez obzira na redosled.
Svaki izraz u stablu posle analize ima upisan tip u polju tip (obogaćeni AST).

Pravila tipova:
- int se širi u float, obrnuto nije dozvoljeno
- ako je bar jedan operand float, rezultat je float
- + - * / rade samo nad int i float, string u računu je greška
- deljenje dva int broja daje int (celobrojno deljenje, kao u C-u)
- poređenja daju bool, == i != rade nad dva broja, nad dva bool ili sa なし na jednoj strani
- なし (null) može da se dodeli promenljivoj bilo kog tipa, da se prosledi kao argument
  i da se vrati iz funkcije, ali je računanje i logika nad njim greška
- && || ! i uslovi u もし, するあいだ i について traže bool
- poziv funkcije proverava postojanje, broj i tipove argumenata
- もどす mora da vrati tip funkcije, void funkcija ne vraća vrednost
- ime ne može da se deklariše dva puta u istom bloku
- void ne može da bude tip promenljive ni parametra

Poznata ograničenja

- Nedostajući もどす na kraju funkcije se ne proverava.
- もじ se dobija samo iz stringa od tačno jednog znaka, nema posebnog znakovnog literala.
- Zbog toga se もじ ne može poslati kao argument ni vratiti iz funkcije, a dva もじ
  ne mogu da se porede sa ==. To se može rešiti kasnije dodavanjem znakovnog literala.
- なし može da završi u promenljivoj tipa せいすう, pa će interpreter morati da
  prijavi grešku ako se takva promenljiva upotrebi u računu.

Plan faza

1.  Leksička analiza (lexer) gotovo
2.  Sintaksna analiza (rekurzivni spust, jezički neutralan AST) gotovo
3.  Semantička analiza (tabela simbola, provera tipova) gotovo
4.  Interpreter (tree-walk)
5.  Vizuelizacija AST-a (JSON + Mermaid.js)
