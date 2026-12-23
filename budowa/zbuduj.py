"""Budowanie danych strony: python -m budowa.zbuduj --wyjscie site/dane [--mini]"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import shutil
import time
from collections import defaultdict
from pathlib import Path

from . import angielski, frazy, kategorie, oceny, rap, slowosiec, wikidata, zrodla
from .indeks import indeks_z_wynikami
from .indeks import czestosci_wordfreq, wynik_zipf, zapisz_pule, zapisz_shardy, zbuduj_indeks
from .samogloski import samogloski, wczytaj_wyjatki

KORZEN = Path(__file__).resolve().parent.parent
ZRODLA = KORZEN / "zrodla"
FIX = KORZEN / "testy" / "fixtures"


def _zapisz_json(sciezka: Path, obj) -> None:
    sciezka.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _slang_miejski(mini: bool):
    plik = FIX / "slang_miejski_mini.txt" if mini else ZRODLA / "slang_miejski.txt"
    if plik.exists():
        yield from zrodla.wpisy_listy(str(plik), zrodla.FLAGA_SLANG)


MIN_ZIPF_POMIN = 4.0  # od tej częstości słowo, które jest też nie-rzeczownikiem, wypada z kategorii


def _kategorie(out: Path, sgjp: str, odm: str, czestosci: dict, mini: bool) -> None:
    if mini:
        synsety, krawedzie = slowosiec.wyciag(str(FIX / "slowosiec_mini.sql"))
    else:
        synsety, krawedzie = slowosiec.wczytaj(str(ZRODLA / "slowosiec.tsv.gz"))
    lematy = {l for _, ls in synsety.values() for l in ls}
    formy, mnoga = zrodla.odmiany_sgjp(sgjp, lematy)
    for lemat, f in zrodla.odmiany_odm(odm, lematy).items():
        formy.setdefault(lemat, f)
    czeste = {w for w, z in czestosci.items() if z >= MIN_ZIPF_POMIN}
    pomin = zrodla.formy_nie_rzeczownika(sgjp, czeste)
    staty = kategorie.zapisz_kategorie(synsety, krawedzie, formy, mnoga, czestosci, str(out), pomin=pomin)
    print(f"kategorie: {staty['kategorie']} kategorii, {staty['wzory']} wzorów odmiany, "
          f"{staty['bajty'] / 1e6:.0f} MB", flush=True)


def zbuduj(wyjscie: str, mini: bool = False, cache: str | None = None) -> dict:
    t0 = time.time()
    out = Path(wyjscie)
    out.mkdir(parents=True, exist_ok=True)
    wyjatki = wczytaj_wyjatki(str(ZRODLA / "wyjatki.txt"))
    cache = cache or str(KORZEN / "budowa" / "cache")
    if mini:
        sgjp, odm = str(FIX / "sgjp_mini.tab"), str(FIX / "odm_mini.txt")
    else:
        url_sgjp, url_odm = zrodla.aktualne_url()
        print(f"słowniki: {url_sgjp} , {url_odm}", flush=True)
        sgjp, odm = zrodla.pobierz(url_sgjp, cache), zrodla.pobierz(url_odm, cache)
        for stary in Path(cache).iterdir():  # starsze wydania nie zapychają pamięci Actions
            if stary.is_file() and str(stary) not in (sgjp, odm):
                stary.unlink()
    czestosci = czestosci_wordfreq("pl")
    wpisy = itertools.chain(
        zrodla.wpisy_sgjp(sgjp),
        zrodla.wpisy_odm(odm),
        zrodla.wpisy_listy(str(ZRODLA / "slang.txt"), zrodla.FLAGA_SLANG),
        _slang_miejski(mini),
        zrodla.wpisy_listy(str(ZRODLA / "krotkie.txt"), 0),
    )
    indeks = zbuduj_indeks(wpisy, "pl", wyjatki, czestosci=czestosci)
    print(f"indeks: {len(indeks)} wzorców, {time.time() - t0:.0f} s", flush=True)

    cmu = angielski.wczytaj_cmu()
    respell = angielski.wczytaj_respell(str(ZRODLA / "wymowa_nazw.txt"))
    wpisy_en = list(angielski.wpisy_angielskie(2000 if mini else 30000))
    wpisy_en += [(s, angielski.FLAGA_EN) for s in respell]
    indeks_en = zbuduj_indeks(
        wpisy_en, "en", None, czestosci=czestosci_wordfreq("en"),
        warianty_fn=lambda t: angielski.samogloski_en(t, cmu, respell),
    )
    print(f"angielski: {len(wpisy_en)} słów", flush=True)

    nazwy = FIX / "nazwy_mini.tsv" if mini else ZRODLA / "nazwy_zagraniczne.tsv"
    indeks_zagr = wikidata.indeks_zagraniczny(wikidata.wpisy_zagraniczne(str(nazwy), cmu, respell))
    print(f"nazwy zagraniczne: {sum(len(k) for k in indeks_zagr.values())} wpisów", flush=True)

    plik_fraz = FIX / "frazy_mini.tsv" if mini else ZRODLA / "frazy.tsv.gz"
    indeks_fraz = {}
    if plik_fraz.exists():
        indeks_fraz = indeks_z_wynikami(
            (t, f, w, samogloski(t, wyjatki)) for t, f, w in frazy.wpisy_fraz(str(plik_fraz))
        )
        print(f"frazy: {sum(len(k) for k in indeks_fraz.values())} wpisów", flush=True)
    else:
        print("frazy: brak pliku zrodla/frazy.tsv.gz — pomijam", flush=True)

    staty_rap = rap.wczytaj(str(FIX / "rap_mini.tsv" if mini else ZRODLA / "rap.tsv.gz"))
    indeks_rap = indeks_z_wynikami(
        (t, frazy.FLAGA_FRAZA, round(math.log10(n + 1) * 100), samogloski(t, wyjatki))
        for t, n in rap.frazy_rapowe(staty_rap)
    )
    indeksy = [indeks, indeks_en, indeks_zagr, indeks_fraz, indeks_rap]
    rap.wzbogac(indeksy, staty_rap)
    print(f"rap: {len(staty_rap)} słów i fraz", flush=True)

    podpisy = {t: r.podpis for t, r in staty_rap.items()}
    manifest = zapisz_shardy(indeksy, str(out), podpisy=podpisy)
    manifest["en"] = True
    zapisz_pule(indeks, str(out / "pula.json"))
    zapisz_pule(indeks_en, str(out / "pula_en.json"), n=8000, bez_flag=4 | 32)
    del indeks, indeks_en, indeks_zagr, indeks_fraz, indeks_rap, indeksy  # pamięć na kategorie
    _kategorie(out, sgjp, odm, czestosci, mini)
    manifest["kategorie"] = True
    _zapisz_json(out / "en_wymowa.json", {s: angielski.warianty_slowa(s, cmu, respell)[0] for s, _ in wpisy_en})

    krotkie: dict[str, list] = defaultdict(list)
    for forma, _ in zrodla.wpisy_listy(str(ZRODLA / "krotkie.txt"), 0):
        for wz in samogloski(forma, wyjatki)[:1]:
            krotkie[wz].append([forma, wynik_zipf(czestosci.get(forma.lower(), 0.0))])
    for lst in krotkie.values():
        lst.sort(key=lambda x: (-x[1], x[0]))
    _zapisz_json(out / "krotkie.json", krotkie)

    pliki_ocen = sorted(str(p) for p in (ZRODLA / "oceny").glob("*.json"))
    _zapisz_json(out / "oceny.json", oceny.agreguj(pliki_ocen))
    print(f"oceny: {len(pliki_ocen)} plików", flush=True)
    shutil.copyfile(ZRODLA / "wyjatki.txt", out / "wyjatki.txt")
    _zapisz_json(out / "manifest.json", manifest)
    print(f"gotowe: {time.time() - t0:.0f} s", flush=True)
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wyjscie", required=True)
    ap.add_argument("--mini", action="store_true")
    ap.add_argument("--cache")
    a = ap.parse_args()
    zbuduj(a.wyjscie, mini=a.mini, cache=a.cache)


if __name__ == "__main__":
    main()
