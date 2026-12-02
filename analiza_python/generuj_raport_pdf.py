"""Generuje raport wykonawczy PDF (raport/Widzew_Lodz_Raport_Analityczny_16_Kolejek.pdf).

Uruchomienie:  python analiza_python/generuj_raport_pdf.py
Kolejność: model_statystyczny.py, wykresy.py, generuj_analize.py, generuj_raport_pdf.py.

Raport jest składany jako HTML z CSS i renderowany do PDF przez headless Chrome
(bez bibliotek GTK). Liczby pochodzą z data_clean/metryki_podsumowanie.json,
hipotezy z wygenerowanego analiza_wynikow.md.
"""
import base64
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from generuj_analize import FORMATY, teksty_pochodne

ROOT = Path(__file__).resolve().parent.parent
METRYKI = ROOT / "data_clean" / "metryki_podsumowanie.json"
ANALIZA = ROOT / "analiza_wynikow.md"
METRYKI_BENCHMARK = ROOT / "data_clean" / "metryki_benchmark.json"
LICZBA_STRON = 4
LICZBA_W_TABELI = 6
WYKRESY = ROOT / "wykresy"
RAPORT = ROOT / "raport" / "Widzew_Lodz_Raport_Analityczny_16_Kolejek.pdf"
SEZON = "2026/27"

CSS = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; background: #FAFAFA; color: #1C1C1E;
       font-family: 'Segoe UI', Arial, sans-serif; font-size: 9pt; line-height: 1.38; }
.strona { width: 210mm; height: 297mm; padding: 11mm 13mm 16mm; position: relative; overflow: hidden;
          page-break-after: always; }
