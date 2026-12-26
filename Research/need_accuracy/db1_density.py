"""db1_density.py — tick ถี่พอสำหรับช่อง 5 วินาทีไหม: จำนวนช่องที่มี tick ใหม่ต่อชั่วโมง (เต็ม = 720) · อ่านเฉพาะเวลา ไม่อ่านราคา ไม่มีทิศ
usage: db1_density.py raw <โฟลเดอร์ bi5 ของต้นทาง: ปี/MMDD_HH.bi5 เวลา UTC> | csv <โฟลเดอร์ XAUUSD_ticks_eet_<ปี>.csv> | --selftest"""
import lzma, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
REC = np.dtype([("ms", ">u4"), ("rest", "V16")])          # 20 ไบต์ต่อ tick: เวลาในชั่วโมง (ms) + ราคาและปริมาณ ซึ่งไม่ถูกอ่าน

def slots(raw):
    if len(raw) % 20: raise SystemExit("STOP ไฟล์ไม่ครบ tick")
    t = np.frombuffer(raw, REC)["ms"].astype(np.int64)
    if len(t) and (t.max() >= 3_600_000 or (np.diff(t) < 0).any()): raise SystemExit("STOP เวลาเสีย")
    return len(np.unique(t // 5000))

def raw_year(d):
    out = []
    for f in sorted(os.listdir(d)):
        if not f.endswith(".bi5"): continue
        b = open(os.path.join(d, f), "rb").read()
        if b: out.append((int(f[5:7]), slots(lzma.decompress(b))))
    return os.path.basename(d), out

def csv_year(p):
    import pandas as pd
    K = np.unique(np.concatenate([np.unique(c.iloc[:, 0].to_numpy() // 5000) for c in pd.read_csv(p, sep="\t", header=None, usecols=[0], dtype=np.int64, chunksize=8_000_000)]))
    h, n = np.unique(K // 720, return_counts=True); return os.path.basename(p)[17:21], [(int(a % 24), int(b)) for a, b in zip(h, n)]

def show(R, day):
    for y, o in sorted(R):
        a = np.array([n for h, n in o if n]); b = np.array([n for h, n in o if n and h in day])
        if len(b): print(f"{y}: ชั่วโมงที่มี tick {len(a)} · ช่องที่มี tick ต่อชั่วโมง ทั้งวันกลาง {np.median(a):.0f} ({np.median(a) / 7.2:.0f}%) · กลางวันยุโรป–สหรัฐ 10% ล่าง {np.quantile(b, .1):.0f} กลาง {np.median(b):.0f} ({np.median(b) / 7.2:.0f}%)")

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); v = sys.argv[1:]
    if v == ["--selftest"]:
        r = np.zeros(4, REC); r["ms"] = [0, 4999, 5000, 3_599_999]; good = slots(r.tobytes()) == 3; r["ms"][3] = 1
        try: slots(r.tobytes()); bad = False
        except SystemExit: bad = True
        print("SELFTEST", "PASS" if good and bad else "FAIL"); sys.exit(not (good and bad))
    if len(v) != 2 or v[0] not in ("raw", "csv"): sys.exit(__doc__)
    if v[0] == "raw": J, f, day = [os.path.join(v[1], str(y)) for y in range(2003, 2011)], raw_year, range(7, 21)
    else: J, f, day = [os.path.join(v[1], f"XAUUSD_ticks_eet_{y}.csv") for y in range(2012, 2021)], csv_year, range(9, 23)
    with ProcessPoolExecutor(3) as ex: show(list(ex.map(f, J)), day)
