#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""อ่านผล new ของเจ็ดใบเป็นตารางเดียว ตามกติกาที่ตรึงใน tracker ฑ6.31 · ไม่ใช่คำตัดสินใหม่
usage: read7.py <0015> <0016> <0017> <0018> <0019> <0020> <0034> (ไฟล์ผล new เรียงตามนี้ · ใบที่ไม่มีผล = -)
ค่าที่หาไม่พบหรือพบเกินหนึ่ง = หยุดด้วย exit 1 ไม่ข้ามเงียบ"""
import re, sys

N = r"([-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?)"
# ใบ: (alpha, [(ชื่อ, ค่าเดิมจาก CLAIM (observed, p, null เฉลี่ย / p95), รูปแบบ observed, รูปแบบ p + null)])
R = {
 "0015": (.05, [("สลับ linear", ("-0.2352", "0.8052", "-0.1172 / +0.0761"), rf"observed agg = {N}", rf"perm-p \(one-sided ≥obs\) = {N} · null mean {N} p95 {N}")]),
 "0016": (.05 / 3, [("S1", ("+0.1215", "0.3976", "+0.0929 / ไม่มี"), rf"S1 GBM-median9 = {N}", rf"p\(S1 · C-a\) = {N} · null mean {N} · B=\d+()"), ("S2", ("-0.0742", "0.0629", "-0.2758 / ไม่มี"), rf"S2 forced-median9 = {N}", rf"p\(S2\) = {N} · null mean {N} · B=\d+()")]),
 "0017": (.025, [("S1", ("-0.1427", "0.4446", "-0.1603 / +0.0665"), rf"S1 linear-forced-median9 = {N}", rf"p\(S1\) = {N} · null mean {N} · null-p95 {N}"), ("S2", ("-0.1269", "0.4635", "-0.1362 / +0.0822"), rf"S2 GBM-nested-median9 = {N}", rf"p\(S2\) = {N} · null mean {N} · null-p95 {N}")]),
 "0018": (.025, [("S1", ("-0.3888", "0.8571", "-0.2315 / -0.0067"), rf"S1 linear-forced-median9 = {N}", rf"p\(S1\) = {N} · null mean {N} · null-p95 {N}"), ("S2", ("+0.0002", "0.1289", "-0.1493 / +0.0726"), rf"S2 GBM-nested-median9 = {N}", rf"p\(S2\) = {N} · null mean {N} · null-p95 {N}")]),
 "0020": (.05, [("S1", ("-0.6395", "0.9650", "-0.1559 / +0.2560"), rf"\[obs\] S1\([^)]*\) = {N}", rf"null-mean \(H0 center\) = {N}[\s\S]*?null-q95 {N}[\s\S]*?\[S1 inference[^\]]*\] p = {N}")]),
 "0034": (.05, [("S1", ("+0.0137", "0.4226", "-0.0067 / +0.2105"), rf"rows 610 own S1 {N}", rf"null >= S1: \d+ of 1000 p {N} null mean {N} null q95 {N}")])}


def one(card, t, pat):
    m = re.findall(pat, t)
    if len(m) != 1: raise SystemExit(f"FAIL {card}: พบ {len(m)} ที่ ต้อง 1: {pat[:60]}")
    return m[0]


def rule(p, a):                                                                     # p ที่อ่านปัดสี่ตำแหน่ง · ที่ 1,000 และ 5,000 รอบ p จริงไม่เท่าเส้นพอดี ค่าที่ปัดแล้วเท่าเส้นจึงมาจากค่าที่ต่ำกว่าเส้น = ใช้ <=
    if p <= a / 2: return "ต่ำกว่า α/2: รัน old ครบ แล้วรายงานวินว่าคำตัดสินเดิมขึ้นกับ stop · ไม่ประกาศว่าพบ edge"
    if p <= 2 * a: return "ใกล้เส้น ชี้ขาดไม่ได้จาก ask ประมาณ" + (" · รัน old ครบด้วย" if p <= a else "")
    return "คำตัดสินเดิมไม่เปลี่ยนใต้ stop ที่ประมาณ"


def main(a):
    if len(a) != 7: raise SystemExit(__doc__)
    print("| ใบ | สถิติ | ค่าเดิม → ใหม่ | p เดิม → ใหม่ | α | null เฉลี่ย / p95 เดิม → ใหม่ | อ่านตามกติกา |\n|---|---|---|---|---|---|---|"); extra = []
    for card, f in zip(("0015", "0016", "0017", "0018", "0019", "0020", "0034"), a):
        if f == "-": print(f"| {card} | | ไม่มีผล (ข้ามหรือรันไม่จบ) | | | | |"); continue
        t = open(f, encoding="utf-8").read()
        if re.search(r"\bnan\b(?!-dropped)|Traceback", t): raise SystemExit(f"FAIL {card}: มี nan หรือ Traceback")
        if card != "0034" and "[askstop_old] ค่าประมาณ · v4 เดิม +532.8 ใหม่ +477.5" not in t: raise SystemExit(f"FAIL {card}: ไม่ใช่ผลใต้ stop ใหม่")
        if card == "0034" and "[askstop_old] 0034 new:" not in t: raise SystemExit("FAIL 0034: ไม่ใช่ผลใต้ stop ใหม่")
        if card == "0019":
            c, s, o = one(card, t, rf"\[STAGE-1\] c̄={N} slope\(lag1-5\)={N} → OUTCOME = (\S+)"); q = one(card, t, rf"real-perm q97\.5\(c̄\) = {N}")
            print(f"| 0019 | c̄ / slope | +0.0717 / +0.0416 → {c} / {s} | ไม่มี p | | q97.5 0.1874 → {q} | {'NO-DETECT คงเดิม = จบ' if o == 'NO-DETECT' else o + ' = รายงานวิน ไม่รันขั้นที่ 2'} |"); continue
        al, L = R[card]
        for name, old, po, pp in L:
            v, x = one(card, t, po), one(card, t, pp); mu, q, p = x if card == "0020" else (x[1], x[2], x[0])
            print(f"| {card} | {name} | {old[0]} → {float(v):+.4f} | {old[1]} → {float(p):.4f} | {al:.4g} | {old[2]} → {float(mu):+.4f} / {f'{float(q):+.4f}' if q else 'ไม่พิมพ์'} | {rule(float(p), al)} |")
        if card == "0015":
            word = one(card, t, r"\[VERDICT · pipeline-owned\] (.+)")
            extra.append(f"- 0015 คำที่เครื่องมือพิมพ์: เดิม INCONCLUSIVE (gate-limited) → {word} · ไม่ใช่คำตัดสินใหม่")
            for k, old in (("LINEAR GATED", "0/9"), ("LINEAR FORCED-IN", "1/9"), ("GBM nested · confirmatory", "0/9")):
                n = int(one(card, t, rf"\[{re.escape(k)}\].*seeds CI-lower>0 = (\d)/9")); extra.append(f"- 0015 {k}: seed ที่ขอบล่าง > 0 = {old} → {n}/9" + (" = รายงานวิน" if n and "FORCED" not in k else "") + " · จำนวน seed ไม่เปลี่ยนสถานะของ CLAIM")
    print("\n" + "\n".join(extra + ["- วัดหลังเห็นผลเดิม ไม่คิดงบ ไม่ใช่คำตัดสินใหม่ · เจ็ดใบใช้ไม้ชุดเดียวกัน ไม่นับเป็นหลักฐานอิสระ · ขา SHORT สมมติของไม้ LONG ยังไม่ได้วัดกับ ask จริง"])); return 0


if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); sys.exit(main(sys.argv[1:]))
