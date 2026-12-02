"""Generuje analiza_wynikow.md z szablonu i pliku data_clean/metryki_podsumowanie.json.

Uruchomienie:  python analiza_python/generuj_analize.py   (najpierw model_statystyczny.py)

Szablon (szablon_analizy.md) nie może zawierać liczb wpisanych ręcznie: wszystkie wartości są
placeholderami {{ sciezka.do.wartosci|format }} czytanymi z pliku metryk, więc tekst analizy,
wykresy i raport PDF zawsze pokazują te same liczby.

Formaty: f2 (dwa miejsca po przecinku), f2s (ze znakiem), int, tys (separator tysięcy), proc0 / proc2 (ułamek jako procent),
pp2 (wartość już w procentach), bez formatu (tekst).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SZABLON = ROOT / "analiza_python" / "szablon_analizy.md"
METRYKI = ROOT / "data_clean" / "metryki_podsumowanie.json"
METRYKI_BENCHMARK = ROOT / "data_clean" / "metryki_benchmark.json"
WYNIK = ROOT / "analiza_wynikow.md"
README = ROOT / "README.md"
ZNACZNIK_START, ZNACZNIK_KONIEC = "<!-- METRYKI:START -->", "<!-- METRYKI:END -->"
BLOK_README = """| Wskaźnik | Wartość |
|---|---|
| Punkty (rzeczywiste / oczekiwane z xG i xGA) | {{ bilans.punkty|int }} / {{ punkty_oczekiwane.xpts_z_xg|f2 }} |
| Bilans bramek | {{ bilans.gole_zdobyte|int }}:{{ bilans.gole_stracone|int }} (W–R–P {{ bilans.w|int }}–{{ bilans.d|int }}–{{ bilans.l|int }}) |
| xG / xGA / bilans xG | {{ xg.xg|f2 }} / {{ xg.xga|f2 }} / {{ xg.xgd|f2s }} |
| Monte Carlo: P(punkty ≤ rzeczywiste), przedział {{ monte_carlo.poziom_dolny|int }}–{{ monte_carlo.poziom_gorny|int }}% | {{ monte_carlo.p_nie_wiecej_niz_rzeczywiste|proc2 }}, {{ monte_carlo.percentyl_5|int }}–{{ monte_carlo.percentyl_95|int }} pkt |
| Bilans xG do {{ xg.przelom.kolejka_przelomu|int }}. kolejki / później | {{ xg.przelom.przed.xgd|f2s }} / {{ xg.przelom.po.xgd|f2s }} |
| Bilans xG na mecz: {{ formacje.analizowana }} / pozostałe ustawienia | {{ formacje.grupy.4-1-4-1.xgd_na_mecz|f2s }} / {{ formacje.grupy.pozostale.xgd_na_mecz|f2s }} |
| Bilans xG na mecz w 4-1-4-1 po kontroli siły rywala i miejsca meczu (OLS, n = {{ formacje.sila_rywala.n_meczow|int }}) | {{ formacje.sila_rywala.regresja.pelne.formacja.b|f2s }} (p = {{ formacje.sila_rywala.regresja.pelne.formacja.p|f2 }}) |
| Pozycja w Ekstraklasie | {{ benchmark.tabela.miejsce|int }}. miejsce na {{ benchmark.tabela.liczba_klubow|int }} klubów ({{ benchmark.tabela.punkty|int }} pkt) |
| Stan danych | {{ meta.stan_na_kolejke|int }}. kolejka ({{ meta.data_ostatniego_meczu }}) |"""

PLACEHOLDER = re.compile(r"\{\{\s*([\w.\-]+)\s*(?:\|\s*(\w+))?\s*\}\}")
FORMATY = {
    "f2": lambda x: f"{x:.2f}".replace(".", ",").replace("-", "−"),
    "f2s": lambda x: f"{x:+.2f}".replace(".", ",").replace("-", "−"),
    "int": lambda x: str(int(round(x))),
    "tys": lambda x: f"{int(round(x)):,}".replace(",", " "),
    "proc0": lambda x: f"{x * 100:.0f}%",
    "proc2": lambda x: f"{x * 100:.2f}%".replace(".", ","),
    "pp2": lambda x: f"{x:.2f}%".replace(".", ","),
}
# Fragmenty szablonu niebędące metrykami: numeracja list, nazwy ustawień, jednostka "90 minut"
DOZWOLONE_WZORCE = (r"^\s*\d+\.\s", r"\b\d-\d(?:-\d)+\b", r"90 minut\w*")


def pobierz(metryki, sciezka):
    wartosc = metryki
    for klucz in sciezka.split("."):
        wartosc = wartosc[int(klucz)] if isinstance(wartosc, list) else wartosc[klucz]
    return wartosc


def teksty_pochodne(m):
    """Krótkie frazy zależne od wartości metryk (formułowane z danych, nie wpisane ręcznie)."""
    p = m["monte_carlo"]["p_nie_wiecej_niz_rzeczywiste"]
    if p < 0.05:
        ocena = "jest wynikiem rzadkim przy tej jakości szans"
    elif p > 0.95:
        ocena = "jest wynikiem wyraźnie wyższym od oczekiwań"
    else:
        ocena = "mieści się w typowym rozrzucie dla tej jakości szans"

    def mecze(lista):
        return "; ".join(f"{w['rywal']} {w['wynik']}, {w['kolejka']}. kolejka" for w in lista) or "brak"

    sila = m["formacje"]["sila_rywala"]
    if sila["dostepna"]:
        f2, f2s = FORMATY["f2"], FORMATY["f2s"]
        s, r = sila["srednia_ppm_rywala"], sila["regresja"]
        forma = m["formacje"]["analizowana"]
        utrzymuje = r["pelne"]["formacja"]["p"] < 0.05 and r["pelne"]["formacja"]["b"] < 0
        wniosek = ("różnica utrzymuje się po uwzględnieniu klasy rywala i miejsca meczu, ale przy tak małej próbie "
                   "jest sygnałem do weryfikacji, a nie dowodem" if utrzymuje else
                   "po uwzględnieniu klasy rywala i miejsca meczu różnica nie jest już wyraźna statystycznie")
        tekst_sily = (
            f"Kontrola siły rywala ({sila['miara']}): {f2(s[forma])} w meczach {forma} wobec {f2(s['pozostale'])} "
            f"w pozostałych (test Manna-Whitneya: p = {f2(sila['mann_whitney_ppm_p'])}). Regresja OLS bilansu xG w meczu "
            f"(n = {sila['n_meczow']}): współczynnik przy ustawieniu {forma} wynosi {f2s(r['proste']['formacja']['b'])} "
            f"bez kontroli, {f2s(r['z_sila']['formacja']['b'])} po dodaniu siły rywala "
            f"(p = {f2(r['z_sila']['formacja']['p'])}) i {f2s(r['pelne']['formacja']['b'])} po dodaniu miejsca meczu "
            f"(p = {f2(r['pelne']['formacja']['p'])}, 95% CI {f2s(r['pelne']['formacja']['ci_dol'])} do "
            f"{f2s(r['pelne']['formacja']['ci_gora'])}); {wniosek}.")
        wymaganie = (("Kontrola siły rywala i miejsca meczu nie wyjaśnia różnicy, więc pozostają przyczyny taktyczne "
                      "i personalne.") if utrzymuje else
                     "Po kontroli siły rywala różnica słabnie, więc może wynikać z klasy przeciwników; potrzebna większa próba.")
        brak = ""
    else:
        tekst_sily = sila["uwaga"]
        wymaganie = "Wymaga to punktów na mecz rywali z tabeli ligowej i porównania spotkań z rywalami o podobnej sile."
        brak = " oraz tabeli ligowej (siła rywala)"
    return {
        "ocena_monte_carlo": ocena,
        "samobojcze_widzew": mecze(m["gole_samobojcze"]["mecze_widzew"]),
        "samobojcze_rywale": mecze(m["gole_samobojcze"]["mecze_rywale"]),
        "sila_rywala": tekst_sily,
        "wymaganie_tabeli": wymaganie,
        "brak_tabeli": brak,
    }


def znajdz_wpisane_liczby(szablon):
    """Zwraca linie szablonu z cyframi spoza placeholderów i dozwolonych wzorców."""
    problemy = []
    for numer, linia in enumerate(szablon.splitlines(), 1):
        if linia.lstrip().startswith(("![", "<!--")):
            continue
        tekst = PLACEHOLDER.sub("", linia)
        for wzorzec in DOZWOLONE_WZORCE:
            tekst = re.sub(wzorzec, "", tekst)
        if re.search(r"\d", tekst):
            problemy.append((numer, linia.strip()[:90]))
    return problemy


def renderuj(szablon, kontekst):
    def podstaw(dopasowanie):
        sciezka, format_ = dopasowanie.group(1), dopasowanie.group(2)
        try:
            wartosc = pobierz(kontekst, sciezka)
        except (KeyError, IndexError, ValueError) as blad:
            raise SystemExit(f"Błąd: brak wartości '{sciezka}' w metrykach ({blad!r})")
        if format_ is None:
            return str(wartosc)
        if format_ not in FORMATY:
            raise SystemExit(f"Błąd: nieznany format '{format_}' dla '{sciezka}'")
        return FORMATY[format_](wartosc)

    return PLACEHOLDER.sub(podstaw, szablon)


def aktualizuj_readme(kontekst):
    """Wstawia tabelę kluczowych liczb do README między znacznikami METRYKI."""
    if not README.exists():
        return
    tekst = README.read_text(encoding="utf-8")
    if ZNACZNIK_START not in tekst or ZNACZNIK_KONIEC not in tekst:
        print("Info: README bez znaczników METRYKI, pominięto aktualizację tabeli")
        return
    blok = renderuj(BLOK_README, kontekst)
    nowy = re.sub(re.escape(ZNACZNIK_START) + r".*?" + re.escape(ZNACZNIK_KONIEC),
                  lambda _: "\n".join([ZNACZNIK_START, blok, ZNACZNIK_KONIEC]), tekst, flags=re.S)
    README.write_text(nowy, encoding="utf-8", newline="\n")
    print(f"Zapisano: {README}")


def wczytaj_kontekst():
    """Metryki główne i benchmarkowe oraz frazy pochodne w jednym słowniku dla szablonu."""
    if not METRYKI.exists():
        raise SystemExit("Błąd: brak metryki_podsumowanie.json, najpierw uruchom model_statystyczny.py")
    if not METRYKI_BENCHMARK.exists():
        raise SystemExit("Błąd: brak metryki_benchmark.json, najpierw uruchom benchmark_i_skauting.py")
    metryki = json.loads(METRYKI.read_text(encoding="utf-8"))
    benchmark = json.loads(METRYKI_BENCHMARK.read_text(encoding="utf-8"))
    return {**metryki, "benchmark": benchmark, "teksty": teksty_pochodne(metryki)}


def main():
    szablon = SZABLON.read_text(encoding="utf-8")
    problemy = znajdz_wpisane_liczby(szablon)
    if problemy:
        for numer, linia in problemy:
            print(f"Błąd: liczba wpisana w szablonie (linia {numer}): {linia}")
        return 1
    kontekst = wczytaj_kontekst()
    tekst = renderuj(szablon, kontekst)
    tekst = re.sub(r"<!--.*?-->\n", "", tekst, flags=re.S)
    WYNIK.write_text(tekst, encoding="utf-8", newline="\n")
    print(f"Zapisano: {WYNIK}")
    aktualizuj_readme(kontekst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
