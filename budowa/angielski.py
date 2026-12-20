"""Angielskie słowa → samogłoski tak, jak słyszy je polski raper (wymowa z CMUdict).

"I know you woman" → a-o-u-o-e. Niejednoznaczne dźwięki dają kilka wariantów (pierwszy = podstawowy).
"""
from __future__ import annotations

import itertools
import re
import unicodedata
from typing import Iterator

from .samogloski import parsuj_wyjatki, samogloski

# ARPAbet → samogłoska polska (pierwsza = podstawowa, reszta = warianty niepewne).
MAPA = {
    "AY": ["a"], "OW": ["o"], "UW": ["u"], "UH": ["u", "o"], "IY": ["i"], "IH": ["i", "y"],
    "EH": ["e"], "AE": ["e", "a"], "ER": ["e"], "EY": ["e"], "AW": ["a"], "AA": ["a", "o"],
    "AO": ["o"], "OY": ["o"],
    "AH1": ["a"], "AH2": ["a"], "AH0": ["e", "a"],
}
FLAGA_EN = 16
LIMIT = 8


def wczytaj_cmu() -> dict[str, list[list[str]]]:
    import cmudict

    return cmudict.dict()


def wczytaj_respell(sciezka: str) -> dict[str, list[str]]:
    with open(sciezka, encoding="utf-8") as f:
        return parsuj_wyjatki(f.read()).slowa


def _fonemy_na_opcje(fonemy: list[str]) -> list[list[str]]:
    opcje = []
    for f in fonemy:
        if not f[-1].isdigit():
            continue
        baza = f[:-1]
        opcje.append(MAPA.get(f if baza == "AH" else baza, MAPA.get(baza, ["e"])))
    return opcje


def warianty_slowa(slowo: str, cmu, respell) -> tuple[list[str], bool]:
    """(warianty, znane). Nieznane słowo czytamy polskimi regułami."""
    s = slowo.lower()
    if s in respell:
        return list(respell[s]), True
    if s in cmu:
        opcje = _fonemy_na_opcje(cmu[s][0])
        out = []
        for k in itertools.product(*opcje):
            w = "".join(k)
            if w not in out:
                out.append(w)
            if len(out) >= LIMIT:
                break
        return out, True
    return samogloski(s), False


def samogloski_en(tekst: str, cmu, respell) -> list[str]:
    wynik = [""]
    for tok in re.split(r"[\s\-]+", tekst):
        tok = re.sub(r"[^A-Za-z']", "", unicodedata.normalize("NFKD", tok))
        if not tok:
            continue
        warianty = [w for w in warianty_slowa(tok, cmu, respell)[0] if w]
        if not warianty:
            continue
        nowe = []
        for a in wynik:
            for b in warianty:
                if a + b not in nowe:
                    nowe.append(a + b)
        wynik = nowe[:LIMIT]
    return [] if wynik == [""] else wynik


def wpisy_angielskie(n: int = 30000) -> Iterator[tuple[str, int]]:
    from wordfreq import top_n_list

    for slowo in top_n_list("en", n):
        if re.fullmatch(r"[a-z]+(?:'[a-z]+)?", slowo) and (len(slowo) > 1 or slowo in ("a", "i")):
            yield slowo, FLAGA_EN
