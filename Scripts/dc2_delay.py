#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dc2_delay — รายงานหลัง `test` ของ DC-2: การย้อนหลังแท่งยืนยัน DC เหลือเท่าไรเมื่อเข้าช้า 1/3/10 แท่ง (แยกการแกว่งของ quote ระยะสั้น) · ไม่ใช้ตัดสิน
สูตรคัดจาก Research/find/ev1_d2_delay.py (ไม้ชุดเดียวกันทุกกรณี · spread เฉลี่ยของแท่ง) เปลี่ยนเฉพาะที่มาของ M1 และปี · (ก) กติกา EV-1 (ข) ราคากลาง ไม่มี stop
usage: dc2_delay.py search <ev1_d2_delay.out> <m1.csv…> (2012–2020 ต้องตรงทุกบรรทัด) | new <dc2 npz> <de2 npz…> -- <m1.csv…> (ต้องเปิดผล DC-2 แล้ว)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import dc2_run as C, ask_exit as AX
import numpy as np
R2, V, D = C.R2, C.E1, C.D; LAG = (0, 1, 3, 10)


def report(ctx, first):
    """→ บรรทัดรายงานของเหตุการณ์ตั้งแต่วัน first (วันจริง)"""
    tab = V.table(ctx); A = V.assemble(ctx, tab); d0 = int(np.searchsorted(A["date"] - R2.SHIFT, first)); m = (A["kind"] == C.K) & (A["j"] >= d0); j, w, q, R = A["j"][m], np.sign(A["w"][m]), A["q"][m], A["R"][m]; n = len(A["date"]) - d0; fin, late = (np.array([x[k] for x in tab])[j] for k in ("fin", "late")); j = j - d0; g = np.random.default_rng(1); out = []
    tm = ctx["tmin"]; mid = lambda i, k: ctx[k][i] + ctx["sp"][i] * V.PT / 2; good = (q + 1 + max(LAG) < fin) & (tm[np.minimum(q + 1 + max(LAG), len(tm) - 1)] - tm[q] <= 20); out.append(f"ไม้ D {len(j)} · ใช้ได้ทุกกรณี {good.sum()}"); j, w, q, R, fin, late = (v[good] for v in (j, w, q, R, fin, late)); e = np.minimum(np.searchsorted(tm, tm[q + 1] + V.HOLD), fin)
    def show(s, y): T = np.bincount(j, w * y, n); t = T.sum() / np.sqrt((T ** 2).sum()); M = np.abs(D.null(T[:, None], g, 20000)); out.append(f"{s:38s} ไปต่อเฉลี่ย {(w * y).mean() / 2:+.4f} R · t {t:+.2f} · p สองด้าน {(M >= abs(t)).mean():.4f}")
    walk = AX.walk if "ao" in ctx else V.walk
    for k in LAG: P = walk(ctx, q + 1 + k, fin, late, R)[1] / R[:, None]; show(f"(ก) กติกา EV-1 · เข้าช้า {k} แท่ง", P[:, 0] - P[:, 1])
    for k in LAG: show(f"(ข) ราคากลาง ไม่มี stop · เข้าช้า {k} แท่ง", 2 * (mid(e, "o") - mid(q + 1 + k, "o")) / R)
    for a, b in ((0, 1), (1, 3), (3, 10), (10, 30), (30, 60)): x, z = np.minimum(q + 1 + a, e), np.minimum(q + 1 + b, e); show(f"(ข) เฉพาะช่วงแท่งที่ {a}–{b}", 2 * (mid(z, "o") - mid(x, "o")) / R)
    return out


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]; day = lambda s: int(np.datetime64(s, "D").astype(int))
    if m == "search" and len(f) >= 2:
        L = report(R2.ctx_of(f[1:], False), day("2012-01-01")); old = [x.rstrip() for x in open(f[0], encoding="utf-8").read().splitlines() if x.strip()]; bad = [i for i in range(max(len(L), len(old))) if L[i:i + 1] != old[i:i + 1]]; print("\n".join(L) + f"\n[dc2_delay] บรรทัดที่ไม่ตรงกับผลเดิม {bad} · {'FAIL' if bad else 'PASS'}"); return 1 if bad else 0
    if m == "new" and "--" in f and f.index("--") >= 2:
        i = f.index("--"); z, de2, csv = f[0], f[1:i], f[i + 1:]; r = R2.Q.state()[R2.Q.NAMES.index("DC2")]["res"]
        if R2.Q.got(r, "freeze") != C.freeze_line([z] + de2): print("STOP ยังไม่เปิดผล DC-2 ของ npz ชุดนี้"); return 2
        if R2.base(D.sha("".join(D.sha(open(x, "rb").read()) for x in csv).encode())) != r["base"]: print("STOP M1 คนละชุดกับผล DC-2"); return 2
        print("\n".join([f"[dc2_delay] ปี {C.load(z, de2)[1]} ขึ้นไป · รายงานอย่างเดียว"] + report(R2.ctx_of(csv, True), day(f"{C.load(z, de2)[1]}-01-01")))); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
