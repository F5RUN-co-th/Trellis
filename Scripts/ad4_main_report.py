# -*- coding: utf-8 -*-
"""ad4_main_report — จัดรูปผล main ของ card AD-4 จาก completion.json (ไม่คำนวณสถิติ/verdict ใด · นอก CLOSURE_FILES)
usage  python ad4_main_report.py <run_dir> [--main-record <dir>] [--win-record "<วันที่ + ที่บันทึกคำตัดสินของวินใน Progress Log>"]
เปิดผลเฉพาะเมื่อ judge = PASS · DISCLOSE ต้องมี --win-record · อื่น = ไม่พิมพ์ค่าใด (exit 1)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import host19_state as S


def opt(argv, k): return argv[argv.index(k) + 1] if k in argv else None


def may_open(state, win): return state == "PASS" or (state == "DISCLOSE" and bool((win or "").strip()))


def render(o):
    r = o["result"]; x = r["readout"]; f = lambda v: f"{v:+.4f}"
    L = [f"[OPERATIVE · card §0 N4] p = {r['p']:.4f} (rank {r['rank']} · B={r['B']}{' · escalated จาก p=%.4f' % r['p_first'] if r['escalated'] else ''}) · α*_dec = {r['alpha_dec']:.4f} · threshold rank {r['thr_rank']} → {r['verdict']}",
         f"[scope] branch={r['branch']} · null={r['variant']} · rows={r['n_rows']}" + (f" · slot: {r['scope_slot']}" if r["scope_slot"] else ""),
         f"[ESTIMATION] S1 = {f(r['obs'])} $/ไม้ · null mean = {f(r['null_mean'])} · point−null = {f(r['obs_minus_null'])} · null q95 (MDE floor) = {f(r['null_q95'])}",
         "[guard G1] อ่าน point เทียบ null mean ไม่ใช่เทียบ 0 · [G2] null q95 = detectability floor ไม่ใช่ SESOI · ห้าม claim equivalence-to-zero · [G3] point บวกคู่กับ p ≥ α*_dec ไม่ใช่ evidence · R6 ไม่ใช่ power ของ instrument (card :131)"]
    a = r["d_acf"]; L.append(f"[NON-OPERATIVE · d-ACF post-freeze] รายวัน n={a['n_days']} · lag แรกที่ |ACF| < {a['cut']} = {a['first_lag_below_cut'] or 'ไม่มีใน 40'} · lag 1-5 = " + " ".join(f(v) for v in a["acf"][:5]))
    return L + ["[NON-OPERATIVE] " + " · ".join(f"{k}={v:.4f}" if isinstance(v, float) else f"{k}={v}" for k, v in x.items())]


def main(argv):
    from ad4_card import RG14_TAGS, SPEC_SHA, closure_sha
    from host19_accept import resolve_b_start
    rd = argv[0]; cl = closure_sha(); rec = opt(argv, "--main-record") or S.main_record_dir(cl, SPEC_SHA); win = opt(argv, "--win-record")
    state, notes = S.judge(rd, resolve_b_start(rd)[0], list(RG14_TAGS), SPEC_SHA, cl, record_dir=rec); print(f"[main report] judge = {state}")
    if not may_open(state, win): print("ไม่เปิดผล: " + (notes[-1] if notes else "")); return 1
    if state == "DISCLOSE": print(f"DISCLOSE · บันทึกคำตัดสินของวิน: {win}"); [print("  " + n) for n in notes if n.startswith("main เปิดเผย")]
    for l in render(S.read_json(os.path.join(rec, "completion.json"))): print(l)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.exit(main(sys.argv[1:]))
