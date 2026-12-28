#!/usr/bin/env python3
"""v_read.py - V for the flipping-slope question (M14 J), from the printed MA-1 result only. No prices, no layer1.npz.
V = mean over the eight 20% cells (states A B C F, high and low, window 60, hold 15) of N x se^2, se = printed interval width / 2 / 3.45. Rule frozen in v_rule.md. Definition identical to t3/j_v.py.
usage: v_read.py selftest | read <ma1_test.out>"""
import hashlib, re, sys
import numpy as np
RX = re.compile(r"(ค .+? ถือ \d+) · (\d+) ไม้ · แกว่ง ([\d.]+) bp.*?· g ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]")
def cells(lines):
    C = {}
    for l in lines:
        m = RX.match(l)
        if m and m[1][2] in "ABCF" and "20%" in m[1] and m[1].endswith("หน้าต่าง 60 ถือ 15"): assert m[1] not in C, m[1]; C[m[1]] = int(m[2])*((float(m[6])-float(m[5]))/2/3.45)**2
    assert len(C) == 8, (len(C), list(C)); return C
def verdict(v): return "closed for r >= 0.12, 0.104-0.12 unlikely (all-day slope only)" if v < 1.035 else "closed for r >= 0.156 only (all-day slope only)" if v < 1.128 else "cannot say"
if sys.argv[1] == "selftest":
    rng = np.random.default_rng(5); names = [f"ค {k} รูป {s} 20% หน้าต่าง 60 ถือ 15" for k in "ABCF" for s in ("มาก", "น้อย")]
    def fake(v, extra=()): return [f"{n} · {N} ไม้ · แกว่ง 9.9 bp · เส้นรอด 0.2 · g {g:+.3f} [{g-3.45*(v/N)**.5:+.3f}, {g+3.45*(v/N)**.5:+.3f}] p 0.5" for n, N, g in zip(names, rng.integers(9000, 16000, 8), rng.normal(0, .01, 8))]+list(extra)
    for v in (1., 1.08, 1.2): x = np.array([np.mean(list(cells(fake(v)).values())) for _ in range(300)]); print(f"true V {v}: read mean {x.mean():.4f} sd {x.std():.4f}"); assert abs(x.mean()-v) < .004
    cells(fake(1., [fake(1.)[0].replace("20%", "2%"), fake(1.)[0].replace("หน้าต่าง 60", "หน้าต่าง 15"), fake(1.)[0].replace("ค A", "ค D")]))
    for bad in (fake(1.)[:7], fake(1.)+fake(1.)[:1]):
        try: cells(bad); raise SystemExit("selftest FAIL: bad input accepted")
        except AssertionError: pass
    assert [verdict(x)[:21] for x in (1.0349, 1.035, 1.1279, 1.128)] == ["closed for r >= 0.12,", "closed for r >= 0.156", "closed for r >= 0.156", "cannot say"]; print("selftest PASS")
elif sys.argv[1] == "read":
    raw = open(sys.argv[2], "rb").read(); assert hashlib.sha256(raw).hexdigest() == "56a84c88336b6c29a59c52ec20358647afcd1bb04195f8268f92a70ff98588df", "not the saved MA-1 result"; assert "ค่าวิกฤต 3.45" in raw.decode("utf-8")
    C = cells(open(sys.argv[2], encoding="utf-8")); [print(f"  {k}: {v:.3f}") for k, v in C.items()]; v = np.mean(list(C.values())); print(f"V {v:.3f} -> {verdict(v)}")
else: raise SystemExit(__doc__)
