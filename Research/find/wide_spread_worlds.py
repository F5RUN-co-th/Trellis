# -*- coding: utf-8 -*-
"""wide_spread_worlds — โลกราคาไม่มีสัญญาณของ DE-1 (de1_price_world.world + ask_exit.world) ที่ spread กว้างแบบปี 2005: อัตราพบผิดของสถิติ DE-2 (คะแนน posrange 12–16) และ MS-2
รายงานอย่างเดียว ไม่เปลี่ยนเกณฑ์ · usage: wide_spread_worlds.py <Scripts> <spread เป็น point> <seed> <จำนวนโลก> <out.npz> · หรือ sum <npz …>"""
import sys, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
if sys.argv[1] == "sum":
    Z = [np.load(f) for f in sys.argv[2:]]; assert len({(float(z["spr"]), int(z["seed"])) for z in Z}) == len(Z), "seed ซ้ำ"
    for s in sorted({float(z["spr"]) for z in Z}):
        Q = [z for z in Z if float(z["spr"]) == s]; a, b, pb, r = (np.concatenate([z[k] for z in Q]) for k in ("de2", "ms2", "pms2", "ratio")); n = len(a)
        for nm, t, hit in (("DE-2 ทิศบวก", a, a > 1.645), ("MS-2 ทิศลบ", b, pb <= .05)): p = hit.mean(); print(f"spread {s:.0f} point = {np.median(r):.3f} ของ R · {nm}: {n} โลก · พบ {p:.4f} ที่ 5% (se {np.sqrt(.05 * .95 / n):.4f}) · t เฉลี่ย {t.mean():+.3f} (se {t.std() / np.sqrt(n):.3f}) sd {t.std():.3f}")
    sys.exit()
sys.path.insert(0, sys.argv[1]); import ms2_run as M, de2_run as R2, de1_price_world as PW, ask_exit as AX
D, S1 = M.D, M.S1; PW.SPR = float(sys.argv[2]); seed, W = int(sys.argv[3]), int(sys.argv[4]); a, b, pb, q = [], [], [], []
for w in range(W):
    X, E, P, R, raw = PW.world(np.random.default_rng([seed, w]), 1, .02); P = AX.world(P, R, raw); m = np.arange(len(R)) >= M.HIST
    z, p = R2.cell(dict(X=X, P=P, R=R)); T = R2.day_sums(z[m], p[m])[0]; a.append(T.sum() / np.sqrt((T ** 2).sum()))
    B = M.blocks(M.daily(M.score(X, E, R, m)[2], S1.outcome(P, R)[m][:, S1.K:])[0]); b.append(M.tval(B)); pb.append(M.pval(b[-1], len(B))); q.append(np.median(PW.SPR * PW.PT / R))
np.savez(sys.argv[5], de2=a, ms2=b, pms2=pb, ratio=q, spr=PW.SPR, seed=seed); print(sys.argv[5], W, f"{np.median(q):.3f}")
