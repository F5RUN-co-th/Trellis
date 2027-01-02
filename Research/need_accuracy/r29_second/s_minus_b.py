"""Does system S earn more than system B (and S0 than B0)? Worked out again by the separate program versus_s.py from the saved trades, and compared with what the main program wrote (X6-04).
usage: s_minus_b.py <folder of the opening>            one line for each price and pair, last line S-B SAME or S-B DIFFERENT (exit 1)
       s_minus_b.py --selftest
Reads trades.csv and systems.json of the three prices only. The trades themselves were checked before by real_in.py."""
import csv, datetime, glob, json, math, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import versus_s as V
V.YEARS = (datetime.date(2021, 1, 1) - datetime.date(2015, 1, 1)).days / 365.25                      # the main program divides by calendar time (6.0014), versus_s by 6; only the unit "per year" differs, never the answer
PRICES, PAIRS, NEAR = ("ฐาน", "ต่ำ25", "สูง25"), (("S", "B"), ("S0", "B0")), 1e-6
COST = {"39": ("สุทธิ 0.39", 4), "28": ("สุทธิ 0.28", 5)}


def home(out, n): return next((d for d in (os.path.join(out, n), *sorted(glob.glob(os.path.join(glob.escape(out), f"redo_*_{n}")))) if os.path.exists(os.path.join(d, "systems.json"))), None)


def one(d):
    """→ [(pair, answer, differences)] of one price"""
    T, out = {}, []
    for r in csv.DictReader(open(os.path.join(d, "trades.csv"), encoding="utf-8-sig")): T.setdefault(r["ระบบ"], []).append(r)
    Z = json.load(open(os.path.join(d, "systems.json"), encoding="utf-8"))["systems"]
    for s, b in PAIRS:
        end, line = [], lambda r: (end.append(int(r["นาทีออก"])), (0, len(end) - 1, 0, 0, float(r[COST["39"][0]]), float(r[COST["28"][0]])))[1]
        S, B = [line(r) for r in T.get(s, ())], [line(r) for r in T.get(b, ())]; raw = {k: V.compare(end, B, S, f) for k, (_, f) in COST.items()}; say, was, bad = V.verdict(*raw.values()), Z[s]["versus"], []
        if say != was["say"]: bad.append(f"answer {say} / {was['say']}")
        for k in COST:
            for a, v in V.shown(raw[k]).items():
                if not (v == was[k][a] or abs(v - was[k][a]) <= NEAR * max(1, abs(v))): bad.append(f"{k} {a} {v} / {was[k][a]}")
        out.append((f"{s}-{b}", f"{say} · {raw['39']['total'] / V.YEARS:+.2f} ต่อปี ขอบ {raw['39']['lo'] / V.YEARS:+.2f} ถึง {raw['39']['hi'] / V.YEARS:+.2f} ที่ $0.39 · {len(S)} กับ {len(B)} ไม้", bad))
    return out


def main(out):
    wrong = 0
    for n in PRICES:
        d = home(out, n)
        if d is None: print(f"STOP no systems of {n}"); return 1
        for pair, text, bad in one(d): print(f"ราคา{n} {pair}: {text} · " + ("same" if not bad else "DIFFERENT " + "; ".join(bad[:4]))); wrong += bool(bad)
    print("S-B " + ("DIFFERENT" if wrong else "SAME")); return int(bool(wrong))


def selftest():
    """two trades a day for 40 weeks, S better by exactly 1 dollar a trade on every other day; the expected sums are counted by hand, then one number of the record is changed at a time"""
    import contextlib, io
    def make(t, change=None):
        for n in PRICES:
            os.makedirs(d := os.path.join(t, n)); rows = [("ระบบ", "นาทีออก", "สุทธิ 0.39", "สุทธิ 0.28")]; days = [7 * w + k for w in range(40) for k in range(5)]
            for s in ("S", "S0", "B", "B0"): rows += [(s, 1440 * x + 60 * h, .5 + (s[0] == "S" and x % 2), .61 + (s[0] == "S" and x % 2)) for x in days for h in (1, 2)]
            csv.writer(f := open(os.path.join(d, "trades.csv"), "w", encoding="utf-8-sig", newline="")).writerows(rows); f.close(); odd = [x for x in days if x % 2]; week = {}
            for x in odd: week[(x + 3) // 7] = week.get((x + 3) // 7, 0) + 2
            wide = max(math.sqrt(sum(v * v for v in q) * len(q) / (len(q) - 1)) * float(V.stats.t.isf(V.SHARE / 2, len(q) - 1)) for q in ([2.] * len(odd), list(week.values()))); total = 2. * len(odd); z = dict(total=total * 365.25 / 2192, wide=wide * 365.25 / 2192, lo=(total - wide) * 365.25 / 2192, hi=(total + wide) * 365.25 / 2192, days=len(odd), weeks=len(week)); v = dict(say="ช่วยจริง" if total > wide else "บอกไม่ได้", **{"39": dict(z), "28": dict(z)})
            if change and n == "สูง25": change(v)
            json.dump(dict(systems={k: dict(versus=v) for k in ("S", "S0")}), open(os.path.join(d, "systems.json"), "w", encoding="utf-8"))
        with contextlib.redirect_stdout(io.StringIO()): return main(t)
    bad = []
    for name, want, change in (("same", 0, None), ("another answer", 1, lambda v: v.update(say="ไม่ช่วย")), *((f"{k} {a}", 1, lambda v, k=k, a=a: v[k].update({a: v[k][a] + .01})) for k in COST for a in ("total", "lo", "hi", "wide", "days", "weeks"))):
        with tempfile.TemporaryDirectory() as t: got = make(t, change)
        print("OK  " if got == want else "FAIL", name); bad += [] if got == want else [name]
    with tempfile.TemporaryDirectory() as t:
        with contextlib.redirect_stdout(io.StringIO()): got = main(t)
        bad += [] if got == 1 else ["empty folder"]
    print("SELFTEST", "FAIL" if bad else "PASS", bad or ""); return int(bool(bad))


if __name__ == "__main__": a = sys.argv[1:]; sys.exit(selftest() if a == ["--selftest"] else main(a[0]) if len(a) == 1 else (print(__doc__), 2)[1])
