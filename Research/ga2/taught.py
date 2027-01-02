"""GA-2, the learners of C2, C3 (lines), C4 (trees of row 051 that can split) and E1 (trees with mirrored rows). Rules: cells.py (DC8, C4, E1). The walk through the years, the ranks and the fits are those of GA-1 (learn.py)
d = learn.Data or anything with t, P (open high low close), cap, vol(q), label(q, h)"""
import numpy as np
import signals                                    # puts the folders of the older code on the path
import learn as L, in2_combo as I


def to_close(d, q):
    """result from the decision to 16:50 New York in units of the risk of that time, as learn.base54 -> (result or nan, minute it ends)"""
    e = d.cap.next(q); last = len(d.t) - 1; i, j = np.searchsorted(d.t, q), np.searchsorted(d.t, e); ok = (j <= last) & d.cap.open(q); i, j = np.minimum(i, last), np.minimum(j, last); ok &= (d.t[i] - q <= 5) & (d.t[j] - e <= 5)
    u = d.vol(q)
    with np.errstate(all="ignore"): return np.where(ok & (u > 0), np.clip((d.P[0][j] / d.P[0][i] - 1) / (u * np.sqrt(e - q)), -5, 5), np.nan), e


def lines(d, q, X, hold, top=.1):
    """C2, C3 -> side or 0 of every decision. hold = 60 or "close\""""
    y, z = to_close(d, q) if hold == "close" else d.label(q, hold); return L.pick(q, L.walk(q, y, z, np.isfinite(X).all(1), L.ridge1(X, y)), top)


def branches(d, q, X, hold, top=.1, leaf=152):
    """C2, C3, the trees beside the line -> side or 0. 152 rows in a leaf = 1,000 x 14 / 92 decisions a day, as C4; no mirrored rows: all eight features turn with the price, and mirrored trees cannot see what gives the same side both ways"""
    y, z = to_close(d, q) if hold == "close" else d.label(q, hold); Z = X.astype(np.float32); return L.pick(q, L.walk(q, y, z, np.isfinite(X).all(1), lambda tr, te, Y: tree(Z, y, tr, te, leaf)), top)


def tree(X, y, tr, te, leaf=I.LGB["min_data_in_leaf"]):
    """the trees of GA-1, but every tree sees all columns: their share of .2 leaves one column a tree when there are fewer than eight, and then a column without a direction can never matter"""
    import lightgbm as lgb; p = dict(I.LGB, feature_fraction=1., min_data_in_leaf=leaf); return lgb.train(p, lgb.Dataset(X[tr], y[tr], params=dict(max_bin=63, verbose=-1)), I.ROUNDS).predict(X[te], num_threads=p["num_threads"])


def mirrored(d, q, X, hold, odd=(0, 1, 2), top=.05):
    """E1 -> side or 0. Every row teaches once more with the signs of the directed features and of the result turned round, as learn.r290"""
    y, z = d.label(q, hold); R = X.copy(); R[:, list(odd)] *= -1; n = len(X); Z = np.r_[X, R].astype(np.float32); yy = np.r_[y, -y]
    def fit(tr, te, Y): s = tree(Z, yy, np.r_[tr, tr + n], np.r_[te, te + n]); return (s[:len(te)] - s[len(te):]) / 2
    return L.pick(q, L.walk(q, y, z, np.isfinite(X).all(1), fit), top)


def several(d, top=.1, leaf=174):
    """C4 -> decisions, side or 0, minute it ends. Row 051 of GA-1 (17 features and the hour) with 174 rows in a leaf (1,000 x 16 / 92, decisions a day) and every column in every tree"""
    q, X, e, y = L.base54(d); X = np.c_[X, q // 60 % 24].astype(np.float32); return q, L.pick(q, L.walk(q, y, e, np.isfinite(X).all(1), lambda tr, te, Y: tree(X, y, tr, te, leaf)), top), e
