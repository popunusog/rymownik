# Filtr „Kategoria” — plan wdrożenia

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Nowe pole „Kategoria” zawęża wyniki rymownika do słów z wybranego tematu (np. napoje → wódka, woda, cola), na podstawie Słowosieci.

**Architecture:** Jednorazowy skrypt wyciąga z dumpa MySQL Słowosieci 4.5 polskie rzeczowniki i relacje „jest rodzajem” do małego pliku `zrodla/slowosiec.tsv.gz` (commitowany, jak `rap.tsv.gz`). Budowanie danych liczy dla każdej kategorii wszystkie słowa w poddrzewie i zapisuje je jako formy podstawowe + numer wzoru odmiany (wzory z SGJP/SJP), a do podpowiedzi — indeks nazw kategorii podzielony po pierwszej literze. Strona dociąga te pliki dopiero przy użyciu pola, rozwija je do zbioru form i filtruje nimi wszystkie zakładki oraz kandydatów do kombinacji.

**Tech Stack:** Python 3.11 (pytest, wordfreq), czysty JS w modułach ES (node:test), GitHub Pages.

**Spec:** `docs/superpowers/specs/2026-12-23-kategorie-design.md`

## Global Constraints

- Etykiety po polsku, zwykłym językiem, z przykładem „np. …”; bez identyfikatorów i skrótów w UI.
- Pierwsze wejście na stronę nie pobiera żadnego pliku kategorii (wszystko dociągane przy pisaniu w polu / wybraniu kategorii lub przy `?kat=` w adresie).
- Pojedynczy plik danych ≤ 100 MB; całe `site/dane` ≤ 1 GB (dziś ok. 420 MB).
- Źródło: Słowosieć (plWordNet) 4.5, CLARIN-PL handle 11321/834; wzmianka w „O programie” i README.
- Relacje do drzewa: hiponimia (REL_ID 10) i typ/egzemplarz (REL_ID 106), `valid = 1`; w obu wierszach PARENT_ID = znaczenie szczegółowe, CHILD_ID = ogólne. Tylko polskie rzeczowniki: `lexicalunit.pos = 2`.
- Kategoria = synset, którego poddrzewo (z nim samym) ma ≥ 3 różne lematy.
- Lemat SGJP ma czasem dopisek po dwukropku (`zamek:Sm3~a`) — odcinać.
- Porównania słów zawsze małymi literami.
- Kolejność wyników bez zmian; filtr tylko usuwa.
- Przy włączonej kategorii: „Moje słowa” nie trafiają do wyników ani puli kombinacji; angielskie kombinacje (`kombiEn`) nie są liczone; pod polem linijka „Pokazuję tylko polskie słowa z tej kategorii”.
- Nie commitować bez zgody Kuby (praca zostaje w drzewie roboczym); nie ruszać niezacommitowanej zmiany w `.github/workflows/strona.yml`.

## Review Focus

- Wpisanie kategorii w liczbie mnogiej lub wielką literą („Napoje”, „ZWIERZĘTA”) — ma znaleźć to samo co „napój”.
- Słowo z jedną samogłoską w kategorii („sok”, „rum”, „gin”) w zakładce „2 słowa” — musi móc trafić do kombinacji (części jednosamogłoskowe biorą słowa z `krotkie`, nie z puli).
- Bardzo duża kategoria („zwierzę” ≈ 25 tys. lematów, „człowiek”) na telefonie — wybór nie może zawiesić strony na kilka sekund.
- Otwarcie linku `?q=…&kat=<id>` z nieistniejącym id (stary link po przebudowie) — komunikat zamiast błędu, pole kategorii puste.
- Zmiana wzorca przy włączonej kategorii — kategoria zostaje, wyniki przeliczone.

---

### Task 1: Wyciąg Słowosieci do `zrodla/slowosiec.tsv.gz`

**Files:**
- Create: `budowa/slowosiec.py`
- Create: `testy/fixtures/slowosiec_mini.sql` (kilka `INSERT INTO` dla `lexicalunit`, `unitandsynset`, `synset`, `synsetrelation`, w formacie dumpa MySQL, z apostrofem escapowanym `\'` w jednej definicji)
- Create: `testy/test_slowosiec.py`
- Create (wynik uruchomienia): `zrodla/slowosiec.tsv.gz`

