"""Kategorie słów ze Słowosieci: poddrzewa znaczeń, wzory odmiany, pliki dla strony (site/dane/kategorie)."""
from __future__ import annotations

import json
import os
import shutil
from collections import defaultdict

Wzor = tuple[int, tuple[str, ...]]


def wzor(lemat: str, formy: set[str]) -> Wzor:
    """(ile znaków uciąć z końca lematu, końcówki) — z nich odtwarza się wszystkie formy."""
    przedrostek = os.path.commonprefix([lemat, *formy])
    return len(lemat) - len(przedrostek), tuple(sorted(f[len(przedrostek):] for f in formy))


def formy_z_wzoru(lemat: str, wz: Wzor) -> set[str]:
    rdzen = lemat[: len(lemat) - wz[0]]
    return {rdzen + k for k in wz[1]}


MIN_LEMATOW = 3
# Krawędzie Słowosieci odcinane przy liczeniu kategorii: człowiek (gatunek Homo) → hominid wciągał
# całą ludzkość (mama, ksiądz, ktoś…) do „zwierzę” i „ssak”.
ODCIETE_KRAWEDZIE = {(10785, 78303)}
MAKS_OPIS = 70
ILE_PRZYKLADOW = 3


def krotki_opis(opis: str) -> str:
    return opis if len(opis) <= MAKS_OPIS else opis[: MAKS_OPIS - 1] + "…"


def _dzieci(krawedzie) -> dict[int, list[int]]:
    dzieci: dict[int, list[int]] = {}
    for szczegolowy, ogolny in sorted(krawedzie):
        dzieci.setdefault(ogolny, []).append(szczegolowy)
    return dzieci


def _poddrzewa(synsety, dzieci) -> dict[int, frozenset[str]]:
    """Synset → wszystkie lematy jego i znaczeń szczegółowszych (z pamięcią, cykle pomijane)."""
    wynik: dict[int, frozenset[str]] = {}
    for start in synsety:
        if start in wynik:
            continue
        stos = [(start, iter(dzieci.get(start, ())))]
        w_toku = {start}
        while stos:
            sid, it = stos[-1]
            nastepny = next((d for d in it if d not in wynik and d not in w_toku), None)
            if nastepny is not None:
                w_toku.add(nastepny)
                stos.append((nastepny, iter(dzieci.get(nastepny, ()))))
                continue
            stos.pop()
            w_toku.discard(sid)
            zbior = set(synsety[sid][1])
            for d in dzieci.get(sid, ()):
                zbior |= wynik.get(d, frozenset())
            wynik[sid] = frozenset(zbior)
    return wynik


def _przyklady(lemat: str, podkategorie: list[str], wszystkie, czestosci) -> list[str]:
    """Do 3 słów: najpierw największe bezpośrednie podkategorie (ssak przed „małe” pod „zwierzę” — sama częstość
    wyciąga zbitki z częstymi słowami), potem najczęstsze z całego poddrzewa (w tym synonimy)."""
    wynik = [l for l in dict.fromkeys(podkategorie) if l.lower() != lemat.lower()][:ILE_PRZYKLADOW]
    reszta = sorted((l for l in wszystkie if " " not in l and l.lower() != lemat.lower() and l not in wynik),
                    key=lambda l: (-czestosci.get(l.lower(), 0.0), l))
    return wynik + reszta[: ILE_PRZYKLADOW - len(wynik)]


def _podkategorie(sid: int, synsety, dzieci, poddrzewa, czestosci) -> list[str]:
    """Najczęstszy jednowyrazowy lemat każdej bezpośredniej podkategorii, od największej podkategorii."""
    wynik = []
    for d in sorted(dzieci.get(sid, ()), key=lambda d: -len(poddrzewa[d])):
        jedno = [l for l in synsety[d][1] if " " not in l]
        if jedno:
            wynik.append((len(poddrzewa[d]), max(jedno, key=lambda l: (czestosci.get(l.lower(), 0.0), -len(l)))))
    wynik.sort(key=lambda x: (-x[0], -czestosci.get(x[1].lower(), 0.0), x[1]))
    return [l for _, l in wynik]


MIN_ZIPF_SKROTU = 3.0


def _skroty_do_nadrzednych(synsety, krawedzie, wpisy_kategorii, mnoga, czestosci) -> dict[str, list[list]]:
    """Częste słowo w znaczeniu, które samo nie jest kategorią („ciuch”, „wódka”), podpowiada najbliższe
    kategorie nadrzędne. Zwraca klucz → wpisy (na stronie idą po własnych kategoriach słowa)."""
    skroty: dict[str, list[list]] = defaultdict(list)
    rodzice: dict[int, list[int]] = {}
    for szczegolowy, ogolny in sorted(krawedzie):
        rodzice.setdefault(szczegolowy, []).append(ogolny)
    for sid, (_, wlasne) in synsety.items():
        if sid in wpisy_kategorii:
            continue
        lematy = [l for l in wlasne
                  if max(czestosci.get(f.lower(), 0.0) for f in {l, *mnoga.get(l, ())}) >= MIN_ZIPF_SKROTU]
        if not lematy:
            continue
        cele: list[int] = []
        poziom, widziane = rodzice.get(sid, []), {sid}
        while poziom and not cele:
            cele = [r for r in poziom if r in wpisy_kategorii]
            widziane.update(poziom)
            poziom = [g for r in poziom for g in rodzice.get(r, []) if g not in widziane]
        for lemat in lematy:
            for klucz in {lemat.lower(), *(m.lower() for m in mnoga.get(lemat, ()))}:
                for cel in cele:
                    if all(w[0] != cel for w in skroty[klucz]):
                        skroty[klucz].append([*wpisy_kategorii[cel], 1])  # 6. pole: skrót (strona pokazuje go tylko przy pełnym słowie)
    return skroty


