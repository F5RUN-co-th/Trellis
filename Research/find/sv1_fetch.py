"""SV-1: แท่ง 1 นาทีรายวัน (bid · UTC) ของ Dukascopy → ไฟล์ดิบรายวัน
usage: python sv1_fetch.py proof <โฟลเดอร์ Scripts ที่มี de2_data.py> <dir> <XAUUSD M1 csv…> | fetch <โฟลเดอร์ Scripts> <dir> <วันแรก> <วันสุดท้าย> | prep <โฟลเดอร์ Scripts> <dir> <out.npz> <วันแรก> <วันสุดท้าย>
proof = แท่งรายวันของ XAUUSD สี่วันต้องให้เวลาและราคาเท่าไฟล์ทองเดิม · ไม่มีไฟล์ = .none · ดึงไม่สำเร็จแม้หนึ่งวัน = exit 1 และ prep ไม่ทำงาน · เจอ 429 รอตามที่ de2_data กำหนด ล้มเหลวติดกัน 5 วัน = หยุด"""
import lzma, os, sys, time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import numpy as np
sys.path.insert(0, sys.argv[2]); sys.stdout.reconfigure(encoding="utf-8")
import de2_data as D
R = np.dtype([("s", ">u4"), ("o", ">u4"), ("c", ">u4"), ("l", ">u4"), ("h", ">u4"), ("v", ">f4")]); PROOF = ("2012-03-14", "2014-07-09", "2016-10-31", "2019-12-04")


def decode(b):
    if not b: return np.empty(0, R)
    k = np.frombuffer(lzma.decompress(b), R); s = k["s"].astype(np.int64)
    if len(k) and ((np.diff(s) <= 0).any() or s[-1] >= 86400 or (s % 60).any() or (k["l"] > k["h"]).any()): raise ValueError("แท่งผิดรูปแบบ")
    return k[k["v"] > 0]          # แท่งที่ไม่มีการซื้อขายเป็นค่าเติม


def days(a, b): t, e = (datetime.strptime(x, "%Y-%m-%d") for x in (a, b)); return [t + timedelta(days=i) for i in range((e - t).days + 1) if (t + timedelta(days=i)).weekday() != 5]
def path(d, s, t): return os.path.join(d, f"{s}_{t:%Y%m%d}")


def one(d, s, t, get):
    p = path(d, s, t)
    if os.path.exists(p + ".bi5") or os.path.exists(p + ".none"): return "มีแล้ว"
    for i in range(D.TRIES):
        try: _c, b = get(f"/datafeed/{s}/{t:%Y}/{t.month - 1:02d}/{t:%d}/BID_candles_min_1.bi5"); n = len(decode(b)); break
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
            if i < D.TRIES - 1: time.sleep(max(5 * 2 ** i * (4 if isinstance(e, D.Slow) else 1), e.args[0] if isinstance(e, D.Slow) else 0))
    else: return "ล้มเหลว " + err[:100]
    open(p + (".bi5.part" if n else ".none"), "wb").write(b if n else b"")
    if n: os.replace(p + ".bi5.part", p + ".bi5")
    return "มี" if n else "ไม่มี"


