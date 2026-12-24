"""openrows — พิมพ์แถว CURRENT FRONTIER ที่ open, not-yet-supported ของ CLAIM-0036 ขึ้นไป และแถว "เปิด" ใน tracker · รันก่อนบอกว่าไม่มีงานเดินต่อได้ แล้วแนบผล"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8")
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Plan", "")
t = open(R + "TRELLIS-010_LEDGER.md", encoding="utf-8").read().split("\n")
print("== FRONTIER open")
for i, l in enumerate(t, 1):
    if l.startswith("|") and "open" in l and i < 60: print(i, l[:150], "...", l[l.find("open"):][:330])
print("== not-yet-supported 0036+")
n = ""
for l in t:
    if l.startswith("### CLAIM-"): n = l[4:14]
    if "not-yet-supported:" in l and n >= "CLAIM-0036": print(n, l[24:1100])
print("== tracker open")
for i, l in enumerate(open(R + "TRELLIS-010_continuous_tracker.md", encoding="utf-8").read().split("\n")[:300], 1):
    if l.startswith("|") and "เปิด ·" in l: print(i, l[:480])
