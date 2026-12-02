# RTS – analiza Widzewa Łódź

Projekt zbiera statystyki RTS Widzew Łódź z serwisu [FBref](https://fbref.com), czyści je w Pythonie
i na ich podstawie analizuje formę drużyny w sezonie 2026/27 Ekstraklasy
(stan: 16 kolejek, 2026-12-02).

**Wnioski z analizy:** [analiza_wynikow.md](analiza_wynikow.md)

## Najważniejsze wyniki

Bilans po 16 kolejkach: 3 W, 8 D, 5 L, 17 punktów, bramki 23:22.

![Punkty po kolejkach](wykresy/01_punkty_po_kolejkach.png)

Widzew zremisował 8 meczów, a 12 z 16 spotkań rozstrzygnęło się różnicą najwyżej jednego gola.
Przy posiadaniu piłki co najmniej 50% drużyna wygrała tylko 1 z 10 meczów.

![Posiadanie a wynik](wykresy/03_posiadanie_a_wynik.png)

Pozostałe wykresy są w folderze [`wykresy/`](wykresy): bramki, bramki a xG, bilans xG, ustawienia, strzały zawodników i kartki.

## Struktura projektu

```
RTS/
├── analiza_wynikow.md       # wnioski i rekomendacje
├── analiza_python/
│   └── wykresy.py           # generuje wykresy z data_clean/
├── wykresy/                 # wygenerowane wykresy PNG
├── data_raw/                # surowe tabele zapisane przez scraper (bez zmian)
├── data_clean/              # dane po czyszczeniu (CSV) oraz sumy drużynowe
├── data_manual/             # dane wprowadzone ręcznie (xG i xGA)
├── scripts_python/
│   ├── config.py              # ścieżki warstw danych i definicje tabel FBref
│   ├── fbref_client.py        # sesja Chrome z przerwami między żądaniami
│   ├── scrape_fbref.py        # pobranie wszystkich tabel w jednej sesji do data_raw/
│   └── clean_data.py          # czyszczenie data_raw/ -> data_clean/
└── requirements.txt
```

## Uruchomienie

Wymagany jest Python 3.10+ i przeglądarka Chrome (tylko dla scraperów).

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
```

### Wykresy (nie wymaga pobierania danych)

Dane są już w repozytorium w `data_clean/`, więc wystarczy:

```bash
python analiza_python/wykresy.py
```

Wykresy zapisują się w folderze `wykresy/`.

### Odświeżenie danych

Skrypty korzystają ze ścieżek wyliczanych od katalogu głównego projektu, więc można je uruchamiać z dowolnego miejsca:

```bash
python scripts_python/scrape_fbref.py   # wszystkie tabele w jednej sesji Chrome do data_raw/
python scripts_python/clean_data.py     # czyszczenie data_raw/ -> data_clean/
```

Scraper otwiera okno Chrome. FBref chroni się Cloudflare, więc zabezpieczenie trzeba rozwiązać raz,
na początku sesji, i nacisnąć Enter w konsoli. Między stronami scraper zachowuje przerwy ograniczające
liczbę zapytań. Dla tabel bez pliku w `data_raw/` czyszczenie jest pomijane.

## Dane i ograniczenia

- Źródło statystyk: FBref. Dla Ekstraklasy FBref nie udostępnia xG ani minut goli.
- xG i xGA Widzewa (`data_manual/widzew_xg.csv`) są wpisane ręcznie z zewnętrznego serwisu statystycznego. To model
  jednego dostawcy, więc wartości mogą się różnić od innych źródeł. Scrapery nie pobierają xG, bo regulaminy
  serwisów z xG zabraniają automatycznego pobierania danych.
- 16 meczów to mała próba, więc wnioski są sygnałami, a nie dowodami.
- W tabelach zawodników FBref występują wiersze zbiorcze (`Squad Total`, `Opponent Total`). Czyszczenie wydziela je
  do pliku `data_clean/widzew_sumy_druzynowe.csv`, więc tabele zawodników zawierają wyłącznie zawodników.
- Braki w danych są uzupełniane świadomie: liczniki zerem, wskaźniki (na 90 minut, procenty) pozostają puste,
  a pola tekstowe dostają pusty ciąg.

## Technologie

Python, pandas, matplotlib, Selenium.
