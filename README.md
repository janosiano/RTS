# RTS Widzew Łódź: analiza wyników i jakości szans

Niezależny projekt analityczny (portfolio, użytek niekomercyjny i edukacyjny) o formie RTS Widzew Łódź w Ekstraklasie 2026/27. Pełny pipeline w Pythonie: pobranie statystyk meczowych, czyszczenie danych, benchmark całej Ekstraklasy, kontrola siły rywala, model oczekiwanych punktów na podstawie xG i xGA, symulacja Monte Carlo, prototyp narzędzia skautingowego, wykresy, analiza tekstowa i 4-stronicowy raport PDF. Projekt nie jest związany z klubem.

**Raport wykonawczy (PDF):** [raport/Widzew_Lodz_Raport_Analityczny_2026_27.pdf](raport/Widzew_Lodz_Raport_Analityczny_2026_27.pdf)
**Pełna analiza i hipotezy do weryfikacji:** [analiza_wynikow.md](analiza_wynikow.md)

## Najważniejsze wyniki

<!-- METRYKI:START -->
| Wskaźnik | Wartość |
|---|---|
| Punkty (rzeczywiste / oczekiwane z xG i xGA) | 20 / 22,25 |
| Bilans bramek | 27:26 (W–R–P 4–8–6) |
| xG / xGA / bilans xG | 26,04 / 31,76 / −5,72 |
| Monte Carlo: P(punkty ≤ rzeczywiste), przedział 5–95% | 37,37%, 14–31 pkt |
| Bilans xG do 10. kolejki / później | +2,32 / −8,04 |
| Bilans xG na mecz: 4-1-4-1 / pozostałe ustawienia | −0,85 / +0,52 |
| Bilans xG na mecz w 4-1-4-1 po kontroli siły rywala i miejsca meczu (OLS, n = 18) | −1,35 (p = 0,01) |
| Pozycja w Ekstraklasie | 14. miejsce na 18 klubów (20 pkt) |
| Stan danych | 18. kolejka (2026-12-12) |
<!-- METRYKI:END -->

Tabela i cała analiza są generowane z jednego pliku metryk (`data_clean/metryki_podsumowanie.json`), więc liczby w README, wykresach, analizie i raporcie PDF są zawsze spójne.

<table>
  <tr>
    <td width="50%"><img src="wykresy/08_bilans_xg.png" alt="Bilans xG po kolejkach"></td>
    <td width="50%"><img src="wykresy/09_srednia_kroczaca_xg_xga.png" alt="Średnia krocząca xG i xGA"></td>
  </tr>
  <tr>
    <td width="50%"><img src="wykresy/11_liga_strzaly.png" alt="Strzały oddane i dopuszczone w Ekstraklasie"></td>
    <td width="50%"><img src="wykresy/14_skauting_shortlista.png" alt="Prototyp skautingu: shortlista"></td>
  </tr>
</table>

## Architektura

```mermaid
flowchart LR
    FB[FBref] -->|scrape_fbref.py| RAW[data_raw]
    RAW -->|clean_data.py| CLEAN[data_clean]
    FB -->|scraper_ekstraklasa.py| RAW
    MAN[data_manual: xG i xGA] --> MODEL
    CLEAN --> MODEL[model_statystyczny.py]
    CLEAN --> BENCH[benchmark_i_skauting.py]
    BENCH --> JSONB[metryki_benchmark.json]
    BENCH --> SHORT[shortlista skautingowa]
    JSONB --> ANA
    JSONB --> PDF
    MODEL --> JSON[metryki_podsumowanie.json]
    JSON --> WYK[wykresy.py]
    JSON --> ANA[generuj_analize.py]
    WYK --> PNG[wykresy PNG]
    ANA --> MD[analiza_wynikow.md]
    PNG --> PDF[generuj_raport_pdf.py]
    MD --> PDF
    JSON --> PDF
    PDF --> RAPORT[raport PDF]
```

Warstwy danych są rozdzielone: `data_raw/` zawiera surowe tabele bez zmian (tworzone lokalnie przez scrapery, poza repozytorium), `data_clean/` dane po czyszczeniu, a `data_manual/` dane wprowadzone ręcznie (xG i xGA).

