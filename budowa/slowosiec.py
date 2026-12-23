"""Wyciąg ze Słowosieci (plWordNet 4.5, dump MySQL z CLARIN-PL 11321/834) do zrodla/slowosiec.tsv.gz.

Zostają tylko polskie rzeczowniki i relacje „jest rodzajem” (hiponimia, egzemplarz → typ).
Uruchomienie (raz, po pobraniu archiwum): python -X utf8 -m budowa.slowosiec plik.zip|plik.sql
"""
from __future__ import annotations

import argparse
import gzip
import io
import re
import zipfile
from collections import defaultdict
from typing import Iterator

POS_RZECZOWNIK_PL = "2"
RELACJE = {"10", "106"}  # hiponimia, typ (egzemplarz → typ); PARENT = szczegółowe, CHILD = ogólne
TABELE = ("lexicalunit", "synset", "unitandsynset", "synsetrelation")
_TOKEN = re.compile(r"'((?:[^'\\]|\\.)*)'|(NULL)|(-?\d+(?:\.\d+)?)|(\),\(|\);|\)|\()")
_ESC = {"n": "\n", "r": "\r", "t": "\t", "0": "\0", "Z": "\x1a"}
_DEF = re.compile(r"##D:\s*(.*?)\s*(?=\[|\{|##|$)", re.S)

Synsety = dict[int, tuple[str, list[str]]]
Krawedzie = set[tuple[int, int]]


def _odescapuj(s: str) -> str:
    return re.sub(r"\\(.)", lambda m: _ESC.get(m.group(1), m.group(1)), s)


def wiersze_insert(linia: str) -> Iterator[list[str | None]]:
    """Krotki z jednej linii `INSERT INTO … VALUES (…),(…);`."""
    wiersz: list[str | None] = []
    for m in _TOKEN.finditer(linia, linia.index(" VALUES ") + 8):
        tekst, null, liczba, separator = m.groups()
        if separator is not None:
            if separator != "(" and wiersz:
                yield wiersz
                wiersz = []
        elif tekst is not None:
            wiersz.append(_odescapuj(tekst))
        elif null:
            wiersz.append(None)
        else:
            wiersz.append(liczba)


def _linie(sciezka: str) -> Iterator[str]:
    if sciezka.endswith(".zip"):
        with zipfile.ZipFile(sciezka) as zf:
            nazwa = next(n for n in zf.namelist() if n.endswith(".sql"))
            with io.TextIOWrapper(zf.open(nazwa), encoding="utf-8", errors="replace") as f:
                yield from f
    else:
        with open(sciezka, encoding="utf-8", errors="replace") as f:
            yield from f


def _definicja(komentarz: str | None) -> str:
    m = _DEF.search(komentarz or "")
    return m.group(1).strip() if m else ""


def wyciag(sciezka: str) -> tuple[Synsety, Krawedzie]:
    jednostki: dict[str, tuple[str, str]] = {}  # id → (lemat, definicja)
    definicje: dict[str, str] = {}
    czlonkowie: dict[str, list[tuple[int, str]]] = defaultdict(list)
    relacje: list[tuple[str, str]] = []
    for linia in _linie(sciezka):
        if not linia.startswith("INSERT INTO `"):
            continue
        tabela = linia[13:linia.index("`", 13)]
        if tabela not in TABELE:
            continue
        for w in wiersze_insert(linia):
            if tabela == "lexicalunit":
                if w[3] == POS_RZECZOWNIK_PL:
                    jednostki[w[0]] = (w[1], _definicja(w[7]))
            elif tabela == "synset":
                definicje[w[0]] = (w[2] or "").strip()
            elif tabela == "unitandsynset":
                czlonkowie[w[1]].append((int(w[2]), w[0]))
            elif w[2] in RELACJE and w[3] == "1":
                relacje.append((w[0], w[1]))

    synsety: Synsety = {}
    for sid, lista in czlonkowie.items():
        lista = [(nr, lu) for nr, lu in sorted(lista) if lu in jednostki]
        if not lista:
            continue
        opis = jednostki[lista[0][1]][1]
        if opis in ("", "."):
            opis = definicje.get(sid, "")
        if opis.lower() in ("brak danych", "."):
            opis = ""
        synsety[int(sid)] = (opis, [jednostki[lu][0] for _, lu in lista])
    krawedzie = {(int(a), int(b)) for a, b in relacje if int(a) in synsety and int(b) in synsety}
    return synsety, krawedzie


def _czysc(s: str) -> str:
    return s.replace("\t", " ").replace("\n", " ").replace("|", "/")


def zapisz(synsety: Synsety, krawedzie: Krawedzie, sciezka: str) -> None:
    with gzip.open(sciezka, "wt", encoding="utf-8", newline="\n") as f:
        for sid in sorted(synsety):
            opis, lematy = synsety[sid]
            f.write(f"S\t{sid}\t{_czysc(opis)}\t{'|'.join(_czysc(l) for l in lematy)}\n")
        for a, b in sorted(krawedzie):
            f.write(f"R\t{a}\t{b}\n")


def wczytaj(sciezka: str) -> tuple[Synsety, Krawedzie]:
    synsety: Synsety = {}
    krawedzie: Krawedzie = set()
    with gzip.open(sciezka, "rt", encoding="utf-8") as f:
        for linia in f:
            kol = linia.rstrip("\n").split("\t")
            if kol[0] == "S":
                synsety[int(kol[1])] = (kol[2], kol[3].split("|"))
            elif kol[0] == "R":
                krawedzie.add((int(kol[1]), int(kol[2])))
    return synsety, krawedzie


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("zrodlo", help="archiwum .zip albo plik .sql Słowosieci")
    ap.add_argument("--wyjscie", default="zrodla/slowosiec.tsv.gz")
    a = ap.parse_args()
    synsety, krawedzie = wyciag(a.zrodlo)
    zapisz(synsety, krawedzie, a.wyjscie)
    print(f"synsety: {len(synsety)}, krawędzie: {len(krawedzie)} → {a.wyjscie}")


if __name__ == "__main__":
    main()
