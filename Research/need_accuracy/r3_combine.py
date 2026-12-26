# ก1 รวมหลายเหตุเป็นการตัดสินใจเดียว ช่วงเข้าเดียวกัน ถือถึงสิ้นวันเหมือนกัน
from r3_lib import *
def get(k, w, v): r = [x for x in CELLS[k] if x["w"] == w and x["v"] == v]; assert len(r) == 1, (k, w, v); return r[0]
print("## 0 ช่วงเข้า"); [print(f"{k}: n {q['n']} · แกว่งต่อไม้ ${q['s']:.2f} · ต้นทุนที่วัดได้ ${q['cost']} [{q['src']}]") for k, q in W.items()]
print("\n## 1 ตัวคูณหักเพราะเลือกช่องเด่น (empirical Bayes: t จริง ~ N(0,V) + เสียง N(0,1) · B = 1 − 1/เฉลี่ย t² ของทุกช่องในใบ ไม่ต่ำกว่า 0)")
B = {}
for k, c in CELLS.items():
    if k == "0038": continue
    x = [r for r in c if not (k == "0024" and r["w"] == "06–21")]; m2 = np.mean([r["t"] ** 2 for r in x]); B[k] = max(0, 1 - 1 / m2)
    tau2 = max(0, np.mean([r["c"] ** 2 - r["se"] ** 2 for r in x])); [r.update(Bc=tau2 / (tau2 + r["se"] ** 2)) for r in c]
    print(f"{k} [{FAM[k]}] ช่อง {len(x)} · เฉลี่ย t² {m2:.3f} · B {B[k]:.3f} · แบบหน่วย corr: ขนาดจริงโดยทั่วไป {math.sqrt(tau2):.4f}")
B["0038"] = B["0025"]                                                   # 0038 พิมพ์เฉพาะ 10 อันดับแรก จึงคำนวณ B เองไม่ได้ ใช้ของ 0025 (คู่ ช่วงเดียวกัน)
for r in CELLS["0038"]: r["Bc"] = 0
TYPE = {"ราคาเดี่ยว": ("0024", lambda v: True), "คู่ราคา": (None, lambda v: True), "สภาพตลาด×ราคา": ("0036", lambda v: True), "USDJPY": ("0033", lambda v: v.startswith("USDJPY")), "EURUSD": ("0033", lambda v: v.startswith("EURUSD")), "เงิน": ("0039", lambda v: True)}
def pool(w, ty): k, f = TYPE[ty]; k = k or ("0029" if w in ("06–11", "12–16", "17–21") else "0025"); return [r for r in CELLS[k] if r["w"] == w and f(r["v"])]
A = {"06–11": [("0024", "ret240"), ("0033", "USDJPY ตั้งแต่ 01:00"), ("0033", "EURUSD ตั้งแต่ 01:00"), ("0039", "เงินตั้งแต่ 01:00")],
     "12–16": [("0024", "posrange"), ("0036", "แรงแนวโน้ม20×dist_pdh"), ("0033", "USDJPY ตั้งแต่ 01:00"), ("0033", "EURUSD ตั้งแต่ 01:00"), ("0039", "เงินตั้งแต่ 01:00"), ("0029", "ret60×vol30")],
     "02–05": [("0024", "open_ret"), ("0025", "ret5d×open_ret")]}
def omega(R, rho):
    n = len(R); O = np.full((n, n), rho if rho != "โครงสร้าง" else .4); np.fill_diagonal(O, 1)
    if rho == "โครงสร้าง":                                               # คะแนนของใบ 0025/0029/0033/0036/0039 หักตัวแปรราคาเดี่ยวออกแล้ว จึงราว 0 กับราคาเดี่ยวโดยวิธีสร้าง
        for i, r in enumerate(R):
            if r["fam"] == "0024": O[i, :] = O[:, i] = 0; O[i, i] = 1
    return O
