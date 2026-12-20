# Rymownik — wyszukiwarka słów po samogłoskach (projekt)

Data: 2026-12-20. Autor: Kuba + Claude. Status: szkic do akceptacji.

## 1. Po co i dla kogo

Kumpel Kuby jest raperem. Ma już wymyślone flow i musi je wypełnić słowami o **konkretnej sekwencji samogłosek w sylabach**, np. A-O-U-O-E („alokujące”, „I know you woman”). Może to być jedno słowo albo kilka, liczy się tylko kolejność samogłosek. Jakość i sens ocenia sam. Problem polega na tym, że wymyśla **za mało i za wolno**. ChatGPT daje mało propozycji, słabych i często błędnych, bo model językowy nie widzi sylab ani liter.

Kumpel nie programuje. Ma laptopa z Windowsem i telefon.

Sukces wygląda tak: wpisuje wzorzec i w sekundę dostaje setki trafnych propozycji (pojedyncze słowa, połączenia 2–3 słów, nazwy własne polskie i zagraniczne, slang młodzieżowy), posortowane od najbardziej naturalnych.

## 2. Cele, nie-cele, anty-cele

**Cele**
- Wejście: sekwencja samogłosek („a o u o e”, „aouoe”) albo przykładowe słowo lub fraza, z której program wyciąga samogłoski i pokazuje je do poprawienia.
- Wyniki w zakładkach: 1 słowo / 2 słowa / 3 słowa / prawdziwe frazy / nazwy polskie / nazwy zagraniczne. Slang wchodzi do zwykłych zakładek i jest oznaczony.
- Jak najwięcej trafień, z rankingiem, który na górę wypycha słowa i frazy naturalne i popularne.
- Działa na laptopie i na telefonie, za darmo, bez instalacji.

**Nie-cele**
- Ocenianie gotowych tekstów, jak program kanału CHEDDAR czy barzly.com.
- Generowanie wersów przez AI.
- Konta użytkowników, serwer, baza danych online.

**Anty-cele** (porażka, nawet jeśli „działa”)
- Mało wyników albo zalew śmieci na górze listy (rzadkie formy typu „kiśnieliby” ponad „widzieliśmy”).
- Pokazywanie błędnych dopasowań jako pewnych (np. „Nike” czytane „nike”).
- Konieczność instalowania czegokolwiek, ostrzeżenia Windowsa, płatności.

## 3. Ograniczenia

- Hosting: **GitHub Pages z publicznego repozytorium** `popunusog/rymownik` (konto Kuby, darmowy plan), adres https://popunusog.github.io/rymownik/. Limity: plik ≤ 100 MB, strona ≤ 1 GB, miękki limit transferu ok. 100 GB/miesiąc. Strona jest publiczna pod nieoczywistym adresem i nie ma na niej nic tajnego. Konto GitHub musi mieć włączone logowanie dwuetapowe.
- Strona jest w pełni statyczna (HTML + JS + pliki danych). Całe ciężkie przetwarzanie robi jednorazowo skrypt w Pythonie na komputerze Kuby. Wynik trafia do repozytorium.
- Wydajność: zapytanie < 1 s na średnim telefonie. Pierwsze wejście nie powinno ściągać więcej niż ok. 3–5 MB, a resztę danych dociągamy po kawałku, tylko te potrzebne do danego wzorca.
- Licencje: tylko dane z licencją pozwalającą na publikację, plus strona „O programie” z podziękowaniami (BSD, CC BY, CC BY-SA). **Nie publikujemy tekstów piosenek** (prawa autorskie).
- Interfejs po polsku, duża czcionka, ciemny motyw, wygodny na telefonie.

## 4. Rozważone podejścia

| Podejście | Za | Przeciw | Decyzja |
|---|---|---|---|
| **A. Strona statyczna na GitHub Pages** | Link zamiast instalacji, działa na telefonie, darmowa, poprawki od razu u kumpla | Publiczna, wymaga internetu | **Wybrane przez Kubę** |
| B. Folder offline z `index.html` | Bez internetu, bez ostrzeżeń Windowsa | Nie działa na telefonie, każdą poprawkę trzeba wysyłać ręcznie | Odrzucone |
| C. Plik exe (PyInstaller/Nuitka) | Jeden plik | Ostrzeżenie SmartScreen; Smart App Control w Windows 11 blokuje bez przycisku „Uruchom mimo to”; fałszywe alarmy antywirusów; podpis cyfrowy dla osoby prywatnej w PL to ok. 200–400 €/rok | Odrzucone |
| D. Model AI / własny model językowy | – | Modele nie widzą sylab ani liter, więc dają mało i błędnie. To problem wyszukiwania, nie generowania | Odrzucone |

