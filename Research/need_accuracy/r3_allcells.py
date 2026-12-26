# ก2 ทุกช่องผลเดิมที่ถือ 5–240 นาทีหรือถึงสิ้นวัน เทียบเส้น
from r3_lib import *
SEEN = {("0024", "12–16", "posrange"), ("0024", "02–05", "open_ret"), ("0024", "06–11", "ret240"), ("0024", "06–21", "ret240"), ("0033", "06–11", "USDJPY ตั้งแต่ 01:00"), ("0033", "12–16", "USDJPY ตั้งแต่ 01:00"), ("0033", "06–11", "EURUSD ตั้งแต่ 01:00"), ("0033", "12–16", "EURUSD ตั้งแต่ 01:00"), ("0039", "06–11", "เงินตั้งแต่ 01:00"), ("0039", "12–16", "เงินตั้งแต่ 01:00"), ("0025", "02–05", "ret5d×open_ret"), ("0029", "12–16", "ret60×vol30"), ("0036", "17–21", "แรงแนวโน้ม20×body"), ("0036", "12–16", "แรงแนวโน้ม20×dist_pdh"), ("0038", "06–21", "|pos_x_slope|×ret60")}
ALL = [r for c in CELLS.values() for r in c]
print(f"## 1 ช่องถือถึงสิ้นวันที่มี corr และ t: {len(ALL)} (เคยเทียบแล้ว {sum((r['fam'], r['w'], r['v']) in SEEN for r in ALL)}) · se ประมาณเพราะเลขปัด {sum(r['est'] for r in ALL)}")
def tail(z): return 2 * (1 - b.N.cdf(z))
def table(cells, tag):
    for px in (1, 2.5):
        for costn in ("$0.25", "ที่วัดได้"):
            for f in (.1, .05, .01):
                k = [0] * 5; hit = []
                for r in cells:
                    c = W[r["w"]]["cost"] if costn != "$0.25" else .25; L = survive(r["w"], f, px, c); P = prove(r["w"], f, px, c); g = r["c"] * PICK[f]; u = (r["c"] + 1.96 * r["se"]) * PICK[f]; m = max(L, P)
                    k[0] += g >= L; k[1] += tail(L / PICK[f] / r["se"]); k[2] += g >= m; k[3] += tail(m / PICK[f] / r["se"]); k[4] += u >= L
                    if g >= L: hit.append((g / m, f"{r['fam']} {r['w']} {r['v']} {g:.3f} รอด {L:.3f} คุ้มทุน {c/(W[r['w']]['s']*px):.3f} พิสูจน์ {P:.3f} [{r['src']}]"))
                print(f"{tag} ราคา x{px} ต้นทุน {costn} {f:.0%} แรงสุด: กลางถึงเส้นรอด {k[0]} (บังเอิญคาด {k[1]:.2f}) · ถึงทั้งรอดและพิสูจน์ {k[2]} (บังเอิญคาด {k[3]:.2f}) · ขอบบน 95% ถึงเส้นรอด {k[4]} จาก {len(cells)}")
                for _, h in sorted(hit, reverse=True)[:12]: print("     ", h)
table(ALL, "ถือถึงสิ้นวัน")
print("\nขอบบนถึงเส้นรอด ที่ 10% แรงสุด ราคาเดิม $0.25 (รายชื่อ):")
for r in sorted(ALL, key=lambda r: -(r["c"] + 1.96 * r["se"]) / (survive(r["w"], .1) / PICK[.1])):
    u = (r["c"] + 1.96 * r["se"]) * PICK[.1]; L = survive(r["w"], .1)
    if u >= L: print(f"   {r['fam']} {r['w']} {r['v']}: กลาง {r['c']*PICK[.1]:.3f} ขอบบน {u:.3f} ต้อง {L:.3f} t {r['t']:.2f} [{r['src']}]" + (" (เคยเทียบ)" if (r['fam'], r['w'], r['v']) in SEEN else ""))
