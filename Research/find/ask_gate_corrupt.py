# -*- coding: utf-8 -*-
"""ask_gate_corrupt — ใส่ ask เสียหลายแบบลงในราคาสังเคราะห์ แล้วดูว่าด่าน ask ของ de2_data (asks + ASKGAP) จับได้ไหม และ SHORT ของ DE-1 เปลี่ยนกี่ไม้ · สังเคราะห์ทั้งหมด (ขยายจาก se3_gate.py ของ Engineer)
เงื่อนไขผ่าน: ทุกแบบที่หลุดต้องเปลี่ยนผลเฉลี่ยของ SHORT น้อยกว่า 0.0178 R · ทุกแบบที่ ask เกินปกติ ≥ 0.6 เท่าของกรอบวัน แม้แท่งเดียว = จับได้ · ask กว้าง ≥ 0.2 เท่าของกรอบทั้งวันแม้วันเดียว = จับได้ · ไม่ใส่อะไร = ไม่เตือน · แบบที่หลุดพิมพ์เป็นข้อจำกัด
usage: ask_gate_corrupt.py <โฟลเดอร์ Scripts>"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, de2_run as R2, de2_data as DD, ask_exit as AX, opportunity_validation as OV
c = AX.approx(R2.D.toy_ctx(np.random.default_rng(4), 110)); days = OV.build_days(c); t = np.asarray(c["tmin"]); h, l, ah, ao = (np.asarray(c[k], float) for k in ("h", "l", "ah", "ao")); u, f, day = np.unique(t // 1440, return_index=True, return_inverse=True); mod = t % 1440
r = np.maximum.reduceat(h, f) - np.minimum.reduceat(l, f); M = np.array([np.median(r[max(0, i - 14):i]) if i else r[0] for i in range(len(f))])[day]; span = lambda a, b, d: (day >= 30) & (day < 30 + d) & (mod >= a) & (mod < b)
FORM = {"ทั้งวัน 1 วัน": (0, 1440, 1), "ทั้งวัน 10 วัน": (0, 1440, 10), "06:00 ถึงสิ้นวัน 10 วัน": (360, 1440, 10), "3 ชั่วโมง 10 วัน": (600, 780, 10), "3 ชั่วโมง 1 วัน": (600, 780, 1), "30 นาที 10 วัน": (780, 810, 10), "3 แท่ง 80 วัน": (780, 783, 80), "1 แท่ง 80 วัน": (780, 781, 80), "1 แท่ง 1 วัน": (780, 781, 1), "ทั้งวันทุกวัน": (0, 1440, 80)}; RR = np.array([x["R"] for x in days])[:, None]; worst = (0., "")


def flag(q): n = {k: int(v.sum()) for k, v in DD.asks(t, h, l, q["ah"]).items()}; return n, any(n[k] > DD.ASKGAP[k] for k in n)


def short(q): return R2.outcomes(q, days)[0][2][..., 1]


B = short(c); n, w = flag(c); bad = ["ไม่ใส่อะไร"] if w else []; print("ไม่ใส่อะไร:", n, "เตือน" if w else "ไม่เตือน")
for nm, (a, b, d) in FORM.items():
    for x in (.05, .08, .2, .24, .3, .4, .49, .6, 1.):
        q = dict(c, ao=ao + x * M * span(a, b, d), ah=ah + x * M * span(a, b, d)); n, w = flag(q); y = (short(q) - B) / RR; k = np.isfinite(y); must = x >= .6 or (x >= .2 and (b - a) == 1440); e = abs(y[k].mean()); worst = max(worst, (e, f"{nm} {x}")) if not w else worst; bad += [f"{nm} {x}"] * bool(not w and (must or e >= .0178))
        print(f"{nm} · {x} เท่าของกรอบวัน: {'จับได้' if w else 'หลุด'}{' ✗ ต้องจับได้' if not w and (must or e >= .0178) else ''} {list(n.values())} · SHORT เปลี่ยน {(np.abs(y[k]) > 1e-9).sum()} จาก {k.sum()} ไม้ · เฉลี่ยทุกไม้ {y[k].mean():+.4f} R")
print(f"แบบที่หลุดและกระทบมากสุด: {worst[1]} {worst[0]:.4f} R"); print(f"[ask_gate_corrupt] {'PASS' if not bad else 'FAIL ' + str(bad)}"); sys.exit(1 if bad else 0)
