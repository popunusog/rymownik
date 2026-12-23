from pathlib import Path

from budowa import kategorie, zrodla

FIX = Path(__file__).resolve().parent / "fixtures"
WODKA = {"wódka", "wódki", "wódce", "wódkę", "wódką", "wódko", "wódek", "wódkom", "wódkami", "wódkach"}


def test_wzor_i_odwrotnosc():
    wz = kategorie.wzor("wódka", WODKA)
    assert wz[0] == 2
    assert "ce" in wz[1] and "ka" in wz[1]
    assert list(wz[1]) == sorted(wz[1])
    assert kategorie.formy_z_wzoru("wódka", wz) == WODKA


def test_wzor_lemat_bez_wspolnego_przedrostka():
    wz = kategorie.wzor("człowiek", {"człowiek", "ludzie"})
    assert kategorie.formy_z_wzoru("człowiek", wz) == {"człowiek", "ludzie"}


def test_odmiany_sgjp_lemat_bez_dopisku_i_mnoga():
    formy, mnoga = zrodla.odmiany_sgjp(str(FIX / "sgjp_mini.tab"))
    assert "napoje" in mnoga["napój"]
    assert "ludzie" in mnoga["człowiek"]
    assert "wódce" in formy["wódka"]
    assert "wodzie" in formy["woda"]  # „woda:S” → „woda”
    assert not any(":" in l for l in formy)
    assert "napoić" not in formy  # forma czasownika
    assert "napój" in formy["napój"]


def test_odmiany_odm_pierwsza_forma_to_lemat():
    formy = zrodla.odmiany_odm(str(FIX / "odm_mini.txt"))
    assert formy["sok"] == {"sok", "soki", "soku", "sokiem", "soków"}


# ---------- pliki kategorii ----------
import json

from budowa import slowosiec

NAPOJ, MIASTO, KASA, ALKOHOL = 5268, 4844, 7071729, 7634


def _zbuduj(tmp_path):
    synsety, krawedzie = slowosiec.wyciag(str(FIX / "slowosiec_mini.sql"))
    formy, mnoga = zrodla.odmiany_sgjp(str(FIX / "sgjp_mini.tab"))
    for lemat, f in zrodla.odmiany_odm(str(FIX / "odm_mini.txt")).items():
        formy.setdefault(lemat, f)
    czestosci = {"woda": 5.5, "wódka": 4.8, "sok": 4.6, "alkohol": 4.9, "hajs": 3.0, "forsa": 3.5}
    staty = kategorie.zapisz_kategorie(synsety, krawedzie, formy, mnoga, czestosci, str(tmp_path))
    return tmp_path / "kategorie", staty


def _json(p):
    return json.loads(p.read_text(encoding="utf-8"))


def test_poddrzewo_napoju(tmp_path):
    kat, _ = _zbuduj(tmp_path)
    plik = _json(kat / "k" / f"{NAPOJ}.json")
    assert plik["n"] == "napój" and plik["o"] == "płyn przeznaczony do picia."
    assert [l for l, _ in plik["l"]] == sorted(["alkohol", "napój", "sok", "woda", "wódka"])
    odmiany = _json(kat / "odmiany.json")
    nr = dict(plik["l"])["wódka"]
    assert nr >= 0
    assert "wódce" in kategorie.formy_z_wzoru("wódka", (odmiany[nr][0], tuple(odmiany[nr][1])))
    assert dict(plik["l"])["alkohol"] == -1  # brak odmian w fixturach


def test_podpowiedzi_liczba_mnoga_i_przyklady(tmp_path):
    kat, _ = _zbuduj(tmp_path)
    s = _json(kat / "s" / f"{ord('n')}.json")
    pierwszy = s["napoje"][0]
    assert pierwszy[0] == NAPOJ and pierwszy[1] == "napój"
    # najpierw bezpośrednie podkategorie (alkohol, woda, sok), nie głębsze („wódka”) — mniej zbitek typu „jak”/„ale”
    assert pierwszy[3] == ["alkohol", "woda", "sok"]  # alkohol ma podkategorię, więc pierwszy
    assert pierwszy[4] == 5
    assert s["napój"][0][0] == NAPOJ


