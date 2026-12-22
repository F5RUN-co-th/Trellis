#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ev2_first — card EV-2: ข้ามเลขกลม 10$ ครั้งแรกของวันต่อระดับ (ไม่แยกทิศ) แล้วไปต่อไหม (SEARCH 2012–2020 · sim)
ใช้ ev1_events ทั้งเส้น (เวลา เข้า spread exit null) เปลี่ยนข้อเดียว = crossings() เหลือครั้งแรกของระดับ · 2 ช่อง (2 ชม. · สิ้นวัน) · max |t|
ความไววัดด้วยการใส่ผลลงในราคา: หลังเข้าไม้ ราคาไหลตามทิศที่ข้าม mu × R ใน 120 นาที แล้วหาเหตุการณ์ใหม่บนราคาที่เปลี่ยน
usage: ev2_first.py --selftest | world <out.npz> <seed> <worlds> <ฉาก> | sum <npz…> | build <out.npz> <tick.csv> | power <npz> <npz โลก…> | test <npz>
power ไม่พิมพ์ทิศหรือผลของช่อง · test ต้องมีบรรทัด EV2-FREEZE ใน card และยังไม่มีไฟล์ผล"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import de1_hourly_direction as D
import numpy as np
import ev1_events as V
CARD = "TRELLIS-010_card_EV2_first_crossing.md"; SEED = 20261227; CELLS = [("A", "2ชม"), ("A", "วัน")]; FAKE = [("A5", "2ชม"), ("A5", "วัน")]; MU = (.01, .015, .02, .03, .05); SCEN = dict(flat=300, clust=300, jump=300); BOTH = V.crossings


def first(c, off):
    """ครั้งแรกของวันต่อระดับ ไม่แยกทิศ (คัดจาก crossings ของ EV-1 ซึ่งเป็นครั้งแรกต่อระดับต่อทิศ)"""
    f = np.floor((c - off) / 10 + 1e-9).astype(int); seen, out = set(), []
    for i, d in BOTH(c, off):
        k = f[i] if d == 1 else f[i] + 1
        if k not in seen: seen.add(k); out.append((i, d))
    return out


def assemble(ctx, tick=None):
    """แถวเหตุการณ์ A และ A5 แบบเดียวกับ assemble() ของ EV-1 โดยไม่คำนวณรูปแบบอื่น (selftest เทียบทุกค่ากับทางของ EV-1)"""
    tab = V.table(ctx); E = []; tm, c = ctx["tmin"], ctx["c"]
    for j, x in enumerate(tab):
        a = x["a"]; end = V.TF if x["dow"] == 5 else V.T1; E += [(k, j, a + i, d) for k, off in ((0, 0), (1, 5)) for i, d in first(c[a:x["b"]], off) if V.T0 <= tm[a + i] % 1440 + 1 <= end]
    E = np.array(E, int).reshape(-1, 4); col = lambda k: np.array([x[k] for x in tab]); s = E[:, 2] + 1; ok = s < col("fin")[E[:, 1]]; ok[ok] &= tm[s[ok]] - tm[s[ok] - 1] <= 5; E, s = E[ok], s[ok]; j, q = E[:, 1], E[:, 2]; fin, late, R, a = (col(k)[j] for k in ("fin", "late", "R", "a"))
    sp = ctx["sp"][s] if tick is None else np.array([tick.get(t, v) for t, v in zip(tm[s].tolist(), ctx["sp"][s])], float); day, two = V.walk(ctx, s, fin, late, R, None, sp); hi, lo = (np.array([g(v[i:k + 1]) for i, k in zip(a, q)]) for g, v in ((np.max, ctx["h"]), (np.min, ctx["l"])))
    return dict(kind=E[:, 0], j=j, q=q, w=E[:, 3].astype(float), R=R, day=day, two=two, pos=np.where(hi > lo, (c[q] - lo) / np.maximum(hi - lo, 1e-9) - .5, 0.), r60=(c[q] - c[np.maximum(q - 60, a)]) / R, date=col("day"), sp=sp, tmin=tm[s])


