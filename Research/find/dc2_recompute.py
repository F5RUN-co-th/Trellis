# -*- coding: utf-8 -*-
"""dc2_recompute — คำนวณซ้ำอิสระของ card DC-2 (ย้อนสวน 2 ชั่วโมงหลังแท่งยืนยัน DC) จาก M1 csv 11 ช่อง · ใช้ส่วนกลางของ de2_recompute.py · ไม่ import code ของโครงการ
usage: dc2_recompute.py <ผล DC2 ที่เปิดแล้ว|none> <m1.csv…> [ตัวเลือกเดียวกับ de2_recompute] [--tickcsv f]
  spread ตอนเข้า = ask open − bid open ของแท่งเข้า ซึ่งคือ tick แรกของนาทีนั้นหลังตัด tick เสีย · --ticks ยืนยันกับ tick ดิบทั้งไฟล์
  --tickcsv = ไฟล์ "นาที,spread(point)" ของ tick แรก ใช้กับ --bid-only บน 2012–2020 เท่านั้น · นาทีที่ขาดแม้หนึ่ง = หยุด
หน่วยผล = R"""
import sys, time
import numpy as np
import de2_recompute as C


def turns(c, delta):
    """จุดยืนยัน DC จากลำดับ close: กลับจากจุดสุดของขาปัจจุบันถึง delta · ก่อนยืนยันครั้งแรกเฝ้าสองทาง (ทดสอบขึ้นก่อน)"""
    way, top, bot, out = 0, c[0], c[0], []
    for i, v in enumerate(c):
        top, bot = max(top, v), min(bot, v)
        if way != 1 and v >= bot + delta: way = 1; top = v; out.append((i, 1))
        elif way != -1 and v <= top - delta: way = -1; bot = v; out.append((i, -1))
    return out


def signals(B, days):
    """→ แถว (แถววัน, แท่งสัญญาณ, ทิศ) · เงื่อนไข: แท่งเริ่มตั้งแต่ 08:00 · ปิดไม่เกิน 21:00 (ศุกร์ 18:00) · แท่งเข้าอยู่ก่อนแท่งปิดสิ้นวันและห่างไม่เกิน 5 นาที"""
    m, out = B["m"], []
    for i, x in enumerate(days):
        a, z = x["a"], x["z"]; tod = m[a:z] % 1440; am = tod < 480
        if not am.any() or am.all(): continue
        w = B["h"][a:z][am].max() - B["l"][a:z][am].min()
        if not w > 0: continue
        fin = x["last"] if x["eod"] is None else x["eod"]
        for k, s in turns(B["c"][a:z].tolist(), .5 * w):
            q = a + k
            if tod[k] >= 480 and tod[k] + 1 <= (1080 if x["friday"] else 1260) and q + 1 < fin and m[q + 1] - m[q] <= 5: out.append((i, q, s))
    return np.array(out, np.int64).reshape(-1, 3)


def trades(B, days, E, spread, rules, lag=0):
    """กำไรสองชั่วโมง (ไม้, long/short) เป็นดอลลาร์ต่อกติกา exit · spread = point ตอนเข้า"""
    L = C.lists(B); out = {r: np.empty((len(E), 2)) for r in rules}
    for n, (i, q, _s) in enumerate(E.tolist()):
        x, s = days[i], q + 1 + lag; until = L[7][s] + 120; bid = L[0][s]; up = C.ride(L, x, s, bid + spread[n] * C.POINT + C.SLIP_ENTRY, x["R"], 1, False, until)[1]
        for r in rules: out[r][n] = up, C.ride(L, x, s, bid - C.SLIP_ENTRY, x["R"], -1, r == "ask", until)[1]
    return out


def full_days(B, days):
    """วันครบ = มีแท่ง ≥ 0.80 ของนาทีทั้งใน 01–08 และ 08–21 (ศุกร์ 08–18)"""
    out = []
    for x in days: t = B["m"][x["a"]:x["z"]] % 1440; e = 1080 if x["friday"] else 1260; out.append((t < 480).sum() / 420 >= .8 and ((t >= 480) & (t < e)).sum() / (e - 480) >= .8)
    return np.array(out)


def beside(B, days, E, y, D):
    """t ของทิศเมื่อถดถอย y บนทิศ posrange (ลบ 0.5) และ ret60 พร้อมกัน ไม่มีค่าคงที่ · se จัดกลุ่มตามวัน"""
    X = np.empty((len(E), 3))
    for n, (i, q, s) in enumerate(E.tolist()): a = days[i]["a"]; hi, lo, c = B["h"][a:q + 1].max(), B["l"][a:q + 1].min(), B["c"][q]; X[n] = s, (c - lo) / (hi - lo) - .5 if hi > lo else 0., (c - B["c"][max(q - 60, a)]) / days[i]["R"]
    b, *_ = np.linalg.lstsq(X, y, rcond=None); g = X * (y - X @ b)[:, None]; meat = np.zeros((3, 3))
    for v in np.split(g, np.flatnonzero(np.diff(D)) + 1): s = v.sum(0); meat += np.outer(s, s)
    inv = np.linalg.pinv(X.T @ X); return float(b[0] / np.sqrt((inv @ meat @ inv)[0, 0])), X


