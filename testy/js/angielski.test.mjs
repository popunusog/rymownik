import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { samogloskiEn } from "../../site/js/angielski.js";

const korzen = new URL("../../", import.meta.url);
const slownik = JSON.parse(readFileSync(new URL("testy/fixtures/en_wymowa_mini.json", korzen), "utf8"));
const wektory = JSON.parse(readFileSync(new URL("testy/wektory_angielski.json", korzen), "utf8"));

for (const [tekst, oczekiwane] of wektory) {
  test(`EN wektor: ${tekst}`, () => assert.deepEqual(samogloskiEn(tekst, slownik).warianty, oczekiwane));
}

test("I know you woman zawiera a-o-u-o-e i jest pewne", () => {
  const w = samogloskiEn("I know you woman", slownik);
  assert.ok(w.warianty.includes("aouoe"));
  assert.equal(w.niepewne, false);
});

test("nieznane słowo: polskie reguły i niepewne", () => {
  const w = samogloskiEn("zzqoq", slownik);
  assert.deepEqual(w.warianty, ["o"]);
  assert.equal(w.niepewne, true);
});
