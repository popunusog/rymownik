// Pobieranie danych strony (manifest, shardy, pula) z pamięcią podręczną w pamięci.
// Nieudane pobranie nie jest zapamiętywane, więc kolejna próba idzie do sieci.

export function utworzMagazyn(fetchFn = (...a) => fetch(...a), baza = "dane/") {
  const pamiec = new Map();

  function pobierz(sciezka, jako) {
    const klucz = `${jako}:${sciezka}`;
    if (!pamiec.has(klucz)) {
      const obietnica = Promise.resolve()
        .then(() => fetchFn(baza + sciezka))
        .then((r) => {
          if (!r.ok) {
            if (r.status === 404) return jako === "json" ? {} : "";
            throw new Error(`HTTP ${r.status}`);
          }
          return jako === "json" ? r.json() : r.text();
        });
      pamiec.set(klucz, obietnica);
      obietnica.catch(() => pamiec.delete(klucz));
    }
    return pamiec.get(klucz);
  }

  return {
    manifest: () => pobierz("manifest.json", "json"),
    shard: (rodzaj, klucz) => pobierz(`${rodzaj}/${klucz}.json`, "json"),
    json: (nazwa) => pobierz(nazwa, "json"),
    tekst: (nazwa) => pobierz(nazwa, "tekst"),
  };
}
