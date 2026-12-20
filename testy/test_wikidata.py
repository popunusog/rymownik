from pathlib import Path

from budowa.angielski import wczytaj_cmu, wczytaj_respell
from budowa.wikidata import indeks_zagraniczny, wpisy_zagraniczne

KORZEN = Path(__file__).resolve().parent.parent
CMU = wczytaj_cmu()
RS = wczytaj_respell(str(KORZEN / "zrodla" / "wymowa_nazw.txt"))
FIX = str(KORZEN / "testy" / "fixtures" / "nazwy_mini.tsv")


def test_wszystkie_maja_flage_8():
    wpisy = list(wpisy_zagraniczne(FIX, CMU, RS))
    assert len(wpisy) == 6
    assert all(flagi & 8 for _, flagi, _, _ in wpisy)


def test_beyonce_przez_respell_mimo_akcentu():
    w = {t: war for t, _, _, war in wpisy_zagraniczne(FIX, CMU, RS)}
    assert w["Beyoncé"][0] == "ioe"


def test_livorno_po_polsku():
    w = {t: war for t, _, _, war in wpisy_zagraniczne(FIX, CMU, RS)}
    assert "ioo" in w["Livorno"]


def test_wynik_z_sitelinks():
    w = {t: wyn for t, _, wyn, _ in wpisy_zagraniczne(FIX, CMU, RS)}
    assert w["Beyoncé"] > w["Nike"]
    assert all(0 < x <= 800 for x in w.values())


def test_indeks_wariant_niepewny():
    idx = indeks_zagraniczny(wpisy_zagraniczne(FIX, CMU, RS))
    assert idx["ioe"]["Beyoncé"][1] == 8
    assert idx["eoe"]["Beyoncé"][1] == 8 | 4


def test_przyrostki_klubow_usuniete():
    nazwy = [t for t, _, _, _ in wpisy_zagraniczne(FIX, CMU, RS)]
    assert "Juventus" in nazwy and "Juventus FC" not in nazwy


def test_cli_mini_ma_nazwy_zagraniczne(tmp_path):
    import json
    from budowa.indeks import kluczyk
    from budowa.zbuduj import zbuduj

    manifest = zbuduj(str(tmp_path), mini=True)
    k = kluczyk("ioe", manifest["p"], "p")
    shard = json.loads((tmp_path / "p" / f"{k}.json").read_text(encoding="utf-8"))
    assert any(t == "Beyoncé" and f & 8 for t, _, f in shard["ioe"])
