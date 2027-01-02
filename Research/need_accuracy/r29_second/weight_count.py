# cells that have a weight, per set, in weights.csv of the rehearsal (simulated price), and how many are left when the smallest ones are cut up to 5% of the sum
import csv, glob, sys
for p in sorted(glob.glob(sys.argv[1] + "/*/weights.csv")):
    R = list(csv.DictReader(open(p, encoding="utf-8-sig"))); print(p.split("/")[-2], "lines", len(R))
    for s in ("S B A", "S0 B0 A0"):
        D = {}; both = 0
        for r in R:
            if r["ชุด"] == s: k = r["ช่อง"]; both += k in D; D[k] = max(D.get(k, 0), float(r["กำไรคาดต่อไม้"]))
        v = sorted(D.values()); tot = sum(v); c = n = 0
        for x in v:
            if c + x > .05 * tot: break
            c += x; n += 1
        print("  ", s, "| cells", len(D), "| with both ways", both, "| cut", n, "left", len(D) - n, "| register rows", len({r["แถว"] for r in R if r["ชุด"] == s}))
