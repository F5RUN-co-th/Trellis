"""why.py <41|42>: เปิดจุดที่สองโปรแกรมต่างกัน (ราคาจำลอง)"""
import pickle, sys
import numpy as np
n = sys.argv[1]; B = "/home/dev-ai/trellis-test/probe_r29"; X = pickle.load(open(f"{B}/blind/in{n}.pkl", "rb")); O = pickle.load(open(f"{B}/ref/ref{n}.pkl", "rb")); M = pickle.load(open(f"{B}/blind/out{n}.pkl", "rb")); C, t = X["C"], X["t"]; name = {r["id"]: r["name"] for r in O["table"]}
for i in (81, 129, 130, 146, 200, 205): c = C[i]; print(i, name[i][:110], {k: c[k] for k in ("row", "pool", "kind", "hold", "first", "learn")}, len(c["dec"]))
for f in ("n", "days", "gross", "net", "low", "se", "sd", "crit", "lo39", "hi28"):
    for r in O["table"]:
        q = M["table"][r["id"], r["way"]]; u, v = float(r[f]), float(q[f])
        if not (np.isnan(u) and np.isnan(v) or u == v or abs(u - v) <= 1e-6 * max(1, abs(u))): print("ตาราง", f, r["id"], r["way"], u, v)
for k in O["trades"]:
    a, b = np.array(O["trades"][k]).T, np.array(M["trades"][k], float).reshape(-1, 7)
    if len(a) != len(b):
        for r in sorted(set(a[:, 0]) ^ set(b[:, 0])): c = C[k[0]]; r = int(r); print("ไม้", k, "แถว", r, "dec", c["dec"][r], "out", c["out"][r], "มีใน", "หลัก" if r in set(a[:, 0]) else "ซ้ำ", a[a[:, 0] == r], b[b[:, 0] == r]); j = np.searchsorted(a[:, 0], r); print(a[max(j - 2, 0):j + 2])
yr = lambda m: np.asarray(m, "M8[m]").astype("M8[Y]").astype(int) + 1970
print("เวลาถือ nan", np.argwhere(np.isnan(O["W"][1]) != np.isnan(M["W"][2015][1]))[:5].tolist(), "น้ำหนักต่าง", [(i.tolist(), float(O["W"][0][tuple(i)]), float(M["W"][2015][0][tuple(i)])) for i in np.argwhere(np.abs(np.nan_to_num(O["W"][0]) - np.nan_to_num(M["W"][2015][0])) > 1e-6)[:8]])
for k in O["system"]:
    x, y = O["system"][k], M["system"][k]; f = next((q for q in range(min(len(x), len(y))) if not np.allclose(np.array(x[q], float), np.array(y[q], float), atol=1e-6)), None)
    if f is None: continue
    print("ระบบ", k, "ลำดับ", f, "\n หลัก", x[f - 1:f + 3], "\n ซ้ำ", y[f - 1:f + 3]); a, b = {q[0]: q for q in x}, {q[0]: q for q in y}; print(" เข้าแท่งเดียวกัน", len(a.keys() & b.keys()), "เฉพาะหลัก", len(a.keys() - b.keys()), "เฉพาะซ้ำ", len(b.keys() - a.keys()))
    m = int(t[min(x[f][0], y[f][0])]); w = X["rnd"] if k[0] == "สุ่ม" else O["W"][0]; print(" นาที", m, m % 1440 // 60, m % 60, "ข่าวใกล้", [(j, int(z)) for j, q in enumerate(X["news"]) for z in q if m - 90 <= z <= m + 1500])
    for c in C:
        if w[c["id"]].max() <= 0: continue
        i = np.flatnonzero((c["dec"] <= m) & (c["dec"] > m - 6))
        for j in i: print("   สัญญาณ", c["id"], "แถว", c["row"], c["kind"], "dec", int(c["dec"][j]) - m, "s", int(c["s"][j]), "out", int(c["out"][j]) - m, "w", w[c["id"]].round(4).tolist(), "ถือเฉลี่ย", np.round(O["W"][1][c["id"]], 2).tolist())
