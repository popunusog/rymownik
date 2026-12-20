"""Zamiana polskiego tekstu na sekwencję samogłosek w sylabach (np. "alokujące" -> "aouoe").

Reguły opisane w docs/2026-12-20-rymownik-design.md, §5.1. Port 1:1 w site/js/samogloski.js —
obie wersje muszą przechodzić testy z testy/wektory_samogloski.json.
"""
from __future__ import annotations

import itertools
import re
import unicodedata
from dataclasses import dataclass, field

SAMOGLOSKI = set("aąeęioóuy")
MAPA = {"ó": "u", "ą": "o", "ę": "e"}
LITERY = {
    "A": "a", "B": "e", "C": "e", "D": "e", "E": "e", "F": "e", "G": "e", "H": "a", "I": "i",
    "J": "o", "K": "a", "L": "e", "Ł": "e", "M": "e", "N": "e", "O": "o", "P": "e", "R": "e",
    "S": "e", "T": "e", "U": "u", "W": "u", "X": "i", "Y": "ie", "Z": "e",
}
PRZEDROSTKI_U = ("na", "za", "prze", "nie")
ZMIEKCZENIE_WARIANT = set("rldt")
LIMIT_WARIANTOW = 8


@dataclass
class Wyjatki:
    slowa: dict[str, list[str]] = field(default_factory=dict)
    prefiksy: list[tuple[str, list[str]]] = field(default_factory=list)  # najdłuższe pierwsze


def parsuj_wyjatki(tresc: str) -> Wyjatki:
    w = Wyjatki()
    for linia in tresc.splitlines():
        linia = linia.split("#", 1)[0].strip()
        if "=" not in linia:
            continue
        klucz, warianty = (s.strip() for s in linia.split("=", 1))
        lista = ["".join(v.split()) for v in warianty.split("|")]
        klucz = unicodedata.normalize("NFC", klucz.lower())
        if klucz.endswith("*"):
            w.prefiksy.append((klucz[:-1], lista))
        else:
            w.slowa[klucz] = lista
    w.prefiksy.sort(key=lambda p: -len(p[0]))
    return w


def wczytaj_wyjatki(sciezka: str) -> Wyjatki:
    with open(sciezka, encoding="utf-8") as f:
        return parsuj_wyjatki(f.read())


def _unikalne(seq, limit=None):
    out = []
    for s in seq:
        if s not in out:
            out.append(s)
            if limit and len(out) >= limit:
                break
    return out


def _reguly(w: str, start: int = 0) -> list[str]:
    """Samogłoski słowa w (małe litery) od pozycji start; kontekst przed start jest brany pod uwagę."""
    wybory: list[list[str]] = []
    n = len(w)
    for i in range(start, n):
        c = w[i]
        if c not in SAMOGLOSKI:
            continue
        poprz = w[i - 1] if i > 0 else ""
        nast = w[i + 1] if i + 1 < n else ""
        if c == "i" and poprz and poprz not in SAMOGLOSKI and nast in SAMOGLOSKI:
            if poprz in ZMIEKCZENIE_WARIANT and nast != "i":
                wybory.append(["", "i"])
            continue
        if c == "u" and poprz in ("a", "e"):
            if w[:i] in PRZEDROSTKI_U:
                wybory.append(["u"])
            elif poprz == "a":
                pass
            elif w[i + 1:] == "m" or w[i + 1:i + 3] == "sz":
                wybory.append(["u"])
            elif i - 1 == 0:
                pass
            else:
                wybory.append(["", "u"])
            continue
        wybory.append([MAPA.get(c, c)])
    return _unikalne("".join(k) for k in itertools.product(*wybory))


def _token(tok: str, wyjatki: Wyjatki | None) -> list[str]:
    litery = "".join(c for c in unicodedata.normalize("NFC", tok) if c.isalpha())
    if not litery:
        return []
    if litery.isupper() and 2 <= len(litery) <= 5:
        return ["".join(LITERY.get(c) or "".join(_reguly(c.lower())[:1]) for c in litery)]
    w = litery.lower()
    if wyjatki:
        if w in wyjatki.slowa:
            return list(wyjatki.slowa[w])
        for prefiks, warianty in wyjatki.prefiksy:
            if w.startswith(prefiks):
                reszta = _reguly(w, len(prefiks))
                return _unikalne(p + r for p in warianty for r in reszta)
    return _reguly(w)


def samogloski(tekst: str, wyjatki: Wyjatki | None = None) -> list[str]:
    wynik = [""]
    for tok in re.split(r"[\s\-]+", tekst):
        warianty = [v for v in _token(tok, wyjatki) if v]
        if not warianty:
            continue
        wynik = _unikalne((a + b for a in wynik for b in warianty), LIMIT_WARIANTOW)
    return [] if wynik == [""] else wynik
