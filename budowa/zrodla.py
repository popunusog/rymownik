"""Pobieranie i parsowanie źródeł słów: SGJP (Morfeusz), SJP.pl odmiany, listy ręczne."""
from __future__ import annotations

import gzip
import io
import os
import re
import urllib.request
import zipfile
from typing import Iterator

SGJP_URL = "https://download.sgjp.pl/morfeusz/20261213/sgjp-20261213.tab.gz"
ODM_URL = "https://sjp.pl/sl/odmiany/sjp-odm-20261204.zip"

FLAGA_NAZWA_PL = 1
FLAGA_SLANG = 2
_DOZWOLONE = re.compile(r"^[^\W\d_]+(?:[ '\-][^\W\d_]+)*$")
_KATEGORIE_POSPOLITE = {"", "nazwa_pospolita"}


def poprawna_forma(forma: str) -> bool:
    return bool(_DOZWOLONE.match(forma))


SGJP_LISTA = "https://download.sgjp.pl/morfeusz/"
ODM_LISTA = "https://sjp.pl/sl/odmiany/"


def _html(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "rymownik-build"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def wybierz_najnowszy(html: str, wzorzec: str) -> str | None:
    daty = re.findall(wzorzec, html)
    return max(daty) if daty else None


def aktualne_url(pobierz_html=_html) -> tuple[str, str]:
    """Najnowsze wydania słowników (stare pliki znikają z serwerów); przy błędzie — przypięte stałe."""
    try:
        d = wybierz_najnowszy(pobierz_html(SGJP_LISTA), r'href="(\d{8})/?"')
        sgjp = f"{SGJP_LISTA}{d}/sgjp-{d}.tab.gz" if d else SGJP_URL
    except Exception:  # noqa: BLE001
        sgjp = SGJP_URL
    try:
        d = wybierz_najnowszy(pobierz_html(ODM_LISTA), r"sjp-odm-(\d{8})\.zip")
        odm = f"{ODM_LISTA}sjp-odm-{d}.zip" if d else ODM_URL
    except Exception:  # noqa: BLE001
        odm = ODM_URL
    return sgjp, odm


def pobierz(url: str, cache_dir: str) -> str:
    os.makedirs(cache_dir, exist_ok=True)
    sciezka = os.path.join(cache_dir, url.rsplit("/", 1)[-1])
    if not os.path.exists(sciezka):
        tmp = sciezka + ".part"
        req = urllib.request.Request(url, headers={"User-Agent": "rymownik-build"})
        with urllib.request.urlopen(req, timeout=300) as r, open(tmp, "wb") as f:
            while blok := r.read(1 << 20):
                f.write(blok)
        os.replace(tmp, sciezka)
    return sciezka


def _otworz_tekst(sciezka: str) -> io.TextIOBase:
    if sciezka.endswith(".gz"):
        return gzip.open(sciezka, "rt", encoding="utf-8", newline="")
    if sciezka.endswith(".zip"):
        zf = zipfile.ZipFile(sciezka)
        nazwa = next(n for n in zf.namelist() if n.endswith(".txt") and "README" not in n)
        return io.TextIOWrapper(zf.open(nazwa), encoding="utf-8", newline="")
    return open(sciezka, encoding="utf-8", newline="")


def wpisy_sgjp(sciezka: str) -> Iterator[tuple[str, int]]:
    with _otworz_tekst(sciezka) as f:
        for linia in f:
            if linia.startswith("#") or "\t" not in linia:
                continue
            kol = linia.rstrip("\r\n").split("\t")
            forma, lemat = kol[0], kol[1]
            kategoria = kol[3] if len(kol) > 3 else ""
            if not poprawna_forma(forma):
                continue
            nazwa = kategoria not in _KATEGORIE_POSPOLITE or lemat[:1].isupper()
            yield forma, FLAGA_NAZWA_PL if nazwa else 0


def wpisy_odm(sciezka: str) -> Iterator[tuple[str, int]]:
    with _otworz_tekst(sciezka) as f:
        for linia in f:
            formy = [s.strip() for s in linia.rstrip("\r\n").split(",")]
            if not formy or not formy[0]:
                continue
            flaga = FLAGA_NAZWA_PL if formy[0][:1].isupper() else 0
            for forma in formy:
                if forma and poprawna_forma(forma):
                    yield forma, flaga


def wpisy_listy(sciezka: str, flagi: int) -> Iterator[tuple[str, int]]:
    with open(sciezka, encoding="utf-8") as f:
        for linia in f:
            linia = linia.split("#", 1)[0].strip()
            if linia:
                yield linia, flagi


def odmiany_sgjp(sciezka: str, lematy: set[str] | None = None) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Rzeczowniki z SGJP: (lemat → formy, lemat → formy mianownika l. mnogiej). Lemat bez dopisku po „:”.
    lematy: jeśli podane, tylko te (oszczędność pamięci)."""
    formy: dict[str, set[str]] = {}
    mnoga: dict[str, set[str]] = {}
    with _otworz_tekst(sciezka) as f:
        for linia in f:
            if linia.startswith("#") or "\t" not in linia:
                continue
            kol = linia.rstrip("\r\n").split("\t")
            if len(kol) < 3 or not kol[2].startswith("subst"):
                continue
            forma, lemat = kol[0], kol[1].split(":", 1)[0]
            if not lemat or not poprawna_forma(forma) or (lematy is not None and lemat not in lematy):
                continue
            formy.setdefault(lemat, set()).add(forma)
            if ":pl:" in kol[2] and "nom" in kol[2]:
                mnoga.setdefault(lemat, set()).add(forma)
    return formy, mnoga


def odmiany_odm(sciezka: str, lematy: set[str] | None = None) -> dict[str, set[str]]:
    """Słownik odmian SJP.pl: pierwsza forma w linii → wszystkie formy z linii."""
    formy: dict[str, set[str]] = {}
    with _otworz_tekst(sciezka) as f:
        for linia in f:
            lista = [s.strip() for s in linia.rstrip("\r\n").split(",")]
            lista = [s for s in lista if s and poprawna_forma(s)]
            if lista and (lematy is None or lista[0] in lematy):
                formy.setdefault(lista[0], set()).update(lista)
    return formy


def formy_nie_rzeczownika(sciezka: str, kandydaci: set[str]) -> set[str]:
    """Które z kandydatów (małe litery) SGJP zna też jako nie-rzeczownik (czasownik, spójnik, przymiotnik…).
    Takie częste słowa („jak”, „ale”, „mam”) w kategoriach to zbitki, nie prawdziwe trafienia."""
    wynik: set[str] = set()
    with _otworz_tekst(sciezka) as f:
        for linia in f:
            if linia.startswith("#") or "\t" not in linia:
                continue
            kol = linia.rstrip("\r\n").split("\t")
            if len(kol) < 3 or kol[2].startswith(("subst", "depr")):
                continue
            forma = kol[0].lower()
            if forma in kandydaci:
                wynik.add(forma)
    return wynik
