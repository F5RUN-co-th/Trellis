#!/usr/bin/env python3
"""r26_mirror - ค13: สอนโดยบังคับว่ากฎขาขึ้นกับขาลงเป็นกระจกกัน จับแรงจริงได้ตรงขึ้นไหม · ราคาจำลองล้วน ไม่อ่านราคาทอง
สามแบบต่อวิธีสอน: ปกติ · กระจกตอนทาย (f(x)-f(-x))/2 · กระจกตอนสอน (เพิ่มสำเนากลับด้าน แล้วทายแบบกระจก)
โลก mix 0.08 (ใกล้ทองที่สุดในที่ลอง · Research/find/se_r20/se22b.py), hard 0.05, rare 0.065 กฎเป็นกระจกกันจริง · half 0.09 = กฎมีเฉพาะหลังราคาขึ้น จึงไม่เป็นกระจก ใช้วัดผลเสีย · null = ไม่มีกฎ
เกณฑ์ตั้งก่อนรัน (28 ธ.ค. 2026): ไปต่อเมื่อความตรงกับแรงจริง (corr) ของกระจกตอนสอนเทียบปกติ เพิ่มอย่างน้อย 10% ใน mix และช่วง 95% ข้ามชุดสุ่มไม่คร่อม 1
  ตัวเทียบ: null ต้องได้ g เฉลี่ยไม่ต่างจากศูนย์ · half รายงานว่าเสียเท่าไร · ผ่าน = ใช้เป็นวิธีสอนได้ ไม่ได้แปลว่าทองมีทิศ
usage: r26_mirror.py --selftest | run <โลก> <แรง> <seed> | sum <ไฟล์ ...>"""
import os, sys, inspect, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "find", "se_r20")]
import r20_label as R
NOD = len(R.WIN); FLIP = np.r_[-np.ones(NOD), np.ones(len(R.VOL))].astype(np.float32)
def make(kind, amp, seed, years):
    if kind == "half":
        s = inspect.getsource(R.world); a = 'if kind == "easy": m = -tanh(c) * (1.6 if q > 1.1 else .4)'; assert s.count(a) == 1
        d = dict(vars(R)); exec(s.replace(a, 'if kind == "half": m = -tanh(c) * (1.6 if q > 1.1 else .4) * (c > 0)'), d); return d["world"](kind, amp, seed, years)
    if kind in ("easy", "hard", "null"): return R.world(kind, amp, seed, years)
    import se22b as S
    return S.world(kind, amp, seed, years)
def fit(X, y, m):
    import lightgbm as lgb
    return lgb.train(dict(R.LGB, min_data_in_leaf=m), lgb.Dataset(X, y, params=dict(max_bin=63, verbose=-1)), 200)
def three(X, y, m, Z):
    b = fit(X, y, m); P = lambda b, z: b.predict(z, num_threads=1); a = P(b, Z); yield "ปกติ", a; yield "กระจกตอนทาย", (a-P(b, Z*FLIP))/2
    b = fit(np.vstack([X, X*FLIP]), np.r_[y, -y], 2*m); yield "กระจกตอนสอน", (P(b, Z)-P(b, Z*FLIP))/2
def run(kind, amp, seed):
    p, mu = make(kind, amp, seed, R.TRAIN+R.TEST); X, v = R.features(p); end = R.TRAIN*R.YR*R.DAY; at = np.arange(end+240, len(p)-61, 15)
    for H, gap in ((15, 15), (5, 5)):
        i = np.arange(300, end-60, gap); y = np.clip((p[i+H]-p[i])/(v[i]*H**.5), -5, 5)
        for n, s in three(X[i], y, 1000*15//gap, X[at]):
            c = np.corrcoef(s, mu[at])[0, 1] if kind != "null" else 0.; g = [R.score(s, p, v, at, T, q)[0] for T in (5, 15) for q in (.05, .01)]
            print(f"M|{kind} {amp}|{seed}|{H}/{gap}|{n}|{c:.4f}|" + "|".join(f"{x:.4f}" for x in g), flush=True)
def total(files):
    D = {}
    for f in files:
        for l in open(f, encoding="utf-8"):
            if l.startswith("M|"): q = l.strip().split("|"); D.setdefault((q[1], q[3]), {}).setdefault(q[4], {})[q[2]] = [float(x) for x in q[5:]]
    for (w, h), d in D.items():
        S = sorted(set.intersection(*[set(x) for x in d.values()])); a0 = np.array([d["ปกติ"][s] for s in S])
        for n in d:
            a = np.array([d[n][s] for s in S]); k = len(S)**.5; m, e = a.mean(0), 1.96*a.std(0, ddof=1)/k; t = f"{w} · สอน {h} · {n} · seed {len(S)} · ตรงแรงจริง {m[0]:.3f}"
            if n != "ปกติ" and not w.startswith("null"): r = np.log(a[:, 0]/a0[:, 0]); t += f" · เทียบปกติ x{np.exp(r.mean()):.3f} [{np.exp(r.mean()-1.96*r.std(ddof=1)/k):.3f}, {np.exp(r.mean()+1.96*r.std(ddof=1)/k):.3f}]"
            z = a-a0; print(t + "".join(f" · {q} g {m[j]:+.3f}±{e[j]:.3f} (ต่าง {z[:, j].mean():+.3f}±{1.96*z[:, j].std(ddof=1)/k:.3f})" for j, q in enumerate(("ถือ5 5%", "ถือ5 1%", "ถือ15 5%", "ถือ15 1%"), 1)))
def selftest():
    p, _ = make("easy", .05, 3, 1); X, v = R.features(p); Y, w = R.features(-p); c = [np.allclose(X*FLIP, Y, equal_nan=True, atol=1e-5) and np.allclose(v, w, equal_nan=True)]
    a, m = make("half", .09, 3, 1); c.append((m <= 0).all() and (m < 0).any()); b, m2 = make("mix", .08, 3, 1); c.append(m2.any() and (m2 > 0).any() and (m2 < 0).any())
    i = np.arange(300, len(p)-60, 15); y = (p[i+15]-p[i])/v[i]; o = dict(three(X[i], y, 1000, X[i])); f = dict(three(X[i], y, 1000, X[i]*FLIP)); c += [np.allclose(o[n], -f[n]) for n in ("กระจกตอนทาย", "กระจกตอนสอน")]; c.append(not np.allclose(o["ปกติ"], -f["ปกติ"]))
    print("SELFTEST", "PASS" if all(c) else "FAIL", c); return not all(c)
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a == ["--selftest"]: sys.exit(selftest())
    elif a[0] == "run": run(a[1], float(a[2]), int(a[3]))
    elif a[0] == "sum": total(a[1:])
