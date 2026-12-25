from pathlib import Path

from budowa import rap

FIX = Path(__file__).resolve().parent / "fixtures" / "rap"


def test_parsuj_artyste_lista_utworow_i_nastepna_strona():
    html = (FIX / "artysta.html").read_text(encoding="utf-8")
    utwory, dalej = rap.parsuj_artyste(html, "pezet", 1)
    assert utwory == ["/pezet/broniewski", "/pezet/noc-w-miescie", "/pezet/2031"]  # tytuł z cyfr to też utwór
    assert dalej is True
    assert rap.parsuj_artyste(html, "pezet", 2)[1] is False


def test_parsuj_utwor_bez_tlumaczenia():
    wykonawca, tytul, tekst = rap.parsuj_utwor((FIX / "utwor.html").read_text(encoding="utf-8"))
    assert (wykonawca, tytul) == ("Pezet", "Broniewski")
    assert "Nie tykam wódki & nie bywam w Willa Rosa" in tekst
    assert "Translation" not in tekst


def test_zlicz_frazy_tylko_z_dwoch_utworow_i_podpisy():
    utwory = [
        ("Pezet", "Broniewski", "Noc w mieście, noc\nzimne miasto"),
        ("Taco Hemingway", "Wszystko jedno", "Noc w mieście znowu"),
        ("Pezet", "Inny", "zimne miasto"),
    ]
    st = rap.zlicz(utwory)
    assert st["noc w mieście"].liczba == 2
    assert "zimne miasto" in st                # 2 utwory Peząta — wystarczy
    assert "mieście noc" not in st             # tylko w jednym utworze → nie publikujemy kawałków tekstu
    assert st["noc"].liczba == 3
    assert st["noc"].podpis.startswith("Pezet – Broniewski")
    assert "Taco Hemingway" in st["noc"].podpis


def test_zapis_i_odczyt(tmp_path):
    st = rap.zlicz([("Pezet", "A", "noc noc"), ("Mata", "B", "noc")])
    p = tmp_path / "rap.tsv.gz"
    rap.zapisz(st, str(p))
    wcz = rap.wczytaj(str(p))
    assert wcz["noc"].liczba == 3 and wcz["noc"].podpis == st["noc"].podpis


def test_wzbogac_podbija_i_oznacza():
    st = rap.zlicz([("Pezet", "A", "Noc")])
    indeks = {"o": {"noc": (300, 0), "Noc": (100, 1), "koc": (300, 0)}}
    rap.wzbogac([indeks], st)
    assert indeks["o"]["noc"][0] > 300 and indeks["o"]["noc"][1] & rap.FLAGA_RAP
    assert indeks["o"]["Noc"][1] & rap.FLAGA_RAP
    assert indeks["o"]["koc"] == (300, 0)


def test_cli_mini_rap_w_shardach(tmp_path):
    import json
    from budowa.indeks import kluczyk
    from budowa.zbuduj import zbuduj

    manifest = zbuduj(str(tmp_path), mini=True)
    k = kluczyk("ooei", manifest["p"], "p")
    shard = json.loads((tmp_path / "p" / f"{k}.json").read_text(encoding="utf-8"))
    wpis = next(e for e in shard["ooei"] if e[0] == "odpowiedzi")
    assert wpis[2] & 128 and "Pezet" in wpis[3]


def test_slowa_raperow_zawsze_nad_zwyklymi():
    # najczęstsze zwykłe słowo ma ok. 800 pkt (zipf 8 × 100); słowo z rapu, nawet użyte raz i nieznane, ma być wyżej
    assert 0 + rap.bonus(1) > 800
    assert rap.bonus(50) > rap.bonus(1)


def test_apostrof_zostaje_w_slowie():
    st = rap.zlicz([("Taco", "A", "It’s too late"), ("Taco", "B", "it's too much")])
    assert "it's too" in st and "it s" not in st


def test_poezja_lista_wierszy_autora():
    html = (FIX / "poezja_autor.html").read_text(encoding="utf-8")
    assert rap.parsuj_poezja_autora(html, "Czeslaw_Milosz") == [
        "/wz/Czeslaw_Milosz/7851/Nadzieja", "/wz/Czeslaw_Milosz/2524/Campo_di_Fiori"]


def test_poezja_wiersz_autor_tytul_tekst_bez_linkow():
    autor, tytul, tekst = rap.parsuj_poezja_wiersz((FIX / "poezja_wiersz.html").read_text(encoding="utf-8"))
    assert (autor, tytul) == ("Czesław Miłosz", "Nadzieja")
    assert "Że ziemia nie jest snem, lecz żywym ciałem," in tekst.splitlines()
    assert "http" not in tekst and "milosz.pl" not in tekst


def test_zrodlo_z_listy_raperow():
    assert rap.zrodlo("pezet") == ("tekstowo", "pezet")
    assert rap.zrodlo("poezja.org:Czeslaw_Milosz") == ("poezja", "Czeslaw_Milosz")
