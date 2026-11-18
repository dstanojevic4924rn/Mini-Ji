Projekat: Japanski MiniC (MiniJI) Kompletna Dokumentacija i Plan

Opis Projekta i Kontrola Obima (Scope Control)

**Naziv teme:** Japanski MiniC sa vizuelizacijom AST-a (MiniJI)
**Tim:** Krstinja Kostic i Dimitrije Stanojevic
**Cilj:** Implementacija kompajlera/interpretera za podskup C jezika (MiniC), ali sa ključnim rečima i tipovima podataka prevedenim na japanski (Hiragana/Katakana).

**Svesna inženjerska odluka (Kontrola obima):**
- Zahtevamo razmake između tokena (umesto komplikovanog "longest match" bez razmaka) radi jednostavnije i stabilnije implementacije Lexer-a, zadržavajući pri tom multilingvalnu sintaksu i ispunjavajući zahtev teme za "promenom koja onemogućava lako razumevanje".

Rečnik i Ključne Reči (Lexicon)

Važna napomena: Operatori (+, -, *, /, =, ==, !=, <, >, <=, >=, &&, ||, !) i separatori (;, {, }, (, ), ,) **OSTAJU STANDARDNI** i ne prevode se.

Ključne reči (Keywords)

Engleski (Koncept)    Japanski (Hiragana)    Izgovor
function              かんすう                 kansuu
return                もどす                   modosu
if                    もし                     moshi
else                  でなければ               denakereba
while                 するあいだ               suru aida
for                   について                 nitsuite
print                 ひょうじ                 hyouji
true                  ただしい                 tadashii
false                 いつわり                 itsuwari
null                  なし                     nashi

Tipovi podataka (MiniC je statički tipiziran)

Engleski (Tip)    Japanski (Hiragana)    Izgovor
int               せいすう                 seisuu
float             じっすう                 jissuu
char              もじ                     moji
bool              ぶーる                   buuru
void              くう                     kuu

Brojevi (Kanji brojevi, tradicionalni zapis)

Brojevi se pišu tradicionalnim japanskim zapisom: cifre 〇一二三四五六七八九 (〇 samo samostalno za 0) + potencije 十(10) 百(100) 千(1000) 万(10000).
Pravila: cifra ispred potencije množi je (二十 = 20, 三百 = 300); potencije idu od najveće ka najmanjoj, krajnja jedinica se dodaje (百二十三 = 123); izostavljeni delovi su nula (千五 = 1005). Decimalni deo pozicijski uz ASCII tačku (3.14 = 三.一四).
Primeri: 15 = 十五, 120 = 百二十, 1980 = 千九百八十, 2025 = 二千二十五, 10000 = 万.
Lexer prepoznaje niz kanji brojevnih znakova kao jedan token; konverzija u vrednost je mali algoritam; loše formiran broj (npr. 二五, pogrešan redosled potencija) je greška.

Struktura i 10 Primera Koda (Zahtev asistenata)

1. Hello World (Ispis):
   ひょうじ("こんにちは");
2. Deklaracija i dodela promenljivih (Tipovi):
   せいすう x = 十;
   じっすう y = 三.一四;
   ぶーる b = ただしい;
3. Matematički izrazi:
   せいすう z = x * 二 + 五;
4. If / Else grananje:
   もし (x > 五) {
       ひょうじ("veće");
   } でなければ {
       ひょうじ("manje");
   }
5. While petlja:
   せいすう i = 〇;
   するあいだ (i < 五) {
       ひょうじ(i);
       i = i + 一;
   }
6. For petlja:
   について (せいすう i = 〇; i < 十; i = i + 一) {
       ひょうじ(i);
   }
7. Deklaracija funkcije (void):
   くう はろー() {
       ひょうじ("Hello from function");
   }
8. Deklaracija funkcije sa povratnom vrednošću (Faktorijel - Rekurzija):
   せいすう かいじょう(せいすう n) {
       もし (n <= 一) {
           もどす 一;
       }
       もどす n * かいじょう(n - 一);
   }