def test_podpowiedz_nazwa_to_wpisany_lemat(tmp_path):
    kat, _ = _zbuduj(tmp_path)
    s = _json(kat / "s" / f"{ord('k')}.json")
    assert s["kasa"][0][:2] == [KASA, "kasa"]
    assert _json(kat / "k" / f"{KASA}.json")["n"] == "kasa"  # pierwszy lemat synsetu w fixturze


def test_instancja_w_kategorii_miasta(tmp_path):
    kat, _ = _zbuduj(tmp_path)
    lematy = [l for l, _ in _json(kat / "k" / f"{MIASTO}.json")["l"]]
    assert "Warszawa" in lematy and "Kraków" in lematy


def test_male_synsety_nie_sa_kategoriami(tmp_path):
    kat, staty = _zbuduj(tmp_path)
    assert not (kat / "k" / f"{ALKOHOL}.json").exists()  # alkohol + wódka = 2 lematy
    assert all(w[0] != ALKOHOL for w in _json(kat / "s" / f"{ord('a')}.json")["alkohol"])  # tylko skrót do „napój”
    assert staty["kategorie"] == 3  # napój, miasto, kasa


def test_dlugi_opis_przyciety():
    assert kategorie.krotki_opis("a" * 100) == "a" * 69 + "…"
    assert kategorie.krotki_opis("krótki") == "krótki"


def test_zbuduj_mini_ma_kategorie(tmp_path):
    from budowa.zbuduj import zbuduj

    manifest = zbuduj(str(tmp_path), mini=True)
    assert manifest["kategorie"] is True
    assert (tmp_path / "kategorie" / "odmiany.json").exists()
    assert (tmp_path / "kategorie" / "k" / f"{NAPOJ}.json").exists()


def test_przyklady_uzupelniane_z_glebi_gdy_malo_bezposrednich(tmp_path):
    synsety = {1: ("", ["napój"]), 2: ("", ["alkohol"]), 3: ("", ["wódka"]), 4: ("", ["gin"])}
    krawedzie = {(2, 1), (3, 2), (4, 2)}
    kategorie.zapisz_kategorie(synsety, krawedzie, {}, {}, {"wódka": 5, "gin": 4, "alkohol": 3}, str(tmp_path))
    s = _json(tmp_path / "kategorie" / "s" / f"{ord('n')}.json")
    assert s["napój"][0][3] == ["alkohol", "wódka", "gin"]


def test_przyklady_najwieksze_podkategorie_najpierw_potem_synonimy(tmp_path):
    synsety = {1: ("", ["zwierzę", "zwierz"]), 2: ("", ["ssak"]), 3: ("", ["małe"]),
               4: ("", ["pies"]), 5: ("", ["kot"]), 6: ("", ["kasa", "hajs", "forsa", "szmal"])}
    krawedzie = {(2, 1), (3, 1), (4, 2), (5, 2)}
    czestosci = {"małe": 6.0, "ssak": 3.0, "pies": 5.0, "kot": 5.1, "hajs": 4, "forsa": 3.5, "szmal": 3}
    kategorie.zapisz_kategorie(synsety, krawedzie, {}, {}, czestosci, str(tmp_path))
    s = _json(tmp_path / "kategorie" / "s" / f"{ord('z')}.json")
    assert s["zwierzę"][0][3] == ["ssak", "małe", "kot"]  # ssak (3 lematy) przed „małe” (1), potem najczęstsze z głębi
    k = _json(tmp_path / "kategorie" / "s" / f"{ord('k')}.json")
    assert k["kasa"][0][3] == ["hajs", "forsa", "szmal"]  # brak podkategorii → synonimy


def test_czeste_slowo_bez_kategorii_prowadzi_do_nadrzednej(tmp_path):
    kat, _ = _zbuduj(tmp_path)
    s = _json(kat / "s" / f"{ord('w')}.json")
    assert s["wódka"][0][:2] == [NAPOJ, "napój"]  # wódka → alkohol (2 lematy, nie kategoria) → napój
    assert s["wódki"][0][0] == NAPOJ  # liczba mnoga też
    k = _json(kat / "s" / f"{ord('k')}.json")
    assert "kraków" not in k  # rzadkie (brak częstości) — bez skrótu do kategorii


