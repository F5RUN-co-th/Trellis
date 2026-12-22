"""หลังผล EV-1 (post-hoc): การย้อนหลังยืนยัน DC (D/2ชม) หายไปไหมเมื่อเข้าช้า 0/1/3/10 แท่ง · ไม้ชุดเดียวกันทุกกรณี · spread เฉลี่ยของแท่งทุกกรณี
สองวิธี: (ก) walk() ของ EV-1 (stop/trail/2 ชม. หลังเข้า) (ข) ราคากลางล้วน คำนวณแยก ไม่มี stop ไม่มีต้นทุน จากแท่งเข้าถึงแท่งแรกที่ครบ 120 นาทีหลังสัญญาณ
รันจากราก repo ที่มีข้อมูล M1: ev1_d2_delay.py <ev1.npz>"""
import sys; sys.path.insert(0, "Scripts")
import numpy as np, ev1_events as V, de1_hourly_direction as D
from brain_v1_run import load_ctx
A = dict(np.load(sys.argv[1], allow_pickle=True)); ctx = load_ctx(); tab = V.table(ctx); m = A["kind"] == V.KIND.index("D"); j, w, q, R = A["j"][m], np.sign(A["w"][m]), A["q"][m], A["R"][m]; n = len(A["date"]); fin, late = (np.array([x[k] for x in tab])[j] for k in ("fin", "late")); LAG = (0, 1, 3, 10); g = np.random.default_rng(1)
tm = ctx["tmin"]; mid = lambda i, k: ctx[k][i] + ctx["sp"][i] * V.PT / 2; good = (q + 1 + max(LAG) < fin) & (tm[np.minimum(q + 1 + max(LAG), len(tm) - 1)] - tm[q] <= 20); print(f"ไม้ D {len(j)} · ใช้ได้ทุกกรณี {good.sum()}"); j, w, q, R, fin, late = (v[good] for v in (j, w, q, R, fin, late)); e = np.minimum(np.searchsorted(tm, tm[q + 1] + V.HOLD), fin)
def show(s, y): T = np.bincount(j, w * y, n); t = T.sum() / np.sqrt((T ** 2).sum()); M = np.abs(D.null(T[:, None], g, 20000)); print(f"{s:38s} ไปต่อเฉลี่ย {(w * y).mean() / 2:+.4f} R · t {t:+.2f} · p สองด้าน {(M >= abs(t)).mean():.4f}")
for k in LAG: P = V.walk(ctx, q + 1 + k, fin, late, R)[1] / R[:, None]; show(f"(ก) กติกา EV-1 · เข้าช้า {k} แท่ง", P[:, 0] - P[:, 1])
for k in LAG: show(f"(ข) ราคากลาง ไม่มี stop · เข้าช้า {k} แท่ง", 2 * (mid(e, "o") - mid(q + 1 + k, "o")) / R)
for a, b in ((0, 1), (1, 3), (3, 10), (10, 30), (30, 60)): x, z = np.minimum(q + 1 + a, e), np.minimum(q + 1 + b, e); show(f"(ข) เฉพาะช่วงแท่งที่ {a}–{b}", 2 * (mid(z, "o") - mid(x, "o")) / R)
