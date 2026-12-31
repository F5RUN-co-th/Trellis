"""Does system S earn more than system B? Written from the rule text only.
usage: versus_s.py <in.pkl> <b.pkl> <s.pkl> <out.pkl>
trades: field 1 = exit bar, 4 = net at .39, 5 = net at .28 (counted from 0); S with delay 0 only
env ALT="name=value,..." switches a sentence that can be read in more than one way (see OPT); 0 = the reading used"""
import os, sys, math, pickle
import numpy as np
from scipy import stats

SHARE, YEARS, LEAST, ZERO, DAY, POWER = 0.004 / 61, 6, 30, 1e-6, 1440, 0.84
OPT = dict(show=0,      # money in the output: 0 = total, wide, lo, hi all per year; 1 = total and wide over the six years, lo and hi per year; 2 = all four over the six years
           short=0,     # fewer than 30 days or fewer than 30 weeks: 0 = either one makes the range endless, 1 = only the other one is used
           finddf=0)    # t in the smallest size found: 0 = the smaller number of periods - 1, 1 = that number itself
for kv in filter(None, os.environ.get("ALT", "").split(",")):
    k, v = kv.split("=")
    assert k in OPT, k
    OPT[k] = int(v)
HELPS, NOT, UNKNOWN = "ช่วยจริง", "ไม่ช่วย", "บอกไม่ได้"


def tvalue(df):
    """two-sided"""
    return float(stats.t.isf(SHARE / 2, df))


def periods(key, money):
    """sums of the periods whose difference is not zero"""
    if not len(key):
        return np.zeros(0)
    a = np.bincount(np.unique(key, return_inverse=True)[1].ravel(), money)
    return a[np.abs(a) > ZERO]


def half(a):
    """half range of the total; the mean is not taken away"""
    n = len(a)
    return math.inf if n < LEAST else math.sqrt((a ** 2).sum() * n / (n - 1)) * tvalue(n - 1)


def compare(t, b, s, field):
    """in dollars over the whole time"""
    bar = np.array([r[1] for r in s] + [r[1] for r in b], np.int64)
    money = np.array([r[field] for r in s] + [-r[field] for r in b], float)
    day = np.asarray(t, np.int64)[bar] // DAY
    days, weeks = periods(day, money), periods((day + 3) // 7, money)      # day 0 is a Thursday, so day 4 is a Monday
    w = [half(days), half(weeks)]
    if OPT["short"]:
        w = [a for a in w if a < math.inf] or [math.inf]
    total, wide = float(money.sum()), max(w)
    return dict(total=total, days=len(days), weeks=len(weeks), wide=wide, lo=total - wide, hi=total + wide)


def verdict(a, b):
    if a["lo"] > 0 and b["lo"] > 0:
        return HELPS
    return NOT if a["hi"] <= 0 and b["hi"] <= 0 else UNKNOWN


def smallest(r):
    """smallest true gain per year found 8 times in 10"""
    if r["wide"] == math.inf:
        return math.inf
    n = min(k for k in (r["days"], r["weeks"]) if k >= LEAST)
    return (r["wide"] + POWER * r["wide"] / tvalue(n - 1 + OPT["finddf"])) / YEARS


def shown(r):
    six = {0: (), 1: ("total", "wide"), 2: ("total", "wide", "lo", "hi")}[OPT["show"]]
    return {k: v if k in ("days", "weeks") or k in six else v / YEARS for k, v in r.items()}


def versus(t, b, s):
    r = {name: compare(t, b, s, f) for name, f in (("39", 4), ("28", 5))}
    return dict(say=verdict(r["39"], r["28"]), find=smallest(r["39"]), **{k: shown(v) for k, v in r.items()})


def main(src, fb, fs, dst):
    data = []
    for f in (src, fb, fs):
        with open(f, "rb") as h:
            data.append(pickle.load(h))
    t, b, s = data[0]["t"], data[1]["system"], data[2]["system"]
    tags = [k[0] for k in b if k[1] == "B"]
    assert tags and set(tags) == {k[0] for k in s if k[1] == "S" and k[2] == 0}, "the weights of B and S differ"
    out = {w: versus(t, b[w, "B"], s[w, "S", 0]) for w in tags}
    for w, r in out.items():
        print(w, len(b[w, "B"]), "B", len(s[w, "S", 0]), "S", r, flush=True)
    with open(dst, "wb") as h:
        pickle.dump(out, h)


if __name__ == "__main__":
    main(*sys.argv[1:5])
