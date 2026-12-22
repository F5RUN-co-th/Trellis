#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ca1_calendar — card CA-1: ทองขึ้นหรือลงผิดปกติในบางวันของสัปดาห์หรือบางเดือนไหม (ราคา fixing รายวัน 1979–2017 · sim) · ข้อมูล ความผันผวน และโลกจำลอง = td1_daily_trend.py
usage: ca1_calendar.py --selftest | look <fix.csv> | world <out.npz> <seed> <worlds> | sum <npz…> | power <fix.csv> | test <fix.csv> <out.txt>   (test ต้องมีบรรทัด CA1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import csv, os, sys
from datetime import datetime, timedelta
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import td1_daily_trend as T
import numpy as np
CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_CA1_calendar.md"); SEED = 20270103; ALPHA = .05; MINW = 4000; SR = (.3, .4, .5, .6, .7); GATE = .7; NPOW = 4000; OWN = .5; q252 = np.sqrt(T.YEAR); V = T.V
NAME = ["จันทร์", "อังคาร", "พุธ", "พฤหัส", "ศุกร์"] + [f"เดือน {m}" for m in range(1, 13)]
def code(): return T.sha((T.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")) + T.code()).encode())
def freeze_line(f): return "CA1-FREEZE sha256 " + T.sha((code() + T.sha(open(f, "rb").read())).encode())
def dates(f): return [datetime.strptime(a, "%d %b %Y") for a, b in list(csv.reader(open(f, encoding="utf-8")))[1:] if b.strip()]
def load(f): d = dates(f); _yr, lp = T.load(f); assert len(d) == len(lp); return np.diff(lp), d[1:]          # ผลตอบแทนตัวที่ r จบที่ fixing ของวัน d[r]


def cells(d):
    """ตารางช่อง (วัน, 17) ตามวันที่ผลตอบแทนจบ หลังตัด V วันแรกที่ใช้วัดความผันผวน · ปฏิทินรู้ล่วงหน้า จึงเข้าที่ fixing ก่อนหน้าได้"""
    d = d[V:]; X = np.array([[t.weekday() == k for k in range(5)] + [t.month == m for m in range(1, 13)] for t in d], float); assert (X[:, :5].sum(1) == 1).all() and (X[:, 5:].sum(1) == 1).all(), "มีวันหยุดสุดสัปดาห์ในข้อมูล"; return X


def blocks(d): b = np.array([t.year * 12 + t.month for t in d]); return b - b[0]          # ก้อนของ null = เดือนหนึ่งของปีหนึ่ง (หน่วยอิสระของช่องเดือน)
def flips(g, B, blk): return (g.integers(0, 2, (B, blk[-1] + 1)) * 2. - 1)[:, blk]
def scaled(r, vol): return r[..., V:] / vol[:r.shape[-1] - V]          # vol[j] วัดจาก r[j .. j+V-1] จึงใช้กับผลตอบแทนตัวที่ j+V
def stats(y, X):
    """t ของแต่ละช่องเทียบกับวันอื่นทั้งหมด (หักค่าเฉลี่ยทั้งสองฝั่ง) → (…, 17)"""
    a = X - X.mean(0); e = y - y.mean(-1, keepdims=True); return (e @ a) / np.sqrt((e ** 2) @ (a ** 2))


def null(r, X, blk, g, n):
    """สลับเครื่องหมายทั้งเดือนปฏิทินพร้อมกัน → max|t| · คงการที่วันในเดือนเดียวกันไปทางเดียวกัน (แนวโน้มสั้น) ขนาดรายวัน และแนวโน้มเฉลี่ย"""
    m = r.mean(); e = r - m; vol = T.vols(e); return np.concatenate([np.abs(stats(scaled(e * flips(g, min(200, n - k), blk) + m, vol), X)).max(-1) for k in range(0, n, 200)])
def observed(r, X): return stats(scaled(r, T.vols(r - r.mean())), X)
def add(y, X, j, sr): return y + sr * np.sqrt((y ** 2 @ X[:, j]).mean() / X[:, j].sum()) / (q252 * np.sqrt(X[:, j].mean())) * X[:, j]          # ถือเฉพาะวันของช่อง j ให้กำไรต่อความเสี่ยง sr ต่อปี · ใช้ขนาดจริงของผลตอบแทนในช่องนั้น ซึ่งใหญ่กว่า 1 เพราะหางหนา


def look(f):
    r, d = load(f); X = cells(d); print(f"[look] {len(r)} ผลตอบแทน {d[0]:%Y-%m-%d} ถึง {d[-1]:%Y-%m-%d} · วันต่อช่อง " + " · ".join(f"{n} {int(c)}" for n, c in zip(NAME, X.sum(0))) + f" · ห่างจากวันก่อนหน้าสูงสุด {max((b - a).days for a, b in zip(d, d[1:]))} วัน"); return 0


KIND = (("p0", "ไม่มีอะไรให้ทำนาย"), ("p1", f"ทองมีแนวโน้มของตัวเอง {OWN} ต่อปี"), ("p2", f"ทองมีแนวโน้มของตัวเอง {2 * OWN} ต่อปี"), ("p3", f"ทองมีแนวโน้ม 20 วัน {2 * OWN} ต่อปี"))
def short(r, sr, L=20):
    """ใส่แนวโน้มสั้น: วันถัดไปไปทางเดียวกับ L วันก่อน ให้กำไรต่อความเสี่ยง sr ต่อปี"""
    m = r.mean(); a = r - m; vol = T.vols(a); c = np.r_[0., np.cumsum(r)]; o = r.copy()
    for i in range(V, len(r)): o[i] += sr / q252 * vol[i - V] * np.sign(c[i] - c[i - L]); c[i + 1] = c[i] + o[i]
    return o


def fake(g, n=9706): d = [t for t in (datetime(1979, 1, 2) + timedelta(days=q) for q in range(14100)) if t.weekday() < 5][:n]; return T.garch(g, n), d


def world(path, seed, W):
    P = {k: [] for k, _ in KIND}
    for w in range(W):
        g = np.random.default_rng([seed, w]); r, d = fake(g); m = r.mean(); tr = lambda s: T.inject((r - m)[None], m, s / q252)[0][0]
        if not w: X, blk = cells(d), blocks(d)
        for k, a in (("p0", r), ("p1", tr(OWN)), ("p2", tr(2 * OWN)), ("p3", short(r, 2 * OWN))): P[k].append(T.pval(null(a, X, blk, g, 400), np.abs(observed(a, X)).max()))
    np.savez(path, code=code(), seed=seed, **P); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[ca1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    ok = True
    for k, name in KIND: p = np.concatenate([z[k] for z in Z]); n = len(p); fa = (p <= ALPHA).mean(); top = ALPHA + 2 * np.sqrt(ALPHA * (1 - ALPHA) / n); ok &= n >= MINW and fa <= top; print(f"{name}: พบ {fa:.4f} จาก {n} โลก (เพดาน {top:.4f}) · p เฉลี่ย {p.mean():.3f}")
    print(f"[ca1] {'PASS' if ok else 'FAIL'}"); return 0 if ok else 1


def power(f):
    """ข้อมูลจริงที่สลับเครื่องหมายแล้วเท่านั้น · ไม่พิมพ์ t ของข้อมูลจริง"""
    r, d = load(f); X, blk = cells(d), blocks(d); g = np.random.default_rng(SEED); cut = np.quantile(null(r, X, blk, g, 20000), 1 - ALPHA); z = (null(r, X, blk, g, 20000) > cut).mean(); m = r.mean(); e = r - m; vol = T.vols(e); ok = z <= .05 + 2 * np.sqrt(.05 * .95 / 20000) * np.sqrt(2); H = np.zeros((len(SR), X.shape[1]))
    for _ in range(NPOW // 200):
        y = scaled(e * flips(g, 200, blk) + m, vol)
        for a, s in enumerate(SR):
            for j in range(X.shape[1]): H[a, j] += (np.abs(stats(add(y, X, j, s), X)).max(-1) > cut).sum() / NPOW
    print(f"[SIM {d[V]:%Y-%m-%d} ถึง {d[-1]:%Y-%m-%d}] {len(X)} วัน · เกณฑ์ max|t| {cut:.2f} · ไม่ใส่สัญญาณพบ {z:.4f}"); [print(f"{s} ต่อปี: วันในสัปดาห์พบ {h[:5].min():.3f}–{h[:5].max():.3f} · เดือนพบ {h[5:].min():.3f}–{h[5:].max():.3f}") for s, h in zip(SR, H)]; ok &= H[SR.index(GATE)].min() >= .8
    print(freeze_line(f) if ok else f"หยุด ไม่ test: ความไวที่ {GATE} ของบางช่องไม่ถึง 80% หรือแถวไม่ใส่สัญญาณเกินเพดาน"); return 0 if ok else 1


def test(f):
    r, d = load(f); X, blk = cells(d), blocks(d); t = observed(r, X); M = null(r, X, blk, np.random.default_rng(SEED), 20000); p = T.pval(M, np.abs(t).max()); print(f"max|t| = {np.abs(t).max():.3f} · p = {p:.4f} (สองด้าน · สูงสุดจาก {len(NAME)} ช่อง · สลับทั้งเดือน 20,000 ครั้ง) · {'พบ' if p <= ALPHA else 'ไม่พบ'}")
    for n, v in zip(NAME, t): print(f"{n}: t {v:+.2f} · p ปรับแล้ว {T.pval(M, abs(v)):.4f}")
    print("บรรยายเท่านั้น (ไม่ใช้ตัดสิน):"); Y = np.array([q.year for q in d[V:]]); m = r.mean(); e = r - m; vol = T.vols(e); y = scaled(r, vol); W = [(Y >= a) & (Y < a + 10) for a in (1979, 1989, 1999, 2009)]; tab = lambda y: np.concatenate([stats(y[..., w], X[w]) for w in W], -1); c = tab(y); g = np.random.default_rng(SEED + 1); N = np.concatenate([np.abs(tab(scaled(e * flips(g, 200, blk) + m, vol))).max(-1) for _ in range(20)]); print(f"p ของค่าสูงสุดในตารางราย 10 ปี {T.pval(N, np.abs(c).max()):.3f}")
    for a, h in zip((1979, 1989, 1999, 2009), np.split(c, 4)): print(f"{a}–{a + 9}: " + " ".join(f"{v:+.1f}" for v in h))
    j = int(np.abs(t).argmax()); h = r[V:] * np.sign(t[j]) * X[:, j]; turn = np.abs(np.diff(np.r_[0., X[:, j]])); print(f"ช่องที่แรงสุด ({NAME[j]}) ถือเฉพาะวันนั้นตามเครื่องหมายที่พบ (เลือกหลังเห็นผล) กำไรต่อความเสี่ยงต่อปี [ดิบ]: " + " · ".join(f"ต้นทุน {k * 100:.2f}% = {(h - k * turn).mean() / (h - k * turn).std() * q252:+.3f}" for k in (0., .0003, .0010)))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(1); r, d = fake(g); X = cells(d); vol = T.vols(r - r.mean()); y = scaled(r, vol); k = 3000
    ok("ช่องตรงกับวันที่ผลตอบแทนจบ", all(X[k, d[k + V].weekday()] == 1 and X[k, 4 + d[k + V].month] == 1 for k in range(0, 9000, 37))); ok("ความผันผวนใช้เฉพาะวันก่อนหน้า", np.isclose(y[k], r[k + V] / np.sqrt(((r - r.mean())[k:k + V] ** 2).mean())))
    x = X[:, 0] - X[:, 0].mean(); e = y - y.mean(); q = x * e; ok("t = ผลรวมต่อขนาด", np.isclose(stats(y, X)[0], q.sum() / np.sqrt((q ** 2).sum()))); ok("คำนวณเป็นชุด = ทีละแถว", np.allclose(stats(np.stack([y, -y]), X), [stats(y, X), stats(-y, X)]))
    B = scaled((r - r.mean()) * (g.integers(0, 2, (300, len(r))) * 2. - 1), vol)
    for j in (0, 13): z = add(B, X, j, .7); u = (stats(z, X) - stats(B, X)).mean(0); w = (z - B) * X[:, j]; ok(f"ใส่ 0.7 ต่อปีที่{NAME[j]}: t เปลี่ยน {u[j]:.1f} · กำไรต่อความเสี่ยงของช่อง {(z * X[:, j]).mean() / (B * X[:, j]).std() * q252:.2f}", 3 < u[j] < 5 and u[j] == u.max() and np.isclose((z * X[:, j]).mean() / (B * X[:, j]).std() * q252, .7, atol=.08))
    blk = blocks(d); f = flips(g, 5, blk); ok("สลับทั้งเดือนพร้อมกัน แต่ละเดือนของแต่ละปีเป็นอิสระ", all((f[:, a] == f[:, b]).all() for a, b in zip(range(5000), range(1, 5001)) if (d[a].year, d[a].month) == (d[b].year, d[b].month)) and blk[-1] + 1 == len({(t.year, t.month) for t in d}) and .4 < (f > 0).mean() < .6)
    z = short(r, 1.); c = np.r_[0., np.cumsum(z)]; u = np.array([np.sign(c[i] - c[i - 20]) for i in range(V, len(z))]) * scaled(z, vol); ok(f"แนวโน้ม 20 วันที่ใส่ให้กำไรต่อความเสี่ยงเพิ่ม {u.mean() / u.std() * q252:.2f} ต่อปี", .5 < u.mean() / u.std() * q252 < 1.5)
    p = [T.pval(null(a, X, blk, g, 400), np.abs(observed(a, X)).max()) for a in [fake(g)[0] for _ in range(40)]]; ok(f"โลกเปล่า 40 โลก p เฉลี่ย {np.mean(p):.2f}", .35 < np.mean(p) < .65)
    print(f"[ca1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "look" and len(f) == 1: return look(f[0])
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "power" and len(f) == 1: return power(f[0])
    if m == "test" and len(f) == 2:
        if freeze_line(f[0]) not in open(CARD, encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด CA1-FREEZE ของ code + ข้อมูลชุดนี้ใน card"); return 2
        try: out = open(f[1], "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0])
        finally: sys.stdout = keep; out.close()
        print(open(f[1], encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
