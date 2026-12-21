"""Indeks wzorzec → słowa: punktacja, deduplikacja, podział na shardy, pula częstych słów.

Formaty plików opisuje sekcja "Data Contracts" w docs/superpowers/plans/2026-12-20-rymownik.md.
"""
from __future__ import annotations

import json
import math
import os
import shutil
from collections import defaultdict
from datetime import date
from typing import Iterable

from .samogloski import samogloski

FLAGA_NIEPEWNA = 4
MAKS_KLUCZ = 8
KARA_NIEPEWNA = 100


def czestosci_wordfreq(jezyk: str) -> dict[str, float]:
    """Słownik: słowo (małe litery) → częstość w skali Zipfa (0–8)."""
    from wordfreq import get_frequency_dict

    return {s: math.log10(f) + 9 for s, f in get_frequency_dict(jezyk).items() if f > 0}


def wynik_zipf(zipf: float) -> int:
    return max(0, round(zipf * 100))


def _scal(stare: tuple[int, int] | None, nowe: tuple[int, int]) -> tuple[int, int]:
    if stare is None:
        return nowe
    niepewna = stare[1] & nowe[1] & FLAGA_NIEPEWNA  # niepewna tylko, gdy oba źródła niepewne
    flagi = ((stare[1] | nowe[1]) & ~FLAGA_NIEPEWNA) | niepewna
    return max(stare[0], nowe[0]), flagi


def zbuduj_indeks(
    wpisy: Iterable[tuple[str, int]],
    jezyk: str,
    wyjatki,
    czestosci: dict[str, float] | None = None,
    warianty_fn=None,
) -> dict[str, dict[str, tuple[int, int]]]:
    """wzorzec → {tekst → (wynik, flagi)}. Ten sam tekst: max wyniku, OR flag."""
    if czestosci is None:
        czestosci = czestosci_wordfreq(jezyk)
    if warianty_fn is None:
        warianty_fn = lambda t: samogloski(t, wyjatki)  # noqa: E731
    indeks: dict[str, dict[str, tuple[int, int]]] = defaultdict(dict)
    for tekst, flagi in wpisy:
        warianty = warianty_fn(tekst)
        if not warianty:
            continue
        baza = wynik_zipf(czestosci.get(tekst.lower(), 0.0))
        for nr, wz in enumerate(warianty):
            if nr == 0:
                nowe = (baza, flagi)
            else:
                nowe = (max(0, baza - KARA_NIEPEWNA), flagi | FLAGA_NIEPEWNA)
            kubel = indeks[wz]
            kubel[tekst] = _scal(kubel.get(tekst), nowe)
    return indeks


def _posortowane(kubel: dict[str, tuple[int, int]]) -> list[list]:
    pozycje = sorted(kubel.items(), key=lambda kv: (-kv[1][0], len(kv[0]), kv[0]))
    return [[t, w, f] for t, (w, f) in pozycje]


def kluczyk(wzorzec: str, klucze, rodzaj: str) -> str | None:
    """Najdłuższy klucz z manifestu będący prefiksem (p) lub sufiksem (k) wzorca."""
    zbior = klucze if isinstance(klucze, set) else set(klucze)
    for n in range(min(len(wzorzec), MAKS_KLUCZ), 0, -1):
        k = wzorzec[:n] if rodzaj == "p" else wzorzec[-n:]
        if k in zbior:
            return k
    return None


