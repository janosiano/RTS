"""Generuje wykresy do analizy i raportu z pliku data_clean/metryki_podsumowanie.json.

Uruchomienie:  python analiza_python/wykresy.py   (najpierw model_statystyczny.py)
Wykresy trafiają do folderu wykresy/ w rozdzielczości 300 DPI. Wszystkie liczby w tytułach
i podpisach pochodzą z pliku metryk, więc są zgodne z analizą i raportem PDF.
"""
import json
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from adjustText import adjust_text
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator, ScalarFormatter

ROOT = Path(__file__).resolve().parent.parent
PLIK_METRYK = ROOT / "data_clean" / "metryki_podsumowanie.json"
WYKRESY = ROOT / "wykresy"

CZERWIEN = "#C8102E"
GRAFIT = "#1C1C1E"
SZARY = "#8E8E93"
SZARY_JASNY = "#D9D9DC"
SZARY_TLO = "#ECECEE"
TEKST_DRUGI = "#5A5A5F"
TLO = "#FAFAFA"
ZOLTY = "#E3B505"
KOLOR_WYNIKU = {"W": CZERWIEN, "D": SZARY, "L": GRAFIT}
NAZWA_WYNIKU = {"W": "Wygrana", "D": "Remis", "L": "Porażka"}
DPI = 300

SKROTY = {
    "Motor Lublin": "MOT", "Wisła Płock": "WPŁ", "Jagiellonia": "JAG", "Korona Kielce": "KOR",
    "Śląsk Wrocław": "ŚLĄ", "Lech Poznań": "LEC", "Radomiak": "RAD", "Legia Warszawa": "LEG",
    "Wieczysta": "WIE", "Piast Gliwice": "PIA", "Wisła Kraków": "WKR", "Górnik Zabrze": "GÓR",
    "Katowice": "GKS", "Pogoń Szczecin": "POG", "Raków": "RAK", "Zagłębie Lubin": "ZAG",
}

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
    "figure.facecolor": TLO, "axes.facecolor": TLO, "savefig.facecolor": TLO,
    "axes.edgecolor": SZARY_JASNY, "axes.labelcolor": TEKST_DRUGI, "axes.labelsize": 9,
    "xtick.color": TEKST_DRUGI, "ytick.color": TEKST_DRUGI, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": SZARY_JASNY, "grid.linewidth": 0.6,
    "axes.axisbelow": True, "legend.frameon": False, "legend.fontsize": 8.5,
})


# --- Pomocnicze ---------------------------------------------------------------------------------

def f2(x, znak=False):
    """Liczba z dwoma miejscami po przecinku (przecinek dziesiętny)."""
    tekst = f"{x:+.2f}" if znak else f"{x:.2f}"
    return tekst.replace(".", ",").replace("-", "−")


def odmiana_goli(n):
    n = int(n)
    if n == 1:
        return "gol"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return "gole"
    return "goli"


def skrot(rywal):
    return SKROTY.get(rywal, rywal[:3].upper())


def wczytaj_metryki():
    if not PLIK_METRYK.exists():
        raise SystemExit("Błąd: brak metryki_podsumowanie.json, najpierw uruchom model_statystyczny.py")
    metryki = json.loads(PLIK_METRYK.read_text(encoding="utf-8"))
    return metryki, pd.DataFrame(metryki["mecze"])


def etykiety_meczow(mecze):
    return [f"{w.kolejka}. {skrot(w.rywal)} ({'D' if w.miejsce == 'Home' else 'W'})" for w in mecze.itertuples()]


class PolskiFormatter(ScalarFormatter):
    """Etykiety osi liczbowych z przecinkiem dziesiętnym."""

    def __call__(self, x, pos=None):
        return super().__call__(x, pos).replace(".", ",")


