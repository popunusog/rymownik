// Kombinacje 2–3 słów, których samogłoski razem dają wzorzec (np. "spokojnie mi" = o-o-e-i).

const KARA_ZA_SLOWO = 150;
const PREMIA_FRAZA = 300;

function* podzialy(wzorzec, czesci) {
  if (czesci === 1) {
    if (wzorzec.length) yield [wzorzec];
    return;
  }
  for (let i = 1; i <= wzorzec.length - czesci + 1; i++) {
    for (const reszta of podzialy(wzorzec.slice(i), czesci - 1)) yield [wzorzec.slice(0, i), ...reszta];
  }
}

export function kombinacje(wzorzec, pula, krotkie, opcje = {}) {
  const slow = opcje.slow ?? 2;
  const limit = opcje.limit ?? 500;
  const maxPowtorzen = opcje.maxPowtorzen ?? 2;
  let k = opcje.k ?? (slow === 2 ? 40 : 15);
  if (wzorzec.length > 8) k = Math.min(k, 10);
  const frazy = opcje.frazy ?? new Set();
  const globalne = opcje.oceny?.globalne ?? {};
  const lokalne = opcje.oceny?.lokalne ?? {};
  const kategoria = opcje.kategoria; // { formy: Set, pula } — każda kombinacja musi mieć słowo z kategorii

  const kandydaci = [];
  for (const czesci of podzialy(wzorzec, slow)) {
    // Z kategorią: połowa miejsc dla słów z kategorii, reszta zwykłe — razem nie więcej niż bez kategorii (szybkość).
    const zKat = czesci.map((c) => (kategoria ? kategoria.pula[c]?.slice(0, Math.ceil(k / 2)) ?? [] : []));
    const listy = czesci.map((c, i) => {
      if (!kategoria) return (c.length === 1 ? krotkie[c] : pula[c]?.slice(0, k)) ?? [];
      const juz = new Set(zKat[i].map(([t]) => t));
      const zwykle = ((c.length === 1 ? krotkie[c] : pula[c]?.slice(0, k - zKat[i].length)) ?? []).filter(([t]) => !juz.has(t));
      return [...zKat[i], ...zwykle];
    });
    if (listy.some((l) => !l.length)) continue;
    const wKategorii = (s) => kategoria.formy.has(s.toLowerCase());
    const wybor = (nr, slowa, minimum) => {
      if (nr === listy.length) {
        const tekst = slowa.join(" ");
        const klucz = tekst.toLowerCase();
        const g = globalne[klucz], l = lokalne[klucz];
        if (g === null || l === null) return;
        if (kategoria && !slowa.some(wKategorii)) return;
        const wynik = minimum - KARA_ZA_SLOWO * (slow - 1) + (frazy.has(klucz) ? PREMIA_FRAZA : 0) + (g ?? 0) + (l ?? 0);
        kandydaci.push({ tekst, wynik, slowa: [...slowa] });
        return;
      }
      // ostatnie miejsce, a jeszcze bez słowa z kategorii → tylko słowa z kategorii
      const lista = kategoria && nr === listy.length - 1 && !slowa.some(wKategorii) ? zKat[nr] : listy[nr];
      for (const [s, w] of lista) {
        if (slowa.includes(s)) continue;
        slowa.push(s);
        wybor(nr + 1, slowa, Math.min(minimum, w));
        slowa.pop();
      }
    };
    wybor(0, [], Infinity);
  }

  kandydaci.sort((a, b) => b.wynik - a.wynik || a.tekst.length - b.tekst.length || (a.tekst < b.tekst ? -1 : 1));
  const uzycia = new Map();
  const wynik = [];
  const widziane = new Set();
  for (const kand of kandydaci) {
    if (wynik.length >= limit) break;
    if (widziane.has(kand.tekst)) continue;
    if (kand.slowa.some((s) => (uzycia.get(s) ?? 0) >= maxPowtorzen)) continue;
    for (const s of kand.slowa) uzycia.set(s, (uzycia.get(s) ?? 0) + 1);
    widziane.add(kand.tekst);
    wynik.push({ tekst: kand.tekst, wynik: kand.wynik });
  }
  return wynik;
}
