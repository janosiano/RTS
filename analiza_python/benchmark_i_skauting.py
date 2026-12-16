"""Benchmark Widzewa na tle całej Ekstraklasy i prototyp filtra skautingowego (Proof of Concept).

Uruchomienie:  python analiza_python/benchmark_i_skauting.py
Wejście: data_clean/ekstraklasa_*.csv (scripts_python/scraper_ekstraklasa.py + clean_data.py).
Wyjście: data_clean/metryki_benchmark.json, data_clean/skauting_shortlista*.csv, wykresy 11-14.

Część 1, benchmark drużynowy: dla 18 klubów liczone są wskaźniki na mecz (gole, strzały, strzały i gole
dopuszczone, celność, Save%, posiadanie, kartki, średni wiek) oraz percentyl Widzewa w lidze (100 = najlepszy,
dla wskaźników "im mniej, tym lepiej" skala jest odwrócona; wiek jest neutralny i nie jest oceniany).

Część 2, mini-skauting: pula to zawodnicy z pozycją FW (napastnicy i skrzydłowi) z co najmniej
MIN_MINUT_SKAUTING minutami. Dla każdego zawodnika liczone są wskaźniki na 90 minut, a wynik to średnia
ważona percentyli wskaźników w puli (0-100, WAGI). Kandydaci pochodzą z klubów innych niż Widzew;
wiek <= WIEK_MLODEGO jest osobną flagą i osobną listą (potencjał rozwojowy / sprzedażowy).
Percentyle w puli są wrażliwe na klasę zespołu i rolę zawodnika, a próba to kilkanaście meczów, więc wynik jest
filtrem wstępnym do analizy wideo, nie rankingiem jakości.
"""
import json
import sys
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd
from adjustText import adjust_text
from matplotlib.colors import LinearSegmentedColormap
from scipy import stats

import wykresy as w
from model_statystyczny import do_json

ROOT = Path(__file__).resolve().parent.parent
DANE = ROOT / "data_clean"
PLIK_JSON = DANE / "metryki_benchmark.json"
PLIK_SHORTLISTY = DANE / "skauting_shortlista.csv"
PLIK_SHORTLISTY_U25 = DANE / "skauting_shortlista_u25.csv"

KLUB_WIDZEW = "Widzew Łódź"
MIN_MINUT_SKAUTING = 450
MIN_MINUT_WIDZEW = 270  # próg porównawczy dla zawodników Widzewa (jak w analizie zespołu)
WIEK_MLODEGO = 25
ROZMIAR_SHORTLISTY = 10
POZYCJA_PULI = "FW"
# Wagi wyniku: skuteczność i wolumen strzałów mają większą wagę niż asysty i wskaźniki procentowe (mała próba)
WAGI = {"gole_bez_karnych_na_90": 0.30, "strzaly_na_90": 0.20, "celne_na_90": 0.20, "asysty_na_90": 0.15,
        "celnosc_proc": 0.075, "konwersja_proc": 0.075}
ETYKIETY_SKAUTING = {
    "gole_bez_karnych_na_90": "Gole bez karnych / 90", "strzaly_na_90": "Strzały / 90", "celne_na_90": "Celne / 90",
    "asysty_na_90": "Asysty / 90", "celnosc_proc": "Celność strzałów",
    "konwersja_proc": "Konwersja (bez karnych)",
}
# klucz: (etykieta, kierunek: +1 więcej = lepiej, -1 mniej = lepiej, 0 neutralna)
METRYKI_DRUZYNOWE = {
    "gole_dla": ("Gole zdobyte na mecz", 1),
    "strzaly_dla": ("Strzały oddane na mecz", 1),
    "celnosc": ("Celność strzałów (%)", 1),
    "posiadanie": ("Posiadanie piłki (%)", 1),
    "gole_przeciw": ("Gole stracone na mecz", -1),
    "strzaly_przeciw": ("Strzały dopuszczone na mecz", -1),
    "save": ("Skuteczność interwencji bramkarza (%)", 1),
    "kartki": ("Kartki na mecz", -1),
    "wiek": ("Średni wiek zespołu (lata)", 0),
}
# Ręczne przesunięcia etykiet (dx, dy w jednostkach danych; oś Y jest odwrócona, więc dodatnie dy to w dół)
ETYKIETY_RECZNE = {"Piast Gliwice": (-0.85, 0.65)}
STOPKA = ("Źródło: FBref / Sports Reference (statystyki ligowe, sezon 2026/27). Użytek niekomercyjny, edukacyjny.\n"
          "Projekt niezależny, niezwiązany z klubem. Dane publiczne, bez xG (FBref nie udostępnia xG dla Ekstraklasy).")


