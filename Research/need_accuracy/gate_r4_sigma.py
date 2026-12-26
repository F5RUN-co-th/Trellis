"""ด่านกระดาษสายหารอบ 4: ความแกว่งช่วงถือหลังลอนดอน 16:00 และหลังเปิด 18:00 นิวยอร์ก → ต้องได้กี่ bp จึงรอด
อ่านทอง M1 ปี 2012–2020 · พิมพ์เฉพาะ rms และจำนวนวัน ไม่พิมพ์ค่าเฉลี่ยหรือทิศ
เส้นรอด (goal_system §4): g/σ ≥ 1.956·σ/100 + ต้นทุน/σ → g ≥ 0.01956·σ² + ต้นทุน (ดอลลาร์ที่ 0.01 lot = 1 ออนซ์)
เวลา server = ลอนดอน + 2 ทั้งปี → 16:00 = 18:00 · 18:00 นิวยอร์ก = 01:00 (ช่วงปรับเวลาไม่พร้อมกันเลื่อนหนึ่งชั่วโมง)
usage: python gate_r4_sigma.py <โฟลเดอร์ที่มี XAUUSD_M1_<ปี>.csv>"""
import csv, os, sys
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
COST = .25; P = {}
for y in range(2012, 2021):
    n = 0
    with open(os.path.join(sys.argv[1], f"XAUUSD_M1_{y}.csv"), newline="") as h:
        for r in csv.reader(h, delimiter="\t"):
            if not r or not r[0][:4].isdigit(): continue
            assert r[0][:4] == str(y) and r[1][2] == ":" and 900 < float(r[2]) < 2200, r
            P[r[0], int(r[1][:2]) * 60 + int(r[1][3:5])] = float(r[2]); n += 1
    assert n > 200000, (y, n)
days = sorted({d for d, _ in P})

def at(d, m):
    return next((P[d, k] for k in range(m, m + 5) if (d, k) in P), None)

for name, a, ends in (("ลอนดอน 16:00 (server 18:00)", 1080, (1110, 1140, 1200, 1260, 1380)), ("หลังเปิด 18:00 นิวยอร์ก (server 01:05)", 65, (90, 120, 180, 300))):
    print(name)
    for b in ends:
        r = np.array([at(d, b) / at(d, a) - 1 for d in days if at(d, a) and at(d, b)])
        s, q = np.sqrt((r ** 2).mean()), np.sqrt((np.clip(r, *np.quantile(r, (.01, .99))) ** 2).mean())
        need = " · ".join(f"${p}: σ ${s * p:.1f} ต้อง {(.01956 * (s * p) ** 2 + COST) / p * 1e4:.1f} bp (ตัดหาง 1% {(.01956 * (q * p) ** 2 + COST) / p * 1e4:.1f})" for p in (1400, 2000, 3500, 5000))
        print(f"  ถือ {b - a:3d} นาที · {len(r)} วัน · rms {s * 1e4:.1f} bp · {need}")
