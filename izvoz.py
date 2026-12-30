import json
from dataclasses import fields, is_dataclass

# Izvoz stabla u JSON, za vizuelizaciju. Ključevi su imena polja iz cvorovi.py, a polje
# vrsta nosi naziv klase čvora, jer ga sam rečnik ne bi imao.


def u_recnik(cvor):
    # Pretvara čvor AST-a i sve ugnježđene čvorove u rečnike i liste, kako JSON traži.
    # Lista i torka postaju liste, a ostale vrednosti ostaju kakve jesu.
    if isinstance(cvor, (list, tuple)):
        return [u_recnik(deo) for deo in cvor]
    if is_dataclass(cvor):
        recnik = {"vrsta": type(cvor).__name__}
        for polje in fields(cvor):
            recnik[polje.name] = u_recnik(getattr(cvor, polje.name))
        return recnik
    return cvor


def json_tekst(program):
    # JSON tekst stabla, uvučen i sa japanskim tekstom kakav jeste, a ne kao \u nizovi.
    return json.dumps(u_recnik(program), ensure_ascii=False, indent=2)