def slow(ctx, tick):
    """ทางของ EV-1 ทั้งเส้นโดยเปลี่ยนเฉพาะ crossings (ใช้เทียบใน selftest)"""
    V.crossings = first
    try: return V.assemble(ctx, V.table(ctx), tick)
    finally: V.crossings = BOTH


def ticks(ctx):
    """spread ของ tick แรกในฉาก jump ของ scene(): แท่งกระชาก (เฉลี่ย 118) เริ่มที่ 30 · แท่งถัดไป (เฉลี่ย 80) เริ่มที่ 130 · ฉากอื่นคงที่"""
    sp = ctx["sp"]; assert set(np.unique(sp).tolist()) <= {30., 80., 118.}; return dict(zip(ctx["tmin"].tolist(), np.where(sp == 118, 30., np.where(sp == 80, 130., sp)).tolist()))


def inject(ctx, mu):
    """ราคาใหม่ที่ไหลตามทิศ mu × R ใน 120 แท่งหลังเข้าไม้ทุกครั้ง · ไล่ตามเวลา เหตุการณ์ถัดไปหาบนราคาที่เปลี่ยนแล้ว · R จากราคาเดิม"""
    step = np.zeros(len(ctx["c"])); carry = 0.
    for x in V.table(ctx):
        s = slice(x["a"], x["b"]); c, tm = ctx["c"][s] + carry, ctx["tmin"][s] % 1440 + 1; inc = np.zeros(len(c)); last = -1; end = V.TF if x["dow"] == 5 else V.T1
        while True:
            e = next(((i, d) for i, d in first(c + np.cumsum(inc), 0) if i > last and V.T0 <= tm[i] <= end), None)
            if e is None: break
            last = e[0]; inc[last + 2:last + 122] += e[1] * mu * x["R"] / 120           # แท่ง last+1 = แท่งเข้า ราคาเข้าไม่เปลี่ยน
        step[s] = inc; carry += inc.sum()
    z = np.cumsum(step); return {**ctx, **{k: ctx[k] + z for k in "ohlc"}}


def det(T, W, g): return (np.quantile(D.null(T, g, 1000), .95) + D.Z80) * np.sqrt((T ** 2).sum(0)) / W / 2


def world(path, seed, W, kind):
    p, t, hit, d, vs = [], [], [], [], []
    for w in range(W):
        g = np.random.default_rng([seed, w]); ctx = V.scene(g, kind); T, N, _s = V.tstats(assemble(ctx, ticks(ctx)), CELLS); u = D.tstat(T); p.append(D.pval(D.null(T, g, 1000), u)); t.append(u); d.append(det(T, N, g))
        if kind == "clust":
            h, v = [], []
            for m in MU: y = inject(ctx, m); Y = assemble(y, ticks(y)); T, N, _s = V.tstats(Y, CELLS); u = D.tstat(T); h.append((D.pval(D.null(T, g, 500), u) <= .05) & (u > 0)); v.append([V.versus(Y, x) for _a, x in CELLS])
            hit.append(h); vs.append(v)
    np.savez(path, p=p, t=t, hit=np.array(hit), vs=np.array(vs), det=d, kind=kind, seed=seed, code=code()); print(f"{path}: {W} โลก", flush=True)


def read(files):
    Z = [np.load(f) for f in files]
    if {str(z["code"]) for z in Z} != {code()} or len({int(z["seed"]) for z in Z}) != len(Z): raise SystemExit("[ev2] FAIL: npz จาก code อื่น หรือ seed ซ้ำ")
    return Z


