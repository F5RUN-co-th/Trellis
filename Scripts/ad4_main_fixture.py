# -*- coding: utf-8 -*-
"""ad4_main_fixture — test ของ mode main (card :144 · E-12) บน payoff สังเคราะห์เท่านั้น · ไม่มี S1/fit บน payoff real · exit 0 PASS / 1 FAIL
usage  PY -I -B Scripts/ad4_main_fixture.py [--probe]     (cwd = repo ที่มี D:/… · --probe = รวม 3-draw code-drift ~20 นาที (3 draw × 2 รอบ) · พิมพ์ ตรง/ไม่ตรง เท่านั้น)
ต้องมี Scripts/ad4_cert_out_v2/{report_d54e50e,host19_d54e50e_a1} ข้างไฟล์ (chunk ของ certify = แหล่งของ pin)"""
import sys, os
for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[_k] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import io, copy, json, shutil, tempfile, contextlib, types
import numpy as np
import ad4_card as C, ad4_freeze as F, ad4_main_report as REP, host19_state as S
MS = S.main_rules(); out = []


def ok(name, c, info=""): out.append(bool(c)); print(f"  {'OK ' if c else 'BAD'} {name}" + ("" if c else f" · {info}"), flush=True)
def raises(fn, *a):
    try: fn(*a); return None
    except Exception as e: return type(e).__name__