def nowy_wykres(metryki, tytul, podtytul, szerokosc=10.0, wysokosc=5.6, kolumny=1, dol=0.17, lewy=0.08, stopka=None):
    fig, osie = plt.subplots(1, kolumny, figsize=(szerokosc, wysokosc))
    fig.subplots_adjust(top=0.78, bottom=dol, left=lewy, right=0.93, wspace=0.28)
    fig.text(0.04, 0.955, textwrap.fill(tytul, 78), fontsize=15, fontweight="bold", color=GRAFIT, va="top")
    fig.text(0.04, 0.865, textwrap.fill(podtytul, 120), fontsize=9, color=TEKST_DRUGI, va="top")
    m = metryki["meta"]
    fig.text(0.04, 0.018,
             stopka or (f"Źródło: {m['zrodla']['statystyki_meczowe']} (statystyki meczowe); xG i xGA: dane wprowadzone "
                        f"ręcznie z zewnętrznego modelu statystycznego.\nUżytek niekomercyjny, edukacyjny. "
                        f"Stan: {m['stan_na_kolejke']}. kolejka ({m['data_ostatniego_meczu']})."),
             fontsize=7, color=SZARY, va="bottom")
    return fig, osie


def zapisz(fig, nazwa):
    # Przecinek dziesiętny na osiach liczbowych (osie z własnymi etykietami zostają bez zmian)
    for ax in fig.axes:
        for os_ in (ax.xaxis, ax.yaxis):
            if type(os_.get_major_formatter()) is ScalarFormatter:
                os_.set_major_formatter(PolskiFormatter())
    fig.savefig(WYKRESY / nazwa, dpi=DPI)
    plt.close(fig)
    print("Zapisano:", WYKRESY / nazwa)


def ustaw_etykiety_osi_x(ax, mecze):
    ax.set_xticks(range(len(mecze)))
    ax.set_xticklabels(etykiety_meczow(mecze), rotation=55, ha="right", rotation_mode="anchor")
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.7, len(mecze) - 0.3)


def wyrownaj_zera(ax1, ax2, dane1, dane2, margines=0.12):
    """Ustawia zakresy osi tak, aby poziom zera był na tej samej wysokości na obu osiach."""
    def zakres(dane):
        lo, hi = min(0.0, min(dane)), max(0.0, max(dane))
        rozpietosc = (hi - lo) or 1.0
        return lo - margines * rozpietosc, hi + margines * rozpietosc

    (lo1, hi1), (lo2, hi2) = zakres(dane1), zakres(dane2)
    wspolczynnik = max(-lo1 / hi1, -lo2 / hi2)
    ax1.set_ylim(-wspolczynnik * hi1, hi1)
    ax2.set_ylim(-wspolczynnik * hi2, hi2)


def os_dodatkowa(ax):
    ax2 = ax.twinx()
    ax2.patch.set_visible(False)
    ax2.grid(False)
    ax2.spines[["top", "left"]].set_visible(False)
    ax2.spines["right"].set_visible(False)
    return ax2


def podpisy_punktow(ax, x, y, etykiety, rozmiar=7.5):
    teksty = [ax.text(xi, yi, e, fontsize=rozmiar, color=GRAFIT) for xi, yi, e in zip(x, y, etykiety)]
    adjust_text(teksty, x=list(x), y=list(y), ax=ax, expand=(1.3, 1.5),
                arrowprops={"arrowstyle": "-", "color": SZARY, "lw": 0.5})


# --- Wykresy ------------------------------------------------------------------------------------

