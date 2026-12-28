#funkcje uzywane przez backend
from collections import defaultdict
import pandas as pd

from app.ml.cechy import profil_uzytkownika, cechy_wiersza
from app.ml.generuj_dane import wczytaj_dania
from app.ml.trenuj_model import wytrenuj

MIN_OCEN = 5
WYNIK_NEUTRALNY = 0.5

_model = None
_katalog = None


def _wczytaj():
    #model trenuje sie raz, przy pierwszym uzyciu (ok. 1-2 s)
    global _model, _katalog
    if _model is None:
        _katalog = wczytaj_dania()
        _model = wytrenuj(_katalog)
    return _model, _katalog


def _ocenione(oceny_uzytkownika):
    return [(o, int(o["ocena"])) for o in oceny_uzytkownika if o.get("ocena")]


def przewidz_ocene(danie, oceny_uzytkownika):
    #zwraca szanse 0-1, ze danie sie spodoba
    pary = _ocenione(oceny_uzytkownika)
    if len(pary) < MIN_OCEN:
        return WYNIK_NEUTRALNY
    zapisany, _ = _wczytaj()
    profil = profil_uzytkownika(pary)
    wiersz = pd.DataFrame([cechy_wiersza(danie, profil)])[zapisany["kolumny"]]
    return float(zapisany["model"].predict_proba(wiersz)[0, 1])


def rekomendacje(oceny_uzytkownika, ile=5):
    #ocenia wszystkie dania z katalogu i zwraca pasujace / niepasujace kategorie i przyklady
    pary = _ocenione(oceny_uzytkownika)
    if len(pary) < MIN_OCEN:
        return None
    zapisany, katalog = _wczytaj()
    profil = profil_uzytkownika(pary)
    dania = katalog.to_dict("records")
    X = pd.DataFrame([cechy_wiersza(d, profil) for d in dania])[zapisany["kolumny"]]
    szanse = zapisany["model"].predict_proba(X)[:, 1]

    znane = {d["nazwa"].strip().lower() for d, _ in pary}
    wyniki = sorted(zip(dania, szanse), key=lambda p: -p[1])

    kategorie = defaultdict(list)
    for d, s in wyniki:
        kategorie[d["kategoria"]].append(s)
    srednie = sorted(((k, sum(v) / len(v)) for k, v in kategorie.items()), key=lambda p: -p[1])

    return {
        "pasujace_kategorie": [k for k, s in srednie[:3]],
        "niepasujace_kategorie": [k for k, s in srednie[-2:] if s < 0.5],
        "przyklady": [d["nazwa"] for d, s in wyniki if d["nazwa"].lower() not in znane][:ile],
    }


if __name__ == "__main__":
    def d(nazwa, kategoria, mieso, ryba, wege, ostre, czas, koszt, kcal, ocena):
        return {"nazwa": nazwa, "kategoria": kategoria, "mieso": mieso, "ryba": ryba, "wege": wege,
                "ostre": ostre, "czas_przygotowania": czas, "koszt": koszt, "kalorie": kcal, "ocena": ocena}

    oceny = [
        d("Jajecznica na masle z pieczywem", "sniadanie", 0, 0, 1, 0, 10, "niski", 450, 5),
        d("Kurczak z ryzem i brokulami", "danie_miesne", 1, 0, 0, 0, 25, "niski", 600, 5),
        d("Makaron pelnoziarnisty z sosem pomidorowym i ciecierzyca", "makaron", 0, 0, 1, 1, 20, "niski", 550, 4),
        d("Pieczony losos z kasza gryczana i surowka", "danie_rybne", 0, 1, 0, 0, 30, "wysoki", 650, 1),
        d("Owsianka bialkowa z bananem i maslem orzechowym", "sniadanie", 0, 0, 1, 0, 10, "niski", 500, 4),
    ]

    print("Przyklad: uzytkownik ocenil 5 dan startowych (losos 1/5, reszta 4-5/5)\n")
    for nazwa, kat, m, r, w, o, cz, k, kc in [
        ("Penne z warzywami", "makaron", 0, 0, 1, 0, 20, "niski", 520),
        ("Dorsz z ryzem", "danie_rybne", 0, 1, 0, 0, 30, "wysoki", 500),
        ("Kurczak teriyaki z ryzem", "danie_miesne", 1, 0, 0, 0, 30, "sredni", 640),
    ]:
        danie = d(nazwa, kat, m, r, w, o, cz, k, kc, None)
        print("{:<28} szansa ze polubi: {:.2f}".format(nazwa, przewidz_ocene(danie, oceny)))

    print("\nRekomendacje do promptu:")
    print(rekomendacje(oceny))
    print("\nZimny start (2 oceny):", rekomendacje(oceny[:2]))
