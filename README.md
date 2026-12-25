# Rymownik

Strona do szukania słów po samogłoskach. Wpisujesz `a o u o e` (albo słowo, np. `alokujące`) i dostajesz
wszystkie pasujące polskie słowa, kombinacje 2–3 słów i nazwy własne.

**Adres:** https://popunusog.github.io/rymownik/

Link z gotowym wyszukiwaniem: `https://popunusog.github.io/rymownik/?q=aouoe` (`&z=2` otwiera zakładkę „2 słowa”).

## Jednorazowe ustawienie (GitHub)

1. Wejdź na https://github.com/popunusog/rymownik → **Settings** → **Pages**.
2. W polu **Source** wybierz **GitHub Actions**.
3. Na swoim koncie włącz logowanie dwuetapowe: avatar → **Settings** → **Password and authentication** → **Two-factor authentication**.

Od tej pory każdy `git push` na gałąź `main` sam przebudowuje stronę (ok. 10 minut).
Postęp i ewentualne błędy widać w zakładce **Actions** repozytorium. Zielony ptaszek = strona zaktualizowana.

## Jak poprawić źle policzone słowo

Plik `zrodla/wyjatki.txt`. Na górze pliku jest opis formatu, np.:

```
biologia = i o o a        ← całe słowo
bio* = i o                ← przedrostek
Maria = a a | a i a       ← kilka wariantów
```

Zapisz, zrób commit i push — po przebudowie strona liczy już po nowemu.

## Slang

Plik `zrodla/slang.txt` — jedno słowo (forma) w linii. Na stronie dostaje znaczek „slang”.
Do tego `zrodla/slang_miejski.txt` — ok. 25 tys. haseł z miejski.pl (same hasła, bez definicji;
odświeżenie: `python -X utf8 -m budowa.slang`, ok. 25 min). Są tam też wulgaryzmy — świadomie zostawione.

## Słowa raperów i poetów (🎤)

Słowa i frazy z tekstów Quebonafide, Taco Hemingwaya, Słonia (solo i Słoń & Mikser) i Malika Montany
(tekstowo.pl) oraz z wierszy Wisławy Szymborskiej i Czesława Miłosza (poezja.org) są na samej górze wyników, mają podpis
„🎤 Raper – Utwór” i osobną zakładkę „Rap i poezja”.

- Lista: `zrodla/raperzy.txt` (nazwa z adresu tekstowo.pl, np. `tekstowo.pl/pezet` → `pezet`,
  albo poeta z poezja.org, np. `poezja.org/wz/Czeslaw_Milosz/` → `poezja.org:Czeslaw_Milosz`).
- Odświeżenie po dopisaniu raperów: `python -X utf8 -m budowa.rap` (1 zapytanie/s, ok. 3 min na rapera;
  pobrane strony leżą w `budowa/cache/rap` i nie są pobierane drugi raz), potem commit `zrodla/rap.tsv.gz` i push.
- **Teksty piosenek i wierszy nie trafiają do repozytorium ani na stronę** — tylko słowo/fraza, liczba użyć i podpis.
  Frazy 2–3-wyrazowe tylko, jeśli padły w co najmniej 2 różnych utworach.

Kumpel może też dopisywać własne słowa bezpośrednio na stronie (panel „Moje słowa” na dole) —
działają od razu, ale tylko w jego przeglądarce.

## Kategorie (🏷)

Pole „Kategoria” pod wyszukiwarką zostawia tylko słowa z danego tematu (np. „napoje” → wódka, woda, cola).
Kategorie i to, co do nich należy, pochodzą ze **Słowosieci (plWordNet) 4.5** — rzeczowniki i relacje „jest rodzajem”
(np. wódka → alkohol → napój, Warszawa → miasto). Formy odmienione („wódce”, „napoje”) liczą się dzięki SGJP/SJP.