def wykres_punkty(metryki, mecze):
    p = metryki["punkty_oczekiwane"]
    n = len(mecze)
    fig, ax = nowy_wykres(
        metryki, f"{p['punkty_rzeczywiste']} punktów przy {f2(p['xpts_z_xg'])} oczekiwanych z xG",
        "Słupek: 3 pkt = wygrana, 1 pkt = remis, × = porażka. (D) = dom, (W) = wyjazd.", dol=0.2)
    x = np.arange(n)
    for i in x[mecze["wynik"] == "L"]:
        ax.axvspan(i - 0.5, i + 0.5, color=SZARY_TLO, zorder=0)
    punktowane = mecze[mecze["punkty"] > 0]
    ax.bar(punktowane.index, punktowane["punkty"], color=[KOLOR_WYNIKU[w] for w in punktowane["wynik"]], width=0.62)
    porazki = mecze[mecze["wynik"] == "L"]
    ax.scatter(porazki.index, np.full(len(porazki), 0.14), marker="X", s=55, color=GRAFIT, zorder=4)
    ax.set_ylim(0, 3.5)
    ax.set_yticks([0, 1, 3])
    ax.set_ylabel("Punkty w meczu")
    ustaw_etykiety_osi_x(ax, mecze)
    ax2 = os_dodatkowa(ax)
    ax2.plot(x, mecze["punkty"].cumsum(), color=GRAFIT, marker="o", ms=4, lw=1.6)
    ax2.plot(x, mecze["xpts"].cumsum(), color=CZERWIEN, ls="--", lw=1.6)
    ax2.set_ylim(0, max(mecze["xpts"].cumsum().max(), mecze["punkty"].cumsum().max()) * 1.12)
    ax2.set_ylabel("Punkty narastająco")
    ax.legend(handles=[
        Patch(color=CZERWIEN, label="Wygrana"), Patch(color=SZARY, label="Remis"),
        Line2D([], [], marker="X", ls="", color=GRAFIT, label="Porażka"),
        Line2D([], [], color=GRAFIT, marker="o", ms=4, label="Punkty narastająco"),
        Line2D([], [], color=CZERWIEN, ls="--", label="xPts narastająco (z xG i xGA)"),
    ], loc="lower left", bbox_to_anchor=(0, 1.0), ncol=5)
    zapisz(fig, "01_punkty_po_kolejkach.png")


def wykres_bramki(metryki, mecze):
    b = metryki["bilans"]
    fig, ax = nowy_wykres(
        metryki, f"Bramki {b['gole_zdobyte']}:{b['gole_stracone']}, {b['mecze_roznica_max_1']} z {len(mecze)} meczów "
                 "rozstrzygniętych różnicą najwyżej jednej bramki",
        "Bramki zdobyte i stracone w kolejnych meczach ligowych. (D) = mecz u siebie, (W) = mecz na wyjeździe.", dol=0.2)
    x, szer = np.arange(len(mecze)), 0.38
    for przesuniecie, kolumna, kolor, nazwa in ((-szer / 2, "gole_zdobyte", CZERWIEN, "Zdobyte"),
                                                (szer / 2, "gole_stracone", GRAFIT, "Stracone")):
        slupki = ax.bar(x + przesuniecie, mecze[kolumna], szer, color=kolor, label=nazwa)
        ax.bar_label(slupki, fontsize=7.5, color=TEKST_DRUGI, padding=1.5)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_ylim(0, mecze[["gole_zdobyte", "gole_stracone"]].to_numpy().max() + 0.7)
    ax.set_ylabel("Bramki")
    ustaw_etykiety_osi_x(ax, mecze)
    ax.legend(loc="upper left", ncol=2)
    zapisz(fig, "02_bramki.png")