Test z 2026-12-20 potwierdził, że podejście słownikowe działa: 3,27 mln form SJP zindeksowane w 4 s, wyszukiwanie natychmiastowe. Wyniki są w `poc/out2.txt` w folderze tymczasowym.

## 5. Jak to działa

### 5.1 Zamiana słowa na samogłoski (serce programu)

Własny konwerter oparty na regułach, bez zależności, ten sam w Pythonie (budowanie danych) i w JS (pole „wpisz słowo”). Wyniki obu wersji muszą być identyczne, co sprawdza wspólny plik testowy.

1. Małe litery, normalizacja Unicode.
2. Najpierw sprawdzamy plik wyjątków `wyjatki.txt` (format: `słowo = i o o a | o o a`). Jedno słowo może mieć kilka wariantów i wtedy trafia pod każdy pasujący wzorzec.
3. Liczby zamieniamy na słowa. Skróty pisane wielkimi literami czytamy po literach (BMW → be-em-wu → e e u).
4. „i” między spółgłoską a samogłoską tylko zmiękcza i nie tworzy sylaby (nie → e, pianie → a e, historii → i o i). Wariant dodatkowy, oznaczony jako mniej pewny: gdy przed takim „i” stoi r, l, d lub t (Maria, dieta, radio), „i” liczymy jako sylabę.
5. „au”/„eu” czytamy jako jedną sylabę (auto → a o, Europa → e o a). Wyjątki: granica przedrostka na-/za-/prze-/nie- + u (nauka → a u a, zaufać), końcówki -eum/-eusz (muzeum, Mateusz). „eu” w środku słowa daje oba warianty.
6. ó → u, ą → o, ę → e. Tryb „nosówki osobno” zostawiamy na później.
7. Zostają kolejne samogłoski: a e i o u y.

Startowa lista wyjątków: bio-, neu-/pseu-/reu-, kli-ent, a-te-izm, Lu-i-za i słowa wychwycone w teście (biologia, triumf, radio, geografia).

### 5.2 Tryby wyszukiwania

- **Dokładny:** wzorzec = samogłoski całej propozycji.
- **Luźny:** klasy równoważności włączane przełącznikami: {i, y}, opcjonalnie {o, u}. Wzorzec rozwijamy do wszystkich wariantów.
- **Końcówka:** ostatnie N samogłosek słowa pasuje do wzorca (słowo może być dłuższe).
- **Joker:** `?` oznacza dowolną jedną samogłoskę.

### 5.3 Źródła danych (przetwarzane jednorazowo skryptem)

| Co | Źródło | Licencja |
|---|---|---|
| Polskie słowa, wszystkie odmiany, części mowy, nazwy własne z kategoriami (nazwisko, imię, nazwa geograficzna, organizacja) | **SGJP** (dane Morfeusza 2), download.sgjp.pl, ok. 5 mln form | BSD-2 |
| Nowsze i potoczne słowa | **SJP.pl odm.txt**, ok. 4,6 mln form (razem z SGJP ok. 6,3 mln unikalnych) | CC BY 4.0 |
| Popularność słów (ranking) | **wordfreq** (pl) + FrequencyWords (napisy) | CC BY-SA 4.0 |
| Prawdziwe frazy 2–4-wyrazowe | **n-gramy NKJP** (przycięte do częstych) + n-gramy z napisów OpenSubtitles | CC BY |
| Slang młodzieżowy | słowa z SJP.pl; listy Młodzieżowego Słowa Roku; **miejski.pl tylko jeśli regulamin pozwala** (do sprawdzenia) | różne |
| Zagraniczne nazwy (ludzie, raperzy, marki, miasta, kluby, filmy) | **Wikidata**, filtr sławy po liczbie wersji językowych Wikipedii | CC0 |
| Wymowa angielska | **CMUdict** + ręczne zapisy fonetyczne dla top ok. 2 tys. nazw | BSD |
| Polskie imiona i nazwiska (popularność) | rejestr PESEL, dane.gov.pl | otwarte dane |