def total(files):
    Z = read(files); bad = []
    for k, need in SCEN.items():
        Y = [z for z in Z if str(z["kind"]) == k]; n = sum(len(z["p"]) for z in Y)
        if n < need: bad.append(f"{k}: โลกไม่ถึง {need}"); continue
        p, t = (np.concatenate([z[c] for z in Y]) for c in ("p", "t")); fa = (p.min(1) <= .05).mean(); m, se = t.mean(0), t.std(0) / np.sqrt(n); print(f"{k} ({n} โลก): พบทั้งที่ไม่มีอะไร {fa:.3f} · t เฉลี่ย " + " ".join(f"{x} {a:+.3f} (se {b:.3f}) sd {c:.2f}" for (_a, x), a, b, c in zip(CELLS, m, se, t.std(0))))
        if fa > .05 + 2 * np.sqrt(.05 * .95 / n): bad.append(f"{k}: false alarm {fa:.3f}")
    curve(Z); print("[ev2] " + ("PASS" if not bad else f"FAIL {bad}")); return 1 if bad else 0


def curve(Z):
    """สัดส่วนที่พบถูกทิศ ต่อขนาดที่ใส่ในราคา → ขนาดที่พบ 80% (เส้นตรงระหว่างจุด · nan = ไม่ถึงในช่วงที่วัด) · det เฉลี่ยของโลกสังเคราะห์"""
    Y = [z for z in Z if str(z["kind"]) == "clust"]; h = np.concatenate([z["hit"] for z in Y]).astype(float); H, d, out = h.mean(0), np.concatenate([z["det"] for z in Y]).mean(0), []
    for i, (_a, x) in enumerate(CELLS): q = np.maximum.accumulate(H[:, i]); mu = float(np.interp(.8, q, MU)) if q[0] <= .8 <= q[-1] else float("nan"); out.append(mu); print(f"   ใส่ในราคา (โลก clust {len(h)}) {x}: " + " · ".join(f"{m} R พบ {v:.2f}" for m, v in zip(MU, H[:, i])) + f" · พบ 80% ที่ {mu:.3f} R · สูตรรายวันให้ {d[i]:.4f} R")
    any_ = h.max(2).mean(0); s = np.concatenate([z["vs"] for z in Y]) >= 1.96; [print(f"   A − A5 แยกได้ (t ≥ 1.96 และช่องนั้นพบ) {x}: " + " · ".join(f"{m} R {v:.2f}" for m, v in zip(MU, (s[..., i] & (h[..., i] > 0)).sum(0) / np.maximum(h[..., i].sum(0), 1)))) for i, (_a, x) in enumerate(CELLS)]; print("   พบช่องใดช่องหนึ่ง: " + " · ".join(f"{m} R {v:.2f}" for m, v in zip(MU, any_))); return np.array(out), d


def code(): return D.sha((V.code() + D.sha(open(os.path.join(HERE, "ev2_first.py"), "rb").read().replace(b"\r\n", b"\n"))).encode())


def build(path, tick):
    from brain_v1_run import load_ctx
    M = [r.split(",") for r in open(tick, encoding="utf-8").read().splitlines()[1:]]; T = {int(np.datetime64(r[0].replace(" ", "T"), "m").astype(int)): float(r[1]) for r in M}; A = assemble(load_ctx(), T); miss = int(sum(t not in T for t in A["tmin"].tolist()))
    np.savez(path, code=code(), tick=D.sha(open(tick, "rb").read().replace(b"\r\n", b"\n")), **A); print(f"{path}: วัน {len(A['date'])} · เหตุการณ์ {len(A['j'])} · ไม่มี tick {miss}"); return 1 if miss else 0


def load(f):
    A = dict(np.load(f)); assert str(A["code"]) == code(), "npz สร้างจาก code อื่น"; y = np.array([str(np.datetime64(int(d), "D"))[:4] for d in A["date"]]).astype(int); assert y.min() >= 2012 and y.max() <= 2020, "นอก SEARCH"; return A, y


def freeze_line(f): return "EV2-FREEZE sha256 " + D.sha((code() + D.sha(open(f, "rb").read())).encode())


