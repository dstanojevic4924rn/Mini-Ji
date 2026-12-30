MiniJI Japanski MiniC sa vizuelizacijom AST-a

Kompajler i interpreter za podskup C jezika (MiniC) čije su ključne reči i tipovi
podataka na japanskom (hiragana), a brojevi u tradicionalnom kanji zapisu.
AST se izvozi u JSON i crta u pregledaču.
Tim: Krstinja Kostić i Dimitrije Stanojević.
Jezik implementacije: **Python 3** (testirano na 3.14), bez spoljnih biblioteka.
Za crtanje stabla koristi se Mermaid.js u pregledaču.

Stanje projekta

Gotove su sve planirane faze: leksička, sintaksna i semantička analiza, interpreter
i vizuelizacija AST-a.
Ukupno 244 testa prolaze (27 lexer, 40 parser, 72 semantička analiza,
83 interpreter, 13 komandna linija, 9 izvoz AST-a).

Struktura

main.py             Analizira jedan fajl, izvršava ga i ispisuje greške, a sa --ast izvozi AST
tokeni.py           Token i Vrsta (vrste tokena)
lexer.py            Leksička analiza: tekst koda u listu tokena
cvorovi.py          Čvorovi AST-a (jezički neutralni, svaki nosi broj reda)
parser.py           Sintaksna analiza: rekurzivni spust, gradi AST
semanticka.py       Semantička analiza: tabela simbola i provera tipova
interpreter.py      Izvršavanje: obilazi AST i računa vrednosti
izvoz.py            Izvoz AST-a u JSON
vizuelizacija/      Stranica koja crta stablo iz JSON datoteke (Mermaid.js)
testovi/            Testovi (unittest)
testovi/primeri/    Deset primera iz Project.md (.miniji) sa očekivanim izlazom (.out)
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

Pokretanje programa:

  python3 main.py fajl.miniji

  python3 main.py testovi/primeri/primer9.miniji    ispisuje 120

Program prvo prolazi kroz sve tri faze analize, pa se izvršava. Izlaz programa,
ono što ispisuje ひょうじ, ide na stdout.

Ako neka faza analize nađe grešku, program se ne izvršava. Na stderr se ispisuje
faza u kojoj je greška nađena i poruke sa brojem reda, a izlazni kod je 2.
Lexer i parser javljaju samo prvu grešku, a semantička analiza skuplja sve.

Ako program padne tokom izvršavanja, ispisuje se sve što je odštampano do greške,
pa poruka o grešci na stderr, a izlazni kod je 2.

Izlazni kod je 0 kad je sve u redu, 2 kad ima grešaka ili je poziv pogrešan, a 1 kad
fajl ne postoji ili se izlazna datoteka ne može upisati.

Izvoz AST-a u JSON datoteku, bez izvršavanja programa:

  python3 main.py --ast stablo.json fajl.miniji

Izvozi se stablo posle semantičke analize. Ako neka faza analize nađe grešku,
datoteka se ne upisuje. Opcija --ast može da stoji i posle imena fajla.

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

  from main import analiziraj_kod, analiziraj_program, izvrsi_kod
  from izvoz import json_tekst

  faza, poruke = analiziraj_kod("せいすう x = 十;")
  program, faza, poruke = analiziraj_program("せいすう x = 十;")
  faza, poruke, izlaz = izvrsi_kod("ひょうじ(十);")
  tekst = json_tekst(program)

Sve tri funkcije vraćaju fazu u kojoj je nađena greška ("leksicka", "sintaksna"
ili "semanticka", odnosno None ako je sve u redu) i listu poruka.
analiziraj_program uz to vraća i AST posle semantičke analize, koji je None ako
je bilo grešaka. izvrsi_kod izvršava program i vraća listu štampanih redova.
Kod nje faza može biti i "izvrsavanje", ako program padne tokom izvršavanja,
a izlaz tada sadrži redove odštampane do greške.
json_tekst pretvara AST u JSON tekst, isti onakav kakav --ast upisuje.

Sintaksna analiza

Rekurzivni spust, ručno pisan. Prioritet operatora od najslabijeg ka najjačem:
||, &&, poređenja, + i -, * i /, unarni - i !, pa literali, imena, pozivi i zagrade.
Podržane naredbe: deklaracija, dodela, poziv funkcije, もし / でなければ
(uključujući lanac でなければ もし), するあいだ, について (delovi su opcioni), ひょうじ, もどす i blok.

Semantička analiza

Prolazi kroz AST i za svaki tip čvora ima po jednu metodu. Tabela simbola je stek
rečnika: svaki blok dobija svoj sloj, a parametri i lokalne promenljive funkcije
dele isti sloj. Promenljiva iz petlje について nije vidljiva posle petlje.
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

Izvršavanje

Tree-walk interpreter. Radi nad stablom posle semantičke analize, pa imena i tipove
ne proverava ponovo, nego računa na to da su ispravni. Za svaki tip čvora ima po
jednu metodu, isto kao semantička analiza. Okruženje je stek rečnika ime -> vrednost,
istog oblika kao tabela simbola, pa su pravila vidljivosti ista.
Interpreter ne štampa direktno, nego sakuplja redove u listu izlaz.