## Model statystyczny

Wszystkie metryki liczy `analiza_python/model_statystyczny.py` i zapisuje do JSON.

- **Oczekiwane punkty (xPts).** Dla każdego meczu niezależne rozkłady Poissona z xG i xGA jako średnimi liczby goli obu drużyn. Z macierzy wyników wynikają prawdopodobieństwa wygranej, remisu i porażki, a z nich oczekiwane punkty. Wynik porównywany jest z punktami rzeczywistymi oraz z punktami z bilansu bramek (ten sam model ze średnimi sezonowymi).
- **Symulacja Monte Carlo.** Losowanie wyniku każdego meczu z tych samych rozkładów (10 000 przebiegów, stałe ziarno, wynik odtwarzalny). Daje rozkład punktów przy danej jakości szans i prawdopodobieństwo wyniku nie wyższego niż rzeczywisty.
- **Średnia krocząca** (okno 5 meczów) dla xG, xGA i ich bilansu.
- **Korelacje** posiadania piłki z xG, xGA i bilansem xG (Pearson i Spearman z p-value), z adnotacją o małej próbie.
- **Analiza ustawień i kontrola siły rywala.** Porównanie bilansu xG w ustawieniu 4-1-4-1 i w pozostałych (dom/wyjazd, formacja rywala, test Manna-Whitneya). Siła rywala to punkty na mecz w lidze bez meczu z Widzewem (z tabeli całej Ekstraklasy). Regresja OLS bilansu xG w meczu od ustawienia, siły rywala i miejsca meczu pokazuje, czy różnica utrzymuje się po uwzględnieniu klasy przeciwnika (z zastrzeżeniem o małej próbie).
- **Benchmark ligowy** (`benchmark_i_skauting.py`). Wskaźniki na mecz dla 18 klubów, wykresy kwadrantowe (strzały i gole oddane/dopuszczone) oraz profil percentylowy Widzewa (100 = najlepszy w lidze, skala odwrócona dla wskaźników „mniej = lepiej”).
- **Mini-skauting (Proof of Concept).** Pula: zawodnicy z pozycją FW z co najmniej 450 minutami. Wynik 0-100 to średnia ważona percentyli wskaźników na 90 minut (gole bez karnych, strzały, strzały celne, asysty, celność, konwersja). Kandydaci spoza Widzewa, flaga wieku do 25 lat, shortlista TOP 10 w `data_clean/skauting_shortlista.csv`. To filtr wstępny na danych publicznych, gotowy do skalowania na dane eventowe (Wyscout, StatsBomb, Opta) i inne ligi.
- **Zawodnicy na 90 minut** (próg minut, bez bramkarzy): strzały, celne strzały, konwersja, faule i kartki.

## Struktura repozytorium

```
RTS/
├── scripts_python/            # ETL
│   ├── config.py              # ścieżki warstw danych i definicje tabel FBref
│   ├── fbref_client.py        # sesja Chrome z przerwami między żądaniami
│   ├── scrape_fbref.py        # tabele Widzewa w jednej sesji do data_raw/
│   ├── scraper_ekstraklasa.py # tabele całej ligi (tabela, drużyny, zawodnicy) do data_raw/
│   ├── kluby.py               # mapowanie nazw klubów (tabela ligowa a terminarz)
│   └── clean_data.py          # czyszczenie data_raw/ do data_clean/
├── analiza_python/
│   ├── model_statystyczny.py  # metryki, xPts, Monte Carlo, korelacje
│   ├── benchmark_i_skauting.py # benchmark ligowy, wykresy 11-14, shortlista skautingowa
│   ├── wykresy.py             # wykresy 300 DPI w stylu klubowym
│   ├── szablon_analizy.md     # szablon analizy (liczby jako placeholdery)
│   ├── generuj_analize.py     # analiza_wynikow.md i tabela w README z metryk
│   └── generuj_raport_pdf.py  # raport PDF przez headless Chrome
├── data_raw/                  # surowe tabele (lokalnie, w .gitignore)
├── data_clean/                # dane po czyszczeniu i metryki
├── data_manual/               # xG i xGA wprowadzone ręcznie
├── wykresy/                   # wykresy PNG
├── raport/                    # raport PDF
├── analiza_wynikow.md         # analiza i hipotezy do weryfikacji
└── requirements.txt
```

