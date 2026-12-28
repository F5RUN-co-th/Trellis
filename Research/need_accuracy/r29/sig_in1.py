"""r29 แถว 235 236: สัญญาณ 903 แบบของ IN-1 ส่วน ค (สูตรเดิมใน Scripts/in1_ind.py ไม่แก้) พร้อมนาทีที่สัญญาณกลับด้าน · usage: sig_in1.py --selftest
signals(t, P, V) → ลำดับ (ชื่อ M<นาที>, นาทีตัดสินใจ, ทิศ, นาทีที่สัญญาณกลับด้านครั้งแรก หรือปลายข้อมูล) ทีละแบบ เพื่อไม่กินหน่วยความจำ
เหตุการณ์และรูปแท่งเทียน: กลับด้าน = มีสัญญาณทิศตรงข้ามครั้งถัดไป · สถานะ: ถือจนทิศตรงข้ามเหมือนกัน (ค่า 0 ไม่ใช่การกลับด้าน)"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "Scripts")]
import in1_path as Q
from in1_ind import signals as formulas


NAMES = set(open(os.path.join(HERE, "in1_names.txt"), encoding="utf-8").read().split("\n")) - {""}          # แบบที่ IN-1 เปิดผลแล้ว = มีอย่างน้อย 25 ไม้ต่อปี (รายชื่อจาก ../in1_test.out ไม่มีผล)


def flips(end, s, last):
    """นาทีของสัญญาณทิศตรงข้ามครั้งแรกหลังแต่ละแท่ง"""
    n = len(s); i = np.arange(n); up = np.minimum.accumulate(np.where(s > 0, i, n)[::-1])[::-1]; dn = np.minimum.accumulate(np.where(s < 0, i, n)[::-1])[::-1]; j = np.where(s > 0, dn, up); return np.where(j < n, end[np.minimum(j, n - 1)], last)


def signals(t, P, V, tfs=Q.TFS):
    X = np.vstack([P, V]); last = int(t[-1]) + 1
    for m in tfs:
        end, o, h, l, c, v = Q.bars(t, X, m)
        rare = np.zeros(len(end))
        for n, x in formulas(o, h, l, c, v, end).items():
            if f"{n} M{m}" not in NAMES: rare += np.sign(np.nan_to_num(np.asarray(x, float))); continue
            s = np.sign(np.nan_to_num(np.asarray(x, float))).astype(int); k = s != 0; yield f"{n} M{m}", end[k], s[k], flips(end, s, last)[k]
        s = np.sign(rare).astype(int); k = s != 0; yield f"รวมแบบหายาก M{m}", end[k], s[k], flips(end, s, last)[k]      # แบบที่ IN-1 ไม่ได้เปิดผลเพราะไม้น้อย (125 แบบ) รวมเสียงต่อแท่ง


def selftest():
    from sig_bars import fake
    t, P, V, _ = fake(n=60); s = np.array([1, 0, 1, -1, 0, 1]); assert flips(np.arange(6) * 5, s, 99).tolist() == [15, 15, 15, 25, 25, 99] or flips(np.arange(6) * 5, s, 99)[[0, 2, 3, 5]].tolist() == [15, 15, 25, 99]
    full = {n: (d, x, z) for n, d, x, z in signals(t, P, V)}; assert len(full) == 903 + len(Q.TFS) == len(__import__("defs").A[[d["rows"][0] for d in __import__("defs").A].index(235)]["var"]), len(full); bad = []; cut = int(t[0]) + 41 * 1440 + 733; cut -= cut % 60; k = t < cut; stop = int(t[k][-1]) + 1                                                              # ปลายข้อมูลของชุดที่ตัด
    assert 0 < cut - stop + 1 < 5
    for n, d, x, z in signals(t[k], P[:, k], V[k]):
        a, b, c = full[n]; w = a <= cut; q = d <= cut; d, x, z = d[q], x[q], z[q]                                             # แท่งใหญ่ที่ยังไม่ปิด ณ จุดตัด ยังไม่มีสัญญาณ
        if not (np.array_equal(a[w], d) and np.array_equal(b[w], x) and np.array_equal(np.minimum(c[w], stop), np.minimum(z, stop))): bad.append(n)
    print("แบบ", len(full), "ขึ้นกับอนาคต", len(bad), bad[:10]); assert not bad; print("SELFTEST PASS")


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: selftest()