def wczytaj(nazwa):
    sciezka = DANE / f"ekstraklasa_{nazwa}.csv"
    if not sciezka.exists():
        raise SystemExit(f"Błąd: brak {sciezka.name}, najpierw uruchom scraper_ekstraklasa.py i clean_data.py")
    return pd.read_csv(sciezka)


# --- Benchmark drużynowy ------------------------------------------------------------------------

def tabela_druzyn():
    """Jedna tabela 18 klubów ze wskaźnikami na mecz."""
    standard = wczytaj("druzyny_standard_dla")[
        ["Klub", "Playing_Time_MP", "Age", "Poss", "Performance_Gls", "Performance_CrdY", "Performance_CrdR"]]
    strzaly = wczytaj("druzyny_strzaly_dla")[["Klub", "Standard_Sh", "Standard_SoT%"]]
    strzaly_p = wczytaj("druzyny_strzaly_przeciw")[["Klub", "Standard_Sh"]].rename(columns={"Standard_Sh": "Sh_przeciw"})
    bramkarz = wczytaj("druzyny_bramkarze_dla")[["Klub", "Performance_GA", "Performance_Save%"]]
    d = standard
    for inne in (strzaly, strzaly_p, bramkarz):
        d = d.merge(inne, on="Klub", validate="one_to_one")
    mecze = d["Playing_Time_MP"]
    wynik = pd.DataFrame({
        "klub": d["Klub"], "mecze": mecze,
        "gole_dla": d["Performance_Gls"] / mecze, "gole_przeciw": d["Performance_GA"] / mecze,
        "strzaly_dla": d["Standard_Sh"] / mecze, "strzaly_przeciw": d["Sh_przeciw"] / mecze,
        "celnosc": d["Standard_SoT%"], "save": d["Performance_Save%"], "posiadanie": d["Poss"],
        "kartki": (d["Performance_CrdY"] + d["Performance_CrdR"]) / mecze, "wiek": d["Age"],
    })
    if len(wynik) != 18 or wynik.drop(columns="klub").isna().any().any():
        raise SystemExit("Błąd: tabela drużyn niekompletna (oczekiwano 18 klubów bez braków)")
    return wynik.reset_index(drop=True)


def percentyl_ligowy(wartosci, kierunek):
    """Percentyl 0-100 w grupie; 100 = najlepszy (po odwróceniu dla wskaźników 'mniej = lepiej')."""
    wartosci = np.asarray(wartosci, dtype=float)
    ranga = stats.rankdata(-wartosci if kierunek < 0 else wartosci)
    return (ranga - 1) / (len(wartosci) - 1) * 100


def benchmark_druzynowy(d):
    widzew = d.index[d["klub"] == KLUB_WIDZEW]
    if len(widzew) != 1:
        raise SystemExit(f"Błąd: nie znaleziono klubu '{KLUB_WIDZEW}' w tabeli drużyn")
    i = widzew[0]
    wynik = {}
    for klucz, (etykieta, kierunek) in METRYKI_DRUZYNOWE.items():
        wartosci = d[klucz].to_numpy()
        percentyl = percentyl_ligowy(wartosci, kierunek)
        # Miejsce 1 = najlepszy wynik wg kierunku (dla wieku: najstarszy)
        miejsce = int(stats.rankdata(-wartosci if kierunek >= 0 else wartosci, method="min")[i])
        wynik[klucz] = {"etykieta": etykieta, "kierunek": kierunek, "wartosc": float(wartosci[i]),
                        "srednia_ligi": float(wartosci.mean()), "percentyl": float(percentyl[i]), "miejsce": miejsce}
    ocenianie = {k: v for k, v in wynik.items() if v["kierunek"] != 0}
    najlepsza = max(ocenianie, key=lambda k: ocenianie[k]["percentyl"])
    najslabsza = min(ocenianie, key=lambda k: ocenianie[k]["percentyl"])
    return wynik, najlepsza, najslabsza


