// Wyszukiwanie po wzorcu samogłosek: tryby dokładny / luźny / joker / końcówka, podział na zakładki.

import { samogloski, parsujWyjatki } from "./samogloski.js";
import { samogloskiEn } from "./angielski.js";

export const FLAGI = { NAZWA_PL: 1, SLANG: 2, NIEPEWNE: 4, ZAGR: 8, EN: 16, FRAZA: 32, MOJE: 64, RAP: 128 };
export const BLAD_BRAK_SAMOGLOSEK = "Nie znaleziono samogłosek";
export const BLAD_SIECI = "Nie udało się pobrać danych — spróbuj ponownie";
export const BLAD_KONCOWKA = "Przy „Rym tylko na końcu” wpisz co najmniej 2 samogłoski (bez „?”) — inaczej to pół słownika";
const SAMOGLOSKI = ["a", "e", "i", "o", "u", "y"];
const MAPA = { "ą": "o", "ę": "e", "ó": "u" };
const LIMIT_WZORCOW = 256;
const WYNIK_MOJE = 900;

export function parsujWzorzec(wejscie) {
  const czyste = wejscie.toLowerCase().replace(/[\s,\-]+/g, "");
  if (!czyste || !/^[aąeęioóuy?]+$/.test(czyste)) return null;
  return [...czyste].map((c) => MAPA[c] ?? c).join("");
}

export function rozwin(wzorzec, { iy = false, ou = false } = {}) {
  const opcje = [...wzorzec].map((c) => {
    if (c === "?") return SAMOGLOSKI;
    if (iy && (c === "i" || c === "y")) return ["i", "y"];
    if (ou && (c === "o" || c === "u")) return ["o", "u"];
    return [c];
  });
  let wynik = [""];
  let obciete = false;
  for (const o of opcje) {
    const nowy = [];
    for (const a of wynik) for (const b of o) nowy.push(a + b);
    wynik = nowy;
    if (wynik.length > LIMIT_WZORCOW) {
      wynik = wynik.slice(0, LIMIT_WZORCOW);
      obciete = true;
    }
  }
  Object.defineProperty(wynik, "obciete", { value: obciete }); // niewyliczalne — tablica dalej porównuje się jak zwykła
  return wynik;
}

export function kluczShardu(wzorzec, klucze, rodzaj) {
  const zbior = klucze instanceof Set ? klucze : new Set(klucze);
  for (let n = Math.min(wzorzec.length, 8); n > 0; n--) {
    const k = rodzaj === "p" ? wzorzec.slice(0, n) : wzorzec.slice(-n);
    if (zbior.has(k)) return k;
  }
  return null;
}

function zakladkaDla(flagi) {
  if (flagi & FLAGI.FRAZA) return "frazy";
  if (flagi & FLAGI.EN) return "en";
  if (flagi & FLAGI.ZAGR) return "zagr";
  if (flagi & FLAGI.NAZWA_PL) return "pl";
  return "1";
}

function pusteZakladki() {
  return { "1": [], pl: [], zagr: [], en: [], frazy: [], rap: [] };
}

async function wyjatki(magazyn) {
  if (!magazyn._wyjatki) {
    magazyn._wyjatki = magazyn.tekst("wyjatki.txt").then(parsujWyjatki);
    magazyn._wyjatki.catch(() => { magazyn._wyjatki = null; });
  }
  return magazyn._wyjatki;
}

// Zwraca listę [wzorzec, [[tekst, wynik, flagi], ...]] pasujących do zapytania.
async function zbierz(wzorce, koncowka, magazyn) {
  const manifest = await magazyn.manifest();
  const pary = [];
  if (!koncowka) {
    const klucze = new Set(manifest.p || []);
    const potrzebne = new Map();
    for (const w of wzorce) {
      const k = kluczShardu(w, klucze, "p");
      if (k) potrzebne.set(k, [...(potrzebne.get(k) || []), w]);
    }
    const shardy = await Promise.all([...potrzebne.keys()].map((k) => magazyn.shard("p", k)));
    [...potrzebne.values()].forEach((ws, i) => {
      for (const w of ws) if (shardy[i][w]) pary.push([w, shardy[i][w]]);
    });
    return pary;
  }
  const klucze = manifest.k || [];
  const zbiorK = new Set(klucze);
  const potrzebne = new Set();
  for (const q of wzorce) {
    for (const k of klucze) if (k.endsWith(q)) potrzebne.add(k);
    const k = kluczShardu(q, zbiorK, "k");
    if (k) potrzebne.add(k);
  }
  const lista = [...potrzebne];
  const shardy = await Promise.all(lista.map((k) => magazyn.shard("k", k)));
  for (const shard of shardy) {
    for (const [w, pozycje] of Object.entries(shard)) {
      if (wzorce.some((q) => w.endsWith(q))) pary.push([w, pozycje]);
    }
  }
  return pary;
}

