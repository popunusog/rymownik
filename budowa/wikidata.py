"""Zagraniczne nazwy własne z Wikidaty (ludzie, raperzy, zespoły, marki, miasta, kluby, filmy).

Jednorazowo:  python -X utf8 -m budowa.wikidata   → zapisuje zrodla/nazwy_zagraniczne.tsv (commitowany).
Przy budowie: wpisy_zagraniczne() czyta TSV i liczy samogłoski (wymowa angielska z CMU + polskie reguły).
"""
from __future__ import annotations

import csv
import json
import math
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Iterator

from .angielski import samogloski_en
from .samogloski import samogloski

FLAGA_ZAGR = 8
_PRZYROSTKI = re.compile(r"\s+(?:A\.?F\.?C\.?|F\.?C\.?|C\.?F\.?|S\.?C\.?|S\.?S\.?C\.?|A\.?C\.?)$")
FLAGA_NIEPEWNA = 4
ENDPOINT = "https://qlever.cs.uni-freiburg.de/api/wikidata"

# (kategoria, warunek SPARQL, minimalna liczba wersji językowych Wikipedii)
KATEGORIE = [
    ("człowiek", "?item wdt:P31 wd:Q5 .", 35),
    ("raper", "?item wdt:P106 wd:Q2252262 .", 8),
    ("muzyk", "?item wdt:P106 wd:Q639669 .", 15),
    ("zespół", "?item wdt:P31 wd:Q215380 .", 12),
    ("marka", "?item wdt:P31 wd:Q431289 .", 15),
    ("firma", "?item wdt:P31 wd:Q4830453 .", 40),
    ("miasto", "?item wdt:P31 wd:Q515 .", 25),
    ("państwo", "?item wdt:P31 wd:Q6256 .", 1),
    ("klub", "?item wdt:P31 wd:Q476028 .", 15),
    ("film", "?item wdt:P31 wd:Q11424 .", 30),
    ("postać fikcyjna", "?item wdt:P31 wd:Q15632617 .", 25),
]

ZAPYTANIE = """PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wikibase: <http://wikiba.se/ontology#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?item ?label ?links WHERE {{
  {warunek}
  ?item wikibase:sitelinks ?links .
  FILTER(?links >= {minimum})
  ?item rdfs:label ?label .
  FILTER(LANG(?label) = "en")
}}"""


def _sparql(zapytanie: str) -> list[dict]:
    url = ENDPOINT + "?" + urllib.parse.urlencode({"query": zapytanie})
    req = urllib.request.Request(url, headers={"Accept": "application/sparql-results+json", "User-Agent": "rymownik-build"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["results"]["bindings"]


def pobierz_nazwy(wyjscie: str) -> int:
    najlepsze: dict[str, tuple[str, int]] = {}
    for kategoria, warunek, minimum in KATEGORIE:
        wiersze = _sparql(ZAPYTANIE.format(warunek=warunek, minimum=minimum))
        for w in wiersze:
            nazwa = w["label"]["value"].strip()
            linki = int(float(w["links"]["value"]))
            if not nazwa or any(c.isdigit() for c in nazwa) or len(nazwa) > 40:
                continue
            if nazwa not in najlepsze or linki > najlepsze[nazwa][1]:
                najlepsze[nazwa] = (kategoria, linki)
        print(f"{kategoria}: {len(wiersze)}", file=sys.stderr, flush=True)
        time.sleep(1)
    with open(wyjscie, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# Wikidata (CC0), pobrane {time.strftime('%Y-%m-%d')}; progi sitelinks: "
                + ", ".join(f"{k}≥{m}" for k, _, m in KATEGORIE) + "\n")
        f.write("nazwa\tkategoria\tsitelinks\n")
        for nazwa, (kat, linki) in sorted(najlepsze.items(), key=lambda x: -x[1][1]):
            f.write(f"{nazwa}\t{kat}\t{linki}\n")
    return len(najlepsze)


def _unikalne(seq):
    out = []
    for s in seq:
        if s and s not in out:
            out.append(s)
    return out


def wpisy_zagraniczne(sciezka: str, cmu, respell) -> Iterator[tuple[str, int, int, list[str]]]:
    """(nazwa, flagi, wynik, warianty) — warianty: wymowa angielska (jeśli znana) + polskie reguły."""
    with open(sciezka, encoding="utf-8") as f:
        wiersze = (l for l in f if not l.startswith("#"))
        for w in csv.DictReader(wiersze, delimiter="\t"):
            nazwa = _PRZYROSTKI.sub("", w["nazwa"]).strip()
            if not nazwa or any(c.isdigit() for c in nazwa):
                continue
            linki = max(1, int(w["sitelinks"]))
            wynik = min(800, round(math.log10(linki) * 300))
            tokeny = [t.lower() for t in nazwa.replace("-", " ").split()]
            czyste = ["".join(c for c in unicodedata.normalize("NFKD", t) if c.isalpha() or c == "'") for t in tokeny]
            znane = all(t in respell or t in cmu for t in czyste if t)
            en = samogloski_en(nazwa, cmu, respell)
            pl = samogloski(nazwa)
            warianty = _unikalne((en + pl) if znane else (pl + en))
            if warianty:
                yield nazwa, FLAGA_ZAGR, wynik, warianty[:8]


def indeks_zagraniczny(wpisy) -> dict[str, dict[str, tuple[int, int]]]:
    indeks: dict[str, dict[str, tuple[int, int]]] = defaultdict(dict)
    for nazwa, flagi, wynik, warianty in wpisy:
        for nr, wz in enumerate(warianty):
            nowe = (wynik, flagi) if nr == 0 else (max(0, wynik - 100), flagi | FLAGA_NIEPEWNA)
            stare = indeks[wz].get(nazwa)
            if stare is None or nowe[0] > stare[0]:
                indeks[wz][nazwa] = nowe
    return indeks


if __name__ == "__main__":
    cel = Path(__file__).resolve().parent.parent / "zrodla" / "nazwy_zagraniczne.tsv"
    print(pobierz_nazwy(str(cel)), "nazw →", cel)
