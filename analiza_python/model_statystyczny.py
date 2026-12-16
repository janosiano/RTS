"""Silnik statystyczny: liczy wszystkie metryki analizy z plików w data_clean/ i data_manual/.

Wynik zapisuje do data_clean/metryki_podsumowanie.json, który jest jedynym źródłem liczb
dla wykresów, analizy (analiza_wynikow.md) i raportu PDF.

Uruchomienie:  python analiza_python/model_statystyczny.py

Model:
    - oczekiwane punkty (xPts): dla każdego meczu rozkład Poissona z xG i xGA jako średnimi liczby
      goli obu drużyn (niezależne rozkłady), prawdopodobieństwa W/R/P przeliczone na punkty,
    - symulacja Monte Carlo: losowanie wyniku każdego meczu z tych samych rozkładów (stałe ziarno),
    - punkty z bilansu bramek: ten sam model, ale ze średnimi z całego sezonu (gole zdobyte/stracone na mecz).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
DANE = ROOT / "data_clean"
RECZNE = ROOT / "data_manual"
PLIK_WYNIKOWY = DANE / "metryki_podsumowanie.json"
PLIK_TABELI_LIGOWEJ = DANE / "ekstraklasa_tabela.csv"  # kolumny: Opponent, MP, Pts (opcjonalny)

ZIARNO = 42
LICZBA_SYMULACJI = 10_000
OKNO_KROCZACE = 5
KOLEJKA_PRZELOMU = 10  # podział przyjęty po obejrzeniu danych (hipoteza, nie wynik testu)
MIN_MINUT = 270
MAKS_GOLI = 15
PUNKTY = {"W": 3, "D": 1, "L": 0}
PREFIKS_LOGU = r"^(For|Against)_Widzew_Łódź_"
FORMACJA_ANALIZOWANA = "4-1-4-1"


# --- Wczytywanie danych -------------------------------------------------------------------------

def wczytaj_log(nazwa):
    """Wczytuje log meczowy i usuwa prefiks grupy z nazw kolumn."""
    df = pd.read_csv(DANE / f"widzew_log_{nazwa}.csv")
    df.columns = df.columns.str.replace(PREFIKS_LOGU, "", regex=True)
    return df


def wczytaj_mecze():
    """Rozegrane mecze ligowe z terminarza połączone z xG/xGA (klucz: data)."""
    terminarz = pd.read_csv(DANE / "widzew_terminarz_czysty.csv")
    rozegrane = terminarz[terminarz["Result"].isin(PUNKTY)].copy()
    xg = pd.read_csv(RECZNE / "widzew_xg.csv")
    mecze = rozegrane.merge(xg[["Date", "Round", "Opponent", "Venue", "xG", "xGA"]],
                            on="Date", suffixes=("", "_xg"), validate="one_to_one")
    for kolumna in ("Round", "Opponent", "Venue"):
        niezgodne = mecze[mecze[kolumna] != mecze[f"{kolumna}_xg"]]
        if len(niezgodne):
            raise ValueError(f"Niezgodność kolumny {kolumna} między terminarzem a xG: {niezgodne['Date'].tolist()}")
    if len(mecze) != len(rozegrane):
        raise ValueError("Brak xG dla części rozegranych meczów")
    mecze["Kolejka"] = mecze["Round"].str.extract(r"(\d+)")[0].astype(int)
    mecze["Pkt"] = mecze["Result"].map(PUNKTY)
    mecze["xGD"] = mecze["xG"] - mecze["xGA"]
    return mecze.sort_values("Kolejka").reset_index(drop=True)


def wczytaj_sile_rywali(sciezka=PLIK_TABELI_LIGOWEJ):
    """Tabela ligowa (Opponent, MP, Pts) do oceny siły rywali; None, gdy brak pliku."""
    sciezka = Path(sciezka)
    if not sciezka.exists():
        return None
    return pd.read_csv(sciezka)[["Opponent", "MP", "Pts"]]


def dolacz_sile_rywala(m, tabela_ligowa):
    """Dodaje do meczów ppm_rywala: punkty na mecz rywala w lidze bez bezpośredniego meczu z Widzewem.

    Punkty rywala w tabeli zawierają mecz z Widzewem (wynik Widzewa W/D/L oznacza dla rywala 0/1/3 pkt),
    więc odejmujemy go, żeby miara siły nie zależała od analizowanego meczu. Zakładany jest jeden
    mecz ligowy z każdym rywalem (zgodnie z terminarzem do tej pory).
    """
    z = m.merge(tabela_ligowa, on="Opponent", how="left")
    punkty_rywala_w_meczu = z["Result"].map({"W": 0, "D": 1, "L": 3})
    z["ppm_rywala"] = (z["Pts"] - punkty_rywala_w_meczu) / (z["MP"] - 1)
    return z


# --- Model Poissona -----------------------------------------------------------------------------

def prawdopodobienstwa_wyniku(lambda_dla, lambda_przeciw):
    """P(wygrana), P(remis), P(porażka) dla niezależnych rozkładów Poissona."""
    k = np.arange(MAKS_GOLI + 1)
    macierz = np.outer(stats.poisson.pmf(k, lambda_dla), stats.poisson.pmf(k, lambda_przeciw))
    macierz /= macierz.sum()
    return np.tril(macierz, -1).sum(), np.trace(macierz), np.triu(macierz, 1).sum()


def oczekiwane_punkty(lambda_dla, lambda_przeciw):
    wygrana, remis, _ = prawdopodobienstwa_wyniku(lambda_dla, lambda_przeciw)
    return 3 * wygrana + remis


def symulacja_monte_carlo(mecze, liczba=LICZBA_SYMULACJI, ziarno=ZIARNO):
    """Rozkład sumy punktów przy jakości szans z xG i xGA."""
    rng = np.random.default_rng(ziarno)
    gole_dla = rng.poisson(mecze["xG"].to_numpy(), size=(liczba, len(mecze)))
    gole_przeciw = rng.poisson(mecze["xGA"].to_numpy(), size=(liczba, len(mecze)))
    punkty = (3 * (gole_dla > gole_przeciw) + (gole_dla == gole_przeciw)).sum(axis=1)
    rzeczywiste = int(mecze["Pkt"].sum())
    wartosci, liczebnosci = np.unique(punkty, return_counts=True)
    return {
        "liczba_symulacji": liczba,
        "ziarno": ziarno,
        "srednia": float(punkty.mean()),
        "odchylenie": float(punkty.std(ddof=1)),
        "mediana": float(np.median(punkty)),
        "poziom_dolny": 5,
        "poziom_gorny": 95,
        "percentyl_5": float(np.percentile(punkty, 5)),
        "percentyl_95": float(np.percentile(punkty, 95)),
        "punkty_rzeczywiste": rzeczywiste,
        "p_nie_wiecej_niz_rzeczywiste": float((punkty <= rzeczywiste).mean()),
        "p_co_najmniej_rzeczywiste": float((punkty >= rzeczywiste).mean()),
        "rozklad": {int(w): float(l / liczba) for w, l in zip(wartosci, liczebnosci)},
    }


# --- Podsumowania meczowe -----------------------------------------------------------------------

def podsumuj(m):
    """Podstawowe liczby dla podzbioru meczów."""
    n = len(m)
    if n == 0:
        return {"mecze": 0}
    return {
        "mecze": n,
        "punkty": int(m["Pkt"].sum()),
        "punkty_na_mecz": float(m["Pkt"].mean()),
        "gole_zdobyte": int(m["GF"].sum()),
        "gole_stracone": int(m["GA"].sum()),
        "xg": float(m["xG"].sum()),
        "xga": float(m["xGA"].sum()),
        "xgd": float(m["xGD"].sum()),
        "xg_na_mecz": float(m["xG"].mean()),
        "xga_na_mecz": float(m["xGA"].mean()),
        "xgd_na_mecz": float(m["xGD"].mean()),
        "xpts": float(m["xPts"].sum()),
    }


def bilans(m):
    n = len(m)
    polowa = n // 2
    wyniki = m["Result"].value_counts()
    return {
        "w": int(wyniki.get("W", 0)), "d": int(wyniki.get("D", 0)), "l": int(wyniki.get("L", 0)),
        "punkty": int(m["Pkt"].sum()),
        "gole_zdobyte": int(m["GF"].sum()),
        "gole_stracone": int(m["GA"].sum()),
        "remisy": int((m["Result"] == "D").sum()),
        "mecze_roznica_max_1": int(((m["GF"] - m["GA"]).abs() <= 1).sum()),
        "mecze_pierwsza_polowa": polowa,
        "punkty_pierwsza_polowa": int(m["Pkt"].head(polowa).sum()),
        "punkty_druga_polowa": int(m["Pkt"].tail(n - polowa).sum()),
    }


def gole_samobojcze(m):
    """Gole samobójcze obu stron oraz punkty po ich odjęciu z wyników."""
    og_widzew = wczytaj_log("misc_dla")[["Date", "Performance_OG"]].rename(columns={"Performance_OG": "og_widzew"})
    og_rywale = wczytaj_log("misc_przeciw")[["Date", "Performance_OG"]].rename(columns={"Performance_OG": "og_rywale"})
    x = m.merge(og_widzew, on="Date").merge(og_rywale, on="Date")
    gf, ga = x["GF"] - x["og_rywale"], x["GA"] - x["og_widzew"]
    punkty = (3 * (gf > ga) + (gf == ga)).sum()
    return {
        "widzew": int(x["og_widzew"].sum()),
        "rywale": int(x["og_rywale"].sum()),
        "mecze_widzew": [{"kolejka": int(w.Kolejka), "rywal": w.Opponent, "wynik": f"{int(w.GF)}:{int(w.GA)}"}
                         for w in x[x["og_widzew"] > 0].itertuples()],
        "mecze_rywale": [{"kolejka": int(w.Kolejka), "rywal": w.Opponent, "wynik": f"{int(w.GF)}:{int(w.GA)}"}
                         for w in x[x["og_rywale"] > 0].itertuples()],
        "punkty_bez_samobojow": int(punkty),
    }


def rekord_posiadania(m, prog=50):
    def rekord(x):
        return {
            "mecze": len(x),
            "w": int((x["Result"] == "W").sum()), "d": int((x["Result"] == "D").sum()), "l": int((x["Result"] == "L").sum()),
            "remisy_0_0": int(((x["GF"] == 0) & (x["GA"] == 0)).sum()),
        }
    return {"prog_proc": prog, "co_najmniej_50": rekord(m[m["Poss"] >= prog]), "ponizej_50": rekord(m[m["Poss"] < prog])}


def korelacja(x, y):
    pearson_r, pearson_p = stats.pearsonr(x, y)
    spearman_rho, spearman_p = stats.spearmanr(x, y)
    return {"pearson_r": float(pearson_r), "pearson_p": float(pearson_p),
            "spearman_rho": float(spearman_rho), "spearman_p": float(spearman_p)}


def korelacje_posiadania(m):
    return {
        "n": len(m),
        "posiadanie_xg": korelacja(m["Poss"], m["xG"]),
        "posiadanie_xga": korelacja(m["Poss"], m["xGA"]),
        "posiadanie_xgd": korelacja(m["Poss"], m["xGD"]),
        "uwaga": f"Mała próba (n={len(m)}): p-value orientacyjne, istotne efekty wymagałyby większej liczby meczów.",
    }


def srednia_kroczaca(m, okno=OKNO_KROCZACE):
    rolling = m[["xG", "xGA", "xGD"]].rolling(okno).mean()
    zakres = m["Kolejka"] >= m["Kolejka"].iloc[okno - 1]
    return {
        "okno": okno,
        "kolejki": m.loc[zakres, "Kolejka"].astype(int).tolist(),
        "xg": rolling.loc[zakres, "xG"].tolist(),
        "xga": rolling.loc[zakres, "xGA"].tolist(),
        "xgd": rolling.loc[zakres, "xGD"].tolist(),
        "maksimum_xgd": float(rolling["xGD"].max()),
        "kolejka_maksimum_xgd": int(m.loc[rolling["xGD"].idxmax(), "Kolejka"]),
        "minimum_xgd": float(rolling["xGD"].min()),
        "kolejka_minimum_xgd": int(m.loc[rolling["xGD"].idxmin(), "Kolejka"]),
        "ostatnia_xg": float(rolling["xG"].iloc[-1]),
        "ostatnia_xga": float(rolling["xGA"].iloc[-1]),
        "ostatnia_xgd": float(rolling["xGD"].iloc[-1]),
    }


def analiza_przelomu(m, kolejka=KOLEJKA_PRZELOMU):
    przed, po = m[m["Kolejka"] <= kolejka], m[m["Kolejka"] > kolejka]
    test = stats.mannwhitneyu(przed["xGD"], po["xGD"], alternative="two-sided")
    return {
        "kolejka_przelomu": kolejka,
        "przed": podsumuj(przed),
        "po": podsumuj(po),
        "mann_whitney_xgd_p": float(test.pvalue),
        "uwaga": "Podział wybrany po obejrzeniu danych; p-value ma charakter opisowy, nie potwierdzający.",
    }


# --- Formacje -----------------------------------------------------------------------------------

def kontekst_grupy(x):
    """Dom/wyjazd i formacja rywala w grupie meczów."""
    return {
        "mecze_dom": int((x["Venue"] == "Home").sum()),
        "mecze_wyjazd": int((x["Venue"] == "Away").sum()),
        "rywal_trzech_obroncow": int(x["Opp Formation"].astype(str).str.startswith("3").sum()),
        "formacje_rywali": x["Opp Formation"].value_counts().to_dict(),
    }


def analiza_formacji(m, tabela_ligowa=None):
    maska = m["Formation"] == FORMACJA_ANALIZOWANA
    grupy = {FORMACJA_ANALIZOWANA: m[maska], "pozostale": m[~maska]}
    wynik = {"analizowana": FORMACJA_ANALIZOWANA, "grupy": {}}
    for nazwa, x in grupy.items():
        wynik["grupy"][nazwa] = {**podsumuj(x), "kontekst": kontekst_grupy(x)}
    test = stats.mannwhitneyu(grupy[FORMACJA_ANALIZOWANA]["xGD"], grupy["pozostale"]["xGD"], alternative="two-sided")
    wynik["mann_whitney_xgd_p"] = float(test.pvalue)
    wynik["wszystkie_formacje"] = {
        f: {"mecze": len(x), "punkty": int(x["Pkt"].sum()), "xg_na_mecz": float(x["xG"].mean()),
            "xga_na_mecz": float(x["xGA"].mean())}
        for f, x in m.groupby("Formation")
    }
    if tabela_ligowa is None:
        wynik["sila_rywala"] = {
            "dostepna": False,
            "uwaga": "Brak tabeli ligowej (data_clean/ekstraklasa_tabela.csv): kontrola siły rywala niedostępna, "
                     "porównanie uwzględnia wyłącznie dom/wyjazd i formację rywala.",
        }
    else:
        wynik["sila_rywala"] = kontrola_sily_rywala(dolacz_sile_rywala(m, tabela_ligowa))
    return wynik


def regresja_ols(y, zmienne):
    """OLS z wyrazem wolnym; zwraca R2, liczbę stopni swobody i współczynniki z błędem, p i 95% CI.

    zmienne: słownik {nazwa: wektor}. Błędy standardowe klasyczne (homoskedastyczne), rozkład t.
    """
    y = np.asarray(y, dtype=float)
    X = np.column_stack([np.ones(len(y))] + [np.asarray(v, dtype=float) for v in zmienne.values()])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    reszty = y - X @ beta
    df = len(y) - X.shape[1]
    se = np.sqrt(np.diag(reszty @ reszty / df * np.linalg.inv(X.T @ X)))
    t_krytyczne = stats.t.ppf(0.975, df)
    wynik = {"n": len(y), "df": df, "r2": float(1 - reszty @ reszty / ((y - y.mean()) @ (y - y.mean())))}
    for nazwa, b, blad in zip(zmienne, beta[1:], se[1:]):
        wynik[nazwa] = {"b": float(b), "se": float(blad), "p": float(2 * stats.t.sf(abs(b / blad), df)),
                        "ci_dol": float(b - t_krytyczne * blad), "ci_gora": float(b + t_krytyczne * blad)}
    return wynik


def kontrola_sily_rywala(z):
    """Czy różnica bilansu xG między 4-1-4-1 a resztą utrzymuje się po uwzględnieniu klasy rywala i miejsca meczu."""
    brak = z.loc[z["ppm_rywala"].isna(), "Opponent"].tolist()
    z = z.dropna(subset=["ppm_rywala"]).copy()
    w_formacji = z["Formation"] == FORMACJA_ANALIZOWANA
    ppm_grup = {FORMACJA_ANALIZOWANA: z.loc[w_formacji, "ppm_rywala"], "pozostale": z.loc[~w_formacji, "ppm_rywala"]}
    test_ppm = stats.mannwhitneyu(*ppm_grup.values(), alternative="two-sided")
    spearman = stats.spearmanr(z["ppm_rywala"], z["xGD"])
    zmienna_formacji = w_formacji.astype(float).to_numpy()
    dom = (z["Venue"] == "Home").astype(float).to_numpy()
    ppm = z["ppm_rywala"].to_numpy()
    y = z["xGD"].to_numpy()
    return {
        "dostepna": True,
        "miara": "punkty na mecz rywala w lidze, bez meczu z Widzewem",
        "n_meczow": len(z),
        "srednia_ppm_rywala": {n: float(v.mean()) for n, v in ppm_grup.items()},
        "mann_whitney_ppm_p": float(test_ppm.pvalue),
        "korelacja_ppm_xgd": {"spearman_rho": float(spearman.statistic), "spearman_p": float(spearman.pvalue)},
        "regresja": {
            "zmienna_zalezna": "bilans xG w meczu",
            "proste": regresja_ols(y, {"formacja": zmienna_formacji}),
            "z_sila": regresja_ols(y, {"formacja": zmienna_formacji, "ppm_rywala": ppm}),
            "pelne": regresja_ols(y, {"formacja": zmienna_formacji, "ppm_rywala": ppm, "dom": dom}),
        },
        "uwaga": "n jest małe, a dopasowanie obejmuje kilka zmiennych naraz; wynik jest opisowy, nie potwierdzający.",
        "rywale_bez_dopasowania": brak,
    }


# --- Zawodnicy na 90 minut ----------------------------------------------------------------------

def statystyki_zawodnikow(min_minut=MIN_MINUT):
    strzaly = pd.read_csv(DANE / "widzew_zawodnicy_strzaly.csv")
    czas = pd.read_csv(DANE / "widzew_zawodnicy_czas_gry.csv")
    faule = pd.read_csv(DANE / "widzew_zawodnicy_faule.csv")
    z = (czas[["Player", "Pos", "MP", "Playing_Time_Min"]]
         .merge(strzaly[["Player", "Standard_Gls", "Standard_Sh", "Standard_SoT"]], on="Player", validate="one_to_one")
         .merge(faule[["Player", "Performance_CrdY", "Performance_CrdR", "Performance_Fls", "Performance_Fld"]],
                on="Player", validate="one_to_one"))
    z = z.rename(columns={"Playing_Time_Min": "minuty", "Standard_Gls": "gole", "Standard_Sh": "strzaly",
                          "Standard_SoT": "celne", "Performance_CrdY": "zolte", "Performance_CrdR": "czerwone",
                          "Performance_Fls": "faule", "Performance_Fld": "faulowany"})
    z["dziewiecdziesiatki"] = z["minuty"] / 90
    kwalifikowani = z[(z["minuty"] >= min_minut) & (z["Pos"] != "GK")].copy()

    def na_90(licznik, dziewiecdziesiatki):
        return licznik / dziewiecdziesiatki

    def dodaj_wskazniki(d):
        d["strzaly_na_90"] = na_90(d["strzaly"], d["dziewiecdziesiatki"])
        d["celne_na_90"] = na_90(d["celne"], d["dziewiecdziesiatki"])
        d["gole_na_90"] = na_90(d["gole"], d["dziewiecdziesiatki"])
        d["celnosc_proc"] = (d["celne"] / d["strzaly"].where(d["strzaly"] > 0)) * 100
        d["konwersja_proc"] = (d["gole"] / d["strzaly"].where(d["strzaly"] > 0)) * 100
        d["faule_na_90"] = na_90(d["faule"], d["dziewiecdziesiatki"])
        d["kartki_na_90"] = na_90(d["zolte"] + d["czerwone"], d["dziewiecdziesiatki"])
        return d

    kwalifikowani = dodaj_wskazniki(kwalifikowani)
    suma = kwalifikowani[["minuty", "gole", "strzaly", "celne", "zolte", "czerwone", "faule"]].sum()
    zespol = dodaj_wskazniki(pd.DataFrame([{**suma.to_dict(), "dziewiecdziesiatki": suma["minuty"] / 90}])).iloc[0]
    kolumny = ["Player", "Pos", "MP", "minuty", "gole", "strzaly", "celne", "zolte", "czerwone", "faule",
               "strzaly_na_90", "celne_na_90", "gole_na_90", "celnosc_proc", "konwersja_proc", "faule_na_90",
               "kartki_na_90"]
    wszyscy_strzelcy = z[z["Pos"] != "GK"]
    suma_goli = int(wszyscy_strzelcy["gole"].sum())
    najlepszy = wszyscy_strzelcy.sort_values("gole", ascending=False).iloc[0]
    lider_na_90 = kwalifikowani.sort_values("strzaly_na_90", ascending=False).iloc[0]
    bez_gola = wszyscy_strzelcy[wszyscy_strzelcy["gole"] == 0].sort_values("strzaly", ascending=False).head(2)
    return {
        "prog_minut": min_minut,
        "liczba_kwalifikowanych": len(kwalifikowani),
        "liczba_zawodnikow_w_polu": len(wszyscy_strzelcy),
        "srednia_zespolu": {k: float(zespol[k]) for k in ("strzaly_na_90", "celne_na_90", "gole_na_90", "celnosc_proc",
                                                          "konwersja_proc", "faule_na_90", "kartki_na_90")},
        "gole_zawodnikow_w_polu": suma_goli,
        "najlepszy_strzelec": {"zawodnik": najlepszy["Player"], "gole": int(najlepszy["gole"]),
                               "udzial_w_golach_zawodnikow": float(najlepszy["gole"] / suma_goli)},
        "lider_strzaly_na_90": {"zawodnik": lider_na_90["Player"], "strzaly_na_90": float(lider_na_90["strzaly_na_90"]),
                                "minuty": int(lider_na_90["minuty"])},
        "najwiecej_strzalow_bez_gola": [
            {"zawodnik": w.Player, "strzaly": int(w.strzaly), "celne": int(w.celne)} for w in bez_gola.itertuples()],
        "najwiecej_strzalow": [
            {"zawodnik": r.Player, "strzaly": int(r.strzaly), "celne": int(r.celne), "gole": int(r.gole)}
            for r in wszyscy_strzelcy.sort_values("strzaly", ascending=False).head(5).itertuples()],
        "lista": kwalifikowani[kolumny].sort_values("minuty", ascending=False).to_dict(orient="records"),
    }


def statystyki_druzyny(m):
    """Liczby drużynowe z pliku sum oraz logów meczowych."""
    sumy = pd.read_csv(DANE / "widzew_sumy_druzynowe.csv")

    def suma(tabela, podmiot, metryka):
        wiersz = sumy[(sumy["tabela"] == tabela) & (sumy["podmiot"] == podmiot) & (sumy["metryka"] == metryka)]
        return float(wiersz["wartosc"].iloc[0])

    strzaly = {p: suma("widzew_zawodnicy_strzaly", p, "Standard_Sh") for p in ("Widzew", "Rywale")}
    gole = {p: suma("widzew_zawodnicy_strzaly", p, "Standard_Gls") for p in ("Widzew", "Rywale")}
    celne = {p: suma("widzew_zawodnicy_strzaly", p, "Standard_SoT") for p in ("Widzew", "Rywale")}
    czyste_dla = int(wczytaj_log("bramkarz_dla")["Performance_CS"].sum())
    czyste_przeciw = int(wczytaj_log("bramkarz_przeciw")["Performance_CS"].sum())
    ga = {p: suma("widzew_bramkarze", p, "Performance_GA") for p in ("Widzew", "Rywale")}
    sota = {p: suma("widzew_bramkarze", p, "Performance_SoTA") for p in ("Widzew", "Rywale")}
    return {
        "strzaly": {"widzew": strzaly["Widzew"], "rywale": strzaly["Rywale"]},
        "celne": {"widzew": celne["Widzew"], "rywale": celne["Rywale"]},
        "gole_ze_strzalow": {"widzew": gole["Widzew"], "rywale": gole["Rywale"]},
        "konwersja_proc": {"widzew": 100 * gole["Widzew"] / strzaly["Widzew"], "rywale": 100 * gole["Rywale"] / strzaly["Rywale"]},
        "skutecznosc_bramkarza_proc": {  # parady: 1 - stracone / celne strzały przeciwnika
            "widzew": 100 * (1 - ga["Widzew"] / sota["Widzew"]), "rywale": 100 * (1 - ga["Rywale"] / sota["Rywale"])},
        "czyste_konta": {"widzew": czyste_dla, "rywale": czyste_przeciw},
        "zolte_kartki": {"widzew": suma("widzew_zawodnicy_faule", "Widzew", "Performance_CrdY"),
                         "rywale": suma("widzew_zawodnicy_faule", "Rywale", "Performance_CrdY")},
        "czerwone_kartki": {"widzew": suma("widzew_zawodnicy_faule", "Widzew", "Performance_CrdR"),
                            "rywale": suma("widzew_zawodnicy_faule", "Rywale", "Performance_CrdR")},
    }


# --- Składanie wyniku ---------------------------------------------------------------------------

def do_json(obiekt):
    """Konwersja typów numpy/pandas do typów zgodnych z JSON; NaN zamieniane na None."""
    if isinstance(obiekt, dict):
        return {str(k): do_json(v) for k, v in obiekt.items()}
    if isinstance(obiekt, (list, tuple)):
        return [do_json(v) for v in obiekt]
    if isinstance(obiekt, (np.integer,)):
        return int(obiekt)
    if isinstance(obiekt, (float, np.floating)):
        return None if np.isnan(obiekt) else round(float(obiekt), 6)
    if obiekt is pd.NA:
        return None
    return obiekt


def policz_metryki():
    m = wczytaj_mecze()
    m["xPts"] = [oczekiwane_punkty(a, b) for a, b in zip(m["xG"], m["xGA"])]
    n = len(m)
    xpts_bilans = n * oczekiwane_punkty(m["GF"].sum() / n, m["GA"].sum() / n)
    zawodnicy = statystyki_zawodnikow()
    gole_zawodnikow = zawodnicy["gole_zawodnikow_w_polu"]
    najgorszy = m.loc[m["xGD"].idxmin()]
    return do_json({
        "meta": {
            "n_meczow": n,
            "stan_na_kolejke": int(m["Kolejka"].max()),
            "data_ostatniego_meczu": str(m["Date"].iloc[-1]),
            "ziarno": ZIARNO,
            "liczba_symulacji": LICZBA_SYMULACJI,
            "kolejka_przelomu": KOLEJKA_PRZELOMU,
            "min_minut_zawodnika": MIN_MINUT,
            "zrodla": {
                "statystyki_meczowe": "FBref / Sports Reference",
                "xg_xga": "Dane wprowadzone ręcznie z zewnętrznego modelu statystycznego (użytek niekomercyjny, edukacyjny)",
            },
        },
        "bilans": bilans(m),
        "gole_samobojcze": gole_samobojcze(m),
        "posiadanie": rekord_posiadania(m),
        "punkty_oczekiwane": {
            "xpts_z_xg": float(m["xPts"].sum()),
            "punkty_rzeczywiste": int(m["Pkt"].sum()),
            "roznica_rzeczywiste_minus_xpts": float(m["Pkt"].sum() - m["xPts"].sum()),
            "xpts_z_bilansu_bramek": float(xpts_bilans),
        },
        "xg": {
            **podsumuj(m),
            "gole_zawodnikow": gole_zawodnikow,
            "gole_zawodnikow_minus_xg": float(gole_zawodnikow - m["xG"].sum()),
            "mecze_dodatni_bilans": int((m["xGD"] > 0).sum()),
            "mecze_ujemny_bilans": int((m["xGD"] < 0).sum()),
            "najgorszy_mecz": {"kolejka": int(najgorszy["Kolejka"]), "rywal": najgorszy["Opponent"],
                               "xg": float(najgorszy["xG"]), "xga": float(najgorszy["xGA"]),
                               "xgd": float(najgorszy["xGD"])},
            "gole_stracone_minus_xga": float(m["GA"].sum() - m["xGA"].sum()),
            "wg_wyniku": {w: podsumuj(m[m["Result"] == w]) for w in ("W", "D", "L")},
            "dom": podsumuj(m[m["Venue"] == "Home"]),
            "wyjazd": podsumuj(m[m["Venue"] == "Away"]),
            "pierwsze_polowa": podsumuj(m.head(n // 2)),
            "druga_polowa": podsumuj(m.tail(n - n // 2)),
            "ostatnie_5": podsumuj(m.tail(5)),
            "przelom": analiza_przelomu(m),
        },
        "monte_carlo": symulacja_monte_carlo(m),
        "srednia_kroczaca": srednia_kroczaca(m),
        "korelacje": korelacje_posiadania(m),
        "formacje": analiza_formacji(m, wczytaj_sile_rywali()),
        "druzyna": statystyki_druzyny(m),
        "zawodnicy": zawodnicy,
        "mecze": [
            {"kolejka": int(r["Kolejka"]), "data": r["Date"], "rywal": r["Opponent"], "miejsce": r["Venue"],
             "wynik": r["Result"], "gole_zdobyte": int(r["GF"]), "gole_stracone": int(r["GA"]),
             "punkty": int(r["Pkt"]), "xg": float(r["xG"]), "xga": float(r["xGA"]), "xgd": float(r["xGD"]),
             "xpts": float(r["xPts"]), "posiadanie": float(r["Poss"]), "formacja": r["Formation"],
             "formacja_rywala": r["Opp Formation"]}
            for _, r in m.iterrows()
        ],
    })


def main():
    metryki = policz_metryki()
    PLIK_WYNIKOWY.write_text(json.dumps(metryki, ensure_ascii=False, indent=2), encoding="utf-8")
    b, p, mc, x = metryki["bilans"], metryki["punkty_oczekiwane"], metryki["monte_carlo"], metryki["xg"]
    print(f"Zapisano: {PLIK_WYNIKOWY}")
    print(f"Bilans: {b['w']}W {b['d']}D {b['l']}L, {b['punkty']} pkt, bramki {b['gole_zdobyte']}:{b['gole_stracone']}")
    print(f"xG {x['xg']:.2f}, xGA {x['xga']:.2f}, bilans {x['xgd']:+.2f}")
    print(f"xPts z xG {p['xpts_z_xg']:.2f}, z bilansu bramek {p['xpts_z_bilansu_bramek']:.2f}, rzeczywiste {p['punkty_rzeczywiste']}")
    print(f"Monte Carlo ({mc['liczba_symulacji']}): średnia {mc['srednia']:.2f}, "
          f"5-95%: {mc['percentyl_5']:.0f}-{mc['percentyl_95']:.0f}, P(<={mc['punkty_rzeczywiste']}) = "
          f"{mc['p_nie_wiecej_niz_rzeczywiste']:.2%}")


if __name__ == "__main__":
    main()
