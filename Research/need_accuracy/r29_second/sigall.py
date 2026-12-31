"""make <r29 folder> <seed> <in.pkl> <main.pkl>: ข้อมูลจำลองครบทุกชุดที่กติกาตายตัวใช้ และสัญญาณของโปรแกรมหลัก
cover <main.pkl> <indep.pkl> [แถวที่ประกาศว่าไม่ครอบ ...]: หยุดถ้าโปรแกรมแยกขาดช่องใดโดยไม่ได้ประกาศ"""
import pickle, sys
import numpy as np

if sys.argv[1] == "make":
    folder, seed, a, b = sys.argv[2:6]; sys.path[:0] = [folder]
    import sig_bars as B, sig_clock as S, sig_more as M
    t, P, V, X = B.fake(int(seed), 15300, 1500); mult = np.maximum(1, np.random.default_rng([int(seed), 7]).normal(1.1, .2, len(t))); cal = S.fake_calendar()
    pickle.dump(dict(t=t, P=P, V=V, mult=mult, other=X, cal=cal), open(a, "wb")); out = {}
    for d in (S.signals(t, P, cal), B.signals(t, P, V, X), M.signals(t, P, V, X, mult)):
        for (row, var, e, sig, x), v in d.items(): out.setdefault((row, var, x), []).append(v)
    pickle.dump(out, open(b, "wb")); print("ช่องของโปรแกรมหลัก", len(out), {k: len(v[0]) for k, v in X.items()})
else:
    O, N = (pickle.load(open(x, "rb")) for x in sys.argv[2:4]); say = {int(x) for x in sys.argv[4:]}; lost = sorted({k[0] for k in O if k not in N}); print("ช่องหลัก", len(O), "เทียบ", len(set(O) & set(N)), "ขาด", len(set(O) - set(N)), "แถวที่ขาด", lost); sys.exit(1 if set(lost) - say else 0)
