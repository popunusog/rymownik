"""Oceny kumpla (👍/👎) z plików zrodla/oceny/*.json → site/dane/oceny.json dla wszystkich.

Bilans na tekst: ≤ −2 → ukryty (null), −1 → −1000, +n → +200·n. Ten sam rekord z kilku eksportów liczy się raz.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict

PODBICIE = 200
SPYCHANIE = -1000


def agreguj(pliki: list[str]) -> dict[str, int | None]:
    rekordy: set[tuple[str, str, int]] = set()
    for plik in pliki:
        try:
            with open(plik, encoding="utf-8") as f:
                dane = json.load(f)
            for o in dane["oceny"]:
                ocena = int(o["ocena"])
                if ocena in (1, -1):
                    rekordy.add((str(o["tekst"]).lower(), str(o.get("data", "")), ocena))
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"Pomijam {plik}: {e}", file=sys.stderr)
    bilans: dict[str, int] = defaultdict(int)
    for tekst, _, ocena in rekordy:
        bilans[tekst] += ocena
    wynik: dict[str, int | None] = {}
    for tekst, n in sorted(bilans.items()):
        if n <= -2:
            wynik[tekst] = None
        elif n == -1:
            wynik[tekst] = SPYCHANIE
        elif n > 0:
            wynik[tekst] = PODBICIE * n
    return wynik
