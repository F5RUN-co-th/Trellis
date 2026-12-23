#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ms2_run — card MS-2: โมเมนตัมระหว่างวันอ่อนลงเมื่อความผันผวน 20 วันสูงไหม บน M1 ก่อนปี 2011 (sim)
คะแนน = ms1_states · เหตุการณ์และปฏิทินที่เลื่อน = de2_run · ไม่แก้ไฟล์เหล่านั้น · ลำดับ: จัดอันดับทุกแถว → ตัดเหลือปีที่ใช้ → หักผลเดี่ยว → เฉลี่ยห้าคะแนน → ผลรวมช่วง 90 วัน
usage: ms2_run.py --selftest | build <out.npz> <shard> <nshards> <m1.csv…> | check <de1 npz…> -- <npz…> | world <out.npz> <seed> <worlds> | sum <npz…>
       cover <npz…> | gate <npz…> | test <npz…>
cover และ gate ไม่คำนวณและไม่พิมพ์ผลจริงของคะแนน · test ต้องมีบรรทัด MS2-FREEZE ใน card และยังไม่มีไฟล์ผล"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de2_run as R2, ms1_states as S1
import numpy as np
from scipy.stats import t as student
D = S1.D; CARD = "TRELLIS-010_card_MS2_vol_momentum.md"; SEED = 20270301; BLOCK = 90; LEVEL = .05; LEAK = {.05: .056, .025: .028}; NEED = .8; RHO = .03; SHARE = .8; MINW = 1000; HIST = 250
FIVE = [D.NAMES.index(f) for f in ("ret5", "ret15", "ret60", "ret240", "slope60")]; VOL = S1.ST.index("ผันผวน20"); KIND = (("คงที่", 0), ("กลับ 60", 60), ("กลับ 250", 250), ("กลับ 500", 500), ("โค้ง", 0))


