# -*- coding: utf-8 -*-
"""ev2_recompute — คำนวณซ้ำอิสระของ card EV-2 ฉบับรัน (close M1 ข้ามหลัก 10$ ครั้งแรกของวันต่อระดับ แล้วไปต่อ 2 ชั่วโมง) จาก M1 csv 11 ช่อง
ใช้ส่วนกลางของ de2_recompute.py และ dc2_recompute.py ในโฟลเดอร์เดียวกัน · ไม่ import code ของโครงการ
usage: ev2_recompute.py <ผล EV2N ที่เปิดแล้ว|none> <m1.csv…> [ตัวเลือกเดียวกับ dc2_recompute]
  ข้อมูลที่มีวันก่อน 2011 จะไม่คำนวณถ้าไม่ให้ไฟล์ผลที่มีบรรทัด "VERDICT EV2N " · ข้อมูลหลังปี 2020 = หยุด
  spread ตอนเข้า = ask open − bid open ของแท่งเข้า (tick แรกหลังตัด tick เสีย) · --ticks ยืนยันกับ tick ดิบ · --tickcsv ใช้กับ --bid-only บน 2012–2020
หน่วยผล = R"""
import sys, time
import numpy as np
import de2_recompute as C
import dc2_recompute as G

NAME, STEP = "EV2N", 10.


def crossings(c, base):
    """การข้ามระดับ base + 10k ครั้งแรกของวันต่อระดับ (ไม่แยกทิศ) จากลำดับ close ตั้งแต่ 01:00 · แท่งที่ข้ามหลายระดับนับเฉพาะระดับไกลสุด
    ฝั่งของราคา = floor((close − base)/10) · ปิดเท่าระดับพอดี = อยู่ฝั่งบน"""
    k = np.floor((np.asarray(c) - base) / STEP).astype(int); used, out = set(), []
    for i in range(1, len(k)):
        if k[i] == k[i - 1]: continue
        s = 1 if k[i] > k[i - 1] else -1; level = int(k[i]) if s > 0 else int(k[i]) + 1
        if level in used: continue
        used.add(level); out.append((i, s))
    return out


def signals(B, days, base=0.):
    """→ แถว (แถววัน, แท่งสัญญาณ, ทิศ) · แท่งปิดในช่วง 06:00–21:00 ศุกร์ถึง 18:00 · แท่งที่เริ่ม 05:59 นับด้วย · แท่งเข้าห่างไม่เกิน 5 นาทีและอยู่ก่อนแท่งปิดสิ้นวัน"""
    m, out = B["m"], []
    for i, x in enumerate(days):
        a, z = x["a"], x["z"]; tod = m[a:z] % 1440; fin = x["last"] if x["eod"] is None else x["eod"]
        for k, s in crossings(B["c"][a:z], base):
            q = a + k
            if tod[k] + 1 >= 360 and tod[k] + 1 <= (1080 if x["friday"] else 1260) and q + 1 < fin and m[q + 1] - m[q] <= 5: out.append((i, q, s))
    return np.array(out, np.int64).reshape(-1, 3)


def apart(v, D, v5, D5):
    """t ของผลต่างเฉลี่ยต่อไม้ (หลัก 10$ − ระดับที่ลงท้าย 5$) · se จัดกลุ่มตามวัน"""
    g = {}
    for e, d, s in ((v, D, 1), (v5, D5, -1)):
        for q, r in zip(d.tolist(), s * (e - e.mean()) / len(e)): g[q] = g.get(q, 0.) + r
    return float((v.mean() - v5.mean()) / np.sqrt(sum(r * r for r in g.values())))


def year_rule(B, days, o):
    """กติกาของ DC-2: ปีที่ช้ากว่าระหว่างกติกา DE-2 กับปีแรกที่วันครบ ≥ 0.80 ของวันทำการทุกปีจนจบช่วง"""
    dd = np.array([x["d"] for x in days]); full = G.full_days(B, days)
    pos = np.array([[(lambda j: j >= 240 and t[j] >= h * 60 - 5)(int((t < h * 60).sum()) - 1) for h in C.HOURS] for t in (B["m"][x["a"]:x["z"]] % 1440 for x in days)]); first = C.first_year(B, days, pos, o["span"])[0]
    share = {y: (sum(bool(f) for f, d in zip(full, dd) if p <= d <= q) / len(C.weekdays(p, q)),) for y, p, q in C.parts_of(o["span"])}; own = C.tail_year(share, (.8,)); print("วันครบต่อวันทำการ: " + " · ".join(f"{y} {v[0]:.4f}" for y, v in share.items()))
    if own is None: C.stop("ไม่มีปีที่วันครบพอ")
    return max(first, own)


