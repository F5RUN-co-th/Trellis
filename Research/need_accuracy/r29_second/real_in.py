"""The trades of systems B, S, B0, S0 worked out again by the second program (blind.py, blind_s.py, years_blind.py) at full size, and compared with the files of the opening (plan 8.24 T5).
usage (inside r29/, env R29_PRICE = gold price of that folder):
  real_in.py all  <5 data paths> <folder of the opening> <ฐาน|ต่ำ25|สูง25> <new work folder>      send, walk, compare · last line SECOND SAME or SECOND DIFFERENT
  real_in.py send <5 data paths> <folder of the opening> <new folder>      bars and signals, from the frozen code · reads start.json only, never a result
  real_in.py walk <folder made by send>                                 the second program: weights and trades, nothing of the opening is read · env WALKS = processes (by free memory when not set)
  real_in.py cmp  <work folder> <folder of the opening> <price>
  real_in.py counts <work folder> <folder of the opening> <price>      three numbers shown beside the result: exits after a gap, stops in the minute C enters (MB-315), moving stops narrower than the spread
  real_in.py --selftest <slip.csv>                                      small made-up world: same trades as years_blind.main, same as the main code, wrong files noticed
Shared by both sides, so not checked here: signals, mid price, spread, news minutes, cost by hour, slip table. Not covered: system A, late entry, weights of 2015-2020 (only through the trades).
How full size fits (430 million trades of single channels): signals and single-channel trades lie in files that every process reads, sameness is counted in pieces of 8,192 bars, offers are made month by month in separate processes and used by B, C and S alike."""
import collections, csv, glob, json, os, pickle, sys, tempfile, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); YEARS = list(range(2015, 2021)); SETS = {"": False, "0": True}; MANY, PIECE = 400000, 8192
T0 = time.time(); say = lambda *a: print(f"[{time.time() - T0:7.0f}s {mem()} MB]", *a, flush=True)
KEYS = dict(dec="i4", s="i1", out="i4"); MADE = dict(e="i4", x="i4", side="i1", why="i1", gross="f8")
TAKE = ("row", "pool", "kind", "hold", "first", "learn", "report", "system", "same", "name")


