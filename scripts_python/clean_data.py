"""Warstwa czyszcząca: data_raw/ -> data_clean/.

Kroki dla każdej tabeli:
    1. spłaszczenie dwupoziomowych nagłówków,
    2. usunięcie powtórzonych wierszy nagłówkowych FBref,
    3. wydzielenie wierszy zbiorczych (Squad Total / Opponent Total) do osobnego pliku sum,
    4. konwersja typów oraz uzupełnienie braków z podziałem na licznik / wskaźnik / tekst.

Uruchomienie:  python scripts_python/clean_data.py
"""
import re
import sys

import pandas as pd

from config import DATA_CLEAN, PLIK_SUM, PODMIOTY_ZBIORCZE, TABELE

# Wskaźniki (na 90 minut, procenty, ilorazy): brak wartości oznacza brak danych, a nie zero
WSKAZNIK = re.compile(r"(%|/90|/Sh|/SoT|/MP|/Start|/Sub|Per_90|PPM|On-Off|GA90)")
KOLUMNY_TEKSTOWE = {"Notes", "Matches", "Match Report"}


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
        elif rodzaj != "terminarz" and not WSKAZNIK.search(kolumna):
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


def main():
    DATA_CLEAN.mkdir(exist_ok=True)
    przetworzono, sumy = 0, []
    for tabela in TABELE:
        if not tabela.sciezka_surowa.exists():
            print(f"Info: pominięto {tabela.nazwa} (brak pliku {tabela.sciezka_surowa.name} w data_raw)")
            continue
        surowa = pd.read_csv(tabela.sciezka_surowa, header=[0, 1] if tabela.wiele_poziomow else 0)
        czysta, sumy_tabeli, st = wyczysc_tabele(surowa, tabela)
        czysta.to_csv(tabela.sciezka_czysta, index=False, encoding="utf-8")
        sumy.append(sumy_tabeli)
        przetworzono += 1
        print(
            f"Zapisano: {tabela.sciezka_czysta.name} ({st['wiersze']} wierszy, "
            f"usunięto zbiorcze/powtórzone: {st['usuniete_zbiorcze']}, "
            f"braki: {st['braki_przed']} -> {st['braki_po']})"
        )
    if sumy:
        zapisz_sumy(pd.concat(sumy, ignore_index=True))
        print(f"Zapisano: {PLIK_SUM.name}")
    if not przetworzono:
        print("Błąd: brak plików surowych w data_raw")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
