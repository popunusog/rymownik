import sys, pickle, gzip, re, os
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vowels import vowels, load_freq

base = sys.argv[1]
pats = sys.argv[2:]
idx = pickle.load(open(os.path.join(base, "data", "index.pkl"), "rb"))
freq = load_freq(os.path.join(base, "data", "pl_50k.txt"))

fidx = defaultdict(list)
for w, c in freq.items():
    if c >= 30 and len(w) > 1 or w in ("a","i","o","u","w","z"):
        fidx[vowels(w)].append((w, c))

wiki = defaultdict(list)
okre = re.compile(r"^[A-ZĄĆĘŁŃÓŚŹŻ][A-Za-ząćęłńóśźżĄĆĘŁŃÓŚŹŻ\-]*( [A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż][A-Za-ząćęłńóśźżĄĆĘŁŃÓŚŹŻ\-]*){0,2}$")
seen = set()
with gzip.open(os.path.join(base, "wiki", "titles.gz"), "rt", encoding="utf-8") as f:
    for line in f:
        t = re.sub(r"\s*\(.*\)$", "", line.strip().replace("_", " "))
        if t in seen or not okre.match(t):
            continue
        seen.add(t)
        wiki[vowels(t.replace(" ", "").replace("-", ""))].append(t)

for pat in pats:
    print("=" * 70)
    print("WZORZEC", pat.upper())
    ws = idx.get(pat, [])
    known = sorted([w for w in ws if w in freq], key=lambda w: -freq[w])
    rest = sorted([w for w in ws if w not in freq], key=len)
    print(f"\n[1 slowo] SJP: {len(ws)} form, z czego {len(known)} popularnych")
    print("popularne:", ", ".join(known[:60]))
    print("reszta (najkrotsze):", ", ".join(rest[:120]))
    combos = []
    for k in range(1, len(pat)):
        a, b = pat[:k], pat[k:]
        for w1, c1 in fidx.get(a, []):
            for w2, c2 in fidx.get(b, []):
                combos.append((min(c1, c2), w1, w2))
    combos.sort(key=lambda x: -x[0])
    cnt1, cnt2, out = defaultdict(int), defaultdict(int), []
    for c, w1, w2 in combos:
        if cnt1[w1] >= 2 or cnt2[w2] >= 2:
            continue
        cnt1[w1] += 1; cnt2[w2] += 1
        out.append(f"{w1} {w2}")
    print(f"\n[2 slowa] {len(combos)} kombinacji; top 100 zroznicowane:")
    print(" | ".join(out[:100]))
    ws = wiki.get(pat, [])
    print(f"\n[nazwy z Wikipedii] {len(ws)}:")
    print(", ".join(sorted(ws, key=lambda t: (t.count(' '), len(t)))[:250]))
