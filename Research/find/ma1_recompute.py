#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ma1_recompute — คำนวณผลชั้น 1 ของใบ MA-1 ซ้ำ (SIM-SEARCH ทอง M1 2012–2020) · เขียนก่อนเปิดผล
อิสระ: อ่าน M1 ดิบ ราคากลาง เวลาเข้าออก การเลือกทีละไม้ กำไรต่อไม้ ความแกว่ง เส้นรอด เข้าช้า 1 นาที เลขสุ่ม p · ใช้ตัวช่วยของ in2_recompute ซึ่งไม่ import code ของใบ
ไม่อิสระ: เวลาและฝั่งของสัญญาณ (สภาพ โมเดล สูตร) มาจาก layer1.npz · ป้าย "สวน" มาจาก g ที่พิมพ์ เพราะไม้ใน layer1 กลับฝั่งแล้ว
ชั้นแน่นอน: ใช้ค่าวิกฤตและ p ของใบ คิดช่วง จับได้ คำตัดสิน รายชื่อ ผลของใบ และช่องที่เลือกใหม่ ต้องตรงทุกจุด · ไม่ตรง = หยุดหาเหตุก่อนใช้ผล (exit 1)
ชั้นสุ่ม: ค่าวิกฤตและ p จาก 40,000 รอบ · คำตัดสินต่างเพราะค่าวิกฤตสุ่มอย่างเดียว = "ชิดเส้น" ไม่เปลี่ยนผล (ฑ6.161)
ไม่ตรวจ: claim.json, wide.json และชั้น 2
usage: ma1_recompute.py M1DIR layer1.npz ma1_test.out | --selftest (ราคาสุ่ม บน .19)"""
import math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from in2_recompute import load, line, flips, tval, PRICE, COST, DAY
import numpy as np
Z80, WIDE = .841621, .12                                                                              # ค่าเผื่อของค่าวิกฤต ตรึงก่อนเห็นผล (ฑ6.161)
LINE = re.compile(r"· (\d+) ไม้ · แกว่ง (\S+) bp · เส้นรอด (\S+) · จับได้ (\S+) · g (\S+) \[(\S+), (\S+)\] p (\S+) · เข้าช้า 1 นาที (\S+) · spread \S+ เท่า · (.*)$")


def verdict(x, crit, p, side):
    up, sig = x["g"] + crit * x["se"], p <= .05 and x["g"] > 0; tag = " · มีสัญญาณ" + ("แบบสวนตำรา" if side < 0 else "") if sig else ""
    v = ("ผ่านชั้น 1" if sig and x["g"] >= x["need"] else "ปิด" if up < x["need"] else "ยังบอกไม่ได้") + tag
    return f"ยังบอกไม่ได้ (เข้าช้า 1 นาที g {x['late']:+.3f} ต่ำกว่าเส้นรอด)" if v[0] == "ผ" and not x["late"] >= x["need"] else v


def final(V, see):
    if any(v[0] == "ผ" for v in V): return "มีช่องผ่านชั้น 1 → ตัดสินที่ชั้น 2"
    return "ไม่ผ่าน (ปิดครบทุกช่องที่จับได้)" if any(see) and all(v.startswith("ปิด") for v, s in zip(V, see) if s) else "ยังบอกไม่ได้"


def trades(t, mid, L, names):
    """ไม้ทุกช่องจากเวลาและฝั่งของสัญญาณ → รายการช่อง, (วัน × ช่องที่มีไม้), รายการที่ไม่ตรง"""
    at = lambda q: np.searchsorted(t, q); days = np.unique(t // DAY); span = (t[-1] - t[0]) / DAY / 365.25; day = lambda x: int(np.datetime64(x, "D").astype(int)); R, bad = [], []
    for i, n in enumerate(names):
        rule = n[0] == "ค"; gap, first = (60 / 252, int(days[60])) if rule else (2., day("2014-01-01")) if "สูตร" in n else (1., day("2013-01-01")); a, z, s, hold = L[f"{i}_a"], L[f"{i}_z"], L[f"{i}_side"].astype(int), int(L["hold"][i]); x = dict(n=n, rule=rule, N=0); R.append(x)
        if hold != int(n.split("ถือ ")[1].split()[0]): bad.append((n, "เวลาถือ"))
        if not len(a): continue
        ia, iz, q = at(a), at(z), a // 15 * 15
        if not ((t[ia] == a).all() and (t[iz] == z).all() and (np.diff(a) > 0).all() and a.min() // DAY >= first and (a - q <= 5).all() and (at(q) == ia).all() and (at(a + hold) == iz).all() and (z - a - hold <= 5).all() and (a // DAY == z // DAY).all()): bad.append((n, "เวลาเข้าหรือออก"))
        k, free = [], -1
        for j in range(len(a)):
            if a[j] >= free: k.append(j); free = z[j]
        k = np.array(k); g = s[k] * (mid[iz[k]] / mid[ia[k]] - 1); S = math.sqrt((g ** 2).mean()); d = np.searchsorted(days, a[k] // DAY); q = np.bincount(d, g, len(days)); u = np.minimum(at(a[k] + 1), len(t) - 1)
        if not (all(np.array_equal(v[k], L[f"{i}_t_{w}"]) for v, w in ((a, "a"), (z, "z"), (s, "s"))) and np.allclose(g, L[f"{i}_t_g"], atol=1e-12)): bad.append((n, "ไม้หรือกำไรต่อไม้"))
        x.update(N=len(k), S=S, g=g.mean() / S, se=math.sqrt((q ** 2).sum()) / len(k) / S, need=line(S, len(k) / (span - gap) * 5), late=(s[k] * (mid[iz[k]] / mid[u] - 1)).mean() / S, bp=g.mean() * 1e4, r=g, q=q, yr=(a[k] // DAY).astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970)
    return R, np.array([x["q"] for x in R if x["N"]]).T, bad


def check(t, mid, L, text):
    """→ รายการที่ไม่ตรงของชั้นแน่นอน · พิมพ์ผลสองชั้น"""
    names = [str(x) for x in L["names"]]; R, D, bad = trades(t, mid, L, names); crit = float(L["crit"]); V, see = [], []; eq = lambda n, w, a, b, e: None if abs(float(a) - b) <= e else bad.append((n, w, a, b)); same = lambda n, w, a, b: None if a == b else bad.append((n, w, a, b)); same("ใบ", "จำนวนช่อง", len(set(names)), 108)
    for i, x in enumerate(R):
        n = x["n"]; l = next((l for l in text if l.startswith(n + " · ")), ""); w = LINE.search(l)
        if not w: bad.append((n, "ไม่มีบรรทัดผล")); V.append("?"); see.append(False); continue
        w = w.groups(); same(n, "จำนวนไม้", int(w[0]), x["N"])
        if not x["N"]: V.append("ยังบอกไม่ได้ (ไม่มีไม้)"); see.append(False); same(n, "คำตัดสิน", str(L["verdict"][i]), V[-1]); same(n, "คำตัดสินที่พิมพ์", w[9], V[-1]); continue
        raw = float(w[4]); side = -1 if x["rule"] and w[4][0] == "-" else 1; x["side"] = side; p = float(L["p"][i]); mde = (crit + Z80) * x["se"]
        for k in ("g", "se", "need", "S"): eq(n, k, L[k][i], x[k], 1e-9)
        for k, a, b, e in (("แกว่ง", w[1], x["S"] * 1e4, .051), ("เส้นรอด", w[2], x["need"], 6e-4), ("จับได้", w[3], mde, 6e-4), ("g ที่พิมพ์", raw, x["g"] * side, 6e-4), ("ขอบล่าง", w[5], x["g"] * side - crit * x["se"], 6e-4), ("ขอบบน", w[6], x["g"] * side + crit * x["se"], 6e-4), ("p ที่พิมพ์", w[7], p, 6e-5), ("เข้าช้า", w[8], x["late"], 6e-4)): eq(n, k, a, b, e)
        V.append(verdict(x, crit, p, side)); see.append(mde <= x["need"]); same(n, "คำตัดสิน", str(L["verdict"][i]), V[-1]); same(n, "คำตัดสินที่พิมพ์", w[9], V[-1])
    ok = [i for i, v in enumerate(V) if v[0] == "ผ"]; pick = max(ok, key=lambda i: R[i]["g"] - crit * R[i]["se"] - R[i]["need"]) if ok else -1; same("ใบ", "ช่องที่เลือก", int(L["pick"]), pick); same("ใบ", "จำนวนช่องที่ผ่าน", int(L["passed"]), len(ok)); mine = final(V, see)
    head = f"ช่อง 108 · ค่าวิกฤต {crit:.2f} · จับได้ถึงเส้นรอด {sum(see)} ช่อง · ปิด {sum(v.startswith('ปิด') for v in V)} ช่อง · จับไม่ได้: {[n for n, k in zip(names, see) if not k]}"
    for w, a in (("บรรทัดสรุป", head), ("ผลของใบ", "ผลชั้น 1 ของใบ: " + mine), ("ชื่อช่องที่เลือก", f"ช่องที่เลือก: {names[pick] if pick >= 0 else 'ไม่มี'} · ")): any(l.startswith(a) if a.endswith("· ") else l == a for l in text) or bad.append(("ใบ", w, a))
    print(f"ชั้นแน่นอน: ไม่ตรง {len(bad)} จุด {bad[:20]}\nผลของใบชั้น 1: {mine} · {head}\nช่องที่เลือก: {names[pick] if pick >= 0 else 'ไม่มี'} · p ≤ 0.05 {sum(float(L['p'][i]) <= .05 for i in range(len(R)) if R[i]['N'])} ช่อง")
    days = np.unique(t // DAY); M, T = flips(D, np.random.default_rng(987654321), 40000); cr = np.quantile(M, .95); MW, TW = flips(D, np.random.default_rng(55), 20000, (days + 3) // 7); live = [i for i, x in enumerate(R) if x["N"]]; far, near = [], []
    for j, i in enumerate(live):
        x = R[i]; x["p"], x["pw"] = ((1 + (m >= abs(v[j]) - 1e-9).sum()) / (len(m) + 1) for m, v in ((M, T), (MW, TW))); old = float(L["p"][i]); v = verdict(x, cr, x["p"], x.get("side", 1))
        if abs(old - x["p"]) >= 4 * math.sqrt(x["p"] * (1 - x["p"]) * (1 / 2000 + 1 / len(M))) + .001: far.append((x["n"], old, round(x["p"], 4)))
        if v != V[i]: near.append((x["n"], V[i], v))
    print(f"ชั้นสุ่ม: ค่าวิกฤต {cr:.3f} ใบ {crit:.3f} {'ในค่าเผื่อ' if abs(cr - crit) <= WIDE else 'เกินค่าเผื่อ'} · สลับทั้งสัปดาห์ {np.quantile(MW, .95):.3f} · p เกินค่าเผื่อ {far} · ชิดเส้น {near}"); lost = len(far) + (abs(cr - crit) > WIDE)
    A = [R[i] for i in live]; z = np.array([math.erfc(abs(tval(x["q"])) / math.sqrt(2)) for x in A]); e = np.argsort(z); m = len(z); bh = np.minimum.accumulate((z[e] * m / np.arange(1, m + 1))[::-1])[::-1]; cm = sum(1 / k for k in range(1, m + 1))
    for h, k in enumerate(e[:15]):
        x = A[k]; f = np.sort(x["q"])[::-1]; print(f"{x['n']}{' (สวน)' if x.get('side', 1) < 0 else ''} · {x['N']} ไม้ · g {x['g']:+.3f} ขอบบน {x['g'] + cr * x['se']:+.3f} เส้น {x['need']:.3f} · {x['bp']:+.3f} bp ต้นทุน {COST / PRICE * 1e4:.3f} · เข้าช้า 1 นาที {x['late']:+.3f} · p {x['p']:.4f} สัปดาห์ {x['pw']:.4f} · BH q {min(1, bh[h]):.3f} BY q {min(1, bh[h] * cm):.3f} · ตัด 10 วันดีสุดเหลือ {f[10:].sum() / f.sum():.0%}\n    ปี: " + " ".join(f"{y}:{x['r'][x['yr'] == y].mean() * 1e4:+.2f}" for y in np.unique(x["yr"])))
    return bad, lost


def selftest():
    """ผลของ r13_open.test บนราคาสุ่มต้องตรง · แก้เลขผิดทีละจุดต้องจับได้ทุกจุด"""
    import contextlib, io, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "need_accuracy")); import r13_open as O
    O.X.POP, O.X.GEN = 40, 4; Ms = O.X.world(np.random.default_rng(21), 900); t = Ms[0]["t"]; P = O.R.world(np.random.default_rng(21), 900)[1]; B = P - np.array([[.1]] * 4 + [[0]]); real = O.cells; O.second = lambda t, P, out: print(f"ช่องที่เลือก: {(lambda L: str(L['names'][int(L['pick'])]) if int(L['pick']) >= 0 else 'ไม่มี')(np.load(os.path.join(out, 'layer1.npz')))} · "); O.extra = lambda *q: None; made = real(t, P, Ms)

    def run(who, sign, d):
        def cells(*q, **k):                                                                              # ให้ช่องเดียวรู้อนาคต 80% ของครั้ง ไม้และราคายังสอดคล้องกัน
            got = {n: dict(x) for n, x in made[0].items()}
            if who: x = got[who]; a, z, s, h = x["sig"]; r = P[0][np.searchsorted(t, z)] / P[0][np.searchsorted(t, a)] - 1; s = np.where(np.random.default_rng(3).random(len(a)) < .8, 1, -1) * np.where(r >= 0, 1, -1) * sign; k = np.searchsorted(a, x["a"]); x.update(sig=(a, z, s, h), s=s[k].astype(float), g=s[k] * r[k])
            return got, made[1]
        O.cells = cells; h = io.StringIO(); os.makedirs(d)
        with contextlib.redirect_stdout(h): O.test(t, B, P, Ms, d)
        return dict(np.load(os.path.join(d, "layer1.npz"))), h.getvalue().splitlines()

    def quiet(L, text):
        h = io.StringIO()
        with contextlib.redirect_stdout(h): r = check(t, P[0], L, text)
        return r, h.getvalue()
    with tempfile.TemporaryDirectory() as d:
        for k, (who, sign) in enumerate(((None, 1), ("วิธี ก ทางเดิน 60 ถือ 15", 1), ("ค A tick มาก 20% หน้าต่าง 15 ถือ 15", -1))):
            L, text = run(who, sign, os.path.join(d, str(k))); (bad, lost), o = quiet(L, text); assert not bad and not lost, o[:3000]; names = [str(x) for x in L["names"]]; assert (int(L["pick"]) >= 0) == bool(who) and (not who or names[int(L["pick"])] == who), (who, L["pick"]); print(f"ตรง: {who or 'ไม่มีผลฝัง'} · {o.splitlines()[1][:60]}")
            j = names.index(who or names[0]); at = next(i for i, l in enumerate(text) if l.startswith(names[j] + " · ")); hit = []
            for w in ("pick", "passed", "crit", "g", "se", "need", "p", "verdict", "hold", f"{j}_t_g", f"{j}_side", f"{j}_z"):   # เลขในไฟล์ผล
                M = {a: np.array(b) for a, b in L.items()}
                if w == "verdict": M[w][j] = "ปิด · มีสัญญาณ" if str(M[w][j]) == "ปิด" else "ปิด"
                elif w == "pick": M[w] = np.array((int(L[w]) + 2) % 108)
                elif M[w].ndim == 0: M[w] = M[w] + 1
                elif w == f"{j}_side": M[w][0] *= -1
                elif w == f"{j}_z": M[w][0] += 1
                elif w == "p": M[w][j] = .5 if M[w][j] < .3 else .01
                elif w == f"{j}_t_g": M[w][0] += 1e-6
                else: M[w][j] += 1 if w == "hold" else .01
                assert quiet(M, text)[0][0], ("จับไม่ได้", who, w); hit.append(w)
            num = [m.span(k) for m in [LINE.search(text[at])] for k in range(1, 10)]                       # เลขทุกช่องในบรรทัดผล และข้อความสรุป
            for a, b in num: q = list(text); v = text[at][a:b]; q[at] = text[at][:a] + (str(int(v) + 1) if v.isdigit() else f"{float(v) + (.2 if a == num[1][0] else .01):+.4f}") + text[at][b:]; assert quiet(L, q)[0][0], ("จับไม่ได้", who, v)
            for w, new in (("คำตัดสินที่พิมพ์", {at: text[at] + "!"}), ("ผลของใบ", {i: l + "!" for i, l in enumerate(text) if l.startswith("ผลชั้น 1 ของใบ")}), ("สรุป", {i: l.replace("ปิด ", "ปิด 1") for i, l in enumerate(text) if l.startswith("ช่อง 108")}), ("ช่องที่เลือก", {i: "ช่องที่เลือก: อื่น · " for i, l in enumerate(text) if l.startswith("ช่องที่เลือก")})): assert new and quiet(L, [new.get(i, l) for i, l in enumerate(text)])[0][0], ("จับไม่ได้", who, w)
            print(f"จับได้ {len(hit)} จุดในไฟล์ผล {len(num)} เลขในบรรทัด 4 ข้อความ")
    print("SELFTEST PASS"); return 0


def main(src, npz, out):
    t, o, c, sp = load(src); print(f"[SIM-SEARCH 2012–2020 · คำนวณซ้ำ] แท่ง {len(t)} · วัน {len(np.unique(t // DAY))}"); bad, lost = check(t, o + sp / 2, np.load(npz), open(out, encoding="utf-8").read().splitlines()); return int(bool(bad) or lost > 0)


if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(*sys.argv[1:]))