**Interfaces:**
- Produces:
  - `wiersze_insert(linia: str) -> Iterator[list[str | None]]` — krotki z jednej linii `INSERT INTO … VALUES (…),(…);`.
  - `wyciag(sciezka_sql_lub_zip: str) -> tuple[dict[int, tuple[str, list[str]]], set[tuple[int, int]]]` — `synsety[id] = (opis, [lematy w kolejności unitindex])`, `krawedzie = {(szczegolowy, ogolny)}`; tylko synsety z ≥ 1 polskim rzeczownikiem, krawędzie tylko między takimi synsetami.
  - `zapisz(synsety, krawedzie, sciezka: str) -> None` / `wczytaj(sciezka: str) -> tuple[same typy]` — format TSV gzip: `S\t<id>\t<opis>\t<lemat1>|<lemat2>…` oraz `R\t<szczegolowy>\t<ogolny>`.
  - CLI: `python -X utf8 -m budowa.slowosiec <plik.zip|plik.sql> [--wyjscie zrodla/slowosiec.tsv.gz]`.
- `opis`: tekst po `##D:` z komentarza pierwszej jednostki synsetu (do pierwszego `[`, `{` lub `##`), przycięty; gdy pusty lub „.”, to `synset.definition`, chyba że to „brak danych” → `""`.

- [ ] **Step 1: Testy** w `testy/test_slowosiec.py`:
  - `test_wiersze_insert_cudzyslowy_i_null`: linia `INSERT INTO \`x\` VALUES (1,'a\\'b, (c)',NULL),(2,'d',3);` → `[["1","a'b, (c)",None],["2","d","3"]]`.
  - `test_wyciag_tylko_rzeczowniki_pl_i_kierunek`: z fixtury: synset „napój” ma lematy `["napój"]`, opis `"płyn przeznaczony do picia."`; krawędzie zawierają `(id_wodki, id_napoju)` i `(id_warszawy, id_miasta)` (REL 106); synset z samym czasownikiem (pos 1) nie występuje; krawędź z `valid=0` pominięta.
  - `test_zapisz_wczytaj_w_obie_strony` (tmp_path).
- [ ] **Step 2:** `.venv/Scripts/python -m pytest -q testy/test_slowosiec.py` → FAIL (brak modułu).
- [ ] **Step 3:** Implementacja `budowa/slowosiec.py` (parser tokenowy regexem: `'…'` z `\\.`, `NULL`, liczby, separatory `),(`; czytanie linia po linii, tylko tabele z listy; zip otwierany strumieniowo przez `zipfile`).
- [ ] **Step 4:** pytest → PASS.
- [ ] **Step 5:** Uruchom na pełnych danych: `.venv/Scripts/python -X utf8 -m budowa.slowosiec budowa/cache/slowosiec/plwn45.zip` → plik `zrodla/slowosiec.tsv.gz`; oczekiwane ~170 tys. synsetów, ~150 tys. krawędzi, rozmiar kilka MB (zanotuj liczby).

### Task 2: Odmiany i wzory odmiany

**Files:**
- Modify: `budowa/zrodla.py` (nowe funkcje obok `wpisy_sgjp`)
- Create: `budowa/kategorie.py` (część: wzory odmiany)
- Create: `testy/test_kategorie.py`
- Modify: `testy/fixtures/sgjp_mini.tab`, `testy/fixtures/odm_mini.txt` (dopisać napój/napoje, wódka, woda, człowiek/ludzie, jeśli brak)

**Interfaces:**
- Produces:
  - `zrodla.odmiany_sgjp(sciezka: str) -> tuple[dict[str, set[str]], dict[str, set[str]]]` — `(formy, mnoga)`: `formy[lemat] = {formy}` dla tagów zaczynających się od `subst`, lemat bez dopisku po `:`; `mnoga[lemat] = {formy z tagiem zawierającym ":pl:" i "nom"}`.
  - `zrodla.odmiany_odm(sciezka: str) -> dict[str, set[str]]` — pierwsza forma linii → wszystkie formy.
  - `kategorie.wzor(lemat: str, formy: set[str]) -> tuple[int, tuple[str, ...]]` — `(ile_uciac, posortowane_koncowki)`, gdzie wspólny przedrostek = najdłuższy wspólny przedrostek lematu i wszystkich form; `ile_uciac = len(lemat) - len(przedrostek)`.
  - `kategorie.formy_z_wzoru(lemat: str, wzor) -> set[str]` — odwrotność (`lemat[:len-ile_uciac] + koncowka`).

