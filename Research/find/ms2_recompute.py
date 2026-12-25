# -*- coding: utf-8 -*-
"""ms2_recompute — คำนวณซ้ำอิสระของ card MS-2 (โมเมนตัมระหว่างวันอ่อนลงเมื่อความผันผวน 20 วันสูง) จาก M1 csv 11 ช่อง
ใช้ส่วนกลางของ de2_recompute.py ในโฟลเดอร์เดียวกัน · ไม่ import code ของโครงการ
usage: ms2_recompute.py <ผล MS2 ที่เปิดแล้ว|none> <m1.csv…> [ตัวเลือกเดียวกับ de2_recompute]
  ข้อมูลที่มีวันก่อน 2011 จะไม่คำนวณถ้าไม่ให้ไฟล์ผลที่มีบรรทัด "VERDICT MS2 " · ข้อมูลหลังปี 2020 = หยุด
  คะแนนที่อันดับกลางพอดี (= 0) ถือว่าไม่มีค่า ตาม scores() ที่ card ระบุ · พิมพ์ผลเมื่อไม่ตัดคะแนนกลุ่มนี้คู่กัน (รายงานอย่างเดียว)
หน่วยผล = R"""
import sys, time
import numpy as np
from scipy.stats import norm, t as student
import de2_recompute as C

HRS = tuple(range(6, 22)); BLOCK = 90
VARS = ["ret5", "ret15", "ret60", "ret240", "posrange", "dist_pdh", "dist_pdl", "vol30", "slope60", "trigpress", "ntrig30", "clv", "clv5", "upwick", "dnwick", "body", "pos_x_slope"]
FIVE = [VARS.index(v) for v in ("ret5", "ret15", "ret60", "ret240", "slope60")]


# ---------- ตัวแปร ----------
def breaks(h, l, c, ph, pl, w=60):
    """แท่งที่ close เพิ่งทะลุกรอบ 60 แท่งก่อนหน้า หรือเพิ่งข้าม high/low ของวันก่อน → (ขึ้น, ลง)"""
    n = len(c); up, dn = np.zeros(n, bool), np.zeros(n, bool)
    if n > w: V = np.lib.stride_tricks.sliding_window_view; up[w:] = c[w:] > V(h, w)[:n - w].max(1); dn[w:] = c[w:] < V(l, w)[:n - w].min(1)
    fresh = lambda s: np.r_[s[:1], s[1:] & ~s[:-1]]; cross = lambda s: np.r_[False, s[1:] & ~s[:-1]]
    return fresh(up) | cross(c > ph), fresh(dn) | cross(c < pl)


def variables(B, x, prev, slots):
    """17 ตัวแปรที่แต่ละแท่งสัญญาณ j (นับจาก 01:00) · prev = (high, low) ของวันก่อนทั้งวัน"""
    s = slice(x["a"], x["z"]); o, h, l, c = (B[k][s] for k in "ohlc"); R = x["R"]; ph, pl = prev; g = np.maximum(h - l, 1e-9); clv = ((c - l) - (h - c)) / g; up, dn = breaks(h, l, c, ph, pl); out = []
    for j in slots:
        top, bot = h[:j + 1].max(), l[:j + 1].min(); pos = (c[j] - bot) / (top - bot) if top > bot else .5; slope = (c[j] - c[j - 60:j + 1].mean()) / R; a, b = int(up[j - 30:j].sum()), int(dn[j - 30:j].sum())
        out.append([(c[j] - c[j - 5]) / R, (c[j] - c[j - 15]) / R, (c[j] - c[j - 60]) / R, (c[j] - c[j - 240]) / R, pos, (c[j] - ph) / R, (c[j] - pl) / R, (h[j - 30:j + 1].max() - l[j - 30:j + 1].min()) / R, slope, a - b, a + b, clv[j], clv[j - 5:j + 1].mean(), (h[j] - max(o[j], c[j])) / g[j], (min(o[j], c[j]) - l[j]) / g[j], abs(c[j] - o[j]) / g[j], pos * slope])
    return out


