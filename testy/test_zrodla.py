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


def test_najnowszy_plik_z_listy():
    from budowa.zrodla import wybierz_najnowszy
    html = '<a href="20261018/">x</a><a href="20270110/">y</a><a href="20261213/">z</a>'
    assert wybierz_najnowszy(html, r"(\d{8})/") == "20270110"
    assert wybierz_najnowszy("nic tu nie ma", r"(\d{8})/") is None


def test_aktualne_url_z_list_i_awaryjnie_przypiete():
    from budowa import zrodla
    strony = {
        "https://download.sgjp.pl/morfeusz/": '<a href="20261213/">a</a><a href="20270110/">b</a>',
        "https://sjp.pl/sl/odmiany/": '<a href="sjp-odm-20270105.zip">z</a>',
    }
    assert zrodla.aktualne_url(strony.__getitem__) == (
        "https://download.sgjp.pl/morfeusz/20270110/sgjp-20270110.tab.gz",
        "https://sjp.pl/sl/odmiany/sjp-odm-20270105.zip",
    )
    def lezy(url):
        raise OSError("brak sieci")
    assert zrodla.aktualne_url(lezy) == (zrodla.SGJP_URL, zrodla.ODM_URL)
