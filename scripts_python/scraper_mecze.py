from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
import pandas as pd
import io

url = "https://fbref.com/en/squads/2232debd/Widzew-Lodz-Stats"
print(f"Info: otwieranie przeglądarki: {url}")

# Ograniczenie wykrywania automatyzacji przez przeglądarkę
chrome_options = Options()
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option('useAutomationExtension', False)

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=chrome_options)

try:
    driver.get(url)

    # Pauza na ręczne rozwiązanie zabezpieczenia Cloudflare
    print("\n" + "=" * 50)
    print("Info: w oknie Chrome rozwiąż zabezpieczenie Cloudflare, jeśli się pojawi.")
    print("Info: po załadowaniu statystyk Widzewa wróć do konsoli.")
    input("Naciśnij Enter, aby kontynuować...")
    print("=" * 50 + "\n")

    html = driver.page_source

    if "<table" not in html.lower():
        print("Błąd: na stronie nie znaleziono tabel.")
    else:
        print("Info: przetwarzanie strony...")

        # Pobranie tabeli statystyk zawodników na podstawie nagłówka Per 90 Minutes
        tabele = pd.read_html(io.StringIO(html), match="Per 90 Minutes")

        print(f"Info: liczba znalezionych tabel: {len(tabele)}")

        df = tabele[0]
        print("\nPodgląd 5 pierwszych wierszy pobranej tabeli:")
        print(df.head())

        sciezka_zapisu = "../data_raw/widzew_surowe_dane.csv"
        df.to_csv(sciezka_zapisu, index=False, encoding='utf-8')
        print(f"\nZapisano: {sciezka_zapisu}")

except Exception as e:
    print(f"\nBłąd: {e}")
finally:
    driver.quit()