def ranges(B, days):
    """กรอบของวันก่อนหน้า (แท่งตั้งแต่ 01:00) ต่อแถววัน · ใช้ได้เมื่อวันก่อนมี ≥ 600 แท่ง มีวันก่อนหน้าในไฟล์ ≥ 21 วัน และวันนี้มีแท่งสัญญาณของ 02–05 นาฬิกาอย่างน้อยหนึ่งช่อง (มีแท่งก่อนหน้า ≥ 30)"""
    k = np.flatnonzero(B["m"] % 1440 >= 60); d = B["m"][k] // 1440; f = np.r_[0, np.flatnonzero(np.diff(d)) + 1]; e = np.r_[f[1:], len(k)]; row = {int(q): i for i, q in enumerate(d[f])}; H, L = np.maximum.reduceat(B["h"][k], f), np.minimum.reduceat(B["l"][k], f); out = np.full(len(days), np.nan)
    for i, x in enumerate(days):
        t = B["m"][x["a"]:x["z"]] % 1440; q = row[x["d"]]; early = any(j >= 30 and t[j] >= u * 60 - 5 for u in (2, 3, 4, 5) for j in [int((t < u * 60).sum()) - 1])
        if early and q >= 21 and e[q - 1] - f[q - 1] >= 600: out[i] = H[q - 1] - L[q - 1]
    return out


def vol20(a):
    """ค่าเฉลี่ยกรอบของ 20 แถวล่าสุดที่มีค่า (ต้องมี ≥ 10)"""
    out = np.full(len(a), np.nan)
    for i in range(19, len(a)): q = a[i - 19:i + 1]; q = q[~np.isnan(q)]; out[i] = q.mean() if len(q) >= 10 else np.nan
    return out


# ---------- exit ถึงสิ้นวัน (ทีละไม้ คำนวณทั้งแถวแท่ง) ----------
def finish(B, x, q, entry, side, ask):
    """กำไรเป็นดอลลาร์ของไม้ที่เข้าที่ close ของแท่ง q แล้วถือตั้งแต่แท่งถัดไป · ลำดับ: สิ้นวัน → stop → แท่งสุดท้ายของวันที่จบเร็ว → เลื่อน stop"""
    end = x["last"] if x["eod"] is None else x["eod"]; R = x["R"]; s = slice(q + 1, end + 1); c, o, sp = B["c"][s], B["o"][s], B["s"][s] * C.POINT; n = len(c) - (x["eod"] is not None)
    best = np.maximum.accumulate(np.r_[0., side * (c - entry)])[:-1]; stop = entry + side * np.where(best >= C.TRAIL_AT * R, np.maximum(best - C.TRAIL_GAP * R, -R), -R)          # best = ระยะที่ดีที่สุดก่อนแท่งนี้
    hit = B["l"][s] <= stop if side > 0 else (B["ah"][s] if ask else B["h"][s]) >= stop; w = np.flatnonzero(hit[:n])
    if not len(w): return c[-1] - entry if side > 0 else entry - (c[-1] + sp[-1])
    i = w[0]
    if side > 0: return min(stop[i], o[i]) - C.SLIP_STOP - entry
    return entry - max(stop[i], B["ao"][s][i]) - C.SLIP_STOP if ask else entry - (max(stop[i], o[i]) + C.SLIP_STOP + sp[i])


