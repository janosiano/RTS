"""Klient przeglądarki Chrome do pobierania stron FBref w jednej sesji.

Jedna sesja oznacza jednorazowe przejście zabezpieczenia Cloudflare. Przerwy między
żądaniami ograniczają ryzyko blokady przez limit zapytań FBref.
"""
import random
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait

MIN_PRZERWA_S = 6.0  # FBref ogranicza liczbę zapytań do ok. 10 na minutę
LOSOWE_OPOZNIENIE_S = 3.0
TIMEOUT_TABEL_S = 45


def zbuduj_przegladarke():
    """Tworzy widoczną przeglądarkę Chrome; sterownik dobiera Selenium Manager."""
    opcje = Options()
    # Ograniczenie wykrywania automatyzacji przez przeglądarkę
    opcje.add_argument("--disable-blink-features=AutomationControlled")
    opcje.add_experimental_option("excludeSwitches", ["enable-automation"])
    opcje.add_experimental_option("useAutomationExtension", False)
    return webdriver.Chrome(service=Service(), options=opcje)


class SesjaFBref:
    """Kontekst zarządzający przeglądarką; pobiera strony z zachowaniem przerw."""

    def __init__(self, min_przerwa=MIN_PRZERWA_S, losowe_opoznienie=LOSOWE_OPOZNIENIE_S, timeout=TIMEOUT_TABEL_S):
        self.min_przerwa = min_przerwa
        self.losowe_opoznienie = losowe_opoznienie
        self.timeout = timeout
        self.driver = None
        self._ostatnie_zapytanie = None

    def __enter__(self):
        self.driver = zbuduj_przegladarke()
        return self

    def __exit__(self, *wyjatek):
        if self.driver is not None:
            self.driver.quit()

    def _odczekaj_przerwe(self):
        if self._ostatnie_zapytanie is None:
            return
        wymagana = self.min_przerwa + random.uniform(0, self.losowe_opoznienie)
        pozostalo = wymagana - (time.monotonic() - self._ostatnie_zapytanie)
        if pozostalo > 0:
            time.sleep(pozostalo)

    def otworz_i_potwierdz(self, url, komunikat="Naciśnij Enter, gdy widoczne są statystyki drużyny..."):
        """Otwiera pierwszą stronę i czeka na ręczne rozwiązanie zabezpieczenia Cloudflare."""
        self.driver.get(url)
        self._ostatnie_zapytanie = time.monotonic()
        print("Info: w oknie Chrome rozwiąż zabezpieczenie Cloudflare, jeśli się pojawi.")
        input(komunikat)

    def pobierz_html(self, url, frazy):
        """Zwraca kod strony po pojawieniu się wszystkich fraz; zgłasza TimeoutException po przekroczeniu limitu."""
        if self.driver.current_url.split("#")[0] != url.split("#")[0]:
            self._odczekaj_przerwe()
            self.driver.get(url)
            self._ostatnie_zapytanie = time.monotonic()
        WebDriverWait(self.driver, self.timeout, poll_frequency=1).until(
            lambda d: all(fraza in d.page_source for fraza in frazy)
        )
        return self.driver.page_source
