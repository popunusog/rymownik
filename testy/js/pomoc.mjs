// Wspólne pomoce testów: fałszywy fetch czytający dane z testy/fixtures/dane_mini.
import { readFileSync } from "node:fs";

export const KATALOG_MINI = new URL("../fixtures/dane_mini/", import.meta.url);

export function falszywyFetch(katalog = KATALOG_MINI, licznik = { n: 0 }, zepsuty = () => false) {
  return async (sciezka) => {
    licznik.n++;
    if (zepsuty(sciezka)) throw new Error("sieć leży");
    let tresc;
    try {
      tresc = readFileSync(new URL(sciezka.replace(/^dane\//, ""), katalog), "utf8");
    } catch {
      return { ok: false, status: 404, json: async () => ({}), text: async () => "" };
    }
    return { ok: true, status: 200, json: async () => JSON.parse(tresc), text: async () => tresc };
  };
}
