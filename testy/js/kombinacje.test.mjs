import { test } from "node:test";
import assert from "node:assert/strict";
import { kombinacje } from "../../site/js/kombinacje.js";

const pula = {
  ooe: [["spokojnie", 450], ["ostrożnie", 380], ["dobrze", 300]],
  oo: [["słowo", 500], ["sporo", 400], ["mocno", 420]],
  ei: [["dzieci", 450], ["leci", 300]],
  oe: [["może", 600], ["sobie", 550]],
  ie: [["imię", 400]],
};
const krotkie = { i: [["mi", 700], ["ci", 650], ["nic", 640]], e: [["nie", 750], ["się", 740]], o: [["to", 760], ["co", 740]] };

test("ooei daje 'spokojnie mi'", () => {
  const w = kombinacje("ooei", pula, krotkie, { slow: 2 });
  assert.ok(w.some((k) => k.tekst === "spokojnie mi"));
  assert.ok(w.some((k) => k.tekst === "słowo dzieci"));
});

test("żadne słowo nie występuje więcej niż 2 razy", () => {
  const w = kombinacje("ooei", pula, krotkie, { slow: 2 });
  const licz = {};
  for (const k of w) for (const s of k.tekst.split(" ")) licz[s] = (licz[s] || 0) + 1;
  assert.ok(Object.values(licz).every((n) => n <= 2), JSON.stringify(licz));
});

test("limit jest respektowany", () => {
  assert.ok(kombinacje("ooei", pula, krotkie, { slow: 2, limit: 3 }).length <= 3);
});

test("slow: 3 daje tylko trzy słowa", () => {
  const w = kombinacje("ooei", pula, krotkie, { slow: 3, maxPowtorzen: 99 });
  assert.ok(w.length > 0);
  assert.ok(w.every((k) => k.tekst.split(" ").length === 3));
});

test("sortowanie od najlepszego wyniku, kara za liczbę słów", () => {
  const w = kombinacje("ooei", pula, krotkie, { slow: 2 });
  for (let i = 1; i < w.length; i++) assert.ok(w[i - 1].wynik >= w[i].wynik);
  const sm = w.find((k) => k.tekst === "spokojnie mi");
  assert.equal(sm.wynik, 450 - 150);
});

test("premia za prawdziwą frazę", () => {
  const w = kombinacje("ooei", pula, krotkie, { slow: 2, frazy: new Set(["dobrze mi"]) });
  assert.equal(w.find((k) => k.tekst === "dobrze mi").wynik, 300 - 150 + 300);
});

test("ocena null usuwa kombinację, liczba ją przesuwa", () => {
  const oceny = { globalne: { "spokojnie mi": null }, lokalne: { "słowo dzieci": 100 } };
  const w = kombinacje("ooei", pula, krotkie, { slow: 2, oceny });
  assert.ok(!w.some((k) => k.tekst === "spokojnie mi"));
  assert.equal(w.find((k) => k.tekst === "słowo dzieci").wynik, 450 - 150 + 100);
});

test("12 samogłosek liczy się szybko i nie wiesza", () => {
  const duza = {};
  const v = "aeiouy";
  for (let i = 0; i < 3000; i++) {
    const wz = Array.from({ length: 2 + (i % 5) }, (_, j) => v[(i * 7 + j * 3) % 6]).join("");
    (duza[wz] ||= []).push([`s${i}`, 1000 - (i % 1000)]);
  }
  const t = performance.now();
  kombinacje("aeiouyaeiouy", duza, krotkie, { slow: 3 });
  kombinacje("aeiouyaeiouy", duza, krotkie, { slow: 2 });
  assert.ok(performance.now() - t < 200);
});

test("brak pasujących słów daje pustą listę", () => {
  assert.deepEqual(kombinacje("yyyy", pula, krotkie, { slow: 2 }), []);
});

test("to samo słowo nie powtarza się w jednej kombinacji", () => {
  const w = kombinacje("ooo", { oo: [["słowo", 500]] }, { o: [["to", 760], ["co", 740], ["do", 730]] }, { slow: 3, maxPowtorzen: 99 });
  assert.ok(w.length > 0);
  assert.ok(w.every((k) => new Set(k.tekst.split(" ")).size === k.tekst.split(" ").length), JSON.stringify(w));
});

test("kategoria: każda kombinacja ma słowo z kategorii, jednosamogłoskowe też trafiają", () => {
  const pulaK = { oa: [["woda", 500]] };
  const krotkieK = { o: [["to", 760], ["co", 740]], a: [["ta", 700], ["na", 734]] };
  const kategoria = { formy: new Set(["sok", "woda"]), pula: { o: [["sok", 0]], oa: [["woda", 500]] } };
  const w = kombinacje("oa", pulaK, krotkieK, { slow: 2, kategoria });
  assert.ok(w.length > 0);
  assert.ok(w.some((k) => k.tekst === "sok na"));
  assert.ok(w.every((k) => k.tekst.split(" ").some((s) => kategoria.formy.has(s))), JSON.stringify(w));
});

test("kategoria: bez opcji wynik jak dotąd", () => {
  const bez = kombinacje("ooei", pula, krotkie, { slow: 2 });
  const zPusta = kombinacje("ooei", pula, krotkie, { slow: 2, kategoria: undefined });
  assert.deepEqual(zPusta, bez);
});

test("kategoria: słowo z kategorii tylko na ostatnim miejscu też trafia (przycinanie nie gubi)", () => {
  const krotkieK = { o: [["to", 760]], a: [["ta", 700], ["na", 734]] };
  const kategoria = { formy: new Set(["sok", "woda"]), pula: { o: [["sok", 0]], oa: [["woda", 500]] } };
  const w = kombinacje("ao", {}, krotkieK, { slow: 2, kategoria });
  assert.deepEqual(w.map((k) => k.tekst).sort(), ["na sok", "ta sok"]);
  const w3 = kombinacje("aoa", { oa: [["woda", 500]] }, krotkieK, { slow: 3, kategoria, maxPowtorzen: 99 });
  assert.ok(w3.some((k) => k.tekst === "na sok ta"));
  assert.ok(w3.every((k) => k.tekst.split(" ").some((s) => kategoria.formy.has(s))));
});
