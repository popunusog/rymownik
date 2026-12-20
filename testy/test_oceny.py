import json

from budowa.oceny import agreguj


def _plik(tmp_path, nazwa, oceny):
    p = tmp_path / nazwa
    p.write_text(json.dumps({"wersja": 1, "oceny": oceny}, ensure_ascii=False), encoding="utf-8")
    return str(p)


def _o(tekst, ocena, data="2026-12-21"):
    return {"wzorzec": "ooei", "tekst": tekst, "ocena": ocena, "zakladka": "1", "data": data}


def test_dwa_minusy_ukrywaja(tmp_path):
    a = _plik(tmp_path, "a.json", [_o("Kiśnieliby", -1, "2026-12-21")])
    b = _plik(tmp_path, "b.json", [_o("kiśnieliby", -1, "2026-12-22")])
    assert agreguj([a, b]) == {"kiśnieliby": None}


def test_jeden_minus_spycha(tmp_path):
    assert agreguj([_plik(tmp_path, "a.json", [_o("odpowiedzi", -1)])]) == {"odpowiedzi": -1000}


def test_plus_podbija(tmp_path):
    a = _plik(tmp_path, "a.json", [_o("spokojnie mi", 1, "2026-12-21")])
    b = _plik(tmp_path, "b.json", [_o("spokojnie mi", 1, "2026-12-23")])
    assert agreguj([a, b]) == {"spokojnie mi": 400}


def test_ponowny_eksport_nie_liczy_sie_podwojnie(tmp_path):
    rekord = [_o("odpowiedzi", -1)]
    a = _plik(tmp_path, "a.json", rekord)
    b = _plik(tmp_path, "b.json", rekord)
    assert agreguj([a, b]) == {"odpowiedzi": -1000}


def test_zepsuty_plik_pomijany(tmp_path, capsys):
    zly = tmp_path / "zly.json"
    zly.write_text("{to nie json", encoding="utf-8")
    dobry = _plik(tmp_path, "a.json", [_o("odpowiedzi", 1)])
    assert agreguj([str(zly), dobry]) == {"odpowiedzi": 200}
    assert "zly.json" in capsys.readouterr().err


def test_plus_i_minus_znosza_sie(tmp_path):
    a = _plik(tmp_path, "a.json", [_o("x", 1, "2026-12-21"), _o("y", 1)])
    b = _plik(tmp_path, "b.json", [_o("x", -1, "2026-12-22")])
    assert agreguj([a, b]) == {"y": 200}


def test_cli_mini_zapisuje_oceny(tmp_path):
    from budowa.zbuduj import zbuduj

    zbuduj(str(tmp_path), mini=True)
    assert isinstance(json.loads((tmp_path / "oceny.json").read_text(encoding="utf-8")), dict)