def pozycja_w_tabeli():
    t = wczytaj("tabela")
    wiersz = t[t["Klub"] == KLUB_WIDZEW].iloc[0]
    return {"miejsce": int(wiersz["Rk"]), "punkty": int(wiersz["Pts"]), "mecze": int(wiersz["MP"]),
            "punkty_na_mecz": float(wiersz["Pts/MP"]), "liczba_klubow": len(t),
            "punkty_lidera": int(t["Pts"].max()), "pierwsze_miejsce_spadkowe": len(t) - 2,
            "punkty_pierwszego_miejsca_spadkowego": int(t.sort_values("Rk")["Pts"].iloc[-3]),
            "przewaga_nad_strefa_spadkowa": int(wiersz["Pts"] - t.sort_values("Rk")["Pts"].iloc[-3])}


# --- Mini-skauting ------------------------------------------------------------------------------

def polacz_transfery(z):
    """Zawodnik, który zmienił klub w trakcie sezonu, ma w FBref osobny wiersz dla każdego klubu.

    Wiersze o tej samej parze (Player, Born) są sumowane, a kluby łączone w jeden napis.
    """
    liczniki = ["Playing_Time_Min", "Performance_G-PK", "Performance_Ast", "Standard_Sh", "Standard_SoT"]
    ostatni = z.drop_duplicates(["Player", "Born"], keep="last").set_index(["Player", "Born"])
    sumy = z.groupby(["Player", "Born"], dropna=False)[liczniki].sum()
    kluby = z.groupby(["Player", "Born"], dropna=False)["Klub"].agg(" / ".join)
    polaczone = ostatni.drop(columns=liczniki + ["Klub"]).join(sumy).join(kluby).reset_index()
    return polaczone


def zawodnicy_ofensywni():
    """Wszyscy zawodnicy ligi ze wskaźnikami na 90 minut (łączenie tabeli standardowej i strzeleckiej)."""
    s = wczytaj("zawodnicy_standard")
    sh = wczytaj("zawodnicy_strzaly")[["Player", "Klub", "Standard_Sh", "Standard_SoT"]]
    z = s.merge(sh, on=["Player", "Klub"], validate="one_to_one")
    z = polacz_transfery(z)
    z["minuty"] = z["Playing_Time_Min"]
    # FBref czasem nie podaje wieku (debiutanci), wtedy zostaje brak wartości
    z["wiek"] = pd.to_numeric(z["Age"].astype(str).str.split("-").str[0], errors="coerce")
    dziewiecdziesiatki = z["minuty"] / 90
    z["gole_bez_karnych"] = z["Performance_G-PK"]
    z["asysty"] = z["Performance_Ast"]
    z["gole_bez_karnych_na_90"] = z["gole_bez_karnych"] / dziewiecdziesiatki
    z["asysty_na_90"] = z["asysty"] / dziewiecdziesiatki
    z["strzaly_na_90"] = z["Standard_Sh"] / dziewiecdziesiatki
    z["celne_na_90"] = z["Standard_SoT"] / dziewiecdziesiatki
    strzaly = z["Standard_Sh"].where(z["Standard_Sh"] > 0)
    z["celnosc_proc"] = z["Standard_SoT"] / strzaly * 100
    z["konwersja_proc"] = z["gole_bez_karnych"] / strzaly * 100
    return z


def dodaj_wynik(gracze, pula):
    """Wynik 0-100: średnia ważona percentyli wskaźników względem puli; brak wartości liczony jako percentyl 0."""
    gracze = gracze.copy()
    wynik = np.zeros(len(gracze))
    for wskaznik, waga in WAGI.items():
        odniesienie = pula[wskaznik].dropna().to_numpy()
        percentyle = np.array([stats.percentileofscore(odniesienie, x, kind="mean") if pd.notna(x) else 0.0
                               for x in gracze[wskaznik]])
        gracze[f"p_{wskaznik}"] = percentyle
        wynik += waga * percentyle
    gracze["wynik"] = wynik
    return gracze


