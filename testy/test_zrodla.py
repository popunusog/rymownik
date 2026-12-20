from pathlib import Path

from budowa.samogloski import samogloski
from budowa.zrodla import wpisy_listy, wpisy_odm, wpisy_sgjp

KORZEN = Path(__file__).resolve().parent.parent
FIX = KORZEN / "testy" / "fixtures"


def test_sgjp_flagi():
    wpisy = list(wpisy_sgjp(str(FIX / "sgjp_mini.tab")))
    assert ("Kowalskiego", 1) in wpisy
    assert ("Abchazja", 1) in wpisy
    assert ("kot", 0) in wpisy
    assert ("Kot", 1) in wpisy


def test_sgjp_pomija_naglowek_licencji():
    wpisy = list(wpisy_sgjp(str(FIX / "sgjp_mini.tab")))
    assert all("\t" not in f and not f.startswith("#") for f, _ in wpisy)
    assert not any(f.startswith("Copyright") or f.startswith("Redistribution") for f, _ in wpisy)


def test_odm_rozbija_formy():
    wpisy = list(wpisy_odm(str(FIX / "odm_mini.txt")))
    formy = [f for f, _ in wpisy]
    assert "kotów" in formy and "koty" in formy and "kot" in formy
    assert ("Kowalską", 1) in wpisy
    assert ("kotami", 0) in wpisy
    assert not any(f.endswith("\r") for f in formy)


def test_odm_pomija_cyfry_i_kropki():
    formy = [f for f, _ in wpisy_odm(str(FIX / "odm_mini.txt"))]
    assert "3D" not in formy and "a." not in formy
    assert "a cappella" in formy


def test_listy_pomija_komentarze(tmp_path):
    p = tmp_path / "l.txt"
    p.write_text("# nagłówek\nessa\n\n  sztos  \n", encoding="utf-8")
    assert list(wpisy_listy(str(p), 2)) == [("essa", 2), ("sztos", 2)]


def test_krotkie_maja_jedna_samogloske():
    for forma, _ in wpisy_listy(str(KORZEN / "zrodla" / "krotkie.txt"), 0):
        assert len(samogloski(forma)) == 1 and len(samogloski(forma)[0]) == 1, forma