def day(d, s, t):
    """(แท่งของวัน UTC ที่ตัดชั่วโมง 17:00–17:59 นิวยอร์กออก, จำนวนที่ตัด) · ชั่วโมงนั้นตลาดโลหะปิด ต้นทางมีแท่งที่น่าสงสัยในบางวัน (card SV-1 §3)"""
    k = decode(open(path(d, s, t) + ".bi5", "rb").read()); h = np.array([(t.replace(tzinfo=timezone.utc) + timedelta(hours=i)).astimezone(ZoneInfo("America/New_York")).hour for i in range(24)]); m = h[k["s"].astype(np.int64) // 3600] != 17; return k[m], int((~m).sum())


def fetch(d, T, s="XAGUSD"):
    os.makedirs(d, exist_ok=True); get = D.Site(1.); tally = {}; row = 0; t0 = time.time()
    for i, t in enumerate(T, 1):
        r = one(d, s, t, get); k = r.split()[0]; tally[k] = tally.get(k, 0) + 1; row = row + 1 if k == "ล้มเหลว" else 0
        if row: print(f"{t:%Y-%m-%d} {r}", flush=True)
        if row == 5: print("[fetch] FAIL ล้มเหลวติดกัน 5 วัน"); return 1
        if i % 200 == 0: print(f"{i}/{len(T)} · {time.time() - t0:.0f} วิ · {tally}", flush=True)
    print(f"[fetch] {len(T)} วัน · {tally} · {time.time() - t0:.0f} วิ · {'FAIL' if tally.get('ล้มเหลว') else 'PASS'}"); return 1 if tally.get("ล้มเหลว") else 0


def proof(d, files):
    T = [datetime.strptime(x, "%Y-%m-%d") for x in PROOF]
    if fetch(d, T, "XAUUSD"): return 1
    G = {tuple(r.split("\t")[:2]): r.split("\t") for f in files for r in open(f, encoding="utf-8").read().splitlines()}; bad = 0
    for t in T:
        k, cut = day(d, "XAUUSD", t); q = [G.get(tuple((t.replace(tzinfo=timezone.utc) + timedelta(seconds=int(x))).astimezone(D.EET).strftime("%Y.%m.%d %H:%M:00").split())) for x in k["s"]]; hit = sum(r is not None for r in q); same = sum(r is not None and all(abs(float(r[i]) - x[f] / 1000) < .0051 for i, f in ((2, "o"), (3, "h"), (4, "l"), (5, "c"))) for r, x in zip(q, k)); ok = len(k) > 1000 and same >= .99 * len(k); bad += not ok; print(f"{t:%Y-%m-%d}: แท่ง {len(k)} (ตัดช่วงตลาดปิด {cut}) · เวลาตรงกับไฟล์เดิม {hit} · ราคาตรงทั้งสี่ {same}{'' if ok else ' ✗'}")
    print(f"[proof] {'FAIL' if bad else 'PASS'}"); return 1 if bad else 0


def prep(d, out, T):
    miss = [t for t in T if not os.path.exists(path(d, "XAGUSD", t) + ".bi5") and not os.path.exists(path(d, "XAGUSD", t) + ".none")]
    if miss: print(f"[prep] FAIL ขาด {len(miss)} วัน เริ่ม {miss[0]:%Y-%m-%d}"); return 1
    t, p = [], []; none = []; cut = 0
    for x in T:
        f = path(d, "XAGUSD", x) + ".bi5"
        if not os.path.exists(f): none.append(f"{x:%Y-%m-%d}"); continue
        k, c = day(d, "XAGUSD", x); cut += c; u = int((x - datetime(1970, 1, 1)).total_seconds()) // 60 + k["s"].astype(np.int64) // 60; h, i = np.unique(u // 60, return_inverse=True); t.append(u + np.array([int(datetime.fromtimestamp(int(v) * 3600, timezone.utc).astimezone(D.EET).utcoffset().total_seconds()) // 60 for v in h])[i]); p.append(np.log(k["c"] / 1000.))
    t, p = np.concatenate(t), np.concatenate(p); k = np.r_[True, np.diff(t) > 0]; print(f"XAGUSD {len(t)} แท่ง · ตัดช่วงตลาดปิด {cut} · เวลาซ้ำหรือย้อน {(~k).sum()} · ผลตอบแทนนาทีเดียวใหญ่สุด {np.abs(np.diff(p))[np.diff(t) == 1].max() * 100:.2f}% · วันที่ไม่มีไฟล์ {len(none)}: {none}")
    if not k.all(): print("[prep] FAIL เวลาซ้ำหรือย้อน"); return 1
    np.savez(out, XAGUSD_t=t, XAGUSD_p=p); print("[prep] PASS"); return 0


m, a = sys.argv[1], sys.argv[3:]; sys.exit(proof(a[0], a[1:]) if m == "proof" else fetch(a[0], days(*a[1:3])) if m == "fetch" else prep(a[0], a[1], days(*a[2:4])))