def skauting(z):
    ofensywni = z[z["Pos"].str.contains(POZYCJA_PULI) & (z["minuty"] >= MIN_MINUT_SKAUTING) & z["wiek"].notna()]
    pula = ofensywni.copy()
    kandydaci = dodaj_wynik(pula[~pula["Klub"].str.contains(KLUB_WIDZEW)], pula)
    kandydaci = kandydaci.sort_values(["wynik", "minuty"], ascending=False).reset_index(drop=True)
    widzew = z[(z["Klub"].str.contains(KLUB_WIDZEW)) & z["Pos"].str.contains(POZYCJA_PULI) & (z["minuty"] >= MIN_MINUT_WIDZEW) & z["wiek"].notna()]
    widzew = dodaj_wynik(widzew, pula).sort_values("wynik", ascending=False).reset_index(drop=True)
    return pula, kandydaci, widzew


def rekord_zawodnika(r):
    return {"zawodnik": r["Player"], "klub": r["Klub"], "pozycja": r["Pos"], "wiek": int(r["wiek"]),
            "minuty": int(r["minuty"]), "gole_bez_karnych": int(r["gole_bez_karnych"]), "asysty": int(r["asysty"]),
            "strzaly": int(r["Standard_Sh"]), "wynik": float(r["wynik"]), "do_25_lat": bool(r["wiek"] <= WIEK_MLODEGO),
            **{k: (None if pd.isna(r[k]) else float(r[k])) for k in WAGI},
            **{f"p_{k}": float(r[f"p_{k}"]) for k in WAGI}}


def zapisz_shortlisty(kandydaci):
    nazwy = {"Player": "Zawodnik", "Klub": "Klub", "Pos": "Pozycja", "wiek": "Wiek", "minuty": "Minuty",
             "gole_bez_karnych": "Gole_bez_karnych", "asysty": "Asysty", "gole_bez_karnych_na_90": "Gole_bez_karnych_na_90",
             "asysty_na_90": "Asysty_na_90", "strzaly_na_90": "Strzaly_na_90", "celne_na_90": "Celne_na_90",
             "celnosc_proc": "Celnosc_proc", "konwersja_proc": "Konwersja_proc", "wynik": "Wynik"}

    def zapisz(df, sciezka):
        out = df[list(nazwy)].rename(columns=nazwy).copy()
        out.insert(0, "Miejsce", range(1, len(out) + 1))
        out["Do_25_lat"] = (df["wiek"] <= WIEK_MLODEGO).to_numpy()
        out.round(3).to_csv(sciezka, index=False, encoding="utf-8")
        print("Zapisano:", sciezka)

    zapisz(kandydaci.head(ROZMIAR_SHORTLISTY), PLIK_SHORTLISTY)
    zapisz(kandydaci[kandydaci["wiek"] <= WIEK_MLODEGO].head(ROZMIAR_SHORTLISTY), PLIK_SHORTLISTY_U25)


# --- Wykresy ------------------------------------------------------------------------------------

