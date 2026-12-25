#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""askstop_old — รัน CLAIM เก่าซ้ำด้วย exit ฝั่ง SHORT ที่ตรวจ ask โดยไม่แก้ไฟล์เดิม (แทนฟังก์ชันในหน่วยความจำ · จำนวนจุดที่แทนต้องตรงที่กำหนด มิฉะนั้นหยุด)
usage: askstop_old.py <repo> <v4|0002|0002s|0004a|0004b|0009|0010|0014|0015|0016|0017|0018|0019|0020|0023_<ส่วน>_<จำนวนส่วน>|0023_describe|0034> <old|new|quick> [โฟลเดอร์ ask_<ปี>.npz]     ไม่ให้โฟลเดอร์ = ค่าประมาณจาก spread เฉลี่ย
quick = exit เดิม สลับ 20 ครั้ง (เฉพาะ 0015–0018) ใช้ตรวจว่าค่า observed เท่าที่ลงทะเบียนเท่านั้น p ใช้ไม่ได้ · 0023 = ความไวบนกำไรที่จัดคู่ใหม่ เขียน csv ที่ ../ce1_<ใบ>_<โหมด>.csv ไม่ทับไฟล์เดิม · 0016 พิมพ์ "DISCOVERY" เมื่อค่าใหม่ต่างจากค่าที่จดไว้ ซึ่งเป็นปกติของโหมด new"""
import importlib, importlib.util, os, sys
import numpy as np
repo, card, mode = sys.argv[1:4]; ask = sys.argv[4] if len(sys.argv) > 4 else None; sys.path.insert(0, repo + "/Scripts"); sys.stdout.reconfigure(encoding="utf-8"); JOB = {"v4": None, "0002": ("opportunity_unit_v4", []), "0002s": ("opportunity_unit_v4", ["--sens"]), "0004a": ("opportunity_validation", []), "0004b": ("discovery_probe", []), "0009": ("test_b_direction_decomp", []), "0010": ("direction_at_real_exit", []), "0014": ("magnitude_at_trigger", []), "0015": ("tp1_card", []), "0016": ("tp2_inference", []), "0017": ("es1_card", []), "0018": ("es2_card", []), "0019": ("ad1_card", ["stage1"]), "0020": ("ad2_card", ["main"]), "0034": (None, [])}; TICK = ("0015", "0016", "0017", "0018")
if card.startswith("0023_"): JOB[card] = ("ce1_power_map", None)
if card not in JOB or mode not in ("old", "new", "quick") or (mode == "quick" and (card not in TICK or ask)): sys.exit(__doc__)
import brain_v1_run as B
SRC = {"opportunity_unit_v4": [("bar_mfe(hh, ll, cc, R", "bar_mfe(hh, ll, cc, R, ah=ctx['ah'][gi]", 2), ('residual_mfe(r["hh"], r["ll"], r["cc"], tb, d, r["R"])', 'residual_mfe(r["hh"], r["ll"], r["cc"], tb, d, r["R"], ctx["ah"][r["gi"]])', 1), ('residual_mfe(hh, ll, cc, tb, d, R)', 'residual_mfe(hh, ll, cc, tb, d, R, ctx["ah"][gi])', 1)], "direction_predictor_v1": [("trade_R(hh, ll, cc, i, 1, R, cost)", "trade_R(hh, ll, cc, i, 1, R, cost, ctx['ah'][gi], spd)", 1), ("trade_R(hh, ll, cc, i, -1, R, cost)", "trade_R(hh, ll, cc, i, -1, R, cost, ctx['ah'][gi], spd)", 1)]}


def edited(name):
    p = f"{repo}/Scripts/{name}.py"; s = open(p, encoding="utf-8").read()
    for a, b, n in SRC[name]:
        if s.count(a) != n: raise SystemExit(f"[askstop_old] STOP: {name} พบ {a} {s.count(a)} จุด ต้อง {n}")
        s = s.replace(a, b)
    m = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, p)); sys.modules[name] = m; exec(compile(s, p, "exec"), m.__dict__); return m


def context(load):
    def f():
        import ask_exit as AX, ask_exit_v4 as V4
        c = load()
        if ask is None: c = AX.approx(c)
        else: Z = [np.load(f"{ask}/ask_{y}.npz") for y in B.YEARS if y != 2011]; t, ao, ah = (np.concatenate([z[k] for z in Z]) for k in ("t", "ao", "ah")); n = len(c["o"]) - len(t); assert np.array_equal(t, c["tmin"][n:]) and c["t"][n - 1] < np.datetime64("2012-01-01"), "นาทีของ ask ไม่ตรงกับ M1"; q = AX.approx(c); c = dict(c, ao=np.r_[q["ao"][:n], ao], ah=np.r_[q["ah"][:n], ah])      # ปี 2011 = ประวัติอย่างเดียว ไม่มีไม้ จึงใช้ค่าประมาณ
        AX.need(c); tot = [0., 0., 0]
        for d, r in c["facts"].items():
            if r["traded"] != "1": continue
            k = c["pos"][d + "T" + r["entry_time"]]; s = int(r["dir"]); hi, lo = c["lv"][d]; R = hi - lo; e = c["o"][k] + c["sp"][k] * B.PT + B.SLIP_IN if s == 1 else c["o"][k] - B.SLIP_IN; a = (c, k, s, e, max(lo, e - R) if s == 1 else min(hi, e + R), R); w, v = V4.OLD(*a)[1], V4.core(*a)[1]; assert abs(w - float(r["pnl"])) < 2e-3, f"ไม้ {d} ไม่เท่า h0_day_facts"; tot[0] += w; tot[1] += v; tot[2] += abs(w - v) > 1e-9; r["pnl"] = repr(float(v))
        print(f"[askstop_old] {'ask จริง' if ask else 'ค่าประมาณ'} · v4 เดิม {tot[0]:+.1f} ใหม่ {tot[1]:+.1f} · เปลี่ยน {tot[2]} ไม้ (ผลใน facts ถูกแทนในหน่วยความจำ)", flush=True); return c
    return f


if mode == "new":
    import ask_exit as AX, ask_exit_v4 as V4
    B._walk_core = V4.core; B.load_ctx = context(B.load_ctx); U = edited("opportunity_unit_v4"); U._old_mfe = U.bar_mfe; U.bar_mfe = V4.bar_mfe; U.residual_mfe = V4.residual_mfe
    import discovery_probe as Q; Q._old_sim = Q.sim_day; Q.sim_day = V4.sim_day
    import direction_predictor as P; P._old_trade = P.trade_R; P.trade_R = V4.trade_R; edited("direction_predictor_v1")
    import opportunity_validation as O; o_ = O.trig_trade; AX_trig = AX.trig
    def trig(ctx, iend, q0, d, R):                                                 # ask_exit.trig เรียก O.trig_trade เมื่อ LONG จึงส่งตรงไปตัวเดิม
        return o_(ctx, iend, q0, d, R) if d == 1 else AX_trig(ctx, iend, q0, d, R)
    O.trig_trade = trig
if card == "v4": B.load_ctx(); sys.exit(0)
if card == "0034":                                                                  # ตัวคำนวณซ้ำของ AD-4 มีทางออกของตัวเอง จึงแก้คู่กับ V4.core แล้วให้มันเทียบ payoff กันเอง
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ad4_main_recompute.py"); s = open(p, encoding="utf-8").read()
    LEG = [('for k in ("o", "h", "l", "c", "sp", "day", "hour", "dow"))', 'for k in ("o", "h", "l", "c", "sp", "day", "hour", "dow")); ao, ah = ctx["ao"], ctx["ah"]'), ("            gap = o[q] <= stop if d == 1 else o[q] >= stop\n", "            if d == -1 and ao[q] >= stop: return entry - ao[q] - .03, q\n            gap = o[q] <= stop if d == 1 else False\n"), ("        if (l[q] <= stop) if d == 1 else (h[q] >= stop):\n", "        if d == -1 and ah[q] >= stop: return entry - max(stop, ao[q]) - .03, q\n        if d == 1 and l[q] <= stop:\n")]
    for a, b in LEG if mode == "new" else []:
        if s.count(a) != 1: raise SystemExit(f"[askstop_old] STOP: ad4_main_recompute พบ {s.count(a)} จุด ต้อง 1: {a}")
        s = s.replace(a, b)
    print(f"[askstop_old] 0034 {mode}: วัดซ้ำหลังเห็นผลเดิม (post-hoc) · ไม่ใช่คำตัดสินใหม่", flush=True); sys.argv = [p, os.path.abspath(repo), "1000", "5"]; exec(compile(s, p, "exec"), {"__name__": "__main__", "__file__": p}); sys.exit(0)
name, args = JOB[card]; m = importlib.import_module(name)
if card == "0023_describe": print(f"[askstop_old] 0023 describe {mode}: ค่าที่ CE-1 ตรึงไว้ ไม่แตะความสัมพันธ์จริง", flush=True); sys.exit(m.main([name, "--describe"]))
if card.startswith("0023_"): sh, ns = card.split("_")[1:]; print(f"[askstop_old] 0023 {mode}: ส่วน {sh} จาก {ns} · ไม่คำนวณความสัมพันธ์จริง", flush=True); sys.exit(m.main([name, f"../ce1_{card}_{mode}.csv", sh, ns, *map(str, m.DRAWS)]))
if mode == "quick":
    import tp1_card, tp2_inference
    tp1_card.B_PERM = tp2_inference.B_PERM = tp2_inference.B_ESC = 20; print("[askstop_old] quick: exit เดิม สลับ 20 ครั้ง · อ่านเฉพาะค่า observed · p และ VERDICT ข้างล่างใช้ไม่ได้", flush=True)
if mode == "new": print("[askstop_old] new: วัดซ้ำหลังเห็นผลเดิม (post-hoc) · VERDICT, OUTCOME, DISCOVERY และ superseded ข้างล่างไม่ใช่คำตัดสินใหม่", flush=True)
sys.argv = [name] + args
if card == "0002s": m.sensitivity_gate(*(lambda c: (c, m.build_normalizers(c)[0]))(B.load_ctx()))
elif card == "0019": m.mode_stage1(m.AD1())
elif card == "0020": ad = m.AD2(); m.mode_main(ad, m.mode_acf(ad))                 # เท่ากับ ad2_card.py main
else: m.main()
