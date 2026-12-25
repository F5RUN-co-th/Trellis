# -*- coding: utf-8 -*-
"""เทียบ ev2_recompute / ms2_recompute กับตัวรันของโครงการบน 2012–2020 (2011 = ประวัติ ตัดก่อนพิมพ์) · ไฟล์นี้เท่านั้นที่ import code โครงการ
usage: compare2.py own <ev2|ms2> <old|approx|bumpy|moved> | build <approx|bumpy|moved> <shard> | ev2 <old|approx|bumpy|moved> | ms2 <old|hist|approx|bumpy|moved> | years <กรณี> | guard
moved = ข้อมูล bumpy ปี 2014–2020 ที่เลื่อนวันกลับ 522 สัปดาห์ (เป็น 2004–2010) ใช้ซ้อมทางก่อนปี 2011 ทั้งเส้น ไม่ใช่ข้อมูลก่อนปี 2011 จริง"""
import contextlib, io, os, re, sys, time
ROOT = "/home/dev-ai/trellis-test/"; REPO = ROOT + "probe_askstop/repo_f"; HERE = os.path.dirname(os.path.abspath(__file__)); SRC = ROOT + "probe_rec_se/"; sys.path[:0] = [HERE, REPO + "/Scripts"]
import numpy as np
F9 = [REPO + "/D:/workspace/Doc/T.me/R&D/Gloo/Data/XAUUSD_M1_%d.csv" % y for y in range(2011, 2021)]; NS = 4
FILES = dict(old=F9, hist=F9, approx=[SRC + f"m1_approx_{y}.csv" for y in range(2011, 2021)], bumpy=[SRC + f"m1_bumpy_{y}.csv" for y in range(2011, 2021)], moved=[HERE + "/m1_moved.csv"])
TK = ROOT + "probe_ev1/ticks_a92.csv"; SPAN = dict(approx=("2012-01-01", "2020-12-31"), bumpy=("2012-01-01", "2020-12-31"), moved=("2003-05-05", "2010-12-31")); D12 = 15340                      # 2012-01-01
SHOW = dict(ev2="EV2N", ms2="MS2")


def cmp(name, a, b, tol=1e-9):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.shape != b.shape: print(f"{name}: ขนาดต่างกัน {a.shape} {b.shape} ✗"); return
    nan = int((np.isnan(a) != np.isnan(b)).sum()); d = np.nan_to_num(np.abs(a - b)); bad = int((d > tol).sum()); print(f"{name}: เทียบ {int(np.isfinite(b).sum())} · ไม่ตรง {bad + nan} · ต่างสูงสุด {d.max() if d.size else 0:.1e}{' ✗' if bad + nan else ''}", flush=True)


def call(card, args):
    """เรียก main ของตัวคำนวณซ้ำใน process เดียวกัน → (exit, stdout, เหตุที่หยุด)"""
    import importlib
    m = importlib.import_module(f"{card}_recompute"); b = io.StringIO()
    try:
        with contextlib.redirect_stdout(b): r = m.main(args); why = ""
    except SystemExit as e: r, why = 1, str(e)
    return r, b.getvalue(), why


def moved():
    from datetime import date, timedelta
    q = {}; p = FILES["moved"][0]
    if os.path.exists(p): return
    with open(p, "w", encoding="utf-8", newline="\n") as w:
        for y in range(2014, 2021):
            for line in open(SRC + f"m1_bumpy_{y}.csv", encoding="utf-8"):
                d = line[:10]
                if d < "2014.01.06": continue
                if d not in q: q[d] = (date(int(d[:4]), int(d[5:7]), int(d[8:10])) - timedelta(weeks=522)).strftime("%Y.%m.%d")
                w.write(q[d] + line[10:])
    for k, n in SHOW.items(): open(f"{HERE}/fake_{k}.txt", "w").write(f"rehearsal\nVERDICT {n} PASS\n")


