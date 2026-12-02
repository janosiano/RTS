"""Warstwa czyszcząca: data_raw/ -> data_clean/.

Kroki dla każdej tabeli:
    1. spłaszczenie dwupoziomowych nagłówków,
    2. usunięcie powtórzonych wierszy nagłówkowych FBref,
    3. wydzielenie wierszy zbiorczych (Squad Total / Opponent Total) do osobnego pliku sum,
    4. konwersja typów oraz uzupełnienie braków z podziałem na licznik / wskaźnik / tekst.

Dla tabel całej Ekstraklasy dodatkowo dołączana jest kolumna Klub z nazwą kanoniczną z terminarza Widzewa
(moduł kluby), a w tabeli ligowej także kolumna Opponent używana przez model do łączenia siły rywala.

Uruchomienie:  python scripts_python/clean_data.py
"""
import re
import sys

import pandas as pd

import kluby
from config import DATA_CLEAN, NAZWA_WIDZEWA, PLIK_SUM, PLIK_TERMINARZA, PODMIOTY_ZBIORCZE, TABELE, TABELE_LIGI

# Wskaźniki (na 90 minut, procenty, ilorazy): brak wartości oznacza brak danych, a nie zero
WSKAZNIK = re.compile(r"(%|/90|/Sh|/SoT|/MP|/Start|/Sub|Per_90|PPM|On-Off|GA90)")
KOLUMNY_TEKSTOWE = {"Notes", "Matches", "Match Report"}
# Brak wartości w tych kolumnach nie oznacza zera (np. brak roku urodzenia)
KOLUMNY_BEZ_UZUPELNIENIA = {"Rk", "Age", "Born"}


def splaszcz_naglowki(df):
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [
            dol if gora.startswith("Unnamed") else f"{gora}_{dol}".replace(" ", "_")
            for gora, dol in df.columns
        ]
    return df


def usun_powtorzone_naglowki(df):
    pierwsza = df.columns[0]
    df = df[df[pierwsza].astype(str) != pierwsza]
    return df.dropna(how="all")


def wyodrebnij_sumy(df, tabela):
    """Oddziela wiersze zbiorcze od danych właściwych; sumy zwraca w formacie długim."""
    pusty = pd.DataFrame(columns=["tabela", "podmiot", "metryka", "wartosc"])
    if tabela.rodzaj == "log":
        # Ostatni wiersz tabeli logu to podsumowanie sezonu (brak daty meczu)
        return df.dropna(subset=[df.columns[0]]), pusty
    if tabela.rodzaj != "zawodnicy":
        return df, pusty
    maska = df["Player"].isin(PODMIOTY_ZBIORCZE)
    wiersze = []
    for _, wiersz in df[maska].iterrows():
        for metryka, wartosc in wiersz.drop("Player").items():
            liczba = pd.to_numeric(wartosc, errors="coerce")
            if pd.notna(liczba):
                wiersze.append((tabela.nazwa, PODMIOTY_ZBIORCZE[wiersz["Player"]], metryka, float(liczba)))
    sumy = pd.DataFrame(wiersze, columns=pusty.columns)
    return df[~maska], sumy


def konwertuj_liczby(df):
    for kolumna in df.columns:
        if kolumna in KOLUMNY_TEKSTOWE or pd.api.types.is_numeric_dtype(df[kolumna]):
            continue
        liczby = pd.to_numeric(df[kolumna], errors="coerce")
        # Kolumna jest liczbowa tylko wtedy, gdy żadna niepusta wartość nie jest tekstem
        if df[kolumna].notna().any() and liczby.notna().sum() == df[kolumna].notna().sum():
            df[kolumna] = liczby
    return df


def uzupelnij_braki(df, rodzaj):
    for kolumna in df.columns:
        if kolumna in KOLUMNY_TEKSTOWE or not pd.api.types.is_numeric_dtype(df[kolumna]):
            df[kolumna] = df[kolumna].astype("string").fillna("")
        elif rodzaj != "terminarz" and kolumna not in KOLUMNY_BEZ_UZUPELNIENIA and not WSKAZNIK.search(kolumna):
            # Licznik bez wpisu (zawodnik nie miał danego zdarzenia) to zero
            df[kolumna] = df[kolumna].fillna(0)
    return df


def zamien_na_calkowite(df):
    for kolumna in df.columns:
        szereg = df[kolumna]
        if pd.api.types.is_float_dtype(szereg) and not WSKAZNIK.search(kolumna):
            niepuste = szereg.dropna()
            if len(niepuste) and (niepuste == niepuste.round()).all():
                df[kolumna] = szereg.astype("Int64")
    return df


def wyczysc_tabele(df, tabela):
    """Zwraca (dane_czyste, sumy_druzynowe, statystyki) dla jednej tabeli."""
    df = splaszcz_naglowki(df.copy())
    df = usun_powtorzone_naglowki(df)
    df = kluby.spolszcz(df)
    wiersze_przed = len(df)
    df, sumy = wyodrebnij_sumy(df, tabela)
    df = konwertuj_liczby(df)
    braki_przed = int(df.isna().sum().sum())
    df = uzupelnij_braki(df, tabela.rodzaj)
    df = zamien_na_calkowite(df)
    statystyki = {
        "wiersze": len(df),
        "usuniete_zbiorcze": wiersze_przed - len(df),
        "braki_przed": braki_przed,
        "braki_po": int(df.isna().sum().sum()),
    }
    return df.reset_index(drop=True), sumy, statystyki