- [ ] **Step 1: Testy:**
  - `test_wzor_i_odwrotnosc`: `wzor("wódka", {"wódka","wódki","wódce","wódkę","wódką","wódko","wódek","wódkom","wódkami","wódkach"})` → `(2, (...))` z `"ce"` i `"ka"`; `formy_z_wzoru` odtwarza zbiór.
  - `test_odmiany_sgjp_lemat_bez_dopisku_i_mnoga`: z fixtury `odmiany_sgjp` → `"napoje" in mnoga["napój"]`, `"ludzie" in mnoga["człowiek"]`; brak kluczy z `:`; forma czasownika `napój` (impt) nie dodaje lematu `napoić`.
- [ ] **Step 2:** pytest → FAIL.
- [ ] **Step 3:** Implementacja.
- [ ] **Step 4:** pytest → PASS.

### Task 3: Budowanie plików kategorii

**Files:**
- Modify: `budowa/kategorie.py`
- Modify: `budowa/zbuduj.py` (wywołanie po `zapisz_pule`, `manifest["kategorie"] = True`)
- Create: `testy/fixtures/slowosiec_mini.tsv` (napój→alkohol→wódka, napój→woda, sok; miasto ← Warszawa; kasa (pieniądze) z hajs, forsa; synset z 2 lematami — nie-kategoria)
- Modify: `testy/test_kategorie.py`

**Interfaces:**
- Consumes: `slowosiec.wczytaj`, `zrodla.odmiany_sgjp`, `zrodla.odmiany_odm`, `kategorie.wzor`, `indeks.czestosci_wordfreq`.
- Produces: `kategorie.zapisz_kategorie(synsety, krawedzie, formy: dict[str,set[str]], mnoga: dict[str,set[str]], czestosci: dict[str,float], katalog: str) -> dict` (statystyki: liczba kategorii, plików, bajtów). Pliki w `<katalog>/kategorie/`:
  - `odmiany.json` — `[[ile_uciac, [koncowki…]], …]` (indeks = numer wzoru).
  - `k/<id>.json` — `{"n": nazwa, "o": opis, "l": [[lemat, nr_wzoru], …]}`; `nr_wzoru = -1`, gdy lemat nie ma odmian (wtedy tylko sam lemat). Lematy posortowane alfabetycznie, bez powtórzeń. `nazwa` = pierwszy lemat synsetu.
  - `s/<kod>.json`, `kod = ord(pierwsza litera klucza)` — `{klucz: [[id, nazwa, opis, [przyklady], rozmiar], …]}`; klucze = małymi literami każdy lemat synsetu-kategorii oraz jego formy z `mnoga`; `przyklady` = do 3 najczęstszych (wordfreq) jednowyrazowych lematów z poddrzewa różnych od `nazwa`; `rozmiar` = liczba lematów poddrzewa; lista posortowana malejąco po `rozmiar`.
  - `opis` przycięty do 70 znaków (z „…”).
- Poddrzewo liczone z pamięcią (memo) po grafie `ogolny → {szczegolowe}`; cykle ignorowane.

- [ ] **Step 1: Testy** (`zapisz_kategorie` na fixturze do `tmp_path`):
  - `test_poddrzewo_napoju`: `k/<id_napoju>.json` zawiera lematy `napój, alkohol, wódka, woda, sok`; wpis `["wódka", n]` z `n >= 0`, a `formy_z_wzoru("wódka", odmiany[n])` zawiera `"wódce"`.
  - `test_podpowiedzi_liczba_mnoga_i_przyklady`: w `s/<ord('n')>.json` klucz `"napoje"` → pierwszy wpis ma `id_napoju`, `przyklady` niepuste i bez `"napój"`.
  - `test_instancja_w_kategorii_miasta`: `Warszawa` w `k/<id_miasta>.json`.
  - `test_male_synsety_nie_sa_kategoriami`: brak pliku dla synsetu z 2 lematami.
  - `test_zbuduj_mini_ma_kategorie`: `zbuduj(tmp, mini=True)` → `manifest["kategorie"] is True` i istnieje `kategorie/odmiany.json` (rozszerzyć istniejący test budowania mini, jeśli jest).