def wykres_posiadanie(metryki, mecze):
    pos, kor = metryki["posiadanie"]["co_najmniej_50"], metryki["korelacje"]
    fig, (ax1, ax2) = nowy_wykres(
        metryki, f"Posiadanie co najmniej 50%: wygrane {pos['w']} z {pos['mecze']} meczów",
        "Lewy panel: bilans bramek w meczu. Prawy panel: xGA (jakość szans rywala) wraz z linią trendu. "
        f"Przerywana linia: 50% posiadania. Próba mała (n={kor['n']}).", szerokosc=12, kolumny=2)
    etykiety = [skrot(r) for r in mecze["rywal"]]
    bilans = mecze["gole_zdobyte"] - mecze["gole_stracone"]
    for wynik in ("W", "D", "L"):
        maska = mecze["wynik"] == wynik
        ax1.scatter(mecze.loc[maska, "posiadanie"], bilans[maska], s=60, color=KOLOR_WYNIKU[wynik],
                    label=NAZWA_WYNIKU[wynik], zorder=3)
        ax2.scatter(mecze.loc[maska, "posiadanie"], mecze.loc[maska, "xga"], s=60, color=KOLOR_WYNIKU[wynik], zorder=3)
    ax1.axhline(0, color=SZARY, lw=0.8)
    ax1.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax1.set_ylabel("Bilans bramek w meczu")
    ax1.legend(loc="upper right")
    wspolczynniki = np.polyfit(mecze["posiadanie"], mecze["xga"], 1)
    zakres_x = np.linspace(mecze["posiadanie"].min(), mecze["posiadanie"].max(), 50)
    ax2.plot(zakres_x, np.polyval(wspolczynniki, zakres_x), color=SZARY, lw=1.2, ls="-", zorder=2)
    k = kor["posiadanie_xga"]
    ax2.text(0.03, 0.97,
             f"Pearson r = {f2(k['pearson_r'])} (p = {f2(k['pearson_p'])})\nSpearman ρ = {f2(k['spearman_rho'])} "
             f"(p = {f2(k['spearman_p'])})\nn = {kor['n']}",
             transform=ax2.transAxes, va="top", fontsize=8, color=TEKST_DRUGI)
    ax2.set_ylabel("xGA (xG rywala w meczu)")
    for ax in (ax1, ax2):
        ax.axvline(50, color=SZARY, lw=0.8, ls="--")
        ax.set_xlabel("Posiadanie piłki (%)")
    podpisy_punktow(ax1, mecze["posiadanie"], bilans, etykiety)
    podpisy_punktow(ax2, mecze["posiadanie"], mecze["xga"], etykiety)
    zapisz(fig, "03_posiadanie_a_wynik.png")


def opis_kontroli_sily(sila):
    """Zdanie o kontroli siły rywala zależne od dostępności tabeli ligowej."""
    if not sila["dostepna"]:
        return "Brak tabeli ligowej: siła rywala nie jest kontrolowana."
    pelne = sila["regresja"]["pelne"]["formacja"]
    return (f"Po kontroli siły rywala i miejsca meczu (OLS, n = {sila['n_meczow']}): "
            f"{f2(pelne['b'], True)} xG na mecz, p = {f2(pelne['p'])}.")


def wykres_ustawienia(metryki):
    f = metryki["formacje"]
    a, r = f["grupy"][f["analizowana"]], f["grupy"]["pozostale"]
    fig, (ax1, ax2) = nowy_wykres(
        metryki, f"{f['analizowana']}: bilans xG {f2(a['xgd_na_mecz'], True)} na mecz wobec "
                 f"{f2(r['xgd_na_mecz'], True)} w pozostałych ustawieniach",
        f"Porównanie dwóch grup meczów z kontekstem dom/wyjazd. Test Manna-Whitneya dla bilansu xG: "
        f"p = {f2(f['mann_whitney_xgd_p'])}. {opis_kontroli_sily(f['sila_rywala'])} Próbka mała.",
        szerokosc=11, kolumny=2, dol=0.2)

    def podpis(nazwa, g):
        k = g["kontekst"]
        return f"{nazwa}\nn = {g['mecze']} ({k['mecze_dom']} dom, {k['mecze_wyjazd']} wyjazd)"

    grupy = [(podpis(f["analizowana"], a), a), (podpis("Pozostałe", r), r)]
    x, szer = np.arange(2), 0.36
    for przesuniecie, klucz, kolor, nazwa in ((-szer / 2, "xg_na_mecz", CZERWIEN, "xG na mecz"),
                                              (szer / 2, "xga_na_mecz", GRAFIT, "xGA na mecz")):
        slupki = ax1.bar(x + przesuniecie, [g[klucz] for _, g in grupy], szer, color=kolor, label=nazwa)
        ax1.bar_label(slupki, labels=[f2(g[klucz]) for _, g in grupy], fontsize=8.5, padding=2)
    for przesuniecie, klucz, kolor, alfa, nazwa in (
            (-szer / 2, "punkty_na_mecz", GRAFIT, 1.0, "Punkty na mecz"),
            (szer / 2, "xpts_na_mecz", CZERWIEN, 0.55, "xPts na mecz (z xG i xGA)")):
        wartosci = [g["punkty_na_mecz"] if klucz == "punkty_na_mecz" else g["xpts"] / g["mecze"] for _, g in grupy]
        slupki = ax2.bar(x + przesuniecie, wartosci, szer, color=kolor, alpha=alfa, label=nazwa)
        ax2.bar_label(slupki, labels=[f2(v) for v in wartosci], fontsize=8.5, padding=2)
    for ax in (ax1, ax2):
        ax.set_xticks(x)
        ax.set_xticklabels([p for p, _ in grupy], fontsize=8.5)
        ax.tick_params(axis="x", length=0)
        ax.legend(loc="upper right", fontsize=8)
        ax.set_ylim(0, ax.get_ylim()[1] * 1.25)
    ax1.set_ylabel("xG / xGA na mecz")
    ax2.set_ylabel("Punkty na mecz")
    zapisz(fig, "04_ustawienia.png")