def own(card, tag):
    if tag == "moved": moved()
    a = ["none" if tag != "moved" else f"{HERE}/fake_{card}.txt", *FILES[tag]]
    if tag == "old": a += ["--bid-only", "--first", "2012-01-01", "--year0", "2012"] + (["--tickcsv", TK] if card == "ev2" else [])
    elif tag == "hist": a += ["--bid-only", "--year0", "2012"]
    elif tag != "moved": a += (["--first", "2012-01-01"] if card == "ev2" else []) + (["--span", *SPAN[tag]] if card == "ev2" else ["--year0", "2012"])
    t = time.time(); r, o, why = call(card, a + ["--dump", f"{HERE}/{card}_{tag}.npz"]); print(f"--- {card}_recompute {tag} · exit {r} · {time.time() - t:.0f} วินาที\n{o}{why}", flush=True)
    open(f"{HERE}/own_{card}_{tag}.txt", "w", encoding="utf-8").write(o)


def nums(s, *pats): return [float(re.search(p, s)[1]) for p in pats]
def line(name, a, b, tol): bad = [i for i, (x, y) in enumerate(zip(a, b)) if abs(x - y) > tol[i]]; print(f"{name}: {len(a)} ค่า · ไม่ตรงเกินการปัด {len(bad)}{' ✗ ' + str(bad) if bad else ''} · ตัวรัน {b} · ของผม {a}", flush=True)


def ev2(tag):
    import ev2_run as ER, ev1_events as E1; C, R2 = ER.C, ER.R2; Z = np.load(f"{HERE}/ev2_{tag}.npz"); K = "bid" if tag == "old" else "ask"
    if tag == "old": A = dict(np.load(ROOT + "probe_ev2/real.npz")); A["tmin"] = A["tmin"] - R2.SHIFT * 1440 if A["tmin"].min() > 28e6 else A["tmin"]; A["date"] = A["date"] - R2.SHIFT if A["date"].min() > 2e4 else A["date"]; y0 = 2012
    else:
        ctx = R2.ctx_of(FILES[tag], True); tick = dict(zip(ctx["tmin"].tolist(), np.round((ctx["ao"] - ctx["o"]) * 100, 1).tolist())); A = ER.rows(ctx, tick); R2.SPAN = SPAN[tag]; h = A["date"] >= (D12 if tag != "moved" else 0); y0 = C.pick(dict(date=A["date"][h], full=A["full"][h]), int(Z["y0"]))[0]
    yr = A["date"].astype("M8[D]").astype("M8[Y]").astype(int) + 1970; print(f"== EV-2 {tag} · ปีแรก ตัวรัน {y0} ของผม {int(Z['y0'])} (ส่วนกติกา DE-2 เทียบแยกใน years)")
    for kind, s, nm in ((0, "", "ระดับ 10$"), (1, "5", "ระดับหลอก 5$")):
        m = (A["kind"] == kind) & (yr[A["j"]] >= y0); cmp(f"{nm} วัน", Z["d" + s], A["date"][A["j"][m]]); cmp(f"{nm} นาทีเข้า", Z["q" + s], A["tmin"][m]); cmp(f"{nm} ทิศ", Z["w" + s], A["w"][m]); cmp(f"{nm} R", Z["R" + s], A["R"][m]); cmp(f"{nm} spread ตอนเข้า", Z["sp" + s], A["sp"][m]); cmp(f"{nm} กำไร 2 ชม. ({K})", Z[f"two{s}_{K}"], A["two"][m])
        if "two0" in A: cmp(f"{nm} กำไร 2 ชม. (exit เดิม)", Z[f"two{s}_bid"], A["two0"][m]); print(f"   SHORT ที่ exit ใหม่ต่างจากเดิม {int((A['two'][m][:, 1] != A['two0'][m][:, 1]).sum())}")
        if kind == 0: cmp("posrange/ret60", Z["X"][:, 1:], np.c_[A["pos"][m], A["r60"][m]]); print(f"t หลังหัก posrange, ret60: ต่าง {abs(float(Z['partial']) - float(E1.partial(A, m, '2ชม'))):.1e}")
    if tag == "old": A.update(avg=A["sp"], open=A["sp"])
    M = ER.main_rows(A); T = C.daily(M, y0)[0]; cmp("ผลรวมรายวัน", Z["T"], -T); t, p = C.decide(T); v = E1.versus({**{c: A[c][yr[A["j"]] >= y0] for c in ER.ROW}, "date": A["date"]}, "2ชม"); mine = Z["T"].sum() / np.sqrt((Z["T"] ** 2).sum()); print(f"t: ต่าง {abs(mine + t):.1e} · t เทียบระดับหลอก: ต่าง {abs(float(Z['far']) - v):.1e} · ตัด 5/20 วัน: ต่าง {abs(Z['cut'][0] - ER.trim(T, 5)):.1e} / {abs(Z['cut'][1] - ER.trim(T, 20)):.1e} · p ตัวรัน {p:.6f}")
    if tag != "old":
        ER.load = lambda f, d: (A, y0, {}); b = io.StringIO()
        with contextlib.redirect_stdout(b): ER.test("", [])
        s, o = b.getvalue(), open(f"{HERE}/own_ev2_{tag}.txt", encoding="utf-8").read(); print("บรรทัดของตัวรัน: " + s.replace("\n", " | ")); g = r"([+-]?\d+\.\d+)"
        line("ค่าที่พิมพ์", nums(o, r"วัน (\d+) ·", r"ไม้ (\d+) ·", r"· t " + g, r"\(ไปต่อ\) " + g, r"ไปต่อเฉลี่ย " + g, r"หลังต้นทุน " + g, r"หลอก 5\$ " + g, r"ใหญ่สุด t " + g, r"ใหญ่สุด t [+-][\d.]+ / " + g, r"เดิม \(รายงานอย่างเดียว\): t " + g), nums(s, r"วัน (\d+) ·", r"ไม้ (\d+) ·", r"· t " + g, r"\(ไปต่อ\) " + g, r"ไปต่อเฉลี่ย " + g, r"หลังต้นทุน " + g, r"หลอก 5\$ " + g, r"ใหญ่สุด t " + g, r"ใหญ่สุด t [+-][\d.]+ / " + g, r"เดิม \(รายงานอย่างเดียว\): t " + g), [0, 0, .0051, .003, .000051, .000051, .0051, .0051, .0051, .0051])


