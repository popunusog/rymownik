"""Słowa i frazy z tekstów polskich raperów (tekstowo.pl) i wierszy (poezja.org) → podbicie w wynikach + podpis „kto tak rapował”.

Teksty piosenek NIE są publikowane: trzymamy je tylko lokalnie w budowa/cache/rap (gitignore),
a do repo trafia wyłącznie statystyka: słowo/fraza (1–3 słowa), liczba użyć i podpis „Raper – Utwór”.
Frazy 2–3-wyrazowe tylko, gdy padły w co najmniej 2 różnych utworach (żadnych unikalnych kawałków wersów).

Jednorazowo:  python -X utf8 -m budowa.rap   (raperzy z zrodla/raperzy.txt) → zrodla/rap.tsv.gz
"""
from __future__ import annotations

import csv
import gzip
import html
import math
import os
import re
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

FLAGA_RAP = 128
BAZA = "https://www.tekstowo.pl"
BAZA_POEZJA = "https://poezja.org"
PREFIKS_POEZJA = "poezja.org:"
MIN_UTWOROW_FRAZY = 2
_SLOWO = re.compile(r"[a-ząćęłńóśźż]+(?:'[a-z]+)?")
_PRZERWA = re.compile(r"[,.!?;:()\"„”…–—\[\]]+")


@dataclass
class Rap:
    liczba: int
    podpis: str


def parsuj_artyste(tresc: str, slug: str, strona: int) -> tuple[list[str], bool]:
    utwory: list[str] = []
    for sciezka in re.findall(rf'href="(/{re.escape(slug)}/[^"/?#]+)"', tresc):
        if sciezka in utwory:
            continue
        utwory.append(sciezka)
    dalej = f'href="/{slug}?strona={strona + 1}"' in tresc  # strony listy: 1 (bez parametru), ?strona=2, …
    return utwory, dalej


def parsuj_utwor(tresc: str) -> tuple[str, str, str]:
    m = re.search(r'<span class="text-muted2">(.*?)</span>', tresc, re.S)
    naglowek = html.unescape(m.group(1)).strip() if m else ""
    wykonawca, _, tytul = naglowek.partition(" - ")
    m = re.search(r'<div class="inner-text">(.*?)</div>', tresc, re.S)
    tekst = ""
    if m:
        tekst = re.sub(r"<br\s*/?>", "\n", m.group(1))
        tekst = html.unescape(re.sub(r"<[^>]+>", "", tekst))
    return wykonawca.strip(), tytul.strip(), tekst


def zrodlo(wpis: str) -> tuple[str, str]:
    """Linia z zrodla/raperzy.txt: „slug” z tekstowo.pl albo „poezja.org:Autor_Nazwa” (wiersze z poezja.org)."""
    if wpis.startswith(PREFIKS_POEZJA):
        return "poezja", wpis[len(PREFIKS_POEZJA):]
    return "tekstowo", wpis


def parsuj_poezja_autora(tresc: str, autor: str) -> list[str]:
    wiersze: list[str] = []
    for sciezka in re.findall(rf'href="(?:{re.escape(BAZA_POEZJA)})?(/wz/{re.escape(autor)}/\d+/[^"/?#]+)"', tresc):
        if sciezka not in wiersze:
            wiersze.append(sciezka)
    return wiersze


def parsuj_poezja_wiersz(tresc: str) -> tuple[str, str, str]:
    m = re.search(r'<h1 itemprop="name">(.*?)</h1>', tresc, re.S)
    tytul = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""
    m = re.search(r'itemprop="author"[^>]*>(.*?)</a>', tresc, re.S)
    autor = html.unescape(m.group(1)).strip() if m else ""
    m = re.search(r'<div itemprop="text">(.*?)</p>', tresc, re.S)
    tekst = ""
    if m:
        tekst = re.sub(r"<br\s*/?>", "\n", m.group(1))
        tekst = html.unescape(re.sub(r"<[^>]+>", "", tekst))
        tekst = "\n".join(l.strip() for l in tekst.splitlines() if "http" not in l and "www." not in l).strip()
    return autor, tytul, tekst