Wymowę angielską mapujemy na samogłoski słyszane przez Polaka: AY→a, OW→o, UW→u, UH→u lub o, IY→i, IH→i lub y, EH→e, AE→e lub a, AH (akcent)→a, AH (nieakcentowane)→e lub a, ER→e, EY→e, AW→a, AO→o, OY→o. Niejednoznaczne dźwięki dają kilka wariantów. Przykład kontrolny: „I know you woman” musi wyjść jako a-o-u-o-e. Mapowanie trzymamy w edytowalnym pliku. Nazwy zagraniczne są w interfejsie oznaczone „sprawdź na ucho”. Nazwy włoskie i hiszpańskie czytamy zwykłymi polskimi regułami.

### 5.4 Łączenie słów (2 i 3 słowa)

- Wzorzec dzielimy na kawałki (dla 5 samogłosek to 4 podziały na 2 części i 6 na 3 części).
- Kawałki 2+-samogłoskowe wypełniamy z puli częstych słów (ok. 50–80 tys. najpopularniejszych form). Kawałki 1-samogłoskowe wypełniamy z wybranej listy ok. 150 krótkich słów (a, i, o, u, na, to, że, się, mi, ty, ja, już…), żeby nie robić śmieci.
- Kombinacje liczymy w przeglądarce. Limit na słowo: to samo słowo najwyżej 2–3 razy na liście (test pokazał, że inaczej „samochód …” zajmuje cały top).
- Prawdziwe frazy z n-gramów mają osobną zakładkę i premię w rankingu.

### 5.5 Ranking

Wynik = popularność słów − kara za liczbę słów + premia za prawdziwą frazę + różnorodność. Słowa spoza list popularności idą na koniec, ale **nie znikają**: kumpel chce mieć wszystko. Wagi dobiera budujący i stroi na wzorcach testowych (rozdział 7).

### 5.6 Ekran

```
+-- RYMOWNIK ---------------------------------------------------+
| Wpisz słowo/frazę LUB samogłoski: [ I know you woman_______ ]  |
| Wykryte: [A] [O] [U] [O] [E]   (klik = zmień)                  |
| [ ] Luźno (i≈y)  [ ] Tylko końcówka  [ ] o≈u                   |
+---------------------------------------------------------------+
| [1 słowo 412] [2 słowa 3870] [3 słowa] [Frazy] [Nazwy PL]      |
| [Nazwy zagr.] [★ Notatnik 12]                                  |
| Kończy się na [___] Zaczyna na [___] Szukaj w wynikach [____]  |
+---------------------------------------------------------------+
| ☆ odpowiedzi            ☆ Dostojewski                          |
| ☆ spokojnie mi          ☆ Rossoneri (zagr., sprawdź na ucho)   |
+---------------------------------------------------------------+
| Historia: AOUOE · OOEI · IOO · IEIY        [Eksport .txt]      |
+---------------------------------------------------------------+
```

- Kliknięcie w wynik kopiuje go do schowka. Gwiazdka zapisuje do notatnika przypisanego do wzorca.
- Notatnik, historia i „Moje słowa” (pole do dopisywania własnych słów, które od razu wchodzą do wyników) są trzymane w przeglądarce. Do tego eksport i import pliku .txt, żeby nic nie przepadło.
- Wyniki doczytują się przy przewijaniu (setki i tysiące pozycji).

### 5.6a Oceny kumpla (dostrajanie rankingu)

- Przy każdym wyniku są przyciski 👍 / 👎. Ocenianie jest dobrowolne: kumpel ocenia, kiedy chce, w trakcie normalnego używania.
- Oceny zapisują się w przeglądarce. Przycisk „Eksportuj oceny” pobiera plik `oceny.json` z polami: wzorzec, propozycja, ocena, zakładka, data.
- Kuba wrzuca ten plik do repozytorium (`dane/oceny/`). Skrypt budujący bierze go pod uwagę: 👎 spycha słowo lub kombinację w dół (albo ukrywa po powtórnym 👎), 👍 podbija. Wnioski z ocen (np. „za dużo form -liby”) przenosimy ręcznie na wagi rankingu.
- Odrzucone przez kumpla wyniki od razu znikają mu z widoku (lokalnie), jeszcze przed przebudową.

### 5.6b Angielskie wstawki

