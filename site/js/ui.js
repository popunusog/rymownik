// Interfejs strony: łączy wyszukiwanie, kombinacje i pamięć z DOM.

import { utworzMagazyn } from "./dane.js";
import { szukaj, filtruj, FLAGI } from "./szukaj.js";
import { kombinacje } from "./kombinacje.js";
import { utworzPamiec } from "./pamiec.js";
import { samogloski, parsujWyjatki } from "./samogloski.js";

const $ = (id) => document.getElementById(id);
const magazyn = utworzMagazyn();
const pamiec = utworzPamiec();
const ZAKLADKI = [
  ["1", "1 słowo"], ["2", "2 słowa"], ["3", "3 słowa"], ["rap", "🎤 Quebo / Taco"], ["frazy", "Frazy"],
  ["pl", "Nazwy polskie"], ["zagr", "Nazwy zagraniczne"], ["en", "Angielskie"], ["notatnik", "★ Notatnik"],
];
const UKRYWANE_GDY_PUSTE = new Set(["frazy", "zagr", "en", "rap"]);
const PORCJA = 100;
const SAMOGLOSKI = ["a", "e", "i", "o", "u", "y"];
const MAKS_WZORCOW_KOMBINACJI = 16;

const stan = {
  zakladka: "1",
  wyniki: null,
  kombi: { "2": [], "3": [] },
  pokazane: 0,
  lista: [],
  globalne: {},
  pula: null,
  krotkie: null,
  pulaEn: null,
  krotkieEn: null,
  kombiEn: [],
  zapytanie: 0,
};

// ---------- dźwięk 👍 ----------
const dzwiek = new Audio("dzwieki/zatwierdz.mp3");
dzwiek.preload = "auto";
let dzwiekWlaczony = (() => {
  try { return localStorage.getItem("rymownik.dzwiek") !== "0"; } catch { return true; }
})();
function odswiezPrzyciskDzwieku() {
  $("dzwiek").textContent = dzwiekWlaczony ? "🔊" : "🔇";
  $("dzwiek").setAttribute("aria-pressed", String(dzwiekWlaczony));
}
function zagraj() {
  if (!dzwiekWlaczony) return;
  dzwiek.currentTime = 0;
  dzwiek.play().catch(() => {});
}

// ---------- drobiazgi ----------
let toastTimer;
function toast(tekst) {
  const t = $("toast");
  t.textContent = tekst;
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { t.hidden = true; }, 1400);
}

