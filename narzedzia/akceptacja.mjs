// Raport akceptacyjny: top 30 w każdej zakładce dla wzorców kumpla, na prawdziwych danych z site/dane.
// Użycie: node narzedzia/akceptacja.mjs > docs/akceptacja-mvp.md
import { readFileSync } from "node:fs";
import { utworzMagazyn } from "../site/js/dane.js";
import { szukaj } from "../site/js/szukaj.js";
import { kombinacje } from "../site/js/kombinacje.js";

const dane = new URL("../site/dane/", import.meta.url);
const fetchFn = async (s) => {
  try {
    const t = readFileSync(new URL(s.replace(/^dane\//, ""), dane), "utf8");
    return { ok: true, status: 200, json: async () => JSON.parse(t), text: async () => t };
  } catch { return { ok: false, status: 404, json: async () => ({}), text: async () => "" }; }
};
const m = utworzMagazyn(fetchFn, "dane/");
const pula = await m.json("pula.json");
const krotkie = await m.json("krotkie.json");
const WZORCE = process.argv.slice(2).length ? process.argv.slice(2) : ["aouoe", "ooei", "ioo", "ieiy"];
const N = 30;
console.log(`# Akceptacja MVP — ${new Date().toISOString().slice(0, 10)}\n`);
console.log("Top 30 w każdej zakładce. Kumpel: zaznacz, co dobre, a co śmieci (albo po prostu używaj 👍/👎 na stronie).\n");
for (const wz of WZORCE) {
  const t0 = performance.now();
  const w = await szukaj(wz, { iy: false, ou: false, koncowka: false }, m, { globalne: {}, lokalne: {} }, []);
  const k2 = kombinacje(wz, pula, krotkie, { slow: 2 });
  const k3 = kombinacje(wz, pula, krotkie, { slow: 3 });
  const ms = Math.round(performance.now() - t0);
  console.log(`## ${wz.toUpperCase()}  (${ms} ms)\n`);
  const sekcje = [["1 słowo", w.zakladki["1"]], ["2 słowa", k2], ["3 słowa", k3], ["Nazwy PL", w.zakladki.pl]];
  for (const [nazwa, lista] of sekcje) {
    console.log(`**${nazwa}** (${lista.length}): ${lista.slice(0, N).map((p) => p.tekst).join(", ")}\n`);
  }
}