def test_wlasna_kategoria_przed_skrotem_do_nadrzednej(tmp_path):
    synsety = {1: ("pieniądze", ["kasa", "hajs", "forsa"]), 2: ("urządzenie", ["urządzenie", "maszyna", "aparat", "robot"]),
               3: ("", ["kasa"])}  # kasa sklepowa: mały synset pod „urządzenie”
    krawedzie = {(3, 2)}
    kategorie.zapisz_kategorie(synsety, krawedzie, {}, {}, {"kasa": 4.5}, str(tmp_path))
    k = _json(tmp_path / "kategorie" / "s" / f"{ord('k')}.json")
    assert [w[0] for w in k["kasa"]] == [1, 2]
    assert len(k["kasa"][0]) == 5 and k["kasa"][1][5] == 1  # skrót oznaczony szóstym polem


def test_skrot_gdy_czesta_jest_tylko_liczba_mnoga(tmp_path):
    synsety = {1: ("odzież", ["ubranie", "strój", "odzież"]), 2: ("sztuka odzieży", ["szmata", "ciuch"])}
    kategorie.zapisz_kategorie(synsety, {(2, 1)}, {}, {"ciuch": {"ciuchy"}}, {"ciuch": 2.8, "ciuchy": 4.0}, str(tmp_path))
    c = _json(tmp_path / "kategorie" / "s" / f"{ord('c')}.json")
    assert c["ciuchy"][0][:2] == [1, "ubranie"]


def test_czlowiek_nie_jest_zwierzeciem(tmp_path):
    synsety = {5621: ("", ["zwierzę"]), 78303: ("", ["hominid"]), 10785: ("", ["człowiek"]),
               1: ("", ["mama"]), 2: ("", ["pies"]), 3: ("", ["kot"])}
    krawedzie = {(78303, 5621), (10785, 78303), (1, 10785), (2, 5621), (3, 5621)}
    kategorie.zapisz_kategorie(synsety, krawedzie, {}, {}, {}, str(tmp_path))
    lematy = [l for l, _ in _json(tmp_path / "kategorie" / "k" / "5621.json")["l"]]
    assert "pies" in lematy and "hominid" in lematy
    assert "człowiek" not in lematy and "mama" not in lematy


def test_pominiete_formy_wypadaja_z_odmian_i_listy(tmp_path):
    synsety = {1: ("", ["zwierzę"]), 2: ("", ["jak"]), 3: ("", ["mama"]), 4: ("", ["pies"])}
    formy = {"mama": {"mama", "mamy", "mam", "mamie"}, "jak": {"jak", "jaka", "jaki"}}
    kategorie.zapisz_kategorie(synsety, {(2, 1), (3, 1), (4, 1)}, formy, {}, {}, str(tmp_path), pomin={"jak", "mam"})
    plik = _json(tmp_path / "kategorie" / "k" / "1.json")
    odmiany = _json(tmp_path / "kategorie" / "odmiany.json")
    lista = dict(plik["l"])
    assert "jak" not in lista  # sam lemat jest zbitką z częstym słowem → bez niego
    nr = lista["mama"]
    assert kategorie.formy_z_wzoru("mama", (odmiany[nr][0], tuple(odmiany[nr][1]))) == {"mama", "mamy", "mamie"}
    przyklady = _json(tmp_path / "kategorie" / "s" / f"{ord('z')}.json")["zwierzę"][0][3]
    assert "jak" not in przyklady


def test_formy_nie_rzeczownika_tylko_z_kandydatow():
    from budowa import zrodla as z

    wynik = z.formy_nie_rzeczownika(str(FIX / "sgjp_mini.tab"), {"napój", "wódka", "spokojnie", "widzieliśmy"})
    assert wynik == {"napój", "spokojnie", "widzieliśmy"}  # napój to też tryb rozkazujący od „napoić”
