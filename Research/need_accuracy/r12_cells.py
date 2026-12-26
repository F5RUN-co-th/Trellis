#!/usr/bin/env python3
"""r12_cells — แผน r12 (กติกาตรึงที่ commit d304607): ก อดีตที่คล้ายกัน 4 ช่อง · ข เรียนทองกับค่าเงิน 2 ช่อง · ค สูตรกลายพันธุ์ 2 ช่อง
usage: r12_cells.py --selftest [unit|run] | time | power <ก|ข|ค> <จำนวนโลก> <seed> | blind <M1> <fx.npz> | fa <M1> <fx.npz> <จำนวนโลก> <seed>     ไม่มีคำสั่งเปิดทิศจริงในไฟล์นี้
blind และ fa สุ่มเครื่องหมายผลทั้งวันพร้อมกันทุกตลาดก่อนเรียน จึงไม่เห็นทิศจริง · power ใช้ราคาสุ่ม 9 ปี
ตัดสินใจทุก M15 ปิด ใช้ close ที่ปิดแล้วเท่านั้น · V = ความผันผวนต่อนาทีของ 1,440 แท่งล่าสุด · เส้น 5% จาก 60 วันก่อนหน้า (in2_combo.strong)
ก: คลังของวันที่ d = ทุกแถวตั้งแต่วันซื้อขายที่ d−2 ลงไป (รู้ผลแล้วเกินหนึ่งวันแน่นอน) · แถวในคลังต้องมีผลทั้งสองเวลาถือ
ค รายละเอียด: ประชากรแรก = สุ่มความลึก 1–4 แบบสุ่มหยุด (โอกาสเป็นใบ 0.3 ยกเว้นราก) · ใบเป็นค่าคงที่ 0.15 · ความลึก = จำนวนชั้นของเครื่องหมาย
   ผสม = แทนกิ่งสุ่มของพ่อด้วยกิ่งสุ่มของแม่ เกินความลึก 4 ใช้พ่อเดิม · กลายพันธุ์ = แทนกิ่งสุ่มด้วยต้นใหม่ลึกไม่เกิน 2 · คะแนนเสมอเลือกสูตรสั้นกว่า · seed ต่อเวลาถือและปี"""
import contextlib, hashlib, io, os, sys, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Scripts"))
import in1_path as Q, in2_combo as C
DAY, HOLDS, WINS, TOP, BACK, NPT, WARM, KMIN, KPART, SPAN = 1440, (15, 60), (60, 240), .05, C.BACK, 12, 180, 50, .2, 1.2
STEPS, VOLS, SEED = (5, 15, 30, 60, 120, 240), (15, 60, 240), 20261227
POP, GEN, DEEP, TOUR, NSEL, PEN = int(os.environ.get("R12_POP", "300")), 20, 4, 5, 20, .002
LEN = 2317                                                                                         # จำนวนวันของโลกสุ่ม = ข้อมูลจริง 9 ปี
LINE = {15: .175, 60: .208}                                                                        # ขนาดผลที่ฝังใน power (แผน §2)