def build(tag, shard):
    import ms2_run as M; t = time.time(); M.build(f"{HERE}/run_{tag}_{shard}.npz", shard, NS, FILES[tag], True); print(f"{time.time() - t:.0f} วินาที")


def ms2(tag):
    import ms2_run as M; R2, S1 = M.R2, M.S1; bid = tag in ("old", "hist"); Z = np.load(f"{HERE}/ms2_{tag}.npz"); load = M.load
    if bid: A = {k: v for k, v in np.load(ROOT + "probe_askstop/gd/m0.npz").items()}; o = np.argsort(A["day"]); A = {k: v[o] if np.ndim(v) and len(v) == len(o) else v for k, v in A.items()}; A["yr"] = A["day"].astype("M8[D]").astype("M8[Y]").astype(int) + 1970
    else: A = load([f"{HERE}/run_{tag}_{i}.npz" for i in range(NS)])
    cut = lambda A, k: {q: v[k] if np.ndim(v) and len(v) == len(k) else v for q, v in A.items()}
    if tag == "old": A = cut(A, A["yr"] >= 2012)
    if tag == "moved": y0, m = M.use(A)
    else: y0 = 2012; m = A["yr"] >= y0          # กติกาเลือกปีเทียบแยกใน years และ moved
    print(f"== MS-2 {tag} · ปีแรก ตัวรัน {y0} ของผม {int(Z['y0'])} · แถวประวัติ {int((~m).sum())}"); K = "bid" if bid else "ask"
    cmp("วัน", Z["d"], A["day"][m]); cmp("R", Z["R"], A["R"][m]); cmp("17 ตัวแปร", Z["X"], A["X"][m]); cmp("กำไรสองฝั่ง", Z["pay_" + K], A["P"][m][:, S1.K:])
    if not bid: cmp("กำไรสองฝั่ง (exit เดิม)", Z["pay_bid"], A["P0"][m][:, S1.K:]); print(f"   SHORT ที่ exit ใหม่ต่างจากเดิม {int((np.nan_to_num(A['P'][m][:, S1.K:, 1]) != np.nan_to_num(A['P0'][m][:, S1.K:, 1])).sum())}")
    v = A["E"][..., M.D.ONAMES.index("pd_range")]; f = np.isfinite(v); a = np.where(f.any(1), np.where(f, v, 0).sum(1) / np.maximum(f.sum(1), 1), np.nan) * A["R"]; cmp("กรอบวันก่อน", Z["a"], a[m])
    z = M.score(A["X"], A["E"], A["R"], m)[2]; cmp("คะแนนเดียว", np.nan_to_num(Z["z"]), z); y = S1.outcome(A["P"], A["R"])[m][:, S1.K:]; T, k = M.daily(z, y); cmp("วันที่มีคะแนน", Z["dT"], A["day"][m][k]); cmp("ผลรวมรายวัน", Z["T"], T); b = M.blocks(T); t = M.tval(b); p = M.pval(t, len(b)); print(f"ช่วง {len(b)} · t ต่าง {abs(t - Z['stat'][0]):.1e} · p ต่าง {abs(p - Z['stat'][1]):.1e}")
    if not bid:
        M.load = lambda f: A; M.use = lambda _A: (y0, m); s = io.StringIO()
        with contextlib.redirect_stdout(s): M.test([])
        s, o = s.getvalue(), open(f"{HERE}/own_ms2_{tag}.txt", encoding="utf-8").read(); print("บรรทัดของตัวรัน: " + s.replace("\n", " | ")); g = r"([+-]?\d+\.\d+)"
        line("ค่าที่พิมพ์", nums(o, r"วันที่มีคะแนน (\d+)", r"ช่วง (\d+) ·", r"· t " + g, r"\(ลบ\) " + g, r"หักค่าเฉลี่ย " + g, r"corr " + g, r"เดิม \(รายงานอย่างเดียว\): t " + g), nums(s, r"วัน (\d+) ·", r"ช่วง (\d+) ·", r"· t " + g, r"เทียบ BH " + g, r"หักค่าเฉลี่ย " + g, r"corr " + g, r"เดิม \(รายงานอย่างเดียว\): t " + g), [0, 0, .00051, .0000051, .0000011, .000051, .00051])


