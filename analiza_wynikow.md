# Analiza wyników Widzewa Łódź (18. kolejka, ostatni mecz 2026-12-12)

Bilans (W–R–P): 4–8–6, 20 punktów, bramki 27:26. Źródła: FBref / Sports Reference (statystyki meczowe, bez minut goli) oraz xG i xGA wprowadzone ręcznie z zewnętrznego modelu statystycznego (`data_manual/widzew_xg.csv`). Użytek niekomercyjny, edukacyjny. Wszystkie liczby w tekście są generowane z pliku `data_clean/metryki_podsumowanie.json`.

## Kluczowe obserwacje
1. **Punkty a jakość szans.** Zdobyte 20 pkt wobec 22,25 oczekiwanych z xG i xGA (różnica −2,25). W symulacji Monte Carlo (10 000 przebiegów, stałe ziarno) mediana wynosi 22,00 pkt, a przedział 5–95% obejmuje 14–31 pkt. Prawdopodobieństwo wyniku nie wyższego niż rzeczywisty wynosi 37,37%, więc rzeczywisty wynik mieści się w typowym rozrzucie dla tej jakości szans. Z samego bilansu bramek (model sezonowy) wynika 25,46 pkt.
2. **Remisy i mecze o jedną bramkę.** 8 remisów, 12 z 18 meczów rozstrzygniętych różnicą najwyżej jednej bramki. Punkty w pierwszych 9 meczach: 9, w kolejnych: 11.
3. **Bilans xG.** xG 26,04 (1,45 na mecz), xGA 31,76 (1,76 na mecz), różnica −5,72. Dodatni bilans w 9 meczach, ujemny w 9; najgorszy mecz: Raków (kolejka 15, xG 0,60, xGA 3,61, różnica −3,01). Średnio xG wynosi 1,65 w meczach wygranych, 1,40 w remisach i 1,37 w porażkach.
4. **Skuteczność i wynik obrony względem xG.** Zawodnicy z pola strzelili 24 goli przy xG 26,04 (−2,04); 3 z 27 bramek zespołu to gole samobójcze rywali. Stracone bramki względem xGA: −5,76. Skuteczność interwencji bramkarza: 69,41% wobec 61,97% u rywali, czyste konta: 6 wobec 3.
5. **Dynamika formy.** Do 10. kolejki (10 meczów) bilans xG wynosił +2,32 (+0,23 na mecz), w kolejnych 8 meczach −8,04 (−1,00 na mecz); xGA na mecz wzrosło z 1,43 do 2,18. Średnia krocząca z 5 meczów osiągnęła maksimum +0,55 w 5. kolejce i minimum −1,17 w 15. kolejce; ostatnie okno: xG 1,39, xGA 2,17. Podział po 10. kolejce wybrano po obejrzeniu danych (test Manna-Whitneya dla bilansu xG: p = 0,01, wartość opisowa).
6. **Ustawienie 4-1-4-1.** 11 meczów, 10 pkt (0,91 na mecz), bilans xG −0,85 na mecz (xG 1,23, xGA 2,07). W pozostałych ustawieniach: 7 meczów, 10 pkt (1,43 na mecz), bilans xG +0,52 na mecz (xG 1,79, xGA 1,28). Kontekst: 5 meczów u siebie i 6 na wyjeździe wobec 4 i 3; rywal grał trójką obrońców w 3 z 11 meczów wobec 3 z 7. Test Manna-Whitneya dla bilansu xG: p = 0,01. Kontrola siły rywala (punkty na mecz rywala w lidze, bez meczu z Widzewem): 1,42 w meczach 4-1-4-1 wobec 1,36 w pozostałych (test Manna-Whitneya: p = 1,00). Regresja OLS bilansu xG w meczu (n = 18): współczynnik przy ustawieniu 4-1-4-1 wynosi −1,36 bez kontroli, −1,38 po dodaniu siły rywala (p = 0,01) i −1,35 po dodaniu miejsca meczu (p = 0,01, 95% CI −2,39 do −0,31); różnica utrzymuje się po uwzględnieniu klasy rywala i miejsca meczu, ale przy tak małej próbie jest sygnałem do weryfikacji, a nie dowodem.
7. **Posiadanie piłki.** Przy posiadaniu co najmniej 50%: 11 meczów, bilans W–R–P 1–6–4 (bezbramkowe remisy: 2). Poniżej 50%: 7 meczów, bilans 3–2–2. Korelacja posiadania z xG: r = 0,13 (p = 0,61), ρ = 0,19 (p = 0,46); z xGA: r = 0,11 (p = 0,65), ρ = 0,26 (p = 0,29); z bilansem xG: r = −0,00 (p = 0,99). Mała próba (n=18): p-value orientacyjne, istotne efekty wymagałyby większej liczby meczów.
8. **Zawodnicy na 90 minut** (próg 270 minut, 18 zawodników z pola). Średnia zespołu: 1,47 strzału i 0,40 strzału celnego na 90 minut, celność 27,20%, konwersja 9,60%. Najwięcej strzałów na 90 minut: Sebastian Bergier (3,01 przy 717 minutach). Najwięcej goli: Karol Świderski (6, czyli 25% z 24 goli zawodników z pola). Największa liczba strzałów bez gola: Emil Kornvig (20 strzałów, 3 celnych) oraz Stipe Biuk (18 strzałów, 0 celnych).
9. **Gole samobójcze.** Widzew: 3 (Motor Lublin 2:2, 1. kolejka; Śląsk Wrocław 3:3, 5. kolejka; Piast Gliwice 1:2, 10. kolejka). Rywale: 3 (Legia Warszawa 1:1, 8. kolejka; Wieczysta 2:2, 9. kolejka; Cracovia 1:3, 17. kolejka). Po odjęciu goli samobójczych z wyników zespół miałby 23 pkt.
10. **Dyscyplina.** Żółte kartki: 44 (rywale 32), czerwone: 2 (rywale 0). Strzały: 259 wobec 294, konwersja 9,27% wobec 7,82%.

