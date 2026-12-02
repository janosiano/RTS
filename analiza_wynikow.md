# Analiza wyników Widzewa Łódź (16 kolejek, stan na 2026-12-02)

Bilans: 3 W, 8 D, 5 L, 17 punktów, bramki 23:22. Dane: FBref (statystyki meczowe, bez minut goli) oraz xG i xGA wpisane ręcznie z zewnętrznego serwisu (`data_manual/widzew_xg.csv`).

## Co jest nie tak
1. **Remisy i mecze o jedną bramkę.** 8 remisów, 12 z 16 meczów rozstrzygniętych różnicą najwyżej 1 gola. Z bilansu bramek (model Poissona) wynika ok. 23 punkty zamiast 17, a z xG ok. 21 (patrz niżej). Po 8 punktów w pierwszych i 9 w ostatnich 8 meczach, więc w samych punktach nie ma wyraźnego trendu.
2. **Gole samobójcze.** Widzew: 3 (Motor 2:2, Śląsk 3:3, Piast 1:2). Rywale: 2 (Legia 1:1, Wieczysta 2:2). Bez nich ok. 20 punktów.
3. **Ustawienie 4-1-4-1.** 9 meczów, 7 punktów (0,78/mecz), bilans 12:15. Inne ustawienia: 7 meczów, 10 punktów (1,43/mecz), bilans 11:7. Mała próba.
4. **Posiadanie piłki nie przekłada się na wyniki.** Przy posiadaniu >= 50% 10 meczów: 1 W, 6 D, 3 L, w tym dwa remisy 0:0. Jedyna wygrana z Zagłębiem Lubin (2:0, 51%). Przy posiadaniu poniżej 50% 6 meczów: 2 W, 2 D, 2 L.
5. **Atak oparty na Świderskim** (5 z 21 goli zawodników). Kornvig: 20 strzałów, 3 celne, 0 goli. Biuk: 14 strzałów, 0 celnych.
6. **Dyscyplina.** 40 żółtych (rywale 28), 2 czerwone (Śląsk, Raków).
7. **Obrona oddaje dużo dobrych szans** (xGA 27,2 przy 22 straconych golach, szczegóły niżej).

Bramkarz i wynik obrony są lepsze niż jakość oddawanych szans (Save% 70,7% vs 64,1% u rywali, 6 czystych kont wobec 3 u rywali). Widzew oddaje mniej strzałów niż rywale (233 vs 260) i skuteczniej (9,0% vs 7,3% goli ze strzału).

## Perspektywa xG
![Bramki a xG](wykresy/07_bramki_a_xg.png)

![Bilans xG](wykresy/08_bilans_xg.png)

1. **Bilans xG jest ujemny.** xG 23,8 (1,48 na mecz), xGA 27,2 (1,70 na mecz), różnica -3,4. Wynik meczu po meczu: 9 meczów z dodatnim bilansem, 7 z ujemnym, ale ujemne są znacznie większe (Raków -3,0, Wisła Kraków -2,1, Katowice -0,9 przy 2:3).
2. **Oczekiwane punkty z xG: ok. 21 wobec 17 zdobytych.** Obliczone mecz po meczu modelem Poissona. Tabela jest więc poniżej poziomu wynikającego z szans, ale ten poziom (ok. 21) jest wyraźnie niższy niż ten z samego bilansu bramek (ok. 23).
3. **Skuteczność ataku jest zbliżona do jakości szans.** 23 gole przy 23,8 xG, ale 2 z tych goli to samobójcze rywali, więc gole zawodników to 21 (ok. 2,8 poniżej xG). Radomiak (1,64 xG) i Wisła Płock (1,59 xG) to remisy 0:0, a Korona (2,21 xG) i Piast (2,09 xG) to porażki 1:2.
4. **Obrona ma wynik lepszy niż szanse.** Stracone 22 gole przy xGA 27,2, czyli o 5,2 mniej. Wisła Kraków skończyła się 0:0 przy 0,48 xG i 2,55 xGA, Górnik 1:1 przy 0,68 xG i 1,88 xGA. Taka różnica zwykle nie utrzymuje się długo, więc to ryzyko dla kolejnych kolejek.
5. **Bilans xG według wyniku.** Wygrane: +0,57 (średnio 2,33 gola przy 1,82 xG), remisy: -0,24, porażki: -0,65.
6. **4-1-4-1 jest słabsze w ataku i obronie.** xG 1,24 i xGA 2,03 na mecz (bilans -0,78) wobec 1,79 i 1,28 przy pozostałych ustawieniach (bilans +0,52). Oczekiwane punkty z xG: 8,9 wobec 7 zdobytych w 4-1-4-1 (9 meczów) oraz 11,9 wobec 10 w pozostałych (7 meczów). Próba jest mała.
7. **Wyraźne pogorszenie od 11. kolejki.** Do 10. kolejki bilans xG wynosił +2,3, a w sześciu ostatnich meczach -5,7. W pierwszych 8 meczach było 13,4 xG i 11,1 xGA, w ostatnich 8: 10,4 xG i 16,1 xGA (ok. 2,0 xGA na mecz). Ostatnie 5 meczów: 6,7 xG i 10,3 xGA.
8. **Posiadanie piłki nie poprawia bilansu xG.** Korelacja posiadania z xG wynosi 0,12, z bilansem xG -0,13, a z xGA +0,33. Im więcej posiadania, tym więcej szans rywala (słaby związek przy 16 meczach).
9. **Dom i wyjazd.** U siebie 13,7 xG i 14,6 xGA, 13 goli i 10 straconych (9 meczów). Na wyjeździe 10,0 xG i 12,6 xGA, 10 goli i 12 straconych (7 meczów).

## Ostatnie mecze
Od 14. kolejki: Pogoń 3:0 (W), Raków 1:3 (L), Zagłębie 2:0 (W). Wszystkie trzy wygrane w sezonie (Jagiellonia 2:0, Pogoń 3:0, Zagłębie 2:0) zakończyły się czystym kontem. W meczu z Rakowem było 0,60 xG i 3,61 xGA, czyli najgorszy bilans xG w sezonie (-3,0), i druga czerwona kartka. To pierwsza porażka od meczu z Katowicami.

## Co poprawić
1. Przetestować 4-3-3 / 4-4-2 zamiast 4-1-4-1, bo to ustawienie ma najgorszy bilans xG i oddaje najwięcej szans.
2. Ograniczyć jakość szans rywali. Od 11. kolejki xGA wynosi ok. 2,0 na mecz, a wynik obrony jest zawyżony (22 stracone gole wobec 27,2 xGA).
3. Poprawić jakość szans w ataku, a nie samo posiadanie piłki (xG prawie nie zależy od posiadania).
4. Ograniczyć gole samobójcze (dośrodkowania, stałe fragmenty).
5. Rozłożyć ciężar goli: większa rola Álvareza (3 gole, 10 celnych strzałów na 25) i Shehu (2 gole w 12 meczach). Gazibegović ma 3 asysty w 8 meczach.
6. Ograniczyć kartki.

## Ograniczenia
16 meczów to mała próba. Brak minut goli. xG i xGA pochodzą z jednego zewnętrznego serwisu i są jego własnym modelem, więc wartości mogą się różnić od innych dostawców. Oczekiwane punkty z xG to uproszczenie (rozkład Poissona z xG jako średnimi, niezależnie dla obu drużyn). Wnioski to sygnały, nie dowody.