export async function szukaj(wejscie, opcje, magazyn, oceny = { globalne: {}, lokalne: {} }, mojeSlowa = []) {
  const wynik = { wzorce: [], wykryte: null, blad: null, obciete: false, zakladki: pusteZakladki() };
  let wyj;
  try {
    wyj = await wyjatki(magazyn);
  } catch {
    wynik.blad = BLAD_SIECI;
    return wynik;
  }
  let wykryte = parsujWzorzec(wejscie);
  if (wykryte === null && opcje.en) {
    try {
      wykryte = samogloskiEn(wejscie, await magazyn.json("en_wymowa.json"), wyj).warianty[0] ?? null;
    } catch {
      wynik.blad = BLAD_SIECI;
      return wynik;
    }
  } else if (wykryte === null) {
    wykryte = samogloski(wejscie, wyj)[0] ?? null;
  }
  if (!wykryte) {
    wynik.blad = BLAD_BRAK_SAMOGLOSEK;
    return wynik;
  }
  wynik.wykryte = wykryte;
  if (opcje.koncowka && wykryte.replace(/\?/g, "").length < 2) {
    wynik.blad = BLAD_KONCOWKA;
    return wynik;
  }
  wynik.wzorce = rozwin(wykryte, opcje);
  wynik.obciete = wynik.wzorce.obciete;

  let pary;
  try {
    pary = await zbierz(wynik.wzorce, !!opcje.koncowka, magazyn);
  } catch {
    wynik.blad = BLAD_SIECI;
    return wynik;
  }

  const pasuje = (w) => (opcje.koncowka ? wynik.wzorce.some((q) => w.endsWith(q)) : wynik.wzorce.includes(w));
  for (const tekst of mojeSlowa) {
    const w = samogloski(tekst, wyj).find(pasuje);
    if (w) pary.push([w, [[tekst, WYNIK_MOJE, FLAGI.MOJE]]]);
  }

  const globalne = oceny.globalne || {};
  const lokalne = oceny.lokalne || {};
  const najlepsze = { "1": new Map(), pl: new Map(), zagr: new Map(), en: new Map(), frazy: new Map(), rap: new Map() };
  for (const [wz, pozycje] of pary) {
    for (const [tekst, wyn, flagi, podpisRap] of pozycje) {
      const klucz = tekst.toLowerCase();
      const g = globalne[klucz];
      const l = lokalne[klucz];
      if (g === null || l === null) continue;
      const punkty = wyn + (g ?? 0) + (l ?? 0);
      const poz = { tekst, wynik: punkty, flagi, wzorzec: wz, rap: podpisRap ?? null };
      for (const nazwa of flagi & FLAGI.RAP ? [zakladkaDla(flagi), "rap"] : [zakladkaDla(flagi)]) {
        const mapa = najlepsze[nazwa];
        const stare = mapa.get(tekst);
        if (!stare || punkty > stare.wynik) mapa.set(tekst, poz);
      }
    }
  }
  for (const [nazwa, mapa] of Object.entries(najlepsze)) {
    wynik.zakladki[nazwa] = [...mapa.values()].sort(
      (a, b) => b.wynik - a.wynik || a.tekst.length - b.tekst.length || (a.tekst < b.tekst ? -1 : 1),
    );
  }
  return wynik;
}

export function filtruj(pozycje, { konczy = "", zaczyna = "", zawiera = "" } = {}) {
  const k = konczy.toLowerCase(), z = zaczyna.toLowerCase(), s = zawiera.toLowerCase();
  return pozycje.filter((p) => {
    const t = p.tekst.toLowerCase();
    return (!k || t.endsWith(k)) && (!z || t.startsWith(z)) && (!s || t.includes(s));
  });
}