def main():
    fc = F.build(); src = os.path.join(F.A1, "c1full"); ok("freeze: 39 chunk operative · 58 ทั้งหมด", (len(fc["chunks_operative"]), len(fc["chunks_all"])) == (39, 58), (len(fc["chunks_operative"]), len(fc["chunks_all"])))
    ok("gate: pin จาก report ตรงกับที่ derive ใหม่จาก chunk", raises(C.main_gate_pins, fc, src) is None)
    for k, v in (("ks_units", 401), ("collapse_rows", 1), ("q05", 0.0501), ("alpha_dec", 0.049), ("thr_rank", 4), ("max_det_rank", 6), ("branch", "FREE-KILL"), ("eligible", False), ("closure_sha_cert", "x"), ("null_of_main", "blk7")):
        ok(f"gate: {k} ผิด → GateError", raises(C.main_gate_pins, dict(fc, **{k: v}), src) == "GateError")
    x = fc["chunks_operative"]; ok("gate: sha ผิด → GateError", raises(C.main_gate_pins, dict(fc, chunks_operative=[(x[0][0], "0" * 64)] + x[1:]), src) == "GateError")
    ok("gate: chunk ขาด → GateError", raises(C.main_gate_pins, dict(fc, chunks_operative=x[1:]), src) == "GateError"); ok("gate: chunk ซ้ำ → GateError", raises(C.main_gate_pins, dict(fc, chunks_operative=x + x[:1]), src) == "GateError")
    buf = io.StringIO(); pinned, C.FROZEN_CERT = C.FROZEN_CERT, {}
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf): rc = C.mode_main()
    C.FROZEN_CERT = pinned; ok("FROZEN_CERT ว่าง → rc 70", rc == 70 and "freeze gate" in buf.getvalue(), (rc, buf.getvalue()))
    ad = C.AD4.__new__(C.AD4)
    with contextlib.redirect_stdout(io.StringIO()): C.AD1.__init__(ad)
    h0 = C.data_hash(ad)                                                    # hash ของ input เท่านั้น ไม่มี statistic
    for a in ("X", "dayix", "yr", "rl", "rs", "pL", "pS"):
        b = copy.copy(ad); v = getattr(ad, a).copy(); v[-1] = v[-1] + 1 if v.dtype.kind != "U" else "1999"; setattr(b, a, v); ok(f"data hash ครอบ {a}", C.data_hash(b) != h0)
    b = copy.copy(ad); b.Nemb = ad.Nemb + 1; ok("data hash ครอบ Nemb", C.data_hash(b) != h0); b = copy.copy(ad); b.X = ad.X.reshape(ad.X.shape[1], -1); ok("data hash ครอบ shape", C.data_hash(b) != h0)
    w = C.make_world(ad, "h0cal", None, 0); real_one = C.AD4.p_one; calls = []
    def spy(self, *a, **k): r = real_one(self, *a, **k); calls.append((k["B0"], r["p"])); return r
    C.AD4.p_one = spy; p0 = real_one(ad, w, "fx", B0=9, variant="c1full", world="main")["p"]
    r = C.main_compute(ad, w, dict(fc, alpha_dec=p0), "fx", b_perm=9, b_esc=19)   # α = p แรก → อยู่ในแถบ → escalate
    big = real_one(ad, w, "fx", B0=19, variant="c1full", world="main"); ok("escalate: p = ของ list B_ESC เดียว", r["escalated"] and r["B"] == 19 and r["p"] == big["p"] and [c[0] for c in calls] == [9, 19], calls)
    calls.clear(); r2 = C.main_compute(ad, w, dict(fc, alpha_dec=p0 / 4), "fx", b_perm=9, b_esc=19); ok("นอกแถบ: ไม่ escalate", not r2["escalated"] and len(calls) == 1)
    top = tempfile.mkdtemp(prefix="trlrev.fx.", dir="/tmp")
    try:
        st = MS.FileStore(os.path.join(top, "rec"), {"tag": "t"}, S.write_json_atomic, S.read_json); st.complete(1, r, {}); back = st.read()["completion"]
        ok("ผลเขียน/อ่าน JSON ได้ครบ", back["result"]["p"] == r["p"] and set(back["result"]["readout"]) == set(r["readout"])); ok("report จัดรูปได้", len(REP.render(back)) == 6)
        ok("report เปิดเฉพาะ PASS หรือ DISCLOSE + บันทึกวิน", [REP.may_open(*x) for x in (("PASS", None), ("DISCLOSE", "2026-12-22 PL"), ("DISCLOSE", None), ("DISCLOSE", " "), ("VOID", "x"), ("INVALID", "x"))] == [True, True, False, False, False, False])
    finally: shutil.rmtree(top)
    def fake(**ov):                                                         # p_one ปลอม: ตรวจทางแยกหลังคำนวณ (รหัสยุบ · identity · NaN · ขอบ α)
        def f(self, w_, tag, B0, variant, world): return dict(r["readout"], **{k: (v(B0) if callable(v) else v) for k, v in ov.items()})
        C.AD4.p_one = f
        try: return C.main_compute(ad, w, fc, "fx", b_perm=1000, b_esc=5000)
        except Exception as e: return type(e).__name__
    for code in (1, 2, 3): g = fake(p=1.0, rg12_collapse=code); ok(f"E-12(b) รหัส {code} → มี verdict + slot", isinstance(g, dict) and g["verdict"].startswith("p ≥") and g["scope_slot"] == C.MAIN_SLOTS[code] != "", g)
    ok("identity ผิด → RuntimeError", fake(p=1.0, obs=r["obs"] + 1e-12) == "RuntimeError"); ok("null NaN → ValueError", fake(p=1.0, null_mean=float("nan")) == "ValueError")
    edge = lambda n: (lambda B: (n if B == 5000 else 50) / (B + 1)); a, b2 = fake(p=edge(250)), fake(p=edge(251))   # floor(.05·5001) = 250
    ok("ขอบ rank 250/251 ที่ B=5000", a["verdict"].startswith("p <") and b2["verdict"].startswith("p ≥") and a["B"] == 5000, (a, b2))
    g = fake(p=lambda B: 0.024); ok("ต่ำกว่า α/2 ไม่ escalate", g["B"] == 1000 and g["verdict"].startswith("p <")); g = fake(p=lambda B: 0.11); ok("เกิน 2α ไม่ escalate", g["B"] == 1000 and g["verdict"].startswith("p ≥"))
    C.AD4.p_one = real_one; os.environ["OPENBLAS_NUM_THREADS"] = "2"; ok("threads ≠ 1 → GateError", raises(C.main_check, ad, fc, src) == "GateError"); os.environ["OPENBLAS_NUM_THREADS"] = "1"
    rng = np.random.default_rng(7); e = rng.standard_normal(3000); t = types.SimpleNamespace(rl=e, rs=np.zeros(3000), dayix=np.arange(3000)); a = C.d_acf(t)   # iid
    ok("d-ACF: iid → lag แรก = 1", a["first_lag_below_cut"] == 1 and len(a["acf"]) == 40, a["first_lag_below_cut"])
    m = np.convolve(rng.standard_normal(30000), np.ones(6), "valid"); a = C.d_acf(types.SimpleNamespace(rl=m, rs=np.zeros(len(m)), dayix=np.arange(len(m)))); ok("d-ACF: MA(6) → ACF lag k ≈ 1 − k/6", max(abs(a["acf"][k - 1] - (1 - k / 6)) for k in range(1, 6)) < 0.08 and a["first_lag_below_cut"] == 6, a["first_lag_below_cut"])
    a = C.d_acf(types.SimpleNamespace(rl=np.repeat(e, 2) + np.tile([1.0, -1.0], 3000), rs=np.zeros(6000), dayix=np.repeat(np.arange(3000), 2))); ok("d-ACF: เฉลี่ยรายวันก่อน", a["n_days"] == 3000 and np.allclose(a["acf"], C.d_acf(t)["acf"]))
    import zlib; ok("rng ของ tag main ไม่ชนกับ certify", zlib.crc32(S.MAIN_TAG.encode()) & 0xffffffff not in {zlib.crc32(x.encode()) & 0xffffffff for x in C.tag_universe()})
    # gate ทุกตัว "ผ่าน main_check" (ไม่ใช่แยกตัว) · probe แทนด้วยค่า pin เพื่อความเร็ว · ของจริงรันใน --probe
    rec0, probe0 = C.require_receipt, C.main_probe_row; table = {tuple(x[:3]): x[3].split(",") for x in fc["probe3"]}; seen = []
    ok("main_check: ไม่มี receipt ของ closure นี้ → AssertionError", raises(C.main_check, ad, fc, src) == "AssertionError")
    C.require_receipt = lambda: None
    def stub(ad_, world, cell, k, variant): seen.append((world, cell, k, variant)); return table[(world, cell, k)]
    C.main_probe_row = stub; ok("main_check: ครบทุก gate → ผ่าน + probe 3 triple", raises(C.main_check, ad, fc, src) is None and seen == [("h0cal", None, 0, "c1full"), ("flip", 0, 0, "c1full"), ("stable", None, 0, "c1full")], seen)
    q = fc["probe3"]; last = q[2][3]; wrong = last[:-1] + ("1" if last[-1] != "1" else "2")
    for nm, f2 in (("pin ผิด", dict(fc, thr_rank=4)), ("probe ตัวที่ 3 ผิด 1 หลัก", dict(fc, probe3=q[:2] + [q[2][:3] + (wrong,)])), ("probe ขาด", dict(fc, probe3=q[:2])), ("triple ผิด", dict(fc, probe3=[("h0cal", None, 1, q[0][3])] + q[1:]))):
        ok(f"main_check: {nm} → GateError", raises(C.main_check, ad, f2, src) == "GateError")
    sha0 = C.card_sha_runtime; C.card_sha_runtime = lambda: "0" * 64; ok("main_check: card ≠ SPEC_SHA → GateError", raises(C.main_check, ad, fc, src) == "GateError"); C.card_sha_runtime = sha0
    # mode_main ทั้งเส้น: real โหลดเพื่อ hash เท่านั้น · compute ถูกแทน = ไม่มี S1/fit บน real
    top = tempfile.mkdtemp(prefix="trlrev.mm.", dir="/tmp"); keep = (C.FROZEN_CERT, C.FROZEN_DIR, C.main_compute, S.main_record_dir)
    os.environ.update(TRELLIS_RUN_ID="fx1", TRELLIS_RUNDIR="/x/run_fx"); C.FROZEN_CERT, C.FROZEN_DIR = fc, src; n_c = []
    C.main_compute = lambda *a_, **k_: (n_c.append(1), {"p": 0.123456, "marker": "SENTINEL"})[1]
    def go(name):
        S.main_record_dir = lambda *a_: os.path.join(top, name); b1 = io.StringIO()
        with contextlib.redirect_stdout(b1), contextlib.redirect_stderr(b1): r_ = C.mode_main()
        return r_, b1.getvalue(), sorted(os.listdir(os.path.join(top, name))) if os.path.isdir(os.path.join(top, name)) else []
    try:
        if "--probe" in sys.argv: C.main_probe_row = probe0                 # เส้นจริงทั้งหมดของ phase-0 ยกเว้น receipt
        r_, tx, fl = go("a"); ok("mode_main: rc 0 + record ครบ + ไม่พิมพ์ผล", r_ == 0 and "completion.json" in fl and "SENTINEL" not in tx and "0.123456" not in tx, (r_, fl, tx[-300:]))
        C.main_probe_row = stub; r_, tx, fl = go("a"); ok("mode_main: เรียกซ้ำ = rc 0 ไม่คำนวณใหม่", r_ == 0 and len(n_c) == 1)
        C.FROZEN_CERT = dict(fc, thr_rank=4); r_, tx, fl = go("b"); ok("mode_main: gate ล้ม → rc 70 · ไม่มี record · บอกชื่อ gate", r_ == 70 and not fl and "thr_rank" in tx and len(n_c) == 1, (r_, fl, tx[-300:])); C.FROZEN_CERT = fc
        def boom(*a_, **k_): raise ValueError("SENTINEL")
        C.main_compute = boom; r_, tx, fl = go("c"); ok("mode_main: ValueError → rc 72 · ข้อความของ exception ไม่ออก", r_ == 72 and "SENTINEL" not in tx and "ValueError" in tx, (r_, tx[-300:]))
    finally: C.FROZEN_CERT, C.FROZEN_DIR, C.main_compute, S.main_record_dir = keep; C.require_receipt, C.main_probe_row = rec0, probe0; shutil.rmtree(top, ignore_errors=True)
    if "--probe" in sys.argv:
        for world, cell, k, want in fc["probe3"]:
            got = C.main_probe_row(ad, world, cell, k, "c1full"); ok(f"code drift {world}/{cell}/{k}: ตรงที่ 6 ทศนิยม", got == want.split(","), "ไม่ตรง")
            ok("  แก้ 1 หลัก → ไม่ตรง", got != (want[:-1] + ("1" if want[-1] != "1" else "2")).split(","))
    print(f"[fixture] {sum(out)}/{len(out)} {'PASS' if all(out) else 'FAIL'}"); return 0 if all(out) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.exit(main())