Pravila izvršavanja:
- naredbe na vrhu fajla se izvršavaju redom, a deklaracije funkcija se prikupljaju
  unapred, pa funkcija može da se pozove i iznad svoje deklaracije
- svaki poziv funkcije dobija nove slojeve, globalni i jedan za parametre i lokalne
  promenljive, pa u funkciji se ne vide lokalne promenljive pozivaoca
- もどす odmah završava funkciju, i kad se izvrši iz ugnježđenog bloka ili petlje
- argumenti se računaju sleva nadesno
- deljenje dva int broja odseca ka nuli kao u C-u, pa je -7 / 2 jednako -3; inače je
  obično deljenje, a deljenje nulom je greška
- int nema gornju granicu
- int dodeljen float promenljivoj od čitanja je float, pa じっすう a = 二; pa ひょうじ(a);
  ispisuje 2.0
- && i || rade sa kraćim spojem kao u C-u: desni operand se ne računa kad levi već
  odlučuje rezultat
- promenljiva bez inicijalizatora nema vrednost dok joj se ne dodeli
- ひょうじ ispisuje jedan red: bool kao ただしい, odnosno いつわり, なし kao なし,
  a float kao u Pythonu (3.14, 2.0)
- rekurzija je moguća do oko 2000 nivoa

Greške pri izvršavanju, svaka sa brojem reda:
- deljenje nulom
- računanje, poređenje ili logika sa vrednošću なし, i なし kao uslov
- čitanje promenljive kojoj još nije dodeljena vrednost
- funkcija sa povratnim tipom se završila bez もどす
- previše duboka rekurzija

Vizuelizacija AST-a

JSON datoteka nastaje iz stabla posle semantičke analize. Svaki čvor je rečnik sa
poljem vrsta, u kom je ime klase iz cvorovi.py, i sa poljima te klase, uključujući
red. Deca su ugnježđena na istom mestu kao u stablu, a liste su JSON liste.
Tipovi su velikim slovima (INT, FLOAT, BOOL, CHAR, STRING, NULL, VOID), a vrednost
literala je JSON broj, niska, true, false ili null.

Za program せいすう x = 一; datoteka je:

  {
    "vrsta": "Program",
    "stavke": [
      {
        "vrsta": "VarDecl",
        "tip": "INT",
        "ime": "x",
        "inicijalizator": {
          "vrsta": "Literal",
          "tip": "INT",
          "vrednost": 1,
          "red": 1
        },
        "red": 1
      }
    ],
    "red": 1
  }

Stablo crta web stranica vizuelizacija/index.html. Otvori se u pregledaču, izabere
se JSON datoteka ili nalepi njen sadržaj, pa se pritisne "Nacrtaj".

- Svaki čvor je polje sa imenom vrste, kraćim opisom sadržaja i brojem reda,
  npr. VarDecl, INT x, red 1.
- Boje razlikuju deklaracije, naredbe i izraze, a koren je siv. Legenda je na stranici.
- Grana ka detetu nosi ime polja u kom dete stoji, npr. uslov ili inicijalizator.
- Stablo se crta odozgo nadole ili sleva nadesno. Ako je šire od stranice, pojavljuje
  se klizač.
- "Preuzmi SVG" čuva crtež kao SVG sliku sa belom pozadinom, pa se može staviti u rad.
  Slika se zove po izabranoj datoteci (npr. primer9.svg), a ako je JSON nalepljen, ast.svg.

Stranica za crtanje koristi Mermaid.js, koji se učitava sa interneta (CDN), pa za
crtanje treba veza. Za demonstraciju bez interneta dovoljno je ubaciti kopiju
biblioteke pored stranice, bez izmene koda:

  curl -o vizuelizacija/mermaid.min.js \
    https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js

Stranica prvo traži tu kopiju, pa CDN. Kopija nije u repozitorijumu.

Poznata ograničenja

- Nedostajući もどす na kraju funkcije se ne proverava pri analizi. Ako se funkcija
  sa povratnim tipom završi bez もどす, to je greška pri izvršavanju.
- もじ se dobija samo iz stringa od tačno jednog znaka, nema posebnog znakovnog literala.
- Zbog toga se もじ ne može poslati kao argument ni vratiti iz funkcije, a dva もじ
  ne mogu da se porede sa ==. To se može rešiti kasnije dodavanjem znakovnog literala.
- なし može da završi u promenljivoj tipa せいすう. Tada je to greška pri izvršavanju,
  čim se promenljiva upotrebi u računu.
- Sva poređenja imaju isti prioritet, dok u C-u == i != imaju slabiji od < i srodnih.
  Zato se a == b < c čita kao (a == b) < c.
- Bez interneta stranica crta samo ako je pored nje ubačena lokalna kopija Mermaid-a,
  koja nije u repozitorijumu.

Plan faza

1.  Leksička analiza (lexer) gotovo
2.  Sintaksna analiza (rekurzivni spust, jezički neutralan AST) gotovo
3.  Semantička analiza (tabela simbola, provera tipova) gotovo
4.  Interpreter (tree-walk) gotovo
5.  Vizuelizacija AST-a (JSON + Mermaid.js) gotovo