def years(names):
    """กติกาเลือกปีของทั้งสองใบเมื่อข้อมูลขาด: ตัดแท่งจริงออก แล้วให้ทั้งสองฝั่งหาเหตุการณ์และความครบใหม่เอง · ช่วง 2012–2015 · ไม่คำนวณกำไร (ใส่ 0)"""
    import ms2_run as M, de2_recompute as S, ev2_recompute as V, ms2_recompute as W, ev1_events as E1; from opportunity_validation import build_days
    R2, C = M.R2, __import__("dc2_run"); D = M.D; span = ("2012-01-01", "2015-12-31"); R2.SPAN = span; f = FILES["bumpy"][:5]; B = S.read_m1(f); ctx = R2.ctx_of(f, True); day = B["m"] // 1440; tod = B["m"] % 1440; yr = S.year_of(day); dn = S.dnum; g = np.random.default_rng(3); y13 = yr == 2013; pre = lambda *hs: np.isin(tod, [h * 60 - i for h in hs for i in range(1, 6)]); gone = lambda a, b: (day >= dn(a)) & (day <= dn(b)); X = {
        "ไม่ตัด": np.zeros(len(day), bool), "2013 ไม่มี 5 นาทีก่อน 06 และ 07": y13 & pre(6, 7), "2013 ไม่มี 5 นาทีก่อน 17–20": y13 & pre(17, 18, 19, 20), "2013 สุ่มหาย 22% ของแท่ง": y13 & (g.random(len(day)) < .22), "2013 ไม่มีชั่วโมง 1–3": y13 & (tod < 240),
        "2013 หายครึ่งปีแรก": gone("2013-01-01", "2013-06-30"), "2014 หาย 5 วันทำการ": gone("2014-05-12", "2014-05-16"), "2014 หาย 6 วันทำการ": gone("2014-05-12", "2014-05-19"), "จบกลางปี 2015": day > dn("2015-06-30"), "2015 ไม่มี 5 นาทีก่อน 17–20": (yr == 2015) & pre(17, 18, 19, 20), "2015 สุ่มหาย 22% ของแท่ง": (yr == 2015) & (g.random(len(day)) < .22), "มีวันปี 2011 อยู่ในตาราง": None}
    def tried(fn):
        try: return fn()
        except SystemExit: return "หยุด"
    for i, (n, drop) in enumerate(X.items()):
        if str(i) not in names: continue
        keep = np.ones(len(day), bool) if drop is None else ~drop; b = {k: v[keep] for k, v in B.items()}; c = {k: v[keep] for k, v in ctx.items()}; c11 = -1 if drop is None else dn("2012-01-01")
        days = [x for x in S.day_table(b) if x["d"] >= c11]; has = np.zeros((len(days), 16), bool)
        for r, x in enumerate(days):
            t = b["m"][x["a"]:x["z"]] % 1440
            for k, h in enumerate(W.HRS): j = int((t < h * 60).sum()) - 1; has[r, k] = not (x["friday"] and h > 18) and j >= 240 and t[j] >= h * 60 - 5
        q = io.StringIO()
        with contextlib.redirect_stdout(q): mm = tried(lambda: W.year_rule(b, days, has, span)); me = tried(lambda: V.year_rule(b, days, dict(span=span)))
        tab = build_days(c); P = D.rows(c, tab, lambda *_: (0., False))[2]; d = np.array([int(np.datetime64(x["dts"], "D").astype(int)) - R2.SHIFT for x in tab]); k = d >= c11; A = dict(P=P[k], day=d[k], yr=S.year_of(d[k]), info=R2.info(c), bars=np.unique(c["day"]) - R2.SHIFT); A2 = dict(A, P=A["P"][:, :]); rm = tried(lambda: M.use(A)[0]); T = E1.table(c); full = C.day_cover(c, T); dd = np.array([x["day"] for x in T]) - R2.SHIFT; z = dd >= c11; re_ = tried(lambda: C.pick(dict(date=dd[z], full=full[z]), R2.use(A2)[0])[0]); print(f"{i} {n}: MS-2 ตัวรัน {rm} ของผม {mm} · EV-2 ตัวรัน {re_} ของผม {me} · {'ตรง' if rm == mm and re_ == me else 'ไม่ตรง ✗'}", flush=True)