def _ngramy(tekst: str):
    for linia in tekst.lower().replace("’", "'").replace("`", "'").splitlines():
        for kawalek in _PRZERWA.split(linia):
            slowa = _SLOWO.findall(kawalek)
            for n in (1, 2, 3):
                for i in range(len(slowa) - n + 1):
                    yield " ".join(slowa[i:i + n])


def zlicz(utwory: list[tuple[str, str, str]]) -> dict[str, Rap]:
    """utwory: (wykonawca, tytuł, tekst). Dwa przejścia, żeby nie trzymać liczników raperów dla milionów fraz."""
    liczba: dict[str, int] = defaultdict(int)
    ile_utworow: dict[str, int] = defaultdict(int)
    ostatni: dict[str, int] = {}
    for nr, (_, _, tekst) in enumerate(utwory):
        for t in _ngramy(tekst):
            liczba[t] += 1
            if ostatni.get(t) != nr:
                ostatni[t] = nr
                ile_utworow[t] += 1
    del ostatni
    zostaja = {t for t in liczba if " " not in t or ile_utworow[t] >= MIN_UTWOROW_FRAZY}
    kto: dict[str, Counter] = defaultdict(Counter)
    przyklad: dict[tuple[str, str], str] = {}
    for wykonawca, tytul, tekst in utwory:
        for t in set(_ngramy(tekst)) & zostaja:
            kto[t][wykonawca] += 1
            przyklad.setdefault((t, wykonawca), tytul)
    wynik = {}
    for t in zostaja:
        ranking = [w for w, _ in sorted(kto[t].items(), key=lambda x: (-x[1], x[0]))]
        podpis = f"{ranking[0]} – {przyklad[(t, ranking[0])]}"
        if len(ranking) > 1:
            podpis += " · też: " + ", ".join(ranking[1:3])
        wynik[t] = Rap(liczba[t], podpis)
    return wynik


def zapisz(staty: dict[str, Rap], sciezka: str) -> None:
    otworz = gzip.open if sciezka.endswith(".gz") else open
    with otworz(sciezka, "wt", encoding="utf-8", newline="\n") as f:
        f.write("# Statystyka słów z tekstów polskiego rapu (tekstowo.pl) i wierszy (poezja.org). Bez tekstów piosenek i wierszy — tylko słowa, liczby i podpisy.\n")
        f.write("tekst\tliczba\tpodpis\n")
        for t in sorted(staty):
            f.write(f"{t}\t{staty[t].liczba}\t{staty[t].podpis}\n")


def wczytaj(sciezka: str) -> dict[str, Rap]:
    if not os.path.exists(sciezka):
        return {}
    otworz = gzip.open if sciezka.endswith(".gz") else open
    with otworz(sciezka, "rt", encoding="utf-8") as f:
        wiersze = (l for l in f if not l.startswith("#"))
        return {w["tekst"]: Rap(int(w["liczba"]), w["podpis"]) for w in csv.DictReader(wiersze, delimiter="\t", quoting=csv.QUOTE_NONE)}


def bonus(liczba: int) -> int:
    return 1000 + min(300, round(math.log10(max(1, liczba)) * 100))  # zawsze nad zwykłymi słowami (maks. ~800)


def wzbogac(indeksy, staty: dict[str, Rap]) -> None:
    """Słowa użyte w rapie idą wyżej (we wszystkich zakładkach) i dostają flagę 128."""
    if not staty:
        return
    for indeks in indeksy:
        for kubel in indeks.values():
            for t, (wynik, flagi) in kubel.items():
                r = staty.get(t.lower())
                if r is not None:
                    kubel[t] = (wynik + bonus(r.liczba), flagi | FLAGA_RAP)