def _podziel(rozmiary: dict[str, int], rodzaj: str, limit: int) -> dict[str, list[str]]:
    def kawalek(w: str, n: int) -> str:
        return w[:n] if rodzaj == "p" else w[-n:]

    grupy: dict[str, list[str]] = defaultdict(list)
    for w in rozmiary:
        grupy[kawalek(w, 3)].append(w)
    wynik: dict[str, list[str]] = {}
    stos = list(grupy.items())
    while stos:
        k, ws = stos.pop()
        dluzsze = [w for w in ws if len(w) > len(k)]
        if sum(rozmiary[w] for w in ws) > limit and len(k) < MAKS_KLUCZ and dluzsze:
            wynik[k] = [w for w in ws if len(w) == len(k)]
            dzieci: dict[str, list[str]] = defaultdict(list)
            for w in dluzsze:
                dzieci[kawalek(w, len(k) + 1)].append(w)
            stos.extend(dzieci.items())
        else:
            wynik[k] = ws
    return wynik


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


FLAGA_RAP = 128


def zapisz_shardy(indeks, katalog: str, limit_bajtow: int = 4_000_000, podpisy: dict[str, str] | None = None) -> dict:
    """indeks: jeden indeks albo lista indeksów (np. PL i EN) — ten sam tekst z różnych list zostaje osobno.
    podpisy: tekst (małe litery) → „Raper – Utwór”; dopisywany jako 4. element wpisów z flagą rapu."""
    indeksy = indeks if isinstance(indeks, list) else [indeks]
    zebrane: dict[str, list[list]] = defaultdict(list)
    for ind in indeksy:
        for wz, kubel in ind.items():
            if kubel:
                for e in _posortowane(kubel):
                    if podpisy and e[2] & FLAGA_RAP and e[0].lower() in podpisy:
                        e.append(podpisy[e[0].lower()])
                    zebrane[wz].append(e)
    listy = {wz: sorted(lst, key=lambda e: (-e[1], len(e[0]), e[0])) for wz, lst in zebrane.items()}
    rozmiary = {wz: len(_json({wz: lst}).encode("utf-8")) for wz, lst in listy.items()}
    manifest = {"wersja": date.today().isoformat()}
    for rodzaj in ("p", "k"):
        podkatalog = os.path.join(katalog, rodzaj)
        shutil.rmtree(podkatalog, ignore_errors=True)
        os.makedirs(podkatalog)
        podzial = _podziel(rozmiary, rodzaj, limit_bajtow)
        for klucz, wzorce in podzial.items():
            tresc = {wz: listy[wz] for wz in sorted(wzorce)}
            with open(os.path.join(podkatalog, f"{klucz}.json"), "w", encoding="utf-8") as f:
                f.write(_json(tresc))
        manifest[rodzaj] = sorted(podzial)
    return manifest


def zapisz_pule(indeks, sciezka: str, n: int = 60000, bez_flag: int = 1 | 4 | 8 | 16 | 32) -> None:
    """Pula do kombinacji: tylko zwykłe słowa pisane małymi literami (bez nazw, skrótów, wariantów)."""
    kandydaci = [
        (w, t, wz)
        for wz, kubel in indeks.items()
        for t, (w, f) in kubel.items()
        if not f & bez_flag and w > 0 and t == t.lower()
    ]
    kandydaci.sort(key=lambda x: (-x[0], len(x[1]), x[1]))
    pula: dict[str, list] = defaultdict(list)
    for w, t, wz in kandydaci[:n]:
        pula[wz].append([t, w])
    with open(sciezka, "w", encoding="utf-8") as f:
        f.write(_json(pula))


def indeks_z_wynikami(wpisy) -> dict[str, dict[str, tuple[int, int]]]:
    """Wpisy (tekst, flagi, wynik, warianty) z gotowym wynikiem — nazwy zagraniczne, frazy."""
    indeks: dict[str, dict[str, tuple[int, int]]] = defaultdict(dict)
    for tekst, flagi, wynik, warianty in wpisy:
        for nr, wz in enumerate(warianty):
            nowe = (wynik, flagi) if nr == 0 else (max(0, wynik - KARA_NIEPEWNA), flagi | FLAGA_NIEPEWNA)
            stare = indeks[wz].get(tekst)
            if stare is None or nowe[0] > stare[0]:
                indeks[wz][tekst] = nowe
    return indeks
