import json
from pathlib import Path

import pytest

from budowa.angielski import samogloski_en, wczytaj_cmu, wczytaj_respell

KORZEN = Path(__file__).resolve().parent.parent
CMU = wczytaj_cmu()
RESPELL = wczytaj_respell(str(KORZEN / "zrodla" / "wymowa_nazw.txt"))
WEKTORY = json.loads((KORZEN / "testy" / "wektory_angielski.json").read_text(encoding="utf-8"))


def test_i_know_you_woman_daje_aouoe():
    assert "aouoe" in samogloski_en("I know you woman", CMU, RESPELL)


def test_slow_motion():
    assert "ooe" in samogloski_en("slow motion", CMU, RESPELL)


def test_respell_wygrywa():
    assert samogloski_en("Nike", CMU, RESPELL) == ["ai"]


def test_pierwszy_wariant_to_podstawowy():
    assert samogloski_en("money", CMU, RESPELL)[0] == "ai"


def test_nieznane_slowo_czytane_po_polsku():
    assert samogloski_en("zzqoq", CMU, RESPELL) == ["o"]


@pytest.mark.parametrize("tekst,oczekiwane", WEKTORY, ids=[w[0] for w in WEKTORY])
def test_wektory(tekst, oczekiwane):
    assert samogloski_en(tekst, CMU, RESPELL) == oczekiwane


def test_woman_po_polsku_lomen_jako_pierwszy():
    assert samogloski_en("I know you woman", CMU, RESPELL)[0] == "aouoe"