def _zapisz_json(sciezka: str, obj) -> int:
    tresc = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    with open(sciezka, "w", encoding="utf-8") as f:
        f.write(tresc)
    return len(tresc.encode("utf-8"))


def zapisz_kategorie(synsety, krawedzie, formy: dict[str, set[str]], mnoga: dict[str, set[str]],
                     czestosci: dict[str, float], katalog: str, pomin: set[str] = frozenset()) -> dict:
    """Pliki kategorii w <katalog>/kategorie: odmiany.json, k/<id>.json, s/<kod litery>.json.
    pomin: formy (małe litery) wyrzucane z kategorii — częste słowa o innym znaczeniu („jak”, „mam”)."""
    krawedzie = set(krawedzie) - ODCIETE_KRAWEDZIE
    kat = os.path.join(katalog, "kategorie")
    shutil.rmtree(kat, ignore_errors=True)
    os.makedirs(os.path.join(kat, "k"))
    os.makedirs(os.path.join(kat, "s"))
    dzieci = _dzieci(krawedzie)
    poddrzewa = _poddrzewa(synsety, dzieci)
    wzory: dict[Wzor, int] = {}
    nr_wzoru: dict[str, int] = {}

    def numer(lemat: str) -> int | None:
        """Numer wzoru odmiany; -1 = bez odmian; None = lemat pominięty."""
        if lemat not in nr_wzoru:
            f = {x for x in formy.get(lemat, ()) if x.lower() not in pomin}
            if lemat.lower() in pomin:
                nr_wzoru[lemat] = None
            elif not f or " " in lemat:
                nr_wzoru[lemat] = -1
            else:
                nr_wzoru[lemat] = wzory.setdefault(wzor(lemat, f | {lemat}), len(wzory))
        return nr_wzoru[lemat]

    podpowiedzi: dict[str, list[list]] = defaultdict(list)
    wpisy_kategorii: dict[int, list] = {}
    bajty = 0
    ile = 0
    for sid in sorted(synsety):
        lematy = poddrzewa[sid]
        if len(lematy) < MIN_LEMATOW:
            continue
        ile += 1
        opis, wlasne = synsety[sid]
        opis = krotki_opis(opis)
        bajty += _zapisz_json(os.path.join(kat, "k", f"{sid}.json"),
                              {"n": wlasne[0], "o": opis,
                               "l": [[l, n] for l in sorted(lematy) if (n := numer(l)) is not None]})
        podkat = [l for l in _podkategorie(sid, synsety, dzieci, poddrzewa, czestosci) if l.lower() not in pomin]
        dobre = [l for l in lematy if l.lower() not in pomin]
        for lemat in dict.fromkeys(wlasne):
            wpis = [sid, lemat, opis, _przyklady(lemat, podkat, dobre, czestosci), len(lematy)]
            if lemat == wlasne[0]:
                wpisy_kategorii[sid] = wpis
            for klucz in {lemat.lower(), *(m.lower() for m in mnoga.get(lemat, ()))}:
                if all(w[0] != sid for w in podpowiedzi[klucz]):
                    podpowiedzi[klucz].append(wpis)
    skroty = _skroty_do_nadrzednych(synsety, krawedzie, wpisy_kategorii, mnoga, czestosci)

    wg_litery: dict[int, dict[str, list]] = defaultdict(dict)
    for klucz in podpowiedzi.keys() | skroty.keys():
        wlasne = sorted(podpowiedzi.get(klucz, []), key=lambda w: (-w[4], w[0]))
        ids = {w[0] for w in wlasne}
        dodatkowe = sorted((w for w in skroty.get(klucz, []) if w[0] not in ids), key=lambda w: (-w[4], w[0]))
        wg_litery[ord(klucz[0])][klucz] = wlasne + dodatkowe
    for kod, slownik in wg_litery.items():
        bajty += _zapisz_json(os.path.join(kat, "s", f"{kod}.json"), dict(sorted(slownik.items())))
    lista_wzorow = [None] * len(wzory)
    for wz, nr in wzory.items():
        lista_wzorow[nr] = [wz[0], list(wz[1])]
    bajty += _zapisz_json(os.path.join(kat, "odmiany.json"), lista_wzorow)
    return {"kategorie": ile, "wzory": len(wzory), "bajty": bajty}