![Punkty po kolejkach](wykresy/01_punkty_po_kolejkach.png)

![Bilans xG](wykresy/08_bilans_xg.png)

![Średnia krocząca xG i xGA](wykresy/09_srednia_kroczaca_xg_xga.png)

## Widzew na tle Ekstraklasy (benchmark ligowy)
1. **Pozycja w tabeli.** 14. miejsce na 18 klubów: 20 pkt w 18 meczach (1,11 na mecz). Lider ma 39 pkt, a 16. miejsce (pierwsze spadkowe) 15 pkt, czyli przewaga nad strefą spadkową to 5 pkt.
2. **Strzały.** Widzew oddaje 14,39 strzału na mecz (12. wynik w lidze, średnia ligi 15,00) i dopuszcza 16,33 (12. wynik w lidze, średnia 15,00). Celność strzałów: 26,30% wobec średniej ligi 31,52% (percentyl 0).
3. **Gole.** Zdobyte 1,33 na mecz (średnia ligi 1,43, 10. wynik), stracone 1,44 (średnia 1,47, 9. wynik). Skuteczność interwencji bramkarza: 69,40% wobec średniej ligi 68,38%.
4. **Profil percentylowy.** Najwyższy percentyl: Skuteczność interwencji bramkarza (%) (59), najniższy: Celność strzałów (%) (0). Kartki na mecz: 2,56 wobec średniej ligi 1,99 (percentyl 0, skala odwrócona). Posiadanie: 49,50% (średnia ligi 50,08%). Średni wiek zespołu: 26,90 (średnia ligi 27,26).

![Strzały oddane i dopuszczone, 18 klubów](wykresy/11_liga_strzaly.png)

![Gole zdobyte i stracone, 18 klubów](wykresy/12_liga_gole.png)

![Profil percentylowy Widzewa](wykresy/13_liga_profil_percentylowy.png)

## Prototyp narzędzia skautingowego (Proof of Concept)
Filtr wstępny na danych publicznych FBref: pula to zawodnicy z pozycją FW (71 zawodników) z co najmniej 450 minutami. Kandydaci pochodzą z klubów innych niż Widzew (68 zawodników, w tym 34 w wieku do 25 lat). Wynik (skala percentylowa) to średnia ważona percentyli wskaźników na 90 minut w puli: gole bez karnych (waga 30%), strzały i strzały celne (po 20%), asysty (15%), celność i konwersja bez karnych (po 7,50%). Zawodnik, który zmienił klub w sezonie, jest liczony łącznie.