## Uruchomienie

Wymagany jest Python 3.10+ oraz przeglądarka Chrome (scraper i generowanie PDF).

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
```

Dane są w repozytorium, więc analizę można odtworzyć bez pobierania:

```bash
python analiza_python/model_statystyczny.py   # metryki do data_clean/metryki_podsumowanie.json
python analiza_python/benchmark_i_skauting.py # benchmark ligowy, shortlista, wykresy 11-14
python analiza_python/wykresy.py              # wykresy do wykresy/
python analiza_python/generuj_analize.py      # analiza_wynikow.md i tabela w README
python analiza_python/generuj_raport_pdf.py   # raport/Widzew_Lodz_Raport_Analityczny_2026_27.pdf
```

Odświeżenie danych:

```bash
python scripts_python/scrape_fbref.py   # tabele Widzewa w jednej sesji Chrome do data_raw/
python scripts_python/scraper_ekstraklasa.py   # tabele całej Ekstraklasy do data_raw/
python scripts_python/clean_data.py     # czyszczenie data_raw/ do data_clean/
```

Scraper otwiera okno Chrome. FBref chroni się Cloudflare, więc zabezpieczenie trzeba rozwiązać raz na początku sesji i nacisnąć Enter w konsoli. Między stronami scraper zachowuje przerwy ograniczające liczbę zapytań. Plik z xG i xGA (`data_manual/widzew_xg.csv`) należy uzupełniać ręcznie. Czyszczenie pomija tabele, dla których nie ma pliku w `data_raw/`. Ścieżka do Chrome może być ustawiona zmienną `CHROME_PATH`.

## Dane, źródła i atrybucja

- Dane publiczne FBref / Sports Reference, użycie wyłącznie niekomercyjne (portfolio). Statystyki meczowe Widzewa oraz tabela, statystyki drużynowe i zawodnicze całej Ekstraklasy: FBref / Sports Reference. Dla Ekstraklasy FBref nie udostępnia xG ani minut goli.
- xG i xGA: ręcznie wprowadzone dane z zewnętrznego modelu statystycznego. To model jednego dostawcy, więc wartości mogą się różnić od innych źródeł. Scraper nie pobiera xG, bo regulaminy serwisów z xG zabraniają automatycznego pobierania danych.
- Projekt ma charakter niekomercyjny i edukacyjny.
- Tabele zawodników zawierają wyłącznie zawodników. Wiersze zbiorcze FBref (`Squad Total`, `Opponent Total`) czyszczenie wydziela do `data_clean/widzew_sumy_druzynowe.csv`.
- Braki w danych są uzupełniane świadomie: liczniki zerem, wskaźniki (na 90 minut, procenty) pozostają puste, a pola tekstowe dostają pusty ciąg.

## Ograniczenia i dalszy rozwój

- Próba obejmuje kilkanaście meczów, więc wnioski są sygnałami do weryfikacji, a p-value mają charakter opisowy.
- Siła rywala to punkty na mecz z kilkunastu kolejek, więc jest przybliżeniem klasy przeciwnika, a regresja przy tak małej próbie ma charakter opisowy.
- Wynik skautingowy nie uwzględnia klasy zespołu, roli taktycznej ani jakości szans (FBref nie udostępnia xG dla Ekstraklasy); shortlista wskazuje profile do obejrzenia na wideo, a nie rekomendacje transferowe.
- Brak minut goli i danych eventowych (lokalizacja strat, sekwencje, stałe fragmenty), które pozwoliłyby zweryfikować hipotezy z analizy.

## Technologie

Python, pandas, NumPy, SciPy, matplotlib, adjustText, Pillow, Selenium, headless Chrome.

## Licencja

© 2026 janosiano. Wszelkie prawa zastrzeżone. Projekt udostępniony wyłącznie do wglądu; kopiowanie i wykorzystanie bez zgody autora jest zabronione. Szczegóły w pliku [LICENSE](LICENSE).