def per_day(v, D): k = np.r_[0, np.flatnonzero(np.diff(D)) + 1]; return np.add.reduceat(v, k), D[k]


def main(a):
    t0 = time.time(); o, B, days, rules = C.setup(a, "DC2"); dd = np.array([x["d"] for x in days]); yr = C.year_of(dd); E = signals(B, days)
    if o["bid"]:
        if not o["tickcsv"]: C.stop("--bid-only ต้องมี --tickcsv")
        T = {}
        for r in open(o["tickcsv"], encoding="utf-8").read().splitlines()[1:]: p = r.split(","); T[C.dnum(p[0][:10]) * 1440 + int(p[0][11:13]) * 60 + int(p[0][14:16])] = float(p[1])
        if o["first"] is None: C.stop("--bid-only ต้องมี --first")
        miss = [q for q in B["m"][E[:, 1] + 1].tolist() if q not in T]
        if miss: C.stop(f"ไม่มี spread ของ tick แรก {len(miss)} ไม้")
        sp = np.array([T[q] for q in B["m"][E[:, 1] + 1].tolist()])
    else: sp = np.round((B["ao"] - B["o"])[E[:, 1] + 1] * 100, 1)
    full = full_days(B, days); y0 = o["year0"]
    if y0 is None:
        pos = np.array([[(lambda j: j >= 240 and t[j] >= h * 60 - 5)(int((t < h * 60).sum()) - 1) for h in C.HOURS] for t in (B["m"][x["a"]:x["z"]] % 1440 for x in days)]); first = C.first_year(B, days, pos, o["span"])[0]
        share = {y: (sum(bool(f) for f, d in zip(full, dd) if p <= d <= q) / len(C.weekdays(p, q)),) for y, p, q in C.parts_of(o["span"])}; own = C.tail_year(share, (.8,)); print("วันครบต่อวันทำการ: " + " · ".join(f"{y} {v[0]:.4f}" for y, v in share.items()))
        if own is None: C.stop("ไม่มีปีที่วันครบพอ")
        y0 = max(first, own)
    use = yr[E[:, 0]] >= y0; E, sp = E[use], sp[use]
    if not len(E): C.stop("ไม่มีเหตุการณ์")
    D, w, R = E[:, 0], E[:, 2].astype(float), np.array([x["R"] for x in days])[E[:, 0]]; P = trades(B, days, E, sp, rules); main_ = P[rules[0]] / R[:, None]; y = main_[:, 0] - main_[:, 1]; T, who = per_day(w * y, D); p, se = C.flip_p(T, False, o["flips"], o["seed"]); r, X = beside(B, days, E, y, D); against = np.where(w > 0, main_[:, 1], main_[:, 0])
    if o["dump"]: np.savez(o["dump"], d=dd[D], q=B["m"][E[:, 1] + 1], w=w, R=R, sp=sp, X=X, full=full, dd=dd, y0=y0, T=T, partial=r, **{"two_" + k: v for k, v in P.items()})
    print(f"[DC-2 คำนวณซ้ำ · exit {rules[0]}] ปี {y0} ขึ้นไป · วัน {len(T)} · ไม้ {len(E)} · t {C.tstat(T):+.4f} · p ด้านเดียว (ย้อน) {p:.6f} (se {se:.6f}) · {'ผ่าน' if p <= .05 else 'ไม่ผ่าน'} · ย้อนเฉลี่ย {-(w * y).mean() / 2:+.5f} R/ไม้ · t หลังหัก posrange, ret60 {r:+.4f} · เทรดสวนหลังต้นทุน {against.mean():+.5f} R/ไม้")
    Y = yr[who]; print("รายปี: " + " · ".join(f"{v} {T[Y == v].sum():+.3f}" for v in np.unique(Y)))
    if abs(p - .05) < 4 * se: print("คำเตือน: p อยู่ใกล้ 0.05 ในระยะความคลาดเคลื่อนของการสุ่ม")
    if len(rules) > 1: q = P["bid"] / R[:, None]; print(f"ด้วย exit เดิม (รายงานอย่างเดียว): t {C.tstat(per_day(w * (q[:, 0] - q[:, 1]), D)[0]):+.4f}")
    fin = np.array([x["last"] if x["eod"] is None else x["eod"] for x in days])[D]; s = E[:, 1] + 1; late = s + 10; k = late < fin; k[k] &= B["m"][late[k]] - B["m"][E[k, 1]] <= 20; print(f"เข้าช้า (รายงานอย่างเดียว · spread เฉลี่ยของแท่ง · ไม้ {len(E)} ใช้ได้ทุกกรณี {int(k.sum())}):")
    for lag in (0, 1, 3, 10): v = trades(B, days, E[k], B["s"][s[k] + lag], rules[:1], lag)[rules[0]] / R[k][:, None]; v = w[k] * (v[:, 0] - v[:, 1]); print(f"  ช้า {lag} แท่ง: ไปต่อเฉลี่ย {v.mean() / 2:+.5f} R · t {C.tstat(per_day(v, D[k])[0]):+.4f}")
    print(f"เวลา {time.time() - t0:.0f} วินาที"); return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]) if len(sys.argv) > 2 else print(__doc__) or 2)
