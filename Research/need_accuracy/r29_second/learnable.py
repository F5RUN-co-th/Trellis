"""learnable.py: can the seven weak learning channels of GA-1 learn a trend that was planted? (r29_false_find_plan.md 8.15, draft 3) · made-up prices only, decides nothing about gold
usage (inside r29/):  learnable.py run <first> <last> <window> <k> <out.jsonl> [rows, e.g. 033,54]     worlds first..last-1; k = 0 is the no-trend world
                      learnable.py judge <folder of jsonl>   |   learnable.py --selftest
push per minute = k / sqrt(window) x volatility x tanh(move of the last <window> bars / its usual size). k below 1 keeps the price from running away.
control = the planted move itself, scored at the same decision points, holding time and top share as the method it is compared with"""
import collections, glob, hashlib, json, os, sys, time
import numpy as np
sys.path.insert(0, os.getcwd())
import false_find as F, learn as L
CODE = F.START + "/" + hashlib.sha256(open(__file__, "rb").read()).hexdigest()[:12]
DAY = L.DAY; WINDOWS, KS, NEED, WORLDS, FIRST, MAXCUT = (15, 60, 240, 1440), (.2, .4, .6), 16, 20, 100, 4
KEYS = {"54": [("", "END")], "051": [("", "END")], "033": [("", 60)], "232": [("", 60), ("", 240)], "255": [("Kalman", 60), ("topology", 60)]}
RUN = {**{n: L.RUN[n] for n in KEYS}, "255": lambda d: {**L.states255(d), **L.shape255(d)}}      # the third part of row 255 reads other markets and is not one of the seven channels

SHARE = {n: max(F.R.TOP.get(n, (.05,))) for n in KEYS}      # the share of the strongest signals that the same method trades on gold; rows 232 and 255 also trade the top 1%, which is not tested here


