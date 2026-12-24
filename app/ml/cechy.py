import numpy as np

KATEGORIE = ["makaron", "ryz", "kasze", "zupa", "salatka", "kanapka",
             "sniadanie", "danie_miesne", "danie_rybne", "danie_vegetarianska"]

CECHY_BINARNE = ["mieso", "ryba", "wege", "ostre"]

KOSZT = {"niski": 1, "sredni": 2, "wysoki": 3}

PROG_LUBI = 4  #ocena 4-5 = lubi, 1-3 = nie lubi
WYGLADZANIE = 2
DOMYSLNE_KALORIE = 500


def lubi(ocena):
    return 1 if int(ocena) >= PROG_LUBI else 0


def kalorie(danie):
    k = danie.get("kalorie")
    if k is None or k != k:
        return float(DOMYSLNE_KALORIE)
    return float(k)


def koszt(danie):
    return float(KOSZT.get(str(danie["koszt"]), 2))


def procent_wygladzony(lubiane, wszystkie, ogolny):
    return (lubiane + WYGLADZANIE * ogolny) / (wszystkie + WYGLADZANIE)


def profil_uzytkownika(oceny):
    #oceny: lista par (danie, ocena 1-5)
    pary = [(d, lubi(o)) for d, o in oceny]
    n = len(pary)
    ogolny = (sum(o for _, o in pary) + 1) / (n + 2)

    profil = {"ogolny": ogolny, "liczba_ocen": n}

    for kat in KATEGORIE:
        w_kat = [o for d, o in pary if d["kategoria"] == kat]
        profil["kat_" + kat] = procent_wygladzony(sum(w_kat), len(w_kat), ogolny)

    for cecha in CECHY_BINARNE:
        for wartosc in (0, 1):
            w_grupie = [o for d, o in pary if int(d[cecha]) == wartosc]
            profil[cecha + "_" + str(wartosc)] = procent_wygladzony(sum(w_grupie), len(w_grupie), ogolny)

    lubiane = [d for d, o in pary if o == 1]
    if lubiane:
        profil["sredni_czas_lubianych"] = float(np.mean([float(d["czas_przygotowania"]) for d in lubiane]))
        profil["srednie_kalorie_lubianych"] = float(np.mean([kalorie(d) for d in lubiane]))
        profil["sredni_koszt_lubianych"] = float(np.mean([koszt(d) for d in lubiane]))
    else:
        profil["sredni_czas_lubianych"] = 30.0
        profil["srednie_kalorie_lubianych"] = float(DOMYSLNE_KALORIE)
        profil["sredni_koszt_lubianych"] = 2.0

    return profil


def cechy_wiersza(danie, profil):
    w = {}
    w["czas_przygotowania"] = float(danie["czas_przygotowania"])
    w["kalorie"] = kalorie(danie)
    w["koszt"] = koszt(danie)
    for cecha in CECHY_BINARNE:
        w[cecha] = int(danie[cecha])
    for kat in KATEGORIE:
        w["jest_" + kat] = 1 if danie["kategoria"] == kat else 0

    w["gust_ogolny"] = profil["ogolny"]
    w["gust_kategoria"] = profil.get("kat_" + danie["kategoria"], profil["ogolny"])
    for cecha in CECHY_BINARNE:
        w["gust_" + cecha] = profil[cecha + "_" + str(int(danie[cecha]))]
    w["roznica_czasu"] = w["czas_przygotowania"] - profil["sredni_czas_lubianych"]
    w["roznica_kalorii"] = w["kalorie"] - profil["srednie_kalorie_lubianych"]
    w["roznica_kosztu"] = w["koszt"] - profil["sredni_koszt_lubianych"]
    return w