def code(): return D.sha((R2.code() + S1.code() + D.sha(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n"))).encode())
def freeze_line(files): return "MS2-FREEZE sha256 " + D.sha((code() + str(LEVEL) + "".join(sorted(D.sha(open(f, "rb").read()) for f in files))).encode())


def build(path, shard, ns, files):
    from opportunity_validation import build_days, trig_trade
    ctx = R2.ctx_of(files); every = build_days(ctx); days = every[shard::ns]; fast = {k: v.tolist() if k in ("o", "h", "l", "c", "sp", "hour", "dow") else v for k, v in ctx.items()}; X, E, P, C, miss = D.rows(ctx, days, D.close_out(fast, trig_trade))
    np.savez(path, info=R2.info(ctx), bars=np.unique(ctx["day"]) - R2.SHIFT, X=X, E=E, P=P, C=C, R=np.array([x["R"] for x in days]), day=np.array([int(np.datetime64(x["dts"], "D").astype(int)) - R2.SHIFT for x in days]), part=np.array([shard, ns, len(every)]), code=code(), src=D.sha("".join(D.sha(open(f, "rb").read()) for f in files).encode())); print(f"shard {shard}: วัน {len(days)} · ข้าม {miss}")


def load(files):
    Z = [np.load(f) for f in files]; q = np.array([z["part"] for z in Z]); assert sorted(q[:, 0]) == list(range(q[0, 1])) and (q[:, 1:] == q[0, 1:]).all(), "shard ไม่ครบ"; assert {str(z["code"]) for z in Z} == {code()} and len({str(z["src"]) for z in Z}) == 1, "code หรือข้อมูลคนละชุด"
    A = {k: np.concatenate([z[k] for z in Z]) for k in ("X", "E", "P", "C", "R", "day")}; o = np.argsort(A["day"]); A = {k: v[o] for k, v in A.items()}; assert len(np.unique(A["day"])) == len(o) == q[0, 2], "จำนวนวันไม่ครบ"; A["info"], A["bars"] = Z[0]["info"], Z[0]["bars"]; A["yr"] = A["day"].astype("M8[D]").astype("M8[Y]").astype(int) + 1970; return A


def share(A):
    """ต่อปี: สัดส่วนช่องวันทำการที่มีเหตุการณ์ (รวม 06–21, เฉพาะ 06–11) · ไม่ใช้กำไร"""
    n = np.isfinite(A["P"][:, S1.K:]).all(2); return {y: (n[A["yr"] == y].sum() / (np.busday_count(a, b) * n.shape[1]), n[A["yr"] == y][:, :6].sum() / (np.busday_count(a, b) * 6)) for y, a, b in R2.spans()}


def use(A):
    """ปีแรกที่ใช้ = ปีที่ช้ากว่าระหว่างกติกาของ DE-2 กับความครบของใบนี้ (ปีนั้นและทุกปีหลังจากนั้น)"""
    s = share(A); y1 = None
    for y in sorted(s, reverse=True):
        if min(s[y]) < SHARE: break
        y1 = y
    if y1 is None: raise SystemExit("[ms2] STOP: ไม่มีปีที่ข้อมูล 06–21 ครบพอ")
    y0 = max(R2.use(A)[0], y1); return y0, A["yr"] >= y0


def score(X, E, R, m):
    """→ คะแนนเดี่ยว สภาพตลาด และคะแนนเดียวของ MS-2 เฉพาะแถว m · ไม่ครบห้าคะแนน = 0"""
    Z, S = D.trail(X), S1.states(E, R); Q = D.trail(S1.raw(Z, S[:, VOL])); W = np.concatenate([Z, np.broadcast_to(S[:, VOL][:, None, None], Z.shape[:2] + (1,))], 2); q = S1.rest(Q[m], W[m])[..., FIVE]; return Z[m], S[m], np.where((q != 0).all(2), q.mean(2), 0.)


def blocks(v): return np.add.reduceat(v, np.arange(0, v.shape[-1], BLOCK), -1)
def tval(b): return b.sum(-1) / np.sqrt((b ** 2).sum(-1))                                         # ไม่หักค่าเฉลี่ย ตาม card §2: เข้มกว่าป้าย (พบผิดจริงราว 4.2% ที่ป้าย 5% เมื่อ 19–21 ช่วง)
def pval(t, n): return student.cdf(t, n - 1)                                                       # ด้านเดียว ทิศลบ


def daily(z, y): k = ((z != 0) & (y != 0)).any(1); return (z * y).sum(1)[k], k


def data(files): A = load(files); y0, m = use(A); return A, y0, m, score(A["X"], A["E"], A["R"], m), S1.outcome(A["P"], A["R"])[m][:, S1.K:]


def check(old, new):
    """2012–2020 ผ่านปฏิทินที่เลื่อน = npz ของ DE-1 ทุกค่า และคะแนนคู่ = ของ MS-1 ทุกค่า · ไม่คำนวณผลกำไร"""
    O, N = D.load(old), load(new); d = np.array([str(x) for x in N["day"].astype("M8[D]")]); m = d >= "2012"; same = list(d[m]) == list(O["dts"]); bad = [k for k in ("X", "E", "P", "C", "R") if not (same and np.array_equal(O[k], N[k][m], equal_nan=k != "C"))]
    if not bad: a, b = (S1.scores(q["X"][i], q["E"][i], q["R"][i])[2] for q, i in ((O, slice(None)), (N, m))); bad += [f"คะแนน {k}" for k in a if not np.array_equal(a[k], b[k])]; w = score(N["X"][m], N["E"][m], N["R"][m], np.ones(m.sum(), bool))[2]; q = a["06–21", S1.ST[VOL]][..., FIVE]; bad += [] if np.array_equal(w, np.where((q != 0).all(2), q.mean(2), 0.)) else ["คะแนนเดียว"]
    print(f"[ms2 check] วัน {m.sum()} (ก่อน 2012 อีก {(~m).sum()}) · วันตรงกัน {same} · ที่ไม่ตรง {bad} · {'PASS' if same and not bad else 'FAIL'}"); return 0 if same and not bad else 1


def world(path, seed, W):
    """โลกราคาของ DE-1 (ผันผวนเกาะกลุ่ม ไม่มีสัญญาณ) · แถวแรก HIST วันเป็นประวัติ จึงผ่านขั้นตัดปีเหมือนข้อมูลจริง"""
    import de1_price_world as PW
    t, p = [], []
    for w in range(W): X, E, P, R, _ = PW.world(np.random.default_rng([seed, w]), 1, .02); m = np.arange(len(R)) >= HIST; b = blocks(daily(score(X, E, R, m)[2], S1.outcome(P, R)[m][:, S1.K:])[0]); t.append(tval(b)); p.append(pval(t[-1], len(b)))
    np.savez(path, t=t, p=p, seed=seed, code=code()); print(f"{path}: {W} โลก", flush=True)


def total(files):
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): print("[ms2] FAIL: npz จาก code อื่น หรือ seed ซ้ำ"); return 1
    t, p = (np.concatenate([z[k] for z in Z]) for k in ("t", "p")); n = len(p); cap = .05 + 2 * np.sqrt(.05 * .95 / n); f = (p <= .05).mean(); bad = n < MINW or f > cap
    print(f"[ms2 โลกจำลอง] {n} โลก · พบ {f:.4f} ที่ 5% (เพดาน {cap:.4f}) · ที่ 2.5% {(p <= .025).mean():.4f} · ฝั่งบวกที่ 5% {(p >= .95).mean():.4f} · t เฉลี่ย {t.mean():+.3f} (se {t.std() / np.sqrt(n):.3f}) sd {t.std():.3f} · {'FAIL' if bad else 'PASS'}"); return 1 if bad else 0


def cover(files):
    A = load(files); s = share(A); y0, m = use(A); k = daily(score(A["X"], A["E"], A["R"], m)[2], S1.outcome(A["P"], A["R"])[m][:, S1.K:])[1]; print("ช่องที่มีเหตุการณ์ 06–21 / 06–11: " + " · ".join(f"{y} {a:.3f}/{b:.3f}" for y, (a, b) in s.items()) + f"\nปีแรกที่ใช้ {y0} · วัน {m.sum()} · วันที่มีคะแนนครบห้าตัว {k.sum()} · แถวประวัติก่อนหน้า {(~m).sum()}"); return 0


def flips(g, T, B): return (g.integers(0, 2, (B, len(T))) * 2. - 1) * T


def rates(T, own, r, g, B=20000):
    """อัตราพบที่ 5% และ 2.5% เมื่อใส่ผลลบขนาด corr r ในผลที่สลับเครื่องหมายทั้งวัน"""
    n = len(blocks(T)); p = np.concatenate([pval(tval(blocks(flips(g, T, 2000) - r * own)), n) for _ in range(B // 2000)]); return {.05: (p <= .05).mean(), .025: (p <= .025).mean()}


def gate(files):
    """ด่าน 5 และ 6 ของ card: ความไวและการรั่ว ตัดสินที่ LEVEL · พิมพ์บรรทัด freeze เมื่อผ่านทั้งสองเท่านั้น · ใช้ผลที่สลับเครื่องหมายทั้งวันเสมอ"""
    _A, y0, _m, (Z, S, z), y = data(files); T, k = daily(z, y); e = (z != 0) & (y != 0); own = (z * z * e).sum(1)[k] * np.sqrt((y[e] ** 2).mean() / (z[e] ** 2).mean()); g = np.random.default_rng(SEED); print(f"[MS-2] ปี {y0} ขึ้นไป · วันที่มีคะแนน {len(T)} · ช่วง {len(blocks(T))}"); q = {}
    for r in (0, .015, .02, RHO): q[r] = rates(T, own, r, g); print(f"corr {r}: พบ {q[r][.05]:.3f} ที่ 5% · {q[r][.025]:.3f} ที่ 2.5%")
    nm, H = leak(Z, S, z, y); top = H[0, ..., list(LEAK).index(LEVEL)].max(); print(f"การรั่ว {H[0, ..., 0].size} แบบ:")
    for i, c in enumerate((.05, .08)):
        for j, a in enumerate(LEAK): v = sorted(((H[i, u, w, j], nm[w], KIND[u][0]) for u in range(len(KIND)) for w in range(len(nm))), reverse=True); print(f"  corr {c} ระดับ {a}: " + " · ".join(f"{b} {d} {x:.4f}" for x, b, d in v[:5]))
    return verdict(q[RHO][LEVEL], top, files)


def verdict(power, top, files):
    bad = [f"ความไว {power:.3f} < {NEED}"] * (not power >= NEED) + [f"รั่ว {top:.4f} > {LEAK[LEVEL]}"] * (not top <= LEAK[LEVEL]); print(f"[ms2 gate] ระดับ {LEVEL}: " + (f"FAIL {bad} = หยุด ไม่ test" if bad else f"PASS (ความไว {power:.3f} ที่ corr {RHO} · รั่วสูงสุด {top:.4f} เพดาน {LEAK[LEVEL]})\n{freeze_line(files)}")); return 1 if bad else 0


def singles(Z, S, z, y):
    """→ ชื่อ และผลรวมรายวันของผลเดี่ยว (เส้นตรง โค้ง) ขนาด corr 1 ของ 17 ตัวแปร 4 สภาพ และห้าตัวพร้อมกัน"""
    live = (Z[..., 0] != 0) & (y != 0); k = daily(z, y)[1]; s0 = np.sqrt((y[live] ** 2).mean())
    def one(x): x = np.where(live, x, 0.); x = np.where(live, x - x[live].mean(), 0.); return (z * x).sum(1)[k] * s0 / np.sqrt((x[live] ** 2).mean())
    V = {f: Z[..., i] for i, f in enumerate(D.NAMES)} | {s: live * S[:, j][:, None] for j, s in enumerate(S1.ST)} | {"ห้าตัว": Z[..., FIVE].sum(2)}; return list(V), np.stack([one(v) for v in V.values()], 1), np.stack([one(v ** 2) for v in V.values()], 1)


def leak(Z, S, z, y, B=100000, r=(.05, .08)):
    """อัตราพบของ 22 ผลเดี่ยว × 5 รูปแบบ → (corr, รูปแบบ, ผลเดี่ยว, ระดับ) · ใช้การสลับชุดเดียวกันทุกแบบในก้อนเดียว · กลับทิศ = เฉลี่ยสองฝั่ง · คงที่และโค้ง = ฝั่งที่แย่กว่า"""
    T = daily(z, y)[0]; nm, lin, sq = singles(Z, S, z, y); g = np.random.default_rng([SEED, 7]); e = np.arange(0, len(T), BLOCK); n = len(e); cut = {a: student.ppf(1 - a, n - 1) for a in LEAK}; hit = np.zeros((len(r), len(KIND), len(nm), 2, 2)); K = B // 1000
    for _ in range(K):
        F = blocks(flips(g, T, 1000))[:, :, None]
        for j, (kn, P) in enumerate(KIND):
            L = sq if kn == "โค้ง" else lin
            if P: q = g.choice([-1., 1.], (1000, 1)) * np.cumprod(np.where(g.random((1000, len(T))) < 1 / P, -1., 1.), 1); G = np.stack([q[:, a:a + BLOCK] @ L[a:a + BLOCK] for a in e], 1)
            else: G = np.add.reduceat(L, e, 0)[None]
            for i, c in enumerate(r): b = F + c * G; t = b.sum(1) / np.sqrt((b ** 2).sum(1)); hit[i, j] += np.stack([np.stack([(t > cut[a]).mean(0), (t < -cut[a]).mean(0)], 1) for a in LEAK], 1) / K
    return nm, np.stack([hit[:, j].mean(-1) if P else hit[:, j].max(-1) for j, (_k, P) in enumerate(KIND)], 1)


def test(files):
    A, y0, m, (_Z, _S, z), y = data(files); T, k = daily(z, y); b = blocks(T); t = tval(b); n = len(b); p = pval(t, n); true = pval(t * np.sqrt((n - 1) / (n - t * t)), n); e = (z != 0) & (y != 0); c = T.sum() / np.sqrt((z[e] ** 2).sum() * (y[e] ** 2).sum()); yr = A["yr"][m][k]
    print(f"[MS-2] ปี {y0} ขึ้นไป · วัน {len(T)} · ช่วง {len(b)} · t {t:+.3f} · p ด้านเดียว (ลบ) ที่ใช้ตัดสินและเทียบ BH {p:.5f} (ค่าแท้เมื่อหักค่าเฉลี่ย {true:.6f} รายงานอย่างเดียว) · corr {c:+.4f} · {'ผ่าน' if p <= LEVEL else 'ไม่ผ่าน'} ที่ {LEVEL}\nรายปี (Σ คะแนน × y): " + " · ".join(f"{q} {T[yr == q].sum():+.2f}" for q in np.unique(yr)))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    g = np.random.default_rng(5); n = 2200; X = g.normal(size=(n, len(D.DAY), S1.NF)); E = g.normal(size=(n, S1.K, len(D.ONAMES))); R = np.exp(.2 * g.normal(size=n)); vol = np.exp(np.cumsum(g.normal(size=n)) * .05); E[..., D.ONAMES.index("pd_range")] = (vol / R)[:, None]; E[..., D.ONAMES.index("ret20d")] = (g.normal(size=n) / R)[:, None]; m = np.arange(n) >= 580
    Z, S, z = score(X, E, R, m); X2, R2_ = X.copy(), R.copy(); X2[:80] = g.normal(size=X2[:80].shape); z2 = score(X2, E, R, m)[2]; ok("แถวประวัติที่ไกลเกินอันดับสองชั้น (250+250 วัน) ไม่กระทบคะแนน", np.array_equal(z, z2))
    f = 3 * Z[..., FIVE[2]] + 2 * Z[..., FIVE[4]]; e = z != 0; cor = lambda a: abs((a * f)[e].sum() / np.sqrt((a[e] ** 2).sum() * (f[e] ** 2).sum())); A = S1.scores(X, E, R)[2]["06–21", S1.ST[VOL]][m][..., FIVE]; early = np.where((A != 0).all(2), A.mean(2), 0.); print(f"     ผลเดี่ยวคงที่ที่เหลือ: ตัดปีก่อนหัก {cor(z):.4f} · หักก่อนตัดปี {cor(early):.4f}"); ok("ตัดปีก่อนหัก: ผลเดี่ยวเส้นตรงที่คงที่ไม่เหลือ และการหักก่อนตัดปีเหลือมากกว่า", cor(z) < .01 < cor(early))
    hand = [sum(range(0, 90)), sum(range(90, 180)), sum(range(180, 200))]; b = blocks(np.arange(200.)); ok("ช่วง 90 วัน ช่วงท้ายไม่ครบคงไว้ และ t ตรงนิยาม", list(b) == hand and np.isclose(tval(b), sum(hand) / np.sqrt(sum(h * h for h in hand))))
    T = g.normal(size=1800); p = pval(tval(blocks(flips(g, T, 20000))), 20); ok(f"ไม่มีผล: พบ {(p <= .05).mean():.3f} ที่ 5%", .036 < (p <= .05).mean() < .047); ok("ทิศ: ผลลบ = p เล็ก ผลบวก = p ใหญ่", pval(tval(blocks(T - .4)), 20) < .001 and pval(tval(blocks(T + .4)), 20) > .999)
    y = np.where(g.random(z.shape) < .95, g.normal(size=z.shape), 0.); T, k = daily(z, y); ok("ผลรวมรายวันนับเฉพาะเหตุการณ์ที่มีคะแนนและผล", np.isclose(T.sum(), sum(z[i, j] * y[i, j] for i, j in np.argwhere((z != 0) & (y != 0)))) and k.sum() == len(T))
    q = leak(Z, S, z, y, 4000, (0., .3))[1]; ok(f"รั่ว: 110 แบบ · corr 0 พบ {q[0].max(0).max(0)[0]:.3f} · corr 0.3 กลับทิศพบมากกว่าคงที่ ({q[1, 2, :, 0].max():.3f} เทียบ {q[1, 0, :17, 0].max():.3f})", q.shape == (2, 5, 22, 2) and (q[0, ..., 0] > .03).all() and (q[0, ..., 0] < .06).all() and q[1, 2, :, 0].max() > q[1, 0, :17, 0].max())
    T = np.abs(g.normal(size=1800)); own = np.full(1800, .5); a, b = rates(T, own, 0, g), rates(T, own, .5, g); ok(f"ด่านความไวไม่เห็นผลจริง: ผลที่บวกทุกวันได้ {a[.05]:.3f} เท่าไม่มีผล · ใส่ผลลบแล้วพบ {b[.05]:.2f}", .036 < a[.05] < .047 and b[.05] > .95)
    import contextlib, io; k = io.StringIO()
    with contextlib.redirect_stdout(k): v = [verdict(p, q, []) for p, q in ((.8, LEAK[LEVEL]), (.79, .01), (.99, LEAK[LEVEL] + .001), (np.nan, .01))]
    ok("ด่าน: ผ่านเมื่อครบทั้งสองข้อ และพิมพ์บรรทัด freeze เฉพาะตอนผ่าน", v == [0, 1, 1, 1] and k.getvalue().count("MS2-FREEZE") == 1); ok("ค่าคงที่ตรงกับ card", (BLOCK, LEVEL, LEAK, NEED, RHO, SHARE, MINW) == (90, .05, {.05: .056, .025: .028}, .8, .03, .8, 1000))
    P = np.zeros((n, len(D.SLOTS), 2)); d = np.arange(np.datetime64("2003-05-05"), np.datetime64("2011-01-01")); d = d[np.is_busday(d)].astype(int); yr = d.astype("M8[D]").astype("M8[Y]").astype(int) + 1970; P = np.zeros((len(d), len(D.SLOTS), 2)); P[np.ix_(yr == 2005, range(S1.K, S1.K + 6))] = np.nan; info = np.array([[v, 1., 0, 0, 0] for v in range(2003, 2011)]); B = dict(P=P, day=d, yr=yr, info=info, bars=np.arange(12000, 15100)); ok("ปีที่ขาด 06–11 ถูกตัดแม้ DE-2 (12–16) ให้ผ่าน", R2.use(B)[0] == 2003 and use(B)[0] == 2006 and use(dict(B, info=info * np.where((info[:, :1] == 2008) & (np.arange(5) == 1), .5, 1)))[0] == 2009)
    print(f"[ms2_run] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "build" and len(f) >= 4: build(f[0], int(f[1]), int(f[2]), f[3:]); return 0
    if m == "check" and "--" in f: i = f.index("--"); return check(f[:i], f[i + 1:])
    if m == "world" and len(f) == 3: world(f[0], int(f[1]), int(f[2])); return 0
    if m == "sum" and f: return total(f)
    if m == "cover" and f: return cover(f)
    if m == "gate" and f: return gate(f)
    if m == "test" and f:
        if freeze_line(f) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด MS2-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(f[0])), "ms2_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f)
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
