#generuje syntetycznych uzytkownikow i ich oceny dan w skali 1-5 (tak jak w aplikacji)
from pathlib import Path
import numpy as np
import pandas as pd

from app.ml.cechy import KATEGORIE, KOSZT

FOLDER = Path(__file__).resolve().parent
SCIEZKA_DANIA = FOLDER / "dane" / "dania.csv"
SCIEZKA_OCENY = FOLDER / "dane" / "oceny.csv"

LICZBA_UZYTKOWNIKOW = 150
MIN_OCEN = 25
MAX_OCEN = 40
SZUM = 0.6


def wczytaj_dania():
    dania = pd.read_csv(SCIEZKA_DANIA)
    dania["id"] = range(1, len(dania) + 1)
    return dania


def losuj_uzytkownika(rng, nr):
    gust = {"id": nr}
    for kat in KATEGORIE:
        gust["kat_" + kat] = rng.normal(0, 1)
    gust["mieso"] = rng.normal(0, 1.5)
    gust["ryba"] = rng.normal(-0.3, 1.5)
    gust["ostre"] = rng.normal(0, 1.5)
    gust["szybkie"] = rng.uniform(0, 1.5)
    gust["oszczedny"] = rng.uniform(0, 1)
    gust["wegetarianin"] = int(rng.random() < 0.15)
    return gust


def wynik_dania(gust, danie):
    s = gust["kat_" + danie["kategoria"]]
    s += gust["mieso"] * danie["mieso"]
    s += gust["ryba"] * danie["ryba"]
    s += gust["ostre"] * danie["ostre"]
    s -= gust["szybkie"] * (danie["czas_przygotowania"] - 30) / 30
    s -= gust["oszczedny"] * (KOSZT[danie["koszt"]] - 2)
    if gust["wegetarianin"] and (danie["mieso"] or danie["ryba"]):
        s -= 4
    return s


def na_ocene(s):
    #ukryty wynik -> ocena 1-5
    return int(np.clip(round(3 + 1.2 * s), 1, 5))


def generuj_oceny(dania, ziarno=42):
    rng = np.random.default_rng(ziarno)
    oceny = []
    for nr in range(1, LICZBA_UZYTKOWNIKOW + 1):
        gust = losuj_uzytkownika(rng, nr)
        ile = rng.integers(MIN_OCEN, MAX_OCEN + 1)
        wybrane = dania.sample(n=ile, random_state=int(rng.integers(0, 10**6)))
        for _, danie in wybrane.iterrows():
            s = wynik_dania(gust, danie) + rng.normal(0, SZUM)
            oceny.append({"uzytkownik_id": nr, "danie_id": int(danie["id"]), "ocena": na_ocene(s)})
    return pd.DataFrame(oceny)


def main():
    dania = wczytaj_dania()
    oceny = generuj_oceny(dania)
    oceny.to_csv(SCIEZKA_OCENY, index=False)
    print("Zapisano:", SCIEZKA_OCENY)
    print("Uzytkownicy:", LICZBA_UZYTKOWNIKOW, " oceny:", len(oceny))
    print("Rozklad ocen:")
    print(oceny["ocena"].value_counts().sort_index().to_string())
    print("Procent polubien (ocena 4-5): {:.1f}%".format(100 * (oceny["ocena"] >= 4).mean()))


if __name__ == "__main__":
    main()
