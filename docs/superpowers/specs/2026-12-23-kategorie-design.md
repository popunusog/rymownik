# Rymownik: filtr „Kategoria” (projekt)

Data: 2026-12-23. Autor: Kuba + Claude. Status: zaakceptowany (2026-12-23).
Kontekst całej strony: `docs/2026-12-20-rymownik-design.md`.

## 1. Po co

Kumpel (raper) szuka słów o danej kolejności samogłosek, ale często potrzebuje ich z konkretnego tematu.
Przykład: rym na „u a” z kategorii **napoje** powinien dać „wódka”, a na „o a” „woda”, „cola”, „soda”.
Teraz musi ręcznie przekopywać setki wyników. Filtr ma od razu zostawić tylko słowa z wybranego tematu.

Kuba nazywa to „rymem asocjacyjnym”. Ustaliliśmy, że chodzi o słowa, które **należą** do kategorii
(wódka jest napojem), a nie o luźne skojarzenia (kac, bar, szklanka).

## 2. Cele, nie-cele, anty-cele

**Cele**
- Nowe pole „Kategoria” pod polem wyszukiwania. Wpisuje się w nim dowolne słowo w dowolnej formie
  („napoje”, „napój”, „auta”, „ciuchy”, „broń”, „kasa”).
- Przy wpisywaniu pojawiają się podpowiedzi znaczeń, bo jedno słowo może mieć ich kilka („kasa” to pieniądze, ale też
  kasa w sklepie albo na dworcu). Kumpel wybiera jedno z nich.
- Do kategorii należą też jej podkategorie: napoje → alkohol → wódka, piwo, whisky.
- Odmiany się liczą: „wódce”, „wódką” i „wódek” należą do kategorii, bo ich formą podstawową jest „wódka”.
- Wybrana kategoria zawęża wszystkie zakładki z wynikami. Liczniki na zakładkach pokazują liczby po zawężeniu.
- W zakładkach „2 słowa” i „3 słowa” (oraz we frazach) zostają połączenia, w których **przynajmniej jedno** słowo
  należy do kategorii, np. „zimna wódka”.
- Kolejność wyników się nie zmienia (Quebo/Taco dalej na górze, oceny 👍/👎 działają jak dotąd).
- Kategoria jest w adresie strony (obok `?q=`), więc link z wyszukiwaniem i kategorią można wysłać.

**Nie-cele (na teraz)**
- Marki i nazwy zagraniczne („Sprite”, „Hennessy”). Słowosieć ich nie ma.
- Dopisywanie własnych słów do kategorii. To ewentualnie osobny, późniejszy krok.
- Luźne skojarzenia (AI, wektory znaczeń).
- Kategorie dla czasowników i przymiotników. Kategorią i jej słowami są rzeczowniki.
- Słowa angielskie w kategoriach (Słowosieć łączy się z angielskim WordNetem — można dołożyć później).

**Anty-cele** (porażka, nawet jeśli działa)
- Śmieci w wynikach, czyli słowa, które do kategorii nie należą.
- Interfejs, którego kumpel nie rozumie: szyfry, identyfikatory, techniczne nazwy znaczeń. Etykiety mają być
  zwykłym językiem i z przykładem (zob. zasada „UI prostym językiem” w projekcie strony).
- Wyraźnie wolniejsza strona: dłuższe pierwsze wejście albo zawieszanie się telefonu po wybraniu kategorii.
- Zakładki 2/3 słowa, które przy włączonej kategorii są prawie zawsze puste, mimo że pasujące słowa istnieją.

## 3. Ograniczenia

- Strona jest statyczna (GitHub Pages), a dane buduje skrypt Pythona w GitHub Actions (`budowa/zbuduj.py`,
  workflow `.github/workflows/strona.yml`). Obecne dane zajmują ok. 420 MB z limitu 1 GB, a pojedynczy plik
  może mieć najwyżej 100 MB.
- Pierwsze wejście nie może ściągać istotnie więcej niż dziś. Dane kategorii dociągamy dopiero, gdy kumpel zacznie
  wpisywać kategorię.
- Po wybraniu kategorii wyniki mają się pojawić w ok. 1–2 s na średnim telefonie.
- Źródło znaczeń to **Słowosieć (plWordNet)** z repozytorium CLARIN-PL. Licencja pozwala na użycie, nawet komercyjne,
  ale wymaga podania źródła. Wpis trzeba dodać w „O programie”, w README i w źródłach danych.
- Formy podstawowe słów bierzemy z SGJP, który budowanie już pobiera (`zrodla.wpisy_sgjp`, kolumna lematu).

## 4. Rozważone podejścia

