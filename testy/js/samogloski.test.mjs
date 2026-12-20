import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { samogloski, parsujWyjatki } from "../../site/js/samogloski.js";

const korzen = new URL("../../", import.meta.url);
const wektory = JSON.parse(readFileSync(new URL("testy/wektory_samogloski.json", korzen), "utf8"));
const wyjatki = parsujWyjatki(readFileSync(new URL("zrodla/wyjatki.txt", korzen), "utf8"));

for (const [tekst, oczekiwane] of wektory) {
  test(`wektor: ${tekst}`, () => {
    assert.deepEqual(samogloski(tekst, wyjatki), oczekiwane);
  });
}

test("wyjątek całego słowa wygrywa z prefiksem", () => {
  const w = parsujWyjatki("bio* = i o\nbiologia = o o a\n");
  assert.deepEqual(samogloski("biologia", w), ["ooa"]);
});

test("wiele wariantów z pliku", () => {
  const w = parsujWyjatki("# komentarz\nzeus = e u | e\n");
  assert.deepEqual(samogloski("Zeus", w), ["eu", "e"]);
});

test("bez wyjątków działa", () => {
  assert.deepEqual(samogloski("alokujące"), ["aouoe"]);
});