def power(f, worlds):
    A, y = load(f); T, W, S = V.tstats(A, CELLS); real = det(T, W, np.random.default_rng(SEED)); m = S[0]; w = np.sign(A["w"][m]); net = np.bincount(A["j"][m], w, len(T))[np.unique(A["j"][m])]; print(f"[SIM-SEARCH] วัน {len(T)} · ไม้ {m.sum()} รายปี {np.bincount(y[A['j'][m]] - 2012, minlength=9).tolist()} · วันที่มี {len(net)} · วันที่ขึ้นลบลงเป็นศูนย์ {(net == 0).mean():.2f} · สัญญาณขึ้น {(w > 0).mean():.3f} · ระดับหลอก {(A['kind'] == V.KIND.index('A5')).sum()} ไม้")
    mu, syn = curve(read(worlds))
    for i, (_a, x) in enumerate(CELLS): P = A["two" if x == "2ชม" else "day"][m] / A["R"][m][:, None]; print(f"{x}: ต้นทุน (โยนเหรียญ) {-P.mean():.4f} R · สูตรรายวันบนข้อมูลจริง {real[i]:.4f} R (โลกสังเคราะห์ {syn[i]:.4f}) · ขนาดในราคาที่พบ 80% ปรับด้วยอัตราส่วนนี้ {mu[i] * real[i] / syn[i]:.3f} R")
    print(freeze_line(f))


def test(f):
    A, y = load(f); T, W, S = V.tstats(A, CELLS); t = D.tstat(T); p = D.pval(D.null(T, np.random.default_rng(SEED), 200000), t); print(f"max|t| = {np.abs(t).max():.2f} · p = {p.min():.4f} · {'พบความสัมพันธ์' if p.min() <= .05 else 'ไม่พบ'} (family {len(CELLS)} ช่อง)"); U, N, _s = V.tstats(A, FAKE); u = D.tstat(U); pick = min(range(len(CELLS)), key=lambda i: (p[i], -abs(t[i])))
    for i, (a, x) in enumerate(CELLS):
        r, v = V.partial(A, S[i], x), V.versus(A, x); yr = [T[y == q, i].sum() for q in range(2012, 2021)]; P = A["two" if x == "2ชม" else "day"][S[i]] / A["R"][S[i]][:, None]; w = np.sign(A["w"][S[i]]); d = np.sign(t[i]); net = np.where(w * d > 0, P[:, 0], P[:, 1]).mean(); tag = [s for s, q in (("หัก posrange, ret60 แล้วไม่เหลือ (ขึ้นเกือบเสมอโดยนิยาม ไม่ใช้ตัดสิน)", r), ("แยกจากการข้ามระดับทั่วไปไม่ได้", v)) if abs(q) < 1.96 or q * t[i] < 0]
        print(f"{x}: เฉลี่ย {T[:, i].sum() / W[i] / 2:+.4f} R ก่อนต้นทุน · t {t[i]:+.2f} · p_family {p[i]:.4f} · ปีที่เครื่องหมายตรง {sum(np.sign(q) == d for q in yr)}/9 · หลังต้นทุนตามทิศที่พบ {net:+.4f} R/ไม้ · t หลังหัก posrange, ret60 {r:+.2f} · t ของ A − A5 {v:+.2f} · ระดับหลอก {U[:, i].sum() / N[i] / 2:+.4f} R t {u[i]:+.2f}" + (f" · ผ่าน: {' · '.join(tag) or 'ไม่มีป้าย'}" + (' · ช่องที่ตรึงไปข้อมูลใหม่' if i == pick else '') if p[i] <= .05 else ""))


