#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apart — แยกงานไปเดินใน process ลูกแบบ fork โดยไม่ส่ง signal ให้ process ใด (r29_false_find_plan.md §8.9) · ลูกกับแม่คุยกันด้วยไฟล์ในโฟลเดอร์ชั่วคราวเท่านั้น
ไม่ใช้ ProcessPoolExecutor และ multiprocessing.Pool เพราะทั้งสองส่ง signal หยุดลูกที่ยังอยู่เมื่อลูกตัวหนึ่งตาย หรือเมื่อออกจาก with
ห้าม import ไฟล์นี้จาก run29.py หรือไฟล์ที่มันเรียก: ไฟล์นี้ต้องอยู่นอกลายนิ้วมือของด่าน false_find.py · usage: apart.py --selftest (ไล่ทุกจุดที่ลูกหรือแม่ล้มได้)"""
import gc, os, pickle, shutil, sys, tempfile, time
HOME = None                                                                                                  # โฟลเดอร์ของไฟล์ชั่วคราว · None = โฟลเดอร์ที่รัน


def _here():
    if os.path.exists("stop"): raise SystemExit("หยุดตามไฟล์ stop")


class Walks:
    """with Walks(งาน, work, n) as W: W.get(k) → work(งาน[k]) · แต่ละรอบเรียกได้ครั้งเดียว และต้องเรียกครบเมื่อจบปกติ
    owner = โมดูลที่มี stop_here ซึ่ง work เรียกระหว่างเดิน: ในลูกถูกแทนด้วยตัวที่ดูแม่และไฟล์สั่งหยุดด้วย
    ลูกล้ม = RuntimeError ที่ get หรือตอนจบ · ไฟล์ stop ในโฟลเดอร์ที่รัน = SystemExit เหมือนโปรแกรมที่ไม่แยก process"""
    def __init__(self, jobs, work, n, owner=None, home=None):
        from multiprocessing import get_context
        self.jobs, self.work, self.owner, self.here, self.taken, self.P = jobs, work, owner, getattr(owner, "stop_here", _here), set(), []; self.parent = os.getpid(); self.d = tempfile.mkdtemp(prefix="walks_", dir=home or HOME or os.getcwd()); fork = get_context("fork")
        gc.collect(); gc.freeze()                                                                            # การเก็บขยะของแม่และลูกจะไม่เขียนหน้าที่ใช้ร่วมกัน
        try:
            for _ in range(max(1, min(n, len(jobs)))): p = fork.Process(target=self._child, daemon=False); p.start(); self.P.append(p)
        except BaseException: self.close(); raise
    def _p(self, k): return os.path.join(self.d, str(k))
    def _at(self, point, k): pass                                                                            # จุดที่ชุดทดสอบใส่ความล้มเหลว
    def _stop(self):
        self.here()
        if os.path.exists(self._p("stop")) or os.getppid() != self.parent: raise SystemExit("แม่สั่งหยุดหรือไม่อยู่แล้ว")
    def _child(self):
        if self.owner is not None: self.owner.stop_here = self._stop
        for k, j in enumerate(self.jobs):
            try: self._stop()                                                                                # ยังไม่ได้จองงาน จึงจบปกติ: แม่ดูไฟล์ stop เอง และแม่ที่ปิดงานหลังได้ผลครบจะไม่เห็นว่าลูกล้ม
            except SystemExit: return
            self._at("ก่อนจอง", k)
            try: os.close(os.open(self._p(f"{k}.mine"), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            except FileExistsError: continue
            self._at("หลังจอง", k)
            try: r = self.work(j)
            except BaseException as e:
                with open(self._p(f"{k}.bad"), "w", encoding="utf-8") as f: f.write(f"{type(e).__name__}: {e}")
                raise
            self._at("หลังเดิน", k)
            with open(self._p(f"{k}.part"), "wb") as f: b = pickle.dumps(r, 5); f.write(b[:len(b) // 2]); self._at("ระหว่างเขียน", k); f.write(b[len(b) // 2:])
            os.replace(self._p(f"{k}.part"), self._p(f"{k}.done")); self._at("หลังเขียน", k); del r, b
    def _bad(self):
        x = [p.exitcode for p in self.P if p.exitcode not in (None, 0)]
        if not x: return ""
        said = [f"รอบ {self.jobs[int(f[:-4])]!r:.120} {open(self._p(f), encoding='utf-8').read()[:300]}" for f in sorted(os.listdir(self.d)) if f.endswith(".bad")] if os.path.isdir(self.d) else []; return f"process ลูกล้ม exit {x} {' · '.join(said)}"
    def get(self, k):
        assert k not in self.taken, k; wait = .002
        while True:
            self.here(); over = all(p.exitcode is not None for p in self.P); bad = self._bad()               # อ่านสถานะลูกก่อนดูไฟล์ผล: ลูกที่เขียนเสร็จแล้วจบจึงไม่ถูกมองว่าไม่มีผล
            if bad: raise RuntimeError(bad)
            if os.path.exists(self._p(f"{k}.done")):
                with open(self._p(f"{k}.done"), "rb") as f: r = pickle.load(f)
                os.remove(self._p(f"{k}.done")); self.taken.add(k); return r
            if over: raise RuntimeError(f"ไม่มีผลของรอบ {self.jobs[k]!r:.120}")
            time.sleep(wait); wait = min(wait * 2, .2)
    def close(self):
        """สั่งลูกให้หยุดเองแล้วรอจนหมด → ข้อความความล้มเหลว ("" = ไม่มี)"""
        open(self._p("stop"), "w").close(); [p.join() for p in self.P]; bad = self._bad(); shutil.rmtree(self.d, True); gc.unfreeze(); return bad
    def __enter__(self): return self
    def __exit__(self, kind, *_):
        bad = self.close()
        if kind is None and bad: raise RuntimeError(bad)
        if kind is None and len(self.taken) != len(self.jobs): raise RuntimeError(f"เตรียมไว้ {len(self.jobs)} รอบ ถูกเรียก {len(self.taken)} รอบ")


class Pool:
    """แทน Pool เดิมเฉพาะ map · ทุกครั้งที่เรียกแยกลูกใหม่ จึงไม่ต้องส่งข้อมูลให้ลูก"""
    def __init__(self, n): self.n = n
    def __enter__(self): return self
    def __exit__(self, *_): pass
    def map(self, fn, items, chunksize=1):
        x = list(items); Z = [x[i:i + chunksize] for i in range(0, len(x), chunksize)]
        if not Z: return []
        with Walks(Z, lambda z: [fn(y) for y in z], self.n) as W: return [y for k in range(len(Z)) for y in W.get(k)]


def private():
    """หน่วยความจำที่ process นี้ไม่ได้ใช้ร่วมกับใคร เป็น MB"""
    try: return sum(int(x.split()[1]) for x in open("/proc/self/smaps_rollup") if x.startswith("Private_")) // 1024
    except OSError: return -1


POINTS = ("ก่อนจอง", "หลังจอง", "ระหว่างเดิน", "หลังเดิน", "ระหว่างเขียน", "หลังเขียน")


def selftest():
    """ไล่ จุดที่ล้ม × รอบ × จำนวนลูก × แม่กำลังรอหรือล้มก่อน: แม่ต้องจบด้วยข้อผิดพลาดที่ถูกชนิด ลูกหมดทุกตัวโดยไม่มีตัวใดจบด้วย signal ไม่มีผลผิดรอบ และโฟลเดอร์ชั่วคราวหายไป"""
    bad, seen = [], 0; ok = lambda n, c: (None if c else print("FAIL", n, flush=True), bad.extend([] if c else [n])); N = 5; J = [("งาน", k) for k in range(N)]; top = tempfile.mkdtemp(prefix="apart_", dir=os.getcwd()); back = os.getcwd(); os.chdir(top)
    class Faulty(Walks):
        point = at = None
        def _at(self, point, k): os._exit(9) if (point, k) == (self.point, self.at) else None
    def run(point, at, n, parent, fault="exit"):
        """→ (ชนิดข้อผิดพลาด, ผลที่ได้, ตัว Walks)"""
        def work(j):
            time.sleep(.004)
            if point == "ระหว่างเดิน" and j[1] == at:
                if fault == "exit": os._exit(9)
                if fault == "raise": raise ValueError("ตั้งใจ")
                if fault == "stop": open("stop", "w").close()
            return j[1] * 11
        Faulty.point, Faulty.at = point, at; got = {}; W = None
        try:
            with Faulty(J, work, n) as W:
                for k in range(N):
                    if parent == "ล้มก่อน" and k == 2: raise KeyError("แม่ล้ม")
                    got[k] = W.get(k)
        except (Exception, SystemExit) as e: return e, got, W
        return None, got, W
    def clean(name, got, W): ok(f"{name}: ผลผิดรอบ", all(v == 11 * k for k, v in got.items())); ok(f"{name}: ลูกยังอยู่หรือจบด้วย signal {[p.exitcode for p in W.P]}", all(p.exitcode is not None and p.exitcode >= 0 for p in W.P)); ok(f"{name}: โฟลเดอร์ชั่วคราวยังอยู่", not os.path.exists(W.d))
    try:
        for n in (1, 2, 4, 9):
            e, got, W = run(None, None, n, "รอ"); ok(f"ไม่มีอะไรล้ม ลูก {n}: {e!r}", e is None and len(got) == N and len(W.P) == min(n, N)); clean(f"ปกติ {n}", got, W); seen += 1
        for point in POINTS:
            for at in (0, 2, N - 1):
                for n in (1, 3):
                    for parent in ("รอ", "ล้มก่อน"):
                        name = f"{point} รอบ {at} ลูก {n} แม่{parent}"; e, got, W = run(point, at, n, parent); want = (RuntimeError, KeyError) if parent == "ล้มก่อน" else RuntimeError; ok(f"{name}: {e!r}", isinstance(e, want) and (type(e) is not RuntimeError or "9" in str(e))); clean(name, got, W); seen += 1
        for at in (0, N - 1): e, got, W = run("ระหว่างเดิน", at, 2, "รอ", "raise"); ok(f"ข้อผิดพลาดใน work รอบ {at}: {e!r}", type(e) is RuntimeError and "ValueError: ตั้งใจ" in str(e)); clean(f"raise {at}", got, W); seen += 1
        for n in (1, 3): e, got, W = run("ระหว่างเดิน", 1, n, "รอ", "stop"); os.remove("stop"); ok(f"ไฟล์ stop ลูก {n}: {e!r}", type(e) is SystemExit and "stop" in str(e)); clean(f"stop {n}", got, W); seen += 1
        try:
            with Walks(J, lambda j: j, 2) as W: W.get(0)
            ok("เรียกไม่ครบต้องหยุด", False)
        except RuntimeError as e: ok(f"เรียกไม่ครบ: {e}", "ถูกเรียก 1" in str(e))
        class Few(Walks):
            def _child(self): return
        try:
            with Few(J, lambda j: j, 2) as W: W.get(0)
            ok("ลูกจบโดยไม่มีผลต้องหยุด", False)
        except RuntimeError as e: ok(f"ไม่มีผล: {e}", "ไม่มีผลของรอบ" in str(e))
        # แม่หายไปกลางทาง: ลูกต้องหยุดเองก่อนรอบถัดไป ทั้งแบบที่ work ถาม stop_here เองและไม่ถาม
        from multiprocessing import get_context
        for ask in (False, True):
            note = os.path.join(top, f"pids_{ask}"); owner = type("Owner", (), {"stop_here": staticmethod(_here)})
            def gone():
                def work(j):
                    for _ in range(40):
                        time.sleep(.02)
                        if ask: owner.stop_here()
                    open(os.path.join(top, f"ran_{ask}_{j[1]}"), "w").close(); return 0
                W = Walks(J * 4, work, 2, owner); open(note, "w").write(" ".join(str(p.pid) for p in W.P)); time.sleep(.2); os._exit(0)
            p = get_context("fork").Process(target=gone); p.start(); p.join(); pids = open(note).read().split(); end = time.time() + 10; live = lambda q: os.path.exists(f"/proc/{q}") and "\nState:\tZ" not in open(f"/proc/{q}/status").read()
            while time.time() < end and any(map(live, pids)): time.sleep(.05)
            n = len([f for f in os.listdir(top) if f.startswith(f"ran_{ask}")]); ok(f"แม่หาย ask={ask}: ลูกยังอยู่ หรือเดินต่อ {n} รอบ", not any(map(live, pids)) and n <= (0 if ask else 2)); seen += 1
        with Pool(3) as P: ok("Pool.map ต้องเรียงตามเดิม", P.map(lambda x: x * x, range(23), chunksize=5) == [x * x for x in range(23)] and P.map(str, []) == [])
    finally: os.chdir(back); shutil.rmtree(top, True)
    print("APART", "FAIL" if bad else "PASS", seen, "ลำดับ", bad[:5] or ""); return 1 if bad else 0


if __name__ == "__main__" and sys.argv[1:] == ["--selftest"]: sys.exit(selftest())
