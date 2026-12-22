#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""td1_daily_trend — card TD-1: ทิศของทองใน 1–12 เดือนที่ผ่านมาทายทิศของวันถัดไปได้ไหม (ถือข้ามวัน · ราคา fixing รายวัน 1979–2017 · sim)
usage: td1_daily_trend.py --selftest | world <out.npz> <seed> <worlds> | sum <npz…> | power <fix.csv> | test <fix.csv> <out.txt>   (test ต้องมีบรรทัด TD1-FREEZE ใน card และยังไม่มีไฟล์ผล)"""
import csv, hashlib, os, sys
from datetime import datetime
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_TD1_daily_trend.md")
LOOK = (20, 60, 250); V = 60; SEED = 20261230; ALPHA = .05; LAST = "2017-05-26"; YEAR = 252; MINW = 1000; SR = (0., .2, .3, .4, .5); GATE = .5; NPOW = 3000          # LOOK = หน้าต่างแนวโน้ม (วันทำการ) · V = วันที่ใช้วัดความผันผวน · SR = กำไรต่อความเสี่ยงต่อปีก่อนต้นทุนที่ใส่ในการวัดความไว
sha = lambda b: hashlib.sha256(b).hexdigest()
def code(): return sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))
def freeze_line(f): return "TD1-FREEZE sha256 " + sha((code() + sha(open(f, "rb").read())).encode())


def load(f):
    r = [(datetime.strptime(a, "%d %b %Y"), float(b)) for a, b in list(csv.reader(open(f, encoding="utf-8")))[1:] if b.strip()]; d = [x for x, _ in r]; p = np.array([x for _, x in r])
    assert d == sorted(set(d)) and (p > 0).all() and f"{d[-1]:%Y-%m-%d}" == LAST, "วันซ้ำ ไม่เรียง ราคาไม่เป็นบวก หรือวันสุดท้ายไม่ตรง"; return np.array([x.year for x in d]), np.log(p)


def vols(e): c = np.cumsum(np.r_[0., e ** 2]); return np.sqrt(np.maximum((c[V:] - c[:-V]) / V, 1e-12))          # ตัวที่ j = ความผันผวนของ e[j .. j+V-1]
def signal(c, i): return sum(np.sign(c[..., i] - c[..., i - L]) for L in LOOK) / len(LOOK)
def days(n): return np.arange(max(LOOK), n - 1)          # n = จำนวนผลตอบแทน · วันตัดสิน i ใช้ราคาถึง i · เข้าที่ fixing i+1 · ออกที่ i+2


def parts(r, vol):
    """r (…, n) → สัญญาณ ณ วันตัดสิน และผลตอบแทนของวันที่ถือ หารด้วยความผันผวนที่รู้ ณ วันตัดสิน"""
    n = r.shape[-1]; c = np.concatenate([np.zeros(r.shape[:-1] + (1,)), np.cumsum(r, -1)], -1); i = days(n); return signal(c, i), r[..., i + 1] / vol[i - V]


def stat(S, y):
    """t ของความสัมพันธ์สัญญาณกับผลตอบแทน หลังหักค่าเฉลี่ยของทั้งสองฝั่ง: การถือ long ตลอดไม่ได้คะแนน"""
    q = (S - S.mean(-1, keepdims=True)) * (y - y.mean(-1, keepdims=True)); n = np.sqrt((q ** 2).sum(-1)); assert (n > 0).all() and np.isfinite(q).all(), "สัญญาณไม่เคยเปลี่ยน หรือมี nan"; return q.sum(-1) / n


def null(r, g, n):
    """สลับเครื่องหมายผลตอบแทนรายวันที่หักค่าเฉลี่ยแล้ว บวกค่าเฉลี่ยกลับ แล้วคำนวณสัญญาณใหม่ · คงขนาดการเคลื่อนรายวัน ช่วงผันผวน และแนวโน้มเฉลี่ยทั้งช่วงไว้"""
    m = r.mean(); e = r - m; vol = vols(e); return np.concatenate([stat(*parts(e * (g.integers(0, 2, (min(100, n - k), len(e))) * 2. - 1) + m, vol)) for k in range(0, n, 100)])


def observed(r): return float(stat(*parts(r, vols(r - r.mean()))))
def pval(M, t): return float((1 + (M >= t).sum()) / (len(M) + 1))          # ด้านเดียว: ไปต่อตามแนวโน้ม


def inject(e, m, rho):
    """ใส่แนวโน้มที่ไปต่อจริง: ผลตอบแทนของวันที่ถือ = เดิม + rho × ความผันผวน × สัญญาณมาตรฐาน · สัญญาณคิดจากราคาที่มีผลนั้นแล้ว"""
    B, n = e.shape; vol = vols(e[0]); r = e + m; c = np.zeros((B, n + 1)); K = max(LOOK); c[:, 1:K + 1] = np.cumsum(r[:, :K], 1); unit = np.sqrt(5 / 9)          # unit = ขนาดปกติของค่าเฉลี่ยเครื่องหมายสามหน้าต่าง (โดยประมาณ)
    c[:, K + 1] = c[:, K] + r[:, K]
    for i in range(K, n - 1): r[:, i + 1] += rho * vol[i - V] * signal(c, i) / unit; c[:, i + 2] = c[:, i + 1] + r[:, i + 1]
    return r, vol


def garch(g, n):
    """โลกที่ทิศทำนายไม่ได้ แต่ความผันผวนเกาะกลุ่ม หางหนา และมีแนวโน้มขึ้นคงที่"""
    z = g.standard_t(5, n) * np.sqrt(3 / 5); h = 1e-4; r = np.empty(n)
    for i in range(n): r[i] = np.sqrt(h) * z[i]; h = 1e-6 + .08 * r[i] ** 2 + .91 * h
    return r + 2e-4


def world(path, seed, W):
    p = []
    for w in range(W): g = np.random.default_rng([seed, w]); r = garch(g, 9706); p.append(pval(null(r, g, 300), observed(r)))
    np.savez(path, p=p, code=code(), seed=seed); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[td1] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    p = np.concatenate([z["p"] for z in Z]); n = len(p); fa = (p <= ALPHA).mean(); top = ALPHA + 2 * np.sqrt(ALPHA * (1 - ALPHA) / n); ok = n >= MINW and fa <= top
    print(f"ไม่มีสัญญาณ: พบ {fa:.4f} จาก {n} โลก (เพดาน {top:.4f}) · p เฉลี่ย {p.mean():.3f}\n[td1] {'PASS' if ok else 'FAIL'}"); return 0 if ok else 1


def power(f):
    """ข้อมูลจริงที่สลับเครื่องหมายแล้วเท่านั้น · ไม่พิมพ์ t ของข้อมูลจริง"""
    yr, lp = load(f); r = np.diff(lp); m = r.mean(); e = r - m; g = np.random.default_rng(SEED); M = null(r, g, 4000); cut = np.quantile(M, 1 - ALPHA); print(f"[SIM 1979–2017] {len(r)} ผลตอบแทน · {len(days(len(r)))} วันตัดสิน · เกณฑ์ t {cut:.2f} · ค่าเฉลี่ยใต้ null {M.mean():+.2f}"); hit = {}
    for s in SR: hit[s] = np.mean([(stat(*parts(*inject(e * (g.integers(0, 2, (600, len(e))) * 2. - 1), m, s / np.sqrt(YEAR)))) > cut).mean() for _ in range(NPOW // 600)]); print(f"กำไรต่อความเสี่ยง {s:.1f} ต่อปี (corr {s / np.sqrt(YEAR):.3f}): พบ {hit[s]:.3f}")
    ok = hit[GATE] >= .8 and hit[0.] <= .05 + 2 * np.sqrt(.05 * .95 / NPOW); print(freeze_line(f) if ok else f"ไม่ถึง 80% ที่ {GATE} หรือพบเกินเมื่อไม่มีสัญญาณ = หยุด ไม่ test"); return 0 if ok else 1


def test(f):
    yr, lp = load(f); r = np.diff(lp); t = observed(r); p = pval(null(r, np.random.default_rng(SEED), 20000), t); print(f"t = {t:+.3f} · p = {p:.4f} (ด้านเดียว · สลับ 20,000 ครั้ง) · {'พบ' if p <= ALPHA else 'ไม่พบ'}"); i = days(len(r)); S, y = parts(r, vols(r - r.mean())); Y = yr[i + 2]
    print("บรรยายเท่านั้น (ไม่ใช้ตัดสิน):"); c = np.r_[0., np.cumsum(r)]
    for L in LOOK: print(f"หน้าต่าง {L} วัน t {stat(np.sign(c[i] - c[i - L]), y):+.2f}")
    for a in range(1980, 2020, 5): k = (Y >= a) & (Y < a + 5); print(f"{a}–{min(a + 4, 2017)}: {k.sum()} วัน t {stat(S[k], y[k]):+.2f}")
    q = S * r[i + 1]; turn = np.abs(np.diff(np.r_[0., S]))
    for k in (0., .0003, .0010): v = q - k * turn; d = v - r[i + 1]; print(f"ต้นทุน {k * 100:.2f}% ต่อการเปลี่ยนสถานะเต็ม 1 หน่วย: ตามแนวโน้ม {v.mean() * YEAR * 100:+.2f}% ต่อปี ต่อความเสี่ยง {v.mean() / v.std() * np.sqrt(YEAR):+.2f} · ถือ long ตลอด {r[i + 1].mean() * YEAR * 100:+.2f}% ต่อปี · ส่วนต่าง {d.mean() * YEAR * 100:+.2f}%")


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(1); r = garch(g, 1500); m = r.mean(); vol = vols(r - m); S, y = parts(r, vol); i = days(1500); c = np.r_[0., np.cumsum(r)]; k = 400
    ok("สัญญาณ = เครื่องหมายของราคาวันตัดสินเทียบ L วันก่อน", np.isclose(S[k], np.mean([np.sign(c[i[k]] - c[i[k] - L]) for L in LOOK]))); ok("ผลตอบแทน = จาก fixing i+1 ถึง i+2 หารความผันผวน 60 วันก่อน i", np.isclose(y[k], (c[i[k] + 2] - c[i[k] + 1]) / np.sqrt(np.mean((r - m)[i[k] - V:i[k]] ** 2))))
    q = r.copy(); q[i[k]:] = .05; S2, _ = parts(q, vol); ok("สัญญาณไม่ใช้ราคาหลังวันตัดสิน", np.array_equal(S[:k + 1], S2[:k + 1]) and not np.array_equal(S, S2)); q = r.copy(); q[i[k]] += .1; ok("ราคาวันถัดไปไม่กระทบสัญญาณและผลของวันนั้น", np.isclose(parts(q, vol)[1][k], y[k]) and parts(q, vol)[0][k] == S[k])
    up = [pval(null(u, g, 100), observed(u)) for u in g.normal(.0012, .01, (200, 1500))]; ok(f"แนวโน้มขึ้นคงที่ที่แรง (1.9 ต่อปี) พบผิด {np.mean(np.array(up) <= .05):.3f} จาก 200 ชุด", np.mean(np.array(up) <= .05) <= .05 + 3 * np.sqrt(.05 * .95 / 200))
    try: stat(np.ones(9), g.normal(size=9)); z = False
    except AssertionError: z = True
    ok("สัญญาณที่ไม่เคยเปลี่ยน = หยุด ไม่ใช่ nan", z); ok("t ไม่เปลี่ยนเมื่อบวกค่าคงที่ใน y", np.isclose(stat(S, y), stat(S, y + 3)))
    e = (r - m) * (g.integers(0, 2, (40, 1500)) * 2. - 1); z = inject(e.copy(), m, 0.)[0]; ok("ใส่ 0 = ไม่เปลี่ยน", np.allclose(z, e + m)); R, v = inject(e.copy(), m, .15); ok("ใส่สัญญาณแล้ว t สูงขึ้นชัด", stat(*parts(R, v)).mean() > stat(*parts(z, v)).mean() + 2)
    print(f"[td1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "power" and len(f) == 1: return power(f[0])
    if m == "test" and len(f) == 2:
        if freeze_line(f[0]) not in open(CARD, encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด TD1-FREEZE ของ code + ข้อมูลชุดนี้ใน card"); return 2
        try: out = open(f[1], "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0])
        finally: sys.stdout = keep; out.close()
        print(open(f[1], encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
