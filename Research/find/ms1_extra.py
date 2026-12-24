# -*- coding: utf-8 -*-
"""ms1_extra — MS-1 card §3.1: คำนวณประกอบเฉพาะเมื่อ test พบ (p ≤ 0.05) · ไม่เปลี่ยนคำตัดสิน · เขียนก่อนเห็นผล
ช่องที่ p_family ≤ 0.05 คำนวณซ้ำด้วยการหักผลเดี่ยวสี่แบบ: ที่ใช้จริง · แยก 9 ช่วงเวลา · แยก 18 ช่วงเวลา · ทั้งช่วงโดยเพิ่มกำลังสองของตัวแปร 17 ตัว (ไม่รวมกำลังสองของสภาพตลาด)
usage: ms1_extra.py run <Scripts> <npz…>     ต้องมี ms1_test_result.txt ที่พบ
       ms1_extra.py rehearse <Scripts> <npz…>  ผลสลับเครื่องหมายทั้งวัน: ซ้อม test() ทั้งฟังก์ชัน แล้วซ้อมส่วนนี้กับสองช่องแรก"""
import os, sys
sys.path.insert(0, sys.argv[2]); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, ms1_states as S1
D = S1.D; files = sys.argv[3:]; flip = sys.argv[1] == "rehearse"; assert flip or sys.argv[1] == "run"
if not flip: r = open(os.path.join(os.path.dirname(os.path.abspath(files[0])), "ms1_test_result.txt"), encoding="utf-8").read(); assert "พบความสัมพันธ์" in r.splitlines()[0], "test ไม่พบ = ไม่คำนวณ"
if flip:
    _o = S1.outcome; sg = {}
    def outcome(P, R): y = _o(P, R); sg.setdefault("s", np.random.default_rng(20270213).integers(0, 2, (len(y), 1)) * 2. - 1); return y * sg["s"]
    S1.outcome = outcome; print("[ซ้อม · ผลสลับเครื่องหมาย ไม่ใช่ผลจริง]"); S1.test(files)
X = D.load(files); Z, S, A = S1.scores(X["X"], X["E"], X["R"]); Y = S1.outcome(X["P"], X["R"]); T, _ = S1.parts(A, Y)
cells = range(2) if flip else np.flatnonzero(D.pval(D.null(T, np.random.default_rng(S1.SEED), 200000), D.tstat(T)) <= D.ALPHA); n = len(Y); assert len(cells)


def left(Q, W, K):
    e = np.arange(K + 1) * n // K; return np.concatenate([S1.rest(Q[a:b], W[a:b]) if (Q[a:b] != 0).any(2).sum() > W.shape[2] + 1 else np.zeros_like(Q[a:b]) for a, b in zip(e[:-1], e[1:])])


for i in cells:
    w, s, f = S1.CELLS[i]; c = S1.sl[w]; j = S1.ST.index(s); Q = D.trail(S1.raw(Z, S[:, j]))[:, c]; W = np.concatenate([Z, np.broadcast_to(S[:, j][:, None, None], Z.shape[:2] + (1,))], 2)[:, c]; y = Y[:, S1.K:][:, c]
    for nm, O in (("ที่ใช้จริง", left(Q, W, 1)), ("9 ช่วง", left(Q, W, 9)), ("18 ช่วง", left(Q, W, 18)), ("+กำลังสอง", left(Q, np.concatenate([W, Z[:, c] ** 2], 2), 1))):
        z = O[..., D.NAMES.index(f)]; v = (z * y).sum(1); print(f"{w} {s}×{f} · {nm}: corr {v.sum() / np.sqrt((z ** 2).sum() * (y[z != 0] ** 2).sum()):+.4f} · t {v.sum() / np.sqrt((v ** 2).sum()):+.2f}")
    if nm and not flip: print(f"  test: t {D.tstat(T)[i]:+.2f}")
