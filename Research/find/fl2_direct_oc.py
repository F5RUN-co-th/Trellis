"""FL-2 (synthetic เท่านั้น): ด่าน direct ทั้งฟังก์ชันตัดสินจับค่าเงินที่เหลื่อมชั่วคราวได้แค่ไหน และหยุดนาฬิกาที่ถูกบ่อยแค่ไหน · usage: python fl2_direct_oc.py <โฟลเดอร์ Scripts> <จำนวนโลก> <seed> <ราคาที่ 0–4> [โฟลเดอร์ Scripts รุ่นก่อน (best ไม่มี group) = เทียบบนโลกเดียวกัน]
โลกหนึ่ง = 100 สัปดาห์ สัปดาห์ละหนึ่งวันสามชั่วโมง · ความแรงต่างกันรายสัปดาห์ (sd ของ log 0.4 · ทองปี 2012–2020 ได้ 0.33–0.36) · ราคาปัดเศษ 1 หน่วย ฝั่งละ jit · vol ต่อนาทีเป็นหน่วยเดียวกัน · normal หรือหางหนา t3 · สองแหล่งรับราคาห่างกัน 2 วินาที และกระโดด 20 sd หนึ่งครั้งใน 0.65% ของวัน"""
import sys, importlib.util; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, fl2_confirm as C
W, g, N = int(sys.argv[2]), np.random.default_rng(int(sys.argv[3])), 100; price = ((1.5, .6, "normal"), (1.5, .6, "t3"), (.8, .6, "normal"), (.8, .6, "t3"), (1., 1., "t3"))[int(sys.argv[4])]; old = None
if len(sys.argv) > 5: q = importlib.util.spec_from_file_location("old", sys.argv[5] + "/fl2_confirm.py"); old = importlib.util.module_from_spec(q); q.loader.exec_module(old)
def hour(vol, jit, tail, lag, jump):
    e = (g.normal(0, 1, 420) if tail == "normal" else g.standard_t(3, 420) / 3 ** .5) * vol; i = 60 + 120 + int(g.integers(0, 60)); e[i] += jump * vol * g.choice((-1, 1)); late = g.random(420) < 2 / 60          # ส่วนที่เกิดใน 2 วินาทีสุดท้ายของนาทีไปโผล่นาทีถัดไป
    x = e.copy(); m = np.flatnonzero(late); x[m] -= e[m]; x[np.minimum(m + 1, 419)] += e[m]; q = lambda v: np.rint(np.cumsum(v) + g.normal(0, jit, 420)); a = q(x)[60 + 120 + lag:60 + 180 + lag]; return np.diff(a), np.diff(q(e)[60:360])
weak = 0
def world(lag=0, k=0, hours=(0, 1, 2)):
    global weak
    s = int(g.integers(0, N - k + 1)); O = []
    for w in range(N): z = price[0] * np.exp(g.normal(0, .4)); O.append([hour(z, *price[1:], lag if s <= w < s + k and h in hours else 0, 20 if g.random() < .0065 / 3 else 0) for h in range(3)])
    P = [[o[h] for o in O[a:b]] for h in range(3) for a, b in C.spans(N)]; S = [C.best(o)[0] for o in O]; H = [C.best(p, True) for p in P]
    weak += sum(x != "ไม่ชัด" and float(t.split("corr ")[1].split()[0]) * (59 * len(p)) ** .5 < 5 for (x, t), p in zip(H, P)); return C.judge_days(S, [x for x, _t in H]), old.judge_days(S, [old.best(p)[0] for p in P]) if old else None
def show(name, r):
    for i, n in enumerate(("เกณฑ์นี้", "รุ่นก่อน")[:1 + bool(old)]): e = [x[i] for x in r]; print(f"{name} · {n}: ผ่าน {e.count(0) / W:.3f} ผิด {e.count(1) / W:.3f} ไม่พอ {e.count(4) / W:.3f}", flush=True)
print(f"ราคา {price} · {W} โลก · seed {sys.argv[3]}"); show("นาฬิกาถูก", [world() for _ in range(W)])
for lag in (-10, -2):
    for name, hs, K in (("เฉพาะเช้า", (0,), (3, 5, 7, 9)), ("ทั้งวัน", (0, 1, 2), (1, 3, 5, 7))):
        for k in K: show(f"  เหลื่อม {lag} นาที {name} {k} สัปดาห์", [world(lag, k, hs) for _ in range(W)])
print(f"หน้าต่างที่ชี้ชัดทั้งที่ corr·√n < 5: {weak}")
