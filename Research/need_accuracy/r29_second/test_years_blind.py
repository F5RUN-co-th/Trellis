"""years_blind by hand around 1 January, and whole runs against blind.py and blind_s.py
usage: test_years_blind.py [mutants]"""
import sys, os, types, pickle, subprocess
import numpy as np
import blind as B, blind_s as S
B.say = S.say = lambda *a: None
QUIET = "mutants" in sys.argv
P = B.PRICE
SL = B.load_slip("slip.csv")
NY16 = B.ymin(2016)


def small(vol3=9.):
    """flat price, minutes from 28 Dec 2015 00:00 on; minute 0 of the cases = 1 Jan 2016 00:00"""
    n = 7 * 1440
    M = B.Market(np.arange(n) + NY16 - 4 * 1440, np.full((4, n), P), np.ones(n), np.zeros(24), (SL[0], SL[1] * 0)); M.vol[:] = vol3 / P / 2
    return M


def tests(Y):
    bad, cnt = [], [0]

    def eq(name, a, b):
        cnt[0] += 1
        ok = a == b
        if not ok: bad.append(name)
        if not QUIET: print("ok  " if ok else "FAIL", name, "" if ok else (a, b))

    def go(sig, w15, w16, system="B", delay=0, **opt):
        """sig = (decision, exit, side) per channel, minutes from the new year; w = weights with the signal (negative = against)"""
        M = small()
        C = [dict(id=i, row=i, pool="O", kind="plain", hold=60, dec=np.array([d]) + NY16, s=np.array([s]), out=np.array([o]) + NY16) for i, (d, o, s) in enumerate(sig)]
        f = lambda w: (np.c_[np.maximum(w, 0.), np.maximum(-np.array(w, float), 0.)], np.full((len(C), 2), 60.), B.Fuse(np.eye(len(C))))
        keep = dict(Y.OPT); Y.OPT.update(opt)
        r = Y.walk(M, C, {}, lambda a, b: 1., {2015: f(w15), 2016: f(w16)}, system, delay)
        Y.OPT.update(keep)
        return [(int(M.t[q[0]] - NY16), int(M.t[q[1]] - NY16), q[2], q[6], q[8]) for q in r]

    # weights change at 00:00 exactly
    eq("23:59 uses 2015", go([(-1, 59, 1)], [.5], [0.]), [(-1, 59, 1, 0, [0])]); eq("00:00 does not", go([(0, 60, 1)], [.5], [0.]), [])
    eq("00:00 uses 2016", go([(0, 60, 1)], [0.], [.5]), [(0, 60, 1, 0, [0])]); eq("23:59 does not", go([(-1, 59, 1)], [0.], [.5]), [])
    eq("side of the year", [go([(m, m + 60, 1)], [.5], [-.5])[0][2] for m in (-1, 0)], [1, -1])
    # held over the new year: kept to its own exit, the next one waits for it
    eq("held over the new year", go([(-30, 30, 1), (5, 65, 1), (30, 90, 1)], [.5, .5, .5], [.5, .5, .5]), [(-30, 30, 1, 0, [0]), (30, 90, 1, 2, [2])])
    eq("held although its channel has no weight any more", go([(-30, 30, 1)], [.5], [0.]), [(-30, 30, 1, 0, [0])])
    # .3 of 23:58 and .2 of 00:01 (3 minutes old: .3*57/60 = .285): .485 enters; not used: .2 does not; own year: 2015 gives .3, 2016 gives 0
    s = [(-2, 58, 1), (1, 61, 1)]
    eq("young signal over midnight, new weights", go(s, [0., 0.], [.3, .2]), [(1, 58, 1, 0, [0])])
    eq("the same, not used", go(s, [0., 0.], [.3, .2], edge=1), [])
    eq("the same, weights of its own year", [go(s, [w, 0.], [v, .2], edge=2) for w, v in ((0., .3), (.3, 0.))], [[], [(1, 58, 1, 0, [0])]])
    eq("new weight zero: the old signal is silent", go(s, [.3, 0.], [0., .2]), [])
    eq("a minute with a signal of an unused channel only is no decision", go([(-2, 58, 1), (1, 61, 1)], [0., .3], [.5, 0.]), [])
    # C enters at .01, B not
    eq("C and B", [go([(5, 65, 1)], [.01], [.01], k) for k in "CB"], [[(5, 65, 1, 0, [0])], []])
    # S: g .6 at 23:30, out 00:30. at 00:00 half is left: .3. offer against it w - .39
    s = [(-30, 30, 1), (0, 60, -1)]
    eq("S switches in the new year", [len(go(s, [.6, 0.], [0., w], "S")) for w in (.68, .70)], [1, 2])
    # other reading: weight of channel 0 doubles, .6 is left: .98 no, 1.00 yes; weight gone: 0 left, .40 is enough
    eq("S, what is left times new / old weight", [len(go(s, [.6, 0.], [v, w], "S", carry=1)) for v, w in ((1.2, .98), (1.2, 1.), (0., .38), (0., .40))], [1, 2, 1, 2])
    eq("S extends over the new year", go([(-30, 30, 1), (0, 90, 1)], [.6, 0.], [0., .5], "S"), [(-30, 90, 1, 0, [0, 1])])
    eq("S, delay 1 over midnight", go([(-1, 59, 1)], [.5], [0.], "S", 1), [(0, 59, 1, 0, [0])])
    eq("B does not extend or switch", go(s, [.6, 0.], [0., 3.]), [(-30, 30, 1, 0, [0])])
    eq("blind_s is left as it was", (S.OPT["extend"], S.OPT["switch"], S.ymin(2016) == NY16, S.Voices.__module__), (1, 1, True, "blind_s"))
    return bad, cnt[0]