def selftest():
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n)
    c = np.array([1299., 1300, 1299.9, 1301, 1311, 1309, 1289]); ok("ครั้งแรกของระดับ ไม่แยกทิศ", first(c, 0) == [(1, 1), (4, 1), (6, -1)] and first(c, 5) == [(4, 1), (6, -1)])
    g = np.random.default_rng(7); ctx = V.scene(g, "clust", 160); tk = ticks(ctx); A = assemble(ctx, tk); O = slow(ctx, tk); r = np.isin(O["kind"], (0, 1)); ok("ทางตรงเท่ากับทางของ EV-1 ทุกค่า", all(np.array_equal(v, O[c][r] if c != "date" else O[c]) for c, v in A.items()) and V.crossings is BOTH); B = V.assemble(ctx, V.table(ctx), tk); a, b = (q["kind"] == 0 for q in (A, B)); key = lambda q, m: set(zip(q["j"][m].tolist(), q["q"][m].tolist(), q["w"][m].tolist())); ok(f"เป็นส่วนหนึ่งของช่อง A ใน EV-1 ({a.sum()} จาก {b.sum()})", key(A, a) < key(B, b))
    lv = {}; cc = ctx["c"]; tab = V.table(ctx); dup = 0
    for j, q, w in zip(A["j"][a], A["q"][a], A["w"][a]): k = (j, int(np.floor(cc[q] / 10 + 1e-9)) + (w < 0)); dup += k in lv; past = cc[tab[j]["a"]:q]; L = 10 * k[1]; lv[k] = 1; dup += bool(((past[1:] >= L - 1e-6) != (past[:-1] >= L - 1e-6)).any())
    ok("ไม่มีระดับใดซ้ำในวัน และไม่เคยถูกข้ามก่อนสัญญาณ", dup == 0)
    same = inject(ctx, 0.); ok("ใส่ผล 0 = ราคาเดิม", all(np.array_equal(same[k], ctx[k]) for k in ctx)); y = inject(ctx, .5); Y = assemble(y, tk); m = Y["kind"] == 0; j, q = Y["j"][m], Y["q"][m]; e = q + 1; z = np.minimum(e + 120, len(cc) - 1); R0 = np.array([x["R"] for x in tab])[j]; alone = np.array([((np.abs(q - u) <= 121) & (j == k)).sum() == 1 for u, k in zip(q, j)]) & (ctx["tmin"][z] - ctx["tmin"][e] == 120) & (ctx["tmin"][e] % 1440 <= 1199); mv = Y["w"][m] * ((y["o"][z] - y["o"][e]) - (ctx["o"][z] - ctx["o"][e])) / R0
    ok(f"ใส่ผล 0.5 R: ไม้ที่ไม่มีไม้อื่นซ้อน ({alone.sum()}) ราคา 120 นาทีหลังเข้าไหลตามทิศ 0.5 × R เดิมทุกไม้ · ก่อนเข้าไม้แรกไม่เปลี่ยน", alone.sum() >= 50 and np.allclose(mv[alone], .5) and np.array_equal(y["o"][:e[0] + 1], ctx["o"][:e[0] + 1]))
    j = V.scene(np.random.default_rng(8), "jump", 60); q = np.array(list(ticks(j).values())); ok("tick แรกของฉาก jump: 118→30, 80→130", (q[j["sp"] == 118] == 30).all() and (q[j["sp"] == 80] == 130).all() and (q[j["sp"] == 30] == 30).all())
    print(f"[ev2] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    m, f = (a[1] if len(a) > 1 else ""), a[2:]
    if m == "--selftest": return selftest()
    if m == "world" and len(f) == 4 and f[3] in SCEN: world(f[0], int(f[1]), int(f[2]), f[3]); return 0
    if m == "sum" and f: return total(f)
    if m == "build" and len(f) == 2: return build(*f)
    if m == "power" and len(f) >= 2: power(f[0], f[1:]); return 0
    if m == "test" and len(f) == 1:
        if freeze_line(f[0]) not in open(os.path.join(HERE, "..", "Plan", CARD), encoding="utf-8").read().splitlines(): print("STOP ไม่มีบรรทัด EV2-FREEZE ของ code + npz ชุดนี้ใน card"); return 2
        try: out = open(os.path.join(os.path.dirname(os.path.abspath(f[0])), "ev2_test_result.txt"), "x", encoding="utf-8")
        except FileExistsError: print("STOP เคยรันแล้ว: มีไฟล์ผลอยู่"); return 2
        keep = sys.stdout; sys.stdout = out
        try: test(f[0])
        finally: sys.stdout = keep; out.close()
        print(open(out.name, encoding="utf-8").read()); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
