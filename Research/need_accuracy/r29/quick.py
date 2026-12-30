#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quick — ทางลัดของการเดินระบบรวมที่ให้ผลเท่าเดิมทุกค่า (r29_false_find_plan.md §8.12) · ใช้ใน process ลูกของ ga1_open.together เท่านั้น
สามอย่าง: จำ psd และ independent ต่อเมทริกซ์ความซ้ำ · สถานะถือไม้รายนาทีของช่องสร้างครั้งเดียวแล้วทุก process อ่านไฟล์เดียวกัน · ค้นนาทีของช่องโดยไม่แปลงชนิดทั้งแถว
ห้าม import ไฟล์นี้จาก run29.py หรือไฟล์ที่มันเรียก: ต้องอยู่นอกลายนิ้วมือของด่าน false_find.py · usage: quick.py --selftest"""
import mmap, os, pickle, shutil, sys, tempfile
import numpy as np, core, run29, voices
KEEP, MOST, FILES = 100_000, 1500, 4096                                                                      # เมทริกซ์ที่จำ · ช่องที่เปิดไว้ (เท่ากับ run29.Overlap) · ไฟล์ที่ process นี้เปิดได้
SPAN = 2 * run29.DAY                                                                                         # ขนาดการแบ่งงานของ run29.system ไม่เปลี่ยนผล
key = lambda R: tuple(map(tuple, R))                                                                         # แยกไว้ให้ชุดทดสอบใส่โค้ดผิด
name = lambda c, v: f"{c}_{v}"


class Keys(np.ndarray):
    """แถวเดิม ไม่คัดลอก · แปลงคีย์เป็นชนิดของแถว แทนที่ numpy จะแปลงทั้งแถวเป็นชนิดของคีย์ทุกครั้งที่ค้น"""
    used = [0]
    def searchsorted(self, v, side="left", sorter=None):
        k = np.asarray(v); q = k.astype(self.dtype); assert (q == k).all(); self.used[0] += 1; return np.ndarray.searchsorted(self, q, side, sorter)


class Quick:
    """on(True) = ทางลัด · on(False) = โค้ดเดิมที่จดไว้ตอนสร้าง · เรียกก่อนทุกงาน เพราะ process ลูกหนึ่งตัวรับหลายงาน · used() = จำนวนครั้งที่ใช้ทางลัดตั้งแต่ on ล่าสุด"""
    def __init__(self, home, C):
        self.d = tempfile.mkdtemp(prefix="walks_hold_", dir=home); self.plain = core.combine, run29.Overlap.pos, run29.SPAN; self.memo, self.n = {}, [0, 0]; self.C = [dict(c, dec=c["dec"].view(Keys)) for c in C]
    def on(self, fast):
        self.n[:] = 0, 0; Keys.used[0] = 0; q = self
        core.combine, run29.Overlap.pos, run29.SPAN = (self.combine, lambda over, c, v: q.pos(over, c, v), SPAN) if fast else self.plain
        if fast and os.name == "posix":
            import resource; low, high = resource.getrlimit(resource.RLIMIT_NOFILE)
            if low < FILES: resource.setrlimit(resource.RLIMIT_NOFILE, (FILES, high))                        # หนึ่งไฟล์ต่อช่องที่เปิดไว้ · เพดานของ process นี้เท่านั้น
    def used(self): return self.n[0], self.n[1], Keys.used[0]
    def combine(self, v, R):
        """voices.combine เดิม แต่ psd และ independent ของเมทริกซ์เดิมคิดครั้งเดียว"""
        v = np.asarray(v, float); assert (v >= 0).all() and np.isfinite(v).all(); self.n[0] += 1
        if len(v) == 1: return v[0] + 0.                                                                     # เสียงเดียว: psd = 1 และ independent = 1 พอดี
        k = key(R)
        if k not in self.memo:
            if len(self.memo) >= KEEP: self.memo.clear()
            self.memo[k] = voices.psd(R), {}
        P, seen = self.memo[k]; lv = np.unique(np.r_[0., v]); s = 0.
        for lo, hi in zip(lv, lv[1:]):
            i = np.flatnonzero(v > lo); b = i.tobytes()
            if b not in seen: seen[b] = voices.independent(P[np.ix_(i, i)])
            s += (hi - lo) * seen[b]
        return s
    def pos(self, over, c, v):
        """run29.Overlap.pos เดิม แต่ผลอยู่ในไฟล์ที่ทุก process ใช้ร่วม"""
        k = c, v; self.n[1] += 1
        if k in over.hold: return over.hold[k]
        p = os.path.join(self.d, name(c, v))
        if not os.path.exists(p): save(p, self.plain[1](over, c, v)); over.hold.pop(k)                       # สอง process สร้างช่องเดียวกันพร้อมกันได้: ผลเท่ากัน และชื่อไฟล์ระหว่างเขียนไม่ซ้ำ
        while len(over.hold) >= MOST: over.hold.pop(next(iter(over.hold)))
        over.hold[k] = load(p); return over.hold[k]
    def close(self): self.on(False); shutil.rmtree(self.d, True)


def save(p, A):
    """ตารางหลายชุดในไฟล์เดียว · แปดไบต์แรก = ความยาวของหัวไฟล์ · แต่ละชุดเริ่มที่หลักของ 64 ไบต์"""
    at, head = 0, []
    for a in A: head.append((a.dtype.str, a.shape, at)); at += -(-a.nbytes // 64) * 64
    h = pickle.dumps((head, at)); first = -(-(8 + len(h)) // 64) * 64; part = f"{p}.{os.getpid()}.part"
    with open(part, "wb") as f:
        f.write(len(h).to_bytes(8, "little") + h)
        for a, (_, _, x) in zip(A, head): f.seek(first + x); f.write(np.ascontiguousarray(a).tobytes())
        f.truncate(first + at)
    os.replace(part, p)


def load(p):
    with open(p, "rb") as f: m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    n = int.from_bytes(m[:8], "little"); head, size = pickle.loads(m[8:8 + n]); first = -(-(8 + n) // 64) * 64; assert len(m) == first + size, p
    return tuple(np.frombuffer(m, np.dtype(t), int(np.prod(s)), first + x).reshape(s) for t, s, x in head)


def selftest():
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n, flush=True), bad.extend([] if c else [n])); g = np.random.default_rng(5); same = lambda a, b: a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()
    with tempfile.TemporaryDirectory(dir=os.getcwd()) as T:
        A = tuple(g.integers(0, 99, n).astype(t) for n, t in ((800, np.uint8), (800, np.uint8), (0, np.int64), (7, np.int32), (1, np.int64))); p = os.path.join(T, "x"); save(p, A); B = load(p); ok("ไฟล์คืนค่า ชนิด และขนาดเดิม แถวว่างก็ได้", all(map(same, A, B)) and os.listdir(T) == ["x"]); ok("แก้ค่าที่อ่านมาไม่ได้ และผลของ & แก้ได้", not B[0].flags.writeable and (B[0] & B[1]).flags.writeable)
        d = np.sort(g.integers(2e7, 3e7, 5000)).astype(np.int32); K = [np.sort(g.integers(19_000_000, 31_000_000, 2)) for _ in range(3000)]; ok("ค้นได้ตำแหน่งเดิม", all((np.searchsorted(d.view(Keys), tuple(k.tolist())) == np.searchsorted(d, k)).all() for k in K)); ok("ต่อแถวแล้วกลับเป็นแถวธรรมดา", type(np.concatenate([d.view(Keys)[2:9]])) is np.ndarray)
        try: np.searchsorted(d.view(Keys), 1 << 40); ok("คีย์เกินชนิดต้องหยุด", False)
        except AssertionError: ok("คีย์เกินชนิดต้องหยุด", True)
        first = core.combine, run29.Overlap.pos, run29.SPAN; q = Quick(T, [dict(dec=d)]); n = wrong = 0; M = []
        for _ in range(400): k = int(g.integers(1, 9)); R = np.where(g.random((k, k)) < .3, 1., g.random((k, k))) * (g.random((k, k)) < .8); R = np.maximum(R, R.T); np.fill_diagonal(R, 1.); M.append(R.tolist())
        q.on(True); now = core.combine
        for _ in range(8000): R = M[int(g.integers(0, 400))]; v = np.where(g.random(len(R)) < .2, 0., np.round(g.exponential(1, len(R)), int(g.integers(0, 6)))); a, b = first[0](v, R), now(v, R); wrong += repr(float(a)) != repr(float(b)); n += len(v) > 1
        ok(f"รวมเสียงเท่าเดิมทุกบิต {n} ครั้งที่มีหลายเสียง ต่าง {wrong} · จำ {len(q.memo)} เมทริกซ์", not wrong and n > 5000); ok("นับการใช้ทางลัด", q.used()[0] == 8000); q.on(False); ok("งานถัดไปกลับเป็นโค้ดเดิม และนับจากศูนย์", (core.combine, run29.Overlap.pos, run29.SPAN) == first and q.used() == (0, 0, 0)); q.on(True); q.close(); ok("จบแล้วคืนของเดิมและลบโฟลเดอร์", (core.combine, run29.Overlap.pos, run29.SPAN) == first and not os.path.exists(q.d))
    print("QUICK", "FAIL" if bad else "PASS", bad or ""); return 1 if bad else 0


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: sys.exit(selftest())
