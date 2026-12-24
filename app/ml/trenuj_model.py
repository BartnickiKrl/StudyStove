#trening i porownanie modeli, wyniki do dokumentacji
from pathlib import Path
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, confusion_matrix

from app.ml.cechy import profil_uzytkownika, cechy_wiersza, lubi
from app.ml.generuj_dane import wczytaj_dania, generuj_oceny

FOLDER = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = FOLDER / "wyniki_modelu.txt"

CZESC_HISTORII = 0.6


def zbuduj_tabele(dania, oceny):
    #historia ocen -> gust uzytkownika, reszta ocen -> to przewidujemy
    slownik_dan = dania.set_index("id").to_dict("index")
    wiersze = []
    for uzytkownik, grupa in oceny.groupby("uzytkownik_id"):
        lista = [(slownik_dan[r.danie_id], int(r.ocena)) for r in grupa.itertuples()]
        granica = int(len(lista) * CZESC_HISTORII)
        historia, nowe = lista[:granica], lista[granica:]
        profil = profil_uzytkownika(historia)
        for danie, ocena in nowe:
            w = cechy_wiersza(danie, profil)
            w["lubi"] = lubi(ocena)
            w["uzytkownik_id"] = uzytkownik
            wiersze.append(w)
    return pd.DataFrame(wiersze)


def nowy_model():
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))


def wytrenuj(dania=None, oceny=None):
    #model koncowy na wszystkich danych, uzywany w aplikacji
    if dania is None:
        dania = wczytaj_dania()
    if oceny is None:
        oceny = generuj_oceny(dania)
    tabela = zbuduj_tabele(dania, oceny)
    kolumny = [k for k in tabela.columns if k not in ("lubi", "uzytkownik_id")]
    model = nowy_model()
    model.fit(tabela[kolumny], tabela["lubi"])
    return {"model": model, "kolumny": kolumny}


def ocen(nazwa, model, X_test, y_test):
    przew = model.predict(X_test)
    szanse = model.predict_proba(X_test)[:, 1]
    return {
        "nazwa": nazwa,
        "dokladnosc": accuracy_score(y_test, przew),
        "f1": f1_score(y_test, przew),
        "auc": roc_auc_score(y_test, szanse),
        "macierz": confusion_matrix(y_test, przew),
    }


def main():
    dania = wczytaj_dania()
    oceny = generuj_oceny(dania)
    tabela = zbuduj_tabele(dania, oceny)
    kolumny = [k for k in tabela.columns if k not in ("lubi", "uzytkownik_id")]
    X, y, grupy = tabela[kolumny], tabela["lubi"], tabela["uzytkownik_id"]

    podzial = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    idx_tren, idx_test = next(podzial.split(X, y, grupy))
    X_tren, X_test = X.iloc[idx_tren], X.iloc[idx_test]
    y_tren, y_test = y.iloc[idx_tren], y.iloc[idx_test]

    modele = {
        "Regresja logistyczna": nowy_model(),
        "Las losowy": RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=42),
    }

    czestsza = int(y_tren.mean() >= 0.5)
    bazowa = (y_test == czestsza).mean()

    linie = [
        "Liczba przykladow: {} (trening {}, test {})".format(len(tabela), len(X_tren), len(X_test)),
        "Dokladnosc bazowa (zawsze ta sama odpowiedz): {:.3f}".format(bazowa),
        "",
    ]
    for nazwa, model in modele.items():
        model.fit(X_tren, y_tren)
        w = ocen(nazwa, model, X_test, y_test)
        linie += [
            nazwa,
            "  dokladnosc: {:.3f}".format(w["dokladnosc"]),
            "  F1:         {:.3f}".format(w["f1"]),
            "  AUC:        {:.3f}".format(w["auc"]),
            "  macierz pomylek [[TN FP] [FN TP]]: " + str(w["macierz"].tolist()),
            "",
        ]

    las = modele["Las losowy"]
    waznosci = sorted(zip(kolumny, las.feature_importances_), key=lambda p: -p[1])[:8]
    linie.append("Najwazniejsze cechy (las losowy):")
    for nazwa, waga in waznosci:
        linie.append("  {}: {:.3f}".format(nazwa, waga))

    tekst = "\n".join(linie)
    print(tekst)
    SCIEZKA_WYNIKOW.write_text(tekst, encoding="utf-8")


if __name__ == "__main__":
    main()
