# ตรวจข้อ 1 และ 2 ของ SE รอบ 1 · โลกจำลองและผลสลับเครื่องหมายเท่านั้น · usage: <Scripts> <ข้อมูล> world|power <seed> <N> <out>   · count = นับการพบจากไฟล์ npz: <Scripts> <ข้อมูล> count 0 0 <npz,npz>
import sys; sys.path.insert(0, sys.argv[1]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, bd1_big_day as X
M, S, T = X.M, X.S, X.T; mode, seed, N, out = sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
if mode == "world":
    o = []
    for w in range(N): R, s = M.fake(np.random.default_rng([seed, w]), 9500, True); o.append([M.observed(R, s), M.observed(M.own(R, 0, .5), s)])
    np.savez(out, o=np.array(o)); sys.exit()
if mode == "count":
    m = np.abs(np.concatenate([np.load(f)["o"] for f in out.split(",")])).max(2)
    for q in (.9, .95): c = np.quantile(m[:, 0], q); d = (m[:, 1] > c) * 1. - (m[:, 0] > c); print(f"{len(m)} โลก · เกณฑ์ {c:.3f} จากโลกที่ไม่มีอะไร ({1 - q:.2f}) · โลกที่ทองมีแนวโน้มพบ {(m[:, 1] > c).mean():.4f} · เพิ่ม {d.mean():.4f} (se {d.std() / len(d) ** .5:.4f})")
    sys.exit()
_y, R, st, _k = M.load(sys.argv[2]); E, m = M.center(R, st); vol = T.vols(E[0]); g = np.random.default_rng(seed)
for a in (0, 1): t = np.concatenate([X.stats(X.inject(M.flip(E, m, g, 50), vol, st, a, X.GATE[X.CELL[a][1]]), vol, st)[:, a] for _ in range(N // 50)]); print(X.NAME[a], "พบ", round(float((np.abs(t) > 2.776).mean()), 4), "จาก", len(t), flush=True)
