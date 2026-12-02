from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
import pandas as pd
import io

url = "https://fbref.com/en/squads/2232debd/Widzew-Lodz-Stats#all_matchlogs"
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
    print("Info: po załadowaniu strony sezonu 2026/27 wróć do konsoli.")
    input("Naciśnij Enter, aby pobrać terminarz...")
    print("=" * 50 + "\n")

    html = driver.page_source

    if "<table" not in html.lower():
        print("Błąd: brak tabel na stronie.")
    else:
        print("Info: wyszukiwanie tabeli terminarza...")

        # Pobranie tabeli terminarza na podstawie kolumny Attendance
        tabele = pd.read_html(io.StringIO(html), match="Attendance")

        if len(tabele) > 0:
            df = tabele[0]
            print("\nPodgląd 5 pierwszych wierszy pobranego terminarza:")
            print(df.head())

            sciezka_zapisu = "../data_clean/widzew_terminarz_czysty.csv"
            df.to_csv(sciezka_zapisu, index=False, encoding='utf-8')
            print(f"\nZapisano terminarz (sezon 2026/27): {sciezka_zapisu}")
        else:
            print("Błąd: nie znaleziono tabeli 'Scores & Fixtures' z frekwencją.")

except Exception as e:
    print(f"\nBłąd: {e}")
finally:
    driver.quit()