from pathlib import Path

from budowa.slang import filtruj_haslo, parsuj_liste
from budowa.zrodla import wpisy_listy

KORZEN = Path(__file__).resolve().parent.parent
HTML = (KORZEN / "testy" / "fixtures" / "miejski_mini.html").read_text(encoding="utf-8")


def test_parsuj_liste_dekoduje_hasla():
    hasla = parsuj_liste(HTML)
    assert "Essa" in hasla and "sztos" in hasla and "Brainrot" in hasla and "git gud" in hasla
    assert "A chuj ci do tego" in hasla


def test_filtr_zostawia_krotkie_slowa_i_frazy():
    assert filtruj_haslo("sztos") == "sztos"
    assert filtruj_haslo("Essa") == "essa"
    assert filtruj_haslo("git gud") == "git gud"
    assert filtruj_haslo("A chuj ci do tego") is None          # za długie (>3 słowa)
    assert filtruj_haslo("Destroy Dick December (DDD)") is None  # znaki spoza liter
    assert filtruj_haslo("xD") is None                          # za krótkie / skrót


def test_slang_flaga():
    wpisy = list(wpisy_listy(str(KORZEN / "zrodla" / "slang.txt"), 2))
    assert len(wpisy) >= 300
    assert all(f == 2 for _, f in wpisy)
    assert ("essa", 2) in wpisy


def test_cli_mini_slang_z_obu_plikow(tmp_path):
    import json
    from budowa.indeks import kluczyk
    from budowa.zbuduj import zbuduj

    manifest = zbuduj(str(tmp_path), mini=True)
    def shard(wz):
        k = kluczyk(wz, manifest["p"], "p")
        return json.loads((tmp_path / "p" / f"{k}.json").read_text(encoding="utf-8"))[wz]
    assert any(e[0] == "essa" and e[2] & 2 for e in shard("ea"))
    assert any(e[0] == "git gud" and e[2] & 2 for e in shard("iu"))
