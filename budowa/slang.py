"""Slang: hasła z Miejskiego Słownika Slangu (miejski.pl) — tylko same hasła, bez definicji.

Jednorazowo:  python -X utf8 -m budowa.slang   → zrodla/slang_miejski.txt (commitowany).
Grzecznie: strony list alfabetycznych (dozwolone w robots.txt), 1 zapytanie na sekundę.
"""
from __future__ import annotations

import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

BAZA = "https://www.miejski.pl"
LITERY = ["0-9"] + list("abcdefghijklmnopqrstuvwxyz") + ["inne"]
_HREF = re.compile(r'href="/slowo-([^"#]+)')
_TOKEN = re.compile(r"^[a-ząćęłńóśźż]+$")


def parsuj_liste(html: str) -> list[str]:
    out = []
    for kod in _HREF.findall(html):
        haslo = urllib.parse.unquote_plus(kod).strip()
        if haslo and haslo not in out:
            out.append(haslo)
    return out


def filtruj_haslo(haslo: str) -> str | None:
    h = " ".join(haslo.lower().split())
    tokeny = h.split(" ")
    if not 1 <= len(tokeny) <= 3 or not 3 <= len(h) <= 30:
        return None
    if not all(_TOKEN.match(t) for t in tokeny):
        return None
    if not re.search(r"[aąeęioóuy]", h):
        return None
    return h


def _pobierz(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "rymownik-build (hobby rhyme finder)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def pobierz_miejski(wyjscie: str, opoznienie: float = 1.0) -> int:
    hasla: set[str] = set()
    for litera in LITERY:
        strona = 0
        while True:
            try:
                html = _pobierz(f"{BAZA}/{litera}-{strona}.html")
            except Exception as e:  # noqa: BLE001
                print(f"{litera}-{strona}: {e}", file=sys.stderr)
                break
            lista = parsuj_liste(html)
            if not lista:
                break
            hasla.update(h for h in map(filtruj_haslo, lista) if h)
            strona += 1
            time.sleep(opoznienie)
        print(f"{litera}: {strona} stron, razem {len(hasla)}", file=sys.stderr, flush=True)
    with open(wyjscie, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# Hasła z Miejskiego Słownika Slangu (miejski.pl), pobrane {time.strftime('%Y-%m-%d')}.\n")
        f.write("# Tylko hasła (bez definicji), 1–3 słowa. Użycie za zgodą Kuby; serwis nie podaje licencji.\n")
        for h in sorted(hasla):
            f.write(h + "\n")
    return len(hasla)


if __name__ == "__main__":
    cel = Path(__file__).resolve().parent.parent / "zrodla" / "slang_miejski.txt"
    print(pobierz_miejski(str(cel)), "haseł →", cel)
