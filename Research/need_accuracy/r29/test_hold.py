#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_hold — ทดสอบระบบ S (r30_stronger_plan.md §5) บนราคาจำลอง · ตัวเดินทีละนาทีไม่ใช้ hold.py หรือตารางค่าสุดขั้วของ market.Paths: ไล่ทีละแท่งเอง
usage: test_hold.py off [seed]     ข้อ 1: S ที่ปิดสองอย่าง = B ทุกไม้ทุกเหตุ ช้า 0 1 2
       test_hold.py walk [seed]    ข้อ 3: S เทียบตัวเดินทีละนาที ช้า 0 1 2 และนับว่าทุกทางของแผน §4 เกิดจริง
       test_hold.py diff [seed]    ข้อ 6ก: ตัวตัดสินผลต่าง S − B
       test_hold.py old <โฟลเดอร์ r29 ของโค้ดก่อนเพิ่ม> [seed]    ข้อ 1: B A C B0 A0 เท่าโค้ดเดิมทุกค่า"""
import os, pickle, subprocess, sys, time
from collections import Counter
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run29 as R, core
from run29 import year0, PRICE


def small(seed):
    """โลกของ run29.selftest: seed คี่ = มีแรงฝัง น้ำหนักจากข้อมูล · คู่ = ไม่มีแรง น้ำหนักสุ่ม ให้มีไม้และเหตุครบแบบ"""
    w = R.fake_world(seed, effect=.15 * (seed % 2), span=1500); C = R.cells(w, names=set(sorted(R.sig_in1.NAMES)[::60])); rows, G, N, H = R.table(w, C); f = R.Fill(w); W = {}
    for k in (False, True):
        m, h = R.weights(G, N, H, w.desk.days, C, k)[2015]
        if not seed % 2: g = np.random.default_rng(seed); m = np.where(g.random(m.shape) < .3, g.exponential(.35, m.shape), 0) * (np.arange(2) == g.integers(0, 2, (len(C), 1))) * np.array([[not (k and c.get("same"))] for c in C])
        W[k] = {2015: (m, h)}
    return w, C, W, f, R.Swing(w), R.Overlap(w, C, f)


def scan(w, i, j, e, s, level, slip, fresh):
    """ไล่ทีละแท่งตั้งแต่ i ถึงก่อน j → (แท่งออก, ราคากลางตอนออก, ชน stop, ออกที่ราคาเปิดไหม) · fresh = แท่ง i คือแท่งที่เพิ่งเข้า ราคาเปิดยังไม่นับว่าข้าม stop"""
    P = w.P
    for b in range(i, j):
        half = float(w.desk.hf[b] * P[0][b] / PRICE); o = float(P[0][b])
        if not (fresh and b == i) and s * (o - level) <= half: return b, o, True, True
        if s * (float(P[2][b] if s > 0 else P[1][b]) - level) <= half: return b, (min if s > 0 else max)(level + s * half, e) - s * slip * e if fresh else level + s * half - s * slip * e, True, False
    return j, float(P[0][j]), False, True


def walk(w, C, W, fill, swing, over, delay=0, seen=None, ch=None):
    """คำตอบอ้างอิงของ S: ส่งทุกสัญญาณเข้า decide ทุกนาที ถือไม้ด้วยการไล่ทีละแท่ง"""
    seen = Counter() if seen is None else seen; ch = [] if ch is None else ch; D, m = w.desk, w.t; risk = R.Risk(w, C, swing); done, miss, z, free, why = [], {}, None, -1, ""
    def money(p, x, price): g = p["s"] * (price - p["e"]) / p["e"] * PRICE; return g, g - p["in39"] - float(D.hf[x]), g - p["in28"] - float(D.low[x])
    def first(t): i = int(np.searchsorted(m, t + delay)); return i if i < len(m) and m[i] - t - delay <= 5 else None
    for Y, (mu, hold) in W.items():
        by = {}; v = np.where(mu[:, 1] > mu[:, 0], -1, 1)
        for c in np.flatnonzero(mu.max(1) > 0).tolist():
            H = hold[c, 0] if v[c] > 0 else hold[c, 1]; rule = C[c]["kind"] in ("flip", "trail", "target", "limit")
            for q, s, x in zip(C[c]["dec"].tolist(), C[c]["s"].tolist(), C[c]["out"].tolist()):
                if year0(Y) <= q < year0(Y + 1): by.setdefault(q, []).append((c, C[c]["row"], s, mu[c, 0], mu[c, 1], q, max(H if rule else x - q, 1.), x))
        for t in sorted(by):
            busy = t < free
            if busy and (z is None or t <= z["lock"]): miss[t] = why; continue
            new = {y[0]: y for k in range(core.AGE, -1, -1) for y in by.get(t - k, [])}; sig = [y[:7] + (risk(y[0], y[5], y[6]), y[7]) for y in new.values()]; sig = [y for y in sig if np.isfinite(y[7])]
            cost = max(.39, w.hours[t // 60 % 24]) * w.mult[int(np.searchsorted(m, t)) - 1]; x = core.decide([y[:8] for y in sig], t, lambda a, _, b, __: over(a, int(v[a]), b, int(v[b]), Y), cost, "S")
            if isinstance(x, str): miss[t] = why if busy else x; continue
            side, c, _, extra = x; y = next(y for y in sig if y[0] == c); kind = C[c]["kind"]; n = first(t)
            if busy:
                if kind == "limit": miss[t] = "ถือไม้อยู่ · ข้อเสนอเป็นคำสั่งรอ"; seen["ข้อเสนอเป็นคำสั่งรอ"] += 1; continue
                gone = n is not None and (z["x"] < n or z["x"] == n and z["open"])
                if side == z["s"]:
                    if z["kind"] not in ("plain", "tick") or kind not in ("plain", "tick") or y[8] <= z["out"]: miss[t] = "ถือไม้อยู่ · ข้อเสนอฝั่งเดียวกันไม่ช้ากว่า"; seen["ฝั่งเดียวกันถือตามเดิม"] += 1; continue
                    j = int(np.searchsorted(m, y[8]))
                    if n is None or j <= n or j >= len(m) or not D.v[n] > 0: miss[t] = "ถือไม้อยู่ · ไม่มีราคาให้เปลี่ยน"; seen["ถือต่อไม่มีราคา"] += 1; continue
                    if gone: miss[t] = "ไม้เดิมออกก่อนสลับ"; seen["ออกก่อนถือต่อ"] += 1; continue
                    o = float(w.P[0][n]); plan = y[8] - int(m[n]); far = min(2 * float(D.v[n]) * plan ** .5, 15 / PRICE); level = o - side * far * o; edge = z["e"] - side * 15 / PRICE * z["e"]; seen["ถือต่อ"] += 1
                    if side * level < side * edge: level = edge; seen["เพดาน $15"] += 1
                    z["x"], price, st, z["open"] = scan(w, n, j, z["e"], side, level, float(D.slide(np.array([z["i"]]), np.array([plan]))[0]), False); seen["ถือต่อแล้วชน stop" if st else "ถือต่อจนครบเวลา"] += 1; z["stop"] = max(z["stop"], side * (z["e"] - level) / z["e"] * PRICE)
                    done[-1] = (z["i"], z["x"], side, *money(z, z["x"], price), done[-1][6], z["stop"], done[-1][8]); z.update(out=y[8], lock=int(m[n]), gain=extra + cost, t0=t, till=y[5] + y[6]); ch[-1].append(c); free = int(m[z["x"]]) + 1 if st else min(int(m[z["x"]]), y[8]); continue
                if extra <= max(0., z["gain"] * (z["till"] - t) / (z["till"] - z["t0"])): miss[t] = "ถือไม้อยู่ · ไม้เดิมคาดได้มากกว่า"; seen["ไม้เดิมคาดมากกว่า"] += 1; continue
            d = R.enter_one(w, C, fill, delay, c, y[5], y[8], y[2], side, t); e = float(fill.entry[1 if side == y[2] else -1][0]) if d and fill.entry else None
            if busy:
                if d is None: miss[t] = "ถือไม้อยู่ · ไม่มีราคาให้เปลี่ยน"; seen["สลับไม่มีราคา"] += 1; continue
                n = d[0]
                if z["x"] < n or z["x"] == n and z["open"]: miss[t] = "ไม้เดิมออกก่อนสลับ"; seen["ออกก่อนสลับ"] += 1; continue
                done[-1] = (z["i"], n, z["s"], *money(z, n, float(w.P[0][n])), done[-1][6], z["stop"], done[-1][8]); ch[-1].append(c); seen["สลับ"] += 1; seen["สลับในแท่งที่ stop เดิมจะโดน"] += z["x"] == n
            free, why = (d[6], "ถือไม้อยู่") if d else (y[5] + 5, "มีคำสั่งรออยู่") if kind == "limit" else (-1, ""); z = None
            if d is None: miss[t] = "ไม่มีราคาหรือไม่ได้ไม้"; continue
            e = float(w.P[0][d[0]]) if e is None else e; z = dict(i=d[0], s=side, e=e, kind=kind, x=d[1], out=y[8], lock=int(m[d[0]]), gain=extra + cost, t0=t, till=y[5] + y[6], stop=d[10], in39=d[3] - d[4] - float(D.hf[d[1]]), in28=d[3] - d[5] - float(D.low[d[1]])); z["open"] = abs(d[3] - side * (float(w.P[0][d[1]]) - e) / e * PRICE) < 1e-6
            if kind == "plain":                                                                          # ไม้ที่ยังไม่เปลี่ยน: ไล่ทีละแท่งต้องได้เท่าโค้ดเดิม
                r = scan(w, d[0], int(np.searchsorted(m, y[8])), e, side, e - side * d[10] / PRICE * e, float(D.slide(np.array([d[0]]), np.array([y[8] - int(m[d[0]])]))[0]), True); assert r[0] == d[1] and r[3] == z["open"] and abs(side * (r[1] - e) / e * PRICE - d[3]) < 1e-6, (r, d, z)
            done.append((*d[:6], c, d[10], float(y[6]))); ch.append([c])
    return done, miss


def same(a, b): return len(a) == len(b) and all(x[:3] == y[:3] and np.allclose(x[3:], y[3:], rtol=0, atol=1e-6) for x, y in zip(a, b))


def off(seed):
    w, C, W, f, sw, ov = small(seed)
    for k, tag in ((False, ""), (True, "0")):
        for z in (0, 1, 2): a, b = R.system(w, C, W[k], "B" + tag, f, sw, ov, z), R.system(w, C, W[k], "S" + tag, f, sw, ov, z, moves=(False, False)); assert a == b and len(a[0]) > 100, (tag, z, len(a[0]), len(b[0])); print(f"S{tag} ปิดสองอย่าง = B{tag} · ช้า {z} · {len(a[0])} ไม้ {len(a[1])} เหตุ", flush=True)


NEED = {"ข้อเสนอเป็นคำสั่งรอ", "ฝั่งเดียวกันถือตามเดิม", "ถือต่อ", "เพดาน $15", "ถือต่อแล้วชน stop", "ถือต่อจนครบเวลา", "ไม้เดิมคาดมากกว่า", "สลับ", "สลับในแท่งที่ stop เดิมจะโดน", "ออกก่อนสลับ"}


def walks(seed):
    w, C, W, f, sw, ov = small(seed); seen = Counter()
    for z in (0, 1, 2):
        s = time.time(); log, ch = [], []; a, why = R.system(w, C, W[False], "S", f, sw, ov, z, log); s1 = time.time(); b, ref = walk(w, C, W[False], f, sw, ov, z, seen, ch); cut = [y[:7] + y[10:] for y in a]; bad = {k: (why.get(k), ref.get(k)) for k in set(why) | set(ref) if why.get(k) != ref.get(k) and not (why.get(k) == "กำไรคาดไม่ถึงเส้น" and ref.get(k) in ("สองฝั่งเท่ากัน", "ไม่มีสัญญาณ"))}
        n = Counter(x[1] for y in log for x in y["moves"]); print(f"seed {seed} ช้า {z} · ไม้ {len(a)} / {len(b)} · {dict(n)} · เหตุ {len(why)} / {len(ref)} ต่าง {len(bad)} · เร็ว {s1 - s:.0f} ช้า {time.time() - s1:.0f} วินาที", list(bad.items())[:3], flush=True)
        assert same(cut, b), next((i, x, y) for i, (x, y) in enumerate(zip(cut + [None], b + [None])) if x is None or y is None or not same([x], [y])); assert not bad and [l["ch"] for l in log] == ch and all(l["ch"][0] == y[6] for l, y in zip(log, a))
        assert all(p[1] <= q[0] for p, q in zip(a, a[1:])), "ไม้ซ้อนกัน"
    print("ทางที่เกิด", dict(seen)); return NEED - set(seen)


def old(folder, seed):
    """โค้ดเดิมรันใน process แยก แล้วเทียบทุกค่าทุกเหตุ"""
    w, C, W, f, sw, ov = small(seed); mine = {(k, z): R.system(w, C, W[k.endswith("0")], k, f, sw, ov, z) for k in ("B", "A", "C", "B0", "A0") for z in (0, 1, 2)}
    code = f"import sys, pickle, numpy as np; sys.path.insert(0, {folder!r}); import run29 as R, inspect; assert R.__file__.startswith({folder!r}); ns = dict(R=R, np=np); exec({__import__('inspect').getsource(small)!r}, ns); w, C, W, f, sw, ov = ns['small']({seed}); pickle.dump({{(k, z): R.system(w, C, W[k.endswith('0')], k, f, sw, ov, z) for k in ('B', 'A', 'C', 'B0', 'A0') for z in (0, 1, 2)}}, sys.stdout.buffer)"
    p = subprocess.run([sys.executable, "-B", "-c", code], stdout=subprocess.PIPE, check=True, cwd=folder); his = pickle.loads(p.stdout[p.stdout.index(b"\x80\x04"):])
    for k in mine: assert mine[k] == his[k], k; print(k, "เท่าโค้ดเดิม", len(mine[k][0]), "ไม้", len(mine[k][1]), "เหตุ", flush=True)



def diff(seed):
    """ข้อ 6ก: ตัวตัดสินผลต่าง · คิดมือสามชุด แล้วอัตราแจ้งผิดจากผลต่างของโลกจำลองที่ทำให้ค่าเฉลี่ยเป็นศูนย์ สุ่มเครื่องหมายรายสัปดาห์"""
    from scipy.stats import t as TD
    import hold as H
    day = np.arange(4000); row = lambda i, a, b: (0, i, 1, 0., a, b); d = [row(7 * k, 1. + (k % 2), 1.1 + (k % 2)) for k in range(40)]
    want = 60 - TD.ppf(.975, 39) * (100 * 40 / 39) ** .5; got = H.versus(day, d, [], 1, .05); assert abs(got["39"]["lo"] - want) < 1e-9 and got["say"] == "ช่วยจริง" and got["39"]["days"] == got["39"]["weeks"] == 40, (got, want)
    assert H.versus(day, [], d, 1, .05)["say"] == "ไม่ช่วย" and H.versus(day, d[:29], [], 1, .05)["say"] == H.versus(day, d, d, 1, .05)["say"] == H.versus(day, [], [], 1, .05)["say"] == "บอกไม่ได้"
    one = [row(7 * k, -.02, .09) for k in range(40)]; r = H.versus(day, one, [], 1, .05); assert r["say"] == "บอกไม่ได้" and r["28"]["lo"] > 0 > r["39"]["hi"], r                # ใช้ต้นทุนเดียวจะตอบว่าช่วย
    pair = [row(7 * k + j, 1. if j else -.9, 1. if j else -.9) for k in range(40) for j in (0, 1)]; r = H.versus(day, pair, [], 1, .05); assert r["39"]["days"] == 80 and r["39"]["weeks"] == 40 and r["39"]["wide"] > 5, r        # รายวันกว้างกว่า ต้องใช้รายวัน
    w, C, W, f, sw, ov = small(seed); S, B = (R.system(w, C, W[False], k, f, sw, ov)[0] for k in "SB"); D = w.desk.day; at = np.array([y[1] for y in (*S, *B)]); x = np.r_[[y[4] for y in S], [-y[4] for y in B]]; u, k = np.unique(D[at], return_inverse=True); x = np.bincount(k, x); keep = np.abs(x) > 1e-6; u, x = u[keep], x[keep]; x = x - x.mean()
    week = np.unique((u + 3) // 7, return_inverse=True)[1]; g = np.random.default_rng([seed, 6]); n = 20000; hit = Counter()
    for _ in range(n):
        y = x * g.choice([-1., 1.], week.max() + 1)[week]
        for a in (.05, .01, H.SHARE / H.CLAIMS): r = H.spread(u, y, a); hit[a] += r["lo"] > 0 or r["hi"] < 0
    real = H.versus(D, S, B, w.desk.day[-1] / 365.25 - w.desk.day[0] / 365.25); print(f"seed {seed} วันที่ต่าง {len(u)} สัปดาห์ {week.max() + 1} · แจ้งผิดจาก {n}:", {f"{a:.6f}": hit[a] for a in hit}, "· S − B บนราคาจำลอง", real, flush=True)
    for a in (.05, .01): assert hit[a] <= n * a + 3 * (n * a * (1 - a)) ** .5, (a, hit[a])

if __name__ == "__main__":
    R.limit_memory(); a = sys.argv[1:]; seeds = [int(a[-1])] if a and a[-1].isdigit() else [1, 2]; left = set(NEED)
    for n in seeds:
        if a[0] == "off": off(n)
        elif a[0] == "walk": left &= walks(n)
        elif a[0] == "diff": diff(n)
        elif a[0] == "old": old(os.path.abspath(a[1]), n)
        else: raise SystemExit(__doc__)
    if a[0] == "walk" and left and len(seeds) > 1: raise SystemExit(f"HOLD FAIL ทางที่ยังไม่เกิด: {left}")
    print("HOLD PASS", *a, "· ทางที่ยังไม่เกิด" if a[0] == "walk" else "", left if a[0] == "walk" else "")
