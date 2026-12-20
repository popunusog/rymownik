// Angielska wymowa wpisanego tekstu (przełącznik "EN"): słownik dane/en_wymowa.json, wygenerowany z CMUdict.
// Słowa spoza słownika czytamy polskimi regułami i oznaczamy jako niepewne.

import { samogloski } from "./samogloski.js";

const LIMIT = 8;

export function samogloskiEn(tekst, slownik, wyjatki) {
  let wynik = [""];
  let niepewne = false;
  for (const surowy of tekst.split(/[\s\-]+/)) {
    const tok = surowy.normalize("NFKD").replace(/[^A-Za-z']/g, "").toLowerCase();
    if (!tok) continue;
    let warianty = slownik[tok];
    if (!warianty) {
      warianty = samogloski(tok, wyjatki);
      niepewne = true;
    }
    warianty = warianty.filter(Boolean);
    if (!warianty.length) continue;
    const nowe = [];
    for (const a of wynik) for (const b of warianty) if (!nowe.includes(a + b)) nowe.push(a + b);
    wynik = nowe.slice(0, LIMIT);
  }
  return { warianty: wynik.length === 1 && wynik[0] === "" ? [] : wynik, niepewne };
}