def zapisz_sumy(nowe):
    """Aktualizuje plik sum: zastępuje wiersze przetworzonych tabel, pozostałe zostawia."""
    if nowe.empty:
        return
    if PLIK_SUM.exists():
        stare = pd.read_csv(PLIK_SUM)
        stare = stare[~stare["tabela"].isin(nowe["tabela"].unique())]
        nowe = pd.concat([stare, nowe], ignore_index=True)
    nowe = nowe.sort_values(["tabela", "podmiot"], kind="stable")
    nowe.to_csv(PLIK_SUM, index=False, encoding="utf-8")


def rywale_ligowi():
    """Nazwy rywali Widzewa w meczach ligowych z terminarza (nazwy kanoniczne)."""
    if not PLIK_TERMINARZA.exists():
        return []
    terminarz = pd.read_csv(PLIK_TERMINARZA)
    return sorted(terminarz.loc[terminarz["Comp"] == "Ekstraklasa", "Opponent"].dropna().unique())


def dodaj_klub(df, tabela, rywale):
    """Dołącza kolumnę Klub (nazwa kanoniczna); w tabeli ligowej także Opponent dla modelu."""
    if "Squad" not in df.columns:
        return df
    nazwy = df["Squad"].astype("string").map(kluby.usun_vs)
    mapa = kluby.dopasuj(nazwy.dropna().unique(), rywale)
    miejsce = df.columns.get_loc("Squad") + 1
    df.insert(miejsce, "Klub", nazwy.map(mapa))
    if tabela.rodzaj == "tabela":
        df.insert(miejsce + 1, "Opponent", df["Klub"])
    return df


def zapisz_tabele(tabela, czysta, st):
    czysta.to_csv(tabela.sciezka_czysta, index=False, encoding="utf-8")
    print(
        f"Zapisano: {tabela.sciezka_czysta.name} ({st['wiersze']} wierszy, "
        f"usunięto zbiorcze/powtórzone: {st['usuniete_zbiorcze']}, "
        f"braki: {st['braki_przed']} -> {st['braki_po']})"
    )


def przetworz_widzewa():
    przetworzono, sumy = 0, []
    for tabela in TABELE:
        if not tabela.sciezka_surowa.exists():
            print(f"Info: pominięto {tabela.nazwa} (brak pliku {tabela.sciezka_surowa.name} w data_raw)")
            continue
        surowa = pd.read_csv(tabela.sciezka_surowa, header=[0, 1] if tabela.wiele_poziomow else 0)
        czysta, sumy_tabeli, st = wyczysc_tabele(surowa, tabela)
        zapisz_tabele(tabela, czysta, st)
        sumy.append(sumy_tabeli)
        przetworzono += 1
    if sumy:
        zapisz_sumy(pd.concat(sumy, ignore_index=True))
        print(f"Zapisano: {PLIK_SUM.name}")
    return przetworzono


def sprawdz_mapowanie_rywali(czysta, rywale):
    """Zwraca liczbę rywali z terminarza, których nie znaleziono w tabeli ligowej."""
    brak = kluby.niedopasowane(czysta["Klub"].dropna(), rywale)
    if brak:
        print(f"Błąd: rywale z terminarza bez dopasowania w tabeli ligowej: {', '.join(brak)}")
        print(f"  Info: nazwy w tabeli ligowej: {', '.join(czysta['Squad'].astype(str))}")
        print("  Info: uzupełnij ALIASY w scripts_python/kluby.py")
    else:
        print(f"Info: dopasowano nazwy wszystkich {len(rywale)} rywali z terminarza do tabeli ligowej")
    return len(brak)


def przetworz_lige():
    """Czyści tabele całej Ekstraklasy; zwraca (liczba przetworzonych, liczba błędów mapowania)."""
    rywale, przetworzono, bledy = rywale_ligowi(), 0, 0
    if not rywale:
        print(f"Info: brak {PLIK_TERMINARZA.name}, nazwy klubów nie zostaną zmapowane na terminarz")
    for tabela in TABELE_LIGI:
        if not tabela.sciezka_surowa.exists():
            print(f"Info: pominięto {tabela.nazwa} (brak pliku {tabela.sciezka_surowa.name} w data_raw)")
            continue
        surowa = pd.read_csv(tabela.sciezka_surowa, header=[0, 1] if tabela.wiele_poziomow else 0)
        czysta, _, st = wyczysc_tabele(surowa, tabela)
        czysta = dodaj_klub(czysta, tabela, rywale)
        if tabela.rodzaj == "tabela" and rywale:
            bledy += sprawdz_mapowanie_rywali(czysta, rywale)
        if NAZWA_WIDZEWA not in set(czysta.get("Klub", [])) and "Klub" in czysta.columns:
            print(f"Info: w {tabela.nazwa} nie znaleziono klubu '{NAZWA_WIDZEWA}'")
        zapisz_tabele(tabela, czysta, st)
        przetworzono += 1
    return przetworzono, bledy


def main():
    DATA_CLEAN.mkdir(exist_ok=True)
    przetworzono = przetworz_widzewa()
    liga, bledy = przetworz_lige()
    if not (przetworzono or liga):
        print("Błąd: brak plików surowych w data_raw")
        return 1
    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(main())
