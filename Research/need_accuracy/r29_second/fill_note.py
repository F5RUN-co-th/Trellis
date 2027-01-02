"""Profit of every system Win can choose when both legs pay the spread of the first tick of the minute, not the mean of the whole minute (r29_fill_plan.md · fixed before gold is opened).
usage: fill_note.py width <M1 folder> <folder of ask_<year>.npz> <new folder>      part A, before the opening: how wide the first tick is, and one number per bar for part B · no direction, no profit
       fill_note.py list <folder of the opening> <M1 folder> <folder of part A> [dollars per month, or -] [names]      part B, after `second` and `counts` have agreed: every system of the list, in its order, then the names Win orders besides the list
       fill_note.py try <folder of a rehearsal> <M1 folder>      simulated price only: every kept file is read, its bars and costs must be the ones of the run, equal spreads must change nothing
       fill_note.py --selftest [wrong]
The recorded profit at $0.39 stays the base, so the level of cost is the one of GA-1; only the difference of the first tick is added (MB-469, MB-470).
ask_<year>.npz comes from Research/find/ask_minutes.py. Changes no file of the run."""
import csv, hashlib, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, ".."); sys.path[:0] = [os.path.join(R, "r29"), os.path.join(R, "..", "..", "Scripts"), HERE]
import clock, market as K
YEARS = range(2012, 2021); BASE, TOL = "ฐาน", 1e-5; hours = lambda: np.array([float(r.split(",")[1]) for r in open(os.path.join(R, "db1_cost.csv")).read().split()[1:]])
stamp = lambda t: hashlib.sha256(np.asarray(t, np.int64).tobytes()).hexdigest()[:16]
stop = lambda why: (_ for _ in ()).throw(SystemExit("STOP " + why))


def middle(t, sp, back=20, age=40):
    """usual spread of every bar: the median of the same clock minute on the `back` bars before, as in market.times but before the floor · nan = no history · second value: the spread market.times used for the bar"""
    ok = np.isfinite(sp) & (sp > 0); s = sp[np.maximum.accumulate(np.where(ok, np.arange(len(sp)), 0))]; k = np.lexsort((t, t % K.DAY)); x, g, u = s[k], (t % K.DAY)[k], t[k]; j = np.arange(back, len(x)); q = (g[j - back] == g[j]) & (u[j] - u[j - back] <= age * K.DAY)
    w = np.lib.stride_tricks.sliding_window_view(x, back)[:-1]; med = np.concatenate([np.median(w[a:a + 200000], 1) for a in range(0, len(w), 200000)]); out = np.full(len(t), np.nan); out[k[j[q]]] = med[q]; return out, s


def gaps(t, a, f, table):
    """per bar: how far the mid price moves (dollars of that day), how much half the cost grows (dollars at PRICE) when the first tick f replaces the mean a · nan where f is not known"""
    med, used = middle(t, a); times = lambda x: np.where(np.isfinite(med), np.maximum(x / med, 1.), 1.)
    if not np.array_equal(times(used), K.times(t, a)[0]): stop("the usual spread is not the one of market.times")
    return (f - a) / 2, K.half(t, times(np.where(f > 0, f, used)) - times(used), table, .39)


def redo(O, half, move, more, i, x, side, gross, net, far, inside):
    """i x = bars of entry and exit · far = stop distance in dollars · inside = entered within the minute (rows 259, 285)
    → change of the entry (price, cost), change of the exit (price, cost), exit at the open of a minute?"""
    at_open = np.abs(side * (O[x] - O[i]) / O[i] * K.PRICE - gross) <= TOL; at_open = np.where(inside, net > -far + TOL, at_open); z = at_open & ~inside
    if (bad := z & (np.abs(gross - net - half[i] - half[x]) > TOL)).any(): stop(f"{bad.sum()} trades have another cost than these bars and this table give")
    into = np.where(inside, 0., -side * move[i] / O[i] * K.PRICE), np.where(inside, 0., -more[i]); out = np.where(at_open, side * move[x] / O[i] * K.PRICE, 0.), np.where(at_open, -more[x], 0.)
    if not all(np.isfinite(v).all() for v in (*into, *out)): stop("a trade has no first tick")
    return into, out, at_open


