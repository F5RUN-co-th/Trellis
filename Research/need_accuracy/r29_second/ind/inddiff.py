"""แผน r29_false_find_plan.md 8.17 · ทิศของอินดิเคเตอร์จากโปรแกรมหลัก (Scripts/in1_ind.py) เทียบกับโปรแกรมที่เขียนแยก บนราคาจำลอง
usage: inddiff.py <โฟลเดอร์ r29> <ind_t.py หรือ ind_o.py> [seed]  · ตรง = ทิศเท่ากัน / แท่งที่ฝั่งใดฝั่งหนึ่งมีทิศ หลัง 1,000 แท่งแรก · ผ่าน ≥ 99.9%"""
import importlib.util, os, sys, time
import numpy as np
r29, other = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); seed = int(sys.argv[3]) if len(sys.argv) > 3 else 17
sys.path[:0] = [r29, os.path.join(r29, "..", "..", "..", "Scripts")]
import sig_bars, in1_path as Q
from in1_ind import signals as main
sp = importlib.util.spec_from_file_location("second", other); second = importlib.util.module_from_spec(sp); sp.loader.exec_module(second)
names = [x.strip() for x in open(os.path.join(os.path.dirname(other), "names.txt"), encoding="utf-8") if x.strip()]
t, P, V = sig_bars.fake(seed)[:3]; t0 = time.time(); sg = lambda x: np.sign(np.nan_to_num(np.asarray(x, float))).astype(int); worst = {}; low = []
for m in Q.TFS:
    end, o, h, l, c, v = Q.bars(t, np.vstack([P, V]), m); a = main(o, h, l, c, v, end); b = second.signals(o, h, l, c, v, end); print("M%d แท่ง %d" % (m, len(end)), flush=True)
    assert not set(names) - set(a) and set(names) == set(b), (set(names) - set(a), set(names) ^ set(b))
    for n in names:
        x, y = sg(a[n])[1000:], sg(b[n])[1000:]; k = (x != 0) | (y != 0); r = (x == y)[k].mean() if k.any() else np.nan
        worst.setdefault(n, []).append((r, int(k.sum()), int(((x == y) & k).sum()), int(((x == -y) & k).sum()), int(((x != 0) & (y == 0)).sum()), int(((x == 0) & (y != 0)).sum())))
for n in names:
    q = worst[n]; ok = all(np.isnan(i[0]) or i[0] >= .999 for i in q); low += [] if ok else [n]
    if not ok: print("ต่าง", n, "|", " · ".join("M%d %.4f (มีทิศ %d กลับทิศ %d หลักเท่านั้น %d แยกเท่านั้น %d)" % (m, i[0], i[1], i[3], i[4], i[5]) for m, i in zip(Q.TFS, q)))
print("แบบทั้งหมด", len(names), "ผ่าน", len(names) - len(low), "ต่าง", len(low), "· ไม่มีสัญญาณบางกรอบเวลา", [n for n in names if any(i[1] == 0 for i in worst[n])], "· %.0f วินาที" % (time.time() - t0))
