#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sv1_silver — card SV-1: โลหะเงินระหว่างวันบอกทิศทองจนถึงสิ้นวันเพิ่มจากตัวแปรของทองเองไหม (SEARCH 2012–2020 · sim)
การคำนวณทั้งหมด = xa1_fx (ไม่แก้) เปลี่ยนเฉพาะตลาดที่ใช้เป็นตัวแปร จำนวนช่อง seed card และบรรทัด freeze
usage: sv1_silver.py --selftest | clock <ag.npz> <m1.csv…> | cover | world | sum | power | test (อาร์กิวเมนต์เหมือน xa1_fx)
ต่างจากค่าเงิน: ตลาดโลหะเปิด 01:00 จึงใช้ close ของแท่งแรกที่เริ่ม 01:00–01:05 เป็นราคาฐานของวัน
clock = ทุกสัปดาห์ต้องได้ส่วนต่าง 0 นาที และช่องว่างเกิน 24 ชม. ต้องตรงเวลานิวยอร์กหรือตรงกับช่องว่างของไฟล์ทอง"""
import os, sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import xa1_fx as M
D, N2 = M.D, M.N2; BASE, NY = M.code, ZoneInfo("America/New_York"); S = "XAGUSD"
M.CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_SV1_intraday_silver.md"); M.SEED = 20270106; M.SYM = (S,); M.FEAT = ["เงิน 60 นาที", "เงินตั้งแต่ 01:00"]; M.NF = 2; M.CELLS = [(w, f) for w in M.W3 for f in M.FEAT]; M.BETA = (.8,); M.INJ = (("06–11", 0), ("12–16", 1), ("17–21", 0)); M.SCEN = (("p0", "เงินขยับพร้อมทอง ไม่มีอะไรนำ"), M.SCEN[1])
def code(): return D.sha((BASE() + D.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(ag, files): return "SV1-FREEZE sha256 " + D.sha((code() + D.sha(open(ag, "rb").read()) + D.freeze_line(files)).encode())
M.code, M.freeze_line = code, freeze_line


def feats(Z, dts):
    """(วัน, 16 ชั่วโมง, 2): ผลตอบแทน 60 นาที และตั้งแต่แท่งแรกของวัน"""
    d = np.array(dts, "M8[D]").astype(np.int64)[:, None] * 1440; q = d + np.array(D.DAY)[None] * 60; t, p = Z[S + "_t"], Z[S + "_p"]; now = M.at(t, p, q); i = np.minimum(np.searchsorted(t, d + 60), len(t) - 1); return np.stack([now - M.at(t, p, q - 60), now - np.where((t[i] >= d + 60) & (t[i] <= d + 65), p[i], np.nan)], -1)


def cover(ag, files):
    X = D.load(files); F = np.isfinite(feats(np.load(ag), X["dts"])); ev = np.isfinite(X["P"][:, M.N1.K:]).all(2); bad = 0
    for y in np.unique(X["yr"]): m = X["yr"] == y; n = ev[m].sum(); c = [(F[m][..., j] & ev[m]).sum() / n for j in (0, 1)] + [(F[m].all(2) & ev[m]).sum() / n]; bad += c[2] < M.COVER; print(f"{y}: เหตุการณ์ {int(n)} · มีเงิน 60 นาที {c[0]:.4f} · ตั้งแต่ 01:00 {c[1]:.4f} · ครบทั้งสอง {c[2]:.4f}")
    print(f"[cover] {'PASS' if not bad else 'FAIL'}"); return 1 if bad else 0


def weeks(t, p, u, v):
    """รายสัปดาห์: (วันจันทร์, ส่วนต่างที่ดีสุด, ค่าที่ดีสุด, ค่าที่ 0) · ข้อมูลไม่พอ = ส่วนต่าง None"""
    w0 = lambda x: (x // 1440 + 3) // 7; a, b = w0(t), w0(u); o = []
    for w in np.unique(a):
        i, j = (slice(*np.searchsorted(z, [w, w + 1])) for z in (a, b)); c = M.lags(t[i], p[i], u[j], v[j]) if j.stop - j.start > 300 else np.full(2 * M.LAG + 1, np.nan); k = int(np.nanargmax(c)) - M.LAG if np.isfinite(c).any() else None; o.append((str(date(1970, 1, 1) + timedelta(days=int(w) * 7 - 3)), k, np.nanmax(c) if k is not None else np.nan, c[M.LAG]))
    return o


def hours(u, t=None):
    """(จำนวนช่องว่างเกิน 24 ชม., จำนวนที่รับเพราะไฟล์ทอง t ปิดและเปิดห่างไม่เกิน 5 นาที, ที่เหลือ) · ปกติ = ปิดวันศุกร์ 16:00–17:00 เปิดวันอาทิตย์ 17:00–18:59 เวลานิวยอร์ก หรือ 20 ธ.ค.–5 ม.ค."""
    m = lambda x: (datetime(1970, 1, 1) + timedelta(minutes=int(x))).replace(tzinfo=M.EET).astimezone(NY); g = np.flatnonzero(np.diff(u) > 1440); bad = []; same = 0; k = np.flatnonzero(np.diff(t) > 1440) if t is not None else np.empty(0, int)
    for i in g:
        c, o = m(u[i]), m(u[i + 1])
        if (c.weekday() == 4 and (c.hour == 16 or (c.hour, c.minute) == (17, 0)) and o.weekday() == 6 and o.hour in (17, 18)) or (c.month, c.day) >= (12, 20) or (c.month, c.day) <= (1, 5): continue
        if len(k) and ((np.abs(t[k] - u[i]) <= 5) & (np.abs(t[k + 1] - u[i + 1]) <= 5)).any(): same += 1
        else: bad.append(f"{c:%Y-%m-%d %a %H:%M}→{o:%a %H:%M}")
    return len(g), same, bad


def clock(ag, files):
    Z = np.load(ag); t, p = M.m1(files); W = weeks(t, p, Z[S + "_t"], Z[S + "_p"]); bad = [w for w in W if w[1] != 0]; n, z, h = hours(Z[S + "_t"], t); low = min(w[3] for w in W if w[1] == 0)
    for w in bad: print("ไม่ผ่าน", *w)
    print(f"สัปดาห์ {len(W)} · ส่วนต่าง 0 = {len(W) - len(bad)} · ค่าที่ 0 ต่ำสุด {low:.2f} · ช่องว่างเกิน 24 ชม. {n} · วันหยุดที่ทองปิดพร้อมกัน {z} · เวลาเปิดปิดผิดปกติ {len(h)}: {h}\n[clock] {'FAIL' if bad or h else 'PASS'}"); return 1 if bad or h else 0


M.clock, M.feats, M.cover = clock, feats, cover


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(3); a = int(np.datetime64("2015-01-05T00:00", "m").astype(np.int64)); t = np.arange(a, a + 14 * 1440); x = g.normal(size=len(t)); p = np.cumsum(x); v = np.cumsum(.8 * x + .6 * g.normal(size=len(t))); u = t.copy(); u[7 * 1440:] += 60; k = u < a + 14 * 1440; ok("สัปดาห์ที่เลื่อน 60 นาทีถูกจับ สัปดาห์ปกติได้ 0", [w[1] for w in weeks(t, p, u[k], v[k])] == [0, 60])
    m = lambda s: int(np.datetime64(s, "m").astype(np.int64)); ok("ปิดเปิดถูกเวลา = ไม่แจ้ง · เลื่อนหนึ่งชั่วโมง = แจ้ง", hours(np.array([m("2015-01-09T23:59"), m("2015-01-12T00:01")])) == (1, 0, []) and len(hours(np.array([m("2015-01-10T00:59"), m("2015-01-12T01:01")]))[2]) == 1); h = np.array([m("2015-04-02T23:59"), m("2015-04-06T01:00")]); ok("Good Friday: รับเมื่อทองปิดพร้อมกัน · ไม่รับเมื่อทองต่างหนึ่งชั่วโมง", hours(h, h + 3)[1:] == (1, []) and len(hours(h, h + 60)[2]) == 1)
    T = np.arange(a, a + 1440); Z = {S + "_t": T, S + "_p": np.cumsum(g.normal(0, 1e-4, 1440))}; T, P = T[60:], Z[S + "_p"]; Z = {S + "_t": T, S + "_p": P[60:]}; F = M.feats(Z, ["2015-01-05"]); ok("สองตัวแปรของเงินเมื่อตลาดเปิด 01:00 (ไม่มีแท่งก่อนหน้า)", F.shape == (1, 16, 2) and np.isclose(F[0, 4, 0], P[599] - P[539]) and np.isclose(F[0, 4, 1], P[599] - P[60]) and np.isnan(M.feats({k: v[10:] for k, v in Z.items()}, ["2015-01-05"])[0, 4, 1]))
    X = g.normal(size=(320, 16, len(D.USE))); F = .6 * X[..., :2] + .8 * g.normal(size=(320, 16, 2)); _z, A = M.resid(F, X); y = g.normal(size=(320, len(D.SLOTS))); Q, _n = N2.parts(A, N2.put(y, "12–16", A[1][..., 1], .25)); ok("หกช่อง และสัญญาณที่ใส่อยู่ในช่องที่ถูก", Q.shape[1] == 6 and M.CELLS[int(np.abs(D.tstat(Q)).argmax())] == ("12–16", "เงินตั้งแต่ 01:00")); ok("รหัส code ต่างจาก XA-1", code() != BASE())
    print(f"[sv1] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


M.selftest = selftest
if __name__ == "__main__": sys.exit(M.main(sys.argv))
