#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fl2_confirm — card FL-2: ยืนยันสองช่องของ FL-1 (USDJPY ขึ้นเกินที่ทองอธิบายได้ → ทองลงใน 15 นาที) บนข้อมูลก่อนปี 2011
คะแนน เหตุการณ์ และผล = fl1_fx_lead และ lg1_lead (ไม่แก้) · ไฟล์นี้มีเฉพาะการโหลด นาฬิกา สถิติสองช่อง และลำดับเปิดผล
usage: fl2_confirm.py --selftest | prep <out.npz> <HistData csv…> | same <hist.npz> <fx.npz ของ XA-1> | clock <hist 2012–2016.npz> <hist 2003–2010.npz> <โฟลเดอร์ s_XUDL*.csv> <ปีแรกที่ตรวจ> | direct <hist 2003–2010.npz> <โฟลเดอร์ tick> <ปีแรกที่ตรวจ> | jump <ปีแรกที่ตรวจ> <M1 csv…> | cover|power|test <hist 2003–2010.npz> <npz ของ DE-2…> -- <M1 csv…>
same, clock, direct ใช้ค่าเงินกับค่าเงินเท่านั้น · jump ใช้ขนาดการแกว่งของทองอย่างเดียว ไม่มีทิศ · clock เป็นรายงาน ไม่ใช่ด่าน · direct และ jump: exit 0 ผ่าน · 1 หยุดใบ (นาฬิกาผิด หรือ direct ครบ 10 วัน UTC แล้วหลักฐานยังไม่พอ) · 3 เครือข่ายล้มเหลว รันต่อ · 4 หลักฐานไม่พอ · cover นับแท่ง · power ใช้ผลที่สลับเครื่องหมายทั้งวันเท่านั้น · test ต้องมีบรรทัด FL2-FREEZE และลำดับของทุกใบก่อนหน้าครบ"""
import contextlib, io, os, sys, time
from datetime import date, datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import fl1_fx_lead as F1
import de2_run as R
import de2_clock as K
import de2_data as DK
Q, V, D = R.Q, F1.V, F1.D; CARD = os.path.join(HERE, "..", "Plan", "TRELLIS-010_card_FL2_usdjpy_confirm.md"); SEED, NNULL, NPOW = 20270917, 200000, 20000
TWO = ("USDJPY 5 น. → ทอง 15 น. · 12–16", "USDJPY 15 น. → ทอง 15 น. · 06–11"); PICK = [V.NAME.index(x) for x in TWO]; RHO = (.0163, .0137); NEED, HAVE, ALIKE = .8, .8, .9; PAIR = F1.PAIR; REF = {"EURUSD": ("s_XUDLERD.csv", -1), "USDJPY": ("s_XUDLJYD.csv", 1)}; STALE = 5; CLEAR, BACK = .2, 500; HRS = (7, 11, 14); LAG = 120; MISS, GROUP, STEP = 8, 12, 6; PATIENT, LAST = 3, 10; CUT, SLIDE = 125, 21


def code(): return D.sha((R.code() + F1.code() + "".join(D.sha(open(os.path.join(HERE, x), "rb").read().replace(b"\r\n", b"\n")) for x in ("de2_clock.py", "de2_data.py", "fl2_confirm.py"))).encode())
def freeze_line(hist, npz, m1): return "FL2-FREEZE sha256 " + D.sha((code() + "".join(D.sha(open(f, "rb").read()) for f in (hist, *sorted(npz), *m1))).encode())


def stamp(y0, *files): return f"ปีแรก {y0} · code {code()[:12]} · ข้อมูล " + " ".join(D.sha(open(f, "rb").read())[:12] for f in files)


def prep(out, files):
    """HistData ASCII 1 นาที: `YYYYMMDD HHMMSS;O;H;L;C;V` · เวลา EST คงที่ (UTC−5) → นาทีของ server · log ของ close (bid)"""
    o = {}
    for s in PAIR:
        r = [x.split(";") for f in sorted(files, key=os.path.basename) if s in os.path.basename(f) for x in open(f, encoding="ascii").read().split("\n") if x.strip()]; t = np.array([f"{x[0][:4]}-{x[0][4:6]}-{x[0][6:8]}T{x[0][9:11]}:{x[0][11:13]}" for x in r], "M8[m]").astype(np.int64); p = np.array([float(x[4]) for x in r]); assert (p > 0).all()
        y = t.astype("M8[m]").astype("M8[Y]").astype(int) + 1970; assert len(t) and (((y >= 2002) & (y <= 2010)).all() or ((y >= 2012) & (y <= 2020)).all()), "ปีต้องอยู่ใน 2002–2010 หรือ 2012–2020 อย่างใดอย่างหนึ่ง"
        u, i = np.unique(t, return_index=True); a = V.M.server(u + 300); j = np.argsort(a, kind="stable"); a, q = a[j], np.log(p[i])[j]; k = np.r_[np.diff(a) > 0, True]; o[s + "_t"], o[s + "_p"] = a[k], q[k]; print(f"{s}: {len(t)} แถว · นาทีซ้ำ {len(t) - len(u)} · {u.astype('M8[m]')[0]} ถึง {u.astype('M8[m]')[-1]} EST · ผลตอบแทนนาทีเดียวใหญ่สุด {np.abs(np.diff(q[k]))[np.diff(a[k]) == 1].max() * 100:.2f}%")
    np.savez(out, **o)


def seasons(t):
    d = t.astype("M8[m]"); mo = d.astype("M8[M]").astype(int) % 12 + 1; return d.astype("M8[Y]").astype(int) + 1970, {"หนาว": np.isin(mo, (11, 12, 1, 2)), "ร้อน": np.isin(mo, (4, 5, 6, 7, 8, 9))}


def five(t, a, b):
    """corr ของผลตอบแทน 5 นาทีของสองแหล่ง บนนาทีที่มีแท่งทั้งสองแหล่งทั้งสองปลาย · 06:00–17:00 server ซึ่งเป็นเวลาที่ใบนี้ใช้"""
    i = np.searchsorted(t, t - 5); m = (t[i] == t - 5) & (t % 1440 >= 360) & (t % 1440 <= 1020); return np.corrcoef((a - a[i])[m], (b - b[i])[m])[0, 1]


def same(hist, fx):
    """HistData เทียบไฟล์ที่ FL-1 ใช้ (2012–2020 · นาฬิกาพิสูจน์แล้ว) ทุกปีทุกฤดู: ผลตอบแทนนาทีตรงกันที่เลื่อน 0 นาที · ผลตอบแทน 5 นาที corr ≥ ALIKE"""
    a, b, bad = np.load(hist), np.load(fx), 0
    for s in PAIR:
        t, i, j = np.intersect1d(a[s + "_t"], b[s + "_t"], return_indices=True); (y, S), row = seasons(b[s + "_t"]), []
        for v in range(2012, 2021):
            for n, k in S.items(): g = k & (y == v); c = V.M.lags(b[s + "_t"][g], b[s + "_p"][g], a[s + "_t"], a[s + "_p"]); m = int(np.nanargmax(c)) - V.M.LAG; q = seasons(t)[1][n] & (seasons(t)[0] == v); e = five(t[q], a[s + "_p"][i][q], b[s + "_p"][j][q]); x = m != 0 or not e >= ALIKE; bad += x; row.append(f"{v} {n} เลื่อน {m:+d} (1 นาที {c[V.M.LAG]:.2f} · 5 นาที {e:.3f}){' ✗' if x else ''}")
        print(f"{s}: " + " · ".join(row) + f" · ส่วนต่างราคามัธยฐาน {np.median(np.abs(a[s + '_p'][i] - b[s + '_p'][j])) * 1e4:.2f} bp")
    print(f"[same] {'FAIL' if bad else 'PASS'}"); return 1 if bad else 0


def daily(folder, s):
    f, sg = REF[s]; return {d: v ** sg for d, v in K.fixes(os.path.join(folder, f)).items() if v > 0}


def table(t, p, fix):
    """เหมือน de2_clock.table แต่รับ close (รู้ราคา ณ สิ้นนาที): ราคาที่รู้ ณ นาที m = แท่งที่เริ่มไม่เกิน m−1"""
    days = np.array(sorted(set((t // 1440).tolist()) & set(fix))); want = days[:, None] * 1440 + np.arange(1440); i = np.searchsorted(t, want - 1, side="right") - 1; ok = (i >= 0) & (want - 1 - t[np.maximum(i, 0)] <= STALE); return days, np.where(ok, 1e4 * np.abs(np.exp(p[np.maximum(i, 0)]) / np.array([fix[d] for d in days.tolist()])[:, None] - 1), np.nan)


def clock(known, new, folder, y0):
    """นาทีของราคาอ้างอิงรายวันหาจาก 2012–2016 แล้วใช้ตัดสินปี y0–2010 (เกณฑ์ de2_clock.judge) · รายงานอย่างเดียว ด่านนาฬิกาคือ direct"""
    a, b, bad = np.load(known), np.load(new), 0
    for s in PAIR: d, E = table(a[s + "_t"], a[s + "_p"], daily(folder, s)); k = d < 17167; w = K.best(E[k])[0]; print(f"{s}: นาทีอ้างอิงจาก 2012–2016 = {w}"); bad += K.judge(d[k], E[k], w, 2012, 2016); d, E = table(b[s + "_t"], b[s + "_p"], daily(folder, s)); bad += K.judge(d, E, w, y0, 2010)
    print(f"[clock] รายงาน: {'ไม่ตรง' if bad else 'ตรง'} · {stamp(y0, known, new)}"); return 0


def sun(y, m, n): f = date(y, m, 1); return f + timedelta(days=(6 - f.weekday()) % 7 + 7 * (n - 1))
def last(y, m): return max(date(y, m, x) for x in range(25, 32) if date(y, m, x).weekday() == 6)
def us(y): return (sun(y, 4, 1), last(y, 10)) if y < 2007 else (sun(y, 3, 2), sun(y, 11, 1))          # ช่วงเวลาฤดูร้อนของสหรัฐ (กฎใหม่ตั้งแต่ 2007)


def weekly(y0):
    """สัปดาห์ละหนึ่งวัน หมุนจันทร์ถึงศุกร์ นับจาก 2003-05-05 (ข้อมูลทองเริ่ม) ตั้งแต่ปี y0 ถึง 2010 → [(วัน, อยู่ในช่วงที่สหรัฐกับยุโรปปรับเวลาไม่ตรงกัน)]"""
    D = [date(2003, 5, 5) + timedelta(days=7 * i + i % 5) for i in range(400)]; return [(d, (last(d.year, 3) <= d < last(d.year, 10)) != (us(d.year)[0] <= d < us(d.year)[1])) for d in D if y0 <= d.year <= 2010]


def spans(n):
    """หน้าต่างละ GROUP เลื่อนทีละ STEP หน้าต่างสุดท้ายชิดท้าย → [(เริ่ม, จบ)]"""
    return sorted({(a, a + GROUP) for a in [*range(0, n - GROUP + 1, STEP), n - GROUP]}) if n > GROUP else [(0, n)] * (n > 0)


def tick(s, t, folder, get):
    """log ของ bid สุดท้ายในแต่ละนาทีของชั่วโมง UTC t จาก Dukascopy · เก็บเฉพาะไฟล์ที่มี tick (404 หรือว่าง = NaN ไม่เก็บ รันใหม่จึงถามใหม่) · เครือข่ายล้มเหลว = โยนออก"""
    f = os.path.join(folder, f"{s}_{t:%Y%m%d_%H}.bi5"); x = np.full(60, np.nan)
    if not os.path.exists(f):
        for i in range(4):
            try: _c, b = get(f"/datafeed/{s}/{t:%Y}/{t.month - 1:02d}/{t:%d}/{t:%H}h_ticks.bi5"); n = len(DK.decode(b)); break
            except Exception:
                if i == 3: raise
                if isinstance(get, DK.Site): time.sleep(20 * (i + 1))
        if not n: return x
        with open(f + ".part", "wb") as h: h.write(b)
        os.replace(f + ".part", f)
    k = DK.decode(open(f, "rb").read()); x[k["ms"] // 60000] = np.log(k["bid"].astype(float)); return x


def pairs(T, P, s, d, folder, get):
    """รายชั่วโมง: ผลตอบแทนนาทีเดียวของ tick (59) กับของ HistData ที่ทุกการเลื่อน ±LAG (59 + 2·LAG)"""
    o = []
    for h in HRS: t = datetime(d.year, d.month, d.day, h); x = tick(s, t, folder, get); a = int(V.M.server(np.array([int((t - datetime(1970, 1, 1)).total_seconds()) // 60]))[0]) - LAG; y = np.full(60 + 2 * LAG, np.nan); i = slice(*np.searchsorted(T, [a, a + len(y)])); y[T[i] - a] = P[i]; o.append((np.diff(x), np.diff(y)))
    return o


def shifts(X, Y):
    """corr ที่ทุกการเลื่อน (NaN = นาทีร่วมไม่ถึง 60 หรือฝั่งใดไม่ขยับ)"""
    V = np.concatenate([np.lib.stride_tricks.sliding_window_view(y, 59)[:2 * LAG + 1] for y in Y], 1); k = np.isfinite(X) & np.isfinite(V); n = np.maximum(k.sum(1, keepdims=True), 1); z = []
    for v in (np.broadcast_to(X, V.shape), V): v = np.where(k, v, 0.); z.append(np.where(k, v - v.sum(1, keepdims=True) / n, 0.))
    a, b = z; s = (a * a).sum(1), (b * b).sum(1); ok = (n[:, 0] >= 60) & (s[0] > 1e-16) & (s[1] > 1e-16); return np.where(ok, (a * b).sum(1) / np.sqrt(np.where(ok, s[0] * s[1], 1.)), np.nan)


def top(c): q = np.sort(c[np.isfinite(c)]); return int(np.nanargmax(c)) - LAG, q[-1], q[-2]


def even(v): k = np.isfinite(v); s = np.abs(v[k]).sum() / max(k.sum(), 1); return v / (s or 1.)


def best(o, group=False):
    """ok = ชี้ชัดที่ 0 · ผิด = ชี้ชัดที่นาทีอื่นเดียวกัน ทั้งค่าเดิมและเมื่อตัดค่าที่ 3 เท่าของขนาดเฉลี่ย (กันราคากระโดดครั้งเดียวใกล้ขอบนาที) · ไม่ชัด = ไม่ชี้ชัดหรือสองแบบไม่ตรงกัน · ไม่มี = นาทีร่วมไม่ถึง 60
    ชี้ชัด: หนึ่งวัน = สูงสุดห่างอันดับสอง ≥ CLEAR · group (หลายสัปดาห์) = ทุกสัปดาห์ถ่วงเท่ากันด้วยขนาดเฉลี่ยของตัวเอง และอันดับสองไม่เกินครึ่งของสูงสุด (ไม่ขึ้นกับความหยาบของราคา)"""
    if not o: return "ไม่มี", ""
    if group: o = [(even(x), even(y)) for x, y in o]
    clear = (lambda a, b: 0 < a >= 2 * b) if group else (lambda a, b: a - b >= CLEAR); X, Y = np.concatenate([x for x, _y in o]), np.stack([y for _x, y in o]); c = shifts(X, Y)
    if np.isfinite(c).sum() < 2: return "ไม่มี", ""
    m, a, b = top(c); w = "ไม่ชัด" if not clear(a, b) else "ok" if m == 0 else "ผิด"
    if w == "ผิด": m2, a2, b2 = top(shifts(*(np.clip(v, -3 * np.nanmean(np.abs(v)), 3 * np.nanmean(np.abs(v))) for v in (X, Y)))); w = "ผิด" if m2 == m and clear(a2, b2) else "ไม่ชัด"
    return w, f"เลื่อน {m} · corr {a:.3f} อันดับสอง {b:.3f}"


def judge_days(days, hours, late=False):
    """days = สถานะรายสัปดาห์เรียงตามเวลา (ล้ม = ถามแล้วไม่สำเร็จ · ไม่ถาม = ต้นทางล่มจึงหยุดถาม) · hours = สถานะของทุกหน้าต่างของทุกชั่วโมง · late = รันมาครบ PATIENT วัน UTC
    → 1 มีที่ใดชี้ว่าผิด · 3 เครือข่าย รันต่อ · 4 หลักฐานไม่พอ · 0 ผ่าน · เมื่อ late: ล้ม = ไม่มีไฟล์ แต่วันที่ไม่ถูกถามไม่มีวันผ่าน"""
    if "ผิด" in [*days, *hours]: return 1
    if "ไม่ถาม" in days or ("ล้ม" in days and not late): return 4 if late else 3
    run = far = 0
    for x in days: run = run + 1 if x in ("ไม่มี", "ล้ม") else 0; far = max(far, run)          # วันที่ไม่ชัดตัดสินด้วยหน้าต่างรายชั่วโมง
    return 4 if far > MISS or set(hours) != {"ok"} else 0


def settle(r, stopped, k):
    """r = ผลของทุกคู่ในรอบนี้ · stopped = เคยถูกหยุดบนไฟล์ HistData นี้ · k = จำนวนวัน UTC ที่รันแล้วยังไม่จบรวมวันนี้ → ผลของรอบ · ครบ LAST วันแล้วยังไม่ผ่าน = หยุดใบ (1)"""
    e = next((x for x in (1, 3, 4) if x in r), 0); return 1 if stopped or (e and k >= LAST) else e


def direct(hist, folder, y0, get=None, today=None):
    """HistData เทียบ tick ของ Dukascopy คู่เงินเดียวกัน สัปดาห์ละหนึ่งวัน วันละ 3 ชั่วโมง · ตัดสินด้วย judge_days ต่อคู่ แล้ว settle · บันทึกข้างไฟล์ HistData ผูกกับ hash ของไฟล์นั้น: ผล 1 เป็นที่สุด"""
    if not 2003 <= y0 <= 2010: print(f"[direct] STOP ปี {y0} อยู่นอก 2003–2010"); return 2
    book = f"{hist}.{D.sha(open(hist, 'rb').read())[:12]}.direct"; log = open(book, encoding="utf-8").read().split() if os.path.exists(book) else []; today = today or f"{datetime.now(timezone.utc):%Y-%m-%d}"
    if "STOP" in log: print("[direct] FAIL เคยถูกหยุดบนไฟล์ HistData นี้แล้ว"); return 1
    z, get, W, r = np.load(hist), get or DK.Site(1.), weekly(y0), []; os.makedirs(folder, exist_ok=True); k = len({*log, today})
    def shut(_u): raise OSError
    for s in PAIR:
        S, O, down = [], [], 0
        for d, turn in W:
            off = down >= 5                                      # ต้นทางล่ม: หยุดถาม แต่ยังตัดสินไฟล์ที่มีแล้ว
            try: o = pairs(z[s + "_t"], z[s + "_p"], s, d, folder, shut if off else get)
            except Exception as e: S.append("ไม่ถาม" if off else "ล้ม"); O.append(None); down += 1; print(f"{s} {d} {S[-1]} {type(e).__name__}", flush=True); continue
            down = down if off else 0; x, w = best(o); S.append(x); O.append(o); print(f"{s} {d} {x} {w}{' · ช่วงเปลี่ยนเวลา' if turn else ''}", flush=True)
        H = [(h, a, b, *best([O[i][n] for i in range(a, b) if O[i]], True)) for n, h in enumerate(HRS) for a, b in spans(len(W))]; r.append(judge_days(S, [x[3] for x in H], k >= PATIENT)); print("\n".join(f"{s} ชั่วโมง {h:02d} UTC {W[a][0]} ถึง {W[b - 1][0]}: {x} {w}" for h, a, b, x, w in H)); print(f"{s}: " + " ".join(f"{q} {S.count(q)}" for q in ("ok", "ผิด", "ไม่ชัด", "ไม่มี", "ล้ม", "ไม่ถาม")) + f" จาก {len(S)} สัปดาห์ · หน้าต่างรายชั่วโมงที่ ok {sum(x[3] == 'ok' for x in H)} จาก {len(H)} · ช่วงเปลี่ยนเวลาที่ชี้ชัด {sum(x == 'ok' for x, (_d, u) in zip(S, W) if u)} จาก {sum(u for _d, u in W)} · ผล {r[-1]}", flush=True)
    e = settle(r, False, k)
    if e:
        with open(book + ".part", "w", encoding="utf-8") as h: h.write(" ".join([*sorted({*log, today}), *["STOP"] * (e == 1)]))
        os.replace(book + ".part", book)
    print(f"[direct] { {0: 'PASS', 1: 'FAIL: หยุดใบ' + ('' if 1 in r else f' (ครบ {LAST} วัน UTC หลักฐานยังไม่พอ)'), 3: 'ยังไม่ครบ: รันต่อ', 4: 'หลักฐานไม่พอ: รันซ้ำได้'}[e]} · วัน UTC ที่ {k} · {stamp(y0, hist)}"); return e


def peak(P):
    """รูปการแกว่ง ±60 นาทีรอบ 08:30 → ok = นาทีที่แรงสุดคือ 08:30 พอดี · ผิด = นาทีอื่น · อัตราส่วนกับอันดับสองพิมพ์ให้เห็นเท่านั้น"""
    o = np.argsort(-P, kind="stable"); m = int(o[0]) - 60; return "ok" if m == 0 else "ผิด", f"แรงสุดที่ {m:+d} นาที · {P[o[0]] / P[o[1]] if P[o[1]] > 0 else np.inf:.2f} เท่าของอันดับสอง ({int(o[1]) - 60:+d})"


def judge_jump(groups, days):
    """groups = สถานะของแต่ละหน้าต่าง · days = จำนวนวันที่ใช้ได้ของทุกปีที่ต้องตรวจ → 1 ผิด · 4 ไม่มีหน้าต่าง หรือปีใดมีน้อยกว่า 3 วัน · 0 ผ่าน"""
    return 1 if "ผิด" in groups else 4 if not groups or not days or min(days.values()) < 3 else 0


def nfp(d): return 510 + 60 * (7 + (last(d.year, 3) <= d < last(d.year, 10)) - (us(d.year)[0] <= d < us(d.year)[1]))          # 08:30 นิวยอร์ก เป็นนาทีของ server


def jump(y0, files):
    """นาฬิกาของทองเอง: วันศุกร์แรกของเดือน (ตัวเลขจ้างงานสหรัฐ 08:30 นิวยอร์ก) นาทีที่ทองแกว่งแรงสุดใน ±60 นาที · หน้าต่างตาม spans ข้ามปีได้"""
    if not 2003 <= y0 <= 2020: print(f"[jump] STOP ปี {y0} นอกช่วง"); return 2
    d8 = lambda s: int(np.datetime64(s, "D").astype(int)); g = gold(files, d8("2003-05-05"), d8("2020-12-31")); r, n = [], {y: 0 for y in range(y0, 2011 if y0 <= 2010 else 2021)}
    for G, k in zip(g["G"], g["day"]):
        d = date.fromordinal(719163 + int(k))
        if d.year not in n or d.weekday() != 4 or d.day > 7: continue
        m = nfp(d); x = np.abs(G[m - 60:m + 61] - G[m - 61:m + 60])
        if np.isfinite(x).sum() >= 60 and np.nansum(x) > 0: r.append((d, np.where(np.isfinite(x), x, 0) / np.nanmean(x))); n[d.year] += 1
    L = [r[a:b] for a, b in spans(len(r))]; S = [peak(np.mean([x for _d, x in q], 0)) for q in L]
    for q, (x, w) in zip(L, S): print(f"{q[0][0]} ถึง {q[-1][0]} ({len(q)} วัน): {x} · {w}")
    e = judge_jump([x for x, _w in S], n); print("วันที่ใช้ได้ต่อปี " + " ".join(f"{y}:{k}" for y, k in n.items()) + f"\n[jump] { {0: 'PASS', 1: 'FAIL นาฬิกาผิด', 4: 'หลักฐานไม่พอ'}[e]} · {stamp(y0, *files)}"); return e


def gold(files, lo, hi):
    """แท่งทองแบบเดียวกับ lg1_lead.load ทุกค่า (selftest เทียบ) ต่างเฉพาะช่วงปีที่รับ"""
    r = [x.split("\t") for f in files for x in open(f, encoding="utf-8").read().splitlines()]; t = np.array([x[0].replace(".", "-") + "T" + x[1][:5] for x in r], "M8[m]").astype(np.int64); assert (np.diff(t) > 0).all(); h, l, c, s = np.array([[float(x[i]) for i in (3, 4, 5, 8)] for x in r]).T; assert np.median(s) > 0, "ไม่มี spread ในช่อง 9"
    if not (t[0] // 1440 >= lo and t[-1] // 1440 <= hi): raise SystemExit("[fl2] STOP: แท่งทองนอกช่วงของใบ")
    d0 = t[0] // 1440; n = int(t[-1] // 1440 - d0 + 1); G = V.dense(t, np.log(c), d0, n); H, L = np.fmax.reduce(V.dense(t, np.log(h), d0, n), 1), np.fmin.reduce(V.dense(t, np.log(l), d0, n), 1); k = np.flatnonzero(np.isfinite(G).sum(1) >= V.FULL); return dict(G=G[k], sp=V.dense(t, s * .01, d0, n)[k], w=(H - L)[k], day=d0 + k, d0=d0, n=n)


def load(hist, files, lo=None, hi=None):
    lo, hi = (int(np.datetime64(x, "D").astype(int)) if y is None else y for x, y in zip(R.SPAN, (lo, hi))); g = gold(files, lo, hi); z = np.load(hist); o = []
    for s in PAIR: o.append(V.pack(g["G"], V.dense(z[s + "_t"].astype(np.int64), z[s + "_p"].astype(float), g["d0"], g["n"])[g["day"] - g["d0"]], g["sp"], g["w"], g["day"].astype("M8[D]").astype("M8[Y]").astype(int) + 1970))
    return {**o[0], "S": tuple(x["S"] for x in o), "day": g["day"][14:]}


def share(d):
    """รายปี: สัดส่วนของเวลาตัดสินใจ 06–16 ที่ทองมีแท่ง ซึ่งค่าเงินมีแท่งครบทั้งสองคู่ในนาทีเดียวกัน"""
    now = V.GRID[:44] - 1; g = np.isfinite(d["G"][:, now]); f = g & np.isfinite(d["S"][0][:, now]) & np.isfinite(d["S"][1][:, now]); return {int(y): f[d["yr"] == y].sum() / max(g[d["yr"] == y].sum(), 1) for y in np.unique(d["yr"])}


def first(sh, y0, last=2010):
    """ปีแรกที่ใช้: ไม่ก่อนปีแรกของ DE-2 และทุกปีจากนั้นถึงปีสุดท้ายมีค่าเงินครบ ≥ HAVE"""
    out = None
    for y in range(last, y0 - 1, -1):
        if sh.get(y, 0) < HAVE: break
        out = y
    return out


def past(yr, y1): return int(yr[max(0, np.flatnonzero(yr >= y1)[0] - BACK)]) if y1 else None      # คะแนนใช้ 250 แถวก่อนหน้า และการหักทองใช้คะแนนอีก 250 แถว


def ready(hist, npz, m1):
    A = R.load(npz); y0, _m = R.use(A); src = str(np.load(npz[0])["src"])
    if src != D.sha("".join(D.sha(open(f, "rb").read()) for f in m1).encode()): raise SystemExit("[fl2] STOP: ไฟล์ M1 ไม่ใช่ชุดที่ DE-2 ใช้")
    d = load(hist, m1); sh = share(d); y1 = first(sh, y0); return d, sh, y0, y1, R.base(src)


def daysums(d, y1):
    """→ คะแนนและผลของสองช่อง (ทุกวันในปีที่ใช้ รวมวันว่าง) · คะแนนใช้ประวัติก่อนปีแรกได้"""
    F, X, _E = V.feats(d["G"], d["S"]); A, _B = V.score(F, X); Y = V.outcome(d["G"], d["R"]); m = d["yr"] >= y1; T, N = V.parts(A[m], Y[m]); return A[m], Y[m], T[:, PICK], N[PICK], d["yr"][m]


def join(T): return (T / np.sqrt((T ** 2).sum(0))).sum(1)
def tee(U): return U.sum() / np.sqrt((U ** 2).sum())
def null(U, n, g): u = U / np.sqrt((U ** 2).sum()); return np.concatenate([(g.integers(0, 2, (min(1000, n - i), len(U))) * 2. - 1) @ u for i in range(0, n, 1000)])


def signal(A, Y, rho):
    """ส่วนเพิ่มรายวันของสองช่องเมื่อคะแนนของแต่ละช่องบอกผลด้วย corr = −rho (ทิศลบ)"""
    return np.stack([V.inject(A, A, Y, -r)[:, i] for i, r in zip(PICK, rho)], 1)


def found(T, G, cut, n, g):
    """สัดส่วนที่พบ เมื่อผลสลับเครื่องหมายทั้งวันแล้วบวกสัญญาณ G · หารรายช่องใหม่ทุกครั้งเหมือน test"""
    k = 0
    for i in range(0, n, 500):
        f = g.integers(0, 2, (min(500, n - i), len(T), 1)) * 2. - 1; S = f * T + G; U = (S / np.sqrt((S ** 2).sum(1, keepdims=True))).sum(2); k += (U.sum(1) / np.sqrt((U ** 2).sum(1)) <= cut).sum()
    return k / n


def cover(hist, npz, m1):
    d, sh, y0, y1, _b = ready(hist, npz, m1); print("ค่าเงินครบทั้งสองคู่เมื่อทองมีแท่ง: " + " · ".join(f"{y} {v:.3f}" for y, v in sh.items()) + f"\nปีแรกของ DE-2 {y0} · ปีแรกที่ใช้ {y1} · วัน {int((d['yr'] >= (y1 or 9999)).sum())} · ปีแรกที่ต้องตรวจนาฬิกา (ประวัติ {BACK} แถว) {past(d['yr'], y1)}\n[cover] {'PASS' if y1 else 'FAIL'}"); return 0 if y1 else 1


def mark(line, folder):
    """บันทึกบรรทัด freeze ลงโฟลเดอร์ผล ได้เฉพาะเมื่อยังไม่มีผลใดของลำดับ → ใช้พิสูจน์ใน test ว่าตรึงก่อนผลแรก"""
    if any(os.path.exists(os.path.join(folder, n + ".txt")) for n in Q.NAMES): return open(os.path.join(folder, "FL2.freeze"), encoding="utf-8").read() == line if os.path.exists(os.path.join(folder, "FL2.freeze")) else False
    p = os.path.join(folder, "FL2.freeze")
    with open(p + ".part", "w", encoding="utf-8", newline="") as h: h.write(line)
    os.replace(p + ".part", p); return True


def power(hist, npz, m1, folder=None):
    if not os.path.isdir(folder or Q.RESULTS): print(f"STOP ไม่มีโฟลเดอร์ผล {folder or Q.RESULTS}"); return 2
    d, sh, y0, y1, _b = ready(hist, npz, m1)
    if not y1: print("[power] FAIL: ไม่มีปีที่ค่าเงินครบพอ"); return 1
    A, Y, T, N, _yr = daysums(d, y1); g = np.random.default_rng(SEED + 1); cut = np.quantile(null(join(T), NNULL, g), .05); P = {q: found(T, signal(A, Y, [q * r for r in RHO]) if q else 0 * T, cut, NPOW, g) for q in (0., 2 / 3, 1.)}; ok = P[1.] >= NEED
    print(f"[FL-2] ปี {y1}–2010 · วัน {len(T)} · วันที่มีเหตุการณ์ {int((T != 0).any(1).sum())}\nไม่ใส่สัญญาณ {P[0.]:.4f} · ครึ่งหนึ่งของที่เห็นใน FL-1 {P[2 / 3]:.3f} · สามในสี่ {P[1.]:.3f} (ต้อง ≥ {NEED})\nปีแรกที่ต้องผ่าน direct และ jump {past(d['yr'], y1)} · {stamp(y1, hist, *m1)}\n[power] {'PASS' if ok else 'FAIL'}")
    if not ok: print("ไม่ผ่านด่าน = หยุด ไม่ test"); return 1
    line = freeze_line(hist, npz, m1)
    if not mark(line, folder or Q.RESULTS): print("STOP มีผลของใบก่อนหน้าแล้ว และบรรทัดที่ตรึงไว้ก่อนผลแรกไม่มีหรือไม่ตรง"); return 2
    print(line); return 0


def opened(S, b):
    """ใบก่อนหน้าครบ: DE2 ผ่าน และ DC2, EV2N, MS2 แต่ละใบผ่าน หรือไม่มีไฟล์ผลและถอนด้วยด่านความไวอยู่แล้วตอนเปิดผลแรก · base เดียวกันทุกใบ"""
    good = lambda r: Q.got(r, "ok") is True and Q.got(r, "base") == b; return good(S[0]["res"]) and all(good(S[j]["res"]) or (S[j]["res"] is None and Q.weak(Q.snap(S, j)) == b) for j in (1, 2, 3))


def test(hist, npz, m1, card=None, plan=None, folder=None):
    folder = folder or Q.RESULTS; line = freeze_line(hist, npz, m1); have = Q.lines("FL2", open(card or CARD, encoding="utf-8").read())
    if have != (line,): print("STOP card ต้องมีบรรทัด FL2-FREEZE พอดีหนึ่งบรรทัดที่ตรงกับ code และข้อมูลชุดนี้"); return 2
    d, sh, y0, y1, b = ready(hist, npz, m1); q = os.path.join(folder, "FL2.txt")
    if not (os.path.exists(os.path.join(folder, "FL2.freeze")) and open(os.path.join(folder, "FL2.freeze"), encoding="utf-8").read() == line): print("STOP ไม่มีบันทึกว่าบรรทัดนี้ถูกตรึงก่อนผลแรกของลำดับ"); return 2
    if not opened(Q.state(plan=plan, folder=folder), b): print("STOP ใบก่อนหน้ายังไม่ครบตามลำดับ"); return 2
    if os.path.exists(q): print("STOP มีไฟล์ผลอยู่แล้ว"); return 2
    if not y1: print("STOP ไม่มีปีที่ค่าเงินครบพอ"); return 2
    o = io.StringIO()
    with contextlib.redirect_stdout(o): ok = report(*daysums(d, y1), y1)
    t = Q.pack("FL2", o.getvalue(), ok, line, b, {}); part = f"{q}.{os.getpid()}.part"
    with open(part, "x", encoding="utf-8", newline="") as h: h.write(t); h.flush(); os.fsync(h.fileno())
    try: os.link(part, q)
    except FileExistsError: print("STOP มีไฟล์ผลอยู่แล้ว"); return 2
    finally: os.remove(part)
    print(t); return 0


def report(A, Y, T, N, yr, y1):
    U = join(T); t = tee(U); W = null(U, NNULL, np.random.default_rng(SEED)); p = (1 + (W <= t).sum()) / (NNULL + 1); r, se = T.sum(0) / N, np.sqrt((T ** 2).sum(0)) / N
    print(f"[FL-2] ปี {y1}–2010 · วัน {len(T)} · t {t:+.3f} (เกณฑ์ {np.quantile(W, .05):+.3f}) · p = {p:.5f} (ด้านเดียวทิศลบ · สลับทั้งวัน {NNULL:,} ครั้ง) · {'พบ' if p <= .05 else 'ไม่พบ'}")
    for i, n in enumerate(TWO): print(f"{n}: corr {r[i]:+.4f} · ช่วง 95% รายช่อง {r[i] - 1.96 * se[i]:+.4f} ถึง {r[i] + 1.96 * se[i]:+.4f} · t {T[:, i].sum() / np.sqrt((T[:, i] ** 2).sum()):+.2f} · เหตุการณ์ {int((A[:, V.WINS[V.CELLS[PICK[i]][2]][1], V.CELLS[PICK[i]][0]] != 0).sum())}")
    n = len(T); v = [tee(join(np.delete(T, np.s_[i:i + CUT], 0))) for i in sorted({*range(0, n - CUT + 1, SLIDE), n - CUT})] if n >= 2 * CUT else []; print(f"บรรยายเท่านั้น · ตัด {CUT} วันติดกันช่วงใดก็ได้ออก: t อ่อนสุด " + (f"{max(v):+.3f} แรงสุด {min(v):+.3f}{' · พบ แต่ผลอาจมาจากช่วงเดียว' if p <= .05 and max(v) > np.quantile(W, .05) else ''}" if v else "ไม่คำนวณ (วันน้อยเกินไป)"))
    print("บรรยายเท่านั้น · Σ U รายปี: " + " · ".join(f"{y} {U[yr == y].sum():+.3f}" for y in np.unique(yr))); return bool(p <= .05)


def selftest():
    import tempfile
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    def quiet(f, *a, **k):
        b = io.StringIO()
        with contextlib.redirect_stdout(b): r = f(*a, **k)
        return r, b.getvalue()
    ok("สองช่องและขนาดสัญญาณที่ตรึง", [(V.CELLS[i], r) for i, r in zip(PICK, RHO)] == [((2, 0, 1), .0163), ((3, 0, 0), .0137)] and V.KS == (5, 15) and V.MS[0] == 15)
    k = V.toy(234, 5, .5); G, S = k["G"], (np.cumsum(np.random.default_rng(8).normal(0, 3e-4, k["G"].shape), 1) + .2, k["S"])
    def write(w, y0, sign=1, start="01-03", hole=0.):
        t0 = int(np.datetime64(f"{y0}-{start}", "m").astype(np.int64)); m = (t0 + np.arange(len(G))[:, None] * 1440 + np.arange(60, 1380)).ravel(); q, h = (os.path.join(w, f"{x}{y0}{sign}{start}") for x in ("m", "h")); q, h = q + ".csv", h + ".npz"; k = (np.random.default_rng(4).random(len(m)) >= hole) | (m >= int(np.datetime64(f"{y0 + 1}-01-01", "m").astype(np.int64)))          # hole = USDJPY ขาดในปีแรก
        with open(q, "w", encoding="utf-8") as f: f.writelines(f"{v[:10].replace('-', '.')}\t{v[11:]}\t{p:.2f}\t{p:.2f}\t{p:.2f}\t{p:.2f}\t7\t0\t30\n" for v, p in zip(m.astype("M8[m]").astype(str), np.round(np.exp(G[:, 60:1380]), 2).ravel()))
        np.savez(h, EURUSD_t=m, EURUSD_p=S[0][:, 60:1380].ravel(), USDJPY_t=m[k], USDJPY_p=(sign * S[1][:, 60:1380].ravel())[k]); return q, h
    with tempfile.TemporaryDirectory() as w:
        q, h = write(w, 2012); a, b = F1.load(h, [q]), load(h, [q], 0, 99999); ok("โหลดเท่ากับ fl1_fx_lead.load ทุกค่า", all(np.array_equal(x, y, equal_nan=True) for x, y in [(a[n], b[n]) for n in ("G", "R", "sp", "yr")] + list(zip(a["S"], b["S"]))))
        A, Y, T, N, yr = daysums(b, 2012); T2, N2 = V.parts(V.score(*V.feats(a["G"], a["S"])[:2])[0], V.outcome(a["G"], a["R"])); ok("คะแนนและผลรายวันเท่ากับ FL-1", np.array_equal(T, T2[:, PICK]) and np.array_equal(N, N2[PICK]))
        for bad_day in ("2011-01-03", "2003-01-03"):
            q2, h2 = write(w, int(bad_day[:4]))
            try: load(h2, [q2]); e = False
            except SystemExit: e = True
            ok(f"แท่งทอง {bad_day} = หยุด", e)
        q8, h8 = write(w, 2008); q, h = write(w, 2009, -1); d = load(h, [q]); y = 2009; A, Y, T, N, yr = daysums(d, y); U = join(T); g = np.random.default_rng(1); W = null(U, 20000, g); ok(f"USDJPY นำทองทิศลบ → t {tee(U):+.1f} พบ · ทิศบวกไม่พบ", tee(U) < -4 and tee(join(daysums(load(h8, [q8]), 2008)[2])) > 4)
        ok(f"null: 5% ล่าง {np.quantile(W, .05):+.2f}", abs(np.quantile(W, .05) + 1.645) < .06); Z = np.r_[T, 0 * T[:7]]; ok("วันว่างไม่เปลี่ยน t", np.isclose(tee(join(Z)), tee(U))); X = signal(A, Y, RHO); ok("corr ที่ใส่ = ที่ขอ ทิศลบทั้งสองช่อง", np.allclose(X.sum(0) / N, [-r for r in RHO], rtol=.03))
        f = g.integers(0, 2, len(T)) * 2. - 1; M = f[:, None] * T; c = np.quantile(W, .05); ff = np.random.default_rng(5).integers(0, 2, (200, len(T), 1)) * 2. - 1; XX = X * [40, 2]; tt = np.array([tee(join(x * M + XX)) for x in ff]); cc = np.quantile(tt, [.1, .3, .5, .7, .9]) + 1e-9; ok("สัดส่วนที่พบ = คำนวณทีละครั้งแบบ test (สัญญาณหนักช่องเดียว · เกณฑ์ห้าระดับ)", np.allclose([found(M, XX, v, 200, np.random.default_rng(5)) for v in cc], [(tt <= v).mean() for v in cc])); ok("U = ผลบวกของช่องที่หารด้วยขนาดของตัวเอง", np.allclose(join(T * [1, 50]), U)); ok("สัดส่วนที่พบ: ไม่ใส่ราว 5% · ใส่มาก ≈ 1 · ใส่ผิดทิศ ≈ 0", abs(found(M, 0 * M, c, 4000, g) - .05) < .02 and found(M, 40 * X, c, 500, g) > .95 and found(M, -40 * X, c, 500, g) < .01)
        r, s = quiet(report, A, Y, T, N, yr, y); L = s.splitlines(); ok("รายงาน: ทิศลบ = พบ · ทิศบวก = ไม่พบ · สองช่องและรายปีครบ", r is True and "· พบ" in L[0] and len(L) == 5 and quiet(report, A, Y, -T, N, yr, y)[0] is False)
    ok("ปีแรกที่ใช้", [first(s, y) for s, y in (({2005: .9, 2006: .9, 2007: .7, 2008: .9, 2009: .9, 2010: .9}, 2005), ({y: .9 for y in range(2003, 2011)}, 2006), ({2009: .9, 2010: .5}, 2009), ({2008: .9, 2010: .9}, 2008))] == [2008, 2006, None, 2010])
    with tempfile.TemporaryDirectory() as w:                                    # HistData: EST คงที่ → server · ฤดูหนาว +7 ชม. ร้อน +8 ชม. (ยุโรป) · 15 มี.ค. 2008 สหรัฐปรับแล้วแต่ยุโรปยัง
        for s in PAIR: open(os.path.join(w, f"DAT_ASCII_{s}_M1_2008.csv"), "w").write("".join(f"{x};1.5;1.6;1.4;{c};0\n" for x, c in (("20080115 100000", 1.5), ("20080115 100100", 1.51), ("20080317 100000", 1.52), ("20080715 100000", 1.53))))
        o = os.path.join(w, "o.npz"); quiet(prep, o, [os.path.join(w, x) for x in os.listdir(w)]); z = np.load(o); ok("HistData → เวลา server และ log close", [str(x) for x in z["USDJPY_t"].astype("M8[m]")] == ["2008-01-15T17:00", "2008-01-15T17:01", "2008-03-17T17:00", "2008-07-15T18:00"] and np.allclose(np.exp(z["EURUSD_p"]), (1.5, 1.51, 1.52, 1.53)))
        p = os.path.join(w, "DAT_ASCII_EURUSD_M1_2021.csv"); open(p, "w").write("20210115 100000;1;1;1;1;0\n")
        try: quiet(prep, o, [p]); e = False
        except AssertionError: e = True
        ok("ปี 2021 = หยุดตั้งแต่อ่าน", e)
    g = np.random.default_rng(2); d0 = int(np.datetime64("2012-01-02", "D").astype(int)); n = 366; p = np.cumsum(g.normal(0, 1e-4, n * 1440)); t = d0 * 1440 + np.arange(n * 1440); fix = {d0 + i: float(np.exp(p[i * 1440 + 1079])) for i in range(n)}; su = seasons(t)[1]["ร้อน"]; ok("ราคาที่รู้ ณ นาที 1080 = close ของแท่ง 1079", np.nanmax(table(t, p, fix)[1][:, 1080]) < 1e-9 < np.nanmin(np.nanmax(table(t, p, fix)[1][:, [1079, 1081]], 0))); go = lambda t: quiet(K.judge, *table(t, p, fix), 1080, 2012, 2012)[0]; ok("นาฬิกา: ถูก = ผ่าน · ร้อนเลื่อน 1 ชม. = ไม่ผ่าน", go(t) == 0 and quiet(K.judge, *(lambda i: table(t[i] + 60 * su[i], p[i], fix))(~su | (np.r_[su[60:], np.zeros(60, bool)])), 1080, 2012, 2012)[0] == 1)
    with tempfile.TemporaryDirectory() as w:
        i = np.sort(g.choice(len(t), len(t) - 9000, False)); a, b, c = (os.path.join(w, x) for x in "abc"); yy = np.concatenate([t + (int(np.datetime64(f"{y}-01-02", "D").astype(int)) - d0) * 1440 for y in range(2012, 2021)]); u, j = np.unique(yy, return_index=True); pp = np.cumsum(g.normal(0, 1e-4, len(u))); sv = lambda f, t: np.savez(f, **{s + x: v for s in PAIR for x, v in (("_t", t), ("_p", pp))}); sv(a, u); sv(b, u + 60); pp = pp + g.normal(0, 1.5e-4, len(pp)); sv(c, u); ok("same: ตรงกัน = ผ่าน · เลื่อน 60 นาที หรือราคาไม่เหมือน = ไม่ผ่าน", [quiet(same, x + ".npz", a + ".npz")[0] for x in (a, b, c)] == [0, 1, 1])
    with tempfile.TemporaryDirectory() as w:                                    # clock และ direct ทั้งฟังก์ชัน จากไฟล์จริง
        def series(y0, y1, seed): d = np.arange(np.datetime64(f"{y0}-01-01"), np.datetime64(f"{y1 + 1}-01-01")).astype(int); m = (d[:, None] * 1440 + np.arange(400, 1260)).ravel(); return m, np.cumsum(np.random.default_rng(seed).normal(0, 1e-4, len(m)))
        old, new = series(2012, 2016, 1), series(2009, 2010, 2); save = lambda n, x, k=0: (np.savez(os.path.join(w, n), **{s + e: v for s in PAIR for e, v in (("_t", x[0] + k), ("_p", x[1]))}), os.path.join(w, n))[1]
        for s, (n, sg) in REF.items(): open(os.path.join(w, n), "w").write("DATE,X\n" + "".join(f"{date.fromordinal(719163 + int(a) // 1440):%d %b %Y},{np.exp(sg * b):.9f}\n" for x in (old, new) for a, b in zip(*x) if a % 1440 == 1079))
        a, b, b60 = save("a.npz", old), save("b.npz", new), save("b60.npz", new, 60); ok("clock รายงาน: ถูก = ตรง · ปีใหม่เลื่อน 60 นาที = ไม่ตรง · ไม่หยุดใบ", [(q[0], "ไม่ตรง" in q[1]) for q in (quiet(clock, a, x, w, y) for x, y in ((b, 2009), (b60, 2009), (b, 2008)))] == [(0, False), (0, True), (0, True)])
        W3 = weekly(2003); ok("สัปดาห์ละวันหมุนจันทร์ถึงศุกร์ 5 พ.ค. 2003 ถึงปลายปี 2010 และช่วงเปลี่ยนเวลา", len(W3) == 400 and [d for d, _u in W3[:6]] == [date(2003, 5, x) for x in (5, 13, 21, 29)] + [date(2003, 6, 6), date(2003, 6, 9)] and W3[-1][0] == date(2010, 12, 31) and weekly(2010) == [x for x in W3 if x[0].year == 2010] and [d for d, u in W3 if u and d.year in (2005, 2008)] == [date(2005, 4, 1), date(2008, 3, 13), date(2008, 3, 21), date(2008, 3, 24), date(2008, 10, 28)])
        ok("หน้าต่าง 12 เลื่อนทีละ 6 ชิดท้าย", spans(92)[:2] == [(0, 12), (6, 18)] and spans(92)[-2:] == [(78, 90), (80, 92)] and len(spans(92)) == 15 and spans(12) == [(0, 12)] and spans(5) == [(0, 5)] and spans(0) == [])
        gv = np.random.default_rng(4); xv, yv = gv.normal(0, 1e-4, 177), gv.normal(0, 1e-4, (3, 299)); xv[gv.random(177) < .2], yv[gv.random((3, 299)) < .3] = np.nan, np.nan; yv[:, 100:160] = 0; yv[:, 250:] = np.nan; slow = np.full(2 * LAG + 1, np.nan)
        for q in range(len(slow)):
            v = yv[:, q:q + 59].ravel(); m = np.isfinite(xv) & np.isfinite(v)
            if m.sum() >= 60 and v[m].std() > 0: slow[q] = np.corrcoef(xv[m], v[m])[0, 1]
        ok(f"corr ทุกการเลื่อนเท่ากับคิดทีละการเลื่อน (คิดได้ {np.isfinite(slow).sum()} จาก {len(slow)})", np.allclose(shifts(xv, yv), slow, atol=1e-9, equal_nan=True) and 0 < np.isnan(slow).sum() < len(slow))
        ok("08:30 นิวยอร์ก: ปกติ 15:30 server · 1 เม.ย. 2005 และสัปดาห์ที่ปรับเวลาไม่ตรงกัน", [nfp(d) for d in (date(2005, 1, 7), date(2005, 7, 1), date(2005, 4, 1), date(2010, 11, 5), date(2008, 3, 14))] == [930, 930, 990, 870, 870])
        gj = np.random.default_rng(3); i9 = np.arange(300) * 60 + 59; V9 = [np.cumsum(gj.normal(0, 60 ** -.5, 18000)) for _ in range(3)]; V9[0][7258:] += 40; o9 = lambda lag, sec: [(np.diff(v[i9 - sec][120 + lag:180 + lag]), np.diff(v[i9])) for v in V9]; X9, Y9 = np.concatenate([x for x, _y in o9(0, 3)]), np.stack([y for _x, y in o9(0, 3)]); ok("best: ราคากระโดดครั้งเดียวใกล้ขอบนาที ไม่ถูกนับว่าผิด · เหลื่อมจริงยังผิด · ไม่มีข้อมูล = ไม่มี", top(shifts(X9, Y9))[0] == -1 and top(shifts(X9, Y9))[1] - top(shifts(X9, Y9))[2] >= CLEAR and best(o9(0, 3))[0] == "ไม่ชัด" and best(o9(-1, 0))[0] == "ผิด" and best([])[0] == "ไม่มี" and best(o9(0, 3), True)[0] != "ผิด" and best(o9(-1, 0), True)[0] == "ผิด")
        import lzma
        P = dict(zip(new[0].tolist(), new[1].tolist()))
        def site(shift=0, gone=(), down=(), noise=(), pip=0., only=PAIR):
            rg = np.random.default_rng(9)
            def get(u):
                _e, _d, s, y, mo, da, h = u.split("/"); D0 = date(int(y), int(mo) + 1, int(da))
                if D0 in down: raise OSError
                if D0 in gone: return 404, b""
                sh = (shift(D0, int(h[:2])) if shift.__code__.co_argcount == 2 else shift(D0)) if callable(shift) else shift; sh *= s in only; t = int((datetime(D0.year, D0.month, D0.day, int(h[:2])) - datetime(1970, 1, 1)).total_seconds()) // 60; q = V.M.server(np.arange(t, t + 60)); k = np.zeros(60, DK.REC); k["ms"] = np.arange(60) * 60000 + 59000; v = np.array([P.get(int(x) + sh, 0.) for x in q]) + rg.normal(0, 1, 60) * (.01 if D0 in noise else pip); k["bid"] = np.rint(1e8 * np.exp(v)); k["ask"] = k["bid"]; return 200, lzma.compress(k.tobytes(), lzma.FORMAT_ALONE)
            return get
        W9 = [d for d, _u in weekly(2010)]; U9 = [d for d, u in weekly(2010) if u]; n9 = iter(range(99)); nine = lambda k: {*W9[20:20 + k]}
        def go(day=None, folder=None, keep=False, **k):          # ไม่ keep = ล้างบันทึกของรอบก่อน
            [os.remove(os.path.join(w, x)) for x in os.listdir(w) if x.endswith(".direct") and not keep]; return quiet(direct, b, os.path.join(w, folder or f"t{next(n9)}"), 2010, site(**k), day)
        C9 = {"ตรง": (go(), 0), "เหลื่อม 1": (go(shift=1), 1), "เหลื่อม −2": (go(shift=-2), 1), "เหลื่อม 60": (go(shift=60), 1), "ผิดวันเดียว": (go(shift=lambda d: int(d == W9[7])), 1), "ผิดเฉพาะช่วงเปลี่ยนเวลา": (go(shift=lambda d: 60 * (d == U9[0])), 1), "ผิดเฉพาะเช้าทุกสัปดาห์": (go(shift=lambda d, h: 2 * (h == 7)), 1), "ผิดเฉพาะเช้า 7 สัปดาห์": (go(shift=lambda d, h: 2 * (h == 7 and d in W9[18:25])), 4), "ราคาหยาบ corr ราว 0.6": (go(pip=1e-4), 0), "ไม่มีไฟล์ 8 สัปดาห์": (go(gone=nine(8)), 0), "ไม่มีไฟล์ 9 สัปดาห์": (go(gone=nine(9)), 4), "ไม่มีไฟล์สลับสัปดาห์ รวม 20": (go(gone={*W9[4:44:2]}), 0), "ไม่ชัด 15 สัปดาห์": (go(noise=nine(15)), 4), "เครือข่ายล้ม": (go(down={W9[4]}), 3), "ล้มสลับสำเร็จ 7 สัปดาห์ ถามจนครบ": (go(down={*W9[4:18:2]}), 3), "ผิดเฉพาะ EURUSD": (go(shift=1, only=("EURUSD",)), 1), "ผิดเฉพาะ USDJPY": (go(shift=1, only=("USDJPY",)), 1), "ล้มและมีวันผิด": (go(down={W9[4]}, shift=lambda d: int(d == W9[7])), 1)}
        ok(f"direct {len(C9)} กรณี" + "".join(f" · {n} ได้ {x[0]} ต้อง {e}" for n, (x, e) in C9.items() if x[0] != e), all(x[0] == e for x, e in C9.values()) and "ไม่ถาม 0" in C9["ล้มสลับสำเร็จ 7 สัปดาห์ ถามจนครบ"][0][1]); q0 = []; g0 = site(down=set(W9)); go(folder="clean"); quiet(direct, b, os.path.join(w, "down"), 2010, lambda u: (q0.append(u), g0(u))); ok(f"ต้นทางล่ม = หยุดถามหลังห้าวัน (ขอ {len(q0)} ครั้ง)", len(q0) == 2 * 5 * 4)
        bad_d = lambda d: int(d == W9[11]); again = [go(f"d{i}", "again", i > 0, gone=x, shift=y)[0] for i, (x, y) in enumerate((({*W9[9:19]}, bad_d), ({W9[9]}, bad_d), ((), 0)))]; ok(f"รันซ้ำเมื่อไฟล์มาทีหลัง: ขาด → เห็นวันที่ผิด → หยุดถาวร แม้เปลี่ยนโฟลเดอร์ {again}", again == [4, 1, 1] and go("d9", "other", True)[0] == 1 and go("d9", "other")[0] == 0)
        one = [go(f"d{i}", "one", i > 0, down={W9[4]})[0] for i in (0, 0, 1, 1, 2)]; dead = [go(f"d{i}", "dead", i > 0, down={*W9[40:]})[0] for i in range(10)]; tail = [go(f"d{i}", "tail", i > 0, down={*W9[45:51]})[0] for i in range(3)]; ok(f"ช่วงท้ายสั้นที่มีวันไม่ถูกถาม = ไม่ผ่านแม้ครบกำหนด {tail}", tail == [3, 3, 4]); ok(f"ไฟล์ล้มถาวรหนึ่งวัน = ผ่านในวัน UTC ที่สาม {one} · ต้นทางล่มถาวร = ไม่ผ่าน และหยุดใบในวันที่สิบ {dead}", one == [3, 3, 3, 3, 0] and dead == [3, 3] + [4] * 7 + [1]); ok("ปีนอกช่วง = หยุด", quiet(direct, b, os.path.join(w, "x"), 2011, site())[0] == 2)
        go(folder="old", shift=lambda d: int(d == W9[50])); [os.remove(os.path.join(w, "old", x)) for x in os.listdir(os.path.join(w, "old")) if f"{W9[50]:%Y%m%d}" not in x]; ok("ต้นทางล่มแต่มีไฟล์เก่าที่ชี้ว่าผิด = ผิด", go(folder="old", down=set(W9))[0] == 1)
        def bars(y, k):          # ทองจำลอง: กระโดดที่ 08:30 นิวยอร์กทุกศุกร์แรก เลื่อน k นาที
            f1 = os.path.join(w, f"j{y}{k}.csv"); D1 = [date(y, 1, 1) + timedelta(days=i) for i in range(365)]; rj = np.random.default_rng(y); L = []; v = 1000.
            for d in D1:
                if d.weekday() > 4: continue
                o = {2006: (date(2006, 4, 2), date(2006, 10, 29), date(2006, 3, 26), date(2006, 10, 29)), 2008: (date(2008, 3, 9), date(2008, 11, 2), date(2008, 3, 30), date(2008, 10, 26))}[y]; at = 930 - 60 * (o[0] <= d < o[1]) + 60 * (o[2] <= d < o[3]) + k
                for m in range(420, 1200):
                    v += rj.normal(0, .1) + (3. if m == at and d.weekday() == 4 and d.day <= 7 else 0); L.append(f"{d:%Y.%m.%d}\t{m // 60:02d}:{m % 60:02d}:00\t{v:.2f}\t{v:.2f}\t{v:.2f}\t{v:.2f}\t7\t0\t30\n")
            open(f1, "w").writelines(L); return f1
        keep = globals()["judge_jump"]; globals()["judge_jump"] = lambda g, n: keep(g, {y: k for y, k in n.items() if k})          # ไฟล์จำลองมีปีเดียว
        try: ok("jump: กฎเวลาสหรัฐเก่าและใหม่ ตรง = ผ่าน · เหลื่อม 1, −10, 2, −2, 60 = ผิด", [quiet(jump, y, [bars(y, k)])[0] for y, k in ((2006, 0), (2008, 0), (2008, 1), (2008, -10), (2008, 2), (2008, -2), (2006, 60))] == [0, 0, 1, 1, 1, 1, 1])
        finally: globals()["judge_jump"] = keep
        ok("jump: ขาดปีใด = หลักฐานไม่พอ", quiet(jump, 2008, [bars(2008, 0)])[0] == 4 and quiet(jump, 2010, [bars(2008, 0)])[0] == 4); two = np.ones(121); two[60], two[64] = 5, 4; ok("peak: ยอดที่ 08:30 = ok แม้อันดับสองใกล้ · ที่อื่นหรือราบ = ผิด", [peak(x)[0] for x in (two, np.roll(two, 1), np.ones(121))] == ["ok", "ผิด", "ผิด"])
    B, B2 = "1" * 64, "2" * 64; low = lambda n, b=B: f"{n}-STOP power 0.500 base {b} sha256 " + "0" * 64; res = lambda ok=True, b=B, later=None: dict(ok=ok, base=b, freeze="", later=later or {}); L = {1: (low("DC2"),), 2: (low("EV2N"),), 3: (low("MS2"),)}; st = lambda *r: [dict(lines=(), now=None, base=None, res=x) for x in r]
    ok("ลำดับ: ครบ · ใบถอนข้ามได้ · ใบแรกไม่ผ่าน/ถอนด้วยเหตุอื่น/base ต่าง/ไฟล์เสีย = ห้าม", [opened(st(*r), B) for r in ((res(),) * 4, (res(later=L), None, None, None), (res(later=L), res(), None, res()), (res(False),) + (res(),) * 3, (res(), None, res(), res()), (res(later={**L, 2: ("EV2N-STOP อื่น",)}), None, None, None), (res(later={**L, 1: (low("DC2", B2),)}), None, None, None), (res(), res(b=B2), res(), res()), (res(), "เสีย", res(), res()), (None,) * 4)] == [True] * 3 + [False] * 7)
    ok("ปีที่ต้องตรวจนาฬิกา = 500 แถวก่อนวันแรก", past(np.repeat([2004, 2005, 2006, 2007], 260), 2007) == 2005 and past(np.repeat([2006, 2007], 100), 2007) == 2006 and past(np.array([2010]), None) is None); bad += wholepath(write); print(f"[fl2] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def wholepath(write):
    """cover → power → test จากไฟล์จริง โดยแทนเฉพาะ DE-2 (โหลด npz และปีแรก) ที่มี selftest ของตัวเองแล้ว"""
    import tempfile
    global NNULL, NPOW, RHO; old, bad, keep = (NNULL, NPOW, RHO), [], (R.load, R.use)
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    def run(*a, **k):
        b = io.StringIO()
        with contextlib.redirect_stdout(b): r = a[0](*a[1:], **k)
        return r, b.getvalue()
    try:
        with tempfile.TemporaryDirectory() as w:
            q, h = write(w, 2010, -1); z = os.path.join(w, "z.npz"); src = D.sha(D.sha(open(q, "rb").read()).encode()); np.savez(z, src=src); R.load, R.use = lambda f: None, lambda A: (2010, None); NNULL, NPOW, RHO = 20000, 1000, (.5, .5); r, s = run(cover, h, [z], [q]); ok("cover นับและผ่าน", r == 0 and "ปีแรกที่ใช้ 2010" in s)
            ok("ไม่มีโฟลเดอร์ผล = หยุดก่อนคำนวณ", run(power, h, [z], [q], os.path.join(w, "none"))[0] == 2); r, s = run(power, h, [z], [q], w); line = s.strip().splitlines()[-1]; ok("power ผ่าน = พิมพ์ freeze", r == 0 and line == freeze_line(h, [z], [q]) and .02 < float(s.split("ไม่ใส่สัญญาณ ")[1][:6]) < .08); RHO = (1e-4, 1e-4); r, s = run(power, h, [z], [q], w); ok("power ไม่ผ่าน = ไม่พิมพ์ freeze", r == 1 and "FREEZE" not in s)
            z2 = os.path.join(w, "z2.npz"); np.savez(z2, src="x")
            try: run(cover, h, [z2], [q]); e = False
            except SystemExit: e = True
            ok("M1 คนละชุดกับ DE-2 = หยุด", e); c = os.path.join(w, "card.md"); open(c, "w").write("x\n"); P = lambda: run(test, h, [z], [q], c, w, w); ok("ไม่มี freeze = ไม่เปิด", P()[0] == 2); open(c, "w").write(line + "\n"); r, s = P(); ok("ใบก่อนหน้าไม่ครบ = ไม่เปิด", r == 2 and "ใบก่อนหน้า" in s and not os.path.exists(os.path.join(w, "FL2.txt")))
            fz = os.path.join(w, "FL2.freeze"); os.rename(fz, fz + "x"); r, s = P(); ok("ไม่มีบันทึกว่าตรึงก่อนผลแรก = ไม่เปิด", r == 2 and "ไม่มีบันทึก" in s)
            for n in Q.NAMES: open(os.path.join(w, n + ".txt"), "w", encoding="utf-8", newline="").write(Q.pack(n, "r", True, "f", R.base(src), {}))
            RHO = (.5, .5); r, s = run(power, h, [z], [q], w); r2 = os.path.exists(fz); os.rename(fz + "x", fz); r3, _s = run(power, h, [z], [q], w); ok("power หลังมีผลแล้ว: ไม่มีบันทึกเดิม = หยุดและไม่สร้างใหม่ · มีและตรง = ผ่าน", r == 2 and not r2 and "FREEZE" not in s and r3 == 0)
            r, s = P(); f = os.path.join(w, "FL2.txt"); t = open(f, encoding="utf-8", newline="").read(); ok("ครบลำดับ = เปิดครั้งเดียว ไฟล์อ่านกลับได้", r == 0 and Q.unpack("FL2", t)["ok"] is True and "· พบ" in t and P()[0] == 2 and open(f, encoding="utf-8", newline="").read() == t)
        with tempfile.TemporaryDirectory() as w:                                # สองปี ปีแรก USDJPY ขาด 30% → ปีที่ใช้ไม่เท่าปีของ DE-2 แต่ยังเป็นประวัติ
            q, h = write(w, 2009, -1, "09-01", .3); z = os.path.join(w, "z.npz"); np.savez(z, src=D.sha(D.sha(open(q, "rb").read()).encode())); R.use = lambda A: (2009, None); r, s = run(cover, h, [z], [q]); ok("ค่าเงินขาดคู่เดียว = ปีนั้นไม่ใช้", r == 0 and "ปีแรกของ DE-2 2009 · ปีแรกที่ใช้ 2010" in s and "(ประวัติ 500 แถว) 2009" in s)
            r, s = run(power, h, [z], [q], w); c = os.path.join(w, "card.md"); open(c, "w").write(s.strip().splitlines()[-1]); src = str(np.load(z)["src"]); [open(os.path.join(w, n + ".txt"), "w", encoding="utf-8", newline="").write(Q.pack(n, "r", True, "f", R.base(src), {})) for n in Q.NAMES]
            d = load(h, [q]); A = V.score(*V.feats(d["G"], d["S"])[:2])[0]; Y = V.outcome(d["G"], d["R"]); U = 0
            for i in PICK: k, m, x = V.CELLS[i]; a, y = A[:, V.WINS[x][1], k], Y[:, V.WINS[x][1], m]; v = np.nansum(np.where(a != 0, a * y, 0), 1)[d["yr"] == 2010]; U = U + v / np.sqrt((v ** 2).sum())
            r, s = run(test, h, [z], [q], c, w, w); ok(f"test ใช้ปีจาก cover และประวัติปีก่อนหน้า: t {tee(U):+.3f} ตรงกับการคำนวณแยก", r == 0 and f"ปี 2010–2010 · วัน {len(U)} · t {tee(U):+.3f} " in s)
    finally: (NNULL, NPOW, RHO), (R.load, R.use) = old, keep
    return bad


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "prep" and len(f) > 2: prep(f[0], f[1:]); return 0
    if m == "same" and len(f) == 2: return same(*f)
    if m == "clock" and len(f) == 4: return clock(*f[:3], int(f[3]))
    if m == "direct" and len(f) == 3: return direct(f[0], f[1], int(f[2]))
    if m == "jump" and len(f) > 1: return jump(int(f[0]), f[1:])
    if m in ("cover", "power", "test") and "--" in f: i = f.index("--"); return dict(cover=cover, power=power, test=test)[m](f[0], f[1:i], f[i + 1:])
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
