"""Pobiera tabele całej Ekstraklasy z FBref (sezon 2026/27) w jednej sesji Chrome i zapisuje je do data_raw/.

Zakres: tabela ligowa, statystyki drużynowe (standardowe, strzały, bramkarze, różne; "dla" i "przeciw")
oraz statystyki wszystkich zawodników (standardowe, strzały, czas gry).

Uruchomienie:  python scripts_python/scraper_ekstraklasa.py
Wymagane ręczne rozwiązanie zabezpieczenia Cloudflare w oknie przeglądarki. Dalej:
python scripts_python/clean_data.py
"""
import io
import re
import sys

import pandas as pd
from bs4 import BeautifulSoup
from selenium.common.exceptions import TimeoutException

from config import BAZA_LIGI, DATA_RAW, TABELE_LIGI
from fbref_client import SesjaFBref


def pogrupuj_po_stronach(tabele):
    strony = {}
    for tabela in tabele:
        strony.setdefault(tabela.strona, []).append(tabela)
    return strony


def znajdz_tabele(html, wzorzec_id):
    """Zwraca pierwszą tabelę o pasującym id; zwraca też listę wszystkich id (do diagnostyki).

    FBref umieszcza część tabel w komentarzach HTML, więc znaczniki komentarzy są usuwane przed parsowaniem.
    """
    soup = BeautifulSoup(html.replace("<!--", "").replace("-->", ""), "lxml")
    wzorzec = re.compile(wzorzec_id)
    tabele = soup.find_all("table", id=True)
    for element in tabele:
        if wzorzec.search(element["id"]):
            return pd.read_html(io.StringIO(str(element)))[0], [t["id"] for t in tabele]
    return None, [t["id"] for t in tabele]


def zapisz_surowa(tabela, html):
    df, dostepne_id = znajdz_tabele(html, tabela.wzorzec_id)
    if df is None:
        print(f"  Błąd: brak tabeli '{tabela.nazwa}' (wzorzec id '{tabela.wzorzec_id}')")
        print(f"  Info: id tabel na stronie: {', '.join(dostepne_id) or 'brak'}")
        return False
    df.to_csv(tabela.sciezka_surowa, index=False, encoding="utf-8")
    print(f"  Zapisano: {tabela.sciezka_surowa.name} ({len(df)} wierszy)")
    return True


def main():
    DATA_RAW.mkdir(exist_ok=True)
    niepowodzenia = []
    strony = pogrupuj_po_stronach(TABELE_LIGI)
    with SesjaFBref() as sesja:
        sesja.otworz_i_potwierdz(next(iter(strony)), "Naciśnij Enter, gdy widoczna jest tabela ligowa...")
        for strona, tabele in strony.items():
            print(f"Info: {strona}")
            try:
                html = sesja.pobierz_html(strona, sorted({t.fraza for t in tabele}))
            except TimeoutException:
                print("  Błąd: nie załadowano tabel w limicie czasu (możliwe zabezpieczenie Cloudflare)")
                niepowodzenia.extend(t.nazwa for t in tabele)
                continue
            for tabela in tabele:
                if not zapisz_surowa(tabela, html):
                    niepowodzenia.append(tabela.nazwa)
    if niepowodzenia:
        print(f"\nBłąd: nie pobrano tabel: {', '.join(niepowodzenia)} (adres bazowy: {BAZA_LIGI})")
        return 1
    print(f"\nZapisano: {len(TABELE_LIGI)} tabel w {DATA_RAW}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