def events(B, days, rules):
    """→ X (วัน, 16, 17) · กำไรต่อกติกา (วัน, 16, long/short) · ไม่มีเหตุการณ์ = nan"""
    n = len(days); X = np.full((n, 16, len(VARS)), np.nan); P = {r: np.full((n, 16, 2), np.nan) for r in rules}; d = B["m"] // 1440; f = np.r_[0, np.flatnonzero(np.diff(d)) + 1]; H, L = np.maximum.reduceat(B["h"], f), np.minimum.reduceat(B["l"], f); at = {int(q): i for i, q in enumerate(d[f])}
    for i, x in enumerate(days):
        t = B["m"][x["a"]:x["z"]] % 1440; J = [(k, int(np.searchsorted(t, h * 60)) - 1) for k, h in enumerate(HRS) if not (x["friday"] and h > 18)]; J = [(k, j) for k, j in J if j >= 240 and t[j] >= HRS[k] * 60 - 5]
        if not J: continue
        p = at[x["d"]] - 1; X[i, [k for k, _ in J]] = variables(B, x, (H[p], L[p]), [j for _, j in J])
        for k, j in J:
            q = x["a"] + j; c = B["c"][q]; buy, sell = c + B["s"][q] * C.POINT + C.SLIP_ENTRY, c - C.SLIP_ENTRY
            if q == x["last"]:
                C.NOHOLD.append(f"{C.dstr(x['d'])} {HRS[k]}")
                for r in rules: P[r][i, k] = c - buy, sell - (c + B["s"][q] * C.POINT)
                continue
            up = finish(B, x, q, buy, 1, False)
            for r in rules: P[r][i, k] = up, finish(B, x, q, sell, -1, r == "ask")
    return X, P


# ---------- คะแนน ----------
def rank(X):
    """normal score เทียบ 250 แถวก่อนหน้า ช่องเดียวกัน · มีค่า < 60 หรือไม่มีค่า = nan"""
    Z = np.full(X.shape, np.nan)
    for i in range(60, len(X)):
        past, v = X[max(0, i - 250):i], X[i]; n = (~np.isnan(past)).sum(0); u = ((past < v).sum(0) + .5 * (past == v).sum(0) + .5) / (n + 1); Z[i] = np.where((n >= 60) & ~np.isnan(v), norm.ppf(u), np.nan)
    return Z


def composite(X, a, m, middle=True):
    """คะแนนเดียว (แถวที่ใช้ m, 16) · middle = คะแนนที่เป็น 0 พอดีถือว่าไม่มีค่า (ตาม code ที่ card ระบุ)
    ลำดับ: อันดับทุกแถว → ผลคูณกับอันดับผันผวน20 → อันดับ → ตัดเหลือ m → หักค่าคงที่ 17 คะแนนและผันผวน20 ด้วย OLS → เฉลี่ยห้าตัว"""
    gone = (lambda v: np.where(v == 0, np.nan, v)) if middle else (lambda v: v); Z, S = gone(rank(X)), gone(rank(vol20(a)[:, None])[:, 0]); Q = gone(rank(Z * S[:, None, None]))[m]; Z, S = Z[m], S[m]
    use = (~np.isnan(Q)).any(2); W = np.concatenate([np.ones(Z.shape[:2] + (1,)), np.nan_to_num(Z), np.nan_to_num(np.broadcast_to(S[:, None, None], Z.shape[:2] + (1,)))], 2)[use]; q, r = np.linalg.qr(W); Y = np.nan_to_num(Q[use]); left = np.full(Q.shape, np.nan); left[use] = np.where(np.isnan(Q[use]), np.nan, Y - q @ (q.T @ Y))
    return left[..., FIVE].mean(2)


# ---------- สถิติ ----------
def verdict(z, P, R):
    """z (วัน, ชั่วโมง) · nan = ไม่มีคะแนน → ผลรวมรายวันที่มีคะแนน ช่วง 90 วัน t p corr"""
    y = (P[..., 0] - P[..., 1]) / R[:, None]; e = ~np.isnan(z) & ~np.isnan(y); k = e.any(1); T = np.where(e, z * y, 0.).sum(1)[k]; b = np.array([T[i:i + BLOCK].sum() for i in range(0, len(T), BLOCK)]); n = len(b); t = float(b.sum() / np.sqrt((b * b).sum())); s = float(np.sqrt(n) * b.mean() / b.std(ddof=1))
    return dict(T=T, k=k, b=b, t=t, p=float(student.cdf(t, n - 1)), p_true=float(student.cdf(s, n - 1)), corr=float(T.sum() / np.sqrt((z[e] ** 2).sum() * (y[e] ** 2).sum())), events=int(e.sum()), flat=int((~(e & (y != 0)).any(1) & k).sum()))