| Podejście | Plusy | Minusy |
|---|---|---|
| **A. Słowosieć (wybrane)** | pewne przynależności, drzewo kategorii, dowolna kategoria, darmowa | mało slangu, brak marek |
| B. Ręczne listy kategorii | pełna kontrola, slang i marki | kategorie mają tylko to, co ktoś wpisze; na start pusto |
| C. Luźne skojarzenia (AI/wektory) | kreatywne skojarzenia | dużo przypadkowych słów, ciężkie dane albo koszt |

Kuba wybrał A, bo chce słów, które naprawdę są z danej kategorii, i bez śmieci. B można dołożyć później
jako uzupełnienie o slang i marki.

## 5. Jak to ma działać (uzgodnione)

```
[ alokujące / a o u o e                 ]
Szukam samogłosek: a o u o e
[ 🏷 Kategoria, np. napoje, auta, ciuchy  ] [×]
   ▸ napój: coś do picia (np. woda, sok, wódka)
   ▸ kasa: pieniądze (np. hajs, forsa)
   ▸ kasa: w sklepie, na dworcu
```

- Pole jest zawsze widoczne pod polem wyszukiwania (nie w „Więcej opcji”), a obok ma przycisk × do wyczyszczenia.
- Podpowiedź to forma podstawowa i krótki opis znaczenia zwykłym językiem. Jeśli Słowosieć nie ma definicji,
  zamiast niej pokazujemy kilka przykładowych słów z tej kategorii („np. woda, sok, wódka”).
- Wpisanie formy odmienionej („napoje”) znajduje formę podstawową („napój”) przez SGJP.
- Wybranie znaczenia przelicza wyniki dla bieżącego wzorca. Zmiana wzorca nie kasuje kategorii.
- Jeśli po zawężeniu nic nie zostało, komunikat mówi to wprost i podsuwa wyjście, np.
  „Brak słów z kategorii »napój« dla a o u o e. Spróbuj innej kategorii albo kliknij ×”.
- Notatnik i „Moje słowa” nie mają kategorii. Notatnik się nie zawęża. Słowa z „Moich słów” przy włączonej kategorii
  **nie trafiają do wyników** (ani do zakładki „1 słowo”, ani do puli kombinacji 2/3 słowa). Sam panel „Moje słowa”
  zostaje widoczny. *(decyzja Claude'a: bez kategorii nie wiadomo, czy pasują, a ma nie być śmieci)*
- Przy włączonej kategorii zakładki „Angielskie” i „Nazwy zagraniczne” są puste i znikają (decyzja Kuby,
  2026-12-23: „jak ktoś używa tego filtra, to wie, z czym to się liczy”). Żeby to było jasne, pod polem kategorii
  pojawia się mała linijka, np. „Pokazuję tylko polskie słowa z tej kategorii”. Spadek widać też na licznikach zakładek.
- Gdy wpisane słowo nie ma kategorii w Słowosieci, komunikat w stylu „Nie znam takiej kategorii, spróbuj ogólniej, np. jedzenie”.

## 6. Pozostawione budowniczemu

- **Format i podział danych kategorii.** Na przykład: (a) do wpisów w shardach dopisany identyfikator znaczenia
  formy podstawowej plus osobny, dociągany plik drzewa kategorii; albo (b) dla każdej kategorii plik z jej
  formami podstawowymi i do tego informacja „forma → forma podstawowa” w shardach. Wybór zależy od rozmiaru danych
  i ograniczeń z punktu 3.
- **Pobieranie Słowosieci.** Do wyboru: w trakcie budowania (z pamięcią podręczną w Actions, jak SGJP) albo
  jednorazowy skrypt, który robi mały wyciąg i commituje go do `zrodla/` (jak `rap.tsv.gz`). Druga opcja wymaga
  sprawdzenia, czy licencja pozwala rozpowszechniać wyciąg. Konkretne wydanie (np. 4.2) i format plików (plwnxml)
  trzeba ustalić po pobraniu.
- **Które relacje liczyć** (hiperonimia, typ/instancja itd.) i jak głęboko schodzić w drzewie. Kryterium jest jedno:
  „napoje” mają dać wódkę, piwo, sok i wodę, a nie śmieci.
- **Jak zapewnić wyniki w 2/3 słowach.** Kombinacje liczą się w przeglądarce z puli najczęstszych słów (`kombinacje.js`,
  `k` najlepszych na kawałek wzorca). Samo przefiltrowanie gotowej listy może dawać pustki, więc przy włączonej
  kategorii lepiej wpuszczać słowa z kategorii do kandydatów.
- Parametr kategorii w adresie (nazwa i numer znaczenia albo identyfikator), byle był stabilny między przebudowami.
- Testy w obecnym stylu: pytest z małym plikiem testowym Słowosieci w `testy/fixtures`, testy JS w `testy/js`.
- Zrzut ekranu (tryb headless, telefon i komputer) przed wypchnięciem.
