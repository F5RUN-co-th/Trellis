"""r29 คำตอบของแถวคณิตศาสตร์ที่ไม่ใช่ "สูตรนี้มีกำไรไหม" บนทองจริงชุดเดียวกับ GA-1 · แผน ../r29_math.md หัวข้อ 2 3 4 5 6 7 8
study(w, C, rows, G, N, trades, ส่วน) → บรรทัดคำตอบ · เรียกจาก Scripts/ga1_open.py · usage: maths.py fake <seed> <ส่วน หรือ look> [ปี] | --words     ซ้อมบนราคาจำลอง · look = ตรวจว่าตัดสินใจโดยไม่เห็นอนาคต"""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import core, defs as F, exits as X, force as FO, goal_measure as GOAL, guard as GU, habit as HA, hidden as HI, learn as L, run29 as R, slope as SL, trades as T, worth as V_
from market import DAY, PRICE
year = lambda t: np.asarray(t).astype("M8[m]").astype("M8[Y]").astype(int) + 1970
FIXED = {d["rows"][0] for d in F.A}; PARTS = ("habit", "slope", "force", "exit", "scale", "hidden", "guard1", "guard40", "first"); FIND = []                                      # FIND = (คำถาม, ขนาดเล็กสุดที่จับได้ 80%) · ไม่มีค่าเฉลี่ยหรือทิศ


def note(name, r): FIND.append((name, float((r["crit"] + .84) * r["se"]) if np.isfinite(r["se"]) else np.nan)); return r