def mem(): return next((int(x.split()[1]) // 1024 for x in open("/proc/self/status") if x.startswith("VmHWM")), 0) if os.path.exists("/proc/self/status") else 0


def store(w, C, T, price, field):
    """what the second program is given, as files · the tick cells of row 285 are not in the systems and have no bar price; their form "enter at the next minute" stays"""
    out = [c for c in C if c["kind"] == "tick"]; assert all(c["row"] == 285 for c in out); C = [c for c in C if c["kind"] != "tick"]; names = [c["name"] for c in C]; assert len(set(names)) == len(names), "two channels with one name"
    os.makedirs(T, exist_ok=True); files = {k: open(os.path.join(T, f"sig_{k}.bin"), "xb") for k in KEYS}; at, n, meta = {}, 0, []
    for i, c in enumerate(C):
        a = tuple(np.asarray(c[k]) for k in KEYS); key = tuple(id(c[k]) for k in KEYS); assert len({len(x) for x in a}) == 1 and (np.diff(a[0]) >= 0).all() and all(np.array_equal(x, x.astype(KEYS[k])) for k, x in zip(KEYS, a)), c["name"]
        if key not in at:
            at[key] = n, len(a[0]); n += len(a[0])
            for k, x in zip(KEYS, a): files[k].write(x.astype(KEYS[k]).tobytes())
        meta.append({**{k: c.get(k) for k in TAKE}, "id": i, "at": at[key]})
    [f.close() for f in files.values()]; Z = dict(t=np.asarray(w.t), P=np.asarray(w.P), sp=np.asarray(w.sp), hours=np.asarray(w.hours), news=w.news, C=meta, left=[c["name"] for c in out], price=price, field=field)
    with open(os.path.join(T, "in.pkl"), "xb") as f: pickle.dump(Z, f, protocol=4)
    say("channels", len(meta), "signals", n, "left out", len(out), Z["left"])


def view(p, kind): return np.asarray(np.memmap(p, dtype=kind, mode="r")) if os.path.getsize(p) else np.zeros(0, kind)


def given(T):
    with open(os.path.join(T, "in.pkl"), "rb") as f: Z = pickle.load(f)
    a = {k: view(os.path.join(T, f"sig_{k}.bin"), KEYS[k]) for k in KEYS}; Z["C"] = [{**c, **{k: a[k][c["at"][0]:sum(c["at"])] for k in KEYS}} for c in Z["C"]]; return Z


def send(data, top, T):
    import run29 as U, learn as L, market, real
    j = json.load(open(os.path.join(top, "start.json"), encoding="utf-8")); w = real.world(*data, fake=j["fake"]); say("bars", len(w.t), j["field"], "price", market.PRICE); store(w, U.cells(w, () if j["quick"] else tuple(L.RUN)), T, market.PRICE, j["field"])


# ---------- second program ----------
def second(price):
    """blind.PRICE must be set before blind_s and years_blind copy it"""
    sys.path[:0] = [HERE]; import blind as B
    assert "blind_s" not in sys.modules or sys.modules["blind_s"].PRICE == price, "blind_s was loaded with another price"
    B.PRICE = price; import blind_s as S, years_blind as Y; assert S.PRICE == price == B.PRICE and not hasattr(Y, "PRICE"); return B, S, Y


def together(M, own, pick, use, until, piece=PIECE):
    """number of bars two channels hold on the same side minus on opposite sides, as blind.overlap counts it, for the channels in use · whole numbers below 2**24, so float32 is exact"""
    n, last = len(use), int(np.searchsorted(M.t, until)); S = np.zeros((n, n), np.float32); edge = np.arange(0, last + piece, piece, dtype=np.int32); T = []
    for c in use: r = own[c][pick[c]]; k = int(np.searchsorted(r["x"], np.int32(last))); a, x, w = r["e"][:k], r["x"][:k], r["why"][:k]; z = x + (w > 0); assert (a[1:] >= z[:-1]).all() and (z > a).all(); del z; T.append((a, x, w, r["side"][:k], np.searchsorted(x, edge), np.searchsorted(a, edge)))
    for j, b in enumerate(edge[:-1].tolist()):
        D = np.zeros((n, piece + 1), np.int8)
        for i, (a, x, w, v, first, end) in enumerate(T):
            q = slice(first[j], end[j + 1]); z = x[q] + (w[q] > 0); np.add.at(D[i], np.maximum(a[q] - b, 0), v[q]); np.add.at(D[i], np.minimum(z - b, piece), -v[q])
        q = np.cumsum(D[:, :-1], axis=1, dtype=np.int8).astype(np.float32); S += q @ q.T
    return S


class Same:
    """R of blind.overlap, worked out from the counts when it is asked for"""
    def __init__(s, S, use, N): s.S, s.d, s.at = S, np.sqrt(np.diag(S).astype(float)), np.full(N, -1); s.at[use] = np.arange(len(use))
    def __getitem__(s, q): i, j = (s.at[x.ravel()] for x in q); assert (i >= 0).all() and (j >= 0).all(); d = np.outer(s.d[i], s.d[j]); R = np.where(d > 0, np.maximum(s.S[np.ix_(i, j)].astype(float), 0) / np.where(d > 0, d, 1), 0.); R[i[:, None] == j[None]] = 1.; return R


def parts(B):
    """Fuse and Swing that forget when full: both give the same answer for the same question, so nothing changes but the memory"""
    class Fuse(B.Fuse):
        def __call__(s, votes):
            if len(s.mem) > MANY: s.mem.clear()
            if len(s.fixed) > MANY // 4: s.fixed.clear()
            return super().__call__(votes)
    class Swing(B.Swing):
        def __call__(s, a, h):
            if len(s.mem) > MANY: s.mem.clear()
            return super().__call__(a, h)
    return Fuse, Swing


def trades(B, M, C, fix, which, p):
    """every channel alone on both sides → files p.<field> and the number of trades of each channel and side"""
    n = []; files = {k: open(f"{p}.{k}", "xb") for k in MADE}
    for i in which:
        c = C[i]; s, dec = np.asarray(c["s"], np.int64), np.asarray(c["dec"], np.int64)
        for v in (1, -1):
            r = B.alone(M, c, fix.get(i), v); k = B.one_at_a_time(dec, r["free"], r["ok"]); r = dict(r, side=s * v); n.append(len(k))
            for a, f in files.items(): f.write(r[a][k].astype(MADE[a]).tobytes())
    [f.close() for f in files.values()]; return n


def made(p, n):
    """→ [[trades with the signal, trades against it] per channel], read from the files"""
    a = {k: view(f"{p}.{k}", MADE[k]) for k in MADE}; z = np.r_[0, np.cumsum(n)]; assert all(len(x) == z[-1] for x in a.values()); q = [{k: x[z[i]:z[i + 1]] for k, x in a.items()} for i in range(len(n))]; return [q[i:i + 2] for i in range(0, len(q), 2)]


def months(B, y): import datetime as dt; d = [(dt.date(y + k // 12, k % 12 + 1, 1) - dt.date(1970, 1, 1)).days * B.DAY for k in range(13)]; return list(zip(d, d[1:]))


WHAT = ("over", "d", "c", "sg", "k", "H")


def offers(B, S, M, C, fix, swing, W, same, Fuse, a, b):
    """the best offer of every minute a <= m < b in which a channel in use gives a signal, before the cost is asked for · the same minutes and signals as blind_s.run_s
    The cost of a minute is one number for all offers of that minute, so the best offer is the same with and without it"""
    N = type(M).__new__(type(M)); N.__dict__.update(M.__dict__); N.mult = np.zeros(M.n); v = S.Voices(N, C, W[0], W[1], Fuse(same), swing, fix); ev, rows, new = [np.zeros((0, 3), np.int64)], [], {}
    for c in v.live: dec = C[c]["dec"]; i, j = np.searchsorted(dec, np.array([a - 5, b], dec.dtype)); ev.append(np.c_[dec[i:j].astype(np.int64), np.full(j - i, c), np.arange(i, j)])
    ev = np.concatenate(ev); ev = ev[np.lexsort((ev[:, 2], ev[:, 1], ev[:, 0]))]; cut = np.r_[0, np.flatnonzero(np.diff(ev[:, 0])) + 1, len(ev)] if len(ev) else [0]
    for i, j in zip(cut[:-1], cut[1:]):
        m = int(ev[i, 0]); new.update((c, (m, k)) for _, c, k in ev[i:j].tolist()); [new.pop(c) for c in [c for c, x in new.items() if m - x[0] > 5]]
        o = v(m, new) if m >= a else None
        if o: q = int(np.searchsorted(M.t, m)) - 1; rows.append((m, max(.39, M.hours[m // 60 % 24]) * M.mult[q], *(o[k] for k in WHAT)))
    return np.array(rows, float).reshape(-1, 2 + len(WHAT))


def cap(many):
    """own memory one child may use, in MB: what is free, less 3 GB (environment SPARE, in MB), shared evenly · a child that wants more ends with MemoryError instead of taking the memory of other work (files opened for reading are not counted)"""
    free = next(int(x.split()[1]) // 1024 for x in open("/proc/meminfo") if x.startswith("MemAvailable")); each = (free - int(os.environ.get("SPARE", 3000))) // many; assert each >= 700, f"{free} MB free is too little for {many} processes: set WALKS lower"; return each


def forked(jobs, many, T):
    """runs the functions in up to `many` children that share the memory of this process; each writes its answer to a file. No child is ever ended from here"""
    todo, live, done = list(jobs), {}, {}; own = next(int(x.split()[1]) // 1024 for x in open("/proc/self/status") if x.startswith("VmData")); top = own + cap(many); import resource
    while todo or live:
        while todo and len(live) < many:
            k, f = todo.pop(0); sys.stdout.flush(); p = os.fork()
            if not p:
                try:
                    resource.setrlimit(resource.RLIMIT_DATA, (top << 20, top << 20))
                    with open(os.path.join(T, f"{k}.part"), "wb") as h: pickle.dump(f(), h, protocol=4)
                    os.replace(os.path.join(T, f"{k}.part"), os.path.join(T, f"{k}.pkl")); say("part", k, "own memory at its end, MB", next(int(x.split()[1]) // 1024 for x in open("/proc/self/status") if x.startswith("VmData")), "of", top, "| largest with shared files", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss >> 10); sys.stdout.flush(); os._exit(0)
                except BaseException: import traceback; traceback.print_exc(); sys.stderr.flush(); os._exit(1)
            live[p] = k
        p, r = os.wait(); k = live.pop(p); done[k] = r
    bad = [k for k, r in done.items() if r]; assert not bad, f"failed parts {bad}"
    return {k: pickle.load(open(os.path.join(T, f"{k}.pkl"), "rb")) for k, _ in jobs}


def room(): free = next(int(x.split()[1]) // 1024 for x in open("/proc/meminfo") if x.startswith("MemAvailable")); return max(1, min(os.cpu_count() - 2, (free - 3000) // 1000))


def walk(T, slip=None, years=YEARS, many=None, keep=False):
    Z = given(T); B, S, Y = second(Z["price"]); assert not any(Y.OPT.values()) and not any(B.OPT[k] for k in ("barhour",)) and not os.environ.get("ALT"); Fuse, Swing = parts(B); B.cut_by_stop = lambda sd, d: sd if np.isfinite(d) or not (np.isfinite(sd) and sd > 0) else np.nan          # B, C and S only ask whether the channel can be used
    M = B.Market(Z["t"], Z["P"], Z["sp"], Z["hours"], B.load_slip(slip or os.environ.get("SLIP", "slip.csv"))); C = Z["C"]; N = len(C); fix = B.own_distances(C); assert all(np.isfinite(x[0]) for x in fix.values()), "a fixed stop is not in the input"; many = many or int(os.environ.get("WALKS", 0)) or room(); [M.first_le((k, v), np.array([0]), np.array([-np.inf]), np.array([2047])) for k in "wb" for v in (1, -1)]          # the tables every child would build for itself
    size = np.cumsum([c["at"][1] for c in C]); cut = np.unique(np.r_[0, np.searchsorted(size, np.linspace(0, size[-1], 4 * many + 1)[1:-1]), N]); parts_ = list(zip(cut.tolist(), cut[1:].tolist())); say("processes", many); got = forked([(f"alone{a}", lambda a=a, b=b: trades(B, M, C, fix, range(a, b), os.path.join(T, f"alone{a}.bin"))) for a, b in parts_], many, T); own = [x for a, _ in parts_ for x in made(os.path.join(T, f"alone{a}.bin"), got[f"alone{a}"])]; count = np.array([[len(x["e"]) for x in c] for c in own]); say("trades of single channels", int(count.sum()))
    D = {name: [dict(c, system=False) if clean and c.get("same") else c for c in C] for name, clean in SETS.items()}; W = forked([(f"weights{name}_{y}", lambda name=name, y=y: B.weights(M, D[name], own, y)) for name in SETS for y in (years[-1] + 1, *years[::-1])], min(many, 6), T); say("weights"); out = dict(names=[c["name"] for c in C], left=Z["left"], price=Z["price"], field=Z["field"], years=years, W={name: W[f"weights{name}_{years[-1] + 1}"][0] for name in SETS}, count=count, system={}, more={})
    def count_same(name, y): w = W[f"weights{name}_{y}"][0]; use = np.flatnonzero((w.max(1) > 0) & np.array([B.in_system(c) for c in D[name]])); np.save(os.path.join(T, f"same{name}_{y}.npy"), together(M, own, np.where(w[:, 1] > w[:, 0], 1, 0), use, B.ymin(y))); return use
    use = forked([(f"use{name}_{y}", lambda name=name, y=y: count_same(name, y)) for name in SETS for y in years[::-1]], many, T); say("sameness", [len(use[f"use{name}_{y}"]) for name in SETS for y in years]); same = {(name, y): Same(np.load(os.path.join(T, f"same{name}_{y}.npy"), mmap_mode="r"), use[f"use{name}_{y}"], N) for name in SETS for y in years}
    def month(name, y, k): a = time.time(); r = offers(B, S, M, D[name], fix, Swing(M, Z["news"]), W[f"weights{name}_{y}"], same[name, y], Fuse, *months(B, y)[k]); say("offers", name or "-", y, k + 1, len(r), f"{time.time() - a:.0f} s"); return r
    got = forked([(f"offers{name}_{y}_{k}", lambda name=name, y=y, k=k: month(name, y, k)) for name in SETS for y in years[::-1] for k in range(12)], many, T); say("offers"); plain = Y.PlainVoices
    def system(name, k):
        box = {y: np.concatenate([got[f"offers{name}_{y}_{i}"] for i in range(12)]) for y in years}; box = {y: x if k == "C" else x[x[:, 2] >= x[:, 1]] for y, x in box.items()}; m = np.concatenate([x[:, 0] for x in box.values()]).astype(np.int64); E = D[name] + [dict(row="", kind="", dec=m, s=m * 0, out=m * 0)]; turn = iter(years); ends, run = [], S.run_s
        class Given:
            """the offers made before, in place of blind_s.Voices · the minutes to look at are those with an offer, kept as one more channel: in every other minute blind_s.run_s only takes a note"""
            def __init__(s, *a): s.live = [N]; s.x = box[next(turn)]; s.m = s.x[:, 0].astype(np.int64)
            def __call__(s, m, now): r = s.x[np.searchsorted(s.m, m)]; assert r[0] == m; o = dict(zip(WHAT, r[2:].tolist())); cost = 0. if k == "C" else r[1]; return dict(o, over=o["over"] - cost, g=o["over"], **{q: int(o[q]) for q in ("d", "c", "sg", "k")})
        def noted(*a, **b): r = run(*a, **b); ends[:] = [x[1] for x in r[2]]; return r
        Y.PlainVoices, S.run_s = Given, noted
        r = Y.walk(M, E, fix, None, {y: (None, None, None) for y in years}, k); Y.PlainVoices, S.run_s = plain, run; assert len(ends) == len(r); say("system", k + name, len(r)); return [(int(M.t[q[0]]), int(M.t[q[1]]), *q[2:6], C[q[6]]["name"], q[7]) for q in r], [(e, C[q[6]]["kind"], float(M.hm[q[0]] / M.O[q[0]] * B.PRICE)) for q, e in zip(r, ends)]
    got2 = forked([(f"system{k}{name}", lambda name=name, k=k: system(name, k)) for name in SETS for k in "SBC"], min(many, 6), T)
    for name in SETS:
        for k in "CBS": out["system"][k + name], out["more"][k + name] = got2[f"system{k}{name}"]
    t = Z["t"]; i = np.flatnonzero(np.diff(t) > 1) + 1; out["gap"] = {int(t[a]): int(t[a] - t[a - 1]) for a in i}
    with open(os.path.join(T, "second.pkl"), "xb") as f: pickle.dump(out, f, protocol=4)
    if not keep: [os.remove(x) for k in MADE for x in glob.glob(os.path.join(glob.escape(T), f"alone*.bin.{k}"))]; [os.remove(os.path.join(T, f"sig_{k}.bin")) for k in KEYS]          # several GB each; they can be made again
    return out


# ---------- comparison ----------
def compare(T, top, n, years=YEARS):
    bad, dark = [], []; Z = pickle.load(open(os.path.join(T, "second.pkl"), "rb")); d = next((x for x in [os.path.join(top, n), *sorted(glob.glob(os.path.join(glob.escape(top), f"redo_*_{n}")))] if os.path.exists(os.path.join(x, "systems.json"))), None); assert d, "no finished table at this price"; J = json.load(open(os.path.join(d, "systems.json"), encoding="utf-8")); read = lambda f: list(csv.DictReader(open(os.path.join(d, f), encoding="utf-8-sig"))); ok = lambda t, c, more="": (print("  same" if c else "  DIFFERENT", t, more, flush=True), None if c else bad.append(t))
    ok("same source and price", J["field"] == Z["field"] and J["price"] == Z["price"], (Z["field"], Z["price"])); ok("number of channels", J["cells"] == len(Z["names"]) + len(Z["left"]), (J["cells"], len(Z["names"]), len(Z["left"])))
    R = read("weights.csv"); at = {x: i for i, x in enumerate(Z["names"])}; ok("names in weights.csv", {r["ช่อง"] for r in R} <= set(at))
    for name, tag in (("", "S B A"), ("0", "S0 B0 A0")):
        w = np.zeros((len(at), 2)); c = np.zeros((len(at), 2), int); q = [r for r in R if r["ชุด"] == tag and r["ช่อง"] in at]
        for r in q: k = at[r["ช่อง"]], ("ตาม", "สวน").index(r["ทิศ"]); w[k] = float(r["กำไรคาดต่อไม้"]); c[k] = int(r["ครั้ง"])
        far = np.abs(w - Z["W"][name]); hit = c > 0; ok(f"weights {tag}", bool(q) and far.max() <= 1e-6, f"{len(q)} lines, furthest {far.max():.2e}"); ok(f"number of trades behind the weights {tag}", (c == Z["count"])[hit].all(), int(hit.sum()))
    L = collections.defaultdict(list); [L[r["ระบบ"]].append(r) for r in read("trades.csv")]
    for k in ("B", "S", "B0", "S0"):
        a = [(int(r["นาทีเข้า"]), int(r["นาทีออก"]), int(r["ฝั่ง"]), float(r["ก่อนต้นทุน"]), float(r["สุทธิ 0.39"]), float(r["สุทธิ 0.28"]), r["ช่อง"]) for r in L[k]]; b = Z["system"][k]; same = len(a) == len(b); i = next((i for i, (p, q) in enumerate(zip(a, b)) if p[:3] != q[:3] or p[6] != q[6] or max(abs(x - y) for x, y in zip(p[3:6], q[3:6])) > 1e-5), None)
        ok(f"system {k}: number of trades", same and J["systems"][k]["n"] == len(a), (len(a), len(b))); ok(f"system {k}: every trade", same and i is None, "" if i is None else (i, a[i], b[i])); a or dark.append(f"system {k} has no trade")
        f = os.path.join(d, "keep", f"{k}_39", "trades.csv"); stop = [float(r["stop"]) for r in csv.DictReader(open(f, encoding="utf-8"))] if a else []; ok(f"system {k}: stop of every trade", len(stop) == len(b) and all(abs(x - y[7]) <= 2e-5 for x, y in zip(stop, b)))
    said = dict(x.split(" ช้า 0  · ")[0].split(" ")[-1:] + [int(x.split(" ช้า 0  · ")[1].split(" ")[0])] for x in open(os.path.join(d, "walks.txt"), encoding="utf-8") if " ช้า 0  · " in x)
    for k in ("C", "C0"): ok(f"system {k}: number of trades (walks.txt)", said.get(k) == len(Z["system"][k]), (said.get(k), len(Z["system"][k])))
    print("not checked:", dark or "-"); print("SECOND", f"DIFFERENT {len(bad)}" if bad else "SAME", n, d); return bool(bad)


def counts(T, top, n):
    """system A is not in the second program: its exits come from trades.csv and how they ended is not known there, so its second number is "at most" """
    Z = pickle.load(open(os.path.join(T, "second.pkl"), "rb")); assert not compare(T, top, n), "the two programs must agree first"; d = next(x for x in [os.path.join(top, n), *sorted(glob.glob(os.path.join(glob.escape(top), f"redo_*_{n}")))] if os.path.exists(os.path.join(x, "systems.json"))); gap, L = Z["gap"], collections.defaultdict(list); [L[r["ระบบ"]].append(int(r["นาทีออก"])) for r in csv.DictReader(open(os.path.join(d, "trades.csv"), encoding="utf-8-sig"))]
    print(f"[{Z['field']}] {n} · ปี {Z['years'][0]}–{Z['years'][-1]} · นับเป็นไม้\n| ระบบ | ไม้ | ออกตามเวลาช้าเกิน 5 นาที (ไม่เกินจำนวนนี้) | ช้าได้นานสุด นาที | ชน stop ในนาทีที่ C เข้า (MB-315) | ถึงเป้าในนาทีที่ C เข้า | stop เลื่อนที่ครึ่ง spread ตอนเข้าไม่แคบกว่าระยะ stop |\n|---|---|---|---|---|---|---|"); R = {}
    for k in ("S", "B", "A", "S0", "B0", "A0"):
        C = {x[0] for x in Z["system"]["C" + k[1:]]}; x = L[k]; M = Z["more"].get(k); late = [gap[m] - 1 for i, m in enumerate(x) if gap.get(m, 0) > 6 and (M is None or M[i][0] == "time")]; hit = sum(m in C and (M is None or M[i][0] == "stop") for i, m in enumerate(x)); goal = None if M is None else sum(m in C and M[i][0] == "target" for i, m in enumerate(x)); thin = None if M is None else sum(b == "trail" and h >= q[7] for (a, b, h), q in zip(M, Z["system"][k])); R[k] = len(x), len(late), max(late, default=0), hit, thin, goal; print(f"| {k} | {len(x)} | {len(late)} | {max(late, default=0)} | {'ไม่เกิน ' if M is None else ''}{hit} | {'รวมในช่องก่อน' if goal is None else goal} | {'ไม่ได้นับ' if thin is None else thin} |")
    print("เวลาเข้าของ C เทียบกับโปรแกรมหลักได้แค่จำนวนไม้ ไม่ได้เทียบทีละไม้"); return R


def whole(data, top, n, T):
    import subprocess
    for a in (["send", *data, top, T], ["walk", T], ["cmp", T, top, n]):                     # three processes, so that the first two do not share memory or modules
        r = subprocess.run([sys.executable, "-B", "-X", "utf8", "-W", "ignore", os.path.abspath(__file__), *a]).returncode
        if r: return r
    return 0


def main_side(T):
    """the small world and what the main code makes of it, written like ga1_open.one does · its own process, so that both programs need not be in memory together"""
    import run29 as U, sig_in1, market, ga1_open as G, in1_system as I, quick
    price = market.PRICE; Ys = [2015, 2016]; w = U.fake_world(4, effect=.15, span=1828); C = U.cells(w, names=set(sorted(sig_in1.NAMES)[11::60]))[::3]; [c.update(id=i) for i, c in enumerate(C)]; [c.update(same=True) for c in C[::7]]; fld = "ราคาจำลอง ทดสอบ"; store(w, C, os.path.join(T, "w"), price, fld); say("world", len(C))
    rows, g, N, H = U.table(w, C); f = U.Fill(w); usw, ov = U.Swing(w), U.Overlap(w, C, f); d = os.path.join(T, "out", "ฐาน"); os.makedirs(d); sy, walks = {}, ""
    say("main table"); Q = quick.Quick(T, C); Q.on(True)                   # the shortcut of the opening itself (ga1_open.together)
    for name, clean in SETS.items():
        x = U.weights(g, N, H, w.desk.days, C, clean, years=Ys)
        for k in "CBS":
            tr, _ = U.system(w, Q.C, x, k, f, usw, ov, 0, []); sy[k + name] = tr; say("main system", k + name, len(tr)); walks += f"00:00:00 {k}{name} ช้า 0  · {len(tr)} ไม้ · 1 วินาที · ใช้เอง 1 MB\n"
            if k != "C": I.write(os.path.join(d, "keep", f"{k}{name}_39"), [(int(w.t[y[0]]), int(w.t[y[1]]), y[2], y[4], max(y[10] + y[3] - y[4], -y[4]), y[3] - y[4], y[10], price) for y in tr], [])
    Q.close(); keep = U.weights; U.weights = lambda *a, years, **k: {2021: keep(*a, years=(2017,), **k)[2017]}; lines = G.sources(w, C, g, N, H); U.weights = keep
    open(os.path.join(d, "weights.csv"), "wb").write(G.sheet(lines)); open(os.path.join(d, "trades.csv"), "wb").write(G.sheet([("ที่มา", "ระบบ", "นาทีเข้า", "นาทีออก", "ฝั่ง", "ก่อนต้นทุน", "สุทธิ 0.39", "สุทธิ 0.28", "ช่อง"), *((fld, k, int(w.t[y[0]]), int(w.t[y[1]]), *y[2:6], C[y[6]]["name"]) for k, tr in sy.items() if k[0] != "C" for y in tr)])); open(os.path.join(d, "walks.txt"), "w", encoding="utf-8").write(walks)
    json.dump(dict(field=fld, price=price, cells=len(C), systems={k: dict(n=len(x)) for k, x in sy.items() if k[0] != "C"}), open(os.path.join(d, "systems.json"), "w", encoding="utf-8")); say("main code")


def selftest(slip):
    """two years of systems with 1/60 of the indicator channels and every third of all channels: the main code in one process, then the second program here"""
    import importlib.util, subprocess
    n = []; ok = lambda t, c: (n.append(bool(c)), print("  OK " if c else "  BAD", t, flush=True)); Ys = [2015, 2016]
    with tempfile.TemporaryDirectory() as T:
        subprocess.run([sys.executable, "-B", "-X", "utf8", "-W", "ignore", os.path.abspath(__file__), "--main", T], check=True); W, top = os.path.join(T, "w"), os.path.join(T, "out"); d = os.path.join(top, "ฐาน")
        subprocess.run([sys.executable, "-B", "-X", "utf8", "-W", "ignore", "-c", f"import sys; sys.path.insert(0, {HERE!r}); import real_in; real_in.walk({W!r}, {slip!r}, {Ys!r}, keep=True)"], check=True); out = pickle.load(open(os.path.join(W, "second.pkl"), "rb")); Z = given(W)
        B, S, Y = second(Z["price"]); M = B.Market(Z["t"], Z["P"], Z["sp"], Z["hours"], B.load_slip(slip)); fix = B.own_distances(Z["C"]); n_ = trades(B, M, Z["C"], fix, range(len(Z["C"])), os.path.join(T, "own")); own = made(os.path.join(T, "own"), n_); sw = B.Swing(M, Z["news"])
        jobs, one = [], lambda D, yearly, k: lambda: [(int(M.t[q[0]]), int(M.t[q[1]]), *q[2:6], D[q[6]]["name"], q[7]) for q in Y.walk(M, D, fix, sw, yearly, k)]
        for name, clean in SETS.items():
            D = [dict(c, system=False) if clean and c.get("same") else c for c in Z["C"]]; yearly = {}
            for y in Ys: a, h = B.weights(M, D, own, y); pick = np.where(a[:, 1] > a[:, 0], 1, 0); R = B.overlap(M, own, pick, y); q = np.arange(len(D)); P = Same(together(M, own, pick, q, B.ymin(y), 4999), q, len(q))[np.ix_(q, q)]; ok(f"sameness of all pairs, {name or 'all'} {y}", (P == R).all() and (R[~np.eye(len(q), dtype=bool)] > 0).any()); yearly[y] = a, h, B.Fuse(R)
            jobs += [(f"plain{k}{name}", one(D, yearly, k)) for k in "SBC"]
        for k, r in forked(jobs, int(os.environ.get("WALKS", 2)), T).items(): k = k[5:]; ok(f"trades of {k} as years_blind ({len(r)})", len(r) == len(out["system"][k]) > 90 and all(x[:3] == y[:3] and x[6] == y[6] and np.allclose(x[3:6] + x[7:], y[3:6] + y[7:], rtol=0, atol=1e-9) for x, y in zip(r, out["system"][k])))
        ok("files of the main code agree", not compare(W, top, "ฐาน")); js = json.load(open(os.path.join(d, "systems.json"), encoding="utf-8")); put = lambda x: json.dump(x, open(os.path.join(d, "systems.json"), "w", encoding="utf-8"))
        def spoil(f, a):
            p = os.path.join(d, f); was = open(p, "rb").read(); x = a(was.decode("utf-8-sig")); assert x != was.decode("utf-8-sig"), f; open(p, "wb").write(b"\xef\xbb\xbf" * was.startswith(b"\xef\xbb\xbf") + x.encode()); r = compare(W, top, "ฐาน"); open(p, "wb").write(was); return r
        def cell(x, i, name, f): g = list(csv.reader(x.splitlines())); j = g[0].index(name); g[i][j] = f(g[i][j]); import io; o = io.StringIO(); csv.writer(o, lineterminator="\n").writerows(g); return o.getvalue()
        drop = lambda i: lambda x: "\n".join(x.split("\n")[:i] + x.split("\n")[i + 1:])
        ok("one cent in one trade", spoil("trades.csv", lambda x: cell(x, 50, "ก่อนต้นทุน", lambda v: str(float(v) + .01)))); ok("one minute in one exit", spoil("trades.csv", lambda x: cell(x, 50, "นาทีออก", lambda v: str(int(v) + 1)))); ok("one trade missing", spoil("trades.csv", drop(50))); ok("one weight", spoil("weights.csv", lambda x: cell(x, 5, "กำไรคาดต่อไม้", lambda v: str(float(v) + 1e-4)))); ok("one weight missing", spoil("weights.csv", drop(5)))
        ok("one stop", spoil("keep/S_39/trades.csv", lambda x: cell(x, 9, "stop", lambda v: str(float(v) + .01)))); ok("number of C", spoil("walks.txt", lambda x: x.replace("C0 ช้า 0  · ", "C0 ช้า 0  · 1"))); put(dict(js, price=1.)); ok("other price", compare(W, top, "ฐาน")); put(dict(js, cells=5)); ok("other number of channels", compare(W, top, "ฐาน")); put(js); ok("again the same", not compare(W, top, "ฐาน")); R = counts(W, top, "ฐาน"); L = out["system"]; C = {x[0] for x in L["C"]}; by = lambda k: (len(L[k]), sum(x[1] in out["gap"] and out["gap"][x[1]] - 1 > 5 and e[0] == "time" for x, e in zip(L[k], out["more"][k])), sum(x[1] in C and e[0] == "stop" for x, e in zip(L[k], out["more"][k]))); ok("three numbers by another way", all((R[k][0], R[k][1], R[k][3]) == by(k) for k in "SB") and sum(e[0] == "stop" for e in out["more"]["B"]) > 0 and R["A"][0] == 0)
    print("SELFTEST", "PASS" if all(n) else "FAIL", sum(n), "of", len(n)); return not all(n)


if __name__ == "__main__":
    a = sys.argv[1:]; sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "..", "..", "..", "Scripts")]
    if a[:1] == ["all"] and len(a) == 9: sys.exit(whole(a[1:6], *a[6:]))
    if a[:1] == ["send"] and len(a) == 8: sys.exit(send(a[1:6], *a[6:]))
    if a[:1] == ["walk"] and len(a) == 2: sys.exit(walk(a[1]) is None)
    if a[:1] == ["cmp"] and len(a) == 4: sys.exit(compare(*a[1:]))
    if a[:1] == ["counts"] and len(a) == 4: sys.exit(not counts(*a[1:]))
    if a[:1] == ["--main"] and len(a) == 2: sys.exit(main_side(a[1]))
    if a[:1] == ["--selftest"] and len(a) == 2: sys.exit(selftest(a[1]))
    print(__doc__); sys.exit(2)
