"""Mapowanie nazw klubów między tabelami ligowymi FBref a terminarzem Widzewa.

FBref zapisuje ten sam klub różnie: pełna nazwa w tabelach ligowych ("Raków Częstochowa",
"GKS Katowice"), skrócona w terminarzu ("Raków", "Katowice"). Nazwa kanoniczna to wariant
z terminarza Widzewa, bo po niej łączone są dane (siła rywala). Kluby spoza terminarza
(w tym sam Widzew) zachowują nazwę z tabeli ligowej.
"""
import re
import unicodedata

# Przedrostki form prawnych i sportowych pomijane przy porównywaniu nazw
PRZEDROSTKI = {"gks", "ks", "mks", "rks", "kks", "fc", "sa", "mfk", "tks"}
# Ręczne wyjątki: klucz znormalizowanej nazwy z tabeli ligowej -> klucz nazwy w terminarzu
ALIASY = {
    "legia warszawa": "legia warsaw",
}
_ZAMIANA_ZNAKOW = str.maketrans({"ł": "l", "Ł": "l", "ø": "o"})


def klucz(nazwa):
    """Nazwa bez polskich znaków, wielkości liter, interpunkcji i przedrostków klubowych."""
    tekst = unicodedata.normalize("NFKD", str(nazwa).translate(_ZAMIANA_ZNAKOW))
    tekst = "".join(znak for znak in tekst if not unicodedata.combining(znak)).lower()
    slowa = [s for s in re.sub(r"[^a-z0-9 ]+", " ", tekst).split() if s not in PRZEDROSTKI]
    return ALIASY.get(" ".join(slowa), " ".join(slowa))


def usun_vs(nazwa):
    """Tabele 'przeciw' mają nazwy z przedrostkiem 'vs '."""
    return re.sub(r"^vs\s+", "", str(nazwa).strip())


def dopasuj(nazwy_ligi, nazwy_terminarza):
    """Zwraca słownik {nazwa w tabeli ligowej: nazwa kanoniczna}.

    Dopasowanie: równość kluczy, w drugiej kolejności nazwa z terminarza jako pierwsze lub
    ostatnie słowa nazwy ligowej ("raków" w "raków częstochowa"). Przy kilku kandydatach
    wygrywa najdłuższa nazwa; remis oznacza brak dopasowania (nazwa ligowa bez zmian).
    """
    klucze_terminarza = {klucz(n): n for n in nazwy_terminarza}
    wynik = {}
    for nazwa in nazwy_ligi:
        k = klucz(usun_vs(nazwa))
        kandydaci = [t for t in klucze_terminarza
                     if t == k or k.startswith(t + " ") or k.endswith(" " + t)]
        if k in kandydaci:
            kandydaci = [k]
        najdluzszy = max((len(t) for t in kandydaci), default=0)
        najlepsi = [t for t in kandydaci if len(t) == najdluzszy]
        wynik[nazwa] = klucze_terminarza[najlepsi[0]] if len(najlepsi) == 1 else usun_vs(nazwa)
    return wynik


def niedopasowane(nazwy_kanoniczne, nazwy_terminarza):
    """Nazwy z terminarza, które nie wystąpiły w tabeli ligowej po mapowaniu."""
    return sorted(set(nazwy_terminarza) - set(nazwy_kanoniczne))
