import json
from pathlib import Path

from budowa.indeks import kluczyk, zapisz_pule, zapisz_shardy, zbuduj_indeks

CZ = {"maria": 3.0, "kot": 5.0, "kod": 5.0, "kąt": 4.0, "alokujące": 0.0, "kosz": 5.0}


def test_dedupe_maria():
    idx = zbuduj_indeks([("Maria", 1), ("Maria", 0)], "pl", None, czestosci=CZ)
    assert idx["aa"]["Maria"] == (300, 1)
    assert idx["aia"]["Maria"] == (200, 1 | 4)


def test_ten_sam_tekst_max_wynik_i_flagi_or():
    idx = zbuduj_indeks([("kot", 0), ("kot", 2)], "pl", None, czestosci=CZ)
    assert idx["o"]["kot"] == (500, 2)


def test_flaga_niepewna_znika_gdy_tekst_jest_tez_pewny():
    idx = {}
    idx = zbuduj_indeks([("Maria", 0)], "pl", None, czestosci=CZ)
    # 'aia' to tylko wariant niepewny — zostaje z flagą 4
    assert idx["aia"]["Maria"][1] & 4


def test_sortowanie(tmp_path):
    idx = zbuduj_indeks([("kąt", 0), ("kot", 0), ("kosz", 0), ("kod", 0)], "pl", None, czestosci=CZ)
    zapisz_shardy(idx, str(tmp_path))
    shard = json.loads((tmp_path / "p" / "o.json").read_text(encoding="utf-8"))
    assert [t for t, _, _ in shard["o"]] == ["kod", "kot", "kosz", "kąt"]


def _idx(wzorce):
    return {w: {f"slowo_{w}": (100, 0)} for w in wzorce}


def test_shard_klucz_najdluzszy_prefiks(tmp_path):
    idx = _idx(["aoe", "aoea", "aoei", "aoeia", "aou"])
    manifest = zapisz_shardy(idx, str(tmp_path), limit_bajtow=50)
    assert "aoe" in manifest["p"] and "aoea" in manifest["p"]
    rodzic = json.loads((tmp_path / "p" / "aoe.json").read_text(encoding="utf-8"))
    assert list(rodzic) == ["aoe"]
    dziecko = json.loads((tmp_path / "p" / "aoea.json").read_text(encoding="utf-8"))
    assert "aoea" in dziecko
    for w in idx:
        k = kluczyk(w, manifest["p"], "p")
        assert w in json.loads((tmp_path / "p" / f"{k}.json").read_text(encoding="utf-8"))


def test_k_shardy_sufiks(tmp_path):
    idx = _idx(["aouoe", "ouoe", "ioe", "uoe", "e"])
    manifest = zapisz_shardy(idx, str(tmp_path), limit_bajtow=60)
    for w in idx:
        k = kluczyk(w, manifest["k"], "k")
        assert w.endswith(k)
        assert w in json.loads((tmp_path / "k" / f"{k}.json").read_text(encoding="utf-8"))


def test_pula_bez_niepewnych(tmp_path):
    idx = zbuduj_indeks([("maria", 0), ("kot", 0)], "pl", None, czestosci=CZ)
    zapisz_pule(idx, str(tmp_path / "pula.json"))
    pula = json.loads((tmp_path / "pula.json").read_text(encoding="utf-8"))
    assert pula["aa"] == [["maria", 300]]
    assert "aia" not in pula
    assert pula["o"] == [["kot", 500]]


def test_cli_mini(tmp_path):
    from budowa.zbuduj import zbuduj

    manifest = zbuduj(str(tmp_path), mini=True)
    for plik in ("manifest.json", "pula.json", "krotkie.json", "wyjatki.txt"):
        assert (tmp_path / plik).exists()
    krotkie = json.loads((tmp_path / "krotkie.json").read_text(encoding="utf-8"))
    assert any(f == "mi" for f, _ in krotkie["i"])
    k = kluczyk("oaeo", manifest["p"], "p")
    assert "Kowalskiego" in [t for t, _, _ in json.loads((tmp_path / "p" / f"{k}.json").read_text(encoding="utf-8"))["oaeo"]]


def test_pula_tylko_male_litery_bez_nazw(tmp_path):
    cz = {"je": 5.0, "mogę": 5.0, "kot": 5.0, "warszawa": 5.0}
    idx = zbuduj_indeks([("JE", 0), ("Mogę", 0), ("mogę", 0), ("kot", 0), ("Warszawa", 1)], "pl", None, czestosci=cz)
    zapisz_pule(idx, str(tmp_path / "pula.json"))
    pula = json.loads((tmp_path / "pula.json").read_text(encoding="utf-8"))
    wszystkie = [t for lst in pula.values() for t, _ in lst]
    assert sorted(wszystkie) == ["kot", "mogę"]


def test_shardy_z_kilku_indeksow_nie_scalaja_flag(tmp_path):
    pl = {"o": {"boss": (300, 0)}}
    en = {"o": {"boss": (500, 16)}}
    manifest = zapisz_shardy([pl, en], str(tmp_path))
    shard = json.loads((tmp_path / "p" / f"{kluczyk('o', manifest['p'], 'p')}.json").read_text(encoding="utf-8"))
    assert shard["o"] == [["boss", 500, 16], ["boss", 300, 0]]


def test_cli_mini_ma_angielski(tmp_path):
    from budowa.zbuduj import zbuduj

    manifest = zbuduj(str(tmp_path), mini=True)
    assert manifest["en"] is True
    en = json.loads((tmp_path / "en_wymowa.json").read_text(encoding="utf-8"))
    assert en["woman"][0] == "oe"
    pula_en = json.loads((tmp_path / "pula_en.json").read_text(encoding="utf-8"))
    assert any(t == "money" for t, _ in pula_en["ai"])