- [ ] **Step 2:** pytest → FAIL.
- [ ] **Step 3:** Implementacja + podpięcie w `zbuduj.py` (pełne: `zrodla/slowosiec.tsv.gz`, SGJP + odm z cache; mini: fixtury). Formy: SGJP, a dla lematów bez SGJP — `odmiany_odm`.
- [ ] **Step 4:** `.venv/Scripts/python -m pytest -q` → wszystko PASS.

### Task 4: Moduł JS `kategorie.js`

**Files:**
- Create: `site/js/kategorie.js`
- Create: `testy/fixtures/dane_mini/kategorie/odmiany.json`, `…/k/<id>.json`, `…/s/110.json` (ręcznie, zgodnie z formatem z Task 3; użyć słów obecnych w `dane_mini`)
- Create: `testy/js/kategorie.test.mjs`

**Interfaces:**
- Produces:
  - `podpowiedzi(tekst: string, magazyn, limit = 8) -> Promise<Array<{id, nazwa, opis, przyklady: string[], rozmiar}>>` — klucz = `tekst.trim().toLowerCase()`; pusty → `[]`; plik `kategorie/s/<ord>.json`; najpierw dokładne trafienie klucza, potem klucze zaczynające się od tekstu (malejąco po `rozmiar`); bez powtórzeń `id`.
  - `wczytajKategorie(id, magazyn) -> Promise<{id, nazwa, opis, formy: Set<string>} | null>` — `null`, gdy plik pusty/404.
  - `rozwinFormy(lista: [string, number][], odmiany) -> Set<string>` (małe litery).
  - `pasuje(tekst: string, formy: Set) -> boolean` — cały tekst albo którekolwiek słowo (podział po spacjach) w zbiorze.
  - `zawez(zakladki: object, formy: Set) -> object` — nowy obiekt z przefiltrowanymi listami każdej zakładki.
  - `opisPodpowiedzi(p) -> string` — `"napój: płyn przeznaczony do picia (np. woda, sok, wódka)"`; bez opisu: `"napój (np. …)"`.
- `magazyn.json("kategorie/…")` z istniejącego `dane.js` (404 → `{}`).

- [ ] **Step 1: Testy:** `podpowiedzi("Napoje")` zwraca napój jako pierwszy; `podpowiedzi("nap")` też; `podpowiedzi("")` → `[]`; `podpowiedzi("qqq")` → `[]`; `wczytajKategorie` daje zbiór z `"wódce"`; `wczytajKategorie(999999)` → `null`; `pasuje("zimna wódka", F) === true`, `pasuje("zimna", F) === false`, `pasuje("Wódka", F) === true`; `zawez` zostawia klucze zakładek, filtruje listy; `opisPodpowiedzi` daje dokładnie powyższy tekst dla fixtury.
- [ ] **Step 2:** `npm test` → FAIL.
- [ ] **Step 3:** Implementacja.
- [ ] **Step 4:** `npm test` → PASS.

### Task 5: Kombinacje z kategorią

**Files:**
- Modify: `site/js/kombinacje.js`
- Modify: `site/js/kategorie.js` (+ `pulaKategorii`)
- Modify: `testy/js/kombinacje.test.mjs`, `testy/js/kategorie.test.mjs`

**Interfaces:**
- Produces:
  - `pulaKategorii(formy: Set, pula, krotkie, wyjatki, maks = 20000) -> {[wzorzec]: [string, number][]}` — formy z puli/krótkich z ich wynikiem; pozostałe formy z wynikiem 0, wzorzec z `samogloski(forma, wyjatki)[0]` — liczone tylko, gdy `formy.size <= maks`; każda lista malejąco po wyniku.
  - `kombinacje(..., { kategoria: { formy: Set, pula } })` — dla każdej części kandydaci = najpierw `kategoria.pula[c].slice(0, k)`, potem zwykła lista (`krotkie[c]` dla części jednoliterowych, inaczej `pula[c].slice(0,k)`), bez duplikatów; kombinacja przyjęta tylko, gdy co najmniej jedno słowo jest w `kategoria.formy`. Bez opcji — zachowanie jak dziś.
