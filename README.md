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
├── data_raw/                # surowe dane ze scrapera
├── data_clean/              # dane po czyszczeniu (CSV)
├── scripts_python/
│   ├── scraper_mecze.py       # statystyki zawodników
│   ├── scraper_terminarz.py   # terminarz i wyniki meczów
│   ├── scraper_dodatkowe.py   # strzały, bramkarze, czas gry, faule, logi meczowe
│   └── cleaner_mecze.py       # czyszczenie surowych danych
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

Skrypty używają ścieżek względnych, więc uruchamiaj je z folderu `scripts_python`:

```bash
cd scripts_python
python scraper_mecze.py        # surowe dane do data_raw/
python cleaner_mecze.py        # czyszczenie do data_clean/
python scraper_terminarz.py    # terminarz do data_clean/
python scraper_dodatkowe.py    # pozostałe tabele do data_clean/
```

Scrapery otwierają okno Chrome. FBref chroni się Cloudflare, więc trzeba rozwiązać
zabezpieczenie w przeglądarce, poczekać na załadowanie strony i nacisnąć Enter w konsoli.

## Dane i ograniczenia

- Źródło statystyk: FBref. Dla Ekstraklasy FBref nie udostępnia xG ani minut goli.
- xG i xGA Widzewa (`data_clean/widzew_xg.csv`) są wpisane ręcznie z zewnętrznego serwisu statystycznego. To model
  jednego dostawcy, więc wartości mogą się różnić od innych źródeł. Scrapery nie pobierają xG, bo regulaminy
  serwisów z xG zabraniają automatycznego pobierania danych.
- 16 meczów to mała próba, więc wnioski są sygnałami, a nie dowodami.
- W tabelach zawodników FBref występują wiersze zbiorcze (`Squad Total`, `Opponent Total`), które trzeba
  pomijać przy analizie na poziomie zawodników.

## Technologie

Python, pandas, matplotlib, Selenium.
