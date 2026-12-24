"""FL-2 (synthetic เท่านั้น): ด่าน direct ทั้งฟังก์ชันตัดสินจับค่าเงินที่เหลื่อมชั่วคราวได้แค่ไหน และหยุดนาฬิกาที่ถูกบ่อยแค่ไหน · usage: python fl2_direct_oc.py <โฟลเดอร์ Scripts> <จำนวนโลก> <seed>
โลกหนึ่ง = 100 สัปดาห์ สัปดาห์ละหนึ่งวันสามชั่วโมง · ราคาปัดเศษ 1 หน่วย ฝั่งละ jit · vol ต่อนาทีเป็นหน่วยเดียวกัน · normal หรือหางหนา t3 · สองแหล่งรับราคาห่างกัน 2 วินาที และกระโดด 20 sd หนึ่งครั้งใน 0.65% ของวัน"""
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, fl2_confirm as C
W, g, N = int(sys.argv[2]), np.random.default_rng(int(sys.argv[3])), 100
def hour(vol, jit, tail, lag, jump):
    e = (g.normal(0, 1, 420) if tail == "normal" else g.standard_t(3, 420) / 3 ** .5) * vol; i = 60 + 120 + int(g.integers(0, 60)); e[i] += jump * vol * g.choice((-1, 1)); late = g.random(420) < 2 / 60          # ส่วนที่เกิดใน 2 วินาทีสุดท้ายของนาทีไปโผล่นาทีถัดไป
    x = e.copy(); m = np.flatnonzero(late); x[m] -= e[m]; x[np.minimum(m + 1, 419)] += e[m]; q = lambda v: np.rint(np.cumsum(v) + g.normal(0, jit, 420)); a = q(x)[60 + 120 + lag:60 + 180 + lag]; return np.diff(a), np.diff(q(e)[60:360])
def world(vol, jit, tail, lag=0, start=0, length=0, hours=(0, 1, 2)):
    O = [[hour(vol, jit, tail, lag if start <= w < start + length and h in hours else 0, 20 if g.random() < .0065 / 3 else 0) for h in range(3)] for w in range(N)]; S = [C.best(o)[0] for o in O]; H = [C.best([o[h] for o in O[a:b]])[0] for h in range(3) for a, b in C.spans(N)]; return C.judge_days(S, H), S.count("ok") / N, S.count("ผิด")
for price in ((1.5, .6, "normal"), (1.5, .6, "t3"), (.8, .6, "normal"), (.8, .6, "t3"), (1., 1., "t3")):
    r = [world(*price) for _ in range(W)]; e = [x[0] for x in r]; print(f"ราคา {price} นาฬิกาถูก: ผ่าน {e.count(0) / W:.2f} ผิด {e.count(1) / W:.2f} ไม่พอ {e.count(4) / W:.2f} · วันที่ ok {np.mean([x[1] for x in r]):.2f} · วันที่ชี้ผิดรวม {sum(x[2] for x in r)}", flush=True)
    for lag in (-2, -10):
        for name, hs in (("ทั้งวัน", (0, 1, 2)), ("เฉพาะเช้า", (0,))):
            o = []
            for k in (1, 3, 5, 7, 12): e = [world(*price, lag, int(g.integers(0, N - k + 1)), k, hs)[0] for _ in range(W)]; o.append(f"{k} สัปดาห์ {e.count(0) / W:.2f}")
            print(f"  เหลื่อม {lag} นาที {name} · สัดส่วนที่ยังผ่าน: " + " · ".join(o), flush=True)
