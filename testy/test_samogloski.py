import json
from pathlib import Path

import pytest

from budowa.samogloski import samogloski, wczytaj_wyjatki

KORZEN = Path(__file__).resolve().parent.parent
WEKTORY = json.loads((KORZEN / "testy" / "wektory_samogloski.json").read_text(encoding="utf-8"))
WYJATKI = wczytaj_wyjatki(str(KORZEN / "zrodla" / "wyjatki.txt"))


@pytest.mark.parametrize("tekst,oczekiwane", WEKTORY, ids=[w[0] for w in WEKTORY])
def test_wektory(tekst, oczekiwane):
    assert samogloski(tekst, WYJATKI) == oczekiwane


def test_wyjatek_calego_slowa_wygrywa_z_prefiksem(tmp_path):
    plik = tmp_path / "w.txt"
    plik.write_text("bio* = i o\nbiologia = o o a\n", encoding="utf-8")
    assert samogloski("biologia", wczytaj_wyjatki(str(plik))) == ["ooa"]


def test_dluzszy_prefiks_wygrywa(tmp_path):
    plik = tmp_path / "w.txt"
    plik.write_text("bio* = i o\nbiodr* = o\n", encoding="utf-8")
    assert samogloski("biodrem", wczytaj_wyjatki(str(plik))) == ["oe"]


def test_wiele_wariantow_z_pliku(tmp_path):
    plik = tmp_path / "w.txt"
    plik.write_text("# komentarz\nzeus = e u | e\n", encoding="utf-8")
    assert samogloski("Zeus", wczytaj_wyjatki(str(plik))) == ["eu", "e"]


def test_bez_wyjatkow_dziala():
    assert samogloski("alokujące") == ["aouoe"]