print("\nช่อง 0038 ที่ไม่พิมพ์รายช่อง 958 จาก 968: ตัด corr 0.05 ออกที่ 95% รายช่องได้ 15+269+679 = 963 [gt1_test_result_95fd85c.txt:14]")
for f in (.1, .05, .01): print(f"   ที่ corr 0.05 {f:.0%}: {.05*PICK[f]:.3f} · รอดต้อง {survive('06–21', f):.3f}")
print("\n## 2 ช่องถือสั้น (corr ขอบบนรายช่องในไฟล์) · ความแกว่ง $2.3×√(นาที/60) ช่วง 02–05 และ x1.5 (hold_lines.py:2,8) เลือกค่าที่เส้นต่ำที่สุด")
S = []
for fn, fam in (("fl1_test_result_8ff6353.txt", "0041"), ("lg1_test_result_3744abe.txt", "0040"), ("tk1_test_result_6498f67.txt", "0042")):
    for i, l in enumerate(lines(F + fn), 1):
        m = re.match(r"(\S+ \d+ น\.) → ทอง (\d+) น\.(?: · (\S+))?: corr ([+-][\d.]+) · t ([+-][\d.]+).*?ขอบบน 95% รายช่อง ([\d.]+).*?10% แรงสุด (\d+): ([+-][\d.]+) ± ([\d.]+) R ต้นทุน ([\d.]+)", l)
        if m: S.append(dict(fam=fam, v=m[1], h=int(m[2]), w=m[3] or "02–05", c=abs(float(m[4])), t=float(m[5]), u=float(m[6]), n=int(m[7]), g=abs(float(m[8])), hw=float(m[9]), k=float(m[10]), src=f"{fn}:{i}"))
assert len(S) == 66, len(S)
for px in (1, 2.5):
    for cost in (.25, .39):
        for f in (.1, .05, .01):
            a = d = 0; e = 0; best = (-9, "")
            for r in S:
                n9 = r["n"] * 10 * f; L = min(line(2.3 * math.sqrt(r["h"] / 60) * k * px, n9 * 5 / 9, cost) for k in (1, 1.5)); g, u = r["c"] * PICK[f], r["u"] * PICK[f]; a += g >= L; d += u >= L; e += tail(L / PICK[f] / ((r["u"] - r["c"]) / 1.96)); best = max(best, (u / L, f"{r['fam']} {r['v']}→{r['h']} {r['w']} กลาง {g:.3f} ขอบบน {u:.3f} ต้อง {L:.3f} [{r['src']}]"))
            print(f"ถือสั้น ราคา x{px} ต้นทุน ${cost} {f:.0%}: กลางถึง {a} (บังเอิญคาด {e:.3f}) · ขอบบนถึง {d} จาก 66 · ใกล้สุด {best[1]}")
x = [(r["g"] + r["hw"], r["k"], r) for r in S]; print(f"วัดกลุ่ม 10% จริง (R ต่อไม้ก่อนต้นทุน): ค่ากลางเกินต้นทุน {sum(r['g'] >= r['k'] for r in S)} · ขอบบนพร้อมกันเกินต้นทุน {sum(a >= k for a, k, _ in x)} จาก 66: " + " · ".join(f"{r['fam']} {r['v']}→{r['h']} [{r['src']}]" for a, k, r in x if a >= k))
print("\n## 3 เหตุการณ์ (เปิดทุกครั้ง · g = |t|/√n · ขอบบน (|t|+1.96)/√n · เส้นต่ำสุดที่ใช้ตัดทิ้งได้ 0.131 goal_system.md:72)")
N = {}
for i, l in enumerate(lines(F + "ev1_power_a92a5ef.out"), 1):
    m = re.match(r"(\w+)/(\S+): n (\d+)", l)
    if m: N[m[1], m[2]] = (int(m[3]), i)
    m = re.match(r"F: วัน (\d+)", l)
    if m: N["F", "ราคา"] = (int(m[1]), i)
E = []
for i, l in enumerate(lines(F + "ev1_test_result.txt"), 1):
    m = re.match(r"(\w+)\s+(2ชม|วัน|ราคา)\s+เฉลี่ย ([+-][\d.]+) R ก่อนต้นทุน t ([+-][\d.]+)", l)
    if m: E.append((f"0026 {m[1]}/{m[2]}", abs(float(m[4])), *N[m[1], m[2]], f"ev1_test_result.txt:{i}"))
