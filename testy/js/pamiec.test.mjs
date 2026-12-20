import { test } from "node:test";
import assert from "node:assert/strict";
import { utworzPamiec } from "../../site/js/pamiec.js";

function magazyn() {
  const m = new Map();
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k), _m: m };
}

test("notatnik: dodaj, usuń, przetrwa ponowne utworzenie", () => {
  const s = magazyn();
  const p = utworzPamiec(s);
  p.dodajDoNotatnika("aouoe", "alokujące");
  p.dodajDoNotatnika("aouoe", "alokujące");
  p.dodajDoNotatnika("aouoe", "galopujące");
  p.usunZNotatnika("aouoe", "galopujące");
  assert.deepEqual(utworzPamiec(s).notatnik(), { aouoe: ["alokujące"] });
  assert.equal(p.dziala, true);
});

test("historia: max 30, bez powtórzeń, najnowsze pierwsze", () => {
  const p = utworzPamiec(magazyn());
  for (let i = 0; i < 40; i++) p.dodajHistorie(`w${i}`);
  p.dodajHistorie("w35");
  const h = p.historia();
  assert.equal(h.length, 30);
  assert.equal(h[0], "w35");
  assert.equal(new Set(h).size, 30);
});

test("oceny lokalne: -1 ukrywa (null), +1 podbija, eksport w formacie", () => {
  const p = utworzPamiec(magazyn());
  p.ocen("ooei", "Spokojnie mi", -1, "2");
  p.ocen("ooei", "odpowiedzi", 1, "1");
  const l = p.ocenyLokalne();
  assert.equal(l["spokojnie mi"], null);
  assert.equal(l["odpowiedzi"], 200);
  const e = JSON.parse(p.eksportOcen());
  assert.equal(e.wersja, 1);
  assert.equal(e.oceny.length, 2);
  assert.deepEqual(Object.keys(e.oceny[0]).sort(), ["data", "ocena", "tekst", "wzorzec", "zakladka"]);
  assert.match(e.oceny[0].data, /^\d{4}-\d{2}-\d{2}$/);
});

test("ponowna ocena tego samego tekstu zastępuje poprzednią", () => {
  const p = utworzPamiec(magazyn());
  p.ocen("ooei", "odpowiedzi", 1, "1");
  p.ocen("ooei", "odpowiedzi", -1, "1");
  assert.equal(p.ocenyLokalne()["odpowiedzi"], null);
  assert.equal(JSON.parse(p.eksportOcen()).oceny.length, 1);
});

test("moje słowa: dodaj, bez duplikatów, usuń", () => {
  const p = utworzPamiec(magazyn());
  p.dodajMojeSlowo("zoomerka");
  p.dodajMojeSlowo(" zoomerka ");
  p.dodajMojeSlowo("essa");
  p.usunMojeSlowo("essa");
  assert.deepEqual(p.mojeSlowa(), ["zoomerka"]);
});

test("eksport notatnika do txt w kolejności historii", () => {
  const p = utworzPamiec(magazyn());
  p.dodajHistorie("ioo");
  p.dodajHistorie("aouoe");
  p.dodajDoNotatnika("ioo", "nikogo");
  p.dodajDoNotatnika("aouoe", "alokujące");
  p.dodajDoNotatnika("aouoe", "spokojnie mi");
  assert.equal(p.eksportNotatnikaTxt(), "== AOUOE ==\nalokujące\nspokojnie mi\n\n== IOO ==\nnikogo\n");
});

test("kopia i przywrócenie", () => {
  const p = utworzPamiec(magazyn());
  p.dodajDoNotatnika("ioo", "nikogo");
  p.dodajMojeSlowo("essa");
  const kopia = p.kopia();
  const q = utworzPamiec(magazyn());
  q.przywroc(kopia);
  assert.deepEqual(q.notatnik(), { ioo: ["nikogo"] });
  assert.deepEqual(q.mojeSlowa(), ["essa"]);
  assert.throws(() => q.przywroc("to nie json"));
});

test("zepsuty localStorage: działa w pamięci, dziala === false", () => {
  const zepsuty = { getItem: () => { throw new Error("SecurityError"); }, setItem: () => { throw new Error("QuotaExceeded"); } };
  const p = utworzPamiec(zepsuty);
  p.dodajDoNotatnika("ioo", "nikogo");
  assert.deepEqual(p.notatnik(), { ioo: ["nikogo"] });
  assert.equal(p.dziala, false);
  const brak = utworzPamiec(undefined);
  brak.dodajHistorie("a");
  assert.equal(brak.dziala, false);
});

test("localStorage, którego samo odczytanie rzuca wyjątek (zablokowane dane stron)", () => {
  const opis = Object.getOwnPropertyDescriptor(globalThis, "localStorage");
  Object.defineProperty(globalThis, "localStorage", { configurable: true, get() { throw new Error("SecurityError"); } });
  try {
    const p = utworzPamiec();
    p.dodajDoNotatnika("ioo", "nikogo");
    assert.deepEqual(p.notatnik(), { ioo: ["nikogo"] });
    assert.equal(p.dziala, false);
  } finally {
    if (opis) Object.defineProperty(globalThis, "localStorage", opis);
    else delete globalThis.localStorage;
  }
});
