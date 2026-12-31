"""world43.py in <in.pkl> <ref.pkl> | world43.py refs <refs.pkl>: โลกที่สามของแผน 8.18 ให้เกิดทางที่โลก 41 และ 42 ไม่เคยเกิด
ช่วงขาดแท่ง 9 นาทีทุก 397 นาที (รอเกิน 5 นาที = ไม่มีราคา) · น้ำหนักสุ่มเดิม แต่ช่องคำสั่งรอได้ 1.5 ทั้งสองฝั่ง · นอกนั้นใช้ ref.py และ refs.py เดิมทุกบรรทัด · seed 43 แรง .15"""
import os, sys
sys.path[:0] = [os.getcwd()]; HERE = os.path.dirname(os.path.abspath(__file__))
import numpy as np, sig_bars
real = sig_bars.fake


def gaps(*a, **k):
    t, P, V, X = real(*a, **k); keep = t % 397 >= 9; return t[keep], P[:, keep], V[keep], X


def lift(C, rnd):
    rnd = rnd.copy(); rnd[[i for i, c in enumerate(C) if c["kind"] == "limit"]] = 1.5; return rnd


sig_bars.fake = gaps; what = sys.argv[1]; name, spot = {"in": ("ref.py", "keep = [{k: (np"), "refs": ("refs.py", "rows, G, M, H = U.table(w, C)")}[what]
s = open(os.path.join(HERE, name), encoding="utf-8").read().split("\nif sys.argv[1] ==")[0]; assert s.count(spot) == 1, name
D = dict(__name__="made", lift=lift); exec(compile(s.replace(spot, "rnd = lift(C, rnd); " + spot), name, "exec"), D); D["make"](43, .15, *sys.argv[2:])