- Wyciąg ze Słowosieci: `zrodla/slowosiec.tsv.gz` (ok. 5 MB). Odświeżenie: pobierz archiwum z
  https://clarin-pl.eu/dspace/handle/11321/834 (ok. 375 MB) i uruchom
  `python -X utf8 -m budowa.slowosiec sciezka/do/wordnet_work_4_5_sanitized.zip`, potem commit i push.
- Przy włączonej kategorii nie ma słów angielskich ani „Moich słów” (Słowosieć ich nie zna).
- Rozmiar na stronie: ok. 49 MB w `site/dane/kategorie` (27 940 kategorii, największy plik ok. 1,1 MB); strona dociąga je dopiero przy użyciu pola.
- Link z kategorią: `?q=u a&kat=5268` (5268 = napój — numer znaczenia ze Słowosieci).

## Oceny kumpla (👍 / 👎)

1. Kumpel klika na stronie **Eksportuj oceny** i wysyła Ci plik `oceny-RRRR-MM-DD.json`.
2. Wrzuć go do folderu `zrodla/oceny/`, commit, push.
3. Po przebudowie 👎 spycha słowo w dół (dwa 👎 ukrywają je całkiem), 👍 je podbija — dla wszystkich.

## Kopia zapasowa

Notatnik, historia, oceny i „Moje słowa” są zapisane w przeglądarce. Przycisk **Kopia zapasowa**
pobiera je do pliku, **Przywróć** wczytuje (np. na innym komputerze albo telefonie).

## Dla programisty

```
python -m venv .venv
.venv/Scripts/pip install -r budowa/requirements.txt
.venv/Scripts/python -m pytest -q            # testy Pythona
npm test                                      # testy JS (Node 24)
.venv/Scripts/python -X utf8 -m budowa.zbuduj --wyjscie site/dane    # pełne dane (~10 min, ~500 MB)
.venv/Scripts/python -m http.server 8000 -d site                     # podgląd: http://localhost:8000
```

- `budowa/` — skrypty budujące dane (Python), uruchamiane w GitHub Actions.
- `site/` — strona (HTML + JS bez frameworka). `site/dane/` jest generowane, nie trafia do repozytorium.
- `zrodla/` — małe pliki edytowane ręcznie (wyjątki, slang, krótkie słowa, oceny).
- Projekt: `docs/2026-12-20-rymownik-design.md`, plan: `docs/superpowers/plans/2026-12-20-rymownik.md`.

### Ranking

- Wynik słowa = częstość Zipfa z `wordfreq` × 100 (0–800). Słowa nieznane mają 0 i są na końcu, ale nie znikają.
- Wariant niepewny (np. „Maria” czytana jako ma-ri-ja): −100.
- Użyte przez raperów i poetów z listy: +1000 do +1300 — zawsze nad zwykłymi słowami.
- Oceny kumpla: 👍 +200 za każdy, jeden 👎 −1000, dwa 👎 — ukryte.
- Kombinacje: najsłabsze słowo w kombinacji − 150 za każde dodatkowe słowo (+300 jeśli to prawdziwa fraza);
  każde słowo najwyżej 2 razy na liście; z puli 60 000 najczęstszych zwykłych słów (bez nazw własnych i skrótów).

### Źródła danych i licencje

- SGJP (dane Morfeusza 2) — BSD-2, © M. Woliński i in.
- Słownik SJP.PL — CC BY 4.0, https://sjp.pl
- wordfreq — CC BY-SA 4.0
- CMUdict — BSD; Wikidata — CC0; n-gramy NKJP (IPI PAN) — CC BY
- Słowosieć (plWordNet) 4.5, © Politechnika Wrocławska / CLARIN-PL — licencja plWordNet (https://clarin-pl.eu/dspace/handle/11321/834)
- miejski.pl — same hasła slangu (serwis nie podaje licencji)
- tekstowo.pl — tylko statystyka słów z tekstów Quebonafide, Taco Hemingwaya, Słonia i Malika Montany (bez tekstów), użytek niezarobkowy
- poezja.org — tylko statystyka słów z wierszy Wisławy Szymborskiej i Czesława Miłosza (bez tekstów), użytek niezarobkowy