def wykres_strzaly(metryki):
    z = metryki["zawodnicy"]
    gracze = pd.DataFrame(z["lista"]).sort_values("strzaly").tail(12)
    s = z["najlepszy_strzelec"]
    fig, ax = nowy_wykres(
        metryki, f"{s['zawodnik']}: {s['gole']} {odmiana_goli(s['gole'])} z {z['gole_zawodnikow_w_polu']} "
                 f"zdobytych przez zawodników z pola ({s['udzial_w_golach_zawodnikow']:.0%})",
        f"Strzały i strzały celne zawodników z co najmniej {z['prog_minut']} minutami (bez bramkarzy); "
        "przy nazwisku liczba goli.", szerokosc=10, wysokosc=5.8, lewy=0.2)
    pozycje = np.arange(len(gracze))
    ax.barh(pozycje, gracze["strzaly"], color=SZARY_JASNY, label="Strzały", height=0.68)
    ax.barh(pozycje, gracze["celne"], color=CZERWIEN, label="Celne", height=0.68)
    for i, (strzaly, gole) in enumerate(zip(gracze["strzaly"], gracze["gole"])):
        ax.text(strzaly + 0.4, i, f"{int(gole)} {odmiana_goli(gole)}", va="center", fontsize=8, color=GRAFIT)
    ax.set_yticks(pozycje)
    ax.set_yticklabels(gracze["Player"])
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Liczba strzałów")
    ax.set_xlim(0, gracze["strzaly"].max() * 1.15)
    ax.legend(loc="lower right")
    zapisz(fig, "05_strzaly_zawodnikow.png")


def wykres_kartki(metryki):
    z, d = metryki["zawodnicy"], metryki["druzyna"]
    gracze = pd.DataFrame(z["lista"])
    gracze = gracze[(gracze["zolte"] + gracze["czerwone"]) > 0].sort_values(["zolte", "czerwone"]).tail(12)
    fig, ax = nowy_wykres(
        metryki, f"Żółte kartki: {d['zolte_kartki']['widzew']:.0f} (rywale {d['zolte_kartki']['rywale']:.0f}), "
                 f"czerwone: {d['czerwone_kartki']['widzew']:.0f} (rywale {d['czerwone_kartki']['rywale']:.0f})",
        f"Kartki zawodników z co najmniej {z['prog_minut']} minutami; po prawej kartki na 90 minut.",
        szerokosc=10, wysokosc=5.6, lewy=0.2)
    pozycje = np.arange(len(gracze))
    ax.barh(pozycje, gracze["zolte"], color=ZOLTY, height=0.68, label="Żółte")
    ax.barh(pozycje, gracze["czerwone"], left=gracze["zolte"], color=CZERWIEN, height=0.68, label="Czerwone")
    for i, (suma, na90) in enumerate(zip(gracze["zolte"] + gracze["czerwone"], gracze["kartki_na_90"])):
        ax.text(suma + 0.08, i, f"{f2(na90)} / 90 min", va="center", fontsize=8, color=GRAFIT)
    ax.set_yticks(pozycje)
    ax.set_yticklabels(gracze["Player"])
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Liczba kartek")
    ax.set_xlim(0, (gracze["zolte"] + gracze["czerwone"]).max() + 1.2)
    ax.legend(loc="lower right")
    zapisz(fig, "06_kartki.png")


