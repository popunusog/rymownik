from pathlib import Path

from budowa import slowosiec

FIX = Path(__file__).resolve().parent / "fixtures" / "slowosiec_mini.sql"


def test_wiersze_insert_cudzyslowy_i_null():
    linia = "INSERT INTO `x` VALUES (1,'a\\'b, (c)',NULL),(2,'d',3);\n"
    assert list(slowosiec.wiersze_insert(linia)) == [["1", "a'b, (c)", None], ["2", "d", "3"]]


def test_wyciag_tylko_rzeczowniki_pl_i_kierunek():
    synsety, krawedzie = slowosiec.wyciag(str(FIX))
    assert synsety[5268] == ("płyn przeznaczony do picia.", ["napój"])
    assert synsety[7071729][1] == ["kasa", "hajs", "forsa"]  # kolejność wg unitindex
    assert synsety[7071729][0] == "pieniądze, 'kasa', to, czym się płaci (np. hajs)."
    assert synsety[4844][0] == "duży, gęsto zabudowany teren"  # pusty ##D → definicja synsetu
    assert synsety[7634][0] == "napój zawierający etanol."
    assert synsety[39237][0] == ""  # „brak danych” → pusto
    assert 300 not in synsety  # sam czasownik
    assert 302 not in synsety  # angielski rzeczownik (pos 6)
    assert (200, 7634) in krawedzie and (7634, 5268) in krawedzie
    assert (39237, 4844) in krawedzie  # Warszawa jest egzemplarzem miasta (REL 106)
    assert (5268, 7634) not in krawedzie  # hiperonimia (11) nie jest dublowana
    assert (301, 7634) not in krawedzie  # valid = 0
    assert (300, 5268) not in krawedzie and (302, 5268) not in krawedzie
    assert (200, 201) not in krawedzie  # inna relacja


def test_zapisz_wczytaj_w_obie_strony(tmp_path):
    synsety, krawedzie = slowosiec.wyciag(str(FIX))
    plik = tmp_path / "s.tsv.gz"
    slowosiec.zapisz(synsety, krawedzie, str(plik))
    assert slowosiec.wczytaj(str(plik)) == (synsety, krawedzie)
