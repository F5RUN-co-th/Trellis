"""r29 แถว 285: ต้นนาทีเป็นสัญญาณได้ไหม · นิยาม r29_math.md หัวข้อ 3 · ไม่พิมพ์ทิศหรือกำไร
usage: tick_early.py year <ไฟล์ tick หนึ่งปี> <out.npz>     ทุกนาที: การขยับ 3 วินาทีแรก และการเติมไม้ที่วินาที 3 5 8
       tick_early.py join <out.csv> <npz ปี 2011 2012 …>   คัดเฉพาะนาทีที่มีสัญญาณ
       tick_early.py --selftest
csv: นาที, ทิศ, ขนาด, แล้วสามชุด (วินาที 3 5 8) ชุดละ: ราคาเข้า ÷ ราคาแรกของนาที, สูงสุด ÷ ราคาเข้า, ต่ำสุด ÷ ราคาเข้า (ทั้งหมด − 1 × 1e6 · ว่าง = ไม่มี tick เหลือ), spread เซนต์"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from tick_table import MIN, read
DAY, SEC, OLD, BACK, NEED, TOP = 1440, (3000, 5000, 8000), 10000, 60, 30, .99


def minutes(t, b, a, shift=0):
    """→ นาที, r (nan = ราคาเก่าเกิน 10 วินาที), เติม (3 × 4 × นาที) · shift = โค้ดผิดโดยตั้งใจ (ใช้ราคาหลังวินาทีที่ 3)"""
    p = (a.astype(float) + b) / 2; sp = a.astype(float) - b; m = np.unique(t // MIN); s = m * MIN; f, e = np.searchsorted(t, s), np.searchsorted(t, s + MIN)
    def last(x): i = np.searchsorted(t, x) - 1; ok = (i >= 0) & (x - t[np.maximum(i, 0)] <= OLD); return np.where(ok, p[np.maximum(i, 0)], np.nan)
    r = np.log(last(s + SEC[0] + shift) / last(s)); fill = np.full((3, 4, len(m)), np.nan)
    for k, x in enumerate(SEC):
        i = np.searchsorted(t, s + x); q = np.flatnonzero(i < e); j = i[q]; edge = np.stack([j, e[q]], 1).ravel(); pad = np.r_[p, 0.]; hi, lo = np.maximum.reduceat(pad, edge)[::2], np.minimum.reduceat(np.r_[p, np.inf], edge)[::2]; fill[k][:, q] = p[j] / p[f[q]], hi / p[j], lo / p[j], sp[j]
    return m, r, fill


def parts(t, b, a, size=4_000_000):
    """เหมือน minutes แต่ทำทีละช่วง (ปีหนึ่งมีหลายสิบล้าน tick) · ช่วงตัดที่ต้นนาที และเอา tick 10 วินาทีก่อนหน้ามาด้วย"""
    cut = np.unique(np.r_[t[0] // MIN * MIN, t[size::size] // MIN * MIN, t[-1] + 1]); out = []
    for x, y in zip(cut[:-1], cut[1:]): i, j = np.searchsorted(t, [x - OLD, y]); m, r, f = minutes(t[i:j], b[i:j], a[i:j]); k = m * MIN >= x; out.append((m[k], r[k], f[:, :, k]))
    return tuple(np.concatenate(z, -1) for z in zip(*out))


def signals(m, r):
    """→ แถวที่มีสัญญาณ, ทิศ, ขนาด, จำนวนที่คิดขนาดไม่ได้ · ใช้เฉพาะวันก่อนหน้าที่มีราคา"""
    d, k = np.unique(m // DAY, return_inverse=True); c = m % DAY; A = np.full((len(d), DAY), np.nan); A[k, c] = np.abs(r); S = np.full_like(A, np.nan); hit = np.zeros(A.shape, bool)
    ok = np.isfinite(A); n = np.r_[np.zeros((1, DAY)), np.cumsum(ok, 0)]; s = np.r_[np.zeros((1, DAY)), np.cumsum(np.nan_to_num(A), 0)]; i = np.arange(len(d)); j = np.maximum(i - BACK, 0); cnt, mean = n[i] - n[j], s[i] - s[j]; good = (cnt >= NEED) & (mean > 1e-12); S[good] = (A * cnt)[good] / mean[good]
    for x in range(len(d)):
        w = S[max(x - BACK, 0):x]; live = np.isfinite(w).any(1).sum() >= BACK
        if live: hit[x] = S[x] > np.nanquantile(w, TOP)
    g = hit[k, c] & (r != 0); return np.flatnonzero(g), np.sign(r[g]).astype(int), S[k, c][g], int(np.isnan(S[k, c]).sum())


def slow(t, b, a, m0, sec):
    """คำตอบอ้างอิงของหนึ่งนาที ไล่ทีละ tick"""
    p = [(x + y) / 2 for x, y in zip(b.tolist(), a.tolist())]; s = m0 * MIN; before = [None, None]
    for x, y in zip(t.tolist(), p):
        for k, z in enumerate((s, s + SEC[0])):
            if x < z: before[k] = (x, y)
    r = float("nan") if any(q is None or z - q[0] > OLD for q, z in zip(before, (s, s + SEC[0]))) else float(np.log(before[1][1] / before[0][1])); inside = [(x, y) for x, y in zip(t.tolist(), p) if s <= x < s + MIN]; rest = [y for x, y in inside if x >= s + sec]
    return r, (rest[0] / inside[0][1], max(rest) / rest[0], min(rest) / rest[0]) if rest else None


def selftest():
    g = np.random.default_rng(7); n = 60000; t = np.cumsum(np.where(g.random(n) < .01, g.integers(1, 40000, n), g.integers(1, 1500, n))).astype(np.int64) + 9 * MIN; p = 1500 + np.cumsum(g.normal(0, .02, n)); sp = g.uniform(.2, .5, n); b, a = p - sp / 2, p + sp / 2; m, r, F = minutes(t, b, a); seen = 0
    for i in g.integers(0, len(m), 300):
        w = slice(*np.searchsorted(t, [(m[i] - 1) * MIN, (m[i] + 1) * MIN]))
        for k, x in enumerate(SEC): q, f = slow(t[w], b[w], a[w], m[i], x); assert np.isclose(q, r[i], atol=1e-12, equal_nan=True), (i, q, r[i]); assert np.isnan(F[k, 0, i]) if f is None else np.allclose(f, F[k, :3, i], atol=1e-12), (i, x, f, F[k, :, i]); seen += f is not None
    q = int(m[300]) * MIN + SEC[0]; k = t < q; m2, r2, _ = minutes(t[k], b[k], a[k]); assert np.allclose(r2[:-1], r[:len(r2) - 1], equal_nan=True) and m2[-1] == m[300] and np.isclose(r2[-1], r[300], equal_nan=True), "สัญญาณเห็นหลังวินาทีที่ 3"
    assert all(np.array_equal(x, y, equal_nan=True) for x, y in zip((m, r, F), parts(t, b, a, 7001))), "แบ่งช่วงแล้วไม่ตรง"
    y = minutes(t, b, a, 1000)[1]; caught = np.mean(~np.isclose(y, r, equal_nan=True)); assert caught > .5, "จับโค้ดผิดไม่ได้"
    M = np.concatenate([np.arange(d * DAY + 60, d * DAY + 1380) for d in range(140)]); R = g.standard_t(4, len(M)) * 1e-5 * (1 + (M % DAY) / 700); i, s, z, none = signals(M, R); day = M[i] // DAY; assert day.min() == 90 and abs(len(i) / (50 * 1320) - .01) < .002, (day.min(), len(i) / (50 * 1320))      # 30 วันแรกยังไม่มีขนาด อีก 60 วันตั้งเส้น
    Z = R.copy(); Z[M // DAY >= 120] *= 7; j = signals(M, Z)[0]; assert np.array_equal(i[day < 120], j[M[j] // DAY < 120]), "สัญญาณเห็นวันถัดไป"; j, v, _, _ = signals(M, -R); assert np.array_equal(i, j) and np.array_equal(s, -v)
    print("SELFTEST PASS · นาทีที่เทียบทีละ tick 300 จุดเติม", seen, "· โค้ดผิดโดยตั้งใจต่างจากของจริง", f"{caught:.0%} ของนาที")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest()
    elif sys.argv[1] == "year": m, r, f = parts(*read(sys.argv[2])); np.savez_compressed(sys.argv[3], m=m, r=r, f=f.astype(np.float64)); print(os.path.basename(sys.argv[2]), "นาที", len(m), "คิดการขยับไม่ได้", int(np.isnan(r).sum()))
    elif sys.argv[1] == "join":
        Z = [np.load(x) for x in sys.argv[3:]]; m, r, f = np.concatenate([z["m"] for z in Z]), np.concatenate([z["r"] for z in Z]), np.concatenate([z["f"] for z in Z], 2); assert (np.diff(m) > 0).all() and m[-1] < int(np.datetime64("2021-01-01", "D").astype(int)) * DAY; i, s, z, none = signals(m, r); f = f[:, :, i]; cell = lambda x, u, w: "" if x != x else f"{(x - u) * w:.1f}"
        with open(sys.argv[2], "w", encoding="ascii", newline="\n") as h:
            for k in range(len(i)): h.write(",".join([str(m[i[k]]), str(s[k]), f"{z[k]:.2f}"] + [cell(f[a, c, k], 1, 1e6) if c < 3 else cell(f[a, c, k], 0, 100) for a in range(3) for c in range(4)]) + "\n")
        y = (m[i] // DAY).astype("M8[D]").astype("M8[Y]").astype(int) + 1970; print("สัญญาณ", len(i), "ต่อปี", dict(zip(*(x.tolist() for x in np.unique(y, return_counts=True)))), "นาทีที่คิดขนาดไม่ได้", none, "จาก", len(m), "ไม่มี tick ให้เติม", np.isnan(f[:, 0]).sum(1).tolist())