def comb(R, bb, O, sd):                                                 # น้ำหนักดีที่สุดที่ไม่ติดลบ · คืน corr รวม และ se ของ corr รวม
    b0 = np.array(bb, float); se = np.array(sd); keep = b0 > 0
    if not keep.any(): b1 = np.array([r["c"] for r in R]); keep = b1 > 0; w = np.zeros(len(R)); w[keep] = b1[keep]
    else:
        while True:
            w = np.zeros(len(R)); ix = np.where(keep)[0]; w[ix] = np.linalg.solve(O[np.ix_(ix, ix)], b0[ix])
            if (w[ix] >= -1e-12).all(): break
            keep[ix[np.argmin(w[ix])]] = False
    z = math.sqrt(w @ O @ w); return w @ b0 / z, math.sqrt(w @ (O * np.outer(se, se)) @ w) / z
def show(name, w, R):
    print(f"\n### {name} · {w}"); [print(f"  {r['fam']} {r['v']}: corr {r['sg']:+.4f} t {r['t']:.2f} se {r['se']:.4f} · หักแล้ว {r['c']*B[r['fam']]:.4f} (แบบหน่วย corr {r['c']*r['Bc']:.4f}) [{r['src']}]") for r in R]
    for rho in (0, .2, .4, "โครงสร้าง"):
        O = omega(R, rho); se = [r["se"] for r in R]
        cs = {"วัดได้": comb(R, [r["c"] for r in R], O, se), "หักแล้ว": comb(R, [r["c"] * B[r["fam"]] for r in R], O, se), "หักแบบหน่วย corr": comb(R, [r["c"] * r["Bc"] for r in R], O, se)}
        for lab, (c, s) in cs.items():
            u = c + 1.96 * s; out = []
            for f in (.1, .05, .01):
                g, gu = c * PICK[f], u * PICK[f]; L = [survive(w, f), survive(w, f, 1, W[w]["cost"]), survive(w, f, 2.5), survive(w, f, 2.5, W[w]["cost"])]; P = [prove(w, f), prove(w, f, 2.5)]
                mk = lambda x: "".join("Y" if x >= l else "-" for l in L); bo = lambda x: "Y" if x >= max(L[1], prove(w, f, 1, W[w]["cost"])) else "-"
                out.append(f"{f:.0%}: {g:.3f}/{gu:.3f} กลาง[{mk(g)}] บน[{mk(gu)}] รอด+พิสูจน์ กลาง{bo(g)} บน{bo(gu)}")
            print(f"  ρ {rho} · {lab}: corr {c:.4f} ขอบบน {u:.4f} · " + " · ".join(out))
print("\n## 2 เส้น (กำไรก่อนต้นทุน ÷ ความแกว่ง) และ corr รวมที่ต้องมี · ลำดับใน [....] = ราคาเดิม $0.25, ราคาเดิมต้นทุนที่วัดได้, ราคา x2.5 $0.25, ราคา x2.5 ต้นทุนที่วัดได้")
for w in W:
    for f in (.1, .05, .01):
        L = [survive(w, f), survive(w, f, 1, W[w]["cost"]), survive(w, f, 2.5), survive(w, f, 2.5, W[w]["cost"])]; P = [prove(w, f), prove(w, f, 1, W[w]["cost"]), prove(w, f, 2.5), prove(w, f, 2.5, W[w]["cost"])]
        print(f"{w} {f:.0%} ({W[w]['n']*f/9:.0f} ไม้/ปี): รอด " + " ".join(f"{x:.3f}" for x in L) + " · พิสูจน์ " + " ".join(f"{x:.3f}" for x in P) + " · corr ที่ต้องมีให้ถึงทั้งสองเส้น " + " ".join(f"{max(x, y)/PICK[f]:.3f}" for x, y in zip(L, P)))
