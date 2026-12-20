// Pamięć w przeglądarce: notatnik, historia, oceny 👍/👎, moje słowa. Klucz localStorage: "rymownik.v1".
// Gdy localStorage nie działa (tryb prywatny, brak miejsca), wszystko działa dalej w pamięci, a dziala = false.

const KLUCZ = "rymownik.v1";
const MAKS_HISTORIA = 30;
const PODBICIE = 200;

function pustyStan() {
  return { notatnik: {}, historia: [], oceny: [], mojeSlowa: [] };
}

function dzis() {
  return new Date().toISOString().slice(0, 10);
}

function domyslnyStorage() {
  try {
    return globalThis.localStorage ?? null; // samo odczytanie rzuca SecurityError przy zablokowanych danych stron
  } catch {
    return null;
  }
}

export function utworzPamiec(storage = domyslnyStorage()) {
  let dziala = !!storage;
  let stan = pustyStan();
  if (storage) {
    try {
      const zapis = storage.getItem(KLUCZ);
      if (zapis) stan = { ...pustyStan(), ...JSON.parse(zapis) };
    } catch {
      dziala = false;
    }
  }

  function zapisz() {
    if (!storage) return;
    try {
      storage.setItem(KLUCZ, JSON.stringify(stan));
    } catch {
      api.dziala = false;
    }
  }

  const api = {
    dziala,
    dodajDoNotatnika(wzorzec, tekst) {
      const lista = (stan.notatnik[wzorzec] ||= []);
      if (!lista.includes(tekst)) lista.push(tekst);
      zapisz();
    },
    usunZNotatnika(wzorzec, tekst) {
      const lista = stan.notatnik[wzorzec] || [];
      stan.notatnik[wzorzec] = lista.filter((t) => t !== tekst);
      if (!stan.notatnik[wzorzec].length) delete stan.notatnik[wzorzec];
      zapisz();
    },
    notatnik: () => structuredClone(stan.notatnik),
    dodajHistorie(wzorzec) {
      stan.historia = [wzorzec, ...stan.historia.filter((w) => w !== wzorzec)].slice(0, MAKS_HISTORIA);
      zapisz();
    },
    historia: () => [...stan.historia],
    ocen(wzorzec, tekst, ocena, zakladka) {
      const klucz = tekst.toLowerCase();
      stan.oceny = stan.oceny.filter((o) => o.tekst.toLowerCase() !== klucz);
      stan.oceny.push({ wzorzec, tekst, ocena, zakladka, data: dzis() });
      zapisz();
    },
    cofnijOcene(tekst) {
      const klucz = tekst.toLowerCase();
      stan.oceny = stan.oceny.filter((o) => o.tekst.toLowerCase() !== klucz);
      zapisz();
    },
    ocena(tekst) {
      return stan.oceny.find((o) => o.tekst.toLowerCase() === tekst.toLowerCase())?.ocena ?? 0;
    },
    ocenyLokalne() {
      const wynik = {};
      for (const o of stan.oceny) wynik[o.tekst.toLowerCase()] = o.ocena < 0 ? null : PODBICIE;
      return wynik;
    },
    eksportOcen: () => JSON.stringify({ wersja: 1, oceny: stan.oceny }, null, 1),
    dodajMojeSlowo(tekst) {
      const t = tekst.trim();
      if (t && !stan.mojeSlowa.includes(t)) stan.mojeSlowa.push(t);
      zapisz();
    },
    usunMojeSlowo(tekst) {
      stan.mojeSlowa = stan.mojeSlowa.filter((t) => t !== tekst);
      zapisz();
    },
    mojeSlowa: () => [...stan.mojeSlowa],
    eksportNotatnikaTxt() {
      const kolejnosc = [...stan.historia.filter((w) => stan.notatnik[w]), ...Object.keys(stan.notatnik).filter((w) => !stan.historia.includes(w))];
      return kolejnosc.map((w) => `== ${w.toUpperCase()} ==\n${stan.notatnik[w].join("\n")}\n`).join("\n");
    },
    kopia: () => JSON.stringify({ rymownik: 1, ...stan }),
    przywroc(json) {
      const dane = JSON.parse(json);
      if (!dane || typeof dane !== "object" || !dane.rymownik) throw new Error("To nie jest kopia Rymownika");
      const { rymownik, ...reszta } = dane;
      stan = { ...pustyStan(), ...reszta };
      zapisz();
    },
  };
  return api;
}