def guard():
    L = open(FILES["bumpy"][0], encoding="utf-8").read().splitlines()[:30000]; p = HERE + "/guard.csv"; w = HERE + "/wrong.txt"; open(w, "w").write("x\nVERDICT DE2 PASS\nVERDICT DC2 PASS\n"); nine = L[:9] + ["\t".join(L[9].split("\t")[:9])] + L[10:]
    for what, lines, res in (("ปี 2009 ไม่มีไฟล์ผล", ["2009" + x[4:] for x in L], "none"), ("ปี 2009 มีไฟล์ผลของใบอื่น", ["2009" + x[4:] for x in L], w), ("ปี 2009 ชี้ไฟล์ที่ไม่มี", ["2009" + x[4:] for x in L], HERE + "/nofile.txt"), ("ปี 2021", ["2021" + x[4:] for x in L], "none"), ("แถว 9 ช่อง", nine, "none"), ("ask ต่ำกว่า bid", L[:9] + ["\t".join(L[9].split("\t")[:9] + ["1.00", "1.00"])] + L[10:], "none")):
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        for s in ("ev2", "ms2"): r, o, why = call(s, [res, p]); print(f"{s} · {what}: exit {r} · พิมพ์ผล {'ใช่ ✗' if ' t ' in o else 'ไม่'} · {why[:110]}", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]
    if a[0] == "own": own(a[1], a[2])
    elif a[0] == "build": build(a[1], int(a[2]))
    elif a[0] == "years": years(a[1:])
    elif a[0] == "guard": guard()
    else: dict(ev2=ev2, ms2=ms2)[a[0]](a[1])
