"""Prawdziwe frazy 2–3-wyrazowe z n-gramów NKJP (IPI PAN, CC BY).

Jednorazowo:  python -X utf8 -m budowa.frazy   → zrodla/frazy.tsv.gz (commitowany).
Pliki NKJP są posortowane malejąco po liczbie wystąpień, więc czytamy strumieniowo i przerywamy po progu.
"""
from __future__ import annotations

import csv
import gzip
import io
import math
import re
import sys
import urllib.request
from pathlib import Path
from typing import Iterable, Iterator

FLAGA_FRAZA = 32
URL = "http://zil.ipipan.waw.pl/NKJPNGrams?action=AttachFile&do=get&target={n}grams.gz"
_SLOWO = re.compile(r"^[a-ząćęłńóśźż]+$")
MIN_COUNT = 10
_LIMIT_PONIZEJ = 200_000  # zabezpieczenie, gdyby plik nie był idealnie posortowany


def filtruj_ngramy(linie: Iterable[str], min_count: int) -> Iterator[tuple[str, int]]:
    ponizej = 0
    for linia in linie:
        czesci = linia.strip().split(" ", 1)
        if len(czesci) != 2 or not czesci[0].isdigit():
            continue
        liczba, fraza = int(czesci[0]), czesci[1].strip()
        if liczba < min_count:
            ponizej += 1
            if ponizej > _LIMIT_PONIZEJ:
                return
            continue
        ponizej = 0
        if all(_SLOWO.match(s) for s in fraza.split(" ")):
            yield fraza, liczba


def zbuduj_frazy(wyjscie: str, min_count: int = MIN_COUNT, n_gramy=(2, 3)) -> int:
    razem = 0
    with gzip.open(wyjscie, "wt", encoding="utf-8", newline="\n") as out:
        out.write(f"# n-gramy NKJP (IPI PAN), licencja CC BY; próg wystąpień: {min_count}\n")
        out.write("fraza\tliczba\n")
        for n in n_gramy:
            req = urllib.request.Request(URL.format(n=n), headers={"User-Agent": "rymownik-build"})
            with urllib.request.urlopen(req, timeout=600) as r:
                linie = io.TextIOWrapper(gzip.GzipFile(fileobj=r), encoding="utf-8", errors="replace")
                ile = 0
                for fraza, liczba in filtruj_ngramy(linie, min_count):
                    out.write(f"{fraza}\t{liczba}\n")
                    ile += 1
                print(f"{n}-gramy: {ile}", file=sys.stderr, flush=True)
                razem += ile
    return razem


def wpisy_fraz(sciezka: str) -> Iterator[tuple[str, int, int]]:
    otworz = gzip.open if sciezka.endswith(".gz") else open
    with otworz(sciezka, "rt", encoding="utf-8") as f:
        wiersze = (l for l in f if not l.startswith("#"))
        for w in csv.DictReader(wiersze, delimiter="\t"):
            liczba = int(w["liczba"])
            yield w["fraza"], FLAGA_FRAZA, round(math.log10(max(1, liczba)) * 100)


if __name__ == "__main__":
    cel = Path(__file__).resolve().parent.parent / "zrodla" / "frazy.tsv.gz"
    print(zbuduj_frazy(str(cel)), "fraz →", cel)
