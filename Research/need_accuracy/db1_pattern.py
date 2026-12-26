"""db1_pattern.py — วางรูปแบบช่องที่มี tick จริงของปี 2003–2010 บนราคาปี 2012–2020 แล้วดูว่าสัญญาณเหลือเท่าไร · ไม่พิมพ์ทิศหรือกำไร
usage: pack <โฟลเดอร์ bi5> <out.npz> (อ่านเฉพาะเวลา · บน .19) | run <out.npz> <โฟลเดอร์ tick> | --selftest
จับคู่: วันในสัปดาห์เดียวกัน สัปดาห์ลำดับเดียวกันของปี เวลา server · ปี 2003 ใช้ตั้งแต่ 1 ส.ค."""
import datetime as D, lzma, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
YEARS = range(2003, 2011)

def offset(t):
    """ชั่วโมงที่ server เร็วกว่า UTC (EET · EU-DST เปลี่ยน 01:00 UTC อาทิตย์สุดท้ายของ มี.ค. และ ต.ค.)"""
    last = lambda m: (lambda d: d - D.timedelta(days=(d.weekday() + 1) % 7))(D.datetime(t.year, m, 31, 1))
    return 3 if last(3) <= t < last(10) else 2

def pack_year(d):
    """วัน (server) → 17,280 ช่องที่มี tick"""
    y = int(os.path.basename(d)); M = {}
    for f in sorted(os.listdir(d)):
        if not f.endswith(".bi5"): continue
        b = open(os.path.join(d, f), "rb").read()
        if not b: continue
        r = lzma.decompress(b)
        if len(r) % 20: raise SystemExit(f"STOP {f}")
        s = np.unique(np.frombuffer(r, np.dtype([("ms", ">u4"), ("rest", "V16")]))["ms"] // 5000).astype(int); t = D.datetime(y, int(f[:2]), int(f[2:4]), int(f[5:7]))
        if t < D.datetime(2003, 8, 1): continue
        t += D.timedelta(hours=offset(t)); M.setdefault(t.date().toordinal(), np.zeros(17280, bool))[t.hour * 720 + s] = True
    return M

def keep(k, days, bits):
    """ช่องของราคาจริง (เลขช่องเวลา server) ที่ปีต้นแบบมี tick"""
    byw = {}
    for i, a in enumerate(days): byw.setdefault((a - 1) % 7, []).append(i)
    u, inv = np.unique(k // 17280, return_inverse=True); pick = np.full(len(u), -1)
    for j, a in enumerate(u):
        d = D.date(1970, 1, 1) + D.timedelta(days=int(a)); L = byw.get(d.weekday())
        if L: pick[j] = L[(d.timetuple().tm_yday - 1) // 7 % len(L)]
    c = pick[inv]; return (c >= 0) & bits[c, k % 17280]

def year(a):
    import r3_drift_blind as d, db1_thin as t
    npz, path = a; Z = np.load(npz); k, p, _ = d.grid(path); A = t.entries(k, p, 1); out = []
    for y in YEARS: w = keep(k, Z[f"d{y}"], np.unpackbits(Z[f"b{y}"], axis=1, count=17280).astype(bool)); B = t.entries(k[w], p[w], 1); out.append((len(k), w.sum(), len(A), len(B), t.near(B, A) * len(B), t.near(A, B) * len(A)))
    return out

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); v = sys.argv[1:]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if v == ["--selftest"]:
        c = [offset(D.datetime(2008, 3, 30, 0)) == 2, offset(D.datetime(2008, 3, 30, 1)) == 3, offset(D.datetime(2008, 10, 26, 0)) == 3, offset(D.datetime(2008, 10, 26, 1)) == 2]
        days = np.array([D.date(2008, 1, 1).toordinal() + i for i in range(14)]); bits = np.zeros((14, 17280), bool); bits[:, :100] = True; bits[days % 7 == D.date(2008, 1, 7).toordinal() % 7] = False
        mon, tue = ((D.date(2013, 1, x) - D.date(1970, 1, 1)).days * 17280 for x in (7, 8)); c += [keep(np.array([mon + 5, tue + 5, tue + 200]), days, bits).tolist() == [False, True, False]]
        print("SELFTEST", "PASS" if all(c) else f"FAIL {c}"); sys.exit(not all(c))
    if len(v) != 3 or v[0] not in ("pack", "run"): sys.exit(__doc__)
    with ProcessPoolExecutor(3) as ex:
        if v[0] == "pack":
            o = {}
            for y, M in zip(YEARS, ex.map(pack_year, [os.path.join(v[1], str(y)) for y in YEARS])): q = sorted(M); o[f"d{y}"] = np.array(q); o[f"b{y}"] = np.packbits(np.array([M[a] for a in q]), axis=1)
            np.savez_compressed(v[2], **o); print({y: len(o[f"d{y}"]) for y in YEARS})
        else:
            S = np.array(list(ex.map(year, [(v[1], os.path.join(v[2], f"XAUUSD_ticks_eet_{y}.csv")) for y in range(2012, 2021)]))).sum(0)
            for y, (n, w, a, b, u, z) in zip(YEARS, S): print(f"แบบปี {y}: เหลือช่องที่มี tick {w / n:.0%} · สัญญาณปีละ {b / 9:.0f} จาก {a / 9:.0f} · ของชุดบางที่ตรงชุดเต็ม {u / max(b, 1):.0%} · ของชุดเต็มที่ยังเจอ {z / a:.0%}")