9. Poziv funkcije i čuvanje rezultata:
   せいすう rez = かいじょう(五);
   ひょうじ(rez);
10. Kombinovani primer (Sve zajedno):
    せいすう saberi(せいすう a, せいすう b) {
        もどす a + b;
    }

    せいすう rez = 〇;
    について (せいすう i = 一; i <= 五; i = i + 一) {
        rez = saberi(rez, i);
    ひょうじ(rez);
    }

Faze Implementacije (Tehnički Plan)

Faza 1: Leksička analiza (Lexer)

    Čita izvorni kod kao niz UTF-8 karaktera.
    Koristi unapred definisani rečnik (Hash Map) za japanske ključne reči.
    Prepoznaje: Keywords, Identifikatore (latinica ili hiragana), Brojeve (Integer/Float), Stringove, Operatore.
    Izlaz: List<Token>

Faza 2: Sintaksna analiza (Parser)

    Implementiran metodom Recursive Descent.
    Čita List<Token> i gradi AST (Apstraktno Sintaksno Stablo).
    AST je jezički neutralan (čvorovi su npr. FunctionDecl, IfStmt, BinaryExpr, a ne "JapanskiIf").
    Izlaz: ASTNode (Root)

Faza 3: Semantička analiza

    Prolazi kroz AST koristeći Visitor Pattern.
    Pravi Symbol Table (HashMap ili Stack mapa za scope).
    Proverava: Da li je promenljiva deklarisana? Da li se tipovi poklapaju (npr. int + string je greška)?
    Izlaz: Obogaćeni AST + Lista semantičkih grešaka.

Faza 4: Generička faza (Interpreter)

    Tree-walk Interpreter.
    Prolazi kroz AST i direktno izvršava logiku (npr. Visit(AddNode) vraća zbir levog i desnog deteta).
    Podržava pozive funkcija, rekurziju i scope.

Faza 5: Vizuelizacija

    Parser izvozi AST u JSON format.
    Jednostavna HTML/JS stranica prima JSON i koristi Mermaid.js da nacrta stablo.

Struktura Naučnog Rada (Prema specifikaciji)

    Apstrakt: 50-100 reči, bez citiranja.
    Uvod: tri pasusa — pozadina (citiranje obavezno), srodni radovi ukratko (citiranje obavezno), značaj rada (bez citiranja).
    Srodni radovi (Related Works): Wenyan, Chinese Python, RoboMind. Synthesis and Gap: Mi pravimo unificirani AST za multilingvalni frontend.
    Metodologija (Methodology): Principi dizajna (Visitor pattern, separation of concerns).
    Eksperiment (Setup):
        Alati: Jezik implementacije (Python), Mermaid.js.
        Procedura: Pisanje 10 ekvivalentnih test primera.
        Evaluacija: 100% strukturna ekvivalencija AST-a, tačnost izvršavanja.
    Rezultati (Results): Tabele uspešnosti, slike AST-a, vreme parsiranja.
    Greške i ograničenja (Error Analysis): Trade-off između autentičnosti (bez razmaka) i složenosti parsera.
    Diskusija (Discussion): Prednosti (edukativni aspekt) i mane (performanse Unicode lexer-a).
    Zaključak (Conclusion): Šta je postignuto i budući rad (dodavanje Korejskog).
    Zahvalnosti (Acknowledgements): Navesti korišćenje AI za debagovanje i grammar check.
    Reference (References): Literatura.

Sledeći Koraci (Akcioni Plan)

    Jezik implementacije: PYTHON (odlučeno 2026-11-12 — brzina razvoja, prirodna Unicode podrška).
    Poslati mejl asistentima: (m_stojanovic@raf.rs i mbaclija@raf.rs) sa ovim dokumentom (skraćenim) i tražiti zvanično odobrenje teme.
    Inicijalizacija repozitorijuma: Kreirati osnovnu strukturu projekta i definisati klase/strukture za Token, ASTNode i Symbol.