def story(name, t, i, x, far, net, lo, into, out, at_open, inside, wide):
    """the lines Win reads, and the answer"""
    d = sum(into) + sum(out); n = len(net); new = net.mean() + d.mean(); blind = inside & ~at_open; five = np.isin(t[i], wide); k = np.sort(d)[:max(1, n // 100)]; part = lambda v: f"{v.mean():+.3f}"
    if 2 * inside.sum() > n: said = "คิดได้เฉพาะขาออก ขาเข้ายังไม่รู้" + ("" if new > 0 else " · เฉพาะขาออกก็ทำให้กำไรเฉลี่ยไม่เกินศูนย์แล้ว: กำไรมาจากราคาที่เข้าออกไม่ได้จริง")
    else: said = "กำไรเฉลี่ยยังมากกว่าศูนย์" if new > 0 else "กำไรเฉลี่ยไม่เกินศูนย์: กำไรมาจากราคาที่เข้าออกไม่ได้จริง"
    L = [f"{name}: {said} · ต่อไม้ที่ต้นทุน $0.39 จาก ${net.mean():+.3f} เป็น ${new:+.3f} · ขอบล่างเดิม ${lo:+.3f} บวกส่วนต่างเฉลี่ย = ${lo + d.mean():+.3f} (ประมาณ)",
         f"  ส่วนต่างเฉลี่ยต่อไม้: ราคากลางเลื่อน {part(into[0] + out[0])} · ต้นทุนขาเข้า {part(into[1])} · ต้นทุนขาออก {part(out[1])} · ไม้ 1% ที่เสียมากสุดเป็น {k.sum() / n:+.3f} ของยอดนี้",
         f"  ไม้ {n:,} · ออกที่ราคาเปิดนาที {at_open.sum():,} · ออกระหว่างนาที {(~at_open).sum():,} · เข้ากลางนาทีซึ่งขาเข้ายังไม่ได้คิด {inside.sum():,} (ในนี้ไม่ได้คิดทั้งสองขา {blind.sum():,})" + (f" · เข้า 18:05–18:09 นิวยอร์ก {five.sum():,} ไม้ ส่วนต่าง {part(d[five])}" if five.any() else "")]
    return L, new, said


def evening(t, zone="America/New_York"):
    """the minutes 18:05-18:09 in New York of every day, when the market opens again and the first entry is allowed"""
    return np.array([clock.server(zone, clock.E0 + clock.D.timedelta(int(d)), "18:05") + m for d in range(int(t[0]) // K.DAY - 1, int(t[-1]) // K.DAY + 1) for m in range(5)])


def width(m1, src, out):
    """one year at a time: the loader keeps every row as a list first"""
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    Z = [K.load(m1, [y]) for y in YEARS]; t, P, _, a = (np.concatenate([z[k] for z in Z], -1) for k in range(4)); del Z; yr = np.asarray(t, "M8[m]").astype("M8[Y]").astype(int) + 1970; f = np.full(len(t), np.nan); os.makedirs(out); L = []
    for y in YEARS:
        z = np.load(os.path.join(src, f"ask_{y}.npz")); k = yr == y; j = np.searchsorted(z["t"], t[k]); j = np.minimum(j, len(z["t"]) - 1)
        if not (z["t"][j] == t[k]).all(): stop(f"{y}: a bar has no tick")
        if (bad := np.abs(z["bo"][j] + a[k] / 2 - P[0][k]) > .0051).any(): stop(f"{y}: {bad.sum()} bars open at another bid")
        v = np.rint((z["ao"][j] - z["bo"][j]) * 1000).astype(int); f[k] = v / 1000; open(os.path.join(out, f"first_{y}.txt"), "x", newline="\n").write(f"{y} {k.sum()} {stamp(t[k])}\n" + "\n".join(map(str, v)) + "\n")
    med, used = middle(t, a); ok = np.isfinite(med); q = f / np.where(a > 0, a, np.nan); ny = evening(t); say = lambda x: " · ".join(f"{n} {np.nanpercentile(x, p):.2f}" for n, p in (("ค่ากลาง", 50), ("95%", 95), ("99%", 99)))
    row = lambda n, k: k.any() and L.append(f"{n}: {k.sum():,} นาที · กว้าง ÷ ค่าเฉลี่ยของนาที {say(q[k])} · กว้าง ÷ ค่าปกติ 20 วัน {say((f / med)[k & ok])} · tick แรกกว้างกว่าค่าเฉลี่ย {(f > a)[k].mean():.1%} · ผลต่างเฉลี่ย {np.mean((f - a)[k]) * 100:+.2f} เซนต์ต่อออนซ์")
    print("spread ของ tick แรกของนาที [ทองจริง Dukascopy 2012–2020 · ต้นทุนเท่านั้น ไม่มีทิศ ไม่มีกำไร]"); row("ทุกนาที", np.ones(len(t), bool)); row("18:05 นิวยอร์ก", np.isin(t, ny[::5])); row("18:05–18:09 นิวยอร์ก", np.isin(t, ny)); row("นาทีแรกหลังเว้นเกิน 30 นาที", np.r_[True, np.diff(t) > 30])
    for h in range(24): row(f"ชั่วโมง {h:02d} (เวลา server)", t // 60 % 24 == h)
    for y in YEARS: row(f"ปี {y}", yr == y)
    print("\n".join(L)); return 0


def first(folder, t):
    """the numbers of part A on the bars of this run"""
    yr = np.asarray(t, "M8[m]").astype("M8[Y]").astype(int) + 1970; f = np.full(len(t), np.nan)
    for y in YEARS:
        v = open(os.path.join(folder, f"first_{y}.txt")).read().split("\n"); k = yr == y
        if v[0] != f"{y} {k.sum()} {stamp(t[k])}" or len(v) != k.sum() + 2 or v[-1]: stop(f"first_{y}.txt does not belong to these bars")
        f[k] = np.array(v[1:-1], float) / 1000
    return f


def saved(home, name, r, x, t):
    """trades of one name from the saved files · r = its line in table.csv (None = system), x = its record in systems.json → bars, side, gross, net, stop, entered within the minute?"""
    p = os.path.join(home, "keep", (f"{r['id']}_{r['way']}" if r else name.split(" ")[1]) + "_39", "trades.csv"); q = list(csv.DictReader(open(p, encoding="utf-8"))); n = int(r["n"] if r else x["n"]); num = lambda c: np.array([float(y[c]) for y in q]); at = lambda c: np.array([np.datetime64(y[c], "m").astype(np.int64) for y in q])
    if len(q) != n: stop(f"{name}: {len(q)} trades in the file, {n} in the record")
    if (num("price") != round(K.PRICE, 6)).any(): stop(f"{name}: the run used another gold price than {K.PRICE}")
    ent, out, side, net, gross = at("entry"), at("exit"), num("side"), num("pnl"), num("pnl") + num("cost"); cell = [r["name"]] * n if r else None
    if not r:
        z = [y for y in csv.DictReader(open(os.path.join(home, "trades.csv"), encoding="utf-8-sig")) if y["ระบบ"] == name.split(" ")[1]]; col = lambda c: np.array([float(y[c]) for y in z])
        if len(z) != n or (col("นาทีเข้า") != ent).any() or (col("ฝั่ง") != side).any() or (np.abs(col("สุทธิ 0.39") - net) > TOL).any(): stop(f"{name}: the two saved files are not the same trades")
        out, gross, net, cell = col("นาทีออก").astype(np.int64), col("ก่อนต้นทุน"), col("สุทธิ 0.39"), [y["ช่อง"] for y in z]
    i, j = np.searchsorted(t, ent), np.searchsorted(t, out); j = np.minimum(j, len(t) - 1)
    if (t[i] != ent).any(): stop(f"{name}: an entry is not a bar")
    j = np.where(t[j] == out, j, i)                                                            # a single formula stopped in its own entry bar is saved one minute later, which may not exist
    return i, j, side, gross, net, num("stop"), np.array([within(c) for c in cell], bool)


within = lambda cell: cell.split(" ")[0] == "285" and "เข้านาทีถัดไป" not in cell or "คำสั่งรอ" in cell


def listed(out, m1, folder, cost=None, extra=()):
    import ga1_open as G, pick_note as P
    j = G.started(out); P.reviewed(j); done = os.path.join(os.path.dirname(os.path.abspath(out)), "ga1_after")
    if j["fake"] is not None: stop("simulated price: the spread of real ticks does not belong to it")
    for x in ("second", "counts"):
        if not os.path.exists(os.path.join(done, x + ".ok")): stop(f"`open_day.sh after {x}` has not agreed yet")
    names = [n for n, _ in P.listing(out, m1, cost)]; asked = [x for x in dict.fromkeys(extra) if x not in names]; home = G.home(out, BASE); T = {f"สูตรเดี่ยว {r['name']} {r['way']}": r for r in G.table_of(home)}; S = json.load(open(os.path.join(home, "systems.json"), encoding="utf-8"))["systems"]
    lost = [x for x in asked if x not in T and x not in [f"ระบบ {k}" for k, v in S.items() if v.get("n") and "lo39" in v]]; lost = lost or [x for x in asked if x in T and not os.path.exists(os.path.join(home, "keep", f"{T[x]['id']}_{T[x]['way']}_39", "trades.csv"))]
    if lost: stop(f"no saved trades under this name: {lost}")
    t, B, _, a = K.load(m1); f = first(folder, t); table = hours(); half = K.half(t, K.times(t, a)[0], table, .39); move, more = gaps(t, a, f, table); wide = evening(t); print(f"\n[{j['field']}] กำไรเมื่อใช้ spread ของ tick แรกของนาทีทั้งตอนเข้าและออก (ลำดับเดียวกับรายชื่อ · ระดับต้นทุนเดียวกับผลหลัก)")
    for k, n in enumerate(names + asked, 1):
        if n in asked: print(f"[{j['field']}] ตัวถัดไปไม่อยู่ในรายชื่อ คิดเพราะวินสั่งชื่อนี้")
        r = T.get(n); x = None if r else S[n.split(" ")[1]]; i, e, side, g, net, far, ins = saved(home, n, r, x, t); I, X, o = redo(B[0], half, move, more, i, e, side, g, net, far, ins); print(f"{k}. " + "\n".join(story(n, t, i, e, far, net, float((r or x)["lo39"]), I, X, o, ins, wide)[0]), flush=True)
    return 0


def rehearse(out, m1):
    """simulated price: the files have the real form, the first tick is made up"""
    import ga1_open as G, run29
    j = json.load(open(os.path.join(out, "start.json"), encoding="utf-8"))
    if j["fake"] is None: stop("real gold")
    home = G.home(out, BASE); t, _, _, a = K.load(m1); O = run29.path(len(t), *j["fake"])[0]; table = hours(); half = K.half(t, K.times(t, a)[0], table, .39); S = json.load(open(os.path.join(home, "systems.json"), encoding="utf-8"))["systems"]; n = bad = 0; seen = {}
    zero = gaps(t, a, a.copy(), table); twice = gaps(t, a, 2 * a, table); names = [(f"ระบบ {k}", None, x) for k, x in S.items() if x.get("n")] + [(f"สูตรเดี่ยว {r['name']} {r['way']}", r, None) for r in G.table_of(home) if os.path.exists(os.path.join(home, "keep", f"{r['id']}_{r['way']}_39", "trades.csv"))]
    for name, r, x in names:
        i, e, side, g, net, far, ins = saved(home, name, r, x, t); I, X, o = redo(O, half, *zero, i, e, side, g, net, far, ins); same = (sum(I) + sum(X) == 0).all(); I, X, o = redo(O, half, *twice, i, e, side, g, net, far, ins); n += 1; bad += not same
        if r is None or ins.any(): print(f"{name}: ไม้ {len(net):,} ออกที่ราคาเปิด {o.sum():,} เข้ากลางนาที {ins.sum():,} · spread เท่าเดิม = กำไรเท่าเดิม {'ใช่' if same else 'ไม่ใช่'}")
    print(f"TRY [{j['field']}] อ่านได้ {n} ตัว ต้นทุนตรงกับแท่งทุกตัว · กำไรเปลี่ยนเมื่อ spread เท่าเดิม {bad} ตัว", "FAIL" if bad or not n else "PASS"); return bad > 0 or not n


# ---------- self-test ----------
WRONG = {"side": ("-side * move[i] / O[i]", "side * move[i] / O[i]"), "mean for first": ("return (f - a) / 2, K.half(", "f = a; return (f - a) / 2, K.half("), "cost twice": ("-more[x], 0.)", "-2 * more[x], 0.)"), "next bar": ("out = np.where(at_open, side * move[x]", "x = x + 1; out = np.where(at_open, side * move[x]"),
         "exit inside the minute counted": ("np.where(at_open, -more[x], 0.)", "-more[x]"), "entry of row 285 counted": ("np.where(inside, 0., -more[i])", "-more[i]"), "machine fractions of the spread kept": ("f[k] = v / 1000", "f[k] = z[\"ao\"][j] - z[\"bo\"][j]"), "no floor": ("np.maximum(x / med, 1.)", "x / med * 1."), "usual spread of the first ticks": ("times(np.where(f > 0, f, used)) - times(used)", "K.times(t, f)[0] - times(used)"),
         "exit divided by its own price": ("side * move[x] / O[i]", "side * move[x] / O[x]"), "stop of an inside entry missed": ("net > -far + TOL", "net > -1e9"), "other cost not seen": ("half[x]) > TOL)", "half[x]) > 1e9)"),
         "unknown entry called good": ("if 2 * inside.sum() > n: said", "if False: said"), "missing tick passes": ("if not all(np.isfinite(v)", "if False and not all(np.isfinite(v)"), "another opening bid passes": ("> .0051).any(): stop(", "> 1e9).any(): stop("), "a bar without a tick passes": ("if not (z[\"t\"][j] == t[k]).all()", "if False"), "other bars pass": ("if v[0] != f\"{y} {k.sum()} {stamp(t[k])}\" or", "if"), "another price passes": ("if (num(\"price\") != round(K.PRICE, 6)).any()", "if False"),
         "files of other trades pass": ('if len(z) != n or (col("นาทีเข้า") != ent).any() or (col("ฝั่ง") != side).any() or', "if False and"), "count not compared": ("if len(q) != n:", "if False:"), "bars of another list of names": ("r = T.get(n); x = None", "r = T.get(names[0]); x = None"), "order of the steps": ("if not os.path.exists(os.path.join(done, x + \".ok\"))", "if False"), "counts not waited for": ("for x in (\"second\", \"counts\"):", "for x in (\"second\",):"), "ordered names left out": ("enumerate(names + asked, 1)", "enumerate(names, 1)"), "ordered system with too few days": (' if v.get("n") and "lo39" in v]', "]"), "unknown ordered name": ("if lost: stop(", "if False: stop("), "simulated price accepted": ("if j[\"fake\"] is not None: stop(\"simulated", "if False: stop(\"simulated")}


def selftest():
    import tempfile; bad = []; ok = lambda n, c: (print("ok  " if c else "BAD ", n), None if c else bad.append(n)); near = lambda a, b, e=1e-9: bool(np.all(np.abs(np.asarray(a) - b) <= e)); g = np.random.default_rng(4); table = hours()
    def halts(go, word):
        try: go(); return False
        except SystemExit as e: return word in str(e)
    D = np.arange(int(np.datetime64("2012-03-05", "D").astype(int)), int(np.datetime64("2012-05-12", "D").astype(int))); D = D[(D + 3) % 7 < 5]; t = (D[:, None] * 1440 + np.arange(60, 1380)).ravel(); n = len(t); a = np.round(.4 * np.exp(g.normal(0, .25, n)), 2); c = 1500 * np.exp(np.cumsum(g.normal(0, 3e-4, n))); O = np.r_[c[0], c[:-1]]; P = np.stack([O, np.maximum(O, c) * (1 + 1e-4), np.minimum(O, c) * (1 - 1e-4), c])
    half = K.half(t, K.times(t, a)[0], table, .39); W = K.Paths(t, P, half); i = np.arange(40000, n - 700, 97); j = i + g.integers(1, 600, len(i)); f = np.round(a * np.exp(g.normal(.2, .5, n)), 2); f[t % 1440 == 65] *= 3; f[::1000] = 0; med = middle(t, a)[0]
    for side in (1, -1):
        d = np.where(np.arange(len(i)) % 3 == 0, np.inf, .002); net, gross, x, st = W.result(i, j, d, side, 1e-5); far = np.where(np.isfinite(d), d, .01) * K.PRICE; no = np.zeros(len(i), bool); go = lambda f, ins=no, net=net, gross=gross, side=side, x=x, far=far: redo(O, half, *gaps(t, a, f, table), i, x, np.full(len(i), side), gross, net, far, ins)
        I, X, o = go(a.copy()); ok(f"{side:+d}: the same spread changes nothing", near(sum(I) + sum(X), 0, 0)); I, X, o = go(f); ok(f"{side:+d}: exits at the open and within the minute both occur", 50 < o.sum() < len(o) - 50 and not (o & st).all() and o[~st].all())
        h2 = half * 0 + np.maximum(table[t // 60 % 24], .39) / 2 * np.where(np.isfinite(med), np.maximum(np.where(f > 0, f, a) / med, 1), 1); bid = O - a / 2; e1, e2 = bid[i] + f[i] / 2, bid[x] + f[x] / 2; want = side * (e2 - e1) / O[i] * K.PRICE - h2[i] - h2[x]
        ok(f"{side:+d}: exits at the open equal the trade made again at the first ticks", near((net + sum(I) + sum(X))[o], want[o], 1e-8)); ok(f"{side:+d}: a stop within the minute keeps its exit, the entry pays", near((sum(I) + sum(X))[~o], (-side * (f[i] - a[i]) / 2 / O[i] * K.PRICE - h2[i] + half[i])[~o]) and near(sum(X)[~o], 0, 0))
        Q = P + (f - a) / 2; n2, _, x2, s2 = K.Paths(t, Q, h2).result(i, j, np.full(len(i), np.inf), side); k = o & ~st; room = np.abs((gross + I[0] + X[0]) * (f[i] - a[i]) / 2 / O[i]) * 1.01 + 1e-9; ok(f"{side:+d}: the same as market.Paths on the moved prices", k.sum() > 50 and (np.abs(n2 - net - sum(I) - sum(X))[k] <= room[k]).all())
        ins = np.arange(len(i)) % 2 == 0; I, X, o = go(f, ins); ok(f"{side:+d}: an entry within the minute is not counted, its exit in time is", near((I[0] + I[1])[ins], 0, 0) and (X[1][ins & o] != 0).any() and (np.abs(sum(X)[ins & (net <= -far)]) == 0).all() and (ins & (net <= -far)).any())
        ok(f"{side:+d}: another cost stops", halts(lambda: go(f, net=net - .01), "another cost")); nan = f.copy(); nan[i[7]] = np.nan; ok(f"{side:+d}: a missing tick stops", halts(lambda: go(nan), "no first tick"))
    k = t % 1440 == 65; m = gaps(t, a, f, table)[1]; ok("a first tick that is wide every day at the same minute costs more", m[k & np.isfinite(med)].mean() > .5 * table[1] / 2); i9 = np.array([40000, 41000]); one = np.ones(2); S = lambda inside, net: story("ก", t, i9, i9 + 5, one, net, 0., (one * -.1, one * -.1), (one * 0, one * -.1), one > 0, inside, evening(t))
    L, new, said = S(one < 0, one * .5); ok("the average and the answer", near(new, .2) and said == "กำไรเฉลี่ยยังมากกว่าศูนย์"); ok("no profit left is said", "ไม่เกินศูนย์" in S(one < 0, one * .2)[2]); ok("an entry that is not known is never called good", "ขาเข้ายังไม่รู้" in S(one > 0, one * .5)[2] and "ยังมากกว่า" not in S(one > 0, one * .5)[2])
    ok("18:05 in New York is 01:05 on the server, 00:05 in the weeks between the two clock changes", np.isin([int(np.datetime64(x, "m").astype(np.int64)) for x in ("2012-03-07T01:05", "2012-03-14T00:05", "2012-04-04T01:05")], evening(t)).all()); ok("which cells enter within the minute", [within(x) for x in ("285 · ก", "285 · ก · เข้านาทีถัดไป", "259 · คำสั่งรอ: ก", "45 · ก")] == [True, False, True, False])
    with tempfile.TemporaryDirectory() as T:
        global YEARS; keep, YEARS = YEARS, (2012,); v = np.rint(f * 1000).astype(int); p = os.path.join(T, "first_2012.txt"); put = lambda head, v: open(p, "w").write(head + "\n" + "\n".join(map(str, v)) + "\n"); put(f"2012 {n} {stamp(t)}", v); ok("the numbers of part A come back", near(first(T, t), f)); put(f"2012 {n} {stamp(t + 1)}", v); ok("numbers of other bars stop", halts(lambda: first(T, t), "does not belong"))
        import contextlib, io; m1, src = os.path.join(T, "m1"), os.path.join(T, "ask"); os.makedirs(m1); os.makedirs(src); bid = np.round(P - a / 2, 6); day = [str(np.datetime64(int(m), "m")) for m in t]; open(os.path.join(m1, "XAUUSD_M1_2012.csv"), "w").write("".join(f"{d[:10].replace('-', '.')}\t{d[11:]}:00\t{b[0]}\t{b[1]}\t{b[2]}\t{b[3]}\t9\t0\t{round(s * 100)}\n" for d, b, s in zip(day, bid.T.tolist(), a)))
        def part(move=0., drop=0):
            np.savez(os.path.join(src, "ask_2012.npz"), t=t[drop:], bo=bid[0][drop:] + move, ao=bid[0][drop:] + move + f[drop:]); o = os.path.join(T, f"w{len(os.listdir(T))}"); h = io.StringIO()
            try:
                with contextlib.redirect_stdout(h): width(m1, src, o)
            except SystemExit as e: return str(e), o, ""
            return "", o, h.getvalue()
        z, o, h = part(); all_ = h.split("\n")[1]; ok("part A writes one number per bar and the summary of these bars", not z and near(first(o, t), f) and f"{n:,} นาที" in all_ and f"{(f > a).mean():.1%}" in all_ and f"{np.mean(f - a) * 100:+.2f} เซนต์" in all_ and f"ค่ากลาง {np.median(f / a):.2f}" in all_ and h.count("ชั่วโมง ") == 22); ok("part A stops when the bars open at another bid", "another bid" in part(move=.02)[0]); ok("part A stops when a bar has no tick", "has no tick" in part(drop=3)[0]); YEARS = keep
        iso = lambda m: str(np.datetime64(int(m), "m")); net, gross, x, st = W.result(i, j, np.full(len(i), .002), 1, 1e-5); home = os.path.join(T, "h"); [os.makedirs(os.path.join(home, "keep", k)) for k in ("B_39", "c1_ตาม_39")]; cell = ["285 · ก" if q % 5 == 0 else "45 · ก" for q in range(len(i))]
        def files(price=K.PRICE, shift=0., less=0):
            for k in ("B_39", "c1_ตาม_39"): csv.writer(h := open(os.path.join(home, "keep", k, "trades.csv"), "w", encoding="utf-8", newline="")).writerows([["entry", "exit", "side", "pnl", "worst", "cost", "stop", "price", "lot"], *[[iso(t[p]), iso(max(t[q], t[p] + 1)), 1, f"{u:.6f}", 9, f"{w - u:.6f}", 8.264954, f"{price:.6f}", .01] for p, q, u, w in zip(i, x, net, gross)][less:]]); h.close()
            csv.writer(h := open(os.path.join(home, "trades.csv"), "w", encoding="utf-8-sig", newline="")).writerows([["ที่มา", "ระบบ", "นาทีเข้า", "นาทีออก", "ฝั่ง", "ก่อนต้นทุน", "สุทธิ 0.39", "สุทธิ 0.28", "ช่อง"], *[["x", "B", t[p], t[q], 1, w + shift, u + shift, 0, c] for p, q, u, w, c in zip(i, x, net, gross, cell)]]); h.close()
        files(); one = dict(id="c1", way="ตาม", name="45 · ก", n=len(i)); B, C = saved(home, "ระบบ B", None, dict(n=len(i)), t), saved(home, "สูตรเดี่ยว 45 · ก ตาม", one, None, t); ok("a system comes back from its two files", (B[0] == i).all() and (B[1] == x).all() and near(B[3], gross) and near(B[4], net) and B[6].sum() == sum(c[:3] == "285" for c in cell)); ok("a single formula comes back", (C[0] == i).all() and near(C[4], net, 1e-6) and not C[6].any())
        I, X, o = redo(O, half, *gaps(t, a, f, table), C[0], C[1], *C[2:]); I2, X2, o2 = redo(O, half, *gaps(t, a, f, table), i, x, np.ones(len(i)), gross, net, C[5], C[6]); ok("six decimals do not change a trade", (o == o2).all() and near(sum(I) + sum(X), sum(I2) + sum(X2)))
        try: import ga1_open as G, pick_note as N
        except ImportError: pass                                                               # said below
        else:                                                                                  # the whole command of the opening day, with bars of 2011 that have no first tick
            for y in range(2011, 2021): open(os.path.join(m1, f"XAUUSD_M1_{y}.csv"), "a").write("".join(f"2011.12.30\t10:{q:02d}:00\t1500\t1501\t1499\t1500\t9\t0\t40\n" for q in range(30)) if y == 2011 else "")
            put(f"2012 {n} {stamp(t)}", v); os.makedirs(os.path.join(T, "ga1_after")); [open(os.path.join(T, "ga1_after", x + ".ok"), "w").close() for x in ("second", "counts")]; json.dump(dict(systems=dict(B=dict(n=len(i), lo39=.1), A=dict(n=5, days=4))), open(os.path.join(home, "systems.json"), "w"))
            old = G.started, G.home, G.table_of, N.reviewed, N.listing; G.started, G.home, G.table_of, N.reviewed, N.listing = lambda o: dict(fake=None, field="x"), lambda o, b: home, lambda h: [dict(one, lo39="0.2")], lambda j: None, lambda *a: [("สูตรเดี่ยว 45 · ก ตาม", 1), ("ระบบ B", 1)]; h = io.StringIO(); YEARS = (2012,)
            with contextlib.redirect_stdout(h): code = listed(os.path.join(T, "ga1_gold"), m1, T)
            N.listing = lambda *a: [("สูตรเดี่ยว 45 · ก ตาม", 1)]; h2 = io.StringIO()
            with contextlib.redirect_stdout(h2): main(["list", os.path.join(T, "ga1_gold"), m1, T, "-", "ระบบ B", "สูตรเดี่ยว 45 · ก ตาม"])
            q2 = h2.getvalue().strip().split("\n"); ok("a name Win orders besides the list comes after it, once, and says so", sum(y.startswith(("1. ", "2. ", "3. ")) for y in q2) == 2 and any("ไม่อยู่ในรายชื่อ" in y and q2[u + 1].startswith("2. ระบบ B:") for u, y in enumerate(q2[:-1]))); ok("a name without saved trades stops", halts(lambda: listed(os.path.join(T, "ga1_gold"), m1, T, None, ["ระบบ Z"]), "no saved trades") and halts(lambda: listed(os.path.join(T, "ga1_gold"), m1, T, None, ["ระบบ A"]), "no saved trades"))
            G.started, G.home, G.table_of, N.reviewed, N.listing = old; YEARS = keep; q = h.getvalue().strip().split("\n"); u, w_ = net.mean(), sum(redo(O, half, *gaps(t, a, f, table), *B)[0]) + sum(redo(O, half, *gaps(t, a, f, table), *B)[1])
            ok("the whole command: names in the order of the list, each with its own new profit", code == 0 and len(q) == 7 and q[1].startswith("1. สูตรเดี่ยว 45 · ก ตาม:") and f"จาก ${u:+.3f} เป็น ${u + (sum(I) + sum(X)).mean():+.3f} · ขอบล่างเดิม $+0.200" in q[1] and q[4].startswith("2. ระบบ B:") and f"เป็น ${u + w_.mean():+.3f} · ขอบล่างเดิม $+0.100" in q[4] and f"เข้ากลางนาทีซึ่งขาเข้ายังไม่ได้คิด {B[6].sum():,}" in q[6])
        get = lambda: saved(home, "ระบบ B", None, dict(n=len(i)), t); files(price=4000); ok("another gold price stops", halts(get, "another gold price")); files(shift=.01); ok("files of two runs stop", halts(get, "not the same trades")); files(less=1); ok("a missing trade stops", halts(get, "in the record"))
    try: import ga1_open as G, pick_note as N
    except ImportError as e: print("skip the order of the steps:", e); bad.append("import")
    else:
        keep = G.started, N.reviewed, N.listing; N.reviewed = lambda j: None; N.listing = lambda *a: (_ for _ in ()).throw(SystemExit("STOP reached the list"))
        with tempfile.TemporaryDirectory() as T:
            G.started = lambda o: dict(fake=[3, .05], field="x"); go = lambda: listed(os.path.join(T, "ga1_gold"), "", ""); ok("a simulated result is refused", halts(go, "simulated price")); G.started = lambda o: dict(fake=None, field="x"); ok("before `second` it stops", halts(go, "has not agreed")); os.makedirs(os.path.join(T, "ga1_after")); open(os.path.join(T, "ga1_after", "second.ok"), "w").close(); ok("before `counts` it stops", halts(go, "after counts` has not agreed")); open(os.path.join(T, "ga1_after", "counts.ok"), "w").close(); ok("after both it goes on", halts(go, "reached the list"))
        G.started, N.reviewed, N.listing = keep; ok("this program is on the list the engineer vouches for", "r29_second/fill_note.py" in N.DOCS)
    print("SELFTEST", "FAIL" if bad else "PASS"); return len(bad) > 0


def wrong():
    import subprocess; from concurrent.futures import ThreadPoolExecutor; src = open(os.path.abspath(__file__), encoding="utf-8").read(); cut = src.index("# ---------- self-test"); missed = []
    def one(k, name, a, b):
        if a and src[:cut].count(a) != 1: missed.append(name + ": text not found once"); return
        p = os.path.join(HERE, f"fill_wrong_{os.getpid()}_{k}.py"); open(p, "x", encoding="utf-8").write(src[:cut].replace(a, b) + src[cut:] if a else src)
        try: r = subprocess.run([sys.executable, "-B", p, "--selftest"], capture_output=True, text=True, encoding="utf-8")
        finally: os.remove(p)
        if (r.returncode == 0) != (name == "unchanged"): missed.append(name)
        print(name, "exit", r.returncode, "|", "; ".join(x[5:80] for x in r.stdout.splitlines() if x.startswith("BAD"))[:200] or r.stderr.strip()[-160:], flush=True)
    with ThreadPoolExecutor(int(os.environ.get("PROCS", 3))) as pool: list(pool.map(lambda x: one(x[0], x[1][0], *x[1][1]), enumerate({"unchanged": ("", ""), **WRONG}.items())))
    print(f"{len(WRONG)} mistakes, missed {missed}", "FAIL" if missed else "PASS"); return len(missed) > 0


def main(a):
    if a[:1] == ["--selftest"] and a[1:] in ([], ["wrong"]): return wrong() if a[1:] else selftest()
    if a[:1] == ["width"] and len(a) == 4: return width(*a[1:])
    if a[:1] == ["list"] and len(a) >= 4: return listed(a[1], a[2], a[3], float(a[4]) if a[4:] and a[4] != "-" else None, a[5:])
    if a[:1] == ["try"] and len(a) == 3: return rehearse(*a[1:])
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
