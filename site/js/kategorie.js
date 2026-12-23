// Kategorie słów (Słowosieć): podpowiedzi do pola „Kategoria”, wczytanie zbioru form, filtrowanie wyników.

import { samogloski } from "./samogloski.js";

// Pliki: dane/kategorie/s/<kod 1. litery>.json, k/<id>.json, odmiany.json (format: budowa/kategorie.py).

export async function podpowiedzi(tekst, magazyn, limit = 8) {
  const klucz = tekst.trim().toLowerCase();
  if (!klucz) return [];
  const slownik = await magazyn.json(`kategorie/s/${klucz.codePointAt(0)}.json`);
  const dokladne = slownik[klucz] ?? [];
  const reszta = Object.keys(slownik)
    .filter((k) => k !== klucz && k.startsWith(klucz))
    .sort((a, b) => a.length - b.length || (a < b ? -1 : 1))
    .flatMap((k) => slownik[k].filter((w) => !w[5])) // skróty do kategorii nadrzędnych tylko przy pełnym słowie
    .sort((a, b) => b[4] - a[4]); // sort stabilny: przy równym rozmiarze krótszy klucz pierwszy
  const wynik = [];
  const widziane = new Set();
  for (const [id, nazwa, opis, przyklady, rozmiar] of [...dokladne, ...reszta]) {
    if (widziane.has(id)) continue;
    widziane.add(id);
    wynik.push({ id, nazwa, opis, przyklady, rozmiar });
    if (wynik.length >= limit) break;
  }
  return wynik;
}

export function rozwinFormy(lista, odmiany) {
  const formy = new Set();
  for (const [lemat, nr] of lista) {
    const l = lemat.toLowerCase();
    formy.add(l);
    const wzor = odmiany[nr];
    if (nr < 0 || !wzor) continue;
    const rdzen = l.slice(0, l.length - wzor[0]);
    for (const k of wzor[1]) formy.add(rdzen + k);
  }
  return formy;
}

export async function wczytajKategorie(id, magazyn) {
  const [plik, odmiany] = await Promise.all([
    magazyn.json(`kategorie/k/${id}.json`),
    magazyn.json("kategorie/odmiany.json"),
  ]);
  if (!plik?.l) return null;
  return { id: Number(id), nazwa: plik.n, opis: plik.o, formy: rozwinFormy(plik.l, Array.isArray(odmiany) ? odmiany : []) };
}

export function pasuje(tekst, formy) {
  const t = tekst.toLowerCase();
  return formy.has(t) || t.split(/\s+/).some((s) => formy.has(s));
}

export function zawez(zakladki, formy) {
  return Object.fromEntries(Object.entries(zakladki).map(([nazwa, lista]) => [nazwa, lista.filter((p) => pasuje(p.tekst, formy))]));
}

export function opisPodpowiedzi({ nazwa, opis, przyklady }) {
  const o = (opis ?? "").trim().replace(/\.$/, "");
  const np = przyklady?.length ? ` (np. ${przyklady.join(", ")})` : "";
  return `${nazwa}${o ? `: ${o}` : ""}${np}`;
}

// Kandydaci do kombinacji: słowa kategorii pogrupowane po wzorcu samogłosek, najlepsze pierwsze.
// Słowa spoza puli dostają wynik 0; przy ogromnej kategorii (> maks form) pomijamy je, żeby nie liczyć samogłosek setek tysięcy słów.
export function pulaKategorii(formy, pula, krotkie, wyjatki, maks = 20000) {
  const wynik = {};
  const znane = new Set();
  for (const zrodlo of [pula, krotkie]) {
    for (const [wz, lista] of Object.entries(zrodlo)) {
      for (const [t, w] of lista) {
        if (!formy.has(t.toLowerCase()) || znane.has(t)) continue;
        znane.add(t);
        (wynik[wz] ??= []).push([t, w]);
      }
    }
  }
  if (formy.size <= maks) {
    for (const f of formy) {
      if (znane.has(f) || f.includes(" ")) continue;
      const wz = samogloski(f, wyjatki)[0];
      if (wz) (wynik[wz] ??= []).push([f, 0]);
    }
  }
  for (const lista of Object.values(wynik)) lista.sort((a, b) => b[1] - a[1]);
  return wynik;
}
