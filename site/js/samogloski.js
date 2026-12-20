// Zamiana polskiego tekstu na sekwencję samogłosek (np. "alokujące" -> "aouoe").
// Port 1:1 z budowa/samogloski.py — obie wersje przechodzą testy z testy/wektory_samogloski.json.

const SAMOGLOSKI = new Set("aąeęioóuy");
const MAPA = { "ó": "u", "ą": "o", "ę": "e" };
const LITERY = {
  A: "a", B: "e", C: "e", D: "e", E: "e", F: "e", G: "e", H: "a", I: "i",
  J: "o", K: "a", L: "e", "Ł": "e", M: "e", N: "e", O: "o", P: "e", R: "e",
  S: "e", T: "e", U: "u", W: "u", X: "i", Y: "ie", Z: "e",
};
const PRZEDROSTKI_U = new Set(["na", "za", "prze", "nie"]);
const ZMIEKCZENIE_WARIANT = new Set("rldt");
const LIMIT_WARIANTOW = 8;

export function parsujWyjatki(tresc) {
  const w = { slowa: new Map(), prefiksy: [] };
  for (let linia of tresc.split(/\r?\n/)) {
    linia = linia.split("#")[0].trim();
    if (!linia.includes("=")) continue;
    const i = linia.indexOf("=");
    let klucz = linia.slice(0, i).trim().toLowerCase().normalize("NFC");
    const lista = linia.slice(i + 1).split("|").map((v) => v.split(/\s+/).join(""));
    if (klucz.endsWith("*")) w.prefiksy.push([klucz.slice(0, -1), lista]);
    else w.slowa.set(klucz, lista);
  }
  w.prefiksy.sort((a, b) => b[0].length - a[0].length);
  return w;
}

function unikalne(seq, limit) {
  const out = [];
  for (const s of seq) {
    if (!out.includes(s)) {
      out.push(s);
      if (limit && out.length >= limit) break;
    }
  }
  return out;
}

function iloczyn(wybory) {
  let wynik = [""];
  for (const opcje of wybory) {
    const nowy = [];
    for (const a of wynik) for (const b of opcje) nowy.push(a + b);
    wynik = nowy;
  }
  return wynik;
}

function reguly(w, start = 0) {
  const wybory = [];
  const n = w.length;
  for (let i = start; i < n; i++) {
    const c = w[i];
    if (!SAMOGLOSKI.has(c)) continue;
    const poprz = i > 0 ? w[i - 1] : "";
    const nast = i + 1 < n ? w[i + 1] : "";
    if (c === "i" && poprz && !SAMOGLOSKI.has(poprz) && SAMOGLOSKI.has(nast)) {
      if (ZMIEKCZENIE_WARIANT.has(poprz) && nast !== "i") wybory.push(["", "i"]);
      continue;
    }
    if (c === "u" && (poprz === "a" || poprz === "e")) {
      if (PRZEDROSTKI_U.has(w.slice(0, i))) wybory.push(["u"]);
      else if (poprz === "a") { /* au -> a */ }
      else if (w.slice(i + 1) === "m" || w.slice(i + 1, i + 3) === "sz") wybory.push(["u"]);
      else if (i - 1 === 0) { /* eu na początku słowa -> e */ }
      else wybory.push(["", "u"]);
      continue;
    }
    wybory.push([MAPA[c] ?? c]);
  }
  return unikalne(iloczyn(wybory));
}

function token(tok, wyjatki) {
  const litery = [...tok.normalize("NFC")].filter((c) => /\p{L}/u.test(c)).join("");
  if (!litery) return [];
  const wielkie = litery === litery.toUpperCase() && litery !== litery.toLowerCase();
  if (wielkie && litery.length >= 2 && litery.length <= 5) {
    return [[...litery].map((c) => LITERY[c] ?? (reguly(c.toLowerCase())[0] || "")).join("")];
  }
  const w = litery.toLowerCase();
  if (wyjatki) {
    if (wyjatki.slowa.has(w)) return [...wyjatki.slowa.get(w)];
    for (const [prefiks, warianty] of wyjatki.prefiksy) {
      if (w.startsWith(prefiks)) {
        const reszta = reguly(w, prefiks.length);
        const out = [];
        for (const p of warianty) for (const r of reszta) out.push(p + r);
        return unikalne(out);
      }
    }
  }
  return reguly(w);
}

export function samogloski(tekst, wyjatki) {
  let wynik = [""];
  for (const tok of tekst.split(/[\s\-]+/)) {
    const warianty = token(tok, wyjatki).filter(Boolean);
    if (!warianty.length) continue;
    const nowy = [];
    for (const a of wynik) for (const b of warianty) nowy.push(a + b);
    wynik = unikalne(nowy, LIMIT_WARIANTOW);
  }
  return wynik.length === 1 && wynik[0] === "" ? [] : wynik;
}
