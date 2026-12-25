# -*- coding: utf-8 -*-
"""askstop_cards — ผลของ stop ฝั่ง SHORT ที่แก้แล้วต่อใบที่ใช้ผลของ DE-1 (post-hoc บน SEARCH · ไม่คิดงบ · ไม่ตัดสินใหม่)
make <repo> <โฟลเดอร์ผล> <โฟลเดอร์ ask หรือ approx> s0 s1 s2 = npz ชุดใหม่ เปลี่ยนเฉพาะ P[…,1] · run <repo> <ใบ> <โฟลเดอร์ npz> [ไฟล์ข้อมูลตลาดอื่น] = เรียก test() ของใบนั้นตรงๆ (เมล็ดสุ่มเดิม)
events <repo> <EV1|EV2> <โฟลเดอร์ ask หรือ approx> <npz เดิม> <npz ใหม่> [check] = แถวเดิม คำนวณผลสองฝั่งใหม่ แล้วเรียก test() · check = ตรวจว่าสร้างผลเดิมซ้ำได้ แล้วหยุดก่อนพิมพ์ผลใหม่"""
import sys, os, importlib
sys.stdout.reconfigure(encoding="utf-8"); mode, repo = sys.argv[1:3]; sys.path.insert(0, repo + "/Scripts")
import numpy as np
CARD = dict(DE1="de1_hourly_direction", NL1="nl1_pairs", AL1="al1_recency", NL2="nl2_windows", XA1="xa1_fx", MS1="ms1_states", JT1="jt1_joint", GT1="gt1_triples", SV1="sv1_silver")


def with_ask(ctx, src):
    import ask_exit as A
    if src == "approx": return A.approx(ctx)
    Z = [np.load(f"{src}/ask_{y}.npz") for y in range(2012, 2021)]; t, ao, ah = (np.concatenate([z[k] for z in Z]) for k in ("t", "ao", "ah")); y = ctx["tmin"]; m = y >= t[0]; i = np.searchsorted(t, y[m]); assert (t[i] == y[m]).all(), "มีแท่ง M1 ที่ไม่มี tick"
    x = A.approx(ctx); x["ao"], x["ah"] = x["ao"].copy(), x["ah"].copy(); x["ao"][m], x["ah"][m] = ao[i], ah[i]; return x


def make(out, src, files):
    import ask_exit as A, brain_v1_run as B, opportunity_validation as O, de1_hourly_direction as D
    ctx = with_ask(B.load_ctx(), src); days = {x["dts"]: x for x in O.build_days(ctx)}; L = {k: (v.tolist() if k in ("o", "h", "l", "c", "sp", "hour", "dow", "ao", "ah") else v) for k, v in ctx.items()}; old, new = D.close_out(L, O.trig_trade), D.close_out(L, A.trig); os.makedirs(out); n = ch = 0; s = 0.
    for f in files:
        z = dict(np.load(f)); P = z["P"].copy()
        for i, k in enumerate(z["dts"].tolist()):
            x = days[k]; gi = x["gi"]; tm = ctx["tmin"][gi] % 1440
            for j, hh in enumerate(D.SLOTS):
                if not np.isfinite(P[i, j, 1]): continue
                q = int(gi[D.slot_bar(tm, hh, 30 if hh in D.OPEN else 240)]); assert old(x["iend"], q, -1, x["R"])[0] == P[i, j, 1], "ผลเดิมสร้างซ้ำไม่ตรง npz"
                v = new(x["iend"], q, -1, x["R"])[0]; n += 1; ch += v != P[i, j, 1]; s += (v - P[i, j, 1]) / x["R"]; P[i, j, 1] = v
        z["P"] = P; z["exit"] = f"ask:{src}"; np.savez(os.path.join(out, os.path.basename(f)), **z)
    print(f"[make] ask = {src} · เหตุการณ์ {n} · SHORT เปลี่ยน {ch} · เฉลี่ย {s / n:+.6f} R")


def events(card, src, npz, out, check=False):
    """EV1 / EV2: คำนวณผลสองฝั่งของแถวเดิมใหม่ด้วย ask_exit.walk แล้วเรียก test() ของใบเดิม · ผลเดิมต้องสร้างซ้ำได้เท่า npz ก่อน"""
    import ask_exit as A, brain_v1_run as B, ev1_events as V, ev2_first as W
    if os.path.exists(out): raise SystemExit("[events] STOP: มีไฟล์ผลแล้ว")
    M = dict(EV1=V, EV2=W)[card]; Z, _y = M.load(npz); ctx = with_ask(B.load_ctx(), src); tab = V.table(ctx); assert np.array_equal([x["day"] for x in tab], Z["date"]) and np.array_equal(ctx["tmin"][Z["q"] + 1], Z["tmin"]), "วันหรือแท่งไม่ตรง npz"
    fin, late = (np.array([x[k] for x in tab])[Z["j"]] for k in ("fin", "late")); a = (ctx, Z["q"] + 1, fin, late, Z["R"], None, Z["sp"]); old, new = V.walk(*a), A.walk(*a)
    for k, v in zip(("day", "two"), old): assert np.abs(v - Z[k]).max() < 1e-9, f"ผลเดิม {k} สร้างซ้ำไม่ตรง npz"
    assert all(np.array_equal(u[:, 0], v[:, 0]) for u, v in zip(old, new)), "LONG เปลี่ยน"
    if check: print(f"[events] {card}: ผลเดิมสร้างซ้ำได้ {len(Z['q'])} แถว · LONG ไม่เปลี่ยน · ไม่พิมพ์และไม่เขียนผลใหม่"); return
    for k, u, v in zip(("day", "two"), old, new): print(f"[events] {card} ask = {src} · {k}: SHORT เปลี่ยน {(np.abs(u[:, 1] - v[:, 1]) > 1e-9).sum()} จาก {len(u)} · เฉลี่ย {((v - u)[:, 1] / Z['R']).mean():+.6f} R")
    np.savez(out, **dict(Z, day=new[0], two=new[1], exit=f"ask:{src}")); M.test(out)


if mode == "events" and sys.argv[7:] not in ([], ["check"]): sys.exit(__doc__)
if mode == "events": events(*sys.argv[3:7], check=sys.argv[7:] == ["check"]); sys.exit(0)
if mode == "make": make(sys.argv[3], sys.argv[4], sys.argv[5:])
elif mode == "run":
    M = importlib.import_module(CARD[sys.argv[3]]); F = [f"{sys.argv[4]}/s{i}.npz" for i in range(3)]; print(f"== {sys.argv[3]} · {sys.argv[4]}")
    M = M if hasattr(M, "test") else M.M          # sv1_silver แทนค่าใน xa1_fx แล้วใช้ test ของ xa1_fx
    (M.test(sys.argv[5], F) if sys.argv[3] in ("XA1", "SV1") else M.test(F))
else: sys.exit(__doc__)