.strona:last-child { page-break-after: auto; }
.naglowek { background: #1C1C1E; color: #FAFAFA; padding: 7mm 8mm; border-left: 3.2mm solid #C8102E; margin-bottom: 5mm; }
.naglowek .klub { font-size: 8pt; letter-spacing: .18em; text-transform: uppercase; color: #C9C9CE; }
.naglowek h1 { font-size: 19pt; margin: 1.5mm 0 1mm; line-height: 1.15; }
.naglowek .podtytul { font-size: 8.5pt; color: #C9C9CE; }
.kpi { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3.5mm; margin-bottom: 5mm; }
.kafel { background: #fff; border-top: 1.1mm solid #C8102E; padding: 3mm 3.5mm 3mm; box-shadow: 0 0 0 .2mm #E4E4E7; }
.kafel .etykieta { font-size: 6.8pt; letter-spacing: .1em; text-transform: uppercase; color: #6B6B70; }
.kafel .wartosc { font-size: 19pt; font-weight: 700; line-height: 1.15; margin: .6mm 0; }
.kafel .opis { font-size: 7.6pt; color: #5A5A5F; }
h2 { font-size: 11.5pt; margin: 0 0 2mm; padding-bottom: 1mm; border-bottom: .35mm solid #C8102E; }
ul.wnioski { margin: 0 0 4mm; padding-left: 4.5mm; }
ul.wnioski li { margin-bottom: 1.4mm; }
figure { margin: 0 0 4mm; background: #FAFAFA; }
figure img { width: 100%; display: block; }
.hipotezy { column-count: 2; column-gap: 7mm; font-size: 7.9pt; line-height: 1.34; margin-bottom: 4mm; }
.hipotezy p { margin: 0 0 1.8mm; break-inside: avoid; }
.metodologia { font-size: 7.6pt; color: #5A5A5F; border-top: .3mm solid #D9D9DC; padding-top: 2mm; }
.metodologia p { margin: 0 0 1mm; }
.stopka { position: absolute; left: 13mm; right: 13mm; bottom: 7mm; font-size: 6.8pt; color: #8E8E93;
          display: flex; justify-content: space-between; gap: 6mm; border-top: .25mm solid #D9D9DC; padding-top: 1.5mm; }
.stopka span:last-child { white-space: nowrap; }
.ramka { background: #fff; border-left: 1.2mm solid #C8102E; padding: 2.4mm 3.5mm; font-size: 7.9pt; line-height: 1.34;
         margin-bottom: 3.5mm; box-shadow: 0 0 0 .2mm #E4E4E7; }
.ramka p { margin: 0 0 1mm; }
table.skauting { width: 100%; border-collapse: collapse; font-size: 7.8pt; margin-bottom: 3mm; }
table.skauting th { text-align: left; font-size: 6.8pt; letter-spacing: .06em; text-transform: uppercase; color: #6B6B70;
                    border-bottom: .35mm solid #1C1C1E; padding: .7mm 1.5mm; }
table.skauting td { padding: .6mm 1.5mm; border-bottom: .2mm solid #E4E4E7; }
table.skauting .liczba { text-align: right; white-space: nowrap; }
table.skauting tr.widzew td { color: #C8102E; font-weight: 600; border-top: .35mm solid #1C1C1E; }
.nota-poc { background: #1C1C1E; color: #FAFAFA; border-left: 1.8mm solid #C8102E; padding: 2.4mm 3.5mm; font-size: 7.6pt;
            line-height: 1.34; }
.nota-poc strong { color: #FFFFFF; }
"""


def znajdz_chrome():
    kandydaci = [
        os.environ.get("CHROME_PATH"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chrome"),
    ]
    for sciezka in kandydaci:
        if sciezka and Path(sciezka).exists():
            return sciezka
    raise SystemExit("Błąd: nie znaleziono Chrome (ustaw zmienną CHROME_PATH)")


def obraz(nazwa, przytnij_dol=0.07):
    """Osadza wykres, obcinając jego stopkę ze źródłem (źródło jest w stopce strony)."""
    with Image.open(WYKRESY / nazwa) as obrazek:
        przyciety = obrazek.crop((0, 0, obrazek.width, int(obrazek.height * (1 - przytnij_dol))))
        bufor = io.BytesIO()
        przyciety.save(bufor, format="PNG")
    dane = base64.b64encode(bufor.getvalue()).decode("ascii")
    return f'<figure><img src="data:image/png;base64,{dane}" alt="{html.escape(nazwa)}"></figure>'


def kafel(etykieta, wartosc, opis):
    return (f'<div class="kafel"><div class="etykieta">{html.escape(etykieta)}</div>'
            f'<div class="wartosc">{wartosc}</div><div class="opis">{opis}</div></div>')


def opis_sily_rywala(m):
    if m["formacje"]["sila_rywala"]["dostepna"]:
        return teksty_pochodne(m)["sila_rywala"]
    return "Siła rywala nie jest jeszcze kontrolowana (brak tabeli ligowej)."


def h1_krotko(m):
    """Jedno zdanie o wyniku kontroli siły rywala dla hipotezy o ustawieniu (strona 1)."""
    sila = m["formacje"]["sila_rywala"]
    if not sila["dostepna"]:
        return "Siła rywala nie jest jeszcze kontrolowana (brak tabeli ligowej)."
    pelne = sila["regresja"]["pelne"]["formacja"]
    return (f"Po kontroli siły rywala i miejsca meczu współczynnik przy ustawieniu wynosi {FORMATY['f2s'](pelne['b'])} "
            f"bilansu xG na mecz (p = {FORMATY['f2'](pelne['p'])}, n = {FORMATY['int'](sila['n_meczow'])}).")


def hipotezy_html():
    """Hipotezy z wygenerowanej analizy (sekcja do 'Ograniczenia')."""
    linie = ANALIZA.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(linie) if l.startswith("## Kluczowe hipotezy"))
    koniec = next(i for i, l in enumerate(linie) if i > start and l.startswith("## "))
    akapity = []
    for linia in linie[start + 1:koniec]:
        dopasowanie = re.match(r"^(\d+)\.\s+(.*)$", linia)
        if dopasowanie:
            tekst = html.escape(dopasowanie.group(2))
            tekst = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", tekst)
            akapity.append(f"<p><strong>H{dopasowanie.group(1)}.</strong> {tekst}</p>")
    return "\n".join(akapity)


def komorki_zawodnika(z):
    f = FORMATY
    return (f'<td class="liczba">{f["int"](z["wiek"])}</td><td class="liczba">{f["int"](z["minuty"])}</td>'
            f'<td class="liczba">{f["f2"](z["gole_bez_karnych_na_90"])}</td>'
            f'<td class="liczba">{f["f2"](z["strzaly_na_90"])}</td>'
            f'<td class="liczba">{f["f2"](z["asysty_na_90"])}</td>'
            f'<td class="liczba">{"tak" if z["do_25_lat"] else "–"}</td>')


def strona_ligowa(m, bench):
    """Strona 4: benchmark ligowy, kontrola siły rywala dla H1 i prototyp skautingu."""
    f = FORMATY
    t, d, sk = bench["tabela"], bench["druzyna"], bench["skauting"]
    najwyzszy, najnizszy = bench["najwyzszy_percentyl"], bench["najnizszy_percentyl"]
    wstep = (
        f"<p><strong>Pozycja.</strong> {f['int'](t['miejsce'])}. miejsce na {f['int'](t['liczba_klubow'])} klubów, "
        f"{f['int'](t['punkty'])} pkt w {f['int'](t['mecze'])} meczach ({f['f2'](t['punkty_na_mecz'])} na mecz), "
        f"przewaga nad strefą spadkową: {f['int'](t['przewaga_nad_strefa_spadkowa'])} pkt. "
        f"Najwyższy percentyl: {html.escape(najwyzszy['etykieta'])} ({f['int'](najwyzszy['percentyl'])}), "
        f"najniższy: {html.escape(najnizszy['etykieta'])} ({f['int'](najnizszy['percentyl'])}).</p>")
    h1 = (f'<div class="ramka"><p><strong>H1: ustawienie {html.escape(m["formacje"]["analizowana"])} a siła rywala.</strong> '
          f"{html.escape(opis_sily_rywala(m))}</p></div>")
    wiersze = [
        f'<tr><td class="liczba">{i}</td><td>{html.escape(z["zawodnik"])}</td><td>{html.escape(z["klub"])}</td>'
        f'{komorki_zawodnika(z)}<td class="liczba"><strong>{f["int"](z["wynik"])}</strong></td></tr>'
        for i, z in enumerate(sk["shortlista"][:LICZBA_W_TABELI], 1)
    ]
    if sk["widzew"]:
        z = sk["widzew"][0]
        wiersze.append(
            f'<tr class="widzew"><td class="liczba">–</td><td>{html.escape(z["zawodnik"])}</td><td>Widzew (porównanie)</td>'
            f'{komorki_zawodnika(z)}<td class="liczba">{f["int"](z["wynik"])}</td></tr>')
    tabela = ('<table class="skauting"><thead><tr><th>#</th><th>Zawodnik</th><th>Klub</th><th class="liczba">Wiek</th>'
              '<th class="liczba">Min.</th><th class="liczba">Gole bez k./90</th><th class="liczba">Strz./90</th>'
              '<th class="liczba">Asyst./90</th><th class="liczba">Do 25 l.</th><th class="liczba">Wynik</th></tr></thead>'
              f"<tbody>{''.join(wiersze)}</tbody></table>")
    nota = (
        '<div class="nota-poc"><strong>Proof of Concept na danych publicznych.</strong> Pula: zawodnicy z pozycją '
        f"{html.escape(sk['pozycja_puli'])} z co najmniej {f['int'](sk['min_minut'])} minutami "
        f"({f['int'](sk['rozmiar_puli'])} zawodników), kandydaci spoza Widzewa. Wynik to średnia ważona percentyli wskaźników na "
        "90 minut; nie uwzględnia klasy zespołu, roli taktycznej ani jakości szans i nie zastępuje analizy wideo. "
        "Metoda jest gotowa do skalowania na dane eventowe (Wyscout, StatsBomb, Opta) i na ligi zagraniczne: zmienia się "
        "źródło w warstwie ETL, a model scoringowy pozostaje ten sam.</div>")
    return ("<h2>Widzew na tle Ekstraklasy i prototyp narzędzia skautingowego (PoC)</h2>" + wstep
            + obraz("11_liga_strzaly.png") + obraz("13_liga_profil_percentylowy.png") + h1
            + f"<h2>Shortlista skautingowa (TOP {LICZBA_W_TABELI} z {f['int'](len(sk['shortlista']))})</h2>" + tabela + nota)


def zbuduj_html(m, bench):
    f = FORMATY
    b, mc, p, x, k = m["bilans"], m["monte_carlo"], m["punkty_oczekiwane"], m["xg"], m["korelacje"]
    a, r = m["formacje"]["grupy"][m["formacje"]["analizowana"]], m["formacje"]["grupy"]["pozostale"]
    pr, pos = x["przelom"], m["posiadanie"]["co_najmniej_50"]
    meta = m["meta"]
    n_kolejek = meta["stan_na_kolejke"]
    stopka = (f"Źródło: {meta['zrodla']['statystyki_meczowe']} (statystyki meczowe); xG i xGA: dane wprowadzone ręcznie "
              f"z zewnętrznego modelu statystycznego. Użytek niekomercyjny, edukacyjny. Projekt niezależny, "
              f"niezwiązany z klubem.")

    def strona(tresc, numer):
        return (f'<section class="strona">{tresc}<div class="stopka"><span>{html.escape(stopka)}</span>'
                f"<span>Strona {numer} z {LICZBA_STRON}</span></div></section>")

    kpi = "".join([
        kafel("Punkty", f"{f['int'](b['punkty'])}", f"xPts z xG i xGA: {f['f2'](p['xpts_z_xg'])}"),
        kafel("Bramki", f"{f['int'](b['gole_zdobyte'])}:{f['int'](b['gole_stracone'])}",
              f"W–R–P: {f['int'](b['w'])}–{f['int'](b['d'])}–{f['int'](b['l'])}"),
        kafel("xG : xGA", f"{f['f2'](x['xg'])} : {f['f2'](x['xga'])}", f"bilans {f['f2s'](x['xgd'])}"),
        kafel("Monte Carlo", f"{f['proc2'](mc['p_nie_wiecej_niz_rzeczywiste'])}",
              f"P(wynik ≤ {f['int'](b['punkty'])} pkt); przedział {f['int'](mc['poziom_dolny'])}–{f['int'](mc['poziom_gorny'])}%: "
              f"{f['int'](mc['percentyl_5'])}–{f['int'](mc['percentyl_95'])} pkt"),
        kafel("Bilans xG: przed i po", f"{f['f2s'](pr['przed']['xgd'])} / {f['f2s'](pr['po']['xgd'])}",
              f"do {f['int'](pr['kolejka_przelomu'])}. kolejki ({f['int'](pr['przed']['mecze'])} meczów) i później "
              f"({f['int'](pr['po']['mecze'])})"),
        kafel(f"{m['formacje']['analizowana']}: bilans xG na mecz", f"{f['f2s'](a['xgd_na_mecz'])}",
              f"pozostałe ustawienia {f['f2s'](r['xgd_na_mecz'])} (n = {f['int'](a['mecze'])} i {f['int'](r['mecze'])})"),
    ])
    wnioski = [
        f"<strong>Punkty a jakość szans.</strong> {f['int'](b['punkty'])} pkt wobec {f['f2'](p['xpts_z_xg'])} oczekiwanych z xG i xGA; "
        f"rzeczywisty wynik {teksty_pochodne(m)['ocena_monte_carlo']} (symulacja Monte Carlo, {f['tys'](mc['liczba_symulacji'])} przebiegów).",
        f"<strong>Przełom w bilansie xG.</strong> Do {f['int'](pr['kolejka_przelomu'])}. kolejki {f['f2s'](pr['przed']['xgd'])}, później "
        f"{f['f2s'](pr['po']['xgd'])}; xGA na mecz wzrosło z {f['f2'](pr['przed']['xga_na_mecz'])} do {f['f2'](pr['po']['xga_na_mecz'])}. "
        "Podział wybrany po obejrzeniu danych, więc wartość opisowa.",
        f"<strong>Ustawienie {html.escape(m['formacje']['analizowana'])}.</strong> Bilans xG {f['f2s'](a['xgd_na_mecz'])} na mecz wobec "
        f"{f['f2s'](r['xgd_na_mecz'])} w pozostałych. Kontekst: mecze u siebie i na wyjeździe "
        f"{f['int'](a['kontekst']['mecze_dom'])}/{f['int'](a['kontekst']['mecze_wyjazd'])} wobec "
        f"{f['int'](r['kontekst']['mecze_dom'])}/{f['int'](r['kontekst']['mecze_wyjazd'])}, rywal z trójką obrońców w "
        f"{f['int'](a['kontekst']['rywal_trzech_obroncow'])} z {f['int'](a['mecze'])} meczów wobec "
        f"{f['int'](r['kontekst']['rywal_trzech_obroncow'])} z {f['int'](r['mecze'])}. {html.escape(h1_krotko(m))}",
        f"<strong>Posiadanie piłki.</strong> Przy posiadaniu co najmniej {f['int'](m['posiadanie']['prog_proc'])}%: bilans W–R–P "
        f"{f['int'](pos['w'])}–{f['int'](pos['d'])}–{f['int'](pos['l'])}; korelacja posiadania z xGA r = "
        f"{f['f2'](k['posiadanie_xga']['pearson_r'])} (p = {f['f2'](k['posiadanie_xga']['pearson_p'])}, n = {f['int'](k['n'])}).",
    ]
    strona1 = (
        '<div class="naglowek"><div class="klub">RTS Widzew Łódź</div>'
        f"<h1>Raport analityczny po {f['int'](n_kolejek)}. kolejce Ekstraklasy {SEZON}</h1>"
        f'<div class="podtytul">Stan na {html.escape(meta["data_ostatniego_meczu"])}. Statystyki meczowe, xG i xGA, '
        "model Poissona i symulacja Monte Carlo.</div></div>"
        f'<div class="kpi">{kpi}</div>'
        "<h2>Kluczowe wnioski</h2><ul class=\"wnioski\">" + "".join(f"<li>{w}</li>" for w in wnioski) + "</ul>"
        + obraz("08_bilans_xg.png"))
    strona2 = "<h2>Punkty i dynamika formy</h2>" + obraz("01_punkty_po_kolejkach.png") + obraz("09_srednia_kroczaca_xg_xga.png")
    strona3 = (
        "<h2>Ustawienie a jakość szans</h2>" + obraz("04_ustawienia.png")
        + "<h2>Kluczowe hipotezy do weryfikacji na wideo i danych eventowych</h2>"
        + f'<div class="hipotezy">{hipotezy_html()}</div>'
        + '<div class="metodologia"><h2>Metodologia</h2>'
        "<p>Oczekiwane punkty: dla każdego meczu niezależne rozkłady Poissona z xG i xGA jako średnimi liczby goli, "
        "prawdopodobieństwa wygranej i remisu przeliczone na punkty. Monte Carlo: losowanie wyniku każdego meczu "
        f"z tych samych rozkładów ({f['tys'](mc['liczba_symulacji'])} przebiegów, ziarno {f['int'](mc['ziarno'])}).</p>"
        "<p>Średnia krocząca z "
        f"{f['int'](m['srednia_kroczaca']['okno'])} meczów. Korelacje: Pearson i Spearman z p-value (próba "
        f"n = {f['int'](k['n'])}, wyniki orientacyjne). Zawodnicy na 90 minut: próg {f['int'](meta['min_minut_zawodnika'])} minut, bez bramkarzy. "
        "xG i xGA pochodzą z jednego zewnętrznego modelu i mogą różnić się od innych dostawców.</p></div>")
    return ('<!doctype html><html lang="pl"><head><meta charset="utf-8"><title>Raport analityczny Widzew Łódź</title>'
            f"<style>{CSS}</style></head><body>"
            + strona(strona1, 1) + strona(strona2, 2) + strona(strona3, 3) + strona(strona_ligowa(m, bench), 4)
            + "</body></html>")


def renderuj_pdf(html_tekst, wyjscie):
    chrome = znajdz_chrome()
    wyjscie.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        plik_html = Path(tmp) / "raport.html"
        plik_html.write_text(html_tekst, encoding="utf-8")
        wynik = subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
             f"--user-data-dir={Path(tmp) / 'profil'}", f"--print-to-pdf={wyjscie}", plik_html.as_uri()],
            capture_output=True, timeout=180)
    if not wyjscie.exists() or wyjscie.stat().st_size == 0:
        raise SystemExit(f"Błąd: Chrome nie utworzył pliku PDF (kod {wynik.returncode})")


def main():
    if not METRYKI.exists() or not METRYKI_BENCHMARK.exists() or not ANALIZA.exists():
        raise SystemExit("Błąd: brak metryk lub analizy, najpierw uruchom model_statystyczny.py, "
                         "benchmark_i_skauting.py i generuj_analize.py")
    metryki = json.loads(METRYKI.read_text(encoding="utf-8"))
    bench = json.loads(METRYKI_BENCHMARK.read_text(encoding="utf-8"))
    renderuj_pdf(zbuduj_html(metryki, bench), RAPORT)
    strony = len(re.findall(rb"/Type\s*/Page[^s]", RAPORT.read_bytes()))
    print(f"Zapisano: {RAPORT} ({strony} strony, {RAPORT.stat().st_size / 1024:.0f} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