def entry_spread(B, o, minutes, rows):
    if not o["bid"]: return np.round((B["ao"] - B["o"])[rows] * 100, 1)
    if not o["tickcsv"] or o["first"] is None: C.stop("--bid-only ต้องมี --tickcsv และ --first")
    T = {}
    for r in open(o["tickcsv"], encoding="utf-8").read().splitlines()[1:]: p = r.split(","); T[C.dnum(p[0][:10]) * 1440 + int(p[0][11:13]) * 60 + int(p[0][14:16])] = float(p[1])
    miss = [q for q in minutes.tolist() if q not in T]
    if miss: C.stop(f"ไม่มี spread ของ tick แรก {len(miss)} ไม้")
    return np.array([T[q] for q in minutes.tolist()])


def cell(B, days, o, rules, base, y0, yr):
    E = signals(B, days, base); E = E[yr[E[:, 0]] >= y0]
    if not len(E): C.stop("ไม่มีเหตุการณ์")
    q = E[:, 1] + 1; sp = entry_spread(B, o, B["m"][q], q); R = np.array([x["R"] for x in days])[E[:, 0]]; P = G.trades(B, days, E, sp, rules)
    return dict(E=E, D=E[:, 0], w=E[:, 2].astype(float), R=R, sp=sp, P=P, v={r: E[:, 2] * (P[r][:, 0] - P[r][:, 1]) / R for r in rules})


def main(a):
    t0 = time.time(); o, B, days, rules = C.setup(a, NAME); dd = np.array([x["d"] for x in days]); yr = C.year_of(dd); y0 = o["year0"] or year_rule(B, days, o); A, F = (cell(B, days, o, rules, b, y0, yr) for b in (0., 5.)); r0 = rules[0]
    v, D, w = A["v"][r0], A["D"], A["w"]; T, who = G.per_day(v, D); t = C.tstat(T); p, se = C.flip_p(T, True, o["flips"], o["seed"]); part, X = G.beside(B, days, A["E"], w * v, D); far = apart(v, D, F["v"][r0], F["D"]); net = np.where(w > 0, A["P"][r0][:, 0], A["P"][r0][:, 1]) / A["R"]
    order = np.argsort(-np.abs(T)); cut = {n: C.tstat(np.delete(T, order[:n])) for n in (5, 20)}
    if o["dump"]: np.savez(o["dump"], d=dd[D], q=B["m"][A["E"][:, 1] + 1], w=w, R=A["R"], sp=A["sp"], X=X, y0=y0, T=T, who=dd[who], partial=part, far=far, cut=[cut[5], cut[20]], net=net, d5=dd[F["D"]], q5=B["m"][F["E"][:, 1] + 1], w5=F["w"], R5=F["R"], sp5=F["sp"], **{"two_" + k: q for k, q in A["P"].items()}, **{"two5_" + k: q for k, q in F["P"].items()})
    print(f"[EV-2 คำนวณซ้ำ · exit {r0}] ปี {y0} ขึ้นไป · วัน {len(T)} · ไม้ {len(v)} · t {t:+.4f} · p ด้านเดียว (ไปต่อ) {p:.6f} (se {se:.6f}) · {'ผ่าน' if p <= .05 else 'ไม่ผ่าน'} · ไปต่อเฉลี่ย {v.mean() / 2:+.5f} R/ไม้ · หลังต้นทุน {net.mean():+.5f} R/ไม้")
    print(f"ประกอบ (ไม่ใช้ตัดสิน): t หลังหัก posrange, ret60 {part:+.4f} · t เทียบระดับหลอก 5$ {far:+.4f} (ไม้หลอก {len(F['w'])}) · ตัด 5 / 20 วันใหญ่สุด t {cut[5]:+.4f} / {cut[20]:+.4f}")
    Y = yr[who]; print("รายปี: " + " · ".join(f"{y} {T[Y == y].sum():+.3f} ({int((yr[D] == y).sum())} ไม้)" for y in np.unique(Y)))
    if abs(p - .05) < 4 * se: print("คำเตือน: p อยู่ใกล้ 0.05 ในระยะความคลาดเคลื่อนของการสุ่ม")
    if len(rules) > 1: print(f"ด้วย exit เดิม (รายงานอย่างเดียว): t {C.tstat(G.per_day(A['v']['bid'], D)[0]):+.4f}")
    print(f"เวลา {time.time() - t0:.0f} วินาที"); return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]) if len(sys.argv) > 2 else print(__doc__) or 2)
