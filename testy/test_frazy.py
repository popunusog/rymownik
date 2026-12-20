import gzip
from pathlib import Path

from budowa.frazy import filtruj_ngramy, wpisy_fraz

FIX = Path(__file__).resolve().parent / "fixtures"


def _linie():
    with gzip.open(FIX / "ngramy_mini.gz", "rt", encoding="utf-8") as f:
        yield from f


def test_odrzuca_interpunkcje_cyfry_i_wielkie_litery():
    frazy = dict(filtruj_ngramy(_linie(), min_count=20))
    assert "się, że" not in frazy and "w 2010" not in frazy and "Warszawa to" not in frazy
    assert frazy["nie ma"] == 160694


def test_prog_liczby_wystapien():
    frazy = dict(filtruj_ngramy(_linie(), min_count=20))
    assert "dobrze mi" in frazy and "rzadka fraza" not in frazy


def test_wpisy_fraz_flaga_i_wynik():
    wpisy = {t: (f, w) for t, f, w in wpisy_fraz(str(FIX / "frazy_mini.tsv"))}
    assert wpisy["nie ma"][0] == 32
    assert wpisy["nie ma"][1] == round(__import__("math").log10(160694) * 100)
    assert wpisy["spokojnie mi"][1] > wpisy["dobrze mi"][1]


def test_cli_mini_ma_frazy(tmp_path):
    import json
    from budowa.indeks import kluczyk
    from budowa.zbuduj import zbuduj

    manifest = zbuduj(str(tmp_path), mini=True)
    k = kluczyk("ooei", manifest["p"], "p")
    shard = json.loads((tmp_path / "p" / f"{k}.json").read_text(encoding="utf-8"))
    assert any(t == "spokojnie mi" and f & 32 for t, _, f in shard["ooei"])
