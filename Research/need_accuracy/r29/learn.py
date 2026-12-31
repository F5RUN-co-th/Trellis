"""r29 วิธีเรียน: คะแนนมีทิศของทุกจุดตัดสินใจ สอนด้วยปีก่อนหน้าเท่านั้น (นิยาม defs.LEARN) · ใช้ราคากลาง
run(ชื่อ, ชุดข้อมูล) → {(แบบ, เวลาถือ): (นาทีตัดสินใจ, คะแนน)} · คะแนน 0 = ยังไม่มีปีสอน · เลือกแรงสุดเทียบ 60 วันก่อนหน้าด้วย pick()
แถวสอน = ผลที่จบก่อนวันแรกของปีที่ทำนาย · usage: learn.py --selftest [ชื่อ …]"""
import datetime as D, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..", "Scripts")]
import in1_path as Q, in2_combo as I, r11_cells as M, defs as F
from market import PRICE, vol as vol24
from sig_bars import Cap, Other, grid, hard
from scipy.signal import lfilter
from scipy.special import gammaln
DAY, SEED, ODD = 1440, 29, np.array([w * 7 + k for w in range(3) for k in (3, 4, 6)])          # คอลัมน์ 21 ตัวที่มีทิศ: ก้าวใหญ่ ไส้ ระยะ
year = lambda q: (q // DAY).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970


class Data:
    """ราคา จุดตัดสินใจทุก 15 นาที ตัวแปร 21 ตัว (หันตามทิศ 15 นาที) และเฉลย"""
    def __init__(self, t, P, V, other=None, jobs=()):
        self.t, self.P, self.V, self.X5 = t, P, V, np.vstack([P, V]); self.other = {n: Other(*x) for n, x in (other or {}).items() if n in ("spx", "eurusd", "usdjpy", "silver")}; self.jobs = np.array(sorted(jobs)); self.cap = Cap(t); self.v = vol24(P); self.p = np.log(P[3]); self.q, _, (self.X, way, _) = M.signals(t, self.X5); self.way = np.nan_to_num(way); self.k = np.searchsorted(t, self.q) - 1; self.u = self.vol(self.q)
    def vol(self, q): return self.v[np.minimum(np.searchsorted(self.t, q), len(self.t) - 1)]
    def label(self, q, h, u=None):
        """→ เฉลย (ผล ÷ ความแกว่ง ตัด ±5 · nan = ใช้สอนไม่ได้), นาทีที่ผลจบ"""
        a, z, r = Q.fills(self.t, self.P[0], q, h); u = self.vol(q) if u is None else u; ok = self.cap.open(q) & (q + h <= self.cap.next(q)) & (u > 0); return np.where(ok, np.clip(r / np.where(u > 0, u * h ** .5, 1), -5, 5), np.nan), z
    def at(self, q): i = np.searchsorted(self.t, q) - 1; j = np.maximum(i, 0); return np.where((i >= 0) & (q - self.t[j] - 1 <= 5), self.p[j], np.nan)


def held(q, ok, Y, n=60):
    """วันแรกของ n วันสุดท้ายก่อนปี Y ที่มีจุดตัดสินใจ · กันไว้ตั้งเส้นเลือก ไม่ใช้สอน (None = ไม่มีปีก่อนหน้า)"""
    yr = year(q - 1); u = np.unique((q[(yr >= 2012) & (yr < Y) & ok] - 1) // DAY); return int(u[-n:][0]) if len(u) else None


def ranks(q, s, n=60):
    """คะแนน → เครื่องหมาย × อันดับของขนาดเทียบ n วันก่อนหน้าที่มีคะแนน (0 ถึง 1) · 0 = ไม่มีคะแนนหรือยังไม่ครบ n วัน
    คะแนนที่เท่ากันได้อันดับกลางของกลุ่ม: โมเดลที่ให้คะแนนเดียวกันทุกจุดจึงไม่มีจุดไหนเป็น "แรงสุด" """
    o = np.zeros(len(q)); k = np.flatnonzero(s != 0)
    if not len(k): return o
    a = np.abs(s[k]); u, f = np.unique((q[k] - 1) // DAY, return_index=True); f = np.r_[f, len(k)]
    for j in range(n, len(u)): z = slice(f[j], f[j + 1]); w = np.sort(a[f[j - n]:f[j]]); o[k[z]] = np.sign(s[k[z]]) * np.maximum((np.searchsorted(w, a[z], "right") + np.searchsorted(w, a[z], "left")) / 2 / len(w), 1e-9)
    return o


def walk(q, y, z, ok, fit, last=None, scale=None):
    """fit(แถวสอน, แถวทำนาย, ปี) → คะแนนของแถวทำนาย · last = ใช้เฉพาะกี่ปีล่าสุด · ก่อนกัน 60 วัน ปีสอนต้องมีอย่างน้อย 200 วัน · scale = คูณคะแนนก่อนจัดอันดับ (แบบเทียบของแถว 333 ก)
    โมเดลปี Y สอนจากผลที่จบก่อน 60 วันสุดท้ายของปีก่อน แล้วให้คะแนนทั้ง 60 วันนั้นและปี Y → อันดับจึงเทียบกับคะแนนนอกชุดสอนของโมเดลเดียวกันเสมอ"""
    yr = year(q - 1); s = np.zeros(len(q)); day = (q - 1) // DAY
    for Y in np.unique(yr)[1:]:
        first = held(q, ok, Y)
        if first is None: continue
        now = (yr == Y) & ok; past = (yr >= 2012) & (yr < Y) & np.isfinite(y) & ok & ((yr >= Y - last) if last else True); te = np.flatnonzero(now | ((yr < Y) & (day >= first) & ok)); tr = np.flatnonzero(past & (z <= first * DAY))
        if now.any() and len(np.unique(day[past])) >= 200: x = np.zeros(len(q)); x[te] = fit(tr, te, int(Y)); s[now] = ranks(q, x if scale is None else x * np.nan_to_num(scale))[now]
    return s


def pick(q, s, top):
    """แรงสุด top ของ 60 วันก่อนหน้า · s = อันดับจาก walk หรือ ranks"""
    return np.where(np.abs(s) >= 1 - top - 1e-12, np.sign(s), 0).astype(int)


def late(tr): c = int(len(tr) * .75); return tr[:c], tr[c:]                                                  # แถวเรียงตามเวลา


def gain(s, y, top=.05): a = np.abs(s); k = a >= np.quantile(a, 1 - top); return (np.sign(s[k]) * y[k]).mean()


def trees(d, X, holds, turn=True, last=None, shift=0):
    out = {}; ok = np.isfinite(X[:, :7]).all(1) & (d.way != 0) & np.isfinite(d.u); w = d.way if turn else np.ones(len(d.q))
    for h in holds: y, z = d.label(d.q + shift, h, d.u); y = y * w; out["", h] = (d.q, walk(d.q, y, z, ok, lambda tr, te, Y: I.tree(X, y, tr, te), last) * w)
    return out


def more(d, cols): return np.c_[d.X, np.stack([np.asarray(c, float) for c in cols], 1)].astype(np.float32)
def moves(d, names, ws): return [d.other[n].ret(d.q, w) / (d.u * w ** .5) * d.way for n in names for w in ws]


def r250(d): return trees(d, more(d, moves(d, ("eurusd", "usdjpy", "silver", "spx"), (5, 15, 60, 240))), (15, 60))


def r314(d):
    """ส่วนของดอลลาร์ = ค่าที่ถดถอยทองบนสามตลาดด้วย 20 วันก่อน · ส่วนของทอง = ที่เหลือ · หน้าต่าง 5 15 60"""
    n = ("eurusd", "usdjpy", "silver"); day = (d.q - 1) // DAY; g = d.at(d.q) - d.at(d.q - 15); A = np.stack([d.other[x].ret(d.q, 15) for x in n], 1); u, f = np.unique(day, return_index=True); f = np.r_[f, len(d.q)]; B = np.full((len(d.q), 3), np.nan)
    for k in range(20, len(u)):
        i = slice(f[k - 20], f[k]); a, b = A[i], g[i]; ok = np.isfinite(a).all(1) & np.isfinite(b)
        if ok.sum() > 500: a, b = a[ok], b[ok]; S = a.T @ a; B[f[k]:f[k + 1]] = np.linalg.solve(S + 1e-3 * np.trace(S) / 3 * np.eye(3), a.T @ b)
    c = []
    for w in (5, 15, 60): R = np.stack([d.other[x].ret(d.q, w) for x in n], 1); usd = (B * R).sum(1); own = d.at(d.q) - d.at(d.q - w) - usd; c += [usd / (d.u * w ** .5) * d.way, own / (d.u * w ** .5) * d.way]
    return trees(d, more(d, c), (15, 60))


def r290(d, scaled=False):
    """ตัวแปรที่ไม่หันตามทิศ + แถวสอนกระจก · ต้นไม้เดิมหันตามทิศอยู่แล้วจึงสมมาตรโดยรูปแบบ ข้อนี้ถามว่าให้เรียนความสมมาตรเองดีกว่าไหม"""
    X = d.X.copy(); X[:, ODD] *= d.way[:, None].astype(np.float32); R = X.copy(); R[:, ODD] *= -1; n = len(X); Z = np.r_[X, R]; ok = np.isfinite(X[:, :7]).all(1) & (d.way != 0) & np.isfinite(d.u); out = {}
    for h in (15, 60):
        y, z = d.label(d.q, h, d.u); yy = np.r_[y, -y]
        def fit(tr, te, Y): s = I.tree(Z, yy, np.r_[tr, tr + n], np.r_[te, te + n]); return (s[:len(te)] - s[len(te):]) / 2
        out["", h] = (d.q, walk(d.q, y, z, ok, fit, scale=d.u * h ** .5 if scaled else None))
    return out


def r296(d):
    r = lambda n: I.rv(d.P, n)[np.minimum(np.searchsorted(d.t, d.q), len(d.t) - 1)]; i = np.searchsorted(d.jobs, d.q, "right"); far = 60 * DAY; j = np.r_[-far * 9, d.jobs, 9e12]
    return trees(d, more(d, [d.q // 60 % 24, r(60) / r(1440), np.minimum(d.q - j[i], far), np.minimum(j[i + 1] - d.q, far), (d.q // DAY + 3) % 7]), (15, 60))


def r251(d): return {(v, h): x for v, n in (("1", 1), ("2", 2), ("4", 4), ("ทั้งหมด", None)) for (_, h), x in trees(d, d.X, (15,), last=n).items()}


def feats(d, tfs):
    old = Q.TFS; Q.TFS = tfs
    try: q, X, _, _ = I.feats(d.t, d.X5)
    finally: Q.TFS = old
    assert np.array_equal(q, d.q); return np.nan_to_num(X)


def r232(d):
    X = feats(d, Q.TFS); ok = (np.arange(len(d.q)) > 400) & (d.u > 0); out = {}
    for h in (15, 60, 240): y, z = d.label(d.q, h, d.u); out["", h] = (d.q, walk(d.q, y, z, ok, lambda tr, te, Y: net(X, y, tr, te)))
    return out


def net(X, y, tr, te, epochs=10, width=32, seeds=(29, 30, 31)):
    """โครงข่ายสองชั้น ReLU · Adam · โทษน้ำหนัก"""
    m, s = X[tr].mean(0), X[tr].std(0); keep = s > 1e-6; m, s = m[keep], s[keep]; A = np.clip((X[tr][:, keep] - m) / s, -5, 5).astype(np.float32); B = np.clip((X[te][:, keep] - m) / s, -5, 5).astype(np.float32); t = y[tr].astype(np.float32); out = np.zeros(len(te))
    for seed in seeds:
        g = np.random.default_rng(seed); n = (A.shape[1], width, width, 1); W = [(g.normal(0, (2 / a) ** .5, (a, b)) * (.1 if b == 1 else 1)).astype(np.float32) for a, b in zip(n, n[1:])] + [np.zeros(b, np.float32) for b in n[1:]]; M1 = [np.zeros_like(w) for w in W]; M2 = [np.zeros_like(w) for w in W]; k = 0
        for _ in range(epochs):
            o = g.permutation(len(A))
            for i in range(0, len(o) - 511, 512):
                j = o[i:i + 512]; x = A[j]; a = np.maximum(x @ W[0] + W[3], 0); b = np.maximum(a @ W[1] + W[4], 0); e = ((b @ W[2] + W[5])[:, 0] - t[j])[:, None] / 512; gb = (e @ W[2].T) * (b > 0); ga = (gb @ W[1].T) * (a > 0)
                G = [x.T @ ga + 1e-3 * W[0], a.T @ gb + 1e-3 * W[1], b.T @ e + 1e-3 * W[2], ga.sum(0), gb.sum(0), e.sum(0)]; k += 1; c = 1e-3 * (1 - .999 ** k) ** .5 / (1 - .9 ** k)
                for w, u, v, f in zip(W, M1, M2, G): u += .1 * (f - u); v += .001 * (f * f - v); w -= c * u / (np.sqrt(v) + 1e-8)
        out += (np.maximum(np.maximum(B @ W[0] + W[3], 0) @ W[1] + W[4], 0) @ W[2] + W[5])[:, 0] / len(seeds)
    return out


def r237(d):
    Xs = [feats(d, x) for x in ((8, 30), (15, 60), (30, 120))]; ok = (np.arange(len(d.q)) > 400) & (d.u > 0); out = {}
    for h in (15, 60):
        y, z = d.label(d.q, h, d.u)
        def fit(tr, te, Y): a, b = late(tr); a = a[z[a] < d.q[b[0]]]; best = int(np.argmax([gain(I.tree(X, y, a, b), y[b]) for X in Xs])); return I.tree(Xs[best], y, tr, te)
        out["", h] = (d.q, walk(d.q, y, z, ok, fit))
    return out


def r268(d):
    """จุดเรียนและตัดสินใจทุก 1 นาที เฉลย 5 นาที ใช้คะแนนเดียวกันทั้งสองเวลาถือ"""
    q = grid(d.t, 1); X, way = [], None
    for w in M.WS:
        S, dist, _ = M.states(d.t, d.X5, q, w); way = np.nan_to_num(S["A tick"][1]) if way is None else way; X += [(x if n[0] in "ABCF" else x * s * way).astype(np.float32) for n, (x, s) in S.items()] + [(dist * S["A tick"][1] * way).astype(np.float32)]
    X = np.stack(X, 1); u = d.vol(q); y, z = d.label(q, 5, u); y = y * way; s = walk(q, y, z, np.isfinite(X[:, :7]).all(1) & (way != 0) & (u > 0), lambda tr, te, Y: I.tree(X, y, tr, te)) * way; return {("", h): (q, s) for h in (5, 15)}


def r300(d):
    """แท่ง tick: ปิด ณ นาทีที่ tick สะสมครบ (ไม่ดูนาทีถัดไป) หนึ่งในสิบห้าของ tick เฉลี่ย 15 นาทีในปีก่อนหน้า (ปีแรกใช้ 90 วันแรกแล้วไม่ทำนาย) · ช่อง tick เปลี่ยนเป็น log(เวลาที่ใช้ ÷ ค่ากลาง 1,440 แท่งก่อน)"""
    yr = year(d.t); size = np.empty(len(d.t))
    for Y in np.unique(yr): k = yr == Y - 1; k = k if k.sum() > 50000 else np.arange(len(d.t)) < 90 * 1380; size[yr == Y] = d.V[k].mean()
    c = np.cumsum(d.V / size); b = np.floor(c).astype(int); e = np.flatnonzero(np.diff(b, prepend=0) > 0); f = np.r_[0, e[:-1] + 1]; n = e[-1] + 1; O, H, L, C = d.P[0][f], np.maximum.reduceat(d.P[1][:n], f), np.minimum.reduceat(d.P[2][:n], f), d.P[3][e]; T = d.t[e] + 1; p = np.log(np.stack([O, H, L, C])); r = np.r_[0., np.diff(p[3])]; s2 = np.cumsum(r * r); k = np.searchsorted(T, d.q, "right") - 1; X = np.full((len(d.q), 21), np.nan, np.float32); way = np.zeros(len(d.q))
    dur = np.maximum(np.diff(T, prepend=T[0] - 1), 1); fast = np.minimum(dur, 60).astype(float); cd = np.cumsum(fast)
    for i, w in enumerate(M.WS):
        ok = np.flatnonzero((k > w + 1441) & (d.q - T[np.maximum(k, 0)] <= 30))
        for a in range(0, len(ok), 20000):
            j = ok[a:a + 20000]; J = k[j][:, None] + np.arange(1 - w, 1); R = r[J]; v = np.sqrt((s2[J[:, 0] - 1] - s2[J[:, 0] - 1441]) / 1440); net_, tot = R.sum(1), np.abs(R).sum(1) + 1e-12; big = R[np.arange(len(j)), np.abs(R).argmax(1)]; lo, hi, o_, c_ = p[2][J].min(1), p[1][J].max(1), p[0][J[:, 0]], p[3][J[:, -1]]; wick = np.minimum(o_, c_) - lo - hi + np.maximum(o_, c_); sg = np.sign(np.round(net_, 12)); way[j] = sg if i == 0 else way[j]; W = way[j]
            X[j, i * 7:i * 7 + 7] = np.stack([np.log((cd[J[:, -1]] - cd[J[:, 0] - 1]) / ((cd[J[:, 0] - 1] - cd[J[:, 0] - 1441]) / 1440 * w)), np.log(np.sqrt((R * R).mean(1)) / v + 1e-9), np.abs(net_) / tot, big / tot * W, wick / (v * w ** .5) * W, sg * R[:, -(w // 3):].sum(1) / tot, net_ / (v * w ** .5) * W], 1)
    ok = np.isfinite(X[:, :7]).all(1) & (way != 0) & (d.u > 0); out = {}
    for h in (15, 60): y, z = d.label(d.q, h, d.u); y = y * way; out["", h] = (d.q, walk(d.q, y, z, ok, lambda tr, te, Y: I.tree(X, y, tr, te)) * way)
    return out


def hmm(r, week, tr_end, iters=50, begin=0):
    """สองสถานะ ค่าเฉลี่ยศูนย์ ความแกว่งต่างกัน · ลำดับแยกตามสัปดาห์เริ่มจากสัดส่วนคงที่ · EM บนแถวตั้งแต่ begin ถึงก่อน tr_end → ความน่าจะเป็นสถานะแกว่งมากของทุกแถว (กรองไปข้างหน้า)"""
    u, f, n = np.unique(week, return_index=True, return_counts=True); L = n.max(); R = np.full((len(u), L), np.nan); i = np.searchsorted(u, week); R[i, np.arange(len(r)) - f[i]] = r; has = np.isfinite(R); R = np.where(has, R, 0.); use = (f >= begin) & (np.arange(len(u)) < np.searchsorted(f, tr_end, "right") - 1); sd0 = np.sqrt((R[use] ** 2).sum() / has[use].sum()); sd = np.array([.6, 1.6]) * sd0; A = np.array([[.95, .05], [.05, .95]])
    def forward(E):
        pi = np.array([A[1, 0], A[0, 1]]); pi = pi / pi.sum(); a = np.empty(E.shape); s = np.empty(E.shape[:2]); x = np.tile(pi, (len(E), 1))
        for k in range(E.shape[1]): x = x * E[:, k]; s[:, k] = x.sum(1); x = x / s[:, k:k + 1]; a[:, k] = x; x = x @ A
        return a, s
    dens = lambda Z, h: np.where(h[..., None], np.exp(-.5 * (Z[..., None] / sd) ** 2) / sd + 1e-300, 1.)
    for _ in range(iters):
        Z, h = R[use], has[use]; E = dens(Z, h); a, s = forward(E); b = np.ones((len(Z), 2)); g = np.empty(E.shape); X = np.zeros((2, 2)); g[:, -1] = a[:, -1]
        for k in range(E.shape[1] - 2, -1, -1): e = E[:, k + 1] * b / s[:, k + 1:k + 2]; X += (a[:, k][:, :, None] * A[None] * e[:, None, :])[h[:, k + 1]].sum(0); b = e @ A.T; g[:, k] = a[:, k] * b
        A = X / X.sum(1, keepdims=True); w = g * h[..., None]; sd = np.sqrt((w * (Z ** 2)[..., None]).sum((0, 1)) / w.sum((0, 1))); o = np.argsort(sd); sd = sd[o]; A = A[o][:, o]
    a, _ = forward(dens(R, has)); return a[i, np.arange(len(r)) - f[i], 1]


def states255(d):
    """HMM และ Kalman · ผลตอบแทน 15 นาที ÷ ผันผวน"""
    x = (d.at(d.q) - d.at(d.q - 15)) / (d.u * 15 ** .5); ok = np.isfinite(x); q, r, u, k = d.q[ok], np.clip(x[ok], -8, 8), d.u[ok], np.arange(ok.sum()); wk = (q // DAY + 3) // 7; out = {}
    start = int(np.searchsorted(q, 22089600)); hi = {}; lam = (.001, .01, .1); slope, like = [], []
    for l in lam:                                                                                                    # ความชันเดินสุ่ม ผลตอบแทน = ความชัน + เสียง · ค่าคงตัวของตัวกรอง
        p = (l + (l * l + 4 * l) ** .5) / 2; g = p / (p + 1); s = lfilter([g], [1, g - 1], r); e = r - np.r_[0., s[:-1]]; slope.append(s / (p - g * p) ** .5); like.append((e * e / (p + 1), np.log(p + 1)))
    for h in (15, 60):
        y, z = d.label(q, h, u)
        def fh(tr, te, Y):
            if Y not in hi: hi[Y] = hmm(r, wk, int(te[0]), begin=start)
            w = hi[Y]; one = lambda v: (v[tr] * y[tr] * r[tr]).sum() / max((v[tr] * r[tr] ** 2).sum(), 1); a, b = one(w), one(1 - w); return (w[te] * a + (1 - w[te]) * b) * r[te]   # ความชันของการวิ่ง 15 นาทีแยกตามสถานะ จึงสมมาตรขึ้นลง
        def fk(tr, te, Y): n = int(te[0]); s2 = [(a[start:n].mean(), c) for a, c in like]; j = int(np.argmin([np.log(a) + c for a, c in s2])); s = slope[j]; return s[te] * np.sign((s[tr] * y[tr]).sum())
        out["HMM", h] = (q, walk(q, y, z, np.ones(len(q), bool), fh)); out["Kalman", h] = (q, walk(q, y, z, np.ones(len(q), bool), fk))
    return out


def bars0(x):
    """persistence มิติ 0 ของค่าต่ำ (sublevel) ของเส้นหนึ่งมิติ: ความยาวของทุกคู่ (ไม่รวมคู่ที่ไม่จบ)"""
    st, out = [], []                                                                                                # กองซ้อนของ (ต่ำสุดของแอ่ง, สันขวา) · รวมแอ่งที่ตื้นกว่าเมื่อข้ามสัน
    x = np.asarray(x, float); x = x[np.r_[True, x[1:] != x[:-1]]].tolist(); n = len(x)                              # ราคาเท่ากันติดกันนับเป็นจุดเดียว ไม่งั้นยอดหรือก้นที่แบนหาย
    if n < 2: return np.array([0.])
    v = [x[i] for i in [0] + [i for i in range(1, n - 1) if (x[i] - x[i - 1]) * (x[i + 1] - x[i]) < 0] + [n - 1]]
    for i, a in enumerate(v):
        low = (i == 0 or v[i - 1] > a) and (i == len(v) - 1 or v[i + 1] > a); top = 0 < i < len(v) - 1 and v[i - 1] < a and v[i + 1] < a
        if low: st.append([a, None])
        elif top:
            while len(st) > 1 and st[-2][1] <= a:
                m, _ = st.pop(); w, s = st.pop(); out.append(s - max(m, w)); st.append([min(m, w), None])
            st[-1][1] = a
    while len(st) > 1: m, _ = st.pop(); w, s = st.pop(); out.append(s - max(m, w)); st.append([min(m, w), None])
    return np.sort(np.array(out if out else [0.]))[::-1]


def bars0_check():
    """เทียบ bars0 กับวิธีรวมกลุ่มจากค่าต่ำไปสูง (แอ่งที่ตื้นกว่าจบก่อน) บนเส้นขั้นบันไดที่มีช่วงแบน และเส้นต่อเนื่อง"""
    g = np.random.default_rng(3)
    for m in range(600):
        n = int(g.integers(1, 60)); x = np.cumsum(g.integers(-2, 3, n) if m % 2 else g.normal(0, 1, n)).astype(float); low, out = {}, []
        def root(i):
            while up[i] != i: i = up[i]
            return i
        up = {}
        for i in np.argsort(x, kind="stable").tolist():
            up[i] = i; low[i] = x[i]
            for j in (i - 1, i + 1):
                if j in up:
                    a, b = sorted((root(i), root(j)), key=lambda r: low[r])
                    if a != b: out += [x[i] - low[b]] if x[i] > low[b] else []; up[b] = a
        a, b = bars0(x), np.sort(np.array(out or [0.]))[::-1]; assert len(a) == len(b) and np.allclose(a, b), (x.tolist(), a, b)


def shape255(d):
    """topology 12 ตัวแปร → ต้นไม้ · transport 19 ระดับ"""
    n = len(d.q); ok = (d.k > 1700) & (d.t[np.maximum(d.k, 0)] - d.t[np.maximum(d.k - 239, 0)] <= 288) & (d.u > 0) & (d.way != 0); Z = np.full((n, 12), np.nan, np.float32)
    for i in np.flatnonzero(ok):
        x = d.p[d.k[i] - 239:d.k[i] + 1] / d.u[i]; c = []
        for s in (1, -1): b = bars0(s * x); f = b / max(b.sum(), 1e-12); c.append([*np.r_[b, 0, 0, 0][:3], b.sum(), (b > 1).sum(), -(f * np.log(f + 1e-12)).sum()])
        a, b = (c[0], c[1]) if d.way[i] > 0 else (c[1], c[0]); Z[i] = a + b
    J = d.k[:, None] - np.arange(60); ok2 = (d.k > 1500) & (d.t[np.maximum(d.k, 0)] - d.t[np.maximum(d.k - 60, 0)] <= 72) & (d.u > 0); r = np.r_[0., np.diff(d.p)]; W = np.zeros((n, 19)); W[ok2] = np.quantile(r[J[ok2]] / d.u[ok2][:, None], np.arange(1, 20) / 20, axis=1).T; out = {}
    for h in (15, 60):
        y, z = d.label(d.q, h, d.u); w = y * d.way; out["topology", h] = (d.q, walk(d.q, w, z, ok, lambda tr, te, Y: I.tree(Z, w, tr, te)) * d.way)
        def ot(tr, te, Y): a, b = np.quantile(y[tr], [.2, .8]); dn, up = W[tr][y[tr] <= a].mean(0), W[tr][y[tr] >= b].mean(0); g = lambda m: np.sqrt(((W[te] - m) ** 2).mean(1)); return g(dn) - g(up)
        out["transport", h] = (d.q, walk(d.q, y, z, ok2, ot))
    return out


def cause255(d):
    n = ("eurusd", "usdjpy", "silver"); G = [(d.at(d.q - 5 * i) - d.at(d.q - 5 * i - 5)) for i in range(6)] + [d.other[x].at(d.q - 5 * i, 6) - d.other[x].at(d.q - 5 * i - 5, 6) for x in n for i in range(6)]; X = np.stack(G, 1) / (d.u * 5 ** .5)[:, None]; ok = np.isfinite(X).all(1); X = np.clip(np.nan_to_num(X), -30, 30); out = {}; yr = year(d.q - 1)
    def coef(j, y): A = np.c_[X[j], np.ones(len(j))]; S = np.linalg.pinv(A.T @ A); b = S @ (A.T @ y[j]); e = y[j] - A @ b; return b[:24], b[:24] / np.sqrt(np.diag(S)[:24] * (e * e).sum() / (len(j) - 25))
    from scipy.stats import norm
    for h in (15, 60):
        y, z = d.label(d.q, h, d.u)
        def fit(tr, te, Y):
            b, s = coef(tr, y); pv = 2 * norm.sf(np.abs(s)); o = np.argsort(pv); m = np.flatnonzero(pv[o] <= .05 * np.arange(1, 25) / 24); keep = np.zeros(24, bool); keep[o[:m[-1] + 1] if len(m) else []] = True; U = np.unique(yr[tr]); parts = [tr[yr[tr] == q] for q in U] if len(U) > 1 else np.array_split(tr, 2)
            same = np.mean([np.sign(coef(j, y)[0]) == np.sign(b) for j in parts if len(j) > 1000], 0); keep &= same >= (.8 if len(U) > 1 else 1)
            if not keep.any(): return np.zeros(len(te))
            A = X[tr][:, keep]; S = A.T @ A; return X[te][:, keep] @ np.linalg.solve(S + np.trace(S) / len(S) * .01 * np.eye(len(S)), A.T @ y[tr])
        out["causal", h] = (d.q, walk(d.q, y, z, ok, fit))
    return out


def r255(d): return {**states255(d), **shape255(d), **cause255(d)}


def rl(d, cost=.195, lam=.01956, rounds=8):
    """fitted Q · ค่าของการถือ a ต่อจากนี้ f(s, a) = a × กำไร 15 นาที − lam × a² × ความแกว่ง² + max_b[f(s', b) − cost × |b − a|] · ปิดที่ 16:45 นิวยอร์กหรือก่อนช่องที่ไม่มีแท่งต่อ → ไม้ที่ถือหลังแต่ละจุด (−1 0 1)"""
    q, w = d.q, d.way; n = len(q); ok = np.isfinite(d.X[:, :7]).all(1) & (w != 0) & (d.u > 0) & d.cap.open(q) & (d.cap.next(q) - q >= 20); a, z, r = Q.fills(d.t, d.P[0], q, 15); g = np.nan_to_num(r) * PRICE; sd2 = (d.u * PRICE) ** 2 * 15; nxt = np.r_[(q[1:] - q[:-1] == 15) & ok[1:], False]; have = np.isfinite(r); acts = np.array([-1, 0, 1]); hold = np.zeros(n, int); yr = year(q - 1)
    def best(f, i, pos): return (f[i] - cost * np.abs(acts[None] - pos[:, None])).max(1)
    for Y in np.unique(yr)[1:]:
        tr = np.flatnonzero((yr >= 2012) & (yr < Y) & ok & have & (q + 20 < q[yr == Y][0] // DAY * DAY)); te = np.flatnonzero((yr == Y) & ok)
        if len(np.unique(q[tr] // DAY)) < 200: continue
        al = np.r_[tr, te]; f = np.zeros((n, 3))                                                                    # f[:, k] = ค่าของไม้ acts[k] ตามทิศจริง
        for _ in range(rounds):
            new = np.zeros((n, 3))
            for k, act in enumerate(acts):                                                                           # act = ตามหรือสวนทิศ 15 นาที
                real = act * w[tr]; j = tr + 1; ahead = np.where(nxt[tr], best(f, np.minimum(j, n - 1), real), -cost * np.abs(real)); y = real * g[tr] - lam * act * act * sd2[tr] + ahead; Yv = np.zeros(n); Yv[tr] = y; s = I.tree(d.X, Yv, tr, al); new[al, (act * w[al] + 1).astype(int)] = s
            f = new
        pos = 0
        for i in te.tolist():
            pos = pos if i > 0 and nxt[i - 1] else 0; pos = int(acts[np.argmax(f[i] - cost * np.abs(acts - pos))]); hold[i] = pos
    return {("", "rule"): (q, hold.astype(float))}


def ctw(c, s, depth, w=1.):
    """ความน่าจะเป็นที่สัญลักษณ์ถัดไปเป็น 1 ของทุกบริบท: KT ผสมทุกความลึก นับพร้อมภาพกระจก · c = บริบท (บิตต่ำสุด = ล่าสุด) s = ผลที่เรียน 1 หรือ 0 · w = น้ำหนักต่อจุด (ผลที่ซ้อนกันนับน้อยลง)"""
    lw = pr = None
    for dep in range(depth, -1, -1):                                                                             # ใบ → ราก
        i = c & (2 ** dep - 1); one = np.bincount(i, s * w, 2 ** dep); a = np.bincount(i, (1 - s) * w, 2 ** dep); one, a = one + a[::-1], a + one[::-1]; kt = gammaln(a + .5) + gammaln(one + .5) - 2 * gammaln(.5) - gammaln(a + one + 1); e = (one + .5) / (a + one + 1)
        if lw is None: lw, pr = kt, e
        else: kid = lw[:2 ** dep] + lw[2 ** dep:]; tot = np.logaddexp(kt, kid); g = np.exp(kt - tot); full = np.arange(2 ** depth) & (2 ** dep - 1); pr = (g * e)[full] + (1 - g)[full] * (pr if len(pr) == 2 ** depth else pr[np.arange(2 ** depth) & (len(pr) - 1)]); lw = tot - np.log(2)
    return pr


def taught(d, k, c, ok, depth, holds):
    """ต้นไม้บริบทเรียนผลของไม้ตลอดเวลาถือ (ไม่ใช่แท่งถัดไป) · จุดห่างกัน 15 นาที ผลที่ซ้อนกันนับจุดละ 15 ÷ เวลาถือ → {ถือ: (จุด, อันดับ)}"""
    out = {}
    for h in holds:
        y, z = d.label(d.q, h, d.u)
        def fit(tr, te, Y): tr = tr[y[tr] != 0]; return ctw(c[k[tr]], (y[tr] > 0).astype(int), depth, 15 / h)[c[k[te]]] - .5
        out[h] = (d.q, walk(d.q, y, z, ok, fit))
    return out


def bricks(t, p, size, depth):
    """แท่งช่วงราคาเท่ากัน → สัญลักษณ์, นาทีที่แท่งจบ, บริบทหลังจบแท่งที่ 0 1 2 …"""
    lv, sym, at = p[0], [], []
    for x, m in zip(p.tolist(), (t + 1).tolist()):
        while x >= lv + size: lv += size; sym.append(1); at.append(m)
        while x <= lv - size: lv -= size; sym.append(0); at.append(m)
    s, at = np.array(sym), np.array(at); c = np.zeros(len(s) + 1, int)
    for i in range(len(s)): c[i + 1] = (c[i] * 2 + s[i]) & (2 ** depth - 1)
    return s, at, c


def r286(d, size=1e-3, depth=8, holds=(15, 60)):
    """แท่งช่วงราคาเท่ากัน · CTW: ความน่าจะเป็นแบบ KT ผสมทุกความลึก นับจากปีสอนพร้อมภาพกระจกขึ้นลงแล้วตรึงตลอดปีที่ทำนาย"""
    _, at, c = bricks(d.t, d.p, size, depth); k = np.searchsorted(at, d.q, "right"); return {("", h): x for h, x in taught(d, k, c, (k > 100) & (d.u > 0), depth, holds).items()}


def bars240(t, p, tf, depth):
    """แท่ง tf นาที: ขึ้นหรือลงเทียบราคาปิดแท่งก่อน (เท่าเดิม = ค่าของแท่งก่อนหน้า) · แท่งที่ไม่มีนาทีใดเลยทำให้ลำดับเริ่มใหม่ → นาทีที่แท่งจบ, สัญลักษณ์, บริบท depth ตัวรวมแท่งนี้, บริบทครบไหม"""
    b = t // tf; e = np.r_[np.flatnonzero(np.diff(b)), len(b) - 1]; u, c = b[e], p[e]; out = np.zeros(len(u), int); ctx, ok = np.zeros(len(u), int), np.zeros(len(u), bool); mask = 2 ** depth - 1; x = n = 0; last = -1; ul, cl = u.tolist(), c.tolist()
    for i in range(1, len(ul)):
        if ul[i] != ul[i - 1] + 1: n, last = 0, -1; continue
        v = 1 if cl[i] > cl[i - 1] else 0 if cl[i] < cl[i - 1] else last
        if v < 0: continue
        last = v; x = (x * 2 + v) & mask; n += 1; out[i], ctx[i], ok[i] = v, x, n >= depth
    return (u + 1) * tf, out, ctx, ok


def r240(d, depth=12, tfs=(5, 15), holds=(15, 60)):
    """ลำดับ 12 แท่ง M5 หรือ M15 ล่าสุด · ต้นไม้บริบทแบบแถว 286 · ปีสอนเริ่ม 2012"""
    out = {}
    for tf in tfs: at, _, c, full = bars240(d.t, d.p, tf, depth); k = np.minimum(np.searchsorted(at, d.q), len(at) - 1); ok = (at[k] == d.q) & full[k] & (d.u > 0) & (d.at(d.q) == d.at(d.q)); out.update({(f"M{tf}", h): x for h, x in taught(d, k, c, ok, depth, holds).items()})
    return out


def base54(d):
    """17 ตัวแปรของ DE-1 ที่ปลายชั่วโมง 06–21 · หน่วยความเสี่ยงใช้ความแกว่ง 24 ชม. แทนกรอบเอเชีย เพื่อให้คำนวณได้ทุกชั่วโมง → จุดตัดสินใจ, ตัวแปร, เวลาออก 16:50 นิวยอร์ก, เฉลย"""
    from dir_features import FEATS, compute_features, session_derived
    from opportunity_unit_v4 import make_triggers
    use = [i for i, f in enumerate(FEATS) if f not in ("tdir", "tdir_x_ret15")]; q, X = [], []; day = d.t // DAY; u, f = np.unique(day, return_index=True); f = np.r_[f, len(day)]; old = None
    for a, b in zip(f[:-1], f[1:]):
        o, h, l, c = d.P[:, a:b]; tm = d.t[a:b] % DAY
        if old:                                                                                                      # คำนวณเฉพาะชั่วโมงที่มีแท่งครบ 240 แท่งก่อนหน้า ไม่ดูว่าวันนั้นจะยาวเท่าไร
            for hh in range(6, 22):
                i = int(np.searchsorted(tm, hh * 60)) - 1
                if i >= 240 and hh * 60 - tm[i] - 1 <= 5 and d.v[a + i] > 0: S = session_derived(o[:i + 1], h[:i + 1], l[:i + 1], c[:i + 1]); lt, st = make_triggers(h[:i + 1], l[:i + 1], c[:i + 1], *old, "both", 60); q.append(day[a] * DAY + hh * 60); X.append(np.array(compute_features(h[:i + 1], l[:i + 1], c[:i + 1], lt, st, *S, i, *old, d.v[a + i] * DAY ** .5 * c[i], 1), float)[use])
        if b - a > 300: old = (h.max(), l.min())
    q, X = np.array(q), np.array(X); e = d.cap.next(q); i, j = np.searchsorted(d.t, q), np.searchsorted(d.t, e); good = (j < len(d.t)) & d.cap.open(q); i, j = np.minimum(i, len(d.t) - 1), np.minimum(j, len(d.t) - 1); good &= (d.t[i] - q <= 5) & (d.t[j] - e <= 5); return q, X, e, np.where(good, np.clip((d.P[0][j] / d.P[0][i] - 1) / (d.vol(q) * np.sqrt(e - q)), -5, 5), np.nan)


def ridge1(X, y):
    """ridge โทษ 1 เท่าของแนวทแยงเฉลี่ย"""
    def fit(tr, te, Y): m, s = X[tr].mean(0), X[tr].std(0) + 1e-9; A = (X[tr] - m) / s; S = A.T @ A; return ((X[te] - m) / s) @ np.linalg.solve(S + np.trace(S) / len(S) * np.eye(len(S)), A.T @ (y[tr] - y[tr].mean()))
    return fit


def r54(d): q, X, e, y = base54(d); return {("", "END"): (q, walk(q, y, e, np.isfinite(X).all(1), ridge1(X, y)))}
def r51(d): q, X, e, y = base54(d); X = np.c_[X, q // 60 % 24].astype(np.float32); return {("", "END"): (q, walk(q, y, e, np.isfinite(X).all(1), lambda tr, te, Y: I.tree(X, y, tr, te)))}


def asia(d, q, back=1):
    """high low 00:00–08:00 ของวันที่แท่งปิดล่าสุดอยู่ · แท่ง 23:59 ตัดสินใจตอนเที่ยงคืน จึงต้องถอยหนึ่งนาทีก่อนหาวัน (back = 0 คือโค้ดผิดเดิม ใช้ทดสอบเท่านั้น)"""
    m = (q - back) // DAY * DAY; a, b = np.searchsorted(d.t, m), np.searchsorted(d.t, m + 480); return np.array([d.P[1][i:j].max() for i, j in zip(a, b)]), np.array([d.P[2][i:j].min() for i, j in zip(a, b)])


def asia_check():
    """ราคาทำมือ: ทะลุกรอบที่แท่ง 23:59 ต้องได้กรอบของวันเดิม ทั้งวันที่มีวันถัดไปและวันที่ไม่มี · โค้ดผิดเดิมต้องไม่ผ่านทั้งสองแบบ"""
    from types import SimpleNamespace as N
    from sig_more import events
    day = 15300 * DAY; one = lambda k, hi, lo: (day + k * DAY + np.arange(DAY), np.r_[np.full(480, hi), np.full(960, (hi + lo) / 2)], np.r_[np.full(480, lo), np.full(960, (hi + lo) / 2)])
    def world(*days): t, h, l = (np.concatenate(x) for x in zip(*days)); c = (h + l) / 2; e = t == day + DAY - 1; h, c = np.where(e, 1506., h), np.where(e, 1505., c); return N(t=t, P=np.stack([c, h, l, c]))
    q = np.array([day + DAY]); want = (np.array([1502.]), np.array([1498.])); end = []
    for w in (world(one(0, 1502., 1498.), one(1, 1600., 1590.)), world(one(0, 1502., 1498.), one(1, 1700., 1400.)), world(one(0, 1502., 1498.))):
        assert (int(q[0]), 1) in [e[:2] for e in events(w.t, w.P)["ทะลุ"]], "ราคาทำมือไม่มีเหตุทะลุตอนเที่ยงคืน"; assert np.array_equal(asia(w, q), want), "แถว 033 ใช้กรอบของวันอื่น"
        try: end.append(np.array_equal(asia(w, q, 0), want))
        except ValueError: end.append(False)
    assert end == [False] * 3, "จับโค้ดผิดเดิมไม่ได้"; print("033 กรอบตอนเที่ยงคืน: ของวันเดิม · โค้ดผิดเดิมถูกจับ 3 แบบ", flush=True)


def r33(d, keep=1):
    """เส้นตรงบนการวิ่ง 5 15 60 240 นาที ระยะจากกรอบ ความกว้างกรอบ ผันผวน 60 นาที ชั่วโมง ณ แท่งปิดทะลุ · หันตามฝั่งที่ทะลุ · บวกค่าเฉลี่ยของผลตอนสอนคืน เพราะค่านี้คือคำตอบว่าทะลุแล้วไปต่อหรือกลับ (keep = 0 คือโค้ดผิดเดิม ใช้ทดสอบเท่านั้น)"""
    from sig_more import events
    x = np.array([e[:2] for e in events(d.t, d.P)["ทะลุ"]]); x = x[np.argsort(x[:, 0], kind="stable")]; q, s = x[:, 0], x[:, 1].astype(float); u = d.vol(q); k = np.searchsorted(d.t, q) - 1; hi, lo = asia(d, q); r = np.r_[0., np.diff(d.p)]
    X = np.stack([(d.at(q) - d.at(q - n)) * s / (u * n ** .5) for n in (5, 15, 60, 240)] + [np.log(np.where(s > 0, d.P[3][k] / hi, lo / d.P[3][k])) / u, np.log(hi / lo) / u / 480 ** .5, np.array([r[max(i - 59, 0):i + 1].std() for i in k]) / u, q // 60 % 24], 1); y, z = d.label(q, 60, u); y = y * s; f = ridge1(X, y); return {("", 60): (q, walk(q, y, z, np.isfinite(X).all(1), lambda tr, te, Y: f(tr, te, Y) + keep * y[tr].mean()) * s)}


def break_check():
    """ราคาจำลองที่วิ่งแล้วไปต่อ และที่วิ่งแล้วกลับ: แถว 033 ต้องเรียนได้ว่าทะลุแล้วตามหรือสวน อย่างน้อย 90% ของไม้ · โค้ดผิดเดิมต้องไม่ผ่าน"""
    from sig_more import events
    for b in (.15, -.15):
        d = Data(*follow_world(b), jobs=np.arange(15310, 16300, 30) * DAY + 930); x = np.array([e[:2] for e in events(d.t, d.P)["ทะลุ"]]); side = x[np.argsort(x[:, 0], kind="stable")][:, 1]; got = []
        for keep in (1, 0): q, s = r33(d, keep)["", 60]; k = s != 0; got.append(float((np.sign(s[k]) == side[k] * np.sign(b)).mean()))
        print(f"033 แรง {b:+.2f} · เข้าฝั่งที่ถูก {got[0]:.0%} · โค้ดผิดเดิม {got[1]:.0%} · {int(k.sum())} ไม้", flush=True); assert got[0] >= .9 > got[1], "แถว 033 ไม่ได้เรียนว่าทะลุแล้วไปต่อหรือกลับ"


def r304(d): return trees(d, d.X, (15, 60), shift=1)


def r241(d):
    """วิธี ข ของ MA-1: ต้นไม้เดียวเรียนทองกับ EURUSD USDJPY ให้น้ำหนักแต่ละตลาดเท่ากัน · 15 ตัวแปรจากราคาปิด หันตามทิศ 15 นาที"""
    import lightgbm as lgb, r12_cells as R
    Ms = [R.market(d.t, d.p, d.q, {})] + [R.market(o.k - 1, o.p, grid(o.k - 1, 15)) for o in (d.other["eurusd"], d.other["usdjpy"])]; B = [R.shape(M) for M in Ms]; out = {}
    for h in (15, 60):
        y, z = d.label(d.q, h, d.u); L = [y * B[0][1]] + [np.clip(M["r"][h] * w / (M["V"] * h ** .5), -5, 5) for M, (_, w, _) in zip(Ms[1:], B[1:])]; end = [z] + [M["dec"] + h for M in Ms[1:]]
        def fit(tr, te, Y):
            cut = d.q[te[0]] // DAY * DAY; T = [tr] + [np.flatnonzero(b[2] & np.isfinite(l) & (e < cut) & (M["yr"] >= 2012) & (M["yr"] < Y)) for M, b, l, e in zip(Ms[1:], B[1:], L[1:], end[1:])]; T = [(k, i) for k, i in enumerate(T) if len(i)]; n = sum(len(i) for _, i in T); w = np.concatenate([np.full(len(i), n / len(T) / len(i)) for _, i in T])
            return lgb.train(I.LGB, lgb.Dataset(np.concatenate([B[k][0][i] for k, i in T]), np.concatenate([L[k][i] for k, i in T]), weight=w, params=dict(max_bin=63, verbose=-1)), I.ROUNDS).predict(B[0][0][te], num_threads=1)
        out["", h] = (d.q, walk(d.q, L[0], z, B[0][2], fit) * B[0][1])
    return out


def linear(d, X, holds, ok, scaled=False):
    """ridge · โทษเลือกด้วยหนึ่งในสี่ท้ายของปีสอน"""
    out = {}
    for h in holds:
        y, z = d.label(d.q, h, d.u)
        def solve(tr, te, w): f = np.isfinite(X[tr]); n = np.maximum(f.sum(0), 1); A = np.where(f, X[tr], 0.); m = A.sum(0) / n; s = np.sqrt((np.where(f, A - m, 0.) ** 2).sum(0) / n) + 1e-9; Z = lambda x: np.clip(np.nan_to_num((x - m) / s), -5, 5); A = Z(X[tr]); return Z(X[te]) @ np.linalg.solve(A.T @ A + w * len(A) * np.eye(A.shape[1]), A.T @ (y[tr] - y[tr].mean()))
        def fit(tr, te, Y): a, b = late(tr); a = a[z[a] < d.q[b[0]]]; W = (.001, .01, .1); return solve(tr, te, W[int(np.argmax([gain(solve(a, b, w), y[b]) for w in W]))])
        out[h] = walk(d.q, y, z, ok, fit, scale=d.u * h ** .5 if scaled else None)
    return out


def r265(d):
    X = feats(d, Q.TFS); y, z = d.label(d.q, 15, d.u); s = walk(d.q, y, z, (np.arange(len(d.q)) > 400) & (d.u > 0), lambda tr, te, Y: I.tree(X, y, tr, te)); return {("", h): (d.q, s) for h in (3, 5)}


def r309(d): X = more(d, moves(d, ("usdjpy",), (5, 15, 60, 240))).astype(float); X[:, ODD] *= d.way[:, None]; X[:, 21:] *= d.way[:, None]; return {("", h): (d.q, s) for h, s in linear(d, X, (15, 60), np.isfinite(X[:, :7]).all(1) & (d.way != 0) & (d.u > 0)).items()}


def r316(d, scaled=False):
    B = (0, 5, 15, 30, 60, 120, 240, 480, 960, 1440); P = np.stack([d.p[np.maximum(d.k - b, 0)] for b in B], 1); u = np.where(d.u > 0, d.u, np.nan); X = (P[:, :-1] - P[:, 1:]) / (u[:, None] * np.sqrt(np.diff(B))); ok = (d.k > 1440) & (d.u > 0); H = (5, 15, 60); back = ranks(d.q, np.where(ok, -np.nan_to_num(X[:, 0]), 0.))
    return {**{("เรียนน้ำหนัก", h): (d.q, s) for h, s in linear(d, X, H, ok, scaled).items()}, **{("สวน 5 นาทีล่าสุด", h): (d.q, back) for h in H}}


RUN = {"265": r265, "309": r309, "316": r316, "54": r54, "232": r232, "237": r237, "250": r250, "314": r314, "255": r255, "255RL": rl, "268": r268, "286": r286, "240": r240, "300": r300, "290": r290, "296": r296, "251": r251, "051": r51, "033": r33, "304": r304, "241": r241}


def selftest(names):
    """ตัดข้อมูลพอดีนาทีตัดสินใจสามจุด เหลือแท่งที่เพิ่งเปิด (ราคาปิดล่าสุด 1 tick): คะแนนทุกจุดรวมจุดสุดท้ายต้องเหมือนเดิม · วิธีที่จงใจเห็นอนาคตต้องถูกจับได้
    RL บนราคาสุ่มแทบไม่เปิดไม้เมื่อคิดต้นทุน จึงตรวจซ้ำแบบไม่คิดต้นทุนให้มีไม้จริง"""
    from sig_bars import fake
    from sig_more import events
    asia_check(); bars0_check(); break_check() if not names or "033" in names else None; q = np.arange(1, 90 * DAY, 60); g = np.random.default_rng(2); same = ranks(q, np.full(len(q), .3)); two = ranks(q, np.where(np.arange(len(q)) % 20 == 7, .5, -.3)); mix = ranks(q, g.normal(0, 1, len(q))); late60 = q > 60 * DAY
    assert not pick(q, same, .1).any() and np.array_equal(pick(q, two, .05)[late60] != 0, (np.arange(len(q)) % 20 == 7)[late60]) and abs((pick(q, mix, .05)[late60] != 0).mean() - .05) < .02, "อันดับเมื่อคะแนนเท่ากัน"
    t, P, V, X = fake(first=15300, n=1000); jobs = (np.arange(15310, 16300, 30) * DAY + 930); full, bad = Data(t, P, V, X, jobs), []; g = np.random.default_rng(5); lo = t[0] + 740 * DAY; ev = np.array([e[0] for e in events(t, P)["ทะลุ"]]); hr = full.q[(full.q % 60 == 0) & (full.q % DAY >= 360) & (full.q % DAY <= 1260)]
    cuts = [int(g.choice(x[x > lo])) for x in (full.q, hr, ev)]; print("จุดตัด", cuts, flush=True); part = [(cut, Data(np.r_[t[k], cut], np.c_[P[:, k], np.full(4, P[3][k][-1])], np.r_[V[k], 1.], {n: tuple(x[a[0] <= cut] for x in a) for n, a in X.items()}, jobs)) for cut in cuts for k in [t < cut]]
    def peek(d): n = len(d.q); return {("", 15): (d.q, np.nan_to_num(d.label(d.q, 15, d.u)[0]))}
    def peek5(d): return {("", 15): (d.q, np.where(np.isfinite(d.label(d.q, 15, d.u)[0]), 1., 2.))}                 # รู้แค่ว่าจะมีราคาข้างหน้าไหม
    for n, fn in [("เห็นผล", peek), ("เห็นว่ามีราคา", peek5)] + [(n, RUN[n]) for n in names or RUN] + ([("RL ไม่คิดต้นทุน", lambda d: rl(d, 0, 0))] if not names or "255RL" in names else []):
        s = time.time(); a = fn(full); s = time.time() - s; wrong = set(); assert not n.startswith("RL") or (a["", "rule"][1] != 0).mean() > .2, "RL ไม่มีไม้ให้ตรวจ"
        for cut, d in part:
            for key, (r, y) in fn(d).items():
                q, x = a[key]; m = r <= cut; r, y = r[m], y[m]; i = np.isin(q, r); ok = np.isfinite(x).all() and (cut not in q or cut in r) and np.array_equal(q[q <= cut], r) and np.allclose(x[i], y, atol=1e-6)
                if not ok: wrong.add(key)
        for key, (q, x) in a.items(): z = pick(q, x, .05); m3 = ((q - 1) // DAY).astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12 // 3; print(f"{n} {key[0]} {key[1]} · จุด {len(q)} มีคะแนน {float((x != 0).mean()):.2f} เลือก {int((z != 0).sum())} ({' '.join(f'{(z[(m3 == i) & (x != 0)] != 0).mean():.1%}' if ((m3 == i) & (x != 0)).any() else '-' for i in range(4))} ต่อไตรมาส) · ซื้อ {float((z[z != 0] > 0).mean()) if z.any() else float('nan'):.2f} · {'ขึ้นกับอนาคต' if key in wrong else 'ตรง'} · {s:.0f} วินาที", flush=True)
        bad += ([] if wrong else [(n, "จับไม่ได้")]) if n.startswith("เห็น") else [(n, k) for k in wrong]
    print("SELFTEST", "FAIL" if bad else "PASS", bad); return 1 if bad else 0


def follow_world(b=.05, seed=8):
    """ราคาจำลองที่วิ่ง 15 นาทีแล้วไปต่อ: แรงต่อนาที = b × ความแกว่ง × tanh(การวิ่ง 15 นาที ÷ ความแกว่งของมัน)"""
    from sig_bars import bridge, cents, fake
    t, P, V, X = fake(seed, n=1000); g = np.random.default_rng(seed); n = len(t); z = np.repeat(np.exp(g.normal(0, .4, n // 97 + 1)), 97)[:n]; e = (g.normal(0, 1, n) * z).tolist(); z = z.tolist(); c = [0.] * n; f = 1 / 15 ** .5
    for i in range(1, n): c[i] = c[i - 1] + 2e-4 * (e[i] + b * z[i] * np.tanh((c[i - 1] - c[max(i - 16, 0)]) / 2e-4 / z[i] * f))
    c = np.log(1500) + np.array(c); o = np.r_[c[0], c[:-1]]; return t, cents(np.exp(np.stack([o, *bridge(o, c, 2e-4 * np.array(z), seed), c]))), V, X


def planted(names):
    """ทุกวิธีต้องหารูปแบบที่ฝังไว้เจอ: ผลเฉลี่ยของไม้แรงสุด 5% (ถึงสิ้นวัน 10% · แถว 033 ทุกไม้ ตามที่ใช้กับทอง) เกิน 3 เท่าของความคลาด หน่วยความแกว่ง"""
    d = Data(*follow_world(.15), jobs=np.arange(15310, 16300, 30) * DAY + 930); bad = []; r = np.nan_to_num((d.at(d.q) - d.at(d.q - 15)) / d.u); late_ = year(d.q - 1) > year(d.q[:1])[0]
    RUN["สูตรที่รู้คำตอบ"] = lambda d: {("", h): (d.q, ranks(d.q, np.where(late_, r, 0))) for h in (15, 60, 240, "END")}
    for n in ["สูตรที่รู้คำตอบ"] + (names or [x for x in RUN if x[0] != "ส"]):
        for (v, h), (q, s) in RUN[n](d).items():
            if h == "rule": z, y = s.astype(int), d.label(q, 15)[0]
            elif h == "END": e = d.cap.next(q); i, j = (np.minimum(np.searchsorted(d.t, x), len(d.t) - 1) for x in (q, e)); y = (d.P[0][j] / d.P[0][i] - 1) / (d.vol(q) * np.sqrt(e - q)); z = pick(q, s, .1)
            else: z, y = pick(q, s, 1. if n == "033" else .05), d.label(q, h)[0]
            k = (z != 0) & np.isfinite(y); x = (z * y)[k]; day = q[k] // DAY; m = x.mean() if len(x) else 0.; c = np.unique(day, return_inverse=True)[1] if len(x) else []; se = np.sqrt((np.bincount(c, x - m) ** 2).sum()) / len(x) if len(x) else 9.; ok = m > 3 * se; bad += [] if ok else [(n, v, h)]; print(f"{n} {v} {h} · ไม้ {len(x)} · เฉลี่ย {m:.3f} · คลาด {se:.3f} · {'เจอ' if ok else 'ไม่เจอ'}", flush=True)
    print("PLANTED", "ไม่เจอ" if bad else "เจอครบ", bad)


if __name__ == "__main__" and sys.argv[1:2] == ["--selftest"]: sys.exit(selftest(sys.argv[2:]))
if __name__ == "__main__" and sys.argv[1:2] == ["--planted"]: planted(sys.argv[2:])