E += [("0027 2ชม", 2.25, 2528, 0, "ev2_test_result_abb2b47.txt:2"), ("0027 วัน", 1.44, 2528, 0, "ev2_test_result_abb2b47.txt:3")]; assert len(E) == 16
for a, t, n, i, s in sorted(E, key=lambda e: -(e[1] + 1.96) / math.sqrt(e[2])): print(f"   {a}: n {n} t {t} · กลาง {t/math.sqrt(n):.3f} ขอบบน {(t+1.96)/math.sqrt(n):.3f} [{s}" + (f" · n ev1_power_a92a5ef.out:{i}]" if i else " · n LEDGER:551]"))
print(f"   ขอบบนถึง 0.131: {sum((t+1.96)/math.sqrt(n) >= .131 for _, t, n, _, _ in E)} จาก 16")
print("\n## 4 ทะลุกรอบบนวันที่ v4 ไม่เทรด (0004 · 7 แบบ · กำไรสุทธิเป็นดอลลาร์) ทั้งตามและสวน · 'วันที่ v4 ไม่เทรด' รู้ตอนจบวัน (opportunity_validation.py:118) จึงเทรดจริงไม่ได้")
T = lines(F + "audit3_raw/ask/0004a_new.out"); nm = ""
for i, l in enumerate(T, 1):
    m = re.search(r"── (\S+) ──", l); nm = m[1] if m else nm; m = re.search(r"\(a\) anchor.*n=(\d+) .*mean=([+-][\d.]+)", l)
    if m:
        n, mu = int(m[1]), float(m[2]); lo, hi = map(float, re.search(r"CI95=\[([+-][\d.]+),([+-][\d.]+)\]", T[i]).groups()); se = (hi - lo) / 3.92; sd = se * math.sqrt(n); L = line(sd, n * 5 / 9, .25)
        print(f"   {nm}: n {n} แกว่ง ${sd:.1f} · ตาม กลาง {(mu+.25)/sd:+.3f} ขอบบน {(hi+.25)/sd:+.3f} · สวน (สมมติกลับข้างพอดี) กลาง {-(mu+.25)/sd:+.3f} ขอบบน {-(lo+.25)/sd:+.3f} · รอดต้อง {L:.3f} [0004a_new.out:{i}]")
print(f"   ทุกวันที่มีสัญญาณ (ไม่ใช้อนาคต): เฉลี่ยสุทธิ -0.599 n 1738 [0004b_new.out:4] → สวน ก่อนต้นทุน {.599-.25:.3f} ดอลลาร์ ÷ แกว่งราว $11 = {(.599-.25)/11:.3f}")
print("\n## 5 จำนวน"); short = 66; ev = 16; eod = len(ALL)
no = {"0038 ไม่พิมพ์รายช่อง (มีขอบ 0.05 ให้ 963 จาก 968)": 958, "0028 ให้ t ของความคงอยู่ ไม่มี corr หรือกำไร (25+395)": 420, "0037 สถิติรวม มีเฉพาะขอบ": 2}
print(f"มีเลขให้คิด {eod}+{short}+{ev}+7 = {eod+short+ev+7} · ไม่มีเลขรายช่อง {sum(no.values())} {no} · รวม {eod+short+ev+7+sum(no.values())}")
print("\n## 6 ช่องถือสั้น วัดกลุ่ม 10% แรงสุดจริง: (|ผล| + ครึ่งช่วง 95% พร้อมกัน) ÷ sd ตามระยะถือของช่วง 02–05 (tk1_probe.out:8-10,12 · ช่วงอื่นแกว่งกว่า จึงเข้าข้างแนวทาง)")
SD = {int(m[1]): float(m[2]) for l in lines(F + "tk1_probe.out")[7:12] for m in [re.match(r"ถือ (\d+) น\.: sd ([\d.]+)", l)] if m}
for px in (1, 2.5):
    for cost in (.25, .39):
        q = []
        for r in S: L = min(line(2.3 * math.sqrt(r["h"] / 60) * k * px, r["n"] * 5 / 9, cost) for k in (1, 1.5)); q.append((r["g"] / SD[r["h"]], (r["g"] + r["hw"]) / SD[r["h"]], L, r))
        up = [x for x in q if x[1] >= x[2]]; print(f"ราคา x{px} ต้นทุน ${cost}: กลางถึง {sum(x[0] >= x[2] for x in q)} · ขอบบนถึง {len(up)} จาก 66" + "".join(f"\n     {r['fam']} {r['v']}→{r['h']} {r['w']} กลาง {g:.3f} ขอบบน {u:.3f} ต้อง {L:.3f} [{r['src']}]" for g, u, L, r in sorted(up, key=lambda x: -x[1] / x[2])[:12]))
