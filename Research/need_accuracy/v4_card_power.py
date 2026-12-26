# ความไวของการแบ่งไม้ v4 เป็นสองกลุ่ม · อ่านไฟล์ผล Research/h0/h0_day_facts_2012_2020.csv ไม่เปิดราคา · python -X utf8 Research/need_accuracy/v4_card_power.py
# หางเดียว 5% · โอกาสจับ 80% · ไม้ไม่ขึ้นต่อกัน = ค่าดีสุด ของจริงไวน้อยกว่านี้
import csv, math, statistics as st
rows = [x for x in csv.DictReader(l for l in open("Research/h0/h0_day_facts_2012_2020.csv", encoding="utf-8-sig") if l[0] != "#") if x["traded"] == "1" and x["pnl"]]
p = [float(x["pnl"]) for x in rows]; s, n, m = st.pstdev(p), len(p), st.mean(p); N = st.NormalDist()
print(f"v4 {n} ไม้ · เฉลี่ย ${m:.3f} · แกว่ง ${s:.2f} ต่อไม้")
for name, a, b in (("แบ่งครึ่ง (ดีสุด)", n // 2, n - n // 2), ("C1 530/388", 530, 388), ("C2 916/434", 916, 434)):
    se = s * math.sqrt(1 / a + 1 / b); print(f"{name}: ผลต่างเล็กสุดที่จับได้ 80% ${(N.inv_cdf(.95) + N.inv_cdf(.8)) * se:.2f} · โอกาสจับผลต่างเท่ากำไรเฉลี่ยของ v4 {1 - N.cdf(N.inv_cdf(.95) - m / se):.0%}")