def year_rule(B, days, has, span, say=print):
    """ปีที่ช้ากว่าระหว่างกติกา DE-2 (ช่อง 12–16) กับปีแรกซึ่งทุกปีหลังจากนั้นมีเหตุการณ์ ≥ 0.80 ของวันทำการ ทั้ง 16 ช่อง และ 6 ช่องแรก"""
    first = C.first_year(B, days, has[:, 6:11], span, say)[0]; d = np.array([x["d"] for x in days]); share = {}
    for y, a, b in C.parts_of(span): m = (d >= a) & (d <= b); w = len(C.weekdays(a, b)); share[y] = (has[m].sum() / (16 * w), has[m, :6].sum() / (6 * w))
    own = C.tail_year(share, (.8, .8)); say("ช่องที่มีเหตุการณ์ 06–21 / 06–11: " + " · ".join(f"{y} {a:.4f}/{b:.4f}" for y, (a, b) in share.items()))
    if own is None: C.stop("ไม่มีปีที่ข้อมูล 06–21 ครบพอ")
    return max(first, own)


def main(argv):
    t0 = time.time(); o, B, days, rules = C.setup(argv, "MS2"); X, P = events(B, days, rules); a = ranges(B, days); R = np.array([x["R"] for x in days]); d = np.array([x["d"] for x in days]); yr = C.year_of(d); has = ~np.isnan(P[rules[0]][..., 0]); y0 = o["year0"] or year_rule(B, days, has, o["span"]); m = yr >= y0; z = composite(X, a, m); r0 = rules[0]; V = verdict(z, P[r0][m], R[m])
    if o["dump"]: h = m; np.savez(o["dump"], d=d[h], R=R[h], X=X[h], a=a[h], y0=y0, z=z, T=V["T"], dT=d[m][V["k"]], stat=[V["t"], V["p"], V["p_true"], V["corr"]], **{"pay_" + k: v[h] for k, v in P.items()})
    print(f"[MS-2 คำนวณซ้ำ · exit {r0}] ปี {y0} ขึ้นไป · แถวประวัติ {int((~m).sum())} · วันที่มีคะแนน {len(V['T'])} · เหตุการณ์ {V['events']} · ช่วง {len(V['b'])} · t {V['t']:+.4f} · p ด้านเดียว (ลบ) {V['p']:.6f} (ค่าแท้เมื่อหักค่าเฉลี่ย {V['p_true']:.6f}) · corr {V['corr']:+.5f} · {'ผ่าน' if V['p'] <= .05 else 'ไม่ผ่าน'}")
    Y = yr[m][V["k"]]; print("รายปี: " + " · ".join(f"{y} {V['T'][Y == y].sum():+.3f}" for y in np.unique(Y)))
    if len(rules) > 1: print(f"ด้วย exit เดิม (รายงานอย่างเดียว): t {verdict(z, P['bid'][m], R[m])['t']:+.4f}")
    U = verdict(composite(X, a, m, False), P[r0][m], R[m]); print(f"ไม่ตัดคะแนนอันดับกลาง (รายงานอย่างเดียว): วัน {len(U['T'])} · เหตุการณ์ {U['events']} · ช่วง {len(U['b'])} · t {U['t']:+.4f} · p {U['p']:.6f}")
    print(f"วันที่มีคะแนนแต่ y เป็นศูนย์ทุกช่อง {V['flat']}"); print(f"เวลา {time.time() - t0:.0f} วินาที"); return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]) if len(sys.argv) > 2 else print(__doc__) or 2)
