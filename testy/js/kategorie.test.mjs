import { test } from "node:test";
import assert from "node:assert/strict";
import { utworzMagazyn } from "../../site/js/dane.js";
import { podpowiedzi, wczytajKategorie, rozwinFormy, pasuje, zawez, opisPodpowiedzi } from "../../site/js/kategorie.js";
import { falszywyFetch } from "./pomoc.mjs";

const magazyn = () => utworzMagazyn(falszywyFetch(), "dane/");
const F = new Set(["wódka", "wódce", "sok", "coca-cola"]);

test("podpowiedzi: liczba mnoga i wielka litera dają napój jako pierwszy", async () => {
  const p = await podpowiedzi("Napoje", magazyn());
  assert.equal(p[0].id, 5268);
  assert.equal(p[0].nazwa, "napój");
  assert.deepEqual(p[0].przyklady, ["woda", "sok", "wódka"]);
  assert.deepEqual(p.map((x) => x.id), [5268, 999]);
});

test("podpowiedzi: początek słowa, bez powtórzeń znaczenia", async () => {
  const p = await podpowiedzi("nap", magazyn());
  assert.deepEqual(p.map((x) => x.id), [5268, 999]);
  assert.equal(p[0].nazwa, "napój");
});

test("podpowiedzi: pusto i nieznane", async () => {
  assert.deepEqual(await podpowiedzi("  ", magazyn()), []);
  assert.deepEqual(await podpowiedzi("qqq", magazyn()), []);
});

test("wczytajKategorie: formy z odmian, małe litery", async () => {
  const k = await wczytajKategorie(5268, magazyn());
  assert.equal(k.nazwa, "napój");
  for (const f of ["wódce", "wódek", "wodzie", "wód", "sok", "alkohol", "coca-cola"]) assert.ok(k.formy.has(f), f);
  assert.ok(!k.formy.has("Coca-Cola"));
});

test("wczytajKategorie: nieistniejąca → null", async () => {
  assert.equal(await wczytajKategorie(999999, magazyn()), null);
});

test("rozwinFormy: lemat bez wzoru zostaje sam", () => {
  const f = rozwinFormy([["sok", -1], ["wódka", 0]], [[2, ["ka", "ce"]]]);
  assert.deepEqual([...f].sort(), ["sok", "wódce", "wódka"]);
});

test("pasuje: całość albo którekolwiek słowo", () => {
  assert.equal(pasuje("zimna wódka", F), true);
  assert.equal(pasuje("Wódka", F), true);
  assert.equal(pasuje("Coca-Cola", F), true);
  assert.equal(pasuje("zimna", F), false);
});

test("zawez: filtruje każdą zakładkę, zostawia klucze", () => {
  const z = { "1": [{ tekst: "wódka" }, { tekst: "kot" }], frazy: [{ tekst: "zimny sok" }], en: [{ tekst: "vodka" }] };
  const w = zawez(z, F);
  assert.deepEqual(Object.keys(w), ["1", "frazy", "en"]);
  assert.deepEqual(w["1"].map((p) => p.tekst), ["wódka"]);
  assert.equal(w.frazy.length, 1);
  assert.equal(w.en.length, 0);
});

test("opisPodpowiedzi: zwykłym językiem z przykładami", () => {
  assert.equal(
    opisPodpowiedzi({ nazwa: "napój", opis: "płyn przeznaczony do picia.", przyklady: ["woda", "sok", "wódka"] }),
    "napój: płyn przeznaczony do picia (np. woda, sok, wódka)",
  );
  assert.equal(opisPodpowiedzi({ nazwa: "napój", opis: "", przyklady: ["kawa"] }), "napój (np. kawa)");
  assert.equal(opisPodpowiedzi({ nazwa: "napój", opis: "", przyklady: [] }), "napój");
});

import { pulaKategorii } from "../../site/js/kategorie.js";
import { parsujWyjatki } from "../../site/js/samogloski.js";

test("pulaKategorii: wynik z puli, reszta z wynikiem 0 pod swoim wzorcem", () => {
  const formy = new Set(["sok", "woda", "wódce"]);
  const p = pulaKategorii(formy, { oa: [["woda", 500], ["koza", 300]] }, { o: [["to", 1]] }, parsujWyjatki(""));
  assert.deepEqual(p, { oa: [["woda", 500]], o: [["sok", 0]], ue: [["wódce", 0]] });
});

test("pulaKategorii: przy ogromnej kategorii tylko słowa z puli", () => {
  const formy = new Set(["sok", "woda", "wódce"]);
  const p = pulaKategorii(formy, { oa: [["woda", 500]] }, {}, parsujWyjatki(""), 2);
  assert.deepEqual(p, { oa: [["woda", 500]] });
});

test("podpowiedzi: skrót do kategorii nadrzędnej tylko przy pełnym słowie", async () => {
  assert.deepEqual((await podpowiedzi("napar", magazyn())).map((x) => x.id), [777]);
  assert.ok(!(await podpowiedzi("nap", magazyn())).some((x) => x.id === 777));
});