def kwadrant(d, xkol, ykol, xlab, ylab, tytul, podtytul, rogi, plik, jednostka_x="", jednostka_y=""):
    """Wykres kwadrantowy 18 klubów; oś Y odwrócona (u góry mniej = lepiej), średnie ligi jako linie."""
    fig, ax = w.nowy_wykres({"meta": {}}, tytul, podtytul, szerokosc=10, wysokosc=4.2, dol=0.2, stopka=STOPKA)
    inne, widzew = d[d["klub"] != KLUB_WIDZEW], d[d["klub"] == KLUB_WIDZEW]
    ax.scatter(inne[xkol], inne[ykol], s=55, color=w.GRAFIT, alpha=0.8, edgecolor=w.TLO, linewidth=0.8, zorder=3)
    ax.scatter(widzew[xkol], widzew[ykol], s=130, color=w.CZERWIEN, edgecolor=w.TLO, linewidth=1.2, zorder=4)
    sx, sy = d[xkol].mean(), d[ykol].mean()
    ax.axvline(sx, color=w.SZARY, ls="--", lw=1)
    ax.axhline(sy, color=w.SZARY, ls="--", lw=1)
    ax.invert_yaxis()
    ax.set_xlabel(xlab)
    ax.set_ylabel(ylab)
    ax.grid(axis="x", visible=True)
    ax.margins(x=0.08, y=0.1)
    # Etykiety ustawiane ręcznie (przesunięcie w jednostkach danych), gdy automatyczne rozmieszczenie
    # nakłada napis na sąsiedni punkt; pozostałe układa adjust_text
    reczne = {nazwa: przesuniecie for nazwa, przesuniecie in ETYKIETY_RECZNE.items() if nazwa in set(d["klub"])}
    teksty = []
    for _, r in d.iterrows():
        styl = {"fontsize": 8, "color": w.CZERWIEN if r["klub"] == KLUB_WIDZEW else w.GRAFIT,
                "fontweight": "bold" if r["klub"] == KLUB_WIDZEW else "normal"}
        if r["klub"] in reczne:
            dx, dy = reczne[r["klub"]]
            ax.annotate(r["klub"], (r[xkol], r[ykol]), (r[xkol] + dx, r[ykol] + dy), va="center", ha="left",
                        arrowprops={"arrowstyle": "-", "color": w.SZARY, "lw": 0.5, "shrinkA": 2, "shrinkB": 4}, **styl)
        else:
            teksty.append(ax.text(r[xkol], r[ykol], r["klub"], **styl))
    # Wszystkie punkty (także z etykietą ręczną) pozostają przeszkodami dla etykiet automatycznych
    adjust_text(teksty, x=list(d[xkol]), y=list(d[ykol]), ax=ax, expand=(1.4, 1.7),
                arrowprops={"arrowstyle": "-", "color": w.SZARY, "lw": 0.5})
    for (px, py, ha, va), tekst in zip(((0.99, 0.985, "right", "top"), (0.01, 0.985, "left", "top"),
                                        (0.99, 0.015, "right", "bottom"), (0.01, 0.015, "left", "bottom")), rogi):
        ax.text(px, py, tekst, transform=ax.transAxes, ha=ha, va=va, fontsize=8, color=w.SZARY, style="italic")
    ax.text(sx, ax.get_ylim()[1], f" średnia ligi: {w.f2(sx)}{jednostka_x}", ha="left", va="bottom", fontsize=7.5,
            color=w.TEKST_DRUGI)
    ax.text(ax.get_xlim()[0], sy, f" średnia ligi: {w.f2(sy)}{jednostka_y}", ha="left", va="bottom", fontsize=7.5,
            color=w.TEKST_DRUGI)
    w.zapisz(fig, plik)


def wykres_strzaly(d, b):
    of, de = b["strzaly_dla"], b["strzaly_przeciw"]
    kwadrant(
        d, "strzaly_dla", "strzaly_przeciw", "Strzały oddane na mecz", "Strzały dopuszczone na mecz (mniej u góry)",
        f"Strzały na mecz: Widzew {w.f2(of['wartosc'])} oddane ({of['miejsce']}. w lidze), "
        f"{w.f2(de['wartosc'])} dopuszczone ({de['miejsce']}.)",
        "Strzały na mecz, 18 klubów Ekstraklasy. Górny prawy kwadrant: więcej strzałów własnych przy mniejszej liczbie "
        "dopuszczonych. Linie: średnia ligi.",
        ("Przewaga strzałowa", "Mało strzałów po obu stronach", "Otwarte mecze", "Przewaga rywali"), "11_liga_strzaly.png")


def wykres_gole(d, b):
    of, de = b["gole_dla"], b["gole_przeciw"]
    kwadrant(
        d, "gole_dla", "gole_przeciw", "Gole zdobyte na mecz", "Gole stracone na mecz (mniej u góry)",
        f"Gole na mecz: Widzew {w.f2(of['wartosc'])} zdobyte ({of['miejsce']}. w lidze), "
        f"{w.f2(de['wartosc'])} stracone ({de['miejsce']}.)",
        "Gole na mecz, 18 klubów Ekstraklasy. Górny prawy kwadrant: więcej goli zdobytych i mniej straconych. "
        "Linie: średnia ligi.",
        ("Skuteczna obrona i atak", "Skuteczna obrona", "Wymienność goli", "Słaba obrona i atak"), "12_liga_gole.png")