async function kopiuj(tekst) {
  try {
    await navigator.clipboard.writeText(tekst);
  } catch {
    const ta = document.createElement("textarea");
    ta.value = tekst;
    document.body.append(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
  }
  toast(`Skopiowano: ${tekst}`);
}

function pobierzPlik(nazwa, tresc, typ = "text/plain") {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([tresc], { type: `${typ};charset=utf-8` }));
  a.download = nazwa;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function dzis() {
  return new Date().toISOString().slice(0, 10);
}

function opcje() {
  return {
    iy: $("opt-iy").checked,
    ou: $("opt-ou").checked,
    koncowka: $("opt-koncowka").checked,
    en: $("opt-en").checked,
  };
}

function ocenyDoSzukania() {
  return { globalne: stan.globalne, lokalne: pamiec.ocenyLokalne() };
}

// ---------- chipy samogłosek ----------
function rysujChipy(wzorzec) {
  const box = $("chipy");
  box.replaceChildren();
  if (!wzorzec) return;
  [...wzorzec].forEach((litera, i) => {
    const chip = document.createElement("span");
    chip.className = "chip";
    const b = document.createElement("button");
    b.type = "button";
    b.className = "litera";
    b.textContent = litera;
    b.title = "Zmień samogłoskę";
    b.onclick = () => {
      const kolejna = litera === "?" ? "a" : SAMOGLOSKI[(SAMOGLOSKI.indexOf(litera) + 1) % 6];
      ustawWzorzec(wzorzec.slice(0, i) + kolejna + wzorzec.slice(i + 1));
    };
    const x = document.createElement("button");
    x.type = "button";
    x.className = "usun";
    x.textContent = "×";
    x.title = "Usuń";
    x.onclick = () => ustawWzorzec(wzorzec.slice(0, i) + wzorzec.slice(i + 1));
    chip.append(b, x);
    box.append(chip);
  });
}

function ustawWzorzec(wz) {
  $("pole").value = [...wz].join(" ");
  uruchomSzukanie(0);
}

// ---------- zakładki ----------
function licznik(nazwa) {
  if (nazwa === "notatnik") return Object.values(pamiec.notatnik()).reduce((s, l) => s + l.length, 0);
  if (nazwa === "2" || nazwa === "3") return stan.kombi[nazwa].length;
  if (nazwa === "en") return (stan.wyniki?.zakladki.en?.length ?? 0) + stan.kombiEn.length;
  return stan.wyniki?.zakladki[nazwa]?.length ?? 0;
}

function rysujZakladki() {
  const nav = $("zakladki");
  nav.replaceChildren();
  for (const [nazwa, etykieta] of ZAKLADKI) {
    const n = licznik(nazwa);
    if (UKRYWANE_GDY_PUSTE.has(nazwa) && n === 0 && stan.zakladka !== nazwa) continue;
    const b = document.createElement("button");
    b.type = "button";
    b.setAttribute("role", "tab");
    b.setAttribute("aria-selected", String(stan.zakladka === nazwa));
    b.innerHTML = `${etykieta}<span class="licznik">${n}</span>`;
    b.onclick = () => { stan.zakladka = nazwa; rysujZakladki(); rysujListe(); };
    nav.append(b);
  }
}

// ---------- lista wyników ----------
function tagi(flagi) {
  const t = [];
  if (flagi & FLAGI.SLANG) t.push(["slang", "slang"]);
  if (flagi & FLAGI.MOJE) t.push(["moje", "moje"]);
  if (flagi & (FLAGI.NIEPEWNE | FLAGI.ZAGR | FLAGI.EN)) t.push(["", "sprawdź na ucho"]);
  return t;
}

function wiersz(poz, wzorzec) {
  const li = document.createElement("li");
  li.className = "wiersz";
  const tekst = document.createElement("button");
  tekst.type = "button";
  tekst.className = "tekst";
  tekst.textContent = poz.tekst;
  tekst.title = "Kliknij, żeby skopiować";
  tekst.onclick = () => kopiuj(poz.tekst);
  for (const [klasa, nazwa] of tagi(poz.flagi ?? 0)) {
    const s = document.createElement("span");
    s.className = `tag ${klasa}`;
    s.textContent = nazwa;
    tekst.append(s);
  }
  if (poz.rap) {
    const p = document.createElement("span");
    p.className = "podpis-rap";
    p.textContent = `🎤 ${poz.rap}`;
    p.title = "Kto użył tego w tekście (wg tekstowo.pl)";
    tekst.append(p);
  }
  const wNotatniku = (pamiec.notatnik()[wzorzec] || []).includes(poz.tekst);
  const gwiazdka = maly(wNotatniku ? "★" : "☆", wNotatniku, "Do notatnika", () => {
    if ((pamiec.notatnik()[wzorzec] || []).includes(poz.tekst)) pamiec.usunZNotatnika(wzorzec, poz.tekst);
    else { pamiec.dodajDoNotatnika(wzorzec, poz.tekst); toast("Dodano do notatnika"); }
    const teraz = (pamiec.notatnik()[wzorzec] || []).includes(poz.tekst);
    gwiazdka.textContent = teraz ? "★" : "☆";
    gwiazdka.classList.toggle("aktywny", teraz);
    rysujZakladki();
    if (stan.zakladka === "notatnik") rysujListe();
  });
  const ocena = pamiec.ocena(poz.tekst);
  const lapka = maly("👍", ocena > 0, "Dobre", () => {
    if (pamiec.ocena(poz.tekst) > 0) {
      pamiec.cofnijOcene(poz.tekst);
      lapka.classList.remove("aktywny");
    } else {
      pamiec.ocen(wzorzec, poz.tekst, 1, stan.zakladka);
      lapka.classList.add("aktywny");
      zagraj();
    }
  });
  const kciuk = maly("👎", false, "Słabe — ukryj", () => {
    pamiec.ocen(wzorzec, poz.tekst, -1, stan.zakladka);
    li.remove();
    toast("Ukryto");
  });
  li.append(tekst, gwiazdka, lapka, kciuk);
  return li;
}

function maly(znak, aktywny, tytul, onclick) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = `male${aktywny ? " aktywny" : ""}`;
  b.textContent = znak;
  b.title = tytul;
  b.onclick = onclick;
  return b;
}

