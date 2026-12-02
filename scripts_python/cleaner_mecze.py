import pandas as pd

sciezka_surowa = "../data_raw/widzew_surowe_dane.csv"
sciezka_czysta = "../data_clean/widzew_czyste.csv"

print("Info: wczytywanie danych z data_raw...")

df = pd.read_csv(sciezka_surowa, header=[0, 1])

# Spłaszczenie dwupoziomowych nagłówków (MultiIndex)
nowe_kolumny = []
for poziom1, poziom2 in df.columns:
    if "Unnamed" in poziom1:
        nowe_kolumny.append(poziom2)
    else:
        nowa_nazwa = f"{poziom1}_{poziom2}".replace(" ", "_")
        nowe_kolumny.append(nowa_nazwa)

df.columns = nowe_kolumny

# Usunięcie powtórzonych wierszy nagłówkowych (FBref powtarza je co 20 wierszy)
df = df[df['Player'] != 'Player']

# Brak statystyki (zawodnik nie grał) zastąpiony zerem
df = df.fillna(0)

print("\nPodgląd 5 pierwszych wierszy po wyczyszczeniu:")
print(df.head())
print(f"\nPozostało {len(df)} wierszy gotowych do dalszej analizy.")

# Zapis wyczyszczonych danych do data_clean
df.to_csv(sciezka_czysta, index=False, encoding='utf-8')
print(f"\nZapisano: {sciezka_czysta}")