def wykres_bramki_a_xg(metryki, mecze):
    x = metryki["xg"]
    fig, ax = nowy_wykres(
        metryki, f"Zawodnicy strzelili {x['gole_zawodnikow']} goli przy xG {f2(x['xg'])}",
        f"Bramki Widzewa (gole samobójcze rywali: {metryki['gole_samobojcze']['rywale']}) i xG w kolejnych meczach. "
        "(D) = dom, (W) = wyjazd.", dol=0.2)
    idx, szer = np.arange(len(mecze)), 0.38
    ax.bar(idx - szer / 2, mecze["gole_zdobyte"], szer, color=CZERWIEN, label="Bramki")
    ax.bar(idx + szer / 2, mecze["xg"], szer, color=SZARY, label="xG")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_ylim(0, max(mecze["gole_zdobyte"].max(), mecze["xg"].max()) + 0.8)
    ax.set_ylabel("Bramki / xG")
    ustaw_etykiety_osi_x(ax, mecze)
    ax.legend(loc="upper left", ncol=2)
    zapisz(fig, "07_bramki_a_xg.png")


def wykres_bilans_xg(metryki, mecze):
    x = metryki["xg"]
    przelom = x["przelom"]
    fig, ax = nowy_wykres(
        metryki, f"Bilans xG: {f2(przelom['przed']['xgd'], True)} do {przelom['kolejka_przelomu']}. kolejki, "
                 f"{f2(przelom['po']['xgd'], True)} w kolejnych {przelom['po']['mecze']} meczach",
        f"Słupki: xG − xGA w meczu (lewa oś). Linia: bilans narastająco (prawa oś, to samo zero). Razem xG {f2(x['xg'])}, "
        f"xGA {f2(x['xga'])}. Podział po {przelom['kolejka_przelomu']}. kolejce przyjęty po obejrzeniu danych "
        f"(Mann-Whitney p = {f2(przelom['mann_whitney_xgd_p'])}, wartość opisowa).", dol=0.2)
    idx = np.arange(len(mecze))
    ax.bar(idx, mecze["xgd"], color=[CZERWIEN if v >= 0 else GRAFIT for v in mecze["xgd"]], width=0.62)
    ax.axhline(0, color=GRAFIT, lw=0.9)
    ax.set_ylabel("xG − xGA w meczu")
    ustaw_etykiety_osi_x(ax, mecze)
    ax2 = os_dodatkowa(ax)
    narastajaco = mecze["xgd"].cumsum()
    ax2.plot(idx, narastajaco, color=SZARY, marker="o", ms=4, lw=1.6)
    ax2.set_ylabel("Bilans narastająco")
    wyrownaj_zera(ax, ax2, mecze["xgd"].tolist(), narastajaco.tolist())
    ax.legend(handles=[Patch(color=CZERWIEN, label="Przewaga xG w meczu"), Patch(color=GRAFIT, label="Przewaga xGA w meczu"),
                       Line2D([], [], color=SZARY, marker="o", ms=4, label="Bilans narastająco")],
              loc="lower left", ncol=3)
    zapisz(fig, "08_bilans_xg.png")


