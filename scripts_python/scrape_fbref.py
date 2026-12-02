"""Pobiera tabele Widzewa z FBref w jednej sesji Chrome i zapisuje je bez zmian do data_raw/.

Uruchomienie:  python scripts_python/scrape_fbref.py
Wymagane ręczne rozwiązanie zabezpieczenia Cloudflare w oknie przeglądarki.
"""
import io
import sys

import pandas as pd
from selenium.common.exceptions import TimeoutException

from config import DATA_RAW, STRONA_DRUZYNY, TABELE
from fbref_client import SesjaFBref


def pogrupuj_po_stronach(tabele):
    strony = {}
    for tabela in tabele:
        strony.setdefault(tabela.strona, []).append(tabela)
    return strony


def zapisz_surowa(tabela, html):
    dopasowane = pd.read_html(io.StringIO(html), match=tabela.fraza)
    df = dopasowane[tabela.indeks]
    df.to_csv(tabela.sciezka_surowa, index=False, encoding="utf-8")
    print(f"  Zapisano: {tabela.sciezka_surowa.name} ({len(df)} wierszy)")


def main():
    DATA_RAW.mkdir(exist_ok=True)
    niepowodzenia = []
    with SesjaFBref() as sesja:
        sesja.otworz_i_potwierdz(STRONA_DRUZYNY)
        for strona, tabele in pogrupuj_po_stronach(TABELE).items():
            print(f"Info: {strona}")
            try:
                html = sesja.pobierz_html(strona, sorted({t.fraza for t in tabele}))
            except TimeoutException:
                print("  Błąd: nie załadowano tabel w limicie czasu (możliwe zabezpieczenie Cloudflare)")
                niepowodzenia.extend(t.nazwa for t in tabele)
                continue
            for tabela in tabele:
                try:
                    zapisz_surowa(tabela, html)
                except (ValueError, IndexError):
                    print(f"  Błąd: brak tabeli '{tabela.nazwa}' (fraza '{tabela.fraza}')")
                    niepowodzenia.append(tabela.nazwa)
    if niepowodzenia:
        print(f"\nBłąd: nie pobrano tabel: {', '.join(niepowodzenia)}")
        return 1
    print(f"\nZapisano: {len(TABELE)} tabel w {DATA_RAW}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