def big():
    """a bar every 5 minutes from 08:00 to 20:00 (so that entries 1 and 2 minutes late find a price), June 2013 to March 2016, signals that know a little of what comes, so that weights are positive"""
    rng = np.random.default_rng(12)
    d = np.arange(B.ymin(2013) // 1440 + 150, B.ymin(2016) // 1440 + 60); d = d[(d + 3) % 7 < 5]
    t = (d[:, None] * 1440 + np.arange(480, 1200, 5)).ravel(); n = len(t)
    Cl = 1300 * np.exp(np.cumsum(rng.normal(0, .0007, n))); O = np.r_[1300, Cl[:-1]]
    C = []
    for i in range(14):
        k = np.sort(rng.choice(n - 20, 1500, replace=False)); fwd = np.where(Cl[k + 4] > O[k], 1, -1)
        C.append(dict(id=f"c{i}", row=300 + i // 2, pool="IO"[i % 2], kind=("plain", "plain", "flip", "target", "limit", "trail", "plain")[i % 7], dec=t[k],
                      s=np.where(rng.random(1500) < .62, fwd, -fwd), out=t[k] + rng.integers(3, 40, 1500) * 5, hold=45, first=2013, learn=False, report=False))
    return dict(t=t, P=np.array([O, np.maximum(O, Cl) * 1.0002, np.minimum(O, Cl) * .9998, Cl]), sp=rng.uniform(.2, .4, n), hours=np.full(24, .3), news=[np.zeros(0, int)] * 3,
                C=C, count=dict(I=1, O=1)), {y: rng.uniform(0, 1.5, (14, 2)) for y in (2015, 2016)}


def whole():
    Z, rnd = big(); out, bad = {}, []
    def go(name, prog, z, alt=""):
        pickle.dump(z, open("y_in.pkl", "wb"))
        r = subprocess.run([sys.executable, "-B", prog, "y_in.pkl", "y_out.pkl"], env=dict(os.environ, ALT=alt, PYTHONIOENCODING="utf8"), capture_output=True)
        assert r.returncode == 0, r.stderr.decode("utf8")[-900:]
        out[name] = pickle.load(open("y_out.pkl", "rb"))
    def eq(name, ok, more=""):
        print("ok  " if ok else "FAIL", name, more); bad.extend([] if ok else [name])
    go("b", "blind.py", dict(Z, rnd=rnd[2015]), "sysc=1"); go("s", "blind_s.py", dict(Z, rnd=rnd[2015]))
    for y in ([2015], [2016], [2015, 2016]): go(tuple(y), "years_blind.py", dict(Z, years=y, rnd=rnd))
    one, two, nxt = out[(2015,)], out[(2015, 2016)], out[(2016,)]
    for tag in ("จริง", "สุ่ม"):
        for k in "BC": a, b = [r[:7] for r in one["system"][tag, k, 0]], out["b"]["system"][tag, k]; eq(f"2015 alone, {ascii(tag)} {k} = blind.py", a == b and len(a) > 20, len(a))
        for d in (0, 1, 2): a, b = one["system"][tag, "S", d], [tuple(r) for r in out["s"]["system"][tag, "S", d]]; eq(f"2015 alone, {ascii(tag)} S{d} = blind_s.py", a == b and len(a) > 20, len(a))
        for k in one["system"]:
            if k[0] != tag: continue
            a, b, c = one["system"][k], two["system"][k], nxt["system"][k]
            i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            before = sum(Z["t"][r[0]] < NY16 for r in b)
            j, q = next(((j, q) for j, x in enumerate(b) for q, y in enumerate(c) if x[0] == y[0] and x == y), (None, None))
            eq(f"two years, {ascii(tag)} {k[1]}{k[2]}: 2015 the same but for the trade held over, then the same as 2016 alone", i >= before - 1 and j is not None and b[j:] == c[q:] and len(b) - j > 10, (len(b), before, i, j))
    eq("weights of each year", all(np.array_equal(two["W"][y][i], z["W"][y][i], equal_nan=True) for y, z in ((2015, one), (2016, nxt)) for i in (0, 1)) and not np.array_equal(two["W"][2015][0], two["W"][2016][0]))
    eq("weights of 2015 = blind.py", all(np.array_equal(one["W"][2015][i], out["b"]["W"][2015][i], equal_nan=True) for i in (0, 1)))
    for f in ("y_in.pkl", "y_out.pkl"): os.remove(f)
    return bad, 22


if not QUIET:
    import years_blind
    bad, cnt = tests(years_blind); b2, c2 = whole()
    print("checks", cnt + c2, "failed", len(bad + b2)); sys.exit(int(len(bad + b2) > 0))
src = open("years_blind.py", encoding="utf8").read()
MUT = {"nothing broken": ("", ""), "weights of the year of the first bar": ("            y = year_of(m)\n            v = one[y]", "            y = years[0]\n            v = one[y]"),
       "weights change an hour late": ("            y = year_of(m)\n            v = one[y]", "            y = max(year_of(m - 60), years[0])\n            v = one[y]"),
       "cost in the decision of C": ('N.mult = np.zeros(M.n)', 'N.mult = N.mult'), "B extends and switches": ("S.OPT.update(extend=0, switch=0)", "pass"),
       "unused channel makes a decision": ("if not any(a[0] == m for a in now.values()):", "if False:"), "blind_s left changed": ("        S.OPT.update(keep)\n", ""),
       "carry always on": ('if OPT["carry"] and a != b:', "if a != b:"), "old signals dropped": ('if old and OPT["edge"] == 1:', "if old:"),
       "last year cut off": ("FIRST(years[-1] + 1 if", "FIRST(years[-1] if")}
missed = []
for name, (a, b) in MUT.items():
    assert not a or src.count(a) == 1, name
    S.OPT.update(extend=1, switch=1)
    m = types.ModuleType("m"); m.__file__ = "years_blind.py"; exec(compile(src.replace(a, b) if a else src, "mutant", "exec"), m.__dict__)
    try: bad, _ = tests(m)
    except Exception as e: bad = [f"stopped: {type(e).__name__}"]
    print(f"{name}: {len(bad)} failed", bad[:3])
    if bool(bad) != bool(a): missed.append(name)
print("faults", len(MUT) - 1, "missed", missed); sys.exit(int(len(missed) > 0))
