# -*- coding: utf-8 -*-
"""ask_minutes — tick EET (ms, bid, ask) → ต่อนาที: ask open, ask high, bid open, bid high · เทียบ bid กับไฟล์ M1 เดิม · SEARCH 2012–2020 เท่านั้น
usage: ask_minutes.py <โฟลเดอร์ Gloo/Data> <โฟลเดอร์ผล> <ปี…>"""
import sys, os; sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, pandas as pd
src, out = sys.argv[1:3]
for y in map(int, sys.argv[3:]):
    assert 2011 <= y <= 2020, "นอก SEARCH"
    P = []; n = back = 0; last = -1
    for k in pd.read_csv(f"{src}/XAUUSD_ticks_eet_{y}.csv", sep="\t", header=None, names=["ms", "b", "a"], dtype={"ms": "int64", "b": "float64", "a": "float64"}, chunksize=4_000_000):
        t = k.ms.to_numpy(); n += len(t); back += int((np.diff(np.r_[last, t]) < 0).sum()); last = t[-1]; m = t // 60000; g = np.flatnonzero(np.r_[True, m[1:] != m[:-1]]); b, a = k.b.to_numpy(), k.a.to_numpy(); P.append(np.c_[m[g], a[g], np.maximum.reduceat(a, g), b[g], np.maximum.reduceat(b, g)])
    A = np.concatenate(P); g = np.flatnonzero(np.r_[True, A[1:, 0] != A[:-1, 0]]); A = np.c_[A[g, 0], A[g, 1], np.maximum.reduceat(A[:, 2], g), A[g, 3], np.maximum.reduceat(A[:, 4], g)]
    L = [r.split("\t") for r in open(f"{src}/XAUUSD_M1_{y}.csv", encoding="utf-8").read().splitlines()]; t = np.array([p[0].replace(".", "-") + "T" + p[1][:5] for p in L], "M8[m]").astype(np.int64); M = np.array([[float(p[2]), float(p[3]), float(p[8])] for p in L])
    i = np.searchsorted(A[:, 0], t); i[i == len(A)] = 0; hit = A[i, 0] == t; do, dh = (np.abs(A[i, c] - M[:, j])[hit] for c, j in ((3, 0), (4, 1))); s = M[hit, 2] * .01; x = A[i][hit]; r = (x[:, 2] - x[:, 4]) / np.maximum(s, 1e-9)
    np.savez_compressed(f"{out}/ask_{y}.npz", t=A[:, 0].astype(np.int64), ao=A[:, 1], ah=A[:, 2], bo=A[:, 3], bh=A[:, 4])
    print(f"{y}: tick {n} ย้อนเวลา {back} · นาที {len(A)} แท่ง M1 {len(t)} พบ tick {hit.sum()} · bid open ไม่ตรง {(do > .0051).sum()} high ไม่ตรง {(dh > .0051).sum()} · (ask high − bid high)/spread เฉลี่ย: มัธยฐาน {np.median(r):.2f} p95 {np.percentile(r, 95):.2f} p99 {np.percentile(r, 99):.2f}", flush=True)
