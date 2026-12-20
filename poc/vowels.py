import sys, time, os, pickle, re
from collections import defaultdict

VOW = set("aąeęioóuy")
MAP = {"ó": "u", "ą": "o", "ę": "e"}


def vowels(w):
    w = w.lower()
    out = []
    n = len(w)
    for i, c in enumerate(w):
        if c not in VOW:
            continue
        if c == "i" and i + 1 < n and w[i + 1] in VOW:
            continue  # softness marker
        out.append(MAP.get(c, c))
    return "".join(out)


def load_freq(path):
    freq = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            p = line.split()
            if len(p) == 2 and re.fullmatch(r"[a-ząćęłńóśźż]+", p[0]):
                freq[p[0]] = int(p[1])
    return freq


def main(datadir):
    slowa = os.path.join(datadir, "slowa.txt")
    t = time.perf_counter()
    idx = defaultdict(list)
    n = 0
    with open(slowa, encoding="utf-8") as f:
        for line in f:
            w = line.strip()
            if not w:
                continue
            n += 1
            idx[vowels(w)].append(w)
    tb = time.perf_counter() - t
    pk = os.path.join(datadir, "index.pkl")
    with open(pk, "wb") as f:
        pickle.dump(dict(idx), f, protocol=5)
    t2 = time.perf_counter()
    with open(pk, "rb") as f:
        idx = pickle.load(f)
    tl = time.perf_counter() - t2
    print(f"words={n} patterns={len(idx)} build={tb:.1f}s pickle={os.path.getsize(pk)/1e6:.1f}MB load={tl:.2f}s")

    freq = load_freq(os.path.join(datadir, "pl_50k.txt"))
    sjpset = None
    for pat in ["aouoe", "aeo", "ioa", "uaie"]:
        t = time.perf_counter()
        ws = idx.get(pat, [])
        dt = (time.perf_counter() - t) * 1000
        infreq = sorted([w for w in ws if w in freq], key=lambda w: -freq[w])
        print(f"\n[{pat}] matches={len(ws)} (in 50k freq list: {len(infreq)}) lookup={dt:.3f}ms")
        if pat == "aouoe":
            print("all (sorted by length):", ", ".join(sorted(ws, key=len)[:60]))
            print("top by freq:", ", ".join(infreq[:40]))
        else:
            print("top by freq:", ", ".join(infreq[:15]))

    # 2-word combos from 50k list
    pat = "aouoe"
    t = time.perf_counter()
    fidx = defaultdict(list)
    for w, c in freq.items():
        v = vowels(w)
        if v:
            fidx[v].append((w, c))
    combos = []
    for k in range(1, len(pat)):
        a, b = pat[:k], pat[k:]
        for w1, c1 in fidx.get(a, []):
            for w2, c2 in fidx.get(b, []):
                combos.append((min(c1, c2), c1 * c2, w1 + " " + w2))
    dt = time.perf_counter() - t
    print(f"\n2-word combos for {pat} from 50k: {len(combos)} (time {dt*1000:.0f}ms incl. 50k index build)")
    for k in range(1, len(pat)):
        a, b = pat[:k], pat[k:]
        print(f"  split {a}+{b}: {len(fidx.get(a,[]))} x {len(fidx.get(b,[]))}")
    combos.sort(key=lambda x: -x[1])
    print("top30 by product freq:", " | ".join(c[2] for c in combos[:30]))
    combos.sort(key=lambda x: -x[0])
    print("top30 by min freq:", " | ".join(c[2] for c in combos[:30]))

    print("\nspot-check:")
    for w in ["biologia", "maria", "nauka", "auto", "europa", "kofeina", "poeta", "ziemia", "geografia",
              "nieuk", "pauza", "muzeum", "ideał", "triumf", "dzień", "kiosk", "chemii", "radio", "Azja", "pianino"]:
        print(f"  {w} -> {vowels(w)}")


if __name__ == "__main__":
    main(sys.argv[1])
