"""Systems B, C (delay 0) and S (delays 0 1 2) walked through several years without a break; blind.py and blind_s.py are used as they are.
usage: years_blind.py <in.pkl> <out.pkl>     in.pkl as before, with years = [2015, 2016, ...] and rnd = {year: channels x 2}
out: W = {year: (expected gain, average hold)}, system = {(set, system, delay): rows of (entry bar, exit bar, side, gross, net .39, net .28,
     channel that opened it, furthest stop in $ at PRICE, [channels that opened or extended it], channel that closed it by a switch or None)}; channels are positions in C, ids = their names
B and C are walked by the loop of S with extending and switching turned off (the tests show the same trades as blind.run_system)
env ALT="name=value,..." takes the names of blind.OPT, blind_s.OPT and of OPT below"""
import os, sys, copy, pickle, datetime as dt
import numpy as np

OPT = dict(edge=0,        # signal given before midnight of 1 January and still young after it: 0 = weight, side and hold of the new year, 1 = not used, 2 = those of the year of the signal
           carry=0)       # gain still expected from a trade of S held into the new year: 0 = as fixed when it was opened or extended, 1 = times new weight / old weight of its channel and side
rest = []
for kv in filter(None, os.environ.get("ALT", "").split(",")):
    k, v = kv.split("=")
    if k in OPT:
        OPT[k] = int(v)
    else:
        rest.append(kv)
os.environ["ALT"] = ",".join(rest)
import blind as B
import blind_s as S

FIRST = B.ymin
PlainVoices, PlainTrade = S.Voices, S.Trade


def year_of(m):
    return (dt.date(1970, 1, 1) + dt.timedelta(int(m) // B.DAY)).year


def walk(M, C, fix, swing, yearly, system, delay=0, tell=""):
    """yearly = {year: (expected gain, average hold, fuse)}"""
    years = sorted(yearly)
    assert years == list(range(years[0], years[-1] + 1)), "the years must follow each other"
    N = copy.copy(M)
    if system == "C":
        N.mult = np.zeros(M.n)                               # only used for the cost in the decision, which is then zero
    one = {y: PlainVoices(N, C, w, h, f, swing, fix) for y, (w, h, f) in yearly.items()}
    live = {y: set(v.live) for y, v in one.items()}

    class Voices:
        """the voices of the year in which the decision is made"""
        def __init__(s, *a):
            s.live = sorted(set().union(*live.values()))

        def __call__(s, m, new):
            y = year_of(m)
            v = one[y]
            now = {c: a for c, a in new.items() if c in live[y]}
            if not any(a[0] == m for a in now.values()):     # no new signal of a channel used this year: no decision
                return None
            old = [c for c, a in now.items() if year_of(a[0]) != y]
            if old and OPT["edge"] == 1:
                now = {c: a for c, a in now.items() if c not in old}
            elif OPT["edge"] == 2:
                old = [c for c, a in new.items() if year_of(a[0]) in one and year_of(a[0]) != y]
                if old:
                    v = copy.copy(v)
                    v.w, v.pick, v.hold = v.w.copy(), v.pick.copy(), v.hold.copy()
                    for c in old:
                        u = one[year_of(new[c][0])]
                        v.w[c], v.pick[c], v.hold[c] = u.w[c], u.pick[c], u.hold[c]
                        now.pop(c, None)
                        if c in u.live:
                            now[c] = new[c]
            return v(m, now)

    class Trade(PlainTrade):
        def left(s, m):
            r, a, b = super().left(m), year_of(s.t0), year_of(m)
            if OPT["carry"] and a != b:
                c = s.chans[-1]
                side = one[a].pick[c]
                r *= yearly[b][0][c, side] / yearly[a][0][c, side]
            return r

    keep, off = dict(S.OPT), system != "S"
    S.Voices, S.Trade = Voices, Trade
    S.ymin = lambda y: FIRST(years[-1] + 1 if y > years[0] else y)                 # one long year from the first to the last
    if off:
        S.OPT.update(extend=0, switch=0)
    try:
        rows, _, _ = S.run_s(M, C, yearly[years[0]][0], yearly[years[0]][1], None, swing, fix, delay, Y=years[0], tell=tell)
    finally:
        S.Voices, S.Trade, S.ymin = PlainVoices, PlainTrade, FIRST
        S.OPT.update(keep)
    return [tuple(r) for r in rows]


def main(src, dst):
    with open(src, "rb") as f:
        Z = pickle.load(f)
    here = os.path.dirname(os.path.abspath(__file__))
    M = B.Market(Z["t"], Z["P"], Z["sp"], Z["hours"], B.load_slip(os.environ.get("SLIP", os.path.join(here, "slip.csv"))))
    C, years = Z["C"], sorted(int(y) for y in Z["years"])
    B.say("bars", M.n, "channels", len(C), "years", years, "options", B.OPT, S.OPT, OPT)
    fix, own = B.own_distances(C), []
    for i, c in enumerate(C):
        s, dec, mine = np.asarray(c["s"], np.int64), np.asarray(c["dec"], np.int64), []
        for v in (1, -1):
            r = B.alone(M, c, fix.get(i), v)
            k = B.one_at_a_time(dec, r["free"], r["ok"])
            mine.append(dict(side=s[k] * v, **{a: r[a][k] for a in ("e", "x", "why", "gross")}))
        own.append(mine)
    W = {y: B.weights(M, C, own, y) for y in years}
    swing, out = B.Swing(M, Z["news"]), {}
    for tag in ("จริง", "สุ่ม"):
        yearly = {}
        for y in years:
            w = W[y][0] if tag == "จริง" else np.asarray(Z["rnd"][y], float)
            assert w.shape == W[y][0].shape, w.shape
            yearly[y] = (w, W[y][1], B.Fuse(B.overlap(M, own, np.where(w[:, 1] > w[:, 0], 1, 0), y)))
        for name, d in (("B", 0), ("C", 0), ("S", 0), ("S", 1), ("S", 2)):
            out[tag, name, d] = walk(M, C, fix, swing, yearly, name, d, tell=f"{name}{d}")
    with open(dst, "wb") as f:
        pickle.dump(dict(W=W, system=out, ids=[c["id"] for c in C]), f)
    B.say("written", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