def nazwa_krotka(metryka):
    """Etykieta metryki do tytułu: małe litery, bez jednostki w nawiasie."""
    return metryka["etykieta"].split(" (")[0].lower()


def wykres_percentyle(b, najlepsza, najslabsza):
    fig, ax = w.nowy_wykres(
        {"meta": {}},
        f"Najwyżej: {nazwa_krotka(b[najlepsza])}, najniżej: {nazwa_krotka(b[najslabsza])}",
        "Percentyl Widzewa wśród 18 klubów (100 = najlepszy w lidze). Wskaźniki typu „mniej = lepiej” (gole i strzały "
        "dopuszczone, kartki) mają skalę odwróconą. Wiek zespołu jest cechą neutralną.",
        szerokosc=10, wysokosc=4.2, dol=0.2, lewy=0.31, stopka=STOPKA)
    klucze = list(b)[::-1]
    y = np.arange(len(klucze))
    for pozycja, klucz in zip(y, klucze):
        r = b[klucz]
        kolor = w.SZARY_JASNY if r["kierunek"] == 0 else w.CZERWIEN
        ax.barh(pozycja, r["percentyl"], color=kolor, height=0.62, zorder=3)
        ax.text(r["percentyl"] + 1.5, pozycja, f"{r['percentyl']:.0f}", va="center", fontsize=8.5, color=w.GRAFIT,
                fontweight="bold", zorder=5, bbox={"facecolor": w.TLO, "edgecolor": "none", "pad": 1.2})
    ax.axvline(50, color=w.SZARY, ls="--", lw=1)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{b[k]['etykieta']}\n{w.f2(b[k]['wartosc'])} (średnia ligi {w.f2(b[k]['srednia_ligi'])})"
                        for k in klucze], fontsize=8)
    ax.set_xlim(0, 108)
    ax.set_xlabel("Percentyl w Ekstraklasie")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.tick_params(axis="y", length=0)
    w.zapisz(fig, "13_liga_profil_percentylowy.png")


def wykres_skauting(kandydaci, widzew):
    top = kandydaci.head(ROZMIAR_SHORTLISTY)
    wiersze = pd.concat([top.assign(grupa="shortlista"), widzew.assign(grupa="widzew")], ignore_index=True)
    kolumny = list(WAGI)
    macierz = wiersze[[f"p_{k}" for k in kolumny]].to_numpy()
    fig, ax = w.nowy_wykres(
        {"meta": {}},
        f"Prototyp skautingu: TOP {ROZMIAR_SHORTLISTY} napastników i skrzydłowych z innych klubów vs ofensywni Widzewa",
        f"Kolor komórki: percentyl w puli ({POZYCJA_PULI}, co najmniej {MIN_MINUT_SKAUTING} min), wartość: wskaźnik na 90 minut. "
        f"Wynik 0-100 to średnia ważona percentyli. Proof of Concept na danych publicznych, wymaga weryfikacji na wideo.",
        szerokosc=10, wysokosc=6.6, dol=0.14, lewy=0.27, stopka=STOPKA)
    ax.set_position([0.27, 0.14, 0.62, 0.64])
    mapa = LinearSegmentedColormap.from_list("rts", ["#F1F1F3", w.CZERWIEN])
    ax.imshow(macierz, aspect="auto", cmap=mapa, vmin=0, vmax=100)
    for i, (_, r) in enumerate(wiersze.iterrows()):
        for j, k in enumerate(kolumny):
            wartosc = r[k]
            tekst = "–" if pd.isna(wartosc) else (f"{w.f2(wartosc)}%" if k.endswith("proc") else w.f2(wartosc))
            ax.text(j, i, tekst, ha="center", va="center", fontsize=8,
                    color="white" if r[f"p_{k}"] > 62 else w.GRAFIT)
        ax.text(len(kolumny) - 0.35, i, f"{r['wynik']:.0f}", ha="left", va="center", fontsize=9.5, fontweight="bold",
                color=w.CZERWIEN if r["grupa"] == "widzew" else w.GRAFIT)
    ax.text(len(kolumny) - 0.35, -0.9, "Wynik", ha="left", va="center", fontsize=8.5, fontweight="bold", color=w.TEKST_DRUGI)
    ax.set_xticks(range(len(kolumny)))
    ax.set_xticklabels([textwrap.fill(ETYKIETY_SKAUTING[k], 14) for k in kolumny], fontsize=8)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(wiersze)))
    etykiety = [f"{r['Player']} ({r['Klub'] if r['grupa'] == 'shortlista' else 'Widzew'}, {int(r['wiek'])})"
                for _, r in wiersze.iterrows()]
    ax.set_yticklabels(etykiety, fontsize=8.5)
    for etykieta, (_, r) in zip(ax.get_yticklabels(), wiersze.iterrows()):
        if r["grupa"] == "widzew":
            etykieta.set_color(w.CZERWIEN)
            etykieta.set_fontweight("bold")
    ax.axhline(len(top) - 0.5, color=w.GRAFIT, lw=1.4)
    ax.tick_params(length=0)
    ax.grid(False)
    for strona in ax.spines.values():
        strona.set_visible(False)
    w.zapisz(fig, "14_skauting_shortlista.png")