function biezacaLista() {
  const ukryte = pamiec.ocenyLokalne();
  let lista;
  if (stan.zakladka === "notatnik") {
    lista = [];
    for (const [wz, teksty] of Object.entries(pamiec.notatnik())) {
      lista.push({ naglowek: wz.toUpperCase() });
      for (const t of teksty) lista.push({ tekst: t, wynik: 0, flagi: 0, wzorzec: wz });
    }
    return lista;
  }
  if (stan.zakladka === "2" || stan.zakladka === "3") lista = stan.kombi[stan.zakladka];
  else if (stan.zakladka === "en") lista = [...(stan.wyniki?.zakladki.en ?? []), ...stan.kombiEn];
  else lista = stan.wyniki?.zakladki[stan.zakladka] ?? [];
  lista = lista.filter((p) => ukryte[p.tekst.toLowerCase()] !== null);
  return filtruj(lista, { konczy: $("f-konczy").value, zaczyna: $("f-zaczyna").value, zawiera: $("f-zawiera").value });
}

function rysujListe() {
  stan.lista = biezacaLista();
  stan.pokazane = 0;
  $("wyniki").replaceChildren();
  rysujStan();
  dorysuj();
}

function dorysuj() {
  const ul = $("wyniki");
  const wzorzec = stan.wyniki?.wykryte ?? "";
  const kawalek = stan.lista.slice(stan.pokazane, stan.pokazane + PORCJA);
  for (const poz of kawalek) {
    if (poz.naglowek) {
      const li = document.createElement("li");
      li.className = "naglowek-grupy";
      li.textContent = `== ${poz.naglowek} ==`;
      ul.append(li);
    } else {
      ul.append(wiersz(poz, poz.wzorzec && stan.zakladka === "notatnik" ? poz.wzorzec : wzorzec));
    }
  }
  stan.pokazane += kawalek.length;
}

new IntersectionObserver((wpisy) => {
  if (wpisy.some((w) => w.isIntersecting) && stan.pokazane < stan.lista.length) dorysuj();
}, { rootMargin: "600px" }).observe($("wiecej"));

function rysujStan(tekst) {
  const el = $("stan");
  el.replaceChildren();
  const w = stan.wyniki;
  if (tekst) { el.textContent = tekst; return; }
  if (!w) { el.textContent = "Wpisz słowo albo samogłoski, np. „a o u o e”."; return; }
  if (w.blad) {
    el.textContent = w.blad;
    if (w.blad.startsWith("Nie udało się")) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = "Spróbuj ponownie";
      b.onclick = () => uruchomSzukanie(0);
      el.append(b);
    }
    return;
  }
  if (stan.zakladka === "notatnik" && !stan.lista.length) { el.textContent = "Notatnik jest pusty — dodawaj gwiazdką ☆."; return; }
  if ((stan.zakladka === "2" || stan.zakladka === "3") && opcje().koncowka) {
    el.textContent = "Kombinacje 2–3 słów działają tylko bez opcji „Rym tylko na końcu”.";
    return;
  }
  el.textContent = stan.lista.length ? `${stan.lista.length} wyników · wzorzec ${w.wykryte.toUpperCase()}` : "Brak wyników";
  if (w.obciete) el.textContent += " · za dużo „?” — pokazuję tylko część, zamień kilka jokerów na samogłoski";
}