print(f"ไม้ซ้อนวัน: 12–16 ที่ 10% มี 1146 ไม้ใน 825 วัน [de2_power_known_cell.out:3] · ถ้านับวันเป็นหนวยอิสระ เส้นพิสูจน์ {prove('12–16', .1, n=1146):.3f} → {prove('12–16', .1, n=825):.3f}")
print("\n## 3 ชุดตามแผน (ชื่อเหตุที่แผนระบุ)")
for w, L in A.items(): show("ชุดตามแผน", w, [get(k, w, v) for k, v in L])
print("\n## 4 ชุดเข้าข้างที่สุด: |corr| สูงสุดของแต่ละชนิดในช่วงนั้น · และขนาดที่คาดจากการเลือกล้วนๆ ถ้าไม่มีเหตุใดจริงเลย (สุ่ม 4,000 ครั้ง · ช่องไม่ขึ้นต่อกัน = ขนาดบังเอิญสูงกว่าจริงบ้าง)")
g = np.random.default_rng(20261226)
for w in W:
    P = {t: pool(w, t) for t in TYPE}; P = {t: p for t, p in P.items() if p}; R = [max(p, key=lambda r: r["c"]) for p in P.values()]; show("ชุดเข้าข้างที่สุด", w, R)
    z = sum(np.max(np.abs(g.normal(size=(4000, len(p)))) * np.array([r["se"] for r in p]), 1) ** 2 for p in P.values()) ** .5; m = comb(R, [r["c"] for r in R], omega(R, 0), [r["se"] for r in R])[0]
    print(f"  บังเอิญล้วน ρ 0: กลาง {np.median(z):.4f} · 95% {np.quantile(z, .95):.4f} · วัดได้จริง {m:.4f} · โลกบังเอิญที่ได้เท่านี้หรือสูงกว่า {np.mean(z >= m):.2f}")
print("\n## 5 ขอบจาก JT-1 (รวมความสัมพันธ์จริงแล้ว · 06–21 · ราคาเดี่ยว 16 ตัวหลังหัก posrange)")
l = lines(F + "jt1_recompute_s20271224.out")[22]; p = {float(a): float(c) for a, c in re.findall(r"([\d.]+):([\d.]+)", l.split("corr r):")[1])}; r95 = .03 + .005 * (p[.03] - .05) / (p[.03] - p[.035])
pr = get("0024", "06–21", "posrange"); up = pr["c"] + 1.96 * pr["se"]; t = math.hypot(up, r95)
print(f"ส่วนผสมที่เหลือ ตัดออกที่ 5% ตั้งแต่ corr {r95:.4f} [jt1_recompute_s20271224.out:23] · posrange ทั้งวัน {pr['c']:.4f} ขอบบน {up:.4f} [{pr['src']}] · รวมสองขอบบน {t:.4f}")
for f in (.1, .05, .01): print(f"  {f:.0%}: ขอบบนรวม {t*PICK[f]:.3f} · รอดต้อง {survive('06–21', f):.3f} / {survive('06–21', f, 1, W['06–21']['cost']):.3f} (x2.5 {survive('06–21', f, 2.5):.3f}) · พิสูจน์ {prove('06–21', f):.3f}")
print("\n## 6 ต้องมีเหตุที่ไม่ขึ้นต่อกันเลยกี่ตัว (corr จริงตัวละ x) จึงถึงทั้งสองเส้นที่ 10% แรงสุด ต้นทุนที่วัดได้")
for w in W:
    n1, n2 = (max(survive(w, .1, px, W[w]["cost"]), prove(w, .1, px, W[w]["cost"])) / PICK[.1] for px in (1, 2.5)); print(f"{w}: corr รวมต้อง {n1:.3f} (x2.5 {n2:.3f}) · " + " · ".join(f"ตัวละ {x}: {math.ceil((n1/x)**2)} ตัว (x2.5 {math.ceil((n2/x)**2)})" for x in (.02, .03, .05)))
print("\n## 7 ชุดตามแผนที่ ρ 0: ขนาดจริงต่ำกว่าที่วัดได้กี่ % จึงตกเส้นรอด (ต้นทุน $0.25 / ที่วัดได้ · ลบ = ตกอยู่แล้ว)")
for w, L in A.items():
    R = [get(k, w, v) for k, v in L]; c = comb(R, [r["c"] for r in R], omega(R, 0), [r["se"] for r in R])[0]
    print(f"{w} corr {c:.4f}: " + " · ".join(f"{f:.0%}: {1 - survive(w, f)/PICK[f]/c:+.1%} / {1 - survive(w, f, 1, W[w]['cost'])/PICK[f]/c:+.1%}" for f in (.1, .05, .01)))
