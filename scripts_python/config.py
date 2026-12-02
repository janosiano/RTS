"""Wspólna konfiguracja pipeline'u: ścieżki warstw danych i definicje tabel FBref.

Warstwy danych:
    data_raw/     surowe tabele zapisane przez scrape_fbref.py (bez zmian)
    data_clean/   dane po czyszczeniu (clean_data.py)
    data_manual/  dane wprowadzone ręcznie (np. xG z zewnętrznego modelu)
"""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = ROOT / "data_raw"
DATA_CLEAN = ROOT / "data_clean"
DATA_MANUAL = ROOT / "data_manual"

BAZA_DRUZYNY = "https://fbref.com/en/squads/2232debd/"
STRONA_DRUZYNY = BAZA_DRUZYNY + "Widzew-Lodz-Stats"
LOGI_MECZOWE = {
    "strzaly": BAZA_DRUZYNY + "2026-2027/matchlogs/c36/shooting/Widzew-Lodz-Match-Logs-Ekstraklasa",
    "bramkarz": BAZA_DRUZYNY + "2026-2027/matchlogs/c36/keeper/Widzew-Lodz-Match-Logs-Ekstraklasa",
    "misc": BAZA_DRUZYNY + "2026-2027/matchlogs/c36/misc/Widzew-Lodz-Match-Logs-Ekstraklasa",
}

# Wiersze zbiorcze FBref w tabelach zawodników i nazwa podmiotu w pliku sum
PODMIOTY_ZBIORCZE = {"Squad Total": "Widzew", "Opponent Total": "Rywale"}
PLIK_SUM = DATA_CLEAN / "widzew_sumy_druzynowe.csv"


@dataclass(frozen=True)
class Tabela:
    nazwa: str  # nazwa pliku w data_clean (bez rozszerzenia)
    strona: str  # adres strony FBref z tabelą
    fraza: str  # fragment tekstu wskazujący tabelę w HTML (pd.read_html match)
    rodzaj: str  # "zawodnicy" | "terminarz" | "log"
    indeks: int = 0  # numer tabeli wśród dopasowanych do frazy
    plik_surowy: str | None = None  # nazwa pliku w data_raw, jeśli inna niż nazwa
    wiele_poziomow: bool = True  # nagłówek dwupoziomowy w pliku surowym

    @property
    def sciezka_surowa(self):
        return DATA_RAW / (self.plik_surowy or f"{self.nazwa}.csv")

    @property
    def sciezka_czysta(self):
        return DATA_CLEAN / f"{self.nazwa}.csv"


TABELE = [
    Tabela("widzew_czyste", STRONA_DRUZYNY, "Per 90 Minutes", "zawodnicy", plik_surowy="widzew_surowe_dane.csv"),
    Tabela("widzew_zawodnicy_strzaly", STRONA_DRUZYNY, "SoT/90", "zawodnicy"),
    Tabela("widzew_bramkarze", STRONA_DRUZYNY, "Save%", "zawodnicy"),
    Tabela("widzew_zawodnicy_czas_gry", STRONA_DRUZYNY, "On-Off", "zawodnicy"),
    Tabela("widzew_zawodnicy_faule", STRONA_DRUZYNY, "Fls", "zawodnicy"),
    Tabela(
        "widzew_terminarz_czysty", STRONA_DRUZYNY, "Attendance", "terminarz",
        plik_surowy="widzew_terminarz_surowy.csv", wiele_poziomow=False,
    ),
]
for _nazwa, _strona in LOGI_MECZOWE.items():
    # Pierwsza tabela na stronie logów dotyczy Widzewa, druga rywali
    TABELE.append(Tabela(f"widzew_log_{_nazwa}_dla", _strona, "Opponent", "log", indeks=0))
    TABELE.append(Tabela(f"widzew_log_{_nazwa}_przeciw", _strona, "Opponent", "log", indeks=1))


# --- Cała Ekstraklasa (benchmark ligowy i mini-skauting) ---
SEZON_LIGI = "2026-2027"
BAZA_LIGI = f"https://fbref.com/en/comps/36/{SEZON_LIGI}/"
PLIK_TERMINARZA = DATA_CLEAN / "widzew_terminarz_czysty.csv"
NAZWA_WIDZEWA = "Widzew Łódź"


def _strona_ligi(podstrona=""):
    return f"{BAZA_LIGI}{podstrona}{SEZON_LIGI}-Ekstraklasa-Stats"


@dataclass(frozen=True)
class TabelaLigi:
    nazwa: str  # nazwa pliku w data_clean (bez rozszerzenia)
    strona: str  # adres strony FBref z tabelą
    wzorzec_id: str  # wyrażenie regularne dla atrybutu id tabeli w HTML
    fraza: str  # dosłowny fragment HTML, na którego pojawienie się czeka scraper
    rodzaj: str  # "tabela" | "druzyny" | "zawodnicy"
    plik_surowy: str | None = None
    wiele_poziomow: bool = True  # nagłówek dwupoziomowy w pliku surowym

    @property
    def sciezka_surowa(self):
        return DATA_RAW / (self.plik_surowy or f"{self.nazwa}.csv")

    @property
    def sciezka_czysta(self):
        return DATA_CLEAN / f"{self.nazwa}.csv"


def _druzyny(nazwa, podstrona, id_tabeli):
    """Tabele drużynowe 'dla' i 'przeciw' z jednej strony ligi."""
    return [
        TabelaLigi(f"ekstraklasa_druzyny_{nazwa}_{sufiks}", _strona_ligi(podstrona),
                   f"^stats_squads_{id_tabeli}_{kierunek}$", f'id="stats_squads_{id_tabeli}_{kierunek}"', "druzyny")
        for sufiks, kierunek in (("dla", "for"), ("przeciw", "against"))
    ]


TABELE_LIGI = [
    TabelaLigi("ekstraklasa_tabela", _strona_ligi(), r"^results.*_overall$", '_overall"', "tabela",
               plik_surowy="ekstraklasa_tabela_raw.csv", wiele_poziomow=False),
    *_druzyny("standard", "stats/", "standard"),
    *_druzyny("strzaly", "shooting/", "shooting"),
    *_druzyny("bramkarze", "keepers/", "keeper"),
    *_druzyny("misc", "misc/", "misc"),
    TabelaLigi("ekstraklasa_zawodnicy_standard", _strona_ligi("stats/"), "^stats_standard$", 'id="stats_standard"', "zawodnicy"),
    TabelaLigi("ekstraklasa_zawodnicy_strzaly", _strona_ligi("shooting/"), "^stats_shooting$", 'id="stats_shooting"', "zawodnicy"),
    TabelaLigi("ekstraklasa_zawodnicy_czas_gry", _strona_ligi("playingtime/"), "^stats_playing_time$", 'id="stats_playing_time"', "zawodnicy"),
]