// ---------- historia, moje słowa ----------
function rysujHistorie() {
  const box = $("historia");
  box.replaceChildren();
  for (const wz of pamiec.historia()) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = wz;
    b.onclick = () => ustawWzorzec(wz);
    box.append(b);
  }
}

function rysujMoje() {
  const ul = $("moje-lista");
  ul.replaceChildren();
  for (const s of pamiec.mojeSlowa()) {
    const li = document.createElement("li");
    li.textContent = s;
    const x = document.createElement("button");
    x.type = "button";
    x.textContent = "×";
    x.title = "Usuń";
    x.onclick = () => { pamiec.usunMojeSlowo(s); rysujMoje(); uruchomSzukanie(0); };
    li.append(x);
    ul.append(li);
  }
}

// ---------- szukanie ----------
async function pulaZMoimi() {
  if (!stan.pula) {
    [stan.pula, stan.krotkie] = await Promise.all([magazyn.json("pula.json"), magazyn.json("krotkie.json")]);
  }
  const moje = pamiec.mojeSlowa();
  if (!moje.length) return stan.pula;
  const wyj = parsujWyjatki(await magazyn.tekst("wyjatki.txt"));
  const pula = { ...stan.pula };
  for (const s of moje) {
    const wz = samogloski(s, wyj)[0];
    if (wz) pula[wz] = [[s, 900], ...(pula[wz] || [])];
  }
  return pula;
}

async function pulaAngielska() {
  if (!stan.pulaEn) {
    stan.pulaEn = await magazyn.json("pula_en.json");
    stan.krotkieEn = Object.fromEntries(
      Object.entries(stan.pulaEn).filter(([wz]) => wz.length === 1).map(([wz, l]) => [wz, l.slice(0, 30)]),
    );
  }
  return stan.pulaEn;
}

async function liczKombinacje(nr, wyniki) {
  stan.kombi = { "2": [], "3": [] };
  stan.kombiEn = [];
  if (!wyniki.wykryte || wyniki.blad || opcje().koncowka) return;
  let pula;
  try { pula = await pulaZMoimi(); } catch { return; }
  if (nr !== stan.zapytanie) return;
  const frazy = new Set(wyniki.zakladki.frazy.map((p) => p.tekst.toLowerCase()));
  const oceny = ocenyDoSzukania();
  const wzorce = wyniki.wzorce.slice(0, MAKS_WZORCOW_KOMBINACJI);
  for (const slow of [2, 3]) {
    const zebrane = new Map();
    for (const wz of wzorce) {
      for (const k of kombinacje(wz, pula, stan.krotkie, { slow, frazy, oceny })) {
        const st = zebrane.get(k.tekst);
        if (!st || k.wynik > st.wynik) zebrane.set(k.tekst, { ...k, flagi: 0, wzorzec: wz });
      }
    }
    stan.kombi[slow] = [...zebrane.values()].sort((a, b) => b.wynik - a.wynik).slice(0, 500);
  }
  try {
    const pulaEn = await pulaAngielska();
    if (nr !== stan.zapytanie) return;
    const zebrane = new Map();
    for (const wz of wzorce) {
      for (const k of kombinacje(wz, pulaEn, stan.krotkieEn, { slow: 2, limit: 300, oceny })) {
        const st = zebrane.get(k.tekst);
        if (!st || k.wynik > st.wynik) zebrane.set(k.tekst, { ...k, flagi: FLAGI.EN, wzorzec: wz });
      }
    }
    stan.kombiEn = [...zebrane.values()].sort((a, b) => b.wynik - a.wynik).slice(0, 300);
  } catch {}
}

let debounce;
function uruchomSzukanie(opoznienie = 250) {
  clearTimeout(debounce);
  debounce = setTimeout(wykonajSzukanie, opoznienie);
}