Kumpel czasem wrzuca do tekstu angielskie zwroty, więc liczy się **wymowa**, nie pisownia.
- Zakładka „Angielskie”: częste angielskie słowa (ok. 20–30 tys. z wordfreq en) i krótkie częste frazy. Samogłoski liczymy z CMUdict według mapowania z 5.3. Kombinacje 2-słowowe łączymy jak w 5.4, ale z mniejszej puli.
- Przełącznik „EN” przy polu wejścia: wpisany tekst czytamy angielską wymową (CMUdict; słowa spoza słownika czytamy prostymi regułami i oznaczamy jako niepewne).
- Wszystko angielskie jest oznaczone „sprawdź na ucho”, a niejednoznaczne dźwięki dają kilka wariantów.

### 5.7 Aktualizacje

Kuba poprawia `wyjatki.txt`, listy slangu lub nazw w repozytorium, uruchamia skrypt budujący i robi push. Kumpel ma zmiany od razu. Kumpel zgłasza błędy Kubie, np. „to słowo źle policzone”.

## 6. Etapy

1. **MVP:** konwerter z testami, polskie słowa (SGJP + SJP), ranking popularności, 1/2/3 słowa, nazwy polskie z SGJP, tryby dokładny/luźny/końcówka, kopiowanie, notatnik, publikacja na GitHub Pages. Pokazujemy kumplowi.
   Do MVP należą też przyciski 👍/👎 z eksportem `oceny.json`, żeby kumpel mógł oceniać od pierwszego dnia.
2. **v2:** nazwy zagraniczne z Wikidaty + wymowa CMU, zakładka „Angielskie” + przełącznik „EN”, slang, zakładka prawdziwych fraz (n-gramy), „Moje słowa”, uwzględnianie `oceny.json` w skrypcie budującym.
3. **Później (jeśli będzie potrzeba):** premia za podobne spółgłoski względem słowa wzorcowego (lepszy rym), zgodność akcentu, filtry części mowy, tryb osobnych nosówek.

## 7. Jak sprawdzamy, że działa

- Plik testowy konwertera: co najmniej 100 słów z oczekiwanymi samogłoskami, w tym wszystkie trudne przypadki z 5.1. Python i JS muszą dawać identyczny wynik.
- Wzorce akceptacyjne od kumpla: **A-O-U-O-E, O-O-E-I, I-O-O, I-E-I-Y**. W pierwszej 30 każdej zakładki ma być wyraźnie więcej naturalnych propozycji niż śmieci (ocenia kumpel).
- Szybkość: zapytanie < 1 s na telefonie, pierwsze wejście ≤ 5 MB.

## 8. Zostawione budującemu

- Wybór frameworka JS (lub jego brak), format i podział plików danych (np. kawałki po pierwszych samogłoskach wzorca + osobny indeks końcówek), kompresja.
- Progi przycinania n-gramów i puli częstych słów, dokładne wagi rankingu, próg sławy dla Wikidaty.
- Struktura skryptów budujących i repozytorium.

## 8a. Decyzje Claude'a (do sprawdzenia przez Kubę)

- **Wejście tekstem = polskie reguły w MVP.** Pole „wpisz słowo” czyta tekst po polsku; przy angielskiej frazie kumpel poprawia samogłoski kliknięciem albo wpisuje je od razu. Przełącznik „EN” dochodzi w v2 (5.6b).
- **Ranking przed pierwszym pokazem** stroi Claude na wzorcach testowych. Właściwe strojenie robi się później, na ocenach kumpla z `oceny.json` (decyzja Kuby: kumpel ocenia w trakcie używania).
- **Długość wzorca:** pojedyncze słowa i frazy obsługujemy dla dowolnej długości. Kombinacje 2–3 słów dla wzorców do 8 samogłosek. Dłuższe tylko z limitem wyników, przy zachowaniu < 1 s na telefonie.
- **Test wstępny** (skrypty i wyniki) jest skopiowany do `rymownik/poc/` (`vowels.py`, `query.py`, `out.txt`, `out2.txt`). Same dane słownikowe nie są tam kopiowane; plan ściąga je od nowa.

## 9. Otwarte sprawy

- Czy regulamin miejski.pl pozwala na wykorzystanie haseł (jeśli nie, slang tylko z SJP i list Słowa Roku).
- ~~Nazwa repozytorium i adres strony~~ → repozytorium https://github.com/popunusog/rymownik (istnieje, puste), strona będzie pod https://popunusog.github.io/rymownik/
