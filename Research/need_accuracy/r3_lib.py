# อ่านเลขที่บันทึกแล้วเท่านั้น ไม่อ่านราคา · สูตรเส้น/ตัวคูณ = Research/need_accuracy/paper_bcp.py (ไม่แก้)
import os, sys, io, re, math, contextlib, functools
import numpy as np
sys.stdout.reconfigure(encoding="utf-8"); sys.dont_write_bytecode = True
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/"); F = REPO + "/Research/find/"
sys.path.insert(0, REPO + "/Research/need_accuracy")
with contextlib.redirect_stdout(io.StringIO()): import paper_bcp as b
PROVE = b.q(.95) + b.q(.8); PICK = {f: b.pick(f) for f in (1, .1, .05, .01)}
def lines(p): return open(p, encoding="utf-8").read().split("\n")
# ช่วงเข้า: R เป็นดอลลาร์, ต้นทุนที่วัดได้, sd, จำนวนเหตุการณ์ จาก de1_step0_e6af5d1.out:11-15
W = {}
for i, l in enumerate(lines(F + "de1_step0_e6af5d1.out"), 1):
    m = re.match(r"(\S+) n=(\d+) โยนเหรียญ -([\d.]+) R .*?\(-([\d.]+) \$\) sd ([\d.]+)", l)
    if m: W[m[1].replace("ทั้งวัน", "06–21")] = dict(n=int(m[2]), cost=float(m[4]), s=float(m[4]) / float(m[3]) * float(m[5]) / 2, src=f"de1_step0_e6af5d1.out:{i}")
assert len(W) == 5
def read(fn, fam):                                                     # ทุกช่องที่มี corr และ t
    out = []
    for i, l in enumerate(lines(F + fn), 1):
        m = re.match(r"(?:\[\S+\] )?(ทั้งวัน|\d\d–\d\d)\s+(.+?):?\s+corr ([+-][\d.]+).*? t ([+-][\d.]+)", l)
        if m: out.append(dict(fam=fam, w=m[1].replace("ทั้งวัน", "06–21"), v=m[2].strip(), c=abs(float(m[3])), sg=float(m[3]), t=abs(float(m[4])), src=f"{fn}:{i}"))
        m = re.match(r"\[\S+\] (\S+): t ([+-][\d.]+) · corr ([+-][\d.]+) \(se ([\d.]+)\)", l)
        if m: out.append(dict(fam=fam, w="06–21", v=m[1], c=abs(float(m[3])), sg=float(m[3]), t=abs(float(m[2])), src=f"{fn}:{i}"))
    for r in out: r["se"] = r["c"] / r["t"] if r["t"] >= .3 and r["c"] >= .002 else None
    for r in out:                                                      # corr/t ปัดเลขจนหาร se ไม่ได้: ใช้ค่ากลางของช่วงเดียวกันในใบเดียวกัน
        r["est"] = r["se"] is None
    for r in out:
        if r["est"]: r["se"] = float(np.median([q["se"] for q in out if not q["est"] and q["w"] == r["w"]]))
    return out
FAM = {"0024": "de1_test_result_2b6667c.txt", "0025": "nl1_test_result_5e044d2.txt", "0029": "nl2_test_result_712da0e.txt", "0033": "xa1_test_result_7116893.txt", "0036": "ms1_test_result_f93df17.txt", "0038": "gt1_test_result_95fd85c.txt", "0039": "sv1_test_result_70c7fcb.txt"}
CELLS = {k: read(v, k) for k, v in FAM.items()}
assert {k: len(v) for k, v in CELLS.items()} == {"0024": 79, "0025": 219, "0029": 459, "0033": 12, "0036": 204, "0038": 10, "0039": 6}, {k: len(v) for k, v in CELLS.items()}
@functools.lru_cache(None)
def line(s, n5, cost): return b.need_n(s, n5, cost)                    # เส้นรอด 5 ปี
def survive(w, f, px=1, cost=None): q = W[w]; return line(q["s"] * px, q["n"] * f * 5 / 9, .25 if cost is None else cost)
def prove(w, f, px=1, cost=.25, n=None): q = W[w]; return PROVE / math.sqrt(n or q["n"] * f) + cost / (q["s"] * px)
