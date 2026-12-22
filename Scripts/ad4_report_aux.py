# -*- coding: utf-8 -*-
"""ad4_report_aux — readout NON-OPERATIVE ที่ card AD-4 สั่งแต่ cert_report_v2 ไม่พิมพ์: card :85 |E[S1_Q4]| ตาม ρ · :86 q05_stress · :87 caveat-trigger ·
:88 q05_pilot · :99 B-transfer + detection เทียบ achieved size · §0 N8 top-5 share ของ null · §7(7) atom_support n_distinct/n_zero
อ่าน chunk อย่างเดียว · ไม่เข้า branch/charge/α*/verdict · ไม่อยู่ใน closure · commit ก่อนเปิดผล
usage: python -I -B ad4_report_aux.py <repo>   <repo> = สำเนาเดียวกับที่ cert_report_v2 รันผ่าน (pooling invariant ตรวจที่ report) · null ของ main เลือกเองตาม §0 N5 (ไม่รับจากคน)
exit 3 = ไม่พิมพ์ readout ใดเลย: ไม่มี null ของ main (ยังไม่ครบ หรือทุก variant ineligible) หรือ series ของ variant นั้น (h0cal · h0val · stable · h0stress · flip 7 cells · pilot) ไม่ครบ N (card :145 (9))
caveat-trigger: Wilson 95% สองด้าน (z=1.959964) · comparator <= α*_dec · STABLE x/200 เทียบ H0 pooled y/400 · CI ไม่ทับ (ทิศใดก็ได้) = ติด caveat"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
REPO = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(REPO, "Scripts"))
import numpy as np
import ad4_card as M
Z, NO = 1.959964, "[NON-OPERATIVE aux]"
CELLS = range(len(M.POWER_CELLS))


def wilson(x, n):
    p = x / n; d = 1 + Z * Z / n; c = p + Z * Z / (2 * n); h = Z * np.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def stop(why): print(f"{NO} {why} → ไม่พิมพ์ readout"); sys.exit(3)


ch = M.read_chunks()
P = lambda v, w, c="p", cell=None: np.array([float(r[c]) for r in ch[(v, w, cell)][2]])
full = lambda v, w, cell=None: (v, w, cell) in ch and len(ch[(v, w, cell)][2]) == int(ch[(v, w, cell)][0]["N"])
V = None
for v in M.VARIANTS:                                          # §0 N5: ลำดับเดียวกับ cert_report_v2
    if not (full(v, "h0cal") and full(v, "h0val")): break
    ku = M.ks_units_int(np.concatenate([P(v, "h0cal"), P(v, "h0val")]))
    if ku <= M.KS_T_UNITS * 100 and not any((P(v, w, "rg12_collapse") > 0).any() for w in ("h0cal", "h0val")): V = v; break
if V is None: stop("ไม่มี null ของ main (series ยังไม่ครบ หรือทุก variant ineligible · ดู cert_report_v2)")
miss = [f"{V}/{w}" for w in ("stable", "h0stress") if not full(V, w)] + [f"{V}/flip/c{c}" for c in CELLS if not full(V, "flip", c)]
miss += [] if full("c1full", "h0pilot") else ["c1full/h0pilot"]
if miss: stop("series ไม่ครบ: " + " · ".join(miss))
H = lambda c: np.concatenate([P(V, w, c) for w in ("h0cal", "h0val")])
q = lambda a_: float(np.quantile(a_, 0.05, method="linear"))
h0, st = H("p"), P(V, "stable")
q05 = q(h0); a = min(q05, M.ALPHA_NOM); thr = int(np.floor(a * (M.B0_CAL + 1)))
x, y = int((st <= a).sum()), int((h0 <= a).sum()); cs, c0 = wilson(x, len(st)), wilson(y, len(h0))
print(f"{NO} {V}: q05={q05:.4f} · α*_dec={a:.4f} (ต้องตรงกับ cert_report_v2)")
print(f"{NO} caveat-trigger (card :87): rejection@redundant {x}/{len(st)} CI [{cs[0]:.4f}, {cs[1]:.4f}] · FPR@α* H0 {y}/{len(h0)} CI [{c0[0]:.4f}, {c0[1]:.4f}] → {'ติด caveat' if cs[0] > c0[1] or c0[0] > cs[1] else 'ไม่ติด'}")
print(f"{NO} B-transfer caveat (card :99): {'ติด (q05 < .05)' if q05 < M.ALPHA_NOM else 'ไม่ติด (cap ผูก)'}")
print(f"{NO} q05_stress={q(P(V, 'h0stress')):.4f} (card :86) · q05_pilot (c1full · N={len(P('c1full', 'h0pilot'))} · excluded จากทุกสถิติ)={q(P('c1full', 'h0pilot')):.4f} (card :88)")
print(f"{NO} detection − achieved size {thr / 100:.2f} (card :99): " + " · ".join(f"c{c} {(P(V, 'flip', cell=c) <= a).mean() - thr / 100:+.2f}" for c in CELLS))
m2, m5 = (abs(P(V, "flip", "S1_Q4", c).mean()) for c in (2, 5))
print(f"{NO} c2→c5 |E[S1_Q4]| (card :85 คาดโตตาม ρ): {m2:.4f} → {m5:.4f} → {'ตรง' if m5 > m2 else 'ไม่ตรง (flag)'}")
print(f"{NO} median ข้าม {len(h0)} H0 worlds: top5-share ของ null (mean {np.nanmedian(H('infl_top5_null_mean')):.3f} · q95 {np.nanmedian(H('infl_top5_null_q95')):.3f}) · n_distinct {np.median(H('n_distinct')):.0f} · n_zero {np.median(H('n_zero')):.0f}")