def frazy_rapowe(staty: dict[str, Rap]):
    """(tekst, liczba) dla fraz 2–3-wyrazowych — trafiają do indeksu jak frazy NKJP."""
    for t, r in staty.items():
        if " " in t:
            yield t, r.liczba


# ---------- pobieranie (jednorazowo, lokalnie) ----------

def _pobierz(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (rymownik-build; hobby rhyme finder)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def _z_cache(url: str, plik: Path, opoznienie: float) -> str:
    if plik.exists():
        return plik.read_text(encoding="utf-8")
    tresc = _pobierz(url)
    plik.parent.mkdir(parents=True, exist_ok=True)
    plik.write_text(tresc, encoding="utf-8")
    time.sleep(opoznienie)
    return tresc


def _pobierz_wiersze(autor: str, cache: Path, opoznienie: float, maks: int):
    katalog = cache / f"poezja-{autor}"
    try:
        sciezki = parsuj_poezja_autora(_z_cache(f"{BAZA_POEZJA}/wz/{autor}/", katalog / "_lista.html", opoznienie), autor)
    except Exception as e:  # noqa: BLE001
        print(f"{autor}: {e}", file=sys.stderr)
        return
    ok = 0
    for s in sciezki[:maks]:
        try:
            tresc = _z_cache(BAZA_POEZJA + s, katalog / (s.rsplit("/", 2)[1] + ".html"), opoznienie)
        except Exception as e:  # noqa: BLE001
            print(f"{s}: {e}", file=sys.stderr)
            continue
        kto, tytul, tekst = parsuj_poezja_wiersz(tresc)
        if tekst.strip():
            ok += 1
            yield kto or autor.replace("_", " "), tytul or s, tekst
    print(f"{autor} (poezja.org): {ok} wierszy", file=sys.stderr, flush=True)


def pobierz_utwory(slugi: list[str], cache: Path, opoznienie: float = 1.0, maks: int = 300):
    for wpis in slugi:
        typ, slug = zrodlo(wpis)
        if typ == "poezja":
            yield from _pobierz_wiersze(slug, cache, opoznienie, maks)
            continue
        sciezki: list[str] = []
        strona = 1
        while len(sciezki) < maks:
            url = f"{BAZA}/{slug}" + (f"?strona={strona}" if strona > 1 else "")
            try:
                utwory, dalej = parsuj_artyste(_z_cache(url, cache / slug / f"_lista{strona}.html", opoznienie), slug, strona)
            except Exception as e:  # noqa: BLE001
                print(f"{slug}: {e}", file=sys.stderr)
                break
            sciezki += [u for u in utwory if u not in sciezki]
            if not dalej:
                break
            strona += 1
        ok = 0
        for s in sciezki[:maks]:
            try:
                tresc = _z_cache(BAZA + s, cache / slug / (s.rsplit("/", 1)[1] + ".html"), opoznienie)
            except Exception as e:  # noqa: BLE001
                print(f"{s}: {e}", file=sys.stderr)
                continue
            wykonawca, tytul, tekst = parsuj_utwor(tresc)
            if tekst.strip():
                ok += 1
                yield wykonawca or slug, tytul or s, tekst
        print(f"{slug}: {ok} utworów", file=sys.stderr, flush=True)


if __name__ == "__main__":
    korzen = Path(__file__).resolve().parent.parent
    slugi = [l.split()[0] for l in (korzen / "zrodla" / "raperzy.txt").read_text(encoding="utf-8").splitlines()
             if l.strip() and not l.startswith("#")]
    utwory = list(pobierz_utwory(slugi, korzen / "budowa" / "cache" / "rap"))
    staty = zlicz(utwory)
    zapisz(staty, str(korzen / "zrodla" / "rap.tsv.gz"))
    print(f"{len(utwory)} utworów → {len(staty)} słów i fraz", file=sys.stderr)