def ahead(w, q):
    """ต้นทุนที่รู้ก่อนเข้า ณ นาที q (r29_rules: max(0.39, ตารางชั่วโมง) × เท่าของแท่งที่ปิดล่าสุด · สูตรเดียวกับ run29.system)"""
    q = np.asarray(q); return np.maximum(.39, w.hours[q // 60 % 24]) * w.mult[np.clip(np.searchsorted(w.t, q) - 1, 0, len(w.t) - 1)]


def hold_of(c): return c.get("hold") or (int(c["key"][5:]) if c["pool"] == "I" and c["key"].startswith("hold") else None)
def fixed(C, holds): return [c for c in C if c["row"] in FIXED and c["kind"] == "plain" and hold_of(c) in holds and not c.get("same") and not c.get("report") and "system" not in c]


class Bare:
    """ผลรายวันก่อนต้นทุนแบบไม่มี stop ของช่องที่ใช้เลือกทิศและกลุ่ม"""
    def __init__(self, w, C):
        self.w, self.C, D = w, C, w.desk; f = R.Fill(w); nd = len(D.days); self.G, self.N = (np.zeros((nd, len(C), 2), np.float32) for _ in range(2)); di = np.searchsorted(D.days, D.day)
        for k, c in enumerate(C):
            Z = f(c, False)[0]
            for v, side in ((1, 0), (-1, 1)): row, i, g, _, _, x, st = Z[v]; q, free, _ = R.clockwork(w, c, row, i, x, st); j = R.single(q, free); b = di[x[j]]; self.G[:, k, side] = np.bincount(b, g[j], nd); self.N[:, k, side] = np.bincount(b, minlength=nd)
    def upto(self, Y, first=2012):
        """→ ทิศ (±1) และกำไรคาดก่อนต้นทุนหลังหักส่วนบังเอิญ จากปี first ถึง Y−1"""
        d = self.w.desk.days; k = (d >= R.year0(first) // DAY) & (d < R.year0(Y) // DAY); g, n = self.G[k].astype(float), self.N[k].astype(float); tot, dn = n.sum(0), (n > 0).sum(0); m = g.sum(0) / np.maximum(tot, 1); se = np.sqrt(((g - n * m) ** 2).sum(0) * dn / np.maximum(dn - 1, 1)) / np.maximum(tot, 1); mu = np.zeros_like(m); pool = np.array([c["pool"] for c in self.C]); grp = np.array([core.group(hold_of(c)) for c in self.C])
        for p in "IO":
            for b in np.unique(grp):
                for v in (0, 1): q = np.flatnonzero((pool == p) & (grp == b) & (tot[:, v] > 0)); mu[q, v] = core.shrink(m[q, v] / np.maximum(se[q, v], 1e-12), dn[q, v], se[q, v]) if len(q) else 0
        way = np.where(m[:, 0] >= m[:, 1], 0, 1); return np.where(tot.max(1) > 0, 1 - 2 * way, 0), np.take_along_axis(mu, way[:, None], 1)[:, 0]


def habit(w, *_):
    out = ["แถว 20 105 · นิสัยราคา (ดอลลาร์ต่อ 0.01 lot ก่อนต้นทุน)"]; A = HA.table(w.t, w.P)
    for (m, skip, r, (way, big), by), nxt in zip(A, A[1:] + A[:1]):
        note = " · อาจเป็นความคลาดของราคา (หายเมื่อเว้นหนึ่งนาที)" if skip == 0 and way == "ย้อน" and nxt[3][0] != "ย้อน" else ""; out.append(f"m {m} เว้น {skip} นาที: {way} · {big} · เฉลี่ย ${r['mean']:+.4f} ขอบ {r['lo']:+.4f} ถึง {r['hi']:+.4f} · {r['n']:,} ครั้ง{note} · รายปี {' '.join(f'{y}:{v:+.3f}' for y, v in by.items())}")
    return out


def slope(w, C, *_):
    out, f, S = ["แถว 321 · แรงโตตามการคัดและเวลาถือไหม (แรง = กำไรก่อนต้นทุน ÷ ความแกว่งคาด)"], R.Fill(w), {}
    for c in C:
        p = c["name"].split(" · ")
        if c["row"] not in (316, 290) or len(p) < 4 or "สวน" in p[1]: continue
        row, i, g, _, _, x, st = f(c)[0][1]; q, free, _ = R.clockwork(w, c, row, i, x, st); k = R.single(q, free); k = k[w.t[i[k]] >= R.year0(c["first"])]; h = int(p[2][5:]); S[c["row"], h, round(float(p[3].split()[1][:-1]) / 100, 4)] = w.desk.day[i[k]], g[k] / (w.desk.v[i[k]] * h ** .5 * PRICE)
    lv = sorted(SL.LEVELS, reverse=True)
    for row, h in sorted({k[:2] for k in S}): r = note(f"321 การคัด แถว {row} ถือ {h} (แรงต่อระดับ)", SL.slope([(SL.LEVELS[p], *S[row, h, p]) for p in lv])) if sum(len(S[row, h, p][1]) >= 30 for p in lv) > 1 else SL.slope([]); out.append(f"การคัด แถว {row} ถือ {h}: {SL.verdict(r)} · ความชัน {r['b']:+.4f} ขอบ {r['lo']:+.4f} ถึง {r['hi']:+.4f} · แรงที่ " + " ".join(f"{p:.1%}={S[row, h, p][1].mean() if len(S[row, h, p][1]) else np.nan:+.3f}({len(S[row, h, p][1])})" for p in lv))
    for p in lv: r = SL.slope([(z, *S[316, h, p]) for h, z in SL.HOLDS.items()]); r = note(f"321 เวลาถือ แรงสุด {p:.1%} (แรงต่อระดับ)", r) if "crit" in r else r; out.append(f"เวลาถือ แถว 316 แรงสุด {p:.1%}: {SL.verdict(r)} · ความชัน {r['b']:+.4f} ขอบ {r['lo']:+.4f} ถึง {r['hi']:+.4f}")
    return out


def force(w, C, *_, every=15, years=range(2012, 2021)):
    from concurrent.futures import ProcessPoolExecutor; from multiprocessing import get_context
    global BENCH; BENCH = FO.Bench(w.desk, every, years, cap=w.cap); out = ["แถว 283 295 301 · แรงน้อยสุดที่ทำให้โอกาสทุนหมดเท่ากันที่ 2% (ระดับเทียบ ไม่ใช่เส้นผ่าน) เทียบออกตามเวลาที่ถือเฉลี่ยเท่ากัน"]
    with ProcessPoolExecutor(3, mp_context=get_context("fork")) as P:                                          # ลูกถูกระบบปิด = แจ้งข้อผิดพลาด ไม่ค้าง
        for (way, cost), lines, (word, cut) in P.map(_force, [(x, c) for c in (1, 2) for x in FO.WAYS]): out += [f"[$0.{(0, 39, 28)[cost]}] {way}: {word} · ลดแรงรวม {' '.join(f'หายครึ่ง {s:g} นาที {v:+.1%}' for s, v in cut.items())}"] + (lines if cost == 1 else [])
    return out


def _force(a): lines = []; r = FO.study(BENCH, [a[0]], cost=a[1], say=lambda *x, **k: lines.append("  " + " ".join(map(str, x)))); return a, lines[:-1], r[a[0]]


def again(w, q, x, st, cell):
    """เลือกไม้เดียวต่อช่องใหม่ตามเวลาออกจริง · ช่องเดียวกันต้องอยู่ติดกัน → ลำดับไม้ที่ได้เข้า"""
    free = np.where(st > 0, w.t[x] + 1, w.t[x]); lo = np.flatnonzero(np.r_[True, np.diff(cell) != 0, True]); return np.concatenate([s + R.single(q[s:e], free[s:e]) for s, e in zip(lo, lo[1:])])


def exit_(w, C, *_, years=range(2013, 2021), groups=(False, True)):
    """groups: False = ทุกช่อง · True = เฉพาะช่องที่ปีก่อนหน้าคาดว่าได้เกินต้นทุน (คัดจากกำไร จึงห้ามใช้ก่อนเปิดผล)"""
    use = fixed(C, (15, 60)); B = Bare(w, use); ex, f = X.Exits(w.desk, w.cap), R.Fill(w); grid = np.arange((w.t[0] // 15 + 1) * 15, w.t[-1] - X.MOST, 15); grid = grid[w.cap.open(grid)]; gi, _, why = w.desk.open(grid, grid + 60); k = why == 0; grid, gi = grid[k], gi[k]; gy = year(grid); got, own = {}, {}; out = ["แถว 283 295 301 · เงินของวิธีออก บนไม้ของช่องกติกาตายตัว ทิศจากปีก่อนหน้า ($0.39 ต่อไม้)"]
    def gather(Y):
        way, mu = B.upto(Y); T_ = []
        for n, c in enumerate(use):
            if way[n] == 0: continue
            row, i, g, net, _, x, st = f(c)[0][int(way[n])]; y = (w.t[i] >= R.year0(Y)) & (w.t[i] < R.year0(Y + 1)); row, i, g, net, x, st = (z[y] for z in (row, i, g, net, x, st)); q, free, _ = R.clockwork(w, c, row, i, x, st); on = np.zeros(len(q), bool); on[R.single(q, free)] = True; T_.append((q, i, c["s"][row].astype(int) * way[n], np.full(len(q), c["row"]), np.full(len(q), hold_of(c)), np.full(len(q), n), on, np.full(len(q), mu[n] > .39), g, net))
        return [np.concatenate(z) for z in zip(*T_)]
    size, none = {only: np.zeros(1000) for only in groups}, []                                               # จำนวนไม้ต่อแถวรวมทุกปี = น้ำหนักที่ bound ใช้ ต้องรู้ก่อนจับคู่เวลาถือ
    for Y in years:
        _, _, _, row, _, _, on, good, _, _ = gather(Y); [np.add.at(size[only], row[on & (good | (not only))], 1) for only in groups]; none += [Y] * (not good.any())
    for Y in years:
        p = gy == Y - 1; bud = {(Y, h): ex.budget(gi[p], h) for h in (15, 60)}; plan = {(Y, h): float(np.mean([ex.held(gi[p], ex.way(("var",), grid[p], gi[p], np.full(p.sum(), s), bud[Y, h], h)[3]).mean() for s in (1, -1)])) for h in (15, 60)}; q, i, side, row, hold, cell, on, good, g, net = gather(Y); day = w.desk.day[i]
        for only in groups: z = on & (good | (not only)); got.setdefault(("base", only), []).append((*X.pack(g[z], row[z], day[z]), X.pack(net[z], row[z], day[z])[0]))
        for m in X.WAYS:
            a = np.empty(len(q)); x, st = np.empty(len(q), int), np.empty(len(q), int)
            for h in (15, 60): z = np.flatnonzero(hold == h); A = ex.way(m, q[z], i[z], side[z], bud[Y, h], plan[Y, h]); a[z], x[z], st[z] = A[1], A[3], A[4]
            for only in groups:
                z = np.flatnonzero(on & (good | (not only)))
                if len(z): u, b2, _, _ = X.compare(ex, m, q[z], i[z], side[z], row[z], hold[z], np.full(len(z), Y), bud, plan, W=1 / size[only][row[z]]); got.setdefault((m, only), []).append(X.pack(u - b2, row[z], day[z]))
            keep = again(w, q, x, st, cell); [own.setdefault((m, only), []).append(X.pack(a[z], row[z], day[z])) for only in groups for z in [keep[good[keep] | (not only)]]]
    if True in groups and none: out.append(f"ปีที่ไม่มีช่องคาดว่าได้เกินต้นทุน: {none}")
    for only in groups:
        g, row, day, n, net = (np.concatenate(z) for z in zip(*got["base", only])); total = int(n.sum()); name = "เฉพาะช่องที่ปีก่อนหน้าคาดว่าได้เกินต้นทุน" if only else "ทุกช่อง"
        if total < 300: out.append(f"{name}: ไม้ {total} น้อยเกินไป"); continue
        r = X.bound(g, row, day, n); has = r["lo"] > 0; r2 = X.bound(net, row, day, n); out.append(f"{name}: ไม้เดิม {total:,} · ก่อนต้นทุน {r['mean']:+.3f} ขอบล่าง {r['lo']:+.3f} → {'ไม้เดิมมีกำไรก่อนต้นทุน ใช้ตอบเรื่องเงินได้' if has else 'ยังไม่มีไม้ที่ใช้ตอบเรื่องเงินได้ (ใช้คำตอบเรื่องแรงแทน)'} · สุทธิ {r2['mean']:+.3f} ขอบ {r2['lo']:+.3f} ถึง {r2['hi']:+.3f}")
        for m in X.WAYS:
            d = [np.concatenate(z) for z in zip(*got[m, only])]; o = [np.concatenate(z) for z in zip(*own[m, only])]; r = note(f"ผลต่างเงิน {m} {name} (ดอลลาร์ต่อไม้)", X.bound(*d)); p = X.bound(*o); out.append(f"  {m}: ผลต่าง {X.answer(r)} {r['mean']:+.3f} ขอบ {r['lo']:+.3f} ถึง {r['hi']:+.3f} · กำไรเมื่อเลือกไม้ใหม่ {p['mean']:+.3f} ขอบ {p['lo']:+.3f} ถึง {p['hi']:+.3f} ต่อไม้ · ทุกช่องรวมกันต่อปี ${yearly(o[0], years):+,.0f} (ไม่ใช่บัญชีเดียว) · ไม้ต่อปี {p['n'] / len(years):,.0f} จากเดิม {total / len(years):,.0f} (ต่างจากเดิม {(p['n'] - total) / len(years):+,.0f} ไม้ต่อปี) · กำไรเล็กสุดที่จับได้ของผลต่าง ${(r['crit'] + .84) * r['se']:.3f}")
    return out


def scale(w, C, *_):
    """333: ก แรงเมื่อหารความผันผวนกับเมื่อคูณกลับ · ข ถือจนคะแนนกลับทิศ"""
    d = L.Data(w.t, w.P, w.V, w.other, w.cal["jobs_min"]); S = {k: v for k, v in w.scores.items() if not k[1].startswith("สวน")} or {(n, v, h): x for n in ("316", "290") for (v, h), x in L.RUN[n](d).items() if not v.startswith("สวน")}; U = {(n, v, h): x for n, fn in (("316", L.r316), ("290", L.r290)) for (v, h), x in fn(d, True).items() if not v.startswith("สวน")}; ex, f = X.Exits(w.desk, w.cap), R.Fill(w); sets = [[], []]; flips = []; out = ["แถว 333 (แถว 316 เรียนน้ำหนัก และ 290 ทุกเวลาถือ แรงสุด 5% และ 1%)"]
    for a, Z in enumerate((S, U)):
        for (n, v, h), (q, s) in Z.items():
            for top in (.05, .01):
                p = L.pick(q, s, top); k = (p != 0) & d.cap.open(q) & (q + h <= d.cap.next(q)); c = dict(row=int(n), name="", pool="O", kind="plain", dec=q[k], s=p[k], out=q[k] + h, hold=h); row, i, g, net, _, x, st = f(c)[0][1]; z, free, _ = R.clockwork(w, c, row, i, x, st); j = R.single(z, free); on = np.zeros(len(z), bool); on[j] = True; j = j[w.t[i[j]] >= R.year0(2015)]; every = np.flatnonzero(w.t[i] >= R.year0(2015)); sets[a].append((g[j] / (w.desk.v[i[j]] * h ** .5 * PRICE), np.full(len(j), int(n)), w.desk.day[i[j]], net[j]))
                if a == 0:
                    sg = np.sign(s); nx = np.full((2, len(q)), 2 ** 40)                                    # นาทีถัดไปที่คะแนนเป็นบวก / ลบ
                    for t in (0, 1): at = np.where(sg == (1, -1)[t], q, 2 ** 40); nx[t, :-1] = np.minimum.accumulate(at[::-1])[::-1][1:]
                    e = np.searchsorted(q, z[every]); side = c["s"][row[every]].astype(int); m = len(every); flips.append((z[every], i[every], side, np.full(m, int(n)), np.full(m, h), year(w.t[i[every]]), np.where(side > 0, nx[1][e], nx[0][e]), net[every], np.full(m, len(flips)), on[every]))      # ทุกสัญญาณ เพราะออกเร็วขึ้นแล้วเข้าไม้ถัดไปได้
    A, B = ([np.concatenate(z) for z in zip(*x)] for x in sets); r = note("333 ก ผลต่างของแรง", X.strength(((A[0], A[1], A[2]), (B[0], B[1], B[2])))); m = X.bound(A[3], A[1], A[2]); m2 = X.bound(B[3], B[1], B[2]); out.append(f"ก: {'เพิ่มแรง' if r['lo'] > 0 else 'ไม่เพิ่มแรง' if r['hi'] <= 0 else 'บอกไม่ได้'} · แรง {r['a']:+.4f} เทียบ {r['b']:+.4f} ผลต่างขอบ {r['lo']:+.4f} ถึง {r['hi']:+.4f} · สุทธิต่อไม้ {m['mean']:+.3f} (ขอบ {m['lo']:+.3f} ถึง {m['hi']:+.3f}) เทียบ {m2['mean']:+.3f}")
    q, i, side, row, hold, yr, flip, net, cell, on = (np.concatenate(z) for z in zip(*flips)); flip = np.minimum(flip, q + X.MOST); plan = {(int(y), int(h)): float(np.minimum(flip - q, X.MOST)[on & (yr == y - 1) & (hold == h)].mean()) if (on & (yr == y - 1) & (hold == h)).any() else float(h) for y in np.unique(yr) for h in np.unique(hold)}
    z = np.flatnonzero(on); a, b, _, _ = X.compare(ex, ("flip",), q[z], i[z], side[z], row[z], hold[z], yr[z], {}, plan, flip[z]); full, x, st = np.empty(len(q)), np.empty(len(q), int), np.empty(len(q), int)
    for y, h in plan: k = np.flatnonzero((yr == y) & (hold == h)); A = ex.way(("flip",), q[k], i[k], side[k], None, plan[y, h], flip[k]) if len(k) else [np.empty(0)] * 5; full[k], x[k], st[k] = A[1], A[3], A[4]
    keep = again(w, q, x, st, cell); r, p = note("333 ข ผลต่างเงิน (ดอลลาร์ต่อไม้)", X.bound(a - b, row[z], w.desk.day[i[z]])), X.bound(full[keep], row[keep], w.desk.day[i[keep]]); m = X.bound(net[z], row[z], w.desk.day[i[z]]); out.append(f"ข: ผลต่าง {X.answer(r)} {r['mean']:+.3f} ขอบ {r['lo']:+.3f} ถึง {r['hi']:+.3f} · กำไรแบบถือจนกลับทิศเมื่อถือทีละไม้ {p['mean']:+.3f} ขอบ {p['lo']:+.3f} ถึง {p['hi']:+.3f} (ไม้ {len(keep):,} จากเดิม {len(z):,}) · ไม้เดิมสุทธิ {m['mean']:+.3f} ขอบ {m['lo']:+.3f} ถึง {m['hi']:+.3f}"); return out


def hidden(w, C, rows, G, N, *_):
    out = ["แถว 315 · ส่วนของช่องที่มีกำไรสุทธิจริงหลัง $0.39 ทุกช่องสองทิศ · แต่ละขอบผิดได้ 2.5% ถ้าอ่านทีละขอบ ไม่ใช่ทุกขอบพร้อมกัน"]; days = w.desk.days; by = {(r["id"], r["way"]): r for r in rows}
    for pool, name in (("O", "แถวอื่น"), ("I", "แถว 235 236")):
        ix = [(c["id"], v, by[c["id"], n]) for c in C if c["pool"] == pool and not c.get("report") for v, n in ((0, "ตาม"), (1, "สวน")) if by[c["id"], n]["days"] >= 30]; k = days >= R.year0(2012) // DAY; g = np.stack([G[k, a, b] - N[k, a, b] * r["gross"] for a, b, r in ix], 1); g /= np.maximum(np.sqrt((g ** 2).sum(0)), 1e-9); se, sd, net, gross = (np.array([r[x] for _, _, r in ix]) for x in ("se", "sd", "net", "gross"))
        e = HI.noise(g, 1000, 6); k = HI.low(e, net / se); out.append(f"{name} {len(ix):,} ช่อง · กำไรสุทธิเกินศูนย์: " + (f"ประมาณอย่างน้อย {k:,} ช่อง ({k / len(ix):.2%}) · อยู่นอกส่วนแบ่งความผิดพลาด 5% ของใบนี้ ห้ามใช้อ้างว่าพบสูตรที่มีกำไร" if k else "ยังไม่พบหลักฐานว่ามี (ไม่ได้แปลว่าไม่มี)"))
        for size in HI.SIZES: top, m = HI.top(e, se, net / se, size); out.append(f"  กำไรสุทธิอย่างน้อย ${size}: " + ("วัดไม่ได้ ความคลาดของทุกช่องใหญ่เกินไป" if not m else (f"ไม่เกิน {top:,} จาก {m:,} ช่องที่วัดได้ ({top / m:.2%})" if top < m else f"ไม่มีขอบบน (วัดได้ {m:,} ช่อง)") + f" · วัดไม่ได้ {len(ix) - m:,} ช่อง"))
        H, p = HI.npmle(gross / sd, se / sd); need = np.median((gross - net) / sd); out.append(f"  รูปการกระจายของแรงก่อนต้นทุน: มวลที่แรงเกินต้นทุนกลาง {need:.3f} = {p[H > need].sum():.2%} (ประมาณ ไม่ใช่ช่วง)")
    return out


def feed(w, c, side, f):
    """ไม้ของช่อง c ทิศ side ตั้งแต่ปี 2014 → แรง ต้นทุนที่รู้ก่อนเข้า ความแกว่งคาด วัน สุทธิ แย่สุดระหว่างถือ ต้นทุนจริงหลังออก"""
    row, i, g, net, _, x, st = f(c)[0][side]; dist = f.dist[side]; q, free, _ = R.clockwork(w, c, row, i, x, st); k = R.single(q, free); k = k[w.t[i[k]] >= R.year0(2014)]; q, i, g, net, dist = q[k], i[k], g[k], net[k], dist[k] * PRICE; s = w.desk.v[i] * hold_of(c) ** .5 * PRICE; return g / s, ahead(w, q), s, w.t[i] / DAY, net, np.minimum(-dist - (g - net), net), g - net


def count(day, net, worst, on, first, last, ruin):
    """สามเลขของแผน §5 จากไม้เงินจริงในช่วง [first, last) · worst รวม margin แล้ว · ไม้ของสูตรเดียวไม่ซ้อนกัน เวลาปิดจึงไม่มีผล"""
    k = on & np.isfinite(net) & (day >= first) & (day < last); at = np.round(day[k] * DAY); when = lambda d: V_.ZERO + V_.timedelta(days=float(d)); r = V_.survive(at, at + 1, net[k], np.maximum(-worst[k], 0), when(first), when(last)); return dict(n=int(k.sum()), short=r["short"], starts=r["starts"], ruin=float(ruin), year=float(net[k].sum() / V_.span(when(first), when(last))))


def yearly(x, years): return float(np.sum(x)) / len(years)                                          # เงินจริงรวมทุกไม้ต่อปี · ไม่ใช่ค่าเฉลี่ยของ bound ซึ่งให้ทุกแถวสมุดหนักเท่ากัน


def show(v): return f"จุดเริ่มที่ทุนไม่พอ {v['short']}/{v['starts']} โอกาสล้างใต้การสุ่มแบบนี้ {'ไม่ได้คิด' if np.isnan(v['ruin']) else format(v['ruin'], '.1%')}{' (ก้อน 26 สัปดาห์ {:.1%} · 1 สัปดาห์ {:.1%})'.format(*v['both']) if 'both' in v else ''} รายได้ต่อปี ${v['year']:+,.0f} ไม้จริง {v['n']}"


def tell(name, D, first, last, methods=GU.METHODS, n=3000):
    """บรรทัดผลของสูตรเดียว: ไม่มีตัวคุมและทุกตัวคุม → (ข้อความ, {กติกา: ผลของ count}) · แย่สุดรวม margin เหมือน worth.py"""
    y, c, s, day, net, worst, paid = D; worst = worst - PRICE / GOAL.LEV; col = lambda z: z[:, None]; on = GU.one(*(col(z) for z in (y, c, s, day, paid))); res = {}
    rule = lambda ix, dd: {"ไม่มีตัวคุม": ix >= 0, **{m: v for m, v in GU.one(np.where(ix < 0, np.nan, y[ix]), c[ix], s[ix], dd, paid[ix]).items() if m in methods}}; risk = [GU.ruins(rule, day, first, last, net, worst, b, n) for b in (26, 1)]
    for m in ("ไม่มีตัวคุม", *methods):
        live = np.ones((len(y), 1), bool) if m == "ไม่มีตัวคุม" else on[m]; res[m] = count(day, net, worst, live[:, 0], first, last, max(r[m][0] for r in risk)); res[m]["both"] = [float(r[m][0]) for r in risk]
    return f"{name}: " + " · ".join(f"{m} {show(v)}" for m, v in res.items()), res


def proven(net, day, cells): return X.bound(net, np.zeros(len(net), int), day.astype(int), share=R.SHARE["O"] / (cells + R.PRIOR["O"]))["lo"] > 0 if len(np.unique(day.astype(int))) >= 30 else False


def judge(R_, m):
    """แผน §5 · ใช่ = จุดเริ่มที่ทุนไม่พอรวมลดลง ไม่มีสูตรใดเพิ่มขึ้น โอกาสทุนหมดเฉลี่ยลดลง และสูตรที่พิสูจน์แล้วว่ากำไรเก็บรายได้ก่อนค่าเครื่องอย่างน้อย 70%"""
    if not R_: return "ไม่มีสูตรให้วัด"
    base = "ไม่มีตัวคุม"; opened = [r for r in R_ if r[m]["n"]]
    if not opened: return f"ไม่ได้ใช้งาน เท่ากับไม่เทรด (ไม่เคยเปิดเงินจริงเลยใน {len(R_)} สูตร)"
    tot = lambda k, f, L: (f([r[m][k] for r in L]), f([r[base][k] for r in L])); (s1, s0), (p1, p0), (y1, y0) = tot("short", sum, opened), tot("ruin", np.mean, opened), tot("year", sum, opened); worse = sum(r[m]["short"] > r[base]["short"] for r in opened); sure = [r for r in R_ if r.get("จริง") and r[base]["year"] > 0]; tag = sum(r["จริง"] == R.SAME for r in sure); a, b = tot("year", sum, sure) if sure else (0., 0.)
    word = "ไม่มีอะไรให้กัน บอกไม่ได้" if not s0 else "ไม่" if s1 >= s0 or worse or p1 >= p0 else "ใช่เฉพาะการกันทุนหมด" if not sure else "ใช่" if a >= .7 * b else f"กันได้ แต่แลกด้วยรายได้ ${b - a:,.0f} ต่อปี"; kept = f"{a / b:.0%} ของ {len(sure)} สูตรที่พิสูจน์แล้วว่ากำไร" + (f" (ใช้ยืนยันไม่ได้ {tag} สูตร: คำถามมาจากช่วงปีเดียวกัน)" if tag else "") if sure else "บอกไม่ได้ ไม่มีสูตรที่พิสูจน์แล้วว่ากำไร"
    return f"{word} · เปิดเงินจริง {len(opened)} จาก {len(R_)} สูตร · จุดเริ่มที่ทุนไม่พอ {s0} → {s1} (เพิ่มขึ้น {worse} สูตร) · โอกาสทุนหมดเฉลี่ย {p0:.1%} → {p1:.1%} · รายได้ต่อปีรวม ${y0:+,.0f} → ${y1:+,.0f} · เก็บรายได้ {kept}"


def chosen(B, C, holds, Y=2014): k = [n for n, c in enumerate(C) if hold_of(c) in holds]; way, mu = B.upto(Y); p = GU.choose([C[n]["row"] for n in k], [mu[n] if way[n] else 0. for n in k]); return [(C[k[x]], int(way[k[x]])) for x in p]


def sure_of(real): return real if str(real).startswith(("มีกำไรจริง", R.SAME)) else ""


def owned(w, trades):
    """ไม้ของระบบรวม → ชุดเดียวกับ feed · ความแกว่งคาด = ความผันผวนตอนเข้า × √นาทีถือตามแผน (ไม่ใช้ stop เพราะ stop มีเพดาน $15)"""
    a = np.array([(w.t[y[0]] / DAY, y[3], y[4], y[10], y[11]) for y in trades], float); i = np.array([y[0] for y in trades]); s = np.maximum(w.desk.v[i] * a[:, 4] ** .5 * PRICE, .05); return a[:, 1] / s, ahead(w, w.t[i]), s, a[:, 0], a[:, 2], np.minimum(-a[:, 3] - (a[:, 1] - a[:, 2]), a[:, 2]), a[:, 1] - a[:, 2]


def guard1(w, C, rows, G, N, trades=(), system="", n=3000):
    """คำว่าพิสูจน์แล้วว่ากำไร = คำตัดสินหลักของ GA-1 (rows และระบบ B) ไม่คิดซ้ำ"""
    said = {(r["id"], r["way"]): r["real"] for r in rows}; use = fixed(C, (15, 60)); f = R.Fill(w); first, last = R.year0(2015) / DAY, R.year0(2021) / DAY; out, all_ = ["แถว 311 · ไม้เงาก่อนเงินจริงกับสูตรทีละสูตร (เลือกจากปี 2012–2013 ไม้เงาปี 2014 เงินจริง 2015–2020)"], []
    for c, v in chosen(Bare(w, use), use, (15, 60)):
        D = feed(w, c, v, f)
        if len(D[0]) < 50 or not (D[3] >= first).any(): out.append(f"{c['name']}: ไม้น้อยเกินไป"); continue
        s, r = tell(f"{c['name']} {'ตาม' if v > 0 else 'สวน'}", D, first, last, n=n); r["จริง"] = sure_of(said[c["id"], "ตาม" if v > 0 else "สวน"]); out.append("  " + s); all_.append(r)
    out[1:1] = [f"คำตอบ {m}: {judge(all_, m)}" for m in GU.METHODS]
    if len(trades) > 100: t, r = tell("ระบบรวม B (ไม้เงาปี 2015 เงินจริง 2016–2020)", owned(w, trades), R.year0(2016) / DAY, last, n=n); r["จริง"] = sure_of(system); out.insert(4, t + f" → S3s: {judge([r], 'S3s')}")
    else: out.insert(4, "ระบบรวม B: ไม่มีไม้พอให้วัด")
    return out


def board(w, C, f, first=2014):
    """ตารางร่วมของ 310: ทุก 15 นาทีที่มีเสียงอย่างน้อยหนึ่งช่อง → เสียง, การเดินหารความแกว่ง, ความแกว่ง, ต้นทุนที่รู้ก่อนเข้า, วัน, สุทธิและแย่สุดของฝั่งซื้อกับขาย"""
    q = np.unique(np.concatenate([c["dec"] for c, _ in C])).astype(np.int64); q = q[(q >= R.year0(first)) & (q % 15 == 0) & (q + 15 <= w.cap.next(q))]; i, j, why = w.desk.open(q, q + 15); k = why == 0; q, i, j = q[k], i[k], j[k]; S = np.zeros((len(q), len(C)), np.int8)
    for n, (c, v) in enumerate(C): a = np.searchsorted(q, c["dec"]); ok = (a < len(q)) & (q[np.minimum(a, len(q) - 1)] == c["dec"]); S[a[ok], n] = c["s"][ok] * v
    s = w.desk.v[i] * 15 ** .5 * PRICE; Z = w.desk.both(i, j, plan=np.full(len(i), 15)); O = w.P[0]; y = (O[j] / O[i] - 1) * PRICE / s; d = T.distance(w.desk.v[i], 15) * PRICE; return S, y, s, ahead(w, q), q / DAY, {v: Z[v][1] for v in (1, -1)}, {v: np.minimum(-d - (Z[v][0] - Z[v][1]), Z[v][1]) for v in (1, -1)}, Z[1][0] - Z[1][1]


def guard40(w, C, *_, n=3000, part=200):
    use = fixed(C, (15,)); f = R.Fill(w); pick = [(c, v) for c, v in chosen(Bare(w, use), use, (15,)) if (c["dec"] % 15 == 0).any()]; out = [f"แถว 310 · รวมเสียง {len(pick)} ช่องถือ 15 นาที (S3) เลือกจากปี 2012–2013"]
    if not pick: return out + ["ไม่มีช่องที่คาดว่ามีกำไร"]
    S, y, s, c, day, net, worst, paid = board(w, pick, f); worst = {v: z - PRICE / GOAL.LEV for v, z in worst.items()}; first, last = R.year0(2015) / DAY, R.year0(2021) / DAY; a = int(np.searchsorted(day, first)); col = lambda z: z[:, None]; gain = lambda way, ix=slice(None): (np.where(way > 0, net[1][ix], np.where(way < 0, net[-1][ix], 0.)), np.where(way > 0, worst[1][ix], np.where(way < 0, worst[-1][ix], 0.))); real, paper = GU.many(S[:, None], col(y), col(s), col(c), col(day), col(paid)); per = S * y[:, None] * s[:, None] - (S != 0) * paid[:, None]; cum = np.r_[np.zeros((1, S.shape[1])), np.cumsum(per, 0)]; old = np.searchsorted(day, day - 365.25); P0 = S[:, cum[a].argmax()]; P2 = S[np.arange(len(S)), (cum[:-1] - cum[old]).argmax(1)]; R_ = {}
    for name, way in (("ไม่มีตัวคุม", paper[:, 0]), ("S3", real[:, 0]), ("P0 ช่องดีสุดปีแรก", P0), ("P2 ช่องดีสุดปีล่าสุด", P2)):
        if name in ("ไม่มีตัวคุม", "S3"):
            hits = []
            for block in (26, 1):
                P = GU.paths(int((last - first) // 7), n, block); hit = 0
                for b in range(0, n, part): ix, dd, f0 = GU.lay(day, first, last, P[b:b + part]); empty = ix < 0; W = GU.many(np.where(empty[:, :, None], 0, S[ix]).astype(np.int8), np.where(empty, np.nan, y[ix]), s[ix], c[ix], dd, paid[ix])[0 if name == "S3" else 1]; x, z = gain(W, ix); hit += int(GU.money(np.where(empty, np.nan, x), z, W != 0, f0)[1].sum())
                hits.append(hit)
        x, z = gain(way); R_[name] = count(day, x, z, way != 0, first, last, max(hits) / n if name in ("ไม่มีตัวคุม", "S3") else np.nan); R_[name].update(dict(both=[h / n for h in hits]) if name in ("ไม่มีตัวคุม", "S3") else {}); out.append(f"  {name}: {show(R_[name])}")
    k = (paper[:, 0] != 0) & (np.arange(len(day)) >= a); R_["จริง"] = proven(gain(paper[:, 0])[0][k], day[k], len(C)); out.insert(1, "คำตอบ S3: " + judge([R_], "S3")); return out


def first(w, C, *_, at=2011):
    """294: ปี 2011 จับกำไร $0.39 ได้กี่ช่อง · ใช้จำนวนไม้และความแกว่งเท่านั้น · ช่องที่ไม้ไม่ถึง 30 หรือคิดความคลาดไม่ได้ = จับไม่ได้ และอยู่ในตัวหาร"""
    f = R.Fill(w); yes = tot = few = 0; size = []
    for c in C:
        if c["row"] not in FIXED or c.get("report") or c["pool"] == "I": continue
        row, i, g, _, _, x, st = f(c)[0][1]; q, free, _ = R.clockwork(w, c, row, i, x, st); k = R.single(q, free); k = k[(w.t[i[k]] >= R.year0(at)) & (w.t[i[k]] < R.year0(at + 1))]
        tot += 1; r = T.tally(w.desk, i, g, g, g, k) if len(k) >= 30 else dict(se=np.nan)
        if np.isfinite(r["se"]): size.append((1.96 + .84) * r["se"]); yes += size[-1] <= .39
        else: few += 1
    return [f"แถว 294 · ปี {at} ใช้เพิ่มหลักฐานได้ไหม (ไม่คำนวณกำไร)", f"{'ได้' if tot and yes >= tot / 2 else 'ไม่ได้'} · ช่องที่ปีเดียวจับกำไร $0.39 ได้ {yes} จาก {tot} ช่อง (ในนั้น {few} ช่องไม้น้อยเกินคำนวณ นับว่าจับไม่ได้) · กำไรเล็กสุดที่จับได้ ค่ากลางของช่องที่คำนวณได้ {f'${np.median(size):.2f}' if size else 'ไม่มี'}"]


def years_apart(seed=1):
    """ปีที่ใช้เลือกกับปีที่ใช้วัดต้องไม่ซ้อนกัน: เปลี่ยนผลตั้งแต่ปี Y แล้วทิศ กำไรคาด และรายชื่อช่องของปี Y ต้องเหมือนเดิม · โค้ดผิดโดยตั้งใจ (รวมปี Y) ต้องถูกจับ"""
    g = np.random.default_rng(seed); d = np.arange(R.year0(2012) // DAY, R.year0(2021) // DAY); M = 60; B = Bare.__new__(Bare); B.C = [dict(row=k // 5, pool="O", hold=(15, 60)[k % 2]) for k in range(M)]; B.w = type("W", (), dict(desk=type("D", (), dict(days=d)))); B.N = np.ones((len(d), M, 2), np.float32); B.G = g.normal(.05, 1, (len(d), M, 2)).astype(np.float32); bad = caught = 0
    for Y in range(2013, 2021):
        Z = Bare.__new__(Bare); Z.__dict__.update(B.__dict__); Z.G = B.G.copy(); k = d >= R.year0(Y) // DAY; Z.G[k] = -3 * Z.G[k]; same = lambda y: all(np.array_equal(p, q) for p, q in zip(B.upto(y), Z.upto(y))) and [(id(c), v) for c, v in chosen(B, B.C, (15, 60), y)] == [(id(c), v) for c, v in chosen(Z, B.C, (15, 60), y)]; bad += not same(Y); caught += not same(Y + 1)
    ok = bad == 0 and caught == 8; print(f"ปีเลือกซ้อนปีวัด: ผิด {bad} จาก 8 ปี · โค้ดผิดโดยตั้งใจถูกจับ {caught} จาก 8 ·", "PASS" if ok else "FAIL"); return ok


def unlike(a, b): return max(len(a), len(b)) if len(a) != len(b) else int((a != b).sum())                      # จำนวนไม้ไม่เท่ากัน = ต่างทั้งชุด


def before_entry(w, C):
    """เปลี่ยน spread ทุกนาทีตั้งแต่ cut เป็นห้าเท่า (cut = นาทีเข้าของไม้จริงสามไม้ ต้นทุนหลังออกของไม้นั้นจึงต้องเปลี่ยน): ไม้ที่เข้าไม่เกิน cut ต้องเหมือนเดิมทั้งจำนวน เวลา และต้นทุนที่ใช้ตัดสินใจ (ไม้หลัง cut เปลี่ยนได้ เพราะ stop ฝั่งขายใช้ ask)
    โค้ดผิดโดยตั้งใจ = ใช้ต้นทุนหลังออกตัดสินใจ ต้องถูกจับทุก cut ทั้งไม้ทีละสูตรและตารางร่วม"""
    use = fixed(C, (15, 60)); pick = [(c, 1) for c in use if hold_of(c) == 15 and (c["dec"] % 15 == 0).any()]; mins = lambda day: (day * DAY).round(); all_ = lambda V: ([feed(V, c, v, f) for f in [R.Fill(V)] for c in use for v in (1, -1)], board(V, pick, R.Fill(V))); A, B = all_(w); early = sum((x[3] < R.year0(2014) / DAY).sum() for x in A) + (B[4] < R.year0(2014) / DAY).sum(); at = mins(B[4]); ok = early == 0; bad = 0; caught = []
    for part in (.3, .6, .9):
        cut = at[int(part * len(at))]; sp = w.sp.copy(); sp[w.t >= cut] *= 5; A2, B2 = all_(R.World(w.t, w.P, w.V, sp, w.hours, w.other, w.cal)); same = lambda x, y, day, cols: sum(unlike(x[z][mins(x[day]) <= cut], y[z][mins(y[day]) <= cut]) for z in cols); bad += sum(same(x, y, 3, (1, 3)) for x, y in zip(A, A2)) + same(B, B2, 4, (3, 4)); caught.append((sum(same(x, y, 3, (6,)) for x, y in zip(A, A2)), same(B, B2, 4, (7,))))
    ok &= bad == 0 and min(min(z) for z in caught) > 0; print(f"ต้นทุนก่อนเข้า: ไม้ {sum(len(x[1]) for x in A):,} ตารางร่วม {len(at):,} จุด เปลี่ยนตามอนาคต {bad} · โค้ดผิดโดยตั้งใจถูกจับ (ไม้ทีละสูตร, จุดร่วม) ต่อ cut {[tuple(map(int, z)) for z in caught]} · ไม้ก่อนปี 2014 {early} ·", "PASS" if ok else "FAIL"); return ok


def pooled(w, C):
    """เดินทางของระบบรวมในตัวคุมด้วยไม้จริงของช่องหนึ่งที่ตั้งให้ถือตามแผน 300 นาที ซึ่ง stop ติดเพดาน $15: ความแกว่งต้องตรงสูตรเดียวกับสูตรเดี่ยว · โค้ดผิดโดยตั้งใจ (stop ÷ 2) ต้องต่าง"""
    f = R.Fill(w); c = max(fixed(C, (60,)), key=lambda c: len(c["dec"])); row, i, g, net, low, x, st = f(c)[0][1]; k = np.flatnonzero(w.t[i] >= R.year0(2015)); k = k[np.r_[True, np.diff(i[k]) > 300]]; v = w.desk.v[i[k]] * 300 ** .5 * PRICE; stop = np.minimum(2 * v, 15.); T_ = [(int(i[a]), int(x[a]), 1, float(g[a]), float(net[a]), float(low[a]), 0, 0., 0., 0., float(z), 300.) for a, z in zip(k, stop)]; D = owned(w, T_); line, r = tell("ระบบรวม B", D, R.year0(2016) / DAY, R.year0(2021) / DAY, n=300); capped = (stop == 15).mean(); ok = len(T_) > 100 and capped > .05 and np.allclose(D[2], np.maximum(v, .05)) and not np.allclose(D[2], stop / 2) and set(r) == {"ไม่มีตัวคุม", *GU.METHODS}; print(f"ระบบรวมในตัวคุม: ไม้ {len(T_)} stop ติดเพดาน {capped:.0%} · {line} ·", "PASS" if ok else "FAIL"); return ok


def worded():
    """คำตอบของ 310/311 (r29_worth_plan.md §5) กับกรณีที่คิดมือได้ · โค้ดผิดโดยตั้งใจ = เส้นเก็บรายได้ 0% และไม่ดูสูตรที่แย่ลง ต้องถูกจับ"""
    import inspect
    v = lambda short, ruin, year, n=50: dict(n=n, short=short, starts=72, ruin=ruin, year=year); one = lambda a, b, real="": {"ไม่มีตัวคุม": v(*a), "S3s": v(*b), "จริง": real}; G_ = "มีกำไรจริง"
    want = [([], "ไม่มีสูตรให้วัด"), ([one((9, .5, 50), (0, 0., 0, 0))], "ไม่ได้ใช้งาน เท่ากับไม่เทรด"), ([one((0, .1, 50), (0, 0., 40), G_)], "ไม่มีอะไรให้กัน"), ([one((9, .5, 50), (9, .1, 40), G_)], "ไม่ ·"), ([one((9, .5, 50), (3, .1, 35), G_)], "ใช่ ·"), ([one((9, .5, 50), (3, .1, 34), G_)], "กันได้ แต่แลกด้วยรายได้ $16 ต่อปี"), ([one((9, .5, 50), (3, .1, 35))], "ใช่เฉพาะการกันทุนหมด"),
            ([one((9, .5, 50), (3, .1, 50), G_), one((2, .1, 50), (3, .1, 50), G_)], "ไม่ ·"), ([one((9, .5, 50), (3, .5, 50), G_)], "ไม่ ·"), ([one((9, .5, 50), (3, .1, 45), G_), one((9, .5, 50), (0, 0., 0, 0), G_)], "กันได้ แต่แลกด้วยรายได้ $55 ต่อปี"), ([one((9, .5, -50), (3, .1, -5), G_)], "ใช่เฉพาะการกันทุนหมด")]                     # สูตรที่พิสูจน์แล้วแต่ไม่เคยเปิด = เก็บได้ 0
    test = lambda fn: [w for R_, w in want if not (fn(R_, "S3s") + " ·").startswith(w)]; bad = test(judge); src = inspect.getsource(judge)
    for name, a, b in (("ไม่ดูการเก็บรายได้", "a >= .7 * b", "a >= 0"), ("ไม่ดูสูตรที่แย่ลง", "or worse or", "or")): assert src.count(a) == 1; D = dict(globals()); exec(src.replace(a, b), D); got = test(D["judge"]); print(f"โค้ดผิด {name}: {'จับได้' if got else 'จับไม่ได้'}"); bad += [] if got else [name]
    first, last = R.year0(2015) / DAY, R.year0(2021) / DAY; day = np.array([first + 40, first + 41.5, first + 800.]); r = count(day, np.array([-60., 5., 700.]), np.array([-60., -42., -3.]), np.array([True] * 3), first, last, .5); s_ = count(day, np.array([-60., 5., 700.]), np.array([-60., -42., -3.]), np.array([False, True, True]), first, last, .5)
    d40 = np.repeat(np.arange(40.), 2); wave = np.repeat(np.where(np.arange(40) % 2, 1., -1.), 2); edge_ = float(R.stats.t.ppf(1 - R.SHARE["O"] / (5000 + R.PRIOR["O"]) / 2, 39)) / 39 ** .5      # 40 วัน วันละสองไม้ ±1 รอบค่าเฉลี่ย: ความคลาดคิดมือ = 1/√39
    bad += [] if [proven(wave + edge_ * z, d40, 5000) for z in (1.01, .99)] == [True, False] and not proven(wave[:58] + 9, d40[:58], 5000) else ["คำว่าพิสูจน์แล้วของ 310 ไม่ตรงกับที่คิดมือ"]
    x_, row_ = np.r_[np.full(1000, -.1), np.ones(10)], np.repeat([1, 2], [1000, 10]); z_ = X.pack(x_, row_, np.arange(1010) % 50); bad += [] if abs(yearly(z_[0], [2015]) + 90) < 1e-9 and X.bound(*z_)["mean"] > 0 else ["เงินต่อปีไม่ตรงกับที่คิดมือ (1,000 ไม้ −$0.10 กับ 10 ไม้ +$1 = −$90)"]
    bad += [] if (r["short"], r["starts"], r["n"], round(r["year"], 6)) == (2, 72, 3, 107.5) and (s_["short"], s_["n"], round(s_["year"], 6)) == (0, 2, 117.5) else [f"นับจุดเริ่มผิด {r} {s_}"]; print("คำตอบ 310/311:", "PASS" if not bad else f"FAIL {bad}"); return not bad


def study(w, C, rows, G, N, trades, parts=PARTS, system="", **k):
    for p in parts: s = time.time(); out = {"exit": exit_}.get(p, globals().get(p))(w, C, rows, G, N, *((trades, system) if p == "guard1" else ()), **k.get(p, {})); yield p, out, time.time() - s


if __name__ == "__main__" and sys.argv[1:2] == ["fake"]:
    seed, parts, years = int(sys.argv[2]), sys.argv[3].split(","), int(sys.argv[4]) if len(sys.argv) > 4 else 9; s = time.time(); w = R.fake_world(seed, years); need = {"slope", "scale"} & set(parts); C = R.cells(w, ("316", "290") if need else (), names=set(open(os.path.join(HERE, "in1_names.txt"), encoding="utf-8").read().split("\n")[:12])); print("[ราคาจำลอง] ช่อง", len(C), f"{time.time() - s:.0f} วินาที", flush=True); rows = G = N = None
    if {"hidden", "guard1"} & set(parts):
        rows, G, N, _ = R.table(w, C)
        for r in rows: r["real"] = R.verdict(r, 1.)
    if "look" in parts: sys.exit(0 if before_entry(w, C) & years_apart() & pooled(w, C) & worded() else 1)
    for p, out, z in study(w, C, rows, G, N, (), parts, first=dict(at=2012), guard40=dict(n=int(os.environ.get("R29_PATHS", 3000)))): print(f"== {p} {z:.0f} วินาที"); [print("[ราคาจำลอง]", x, flush=True) for x in out]
if __name__ == "__main__" and sys.argv[1:] == ["--words"]: sys.exit(0 if worded() else 1)