Najwyższy wynik na shortliście: Mikael Ishak (Lech Poznań, wiek 33, wynik 94), Mohamed Lamine Diaby (Raków, wiek 25, wynik 94) i Luis Enrique Palma (Lech Poznań, wiek 26, wynik 80). Wśród zawodników do 25 lat prowadzi Mohamed Lamine Diaby (Raków, wynik 94). Najwyższy wynik w tej samej skali wśród ofensywnych zawodników Widzewa ma Sebastian Bergier (57). Wynik opiera się na percentylach wskaźników na 90 minut w puli ligowej; nie uwzględnia klasy zespołu, roli taktycznej, jakości szans (brak xG) ani wideo. To filtr wstępny, nie ranking jakości.

![Prototyp skautingu: shortlista vs Widzew](wykresy/14_skauting_shortlista.png)

## Kluczowe hipotezy do weryfikacji na wideo i danych eventowych
1. **Ustawienie a siła rywala.** Czy gorszy bilans xG w ustawieniu 4-1-4-1 (−0,85 na mecz wobec +0,52) wynika z samego ustawienia, czy z siły rywali i miejsca meczu? Kontrola siły rywala i miejsca meczu nie wyjaśnia różnicy, więc pozostają przyczyny taktyczne i personalne. Na wideo: odległości między liniami, rola defensywnego pomocnika w fazie bez piłki, zabezpieczenie strefy przed obrońcami.
2. **Posiadanie a xGA.** Czy dłuższe posiadanie wiąże się z większym zagrożeniem pod własną bramką (r = 0,11, ρ = 0,26, orientacyjnie przy n = 18)? To hipoteza, a nie stwierdzona zależność. Do sprawdzenia: straty piłki w strefie środkowej, fazy przejściowe po stracie (czas do strzału rywala), stałe fragmenty. Dane eventowe: lokalizacja strat, sekwencje po odbiorze rywala.
3. **Przełom po 10. kolejce.** Co zmieniło się między pierwszymi 10 meczami a kolejnymi 8 (skład, minuty kluczowych zawodników, ustawienie, kontuzje, kalendarz)? Czy wzrost xGA na mecz (z 1,43 do 2,18) wiąże się ze zmianą wysokości pressingu lub z personalnymi zmianami w obronie?
4. **Skuteczność wykończenia.** Czy różnica goli zawodników względem xG (−2,04) wynika z jakości wykończenia konkretnych zawodników (m.in. Emil Kornvig, Stipe Biuk), czy z szumu próby? Potrzebne: xG na poziomie pojedynczych strzałów, post-shot xG, rodzaj i strefa strzałów.
5. **Trwałość wyniku obrony.** Różnica między straconymi bramkami a xGA wynosi −5,76, a skuteczność interwencji bramkarza 69,41%. Czy jest to cecha utrzymywalna (jakość interwencji, jakość strzałów rywali), czy odchylenie, które wróci do średniej? Narzędzie: post-shot xG i analiza trudności obronionych strzałów.
6. **Profil zawodników po normalizacji na 90 minut.** Jak wyglądają profile skuteczności i aktywności zawodników o największej liczbie strzałów na 90 minut (Sebastian Bergier: 3,01) względem średniej zespołu (1,47)? Czy wyższa liczba strzałów wynika z roli w systemie (strefa, stałe fragmenty), czy z jakości pozycji?
7. **Gole samobójcze i stałe fragmenty.** Czy gole samobójcze zespołu (liczba: 3) mają wspólny mechanizm (dośrodkowania, stałe fragmenty, zachowanie obrońców), który da się zidentyfikować na wideo?
8. **Dyscyplina.** Gdzie na boisku i w którym momencie meczu zespół otrzymuje kartki (44 żółtych wobec 32 u rywali)? Dane eventowe: minuta, strefa, kontekst (faul taktyczny po stracie, pojedynek).
9. **Źródła goli i profil ofensywny.** Czy niski percentyl celności strzałów drużyny (0) wynika z jakości pozycji strzeleckich, wyboru momentu strzału, czy z obsady pozycji napastnika? Shortlista skautingowa wskazuje profile do obejrzenia na wideo i w danych eventowych, a nie do transferu.

## Ograniczenia
Próba obejmuje 18 meczów, więc wszystkie wnioski są sygnałami do weryfikacji, a nie dowodami; p-value mają charakter opisowy. xG i xGA pochodzą z jednego zewnętrznego modelu i mogą różnić się od innych dostawców. Oczekiwane punkty i symulacja Monte Carlo zakładają niezależne rozkłady Poissona z xG i xGA jako średnimi liczby goli. Siła rywala mierzona jest punktami na mecz z jednego sezonu (kilkanaście kolejek), więc jest przybliżeniem klasy przeciwnika. Brakuje minut goli i danych eventowych.