# --- Składanie wyniku ---------------------------------------------------------------------------

def main():
    w.WYKRESY.mkdir(exist_ok=True)
    d = tabela_druzyn()
    druzyna, najlepsza, najslabsza = benchmark_druzynowy(d)
    z = zawodnicy_ofensywni()
    pula, kandydaci, widzew = skauting(z)
    if len(kandydaci) < ROZMIAR_SHORTLISTY:
        raise SystemExit("Błąd: pula kandydatów mniejsza niż rozmiar shortlisty")
    zapisz_shortlisty(kandydaci)
    mlodzi = kandydaci[kandydaci["wiek"] <= WIEK_MLODEGO]
    wynik = {
        "meta": {"sezon": "2026/27", "liczba_klubow": len(d), "zrodlo": "FBref / Sports Reference",
                 "mecze_widzewa": int(d.loc[d["klub"] == KLUB_WIDZEW, "mecze"].iloc[0])},
        "tabela": pozycja_w_tabeli(),
        "druzyna": druzyna,
        "najwyzszy_percentyl": {"klucz": najlepsza, **druzyna[najlepsza]},
        "najnizszy_percentyl": {"klucz": najslabsza, **druzyna[najslabsza]},
        "skauting": {
            "pozycja_puli": POZYCJA_PULI, "min_minut": MIN_MINUT_SKAUTING, "wiek_mlodego": WIEK_MLODEGO,
            "min_minut_widzew": MIN_MINUT_WIDZEW, "wagi": WAGI, "rozmiar_puli": len(pula),
            "liczba_kandydatow": len(kandydaci), "liczba_mlodych_kandydatow": len(mlodzi),
            "shortlista": [rekord_zawodnika(r) for _, r in kandydaci.head(ROZMIAR_SHORTLISTY).iterrows()],
            "shortlista_u25": [rekord_zawodnika(r) for _, r in mlodzi.head(ROZMIAR_SHORTLISTY).iterrows()],
            "widzew": [rekord_zawodnika(r) for _, r in widzew.iterrows()],
            "uwaga": "Wynik opiera się na percentylach wskaźników na 90 minut w puli ligowej; nie uwzględnia klasy zespołu, "
                     "roli taktycznej, jakości szans (brak xG) ani wideo. To filtr wstępny, nie ranking jakości.",
        },
    }
    PLIK_JSON.write_text(json.dumps(do_json(wynik), ensure_ascii=False, indent=2),
                         encoding="utf-8")
    print("Zapisano:", PLIK_JSON)
    wykres_strzaly(d, druzyna)
    wykres_gole(d, druzyna)
    wykres_percentyle(druzyna, najlepsza, najslabsza)
    wykres_skauting(kandydaci, widzew)
    return 0


if __name__ == "__main__":
    sys.exit(main())