def wykres_srednia_kroczaca(metryki):
    k = metryki["srednia_kroczaca"]
    kolejki = np.array(k["kolejki"])
    xg, xga = np.array(k["xg"]), np.array(k["xga"])
    przelom = metryki["xg"]["przelom"]["kolejka_przelomu"]
    fig, ax = nowy_wykres(
        metryki, f"Ostatnie {k['okno']} meczów: xG {f2(k['ostatnia_xg'])}, xGA {f2(k['ostatnia_xga'])} "
                 f"(średnia krocząca)",
        f"Średnia krocząca z {k['okno']} meczów. Maksimum bilansu {f2(k['maksimum_xgd'], True)} w {k['kolejka_maksimum_xgd']}. "
        f"kolejce, minimum {f2(k['minimum_xgd'], True)} w {k['kolejka_minimum_xgd']}. kolejce. "
        f"Linia przerywana: podział po {przelom}. kolejce (hipoteza).", dol=0.23)
    ax.plot(kolejki, xg, color=CZERWIEN, marker="o", ms=4, lw=2, label="xG (średnia krocząca)")
    ax.plot(kolejki, xga, color=GRAFIT, marker="o", ms=4, lw=2, label="xGA (średnia krocząca)")
    ax.fill_between(kolejki, xg, xga, where=xg >= xga, color=CZERWIEN, alpha=0.12, interpolate=True)
    ax.fill_between(kolejki, xg, xga, where=xg < xga, color=GRAFIT, alpha=0.12, interpolate=True)
    ax.axvline(przelom + 0.5, color=SZARY, ls="--", lw=1)
    ax.set_xticks(kolejki)
    ax.set_xlabel("Kolejka (ostatni mecz okna)")
    ax.set_ylabel("xG / xGA na mecz")
    ax.annotate(f2(xg[-1]), (kolejki[-1], xg[-1]), xytext=(6, 0), textcoords="offset points", color=CZERWIEN, fontsize=8.5, va="center")
    ax.annotate(f2(xga[-1]), (kolejki[-1], xga[-1]), xytext=(6, 0), textcoords="offset points", color=GRAFIT, fontsize=8.5, va="center")
    ax.set_xlim(kolejki.min() - 0.4, kolejki.max() + 0.9)
    ax.legend(loc="upper left", ncol=2)
    zapisz(fig, "09_srednia_kroczaca_xg_xga.png")


def wykres_zawodnicy_na_90(metryki):
    z = metryki["zawodnicy"]
    gracze = pd.DataFrame(z["lista"])
    gracze = gracze[gracze["strzaly"] > 0].copy()
    sr = z["srednia_zespolu"]
    lider = gracze.sort_values("strzaly_na_90").iloc[-1]
    fig, ax = nowy_wykres(
        metryki, f"Najwięcej strzałów na 90 minut oddaje {lider['Player']} ({f2(lider['strzaly_na_90'])})",
        f"Strzały na 90 minut i celność strzałów zawodników z co najmniej {z['prog_minut']} minutami (bez bramkarzy). "
        "Rozmiar punktu: liczba rozegranych minut. Linie: średnia zespołu (suma strzałów do sumy 90-minutówek).",
        szerokosc=10, wysokosc=5.8)
    ax.scatter(gracze["strzaly_na_90"], gracze["celnosc_proc"], s=gracze["minuty"] / 6, color=CZERWIEN, alpha=0.75,
               edgecolor=TLO, linewidth=0.8, zorder=3)
    ax.axvline(sr["strzaly_na_90"], color=SZARY, ls="--", lw=1)
    ax.axhline(sr["celnosc_proc"], color=SZARY, ls="--", lw=1)
    ax.text(ax.get_xlim()[1], sr["celnosc_proc"], f" średnia: {f2(sr['celnosc_proc'])}%", va="bottom", ha="right",
            fontsize=7.5, color=TEKST_DRUGI)
    ax.text(sr["strzaly_na_90"], ax.get_ylim()[1], f" średnia: {f2(sr['strzaly_na_90'])}", va="top", ha="left",
            fontsize=7.5, color=TEKST_DRUGI)
    ax.set_xlabel("Strzały na 90 minut")
    ax.set_ylabel("Celność strzałów (%)")
    ax.grid(axis="x", visible=True)
    podpisy_punktow(ax, gracze["strzaly_na_90"], gracze["celnosc_proc"], [n.split()[-1] for n in gracze["Player"]])
    zapisz(fig, "10_zawodnicy_na_90.png")


def main():
    WYKRESY.mkdir(exist_ok=True)
    metryki, mecze = wczytaj_metryki()
    wykres_punkty(metryki, mecze)
    wykres_bramki(metryki, mecze)
    wykres_posiadanie(metryki, mecze)
    wykres_ustawienia(metryki)
    wykres_strzaly(metryki)
    wykres_kartki(metryki)
    wykres_bramki_a_xg(metryki, mecze)
    wykres_bilans_xg(metryki, mecze)
    wykres_srednia_kroczaca(metryki)
    wykres_zawodnicy_na_90(metryki)


if __name__ == "__main__":
    main()
