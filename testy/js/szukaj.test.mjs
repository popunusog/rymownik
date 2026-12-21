import { test } from "node:test";
import assert from "node:assert/strict";
import { utworzMagazyn } from "../../site/js/dane.js";
import { parsujWzorzec, rozwin, kluczShardu, szukaj, filtruj } from "../../site/js/szukaj.js";
import { falszywyFetch } from "./pomoc.mjs";

const OPCJE = { iy: false, ou: false, koncowka: false, en: false };
const BEZ_OCEN = { globalne: {}, lokalne: {} };
const magazyn = () => utworzMagazyn(falszywyFetch(), "dane/");

test("parsujWzorzec: różne zapisy samogłosek", () => {
  assert.equal(parsujWzorzec("A-O-U-O-E"), "aouoe");
  assert.equal(parsujWzorzec("a, o u"), "aou");
  assert.equal(parsujWzorzec("AOUOĘ"), "aouoe");
  assert.equal(parsujWzorzec("ą ó"), "ou");
  assert.equal(parsujWzorzec("a?u?e"), "a?u?e");
  assert.equal(parsujWzorzec("alokujące"), null);
  assert.equal(parsujWzorzec("   "), null);
});

test("rozwin: joker i luźne klasy", () => {
  assert.equal(rozwin("i?", { iy: true }).length, 12);
  assert.deepEqual(rozwin("ao", {}), ["ao"]);
  assert.deepEqual(rozwin("io", { ou: true }).sort(), ["io", "iu"]);
  assert.ok(rozwin("??????", {}).length <= 256);
});

test("kluczShardu: najdłuższy prefiks i sufiks", () => {
  assert.equal(kluczShardu("aoea", ["a", "ao", "aoe", "aoea"], "p"), "aoea");
  assert.equal(kluczShardu("aoei", ["a", "ao", "aoe", "aoea"], "p"), "aoe");
  assert.equal(kluczShardu("aouoe", ["oe", "uoe"], "k"), "uoe");
  assert.equal(kluczShardu("xyz", ["a"], "p"), null);
});

test("tekst bez samogłosek daje komunikat", async () => {
  const w = await szukaj("zzz", OPCJE, magazyn(), BEZ_OCEN, []);
  assert.equal(w.blad, "Nie znaleziono samogłosek");
});

test("długi wzorzec bez wyników: puste zakładki, bez błędu", async () => {
  const w = await szukaj("aaaaaaaaaaaa", OPCJE, magazyn(), BEZ_OCEN, []);
  assert.equal(w.blad, null);
  assert.ok(Object.values(w.zakladki).every((l) => l.length === 0));
});

test("słowo wpisane tekstem: wykryte samogłoski i wyniki", async () => {
  const w = await szukaj("odpowiedzi", OPCJE, magazyn(), BEZ_OCEN, []);
  assert.equal(w.wykryte, "ooei");
  assert.ok(w.zakladki["1"].some((p) => p.tekst === "odpowiedzi"));
});

test("nazwy własne trafiają do zakładki pl, nie do 1", async () => {
  const w = await szukaj("o a e o", OPCJE, magazyn(), BEZ_OCEN, []);
  assert.ok(w.zakladki.pl.some((p) => p.tekst === "Kowalskiego"));
  assert.ok(!w.zakladki["1"].some((p) => p.tekst === "Kowalskiego"));
});

test("końcówka: ten sam tekst z dwóch wzorców pojawia się raz", async () => {
  const w = await szukaj("ia", { ...OPCJE, iy: true, koncowka: true }, magazyn(), BEZ_OCEN, []);
  assert.equal(w.zakladki.pl.filter((p) => p.tekst === "Maria").length, 1);
  const e = await szukaj("ei", { ...OPCJE, koncowka: true }, magazyn(), BEZ_OCEN, []);
  assert.ok(e.zakladki["1"].some((p) => p.tekst === "odpowiedzi"));
});

test("błąd sieci: komunikat i ponowna próba", async () => {
  const licznik = { n: 0 };
  let zepsute = true;
  const m = utworzMagazyn(falszywyFetch(undefined, licznik, () => zepsute), "dane/");
  const w = await szukaj("aa", OPCJE, m, BEZ_OCEN, []);
  assert.equal(w.blad, "Nie udało się pobrać danych — spróbuj ponownie");
  zepsute = false;
  const przed = licznik.n;
  const w2 = await szukaj("aa", OPCJE, m, BEZ_OCEN, []);
  assert.ok(licznik.n > przed);
  assert.equal(w2.blad, null);
  assert.ok(w2.zakladki.pl.some((p) => p.tekst === "Maria"));
});

