"""GA-2, the learners of D1-D4: the model of row 290 (trees with mirrored rows, hold 60) taught on other days. Rules: cells.py, days: more.py
One model = taught on results finished before its guard (the last 60 decision days before the day of training), scores the guard and the days it is used on; the strongest 5% are ranked against the 60 days before, among scores of the same model, as learn.walk"""
import numpy as np
import more as M
from signals import DAY
from trades import one


def first_days(days):
    """first decision day of every year after the first one"""
    y = days.astype("M8[D]").astype("M8[Y]"); return days[1:][y[1:] != y[:-1]]


class Base:
    """d = learn.Data (q, X, way, u, label) -> what row 290 learns from: 21 features not turned with the trend, and every row once more with the signs of the directed ones and of the result turned round"""
    def __init__(self, d, h=60, fit=None):
        import learn as L, in2_combo as I
        X = d.X.copy(); X[:, L.ODD] *= d.way[:, None].astype(np.float32); R = X.copy(); R[:, L.ODD] *= -1; n = len(X); self.Z, self.q = np.r_[X, R], d.q; self.ok = np.isfinite(X[:, :7]).all(1) & (d.way != 0) & np.isfinite(d.u); self.y, self.z = d.label(d.q, h, d.u); self.day = (d.q - 1) // DAY; self.days = np.unique(self.day[self.ok & (L.year(d.q - 1) >= 2012)]); self.rank = L.ranks
        def trees(tr, te, w):
            import lightgbm as lgb
            yy = np.r_[self.y[tr], -self.y[tr]]; b = lgb.train(I.LGB, lgb.Dataset(self.Z[np.r_[tr, tr + n]], yy, weight=None if w is None else np.r_[w, w], params=dict(max_bin=63, verbose=-1)), I.ROUNDS); s = b.predict(self.Z[np.r_[te, te + n]], num_threads=I.LGB["num_threads"]); return (s[:len(te)] - s[len(te):]) / 2
        self.fit = fit or trees

    def model(self, train, end, last=None, half=None):
        """the model of day `train`, used on days [train, end) -> (rows, raw scores) of its guard and of those days; None = not enough days. last = D1, half = D2"""
        u = self.days[self.days < train]
        if M.teach(self.days, train, last) is None: return None
        first = u[-60:][0]; tr = self.ok & np.isfinite(self.y) & (self.day >= self.days[0]) & (self.day < train)
        if len(np.unique(self.day[tr])) < 200: return None
        tr &= self.z <= first * DAY
        if last: tr &= np.isin(self.day, M.teach(self.days, train, last))
        tr = np.flatnonzero(tr); te = np.flatnonzero(self.ok & (self.day >= first) & (self.day < end)); w = None if half is None else M.decay(self.days, train, half)[np.searchsorted(self.days, self.day[tr])]; return te, self.fit(tr, te, w)

    def scores(self, trains, last=None, half=None):
        """a new model on every day of `trains` -> signed rank of every decision, 0 = no model"""
        s = np.zeros(len(self.q)); stop = self.days[-1] + 1
        for a, b in zip(trains, [*trains[1:], stop]):
            m = self.model(a, b, last, half)
            if m is not None: x = np.zeros(len(self.q)); x[m[0]] = m[1]; k = self.day >= a; s[k] = self.rank(self.q, x)[k]
        return s

    def yearly(self, **kw): return self.scores(first_days(self.days), **kw)
    def quarterly(self): q = M.quarters(self.days, self.days[0], self.days[-1]); return self.scores(q[q > self.days[0]])


def strongest(x, top=.05):
    """the strongest of these scores among themselves -> side or 0; equal sizes have the middle rank of their group"""
    a = np.abs(x); w = np.sort(a); r = (np.searchsorted(w, a, "right") + np.searchsorted(w, a, "left")) / 2 / max(len(w), 1); return np.where(r >= 1 - top - 1e-12, np.sign(x), 0).astype(int)


class Daily:
    """results before costs per decision day of the trades of these signals, one trade at a time · desk, cap = trades.Desk, sig_bars.Cap"""
    def __init__(self, desk, cap, q, hold=60):
        i, j, why = desk.open(q, q + hold); self.ok = (why == 0) & cap.open(q) & (q + hold <= cap.next(q)); i, j = (np.where(self.ok, v, 0) for v in (i, j)); k = np.flatnonzero(self.ok); self.q, self.g, self.free = q, {1: np.zeros(len(q)), -1: np.zeros(len(q))}, {1: np.zeros(len(q), np.int64), -1: np.zeros(len(q), np.int64)}
        R = desk.both(i[k], j[k], plan=q[k] + hold - desk.t[i[k]])
        for s in (1, -1): g, _, _, x, st = R[s]; self.g[s][k] = g; self.free[s][k] = np.where(st > 0, desk.t[x] + 1, np.minimum(desk.t[x], q[k] + hold))

    def __call__(self, rows, side, days):
        """-> one value per day of `days`, nan = no trade"""
        k = (side != 0) & self.ok[rows]; r, s = rows[k], side[k]; out = np.full(len(days), np.nan)
        if len(r): p = one(self.q[r], np.where(s > 0, self.free[1][r], self.free[-1][r]), np.zeros(len(r), int)); g = np.where(s > 0, self.g[1][r], self.g[-1][r])[p]; d = np.searchsorted(days, (self.q[r[p]] - 1) // DAY); n = np.bincount(d, minlength=len(days)); out = np.where(n > 0, np.bincount(d, g, len(days)), np.nan)
        return out


def watched(b, daily, top=.05):
    """D4 -> signed rank of every decision, days of the alarms, days of training. As the base until the first alarm. From then on every training (the day after an alarm, every new year) uses the days after the last alarm, at least 250; no model that year = no watch"""
    s = np.zeros(len(b.q)); days = b.days; alarms, trains = [], []; Y = first_days(days)
    for a, end in zip(Y, [*Y[1:], days[-1] + 1]):
        use = days[(days >= a) & (days < end)]; made, al = [], []
        def model(k, d):
            day = use[d]; m = b.model(day, end, M.since(days, day, use[al[-1]] if al else alarms[-1] if alarms else None)); g = days[days < day][-60:]; made.append((day, m))
            if m is None: return [], np.full(len(use) - d, np.nan)
            rows, x = m; old = b.day[rows] < day; full = np.zeros(len(b.q)); full[rows] = x; r = b.rank(b.q, full); made[-1] = (day, r); new = rows[~old]; side = np.where(np.abs(r[new]) >= 1 - top - 1e-12, np.sign(r[new]), 0).astype(int); return daily(rows[old], strongest(x[old], top), g), daily(new, side, use[d:])
        _, tr = M.watch(len(use), [], model, al); alarms += use[al].tolist(); trains += [int(a), *use[tr].tolist()]
        for day, r in made:
            if r is not None: k = (b.day >= day) & (b.day < end); s[k] = r[k]
    return s, alarms, trains