async function wykonajSzukanie() {
  const wejscie = $("pole").value.trim();
  const nr = ++stan.zapytanie;
  if (!wejscie) {
    stan.wyniki = null;
    stan.kombi = { "2": [], "3": [] };
    stan.kombiEn = [];
    rysujChipy("");
    rysujZakladki();
    rysujListe();
    return;
  }
  rysujStan("Szukam…");
  const wyniki = await szukaj(wejscie, opcje(), magazyn, ocenyDoSzukania(), pamiec.mojeSlowa());
  if (nr !== stan.zapytanie) return;
  stan.wyniki = wyniki;
  stan.kombi = { "2": [], "3": [] };
  stan.kombiEn = [];
  rysujChipy(wyniki.wykryte);
  if (wyniki.wykryte && !wyniki.blad) { pamiec.dodajHistorie(wyniki.wykryte); rysujHistorie(); }
  rysujZakladki();
  rysujListe();
  // Kombinacje po narysowaniu pojedynczych słów, żeby nie blokować interfejsu.
  setTimeout(async () => {
    await liczKombinacje(nr, wyniki);
    if (nr !== stan.zapytanie) return;
    rysujZakladki();
    if (["2", "3", "en"].includes(stan.zakladka)) rysujListe();
  }, 0);
}

// ---------- start ----------
function podepnij() {
  $("pole").addEventListener("input", () => uruchomSzukanie());
  for (const id of ["opt-iy", "opt-ou", "opt-koncowka", "opt-en"]) $(id).addEventListener("change", () => uruchomSzukanie(0));
  for (const id of ["f-konczy", "f-zaczyna", "f-zawiera"]) $(id).addEventListener("input", rysujListe);

  $("dzwiek").onclick = () => {
    dzwiekWlaczony = !dzwiekWlaczony;
    try { localStorage.setItem("rymownik.dzwiek", dzwiekWlaczony ? "1" : "0"); } catch {}
    odswiezPrzyciskDzwieku();
  };
  $("o-programie").onclick = () => $("dialog-o-programie").showModal();

  $("eksport-notatnik").onclick = () => {
    const txt = pamiec.eksportNotatnikaTxt();
    if (!txt) return toast("Notatnik jest pusty");
    pobierzPlik(`notatnik-${dzis()}.txt`, txt);
  };
  $("eksport-oceny").onclick = () => pobierzPlik(`oceny-${dzis()}.json`, pamiec.eksportOcen(), "application/json");
  $("kopia").onclick = () => pobierzPlik(`rymownik-kopia-${dzis()}.json`, pamiec.kopia(), "application/json");
  $("przywroc").onclick = () => $("plik-przywroc").click();
  $("plik-przywroc").onchange = async (e) => {
    const plik = e.target.files[0];
    if (!plik) return;
    try {
      pamiec.przywroc(await plik.text());
      toast("Przywrócono");
      rysujHistorie();
      rysujMoje();
      rysujZakladki();
      rysujListe();
    } catch {
      toast("To nie jest plik kopii Rymownika");
    }
    e.target.value = "";
  };
  $("moje-form").onsubmit = (e) => {
    e.preventDefault();
    const s = $("moje-pole").value.trim();
    if (!s) return;
    pamiec.dodajMojeSlowo(s);
    $("moje-pole").value = "";
    rysujMoje();
    uruchomSzukanie(0);
  };
}

async function start() {
  odswiezPrzyciskDzwieku();
  $("baner-pamiec").hidden = pamiec.dziala;
  podepnij();
  rysujHistorie();
  rysujMoje();
  rysujZakladki();
  rysujListe();
  try {
    const manifest = await magazyn.manifest();
    $("wersja-danych").textContent = `Wersja danych: ${manifest.wersja ?? "?"}`;
    if (manifest.en) $("opt-en-etykieta").hidden = false;
  } catch {}
  try { stan.globalne = await magazyn.json("oceny.json"); } catch { stan.globalne = {}; }
  pulaZMoimi().catch(() => {});
  const parametry = new URLSearchParams(location.search);
  if (parametry.get("q")) {
    $("pole").value = parametry.get("q");
    const zakl = parametry.get("z");
    if (zakl && ZAKLADKI.some(([n]) => n === zakl)) stan.zakladka = zakl;
    uruchomSzukanie(0);
  }
  $("pole").focus();
}

start();