test("ocena globalna null ukrywa, lokalna -1 ukrywa, liczba podbija", async () => {
  const ukryte = await szukaj("aa", OPCJE, magazyn(), { globalne: { maria: null }, lokalne: {} }, []);
  assert.ok(!ukryte.zakladki.pl.some((p) => p.tekst === "Maria"));
  const lokalnie = await szukaj("aa", OPCJE, magazyn(), { globalne: {}, lokalne: { maria: null } }, []);
  assert.ok(!lokalnie.zakladki.pl.some((p) => p.tekst === "Maria"));
  const zwykle = await szukaj("aa", OPCJE, magazyn(), BEZ_OCEN, []);
  const podbite = await szukaj("aa", OPCJE, magazyn(), { globalne: { maria: 200 }, lokalne: {} }, []);
  const wynik = (w) => w.zakladki.pl.find((p) => p.tekst === "Maria").wynik;
  assert.equal(wynik(podbite), wynik(zwykle) + 200);
});

test("moje słowo trafia do zakładki 1 z flagą 64", async () => {
  const w = await szukaj("o o e a", OPCJE, magazyn(), BEZ_OCEN, ["zoomerka"]);
  const p = w.zakladki["1"].find((x) => x.tekst === "zoomerka");
  assert.ok(p);
  assert.equal(p.flagi & 64, 64);
  assert.equal(p.wynik, 900);
});

test("filtruj: kończy się, zaczyna, zawiera", () => {
  const lista = [{ tekst: "kotami" }, { tekst: "Kowalski" }, { tekst: "kosz" }];
  assert.deepEqual(filtruj(lista, { konczy: "ami" }).map((p) => p.tekst), ["kotami"]);
  assert.deepEqual(filtruj(lista, { zaczyna: "ko" }).length, 3);
  assert.deepEqual(filtruj(lista, { zawiera: "WAL" }).map((p) => p.tekst), ["Kowalski"]);
});

test("EN: tekst czytany angielską wymową", async () => {
  const w = await szukaj("I know you woman", { ...OPCJE, en: true }, magazyn(), BEZ_OCEN, []);
  assert.equal(w.wykryte, "aouoe");
  const pl = await szukaj("I know you woman", OPCJE, magazyn(), BEZ_OCEN, []);
  assert.notEqual(pl.wykryte, "aouoe");
});

test("EN: angielskie słowa trafiają do zakładki en", async () => {
  const w = await szukaj("a i", OPCJE, magazyn(), BEZ_OCEN, []);
  assert.ok(w.zakladki.en.some((p) => p.tekst === "money"));
  assert.ok(!w.zakladki["1"].some((p) => p.tekst === "money"));
});

test("tryb końcówki z 1 samogłoską: komunikat zamiast ściągania połowy bazy", async () => {
  const licznik = { n: 0 };
  const m = utworzMagazyn(falszywyFetch(undefined, licznik), "dane/");
  for (const wz of ["a", "?", "a?"]) {
    const w = await szukaj(wz, { ...OPCJE, koncowka: true }, m, BEZ_OCEN, []);
    assert.match(w.blad ?? "", /co najmniej 2 samogłosk/);
  }
  const w = await szukaj("o e", { ...OPCJE, koncowka: true }, m, BEZ_OCEN, []);
  assert.equal(w.blad, null);
});

test("za dużo jokerów: wynik oznaczony jako niepełny", async () => {
  assert.equal((await szukaj("????", OPCJE, magazyn(), BEZ_OCEN, [])).obciete, true);
  assert.equal((await szukaj("a o e", OPCJE, magazyn(), BEZ_OCEN, [])).obciete, false);
});

test("zawieszone połączenie: po limicie czasu błąd sieci i ponowna próba idzie do sieci", async () => {
  let n = 0;
  const wiszacy = () => { n++; return new Promise(() => {}); };
  const m = utworzMagazyn(wiszacy, "dane/", 30);
  await assert.rejects(m.manifest());
  await assert.rejects(m.manifest());
  assert.equal(n, 2);
});

test("słowa z rapu: osobna zakładka, podpis i dalej w swojej zakładce", async () => {
  const w = await szukaj("odpowiedzi", OPCJE, magazyn(), BEZ_OCEN, []);
  const wRapie = w.zakladki.rap.find((p) => p.tekst === "odpowiedzi");
  assert.ok(wRapie, "jest w zakładce rap");
  assert.match(wRapie.rap, /Pezet/);
  assert.ok(w.zakladki["1"].some((p) => p.tekst === "odpowiedzi" && /Pezet/.test(p.rap)));
  assert.ok(!w.zakladki.rap.some((p) => !(p.flagi & 128)));
});