- [ ] **Step 1: Testy:** z kategorią {sok, woda} i wzorcem `"oa"` (np. „sok” + słowo z „a”) wynik zawiera kombinację ze „sok”, każda pozycja ma słowo z kategorii; bez kategorii wynik identyczny jak przed zmianą (istniejące testy); `pulaKategorii` dla słowa spoza puli daje wynik 0 pod właściwym wzorcem.
- [ ] **Step 2:** `npm test` → FAIL. **Step 3:** implementacja. **Step 4:** `npm test` → PASS.

### Task 6: Interfejs

**Files:**
- Modify: `site/index.html` (pole pod `.wykryte`, przed `.podpowiedz`), `site/styl.css`, `site/js/ui.js`

**Interfaces:**
- Consumes: wszystko z Task 4–5.
- Markup: `<div class="kategoria">` z `<input id="kat-pole" placeholder="🏷 Kategoria, np. napoje, auta, ciuchy" aria-label="Kategoria">`, `<button id="kat-wyczysc" hidden>×</button>`, `<ul id="kat-lista" class="kat-lista" hidden>` (przyciski z `opisPodpowiedzi`), `<p id="kat-info" class="etykieta-mala" hidden>`.
- `stan.kategoria = null | {id, nazwa, opis, formy, pula}`.

Zachowanie (teksty dosłownie):
- Pisanie w polu (debounce 200 ms) → lista podpowiedzi; pusta przy niepustym tekście → `kat-info` „Nie znam takiej kategorii — spróbuj ogólniej, np. jedzenie”.
- Klik podpowiedzi → pole = `nazwa`, lista schowana, `wczytajKategorie`, `kat-info` = „Pokazuję tylko polskie słowa z tej kategorii”, `uruchomSzukanie(0)`.
- × → `stan.kategoria = null`, pole puste, info schowane, `uruchomSzukanie(0)`.
- `wykonajSzukanie`: przy kategorii `szukaj(..., mojeSlowa = [])`, potem `wyniki.zakladki = zawez(wyniki.zakladki, formy)`; `liczKombinacje`: pula bez „Moich słów”, opcja `kategoria`, `kombiEn` pomijane.
- `rysujStan`: przy kategorii i 0 wynikach: „Brak słów z kategorii »<nazwa>« dla <WZORZEC>. Spróbuj innej kategorii albo kliknij ×.”
- Adres: po każdym szukaniu `history.replaceState` z `q` (i `kat=<id>`, gdy jest); start: `?kat=` → `wczytajKategorie`; `null` → toast „Ta kategoria już nie istnieje” i puste pole.
- Esc zamyka listę; Enter wybiera pierwszą podpowiedź.

- [ ] **Step 1:** Implementacja.
- [ ] **Step 2:** `npm test` i `pytest` → PASS (bez regresji).
- [ ] **Step 3:** Zbuduj pełne dane (`.venv/Scripts/python -X utf8 -m budowa.zbuduj --wyjscie site/dane`, ~10 min), uruchom `python -m http.server 8000 -d site`, headless zrzuty (telefon 390×844 i komputer 1280×900) dla: `?q=ua` + kategoria „napoje” (oczekiwane: „wódka” w „1 słowo”), lista podpowiedzi po wpisaniu „kasa”, `?q=oa&kat=<id napoju>&z=2`. Sprawdź czas wyboru kategorii „zwierzę” (< 2 s w konsoli, `performance.now()`).

### Task 7: Dokumentacja i licencja

**Files:**
- Modify: `site/index.html` (dialog „O programie”: `<li>Słowosieć (plWordNet) 4.5, Politechnika Wrocławska / CLARIN-PL — kategorie słów, licencja plWordNet.</li>`)
- Modify: `README.md` (sekcja „Kategorie”: skąd dane, jak odświeżyć `python -X utf8 -m budowa.slowosiec <zip>`, link do rekordu 11321/834; źródła danych i licencje)

- [ ] **Step 1:** Zmiany w plikach.
- [ ] **Step 2:** Rozmiar `site/dane/kategorie` (`du -sh`) i największy plik ≤ 100 MB — zapisać w README.