# ---------- ข้อมูลร่วม ----------
def market(t, c, dec, r=None):
    """ค่าที่รู้ ณ เวลาตัดสินใจจาก log close · r = {ถือ: ผล} ของทอง · ไม่ให้ = คิดจาก close ถึง close (ค่าเงิน)"""
    d = np.r_[0., np.diff(c)]; s2, s1 = np.cumsum(np.r_[0., d * d]), np.cumsum(np.r_[0., np.abs(d)]); k = np.searchsorted(t, dec) - 1; live = (k >= DAY) & (dec - t[np.maximum(k, 0)] <= Q.SLACK)
    M = dict(t=t, c=c, d=d, s1=s1, s2=s2, dec=dec, k=k, day=dec // DAY, V=np.full(len(dec), np.nan)); M["V"][live] = np.sqrt((s2[k[live] + 1] - s2[k[live] + 1 - DAY]) / DAY); M["V"][M["V"] <= 0] = np.nan
    M["yr"] = M["day"].astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970; M["days"] = np.unique(t // DAY); M["dd"] = np.searchsorted(M["days"], M["day"]).clip(0, len(M["days"]) - 1); M["r"] = r or {}
    for h in HOLDS if r is None else ():
        j = np.searchsorted(t, dec + h) - 1; g = live & (dec + h - t[j] <= Q.SLACK) & ((dec + h - 1) // DAY == dec // DAY); M["r"][h] = np.where(g, c[j] - c[np.maximum(k, 0)], np.nan)
    return M


def full(M, w):
    """หน้าต่าง w แท่งครบและครอบเวลาไม่เกิน 1.2w นาที"""
    k = M["k"]; return np.isfinite(M["V"]) & (k >= w) & (M["t"][np.maximum(k, 0)] - M["t"][np.maximum(k - w, 0)] <= SPAN * w)


def step(M, w): k = M["k"]; return np.where(full(M, w), M["c"][np.maximum(k, 0)] - M["c"][np.maximum(k - w, 0)], np.nan)


def vol(M, w): k = np.maximum(M["k"], w); return np.where(full(M, w), np.sqrt((M["s2"][k + 1] - M["s2"][k + 1 - w]) / w), np.nan)


def gold(t, P):
    dec = Q.bars(t, P, 15)[0]; F = {h: Q.fills(t, P[0], dec, h) for h in HOLDS}; M = market(t, np.log(P[3]), dec, {h: F[h][2] for h in HOLDS}); M["F"] = F; return M


def flipped(M, sign, base):
    """ผลทั้งวันกลับเครื่องหมายพร้อมกันทุกตลาด · sign เรียงตามวันปฏิทินตั้งแต่ base"""
    N = dict(M); f = sign[M["day"] - base]; N["r"] = {h: v * f for h, v in M["r"].items()}; return N


def pick(M, h, s, use, first, top=TOP):
    """แถวที่ |คะแนน| แรงสุดเทียบ 60 วันก่อน ตั้งแต่วันลำดับ first"""
    w = np.zeros(len(s), bool); I = np.flatnonzero(use); w[I] = C.strong(s[I], M["dd"][I], first, top); return w


# ---------- ก อดีตที่คล้ายกัน ----------
def paths(M, w):
    """→ (แถว × 12 จุด) ทางเดินสะสมหันให้จุดท้ายเป็นบวก ÷ (V√w), ทิศ"""
    ok, k = full(M, w), M["k"]; Z = np.full((len(k), NPT), np.nan, np.float32); I = np.flatnonzero(ok); J = k[I, None] - w + w // NPT * np.arange(1, NPT + 1); Z[I] = (M["c"][J] - M["c"][k[I] - w][:, None]) / (M["V"][I] * w ** .5)[:, None]
    way = np.nan_to_num(np.sign(np.round(Z[:, -1], 6))); return Z * way[:, None], way


def analog(M, w, Y):
    """คะแนนมีทิศของทุกแถวต่อทุกชุดผล Y (แถว × ชุด · ผลดิบ เรียงถือ 15, 60 สลับกันต่อโลก) · เพื่อนบ้านหาครั้งเดียว"""
    Z, way = paths(M, w); have = np.isfinite(M["r"][15]) & np.isfinite(M["r"][60]); ask = way != 0; dd = M["dd"]; lib = np.flatnonzero(ask & have); rows_ = np.flatnonzero(ask); dl = dd[lib]; days, n = np.unique(dl, return_counts=True); m = int(n.max()); pos = np.arange(len(lib)) - np.repeat(np.r_[0, np.cumsum(n)[:-1]], n)
    slot = np.full((len(days), m), -1); slot[np.repeat(np.arange(len(days)), n), pos] = lib; L = np.where(slot[..., None] >= 0, np.nan_to_num(Z)[slot], 0).astype(np.float32).reshape(-1, NPT); q2 = np.where(slot >= 0, (L ** 2).sum(1).reshape(slot.shape), np.inf).astype(np.float32).ravel()
    G = np.nan_to_num(Y * (way / np.nan_to_num(M["V"], nan=1.))[:, None]).astype(np.float32); out = np.zeros(Y.shape, np.float32)
    for x in np.unique(dd[rows_]):                                                                 # แถวที่ตัดสินใจไม่ต้องรู้ว่าจะมีผลหรือไม่ · คลังเท่านั้นที่ต้องมีผลครบ
        nl = int(np.searchsorted(days, x - 2, "right"))
        if nl < WARM: continue
        q = rows_[dd[rows_] == x]; D = q2[None, :nl * m] - 2 * Z[q] @ L[:nl * m].T; D = D.reshape(len(q), nl, m); b = D.argmin(2); v = np.take_along_axis(D, b[..., None], 2)[..., 0]; K = max(KMIN, int(KPART * nl)); near = np.argpartition(v, K - 1, axis=1)[:, :K]; rows = slot[near, np.take_along_axis(b, near, 1)]
        g = G[rows]; mu, sd = g.mean(1), g.std(1); out[q] = np.where(sd > 0, mu / np.where(sd > 0, sd, 1) * K ** .5, 0) * way[q][:, None]
    return out, ask


# ---------- ข เรียนหลายตลาด ----------
def shape(M, part=20000):
    """15 ตัวแปรจาก close หันตามทิศ 15 นาที: ผันผวน เรียบ ก้าวใหญ่ ท้าย ระยะ × หน้าต่าง 15 60 240 (ขาด = ค่าว่าง)"""
    way = np.nan_to_num(np.sign(np.round(step(M, 15), 12))); X = []
    for w in (15, 60, 240):
        ok = np.flatnonzero(full(M, w)); F = np.full((len(M["k"]), 5), np.nan, np.float32); V = M["V"]
        for i in range(0, len(ok), part):
            q = ok[i:i + part]; R = M["d"][M["k"][q][:, None] - w + 1 + np.arange(w)]; A = np.abs(R); tot = A.sum(1); tot = np.where(tot > 0, tot, np.nan); net = R.sum(1); rv = np.sqrt((R * R).mean(1)); b = R[np.arange(len(q)), A.argmax(1)]
            F[q] = np.stack([np.log(np.where(rv > 0, rv, np.nan) / V[q]), np.abs(net) / tot, b * way[q] / tot, R[:, -(w // 3):].sum(1) * way[q] / tot, net * way[q] / (V[q] * w ** .5)], 1)
        X.append(F)
    X = np.concatenate(X, 1); return X, way, np.isfinite(X[:, :5]).all(1) & (way != 0)


def pooled(Ms, B, h):
    """→ คะแนนมีทิศของทองจาก (โมเดลรวม, โมเดลทองล้วน) เรียนปีก่อนหน้าเท่านั้น · Ms[0] = ทอง"""
    import lightgbm as lgb; T = []
    for M, (X, way, ok) in zip(Ms, B): i = np.flatnonzero(ok & np.isfinite(M["r"][h])); T.append((i, X[i], np.clip(M["r"][h][i] * way[i] / (M["V"][i] * h ** .5), -5, 5).astype(np.float32), M["yr"][i]))
    M, i, X, yr = Ms[0], T[0][0], T[0][1], T[0][3]; out = []
    for group in (T, T[:1]):
        S = {}
        for y in np.unique(yr)[1:]:
            q = [g[3] < y for g in group]; n = np.array([a.sum() for a in q]); assert (n > 0).all(), n; wt = np.concatenate([np.full(a, n.sum() / len(n) / a) for a in n]).astype(np.float32)
            b = lgb.train(C.LGB, lgb.Dataset(np.concatenate([g[1][a] for g, a in zip(group, q)]), np.concatenate([g[2][a] for g, a in zip(group, q)]), weight=wt, params=dict(max_bin=63, verbose=-1)), C.ROUNDS); first = M["dd"][i[yr == y][0]]; te = (yr == y) | ((yr < y) & (M["dd"][i] >= first - BACK)); S[int(y)] = (i[te], b.predict(X[te], num_threads=1) * B[0][1][i[te]], int(first))
        out.append(S)
    return out


# ---------- ค สูตรกลายพันธุ์ ----------
LEAF = [f"s{w}" for w in STEPS] + [f"v{w}" for w in VOLS]; OP = {"+": 2, "-": 2, "*": 2, "/": 2, "max": 2, "min": 2, "abs": 1}; NAMES = list(OP)


def leaves(M):
    """→ (9 × 2n) ครึ่งหลัง = ราคากลับด้าน, แถวที่ครบทุกหน้าต่าง"""
    s = np.stack([step(M, w) / (M["V"] * w ** .5) for w in STEPS]); v = np.stack([vol(M, w) / M["V"] for w in VOLS]); ok = np.isfinite(s).all(0) & np.isfinite(v).all(0); return np.concatenate([np.concatenate([s, v]), np.concatenate([-s, v])], 1).astype(np.float32), ok


def rnd(g, deep, root=True):
    if deep == 0 or (not root and g.random() < .3): return round(float(g.uniform(-2, 2)), 2) if g.random() < .15 else int(g.integers(len(LEAF)))
    o = NAMES[g.integers(len(NAMES))]; return (o,) + tuple(rnd(g, deep - 1, False) for _ in range(OP[o]))


deep = lambda e: 1 + max(map(deep, e[1:])) if isinstance(e, tuple) else 0
size = lambda e: 1 + sum(map(size, e[1:])) if isinstance(e, tuple) else 1
spots = lambda e, p=(): [p] + [q for i, a in enumerate(e[1:], 1) for q in spots(a, p + (i,))] if isinstance(e, tuple) else [p]


def at(e, p): return at(e[p[0]], p[1:]) if p else e


def put(e, p, b): return e[:p[0]] + (put(e[p[0]], p[1:], b),) + e[p[0] + 1:] if p else b


def value(e, A):
    if isinstance(e, tuple):
        x = [value(a, A) for a in e[1:]]; o = e[0]
        if o == "/": small = np.abs(x[1]) < .001; return np.where(small, np.float32(1), x[0] / np.where(small, np.float32(1), x[1]))
        return x[0] + x[1] if o == "+" else x[0] - x[1] if o == "-" else x[0] * x[1] if o == "*" else np.maximum(*x) if o == "max" else np.minimum(*x) if o == "min" else np.abs(x[0])
    return A[e] if isinstance(e, int) else np.float32(e)


def score(e, A): n = A.shape[1] // 2; v = np.broadcast_to(value(e, A), (2 * n,)); s = (v[:n] - v[n:]) / 2; return np.where(np.isfinite(s) & (np.abs(s) > 1e-6), s, 0)


def say(e): return f"{e[0]}({', '.join(map(say, e[1:]))})" if isinstance(e, tuple) else LEAF[e] if isinstance(e, int) else str(e)


def evolve(A, r, a, z, g):
    """→ 20 สูตรดีสุดที่ให้ไม้ต่างกัน · ทุกอย่างอยู่ในช่วงเรียนแล้ว"""
    seen = {}

    def fit(e):
        key = say(e)                                                                               # Python ถือว่าใบหมายเลข 1 เท่ากับค่าคงที่ 1.0 จึงจำด้วยข้อความ
        if key in seen: return seen[key]
        s = score(e, A); m = np.abs(s); out = (-9., -size(e), b"")
        if m.max() > 0 and m.min() < m.max(): w = (m >= np.quantile(m, 1 - TOP)) & (s != 0); k = Q.take(a, z, w); y = r[k]; q = np.sign(s[k]); out = (float((q * y).mean() / np.sqrt((y ** 2).mean())) - PEN * size(e), -size(e), np.packbits(k).tobytes() + q.astype(np.int8).tobytes())
        seen[key] = out + (e,); return seen[key]
    pop = [rnd(g, int(g.integers(1, DEEP + 1))) for _ in range(POP)]
    for _ in range(GEN):
        F = [fit(e)[:2] for e in pop]; o = sorted(range(POP), key=lambda i: F[i], reverse=True); new = [pop[i] for i in o[:max(1, POP // 20)]]; choose = lambda: pop[max(g.integers(0, POP, TOUR), key=lambda i: F[i])]
        while len(new) < POP:
            e = choose(); p = spots(e); p = p[g.integers(len(p))]; mix = g.random() < .7 / .95
            if mix: f = choose(); q = spots(f); c = put(e, p, at(f, q[g.integers(len(q))]))
            else: c = put(e, p, rnd(g, int(g.integers(0, 3))))
            new.append(c if deep(c) <= DEEP else e)
        pop = new
    [fit(e) for e in pop]; best, had = [], set()
    for x in sorted(seen.values(), key=lambda x: x[:2], reverse=True):
        if x[0] > -9 and x[2] not in had: had.add(x[2]); best.append(x[3])
        if len(best) == NSEL: break
    return best


def choose(res, always=False):
    """ผลปีคัด (g, สุทธิหลังต้นทุน, สูตร) → g สูงสุดในสูตรที่กำไรหลังต้นทุน · ไม่มี = ไม่เทรด · always = ไม่ใช้กฎกำไร"""
    return max((x for x in res if always or x[1] > 0), key=lambda x: x[0], default=None)


def formula(M, A, ok, h, always=False, log=None):
    """→ {ปี: (แถว, คะแนน, วันแรก)} ของสูตรกลายพันธุ์ และของเส้นตรงบนใบชุดเดียวกัน"""
    a, z, _ = M["F"][h]; r = M["r"][h]; I = np.flatnonzero(ok & np.isfinite(r)); yr, dd = M["yr"][I], M["dd"][I]; n = len(ok); E, R = {}, {}; B = np.concatenate([A[:, I], A[:, I + n]], 1); X = A[:, I].T; Xm = A[:, I + n].T; w = np.clip(r[I] / (M["V"][I] * h ** .5), -5, 5).astype(np.float32)
    for y in np.unique(yr)[2:]:
        tr = yr <= y - 2; g = np.random.default_rng([SEED, h, int(y)]); J = np.flatnonzero(tr); top = evolve(np.concatenate([B[:, J], B[:, J + len(I)]], 1), r[I[J]], a[I[J]], z[I[J]], g); res = []
        for e in top:
            s = score(e, B); f = dd[yr == y - 1][0]; te = (yr <= y - 1) & (dd >= f - BACK); k = np.zeros(len(I), bool); k[te] = C.strong(s[te], dd[te], f, TOP); k = Q.take(a[I], z[I], k)
            if k.any(): v = r[I[k]]; sd = np.sqrt((v ** 2).mean()); m = (np.sign(s[k]) * v).mean(); res.append((m / sd, m * C.PRICE - C.COST, e))
        first = dd[yr == y][0]; te = np.flatnonzero((yr == y) | ((yr < y) & (dd >= first - BACK))); q = choose(res, always)
        if log is not None: log.append((h, int(y), choose(res) is not None, say(q[2]) if q else "-", tuple(map(say, top))))
        if q: E[int(y)] = (I[te], score(q[2], B)[te], int(first))
        T = np.flatnonzero(yr < y); m0, s0 = X[T].mean(0), X[T].std(0) + 1e-6; Z = (X[T] - m0) / s0; b = np.linalg.solve(Z.T.astype(float) @ Z + C.RIDGE * len(Z) * np.eye(Z.shape[1]), Z.T.astype(float) @ w[T]) / s0; R[int(y)] = (I[te], (X[te] - Xm[te]) @ b / 2, int(first))
    return E, R


# ---------- ช่องและคำตัดสิน ----------
def trades(M, h, S, top=TOP, weak=False):
    """คะแนนรายปี → ไม้ · weak = 20% ที่ความแรงต่ำสุด"""
    a, z, _ = M["F"][h]; r = M["r"][h]; want, side = np.zeros(len(r), bool), np.zeros(len(r))
    for y, (i, s, first) in S.items():
        v = np.where(s != 0, 1 / np.where(s != 0, s, 1), 0) if weak else s; k = C.strong(v, M["dd"][i], first, .2 if weak else top); j = i[k]; assert (M["yr"][j] == y).all(); want[j] = True; side[j] = np.sign(s[k])
    k = Q.take(a, z, want); assert (a[k] >= M["dec"][k]).all() and (z[k] > a[k]).all(); s = side[k]; return dict(sig=(a[want], z[want], side[want].astype(int), h), a=a[k], z=z[k], s=s, g=s * r[k], u=s * r[k] / (M["V"][k] * h ** .5), day=M["day"][k], yr=M["yr"][k], row=np.flatnonzero(k))


def cells(Ms, parts="กขค", always=False, log=None, memo=None):
    """→ {ช่อง: ไม้}, {ช่อง: ไม้ของเส้นเทียบ}"""
    M = Ms[0]; got, ref = {}, {}; Y = np.stack([M["r"][h] for h in HOLDS], 1)
    if "ก" in parts:
        for w in WINS:
            s, use = memo[w] if memo else analog(M, w, Y)
            for j, h in enumerate(HOLDS):
                i = np.flatnonzero(use & np.isfinite(M["r"][h])); f = M["dd"][i[M["yr"][i] == M["yr"][i[0]] + 1][0]]; assert len(np.unique(M["dd"][i[(s[i, j] != 0) & (M["dd"][i] < f)]])) >= BACK, "คลังไม่พอตั้งเส้น 60 วันก่อนปีแรกที่วัด"
                S = {}
                for y in np.unique(M["yr"][i])[1:]: first = M["dd"][i[M["yr"][i] == y][0]]; q = i[(M["yr"][i] == y) | ((M["yr"][i] < y) & (M["dd"][i] >= first - BACK))]; S[int(y)] = (q, s[q, j].astype(float), int(first))
                n = f"ก ทางเดิน {w} ถือ {h}"; got[n] = trades(M, h, S); ref[n] = trades(M, h, S, weak=True)
    if "ข" in parts:
        B = [shape(m) for m in Ms]
        for h in HOLDS: S, S0 = pooled(Ms, B, h); n = f"ข รวมตลาด ถือ {h}"; got[n], ref[n] = trades(M, h, S), trades(M, h, S0)
    if "ค" in parts:
        A, ok = leaves(M)
        for h in HOLDS: E, R = formula(M, A, ok, h, always, log); n = f"ค สูตร ถือ {h}"; got[n], ref[n] = trades(M, h, E), trades(M, h, {y: v for y, v in R.items() if y in E})
    return got, ref


found = lambda p, g: (np.asarray(p) <= .05) & (np.nan_to_num(g) > 0)                               # มีสัญญาณ = p ผ่านและฝั่งบวกเท่านั้น (เกณฑ์ IN-2)


def judge(M, got, rng):
    """ทุกช่องเรียนฝั่งมาแล้ว ฝั่งลบจึงไม่มีสิทธิ์ผ่าน (verdict ของ IN-1 ถือชื่อขึ้นต้น "ค" ว่าสวนได้ จึงไม่ส่งชื่อช่องให้) → จำนวนไม้, ความแกว่ง, g, se, ค่าวิกฤต, p, เส้นรอด, คำตัดสิน · ช่องไม่มีไม้ตัดก่อนคิดค่าวิกฤต"""
    names = list(got); N = np.array([len(x["g"]) for x in got.values()]); ok = N > 0; m = len(names); g, se, p, need = (np.full(m, np.nan) for _ in range(4)); p[:] = 1.; S = np.array([np.sqrt((x["g"] ** 2).mean()) if len(x["g"]) else np.nan for x in got.values()]); crit = np.nan; V = [("ยังบอกไม่ได้ (ไม่มีไม้)", 0)] * m
    if ok.any():
        D = np.stack([np.bincount(np.searchsorted(M["days"], x["day"]), x["g"], len(M["days"])) for x, k in zip(got.values(), ok) if k], 1); g[ok], se[ok], crit, p[ok] = Q.judge(D, N[ok], S[ok], rng); yrs = (M["t"][-1] - M["t"][0]) / DAY / 365.25 - np.array([2. if n[0] == "ค" else 1. for n in names]); need[ok] = C.live(N[ok], S[ok], yrs[ok])[0]
        for i in np.flatnonzero(ok): V[i] = Q.verdict("เรียนฝั่งแล้ว", g[i], crit * se[i], need[i], p[i])
    return N, S, g, se, crit, p, need, V


def more(x, y):
    """x มากกว่า y ไหม: ผลต่อไม้ ÷ (V√ถือ) · ขอบ 95% ทางเดียวรายวัน"""
    if not len(x["u"]) or not len(y["u"]): return "ยังบอกไม่ได้", np.nan, np.nan
    lo = min(x["day"].min(), y["day"].min()); n = max(x["day"].max(), y["day"].max()) - lo + 1; E = []
    for v in (x, y): s, c = np.bincount(v["day"] - lo, v["u"], n), np.bincount(v["day"] - lo, minlength=n); m = s.sum() / c.sum(); E.append((m, (s - m * c) / c.sum()))
    d, h = E[0][0] - E[1][0], 1.645 * np.sqrt(((E[0][1] - E[1][1]) ** 2).sum()); return "รอด" if d > h else "หักล้าง" if d < -h else "ยังบอกไม่ได้", d, h


def cause(M, x, w):
    """ผลรวมของไม้สวน − ไม้ตามก้าว w นาทีล่าสุด"""
    f = -np.sign(np.nan_to_num(step(M, w)))[x["row"]] * x["s"]; v = np.bincount(x["day"] - x["day"].min(), x["u"] * f) if len(f) else np.zeros(1); h = 1.645 * np.sqrt((v ** 2).sum()); return "สวน" if v.sum() > h else "ตาม" if v.sum() < -h else "ยังบอกไม่ได้", v.sum(), h, float((f > 0).mean()) if len(f) else np.nan


# ---------- โลกสุ่มและผลที่ฝัง ----------
def code_sha(): return hashlib.sha256(b"".join(open(f, "rb").read().replace(b"\r\n", b"\n") for f in [os.path.join(os.path.dirname(os.path.abspath(__file__)), x) for x in ("r12_cells.py", "r11_cells.py")] + [os.path.join(Q.HERE, x) for x in C.FILES])).hexdigest()


def head(name, seed): print(f"{name} · code {code_sha()} · ประชากร {POP} รุ่น {GEN} · seed {seed}", flush=True)


def world(rng, days=None):
    import r11_cells as R; days = days or LEN; t, P = R.world(rng, days); G = gold(t, P); Ms = [G]
    for _ in range(2): u, q = R.world(rng, days); Ms.append(market(u, np.log(q[3]), np.unique(u // 15 * 15) + 15))
    return Ms


rank = lambda x, ok: np.where(ok, np.searchsorted(np.sort(x[ok]), np.nan_to_num(x)) / max(1, ok.sum()), np.nan)


def plant(M, part, rng, w=60):
    """ฝั่งที่ฝังใน 5% ของแถว (0 = ไม่ฝัง)"""
    if part == "ก":
        Z, way = paths(M, w); ok = np.flatnonzero(way != 0); T = Z[rng.choice(ok, 2, replace=False)]; D = ((Z[:, None] - T[None]) ** 2).sum(2); s = np.zeros(len(Z))
        for j, f in ((0, 1), (1, -1)): s[(D[:, j] <= np.nanquantile(D[ok, j], .025)) & (D[:, j] <= D[:, 1 - j])] = f
        return s * way
    if part == "ข":
        X, way, ok = shape(M); ok = ok & np.isfinite(X[:, 5:7]).all(1); a, b = rank(X[:, 5], ok), rank(X[:, 6], ok); lo, hi = np.fmin(a, b), np.fmax(a, b); return np.where(ok & (lo >= np.nanquantile(lo, .975)), way, np.where(ok & (hi <= np.nanquantile(hi, .025)), -way, 0))
    x = np.nan_to_num(step(M, 15) / M["V"]); v = np.nan_to_num(np.abs(x) * vol(M, 60) / M["V"]); return np.where(v >= np.quantile(v[v > 0], .95), -np.sign(x), 0)


def sow(M, side, k=1.):
    N = dict(M); N["r"] = {h: v + k * LINE[h] * side * np.sqrt(np.nanmean(v[side != 0] ** 2)) for h, v in M["r"].items()}; return N


def power(part, n, seed):
    hit = 0; head(f"power {part} ราคาสุ่ม {LEN} วัน", seed)
    for k in range(n):
        t0 = time.time(); rng = np.random.default_rng([seed, k]); Ms = world(rng); w = WINS[k % 2]; Ms = [sow(M, plant(M, part, rng, w)) for M in (Ms if part == "ข" else Ms[:1])] + (Ms[1:] if part != "ข" else []); log = []; got, ref = cells(Ms, part, log=log); N, S, g, se, crit, p, need, V = judge(Ms[0], got, rng); p8 = np.minimum(1, p * 8 / len(got)); see = bool(found(p8, g).any()); hit += see
        print(f"โลก {k} ฝัง {part}" + (f" ทางเดิน {w}" if part == "ก" else "") + f": {'เห็น' if see else 'ไม่เห็น'} · " + " · ".join(f"{c}: {N[i]} ไม้ g {g[i]:+.3f} (ฝัง {LINE[x['sig'][3]]}) p×8 {p8[i]:.4f} {'ถึงเส้น' if V[i][0].startswith('ผ่าน') else ''} เส้นเทียบ g {ref[c]['g'].mean() / max(1e-12, np.sqrt((ref[c]['g'] ** 2).mean())) if len(ref[c]['g']) else np.nan:+.3f} {more(x, ref[c])[0]}" + (f" เหตุ {cause(Ms[0], x, x['sig'][3])[0]}" if part == "ค" else "") for i, (c, x) in enumerate(got.items())) + f" · {time.time() - t0:.0f} วินาที", flush=True)
        for x in log if part == "ค" and k < 2 else (): print("   ", x[:4])
    print(f"สรุป {part}: เห็น {hit}/{n}")


# ---------- ข้อมูลจริงแบบไม่เห็นทิศ ----------
def load(folder, fx):
    t, B = Q.load(folder); P = C.mid(folder, t, B); F = np.load(fx); Ms = [gold(t, P)]; end = t[-1]
    for s in ("EURUSD", "USDJPY"): u, c = F[s + "_t"], F[s + "_p"]; k = (u >= t[0]) & (u <= end); assert k.sum() > 2e6 and (np.diff(u[k]) > 0).all(), (s, k.sum()); Ms.append(market(u[k], c[k], np.unique(u[k] // 15 * 15) + 15))
    return t, B, P, Ms


def signs(Ms, rng): lo = min(M["day"].min() for M in Ms); return rng.integers(0, 2, max(M["day"].max() for M in Ms) - lo + 1) * 2 - 1, lo


def blind(folder, fx):
    head("[SIM-SEARCH 2012–2020] blind", SEED); import r11_cells as R, in1_system as Y; t, B, P, Ms = load(folder, fx); rng = np.random.default_rng(SEED); f, lo = signs(Ms, rng); log = []; M = Ms[0]; X = [flipped(m, f, lo) for m in Ms]; got, _ = cells(X, always=True, log=log); N, S, g, se, crit, p, need, V = judge(M, got, rng); mde = (crit + Q.Z80) * se; W = R.wide(t, P[0] - B[0], got); print(f"[SIM-SEARCH 2012–2020] blind · วัน {len(M['days'])} · ช่อง {len(got)} · ค่าวิกฤต {crit:.2f} · จับได้ไม่เกินเส้นรอด {(mde <= need).sum()} ช่อง")
    for i, (n, x) in enumerate(got.items()): h = x["sig"][3]; cap = np.mean(Y.K * M["V"][x["row"]] * h ** .5 * C.PRICE > Y.CAP); can = np.isin(M["yr"], x["yr"]) & np.isfinite(M["V"]) & np.isfinite(M["r"][h]); print(f"{n} · เข้าเกณฑ์แรงสุด {len(x['sig'][0]) / max(1, can.sum()):.1%} ของเวลาตัดสินใจ · {N[i]} ไม้ ใน {len(np.unique(x['day']))} วัน · แกว่ง {S[i] * 1e4:.1f} bp · เส้นรอด {need[i]:.3f} · จับได้ {mde[i]:.3f} · spread ตอนเข้า {W[n]:.2f} เท่า · stop ชนเพดาน {cap:.0%} · ชั่วโมงที่เข้า " + " ".join(f"{a}:{b}" for a, b in zip(*np.unique(x["a"] // 60 % 24, return_counts=True))))
    print("กฎไม่เทรดของ ค (ผลสุ่มเครื่องหมาย): เทรด " + " ".join(f"ถือ {h} {sum(x[2] for x in log if x[0] == h)}/7 ปี" for h in HOLDS))
    hr = M["dec"] // 60 % 24
    for s, m in zip(("EURUSD", "USDJPY"), Ms[1:]): j = np.isin(M["dec"], m["dec"][np.isfinite(m["V"]) & np.isfinite(m["r"][15])]); u = np.isfinite(M["V"]) & np.isfinite(M["r"][15]); print(f"{s} มีครบเมื่อทองมี: " + " ".join(f"{a}:{j[u & (hr == a)].mean():.0%}" for a in np.unique(hr[u])))


def fa(folder, fx, n, seed):
    head("[SIM-SEARCH 2012–2020] fa", seed); _, _, _, Ms = load(folder, fx); M = Ms[0]; R = [np.random.default_rng([seed, k]) for k in range(n)]; F = [signs(Ms, r) for r in R]; Y = np.concatenate([np.stack([M["r"][h] * f[M["day"] - lo] for h in HOLDS], 1) for f, lo in F], 1); A = {w: analog(M, w, Y) for w in WINS}; hit = 0
    for k in range(n): t0 = time.time(); X = [flipped(m, *F[k]) for m in Ms]; got, _ = cells(X, memo={w: (s[:, 2 * k:2 * k + 2], u) for w, (s, u) in A.items()}); N, S, g, se, crit, p, need, V = judge(M, got, R[k]); bad = [c for c, q in zip(got, found(p, g)) if q]; hit += bool(bad); print(f"โลก {k}: p ต่ำสุด {p.min():.4f} · ไม้ {N.tolist()} · {bad} · {time.time() - t0:.0f} วินาที", flush=True)
    print(f"สรุป สัญญาณปลอม {hit}/{n}")


# ---------- selftest ----------
def mirror(M): N = dict(M); N["c"], N["d"] = -M["c"], -M["d"]; N["r"] = {h: -v for h, v in M["r"].items()}; return N


def cut(t, c, dec, T): k = t < T; return market(t[k], c[k], dec[dec <= T])


def direct(M, i):
    """ตัวแปรของ ข และ ค ที่แถว i จากนิยามในแผน ไม่ใช้ code ส่วนอื่น"""
    c = M["c"][M["t"] < M["dec"][i]]; V = np.sqrt((np.diff(c[-DAY - 1:]) ** 2).mean()); way = np.sign(c[-1] - c[-16]); x = []
    for w in (15, 60, 240): r = np.diff(c[-w - 1:]); tot = np.abs(r).sum(); x += [np.log(np.sqrt((r ** 2).mean()) / V), abs(r.sum()) / tot, r[np.abs(r).argmax()] * way / tot, r[-(w // 3):].sum() * way / tot, r.sum() * way / V / w ** .5]
    return x, [(c[-1] - c[-1 - w]) / V / w ** .5 for w in STEPS] + [np.sqrt((np.diff(c[-w - 1:]) ** 2).mean()) / V for w in VOLS]


def runs():
    """เรียก power blind fa จนจบบนราคาสุ่มสั้นและประชากรเล็ก · load ถูกแทนด้วยราคาสุ่ม"""
    global POP, GEN, LEN, load
    import r11_cells as R; keep = POP, GEN, LEN, load; POP, GEN, LEN = 30, 3, 800; rng = np.random.default_rng(11); Ms = world(rng); t, P = R.world(np.random.default_rng(11), LEN); assert np.array_equal(t, Ms[0]["t"]); B = P - np.array([[.1]] * 4 + [[0]]); load = lambda *a: (t, B, P, Ms)

    def say_all(f):
        h = io.StringIO()
        with contextlib.redirect_stdout(h): f()
        print(h.getvalue()[-900:], flush=True); return h.getvalue()
    for part in "กขค": o = say_all(lambda: power(part, 1, 1)); assert f"สรุป {part}: เห็น" in o and code_sha() in o, o
    o = say_all(lambda: blind("", "")); assert o.count("จับได้ ") == 8 and " g " not in o and "p ต่ำสุด" not in o and "EURUSD มีครบ" in o, o
    o = say_all(lambda: fa("", "", 2, 1)); assert o.count("p ต่ำสุด") == 2 and "สรุป สัญญาณปลอม" in o, o
    POP, GEN, LEN, load = keep; print("selftest run PASS"); return 0


def selftest():
    global POP, GEN
    keep = POP, GEN; POP, GEN = 40, 4; t0 = time.time(); ok = lambda n, x: (print(("ผ่าน " if x else "ไม่ผ่าน ") + n + f" · {time.time() - t0:.0f} วินาที", flush=True), x)[1]; good = []
    Ms = world(np.random.default_rng(1), 1100); M = Ms[0]; t, c, dec = M["t"], M["c"], M["dec"]; Y = np.stack([M["r"][h] for h in HOLDS], 1); P0 = np.vstack([np.exp(c)] * 4 + [c * 0 + 1]); j = np.minimum(np.searchsorted(t, dec), len(t) - 1); u = np.isfinite(M["V"]) & (np.searchsorted(t, dec) < len(t)); good.append(ok("V เท่ากับ in2_combo.rv", np.allclose(M["V"][u], C.rv(P0, DAY)[j][u], rtol=1e-6) or np.nanmax(np.abs(M["V"][u] / C.rv(P0, DAY)[j][u] - 1)) < 1e-6))
    S = {w: analog(M, w, Y) for w in WINS}; e, had = [], []; have = np.isfinite(M["r"][15]) & np.isfinite(M["r"][60])
    for w, h, i in [(w, h, i) for w in WINS for h in (0, 1) for i in np.random.default_rng([2, w, h]).choice(np.flatnonzero(S[w][0][:, h] != 0), 4)]:   # คิดตรงทีละแถว
        Z, way = paths(M, w); L = np.flatnonzero((way != 0) & have & (M["dd"] <= M["dd"][i] - 2)); D = ((Z[L] - Z[i]) ** 2).sum(1); B = sorted((D[q].min(), L[q][D[q].argmin()]) for q in (M["dd"][L] == x for x in np.unique(M["dd"][L]))); K = max(KMIN, int(KPART * len(B))); y = [M["r"][HOLDS[h]][b] * way[b] / M["V"][b] for _, b in B[:K]]; e.append(np.mean(y) / np.std(y) * K ** .5 * way[i]); had.append(S[w][0][i, h])
    good.append(ok("ก เพื่อนบ้านตรงกับคิดตรง สองทางเดินสองเวลาถือ", np.allclose(e, had, rtol=2e-2, atol=2e-2))); end = np.isfinite(M["r"][15]) & ~np.isfinite(M["r"][60]); good.append(ok("ก ถือ 15 ตัดสินใจได้แม้ถือ 60 ปิดไม่ทัน", (S[60][0][end, 0] != 0).any()))
    T = int(dec[int(len(dec) * .7)]) + 7; q = cut(t, c, dec, T); i = np.arange(len(q["dec"])); X, X2 = shape(M), shape(q); A, A2 = leaves(M), leaves(q); n = len(dec); good.append(ok("ตัดอนาคตแล้วตัวแปรทุกแนวทางไม่เปลี่ยน", np.allclose(X[0][i], X2[0], equal_nan=True) and np.allclose(A[0][:, i], A2[0][:, :len(i)], equal_nan=True) and np.allclose(paths(M, 240)[0][i], paths(q, 240)[0], equal_nan=True)))
    rows = np.random.default_rng(6).choice(np.flatnonzero(A[1] & X[2] & np.isfinite(X[0]).all(1)), 40); E = [direct(M, i) for i in rows]; good.append(ok("ตัวแปรของ ข และ ค ตรงกับคิดตรง", np.allclose([a for a, _ in E], X[0][rows], atol=1e-4) and np.allclose([b for _, b in E], A[0][:, rows].T, rtol=1e-4, atol=1e-4)))
    y2 = {h: np.where(np.arange(n) >= len(i), M["r"][h] * -7, M["r"][h]) for h in HOLDS}; M2 = dict(M); M2["r"] = y2; s2 = analog(M2, 60, np.stack([y2[h] for h in HOLDS], 1))[0]; last = M["dd"][len(i)]; good.append(ok("ก เปลี่ยนผลหลังวันตัด คะแนนก่อนหน้าไม่เปลี่ยน", np.array_equal(s2[M["dd"] <= last], S[60][0][M["dd"] <= last]) and not np.array_equal(s2, S[60][0])))
    sm = analog(mirror(M), 60, -Y)[0]; good.append(ok("ก กลับราคาแล้วกลับฝั่ง", np.allclose(sm, -S[60][0], atol=.05)))
    G, R = cells(Ms, always=True); H, _ = cells([mirror(m) for m in Ms], always=True); same = {k: (len(np.intersect1d(G[k]["row"], H[k]["row"])) / max(1, len(G[k]["row"])), (G[k]["s"][np.isin(G[k]["row"], H[k]["row"])] == -H[k]["s"][np.isin(H[k]["row"], G[k]["row"])]).mean() if len(H[k]["row"]) else 1.) for k in G}; print({k: tuple(round(float(x), 3) for x in v) for k, v in same.items()}, {k: len(v["row"]) for k, v in G.items()}); good.append(ok("ทุกช่องกลับราคาแล้วกลับฝั่ง", len(G) == 8 and all(len(x["row"]) > 50 for x in G.values()) and all(a > .97 and b > .99 for a, b in same.values())))
    last = int(M["yr"].max()); z = [dict(m, r={h: np.where(m["yr"] == last, -3 * v, v) for h, v in m["r"].items()}) for m in Ms]; K, _ = cells(z, always=True); good.append(ok("เปลี่ยนผลปีสุดท้าย ไม้ทุกช่องก่อนปีนั้นไม่เปลี่ยน", all(np.array_equal(G[k]["row"][G[k]["yr"] < last], K[k]["row"][K[k]["yr"] < last]) and np.array_equal(G[k]["s"][G[k]["yr"] < last], K[k]["s"][K[k]["yr"] < last]) for k in G)))
    good.append(ok("ข และ ค ปีสุดท้ายไม่ใช้ผลปีสุดท้าย", all(np.array_equal(G[k]["row"], K[k]["row"]) and np.array_equal(G[k]["s"], K[k]["s"]) for k in G if k[0] in "ขค")))
    a, b = [], []; cells(Ms, "ค", log=a); cells([dict(M, r={h: np.where(M["yr"] >= last - 1, -3 * v, v) for h, v in M["r"].items()})], "ค", log=b); a, b = ({x[0]: x[4] for x in q if x[1] == last} for q in (a, b)); good.append(ok("ค สูตรที่เรียนได้ไม่ขึ้นกับปีคัดและปีวัด", a == b and all(len(x) == NSEL for x in a.values())))
    good.append(ok("ค เลือกเฉพาะสูตรที่กำไรหลังต้นทุน", choose([(.2, -1, "a"), (.1, 1, "b")])[2] == "b" and choose([(.2, -1, "a")]) is None and choose([(.2, -1, "a"), (.1, 1, "b")], True)[2] == "a"))
    bad = {n: dict(x, g=-np.abs(x["g"])) for n, x in G.items()}; J = judge(M, bad, np.random.default_rng(7)); good.append(ok("ช่องขาดทุนทุกแนวทางไม่ผ่านและไม่นับเป็นสัญญาณ", len(J[7]) == 8 and J[5].min() <= .05 and not any(v[0].startswith("ผ่าน") or "สัญญาณ" in v[0] for v in J[7]) and not found(J[5], J[2]).any()))
    f = ("-", ("*", 1, 7), 2.); ax = np.concatenate([A[0][:, np.flatnonzero(A[1])], A[0][:, np.flatnonzero(A[1]) + n]], 1); good.append(ok("ค สูตรและการกลับราคา", np.allclose(score(f, ax), ax[1, :A[1].sum()] * ax[7, :A[1].sum()], atol=1e-5) and deep(f) == 2 and size(f) == 5 and say(f) == "-(*(s15, v60), 2.0)" and (score(("abs", 1), ax) == 0).all()))
    r = {h: v.copy() for h, v in M["r"].items()}; big = dict(M, r=r); sd = plant(M, "ค", None); big = sow(big, sd, 4.); log = []; g, _ = cells([big] + Ms[1:], "ค", log=log); N_, S_, gg, se, cr, p, nd, V = judge(M, g, np.random.default_rng(3)); print(log, gg, p); good.append(ok("ค เห็นผลใหญ่ และเหตุเป็นการสวน", p.min() <= .05 and np.nanmax(gg) > .1 and cause(M, g["ค สูตร ถือ 15"], 15)[0] == "สวน"))
    k = dict(day=np.repeat(np.arange(400), 5), u=np.random.default_rng(4).normal(0, 1, 2000)); up = dict(k, u=k["u"] + .5); good.append(ok("คำทำนายให้ครบสามคำตอบ", (more(up, k)[0], more(k, up)[0], more(k, dict(k, u=k["u"][::-1]))[0]) == ("รอด", "หักล้าง", "ยังบอกไม่ได้")))
    e0 = {"ก ก": G["ก ทางเดิน 60 ถือ 15"], "ค ว่าง": {k: (v[:0] if isinstance(v, np.ndarray) else v) for k, v in G["ก ทางเดิน 60 ถือ 15"].items()}}; J = judge(M, e0, np.random.default_rng(5)); good.append(ok("ช่องไม่มีไม้ไม่ทำให้ช่องอื่นผ่าน", J[5][1] == 1 and J[5][0] > .0005 and J[7][1][0].startswith("ยังบอกไม่ได้")))
    POP, GEN = keep; print(f"selftest {'PASS' if all(good) else 'FAIL'} {sum(good)}/{len(good)}"); return 0 if all(good) else 1


def timing():
    t0 = time.time(); Ms = world(np.random.default_rng(9)); print(f"สร้างโลก {time.time() - t0:.0f} วินาที", flush=True)
    for part in "กขค": t0 = time.time(); got, _ = cells(Ms, part); print(f"{part}: {time.time() - t0:.0f} วินาที ต่อโลก · ไม้ {[len(x['g']) for x in got.values()]} · ประชากร {POP}", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]; ok = {("--selftest", 1): lambda: selftest() or runs(), ("--selftest", 2): dict(unit=selftest, run=runs).get(a[1] if len(a) > 1 else ""), ("time", 1): timing, ("power", 4): lambda: power(a[1], int(a[2]), int(a[3])), ("blind", 3): lambda: blind(*a[1:]), ("fa", 5): lambda: fa(a[1], a[2], int(a[3]), int(a[4]))}.get((a[0] if a else "", len(a)))
    if ok is None or (a[0] == "power" and a[1] not in "กขค"): raise SystemExit(__doc__)
    sys.exit(ok() or 0)