def world(seed, window, k):
    """learn.follow_world with a free window: the same numbers when window = 15 and k / sqrt(15) = b"""
    from sig_bars import bridge, cents, fake
    t, P, V, X = fake(seed, n=1000); g = np.random.default_rng(seed); n = len(t); z = np.repeat(np.exp(g.normal(0, .4, n // 97 + 1)), 97)[:n]; e = (g.normal(0, 1, n) * z).tolist(); z = z.tolist(); c = [0.] * n; f = 1 / window ** .5; b = k * f; tanh = np.tanh
    for i in range(1, n): c[i] = c[i - 1] + 2e-4 * (e[i] + (b * z[i] * tanh((c[i - 1] - c[max(i - window - 1, 0)]) / 2e-4 / z[i] * f) if b else 0.))
    c = np.log(1500) + np.array(c); o = np.r_[c[0], c[:-1]]; return t, cents(np.exp(np.stack([o, *bridge(o, c, 2e-4 * np.array(z), seed), c]))), V


def measure(d, q, s, h, top):
    """the same reading as learn.planted -> trades, mean, error, mean minutes held"""
    if h == "END": e = d.cap.next(q); i, j = (np.minimum(np.searchsorted(d.t, x), len(d.t) - 1) for x in (q, e)); y = (d.P[0][j] / d.P[0][i] - 1) / (d.vol(q) * np.sqrt(e - q)); z = L.pick(q, s, top); held = e - q
    else: z, y = L.pick(q, s, top), d.label(q, h)[0]; held = np.full(len(q), h)
    k = (z != 0) & np.isfinite(y); x = (z * y)[k]
    if not len(x): return 0, 0., 9., 0.
    m = x.mean(); c = np.unique(q[k] // DAY, return_inverse=True)[1]; return len(x), float(m), float(np.sqrt((np.bincount(c, x - m) ** 2).sum()) / len(x)), float(held[k].mean())


def one(seed, window, k, names=None):
    t, P, V = world(seed, window, k); d = L.Data(t, P, V, jobs=np.arange(15310, 16300, 30) * DAY + 930); p = d.p; r = p[window:] - p[:-window]; out = dict(seed=seed, code=CODE, window=window, k=k, span=float(np.ptp(p)), turns=int((np.diff(np.sign(r)) != 0).sum()), read={}, other={}, took={})
    for n in names or KEYS:
        a = time.time(); R = RUN[n](d); out["took"][n] = round(time.time() - a)
        for key in KEYS[n]:
            q, s = R[key]; i = np.searchsorted(t, q) - 1; name = f"{n} {key[0]} {key[1]}"
            def control(m): run = np.where(i >= m, p[np.maximum(i, 0)] - p[np.maximum(i - m, 0)], 0.) / d.vol(q); return measure(d, q, np.where(s != 0, L.ranks(q, np.nan_to_num(run)), 0), key[1], SHARE[n])
            out["read"][name] = [measure(d, q, s, key[1], SHARE[n]), control(window)]
            if not k: out["other"][name] = {m: control(m) for m in WINDOWS}      # no-trend world: the control of every window must stay silent
    return out


def judge(folder):
    W = collections.defaultdict(dict)
    for f in sorted(glob.glob(os.path.join(folder, "*.jsonl"))):
        for r in map(json.loads, open(f, encoding="utf-8")): c = (r["window"], r["k"]) if r["k"] else (0, 0.); assert r["seed"] not in W[c], (c, r["seed"]); W[c][r["seed"]] = r
    rev = {r["code"] for x in W.values() for r in x.values()}; assert len(rev) == 1, f"STOP more than one code: {rev}"
    zero = W.pop((0, 0.), {}); assert len(zero) >= WORLDS, f"no-trend worlds {len(zero)} of {WORLDS}"; zero = [zero[s] for s in sorted(zero)[:WORLDS]]; wide = 3 * np.median([r["span"] for r in zero]); names = list(zero[0]["read"]); hit = lambda x: x[1] > 3 * x[2]; err = {}; stop = False
    print(f"no-trend worlds {len(zero)} · price range allowed {wide:.3f}")
    for n in names: a = [sum(hit(r["read"][n][0]) for r in zero), max(sum(hit(r["other"][n][str(m)]) for r in zero) for m in WINDOWS)]; err[n] = float(np.median([r["read"][n][0][2] for r in zero])); stop |= max(a) > 1; print(f"  {n}: trades {np.median([r['read'][n][0][0] for r in zero]):.0f} · needs a mean above {3 * err[n]:.3f} · found by accident: method {a[0]}, control (worst window) {a[1]}")
    if stop: print("STOP the reading finds trends that are not there"); return 1
    print("| channel | window | k | highest mean possible | needed | method found | control would be found | answer |\n|---|---|---|---|---|---|---|---|")
    for n in names:
        held = float(np.median([r["read"][n][0][3] for r in zero]))
        for c in [(w, k) for w in WINDOWS for k in KS]:
            top = c[1] * (held / c[0]) ** .5; head = f"| {n} | {c[0]} | {c[1]} | {top:.3f} | {3 * err[n]:.3f} |"; X = W.get(c, {}); seeds = sorted(X); good = [s for s in seeds if X[s]["span"] <= wide][:WORLDS]; cut = sum(s < good[-1] for s in seeds if X[s]["span"] > wide) if good else len(seeds)
            if top < 3 * err[n]: print(head, "– | – | ตัดสินไม่ได้ ต้องได้มากกว่าที่แรงนี้ให้ได้ |"); continue
            if len(good) < WORLDS: print(head, f"– | – | ยังไม่ครบ {len(good)} จาก {WORLDS} |"); continue
            a, b = sum(hit(X[s]["read"][n][0]) for s in good), sum(y[1] > 3 * max(x[2], y[2]) for x, y in (X[s]["read"][n] for s in good));      # the control must pass with the error of the method
            print(head, f"{a} | {b} |", ("ตัดสินไม่ได้ ราคากว้างเกินบ่อย" if cut > MAXCUT else "ตัดสินไม่ได้ ไม้น้อยหรือแรงเล็กเกินไป" if b < NEED else "เรียนรูปแบบนี้ได้" if a >= NEED else f"เจอบางครั้ง ({a} จาก {WORLDS})" if a else f"ไม่เจอที่ขนาดนี้ (0 จาก {WORLDS})") + f" · ตัดทิ้ง {cut} |")
    return 0


def selftest():
    a = L.follow_world(.15, 8); b = world(8, 15, .15 * 15 ** .5); assert np.array_equal(a[1], b[1]) and np.array_equal(a[0], b[0]); print("ok   same world as learn.follow_world")
    span = {k: np.ptp(np.log(world(8, 1440, k)[1][3])) for k in (0., .6, 3.8)}; assert span[.6] < 3 * span[0.] < span[3.8], span; print("ok   k .6 stays inside three times the usual range, k 3.8 does not", {k: round(float(v), 2) for k, v in span.items()})
    import contextlib, io, tempfile
    def book(method, control, zero=0, span=.4, se=.03, own=None, code="a", quiet=0): return [dict(seed=FIRST + s, code=code, window=15, k=.6, span=span, turns=1, took={}, read={"x  60": [(300, .5 if s < method else 0., own or se, 60.), (300, .5 if s < control else 0., se, 60.)]}) for s in range(WORLDS)] + [dict(seed=FIRST + s, code="a", window=15, k=0., span=.4, turns=1, took={}, other={"x  60": {str(m): (300, .5 if m == 240 and s < quiet else 0., se, 60.) for m in WINDOWS}}, read={"x  60": [(300, .5 if s < zero else 0., se, 60.), (300, 0., se, 60.)]}) for s in range(WORLDS)]
    for name, rows, need in (("learns", book(16, 20), "เรียนรูปแบบนี้ได้"), ("15 of 20", book(15, 20), "เจอบางครั้ง (15"), ("0 of 20", book(0, 20), "ไม่เจอที่ขนาดนี้"), ("weak control", book(0, 15), "ไม้น้อยหรือแรงเล็ก"), ("accidents", book(16, 20, 2), "STOP"), ("wide price", book(16, 20, span=9.), "ยังไม่ครบ 0"), ("few trades", book(0, 0, se=.5), "ต้องได้มากกว่า"), ("method error too wide for the control", book(0, 20, own=.2), "ไม้น้อยหรือแรงเล็ก"), ("control of another window", book(16, 20, quiet=2), "STOP"), ("two codes", book(16, 20, code="b"), "STOP")):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "a.jsonl"), "w", encoding="utf-8") as f: f.writelines(json.dumps(r) + "\n" for r in rows)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                try: judge(d)
                except AssertionError as e: print(e)
        line = [x for x in out.getvalue().split("\n") if x.startswith("| x  60 | 15 | 0.6") or x.startswith("STOP")]; assert line and need in line[0], (name, line); print("ok  ", name)
    assert SHARE == {"54": .1, "051": .1, "033": 1., "232": .05, "255": .05}, SHARE; q = np.sort(np.random.default_rng(1).integers(0, 200 * DAY, 4000)); z = L.ranks(q, np.random.default_rng(2).normal(0, 1, 4000)); assert (L.pick(q, z, 1.) != 0).sum() == (z != 0).sum() > 2000; print("ok   shares are those of run29, row 033 takes every signal")
    print("SELFTEST PASS")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--selftest": selftest()
    elif a[0] == "judge": sys.exit(judge(a[1]))
    else:
        old = {json.loads(x)["seed"] for x in open(a[5], encoding="utf-8")} if os.path.exists(a[5]) else set()
        for s in range(int(a[1]), int(a[2])):
            if s in old: continue
            r = one(s, int(a[3]), float(a[4]), a[6].split(",") if a[6:] else None); open(a[5], "a", encoding="utf-8").write(json.dumps(r) + "\n"); print(s, a[3], a[4], r["took"], round(r["span"], 3), flush=True)
