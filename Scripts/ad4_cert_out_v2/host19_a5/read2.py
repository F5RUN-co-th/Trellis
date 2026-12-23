"""read2 — อ่าน report ครั้งที่ 2 ของ AD-4 ตามกติกาใน freeze_commit_plan §1 "การอ่าน comparators" (เขียนก่อนเห็นผล) · รันจากราก repo"""
import re, math, sys
sys.stdout.reconfigure(encoding="utf-8")
A, D = "Scripts/ad4_cert_out_v2/report_d54e50e/cert_report_v2.out", "Scripts/ad4_cert_out_v2/report2_d54e50e/cert_report_v2.out"
a, b = (open(p, encoding="utf-8").read().split("\n") for p in (A, D)); T = "\n".join(b); R = {}
c1 = [x for x in a if x.startswith("[NON-OP") and "comparator" not in x]; diff = [x for x in c1 if x not in b]
print(f"บรรทัด NON-OP ของรายงานครั้งแรก {len(c1)} · ไม่เหมือนครั้งที่ 2: {len(diff)}"); [print("   ", x[70:200]) for x in diff]
for v in ("c1full", "c1restr", "blk7"):
    fp = float(re.search(rf"\] {v}: FPR@α\* pooled\(<\)=[\d.]+% \(≤\)=([\d.]+)%", T)[1]); det = [int(x) for x in re.findall(r"≤(\d+)%", re.search(rf"\] {v}: detection 7 cells: (.*)", T)[1])]; assert len(det) == 7
    x, y = sum(d // 2 for d in det), min(range(401), key=lambda k: abs(k / 4 - fp)); R[v] = (x / 350, y / 400); print(f"{v}: พบ {x}/350 = {x/3.5:.2f}% · FPR {y}/400 = {y/4:.2f}%")
V = lambda p, n: p * (1 - p) / n; d, f = R["c1full"]
for v in ("c1restr", "blk7"):
    d2, f2 = R[v]; A1, A2 = V(d, 350) + V(d2, 350), V(f, 400) + V(f2, 400)
    print(v, " · ".join(f"{n} {x*100:+.2f} (เกณฑ์ ±{196*math.sqrt(s):.2f}) {'ต่าง' if abs(x) > 1.96*math.sqrt(s) else 'ไม่เห็นความต่าง'}" for n, x, s in (("Δอัตราพบ", d2 - d, A1), ("ΔFPR", f2 - f, A2), ("Δอัตราพบ−ΔFPR", d2 - d - f2 + f, A1 + A2))))
