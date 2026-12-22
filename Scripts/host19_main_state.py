# -*- coding: utf-8 -*-
"""host19_main_state — สถานะของ test ที่ main (card AD-4 :144 E-12) · ที่เดียวของ: ลำดับ phase + rc (ad4_card.mode_main) · may_spawn/judge ของ MAIN (host19_state)
CLAUDE.md class-fix (จ): กติกาเป็น predicate ในไฟล์นี้ · ตรวจทุกลำดับเหตุการณ์ด้วย host19_main_enum.py · ห้ามเขียนกติกาซ้ำที่อื่น
SoR ของตัวตน = record 4 ชนิดใต้ <dir ของตัวตน> (นอก run_<x>/ → run dir ใหม่เห็นประวัติเดิม):
  start.<n>.json   = marker real_observed ของ attempt ที่ n ใน phase-1 (เขียนก่อน S1 real ตัวแรก) · มี ≥ 1 ไฟล์ = charge 1 ครั้งของตัวตน
  crash.<n>.json   = exception ของ attempt ที่ n {kind, infra}
  completion.json  = ผลทั้งหมด (จบ run) · มีแล้ว = ผลยืน · p · verdict · readout ทุกตัวคำนวณใน compute() แล้ว · script รายงานแยก (นอก CLOSURE_FILES) จัดรูปเท่านั้น และต้องปฏิเสธถ้า accept ≠ PASS และไม่มีบันทึกคำตัดสินของวิน
  void.json        = คำตัดสิน (a) ครั้งแรก · ถาวร: แก้กติกาทีหลังไม่เปิด test กลับ · ยังไม่ทันเขียน = คำนวณจาก start/crash ได้ผลเดียวกัน
start เก็บ run_id · run_dir · sha ของไฟล์นี้ (rules) → judge ตรวจที่มาของผลได้ (main_issues)
ไม่อยู่ใน CLOSURE_FILES โดยตั้งใจ: แก้กติกาสถานะต้องไม่เปลี่ยนตัวตนของ test ที่แตะ real แล้ว · อยู่ใน HOST_FILES (host_sha ครอบ)
"""
import os, re, glob, hashlib

MAX_STARTS = 4                                                              # card :144 "infra rerun ≤ 3 ครั้งต่อตัวตน เกินนั้น = (a)" = 1 + 3
RC_OK, RC_PHASE0, RC_RERUN, RC_VOID = 0, 70, 71, 72
INFRA_EXC = (MemoryError, KeyboardInterrupt, OSError)                       # card :144 · นอกชุดนี้ = (a)
DEADLINE_CAUSES = ("deadline-wall", "deadline-stall")
COMPLETION_LINE = "[main] completion record"                                # บรรทัดที่ classify_attempt ใช้คู่กับ rc 0
A_LINE, INFRA_LINE = "[main] exception นอกชุด infra (a):", "[main] exception infra:"


class RecordError(Exception):
    """record ของตัวตนขัดกันเอง/อ่านไม่ได้ → phase-0 fail (rc 70) · รายงานวิน"""


# ---------------------------------------------------------------- ตัวตน (record) → สถานะ
def rules_sha():
    with open(os.path.abspath(__file__), "rb") as f: return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def check_rec(rec):
    s, c, done = rec["starts"], rec["crashes"], rec["completion"]
    if done is not None and rec["void"] is not None: raise RecordError("มีทั้ง completion และ void")
    if sorted(s) != list(range(1, len(s) + 1)): raise RecordError(f"start ไม่ต่อเนื่อง {sorted(s)}")
    if not set(c) <= set(s): raise RecordError("crash ที่ไม่มี start")
    if done is not None and (done["n"] != len(s) or done["n"] in c): raise RecordError("completion ไม่ใช่ของ start ตัวท้าย หรือมี crash ของ n เดียวกัน")


def main_state(rec):
    """→ ("OPEN" | "DONE" | "VOID", เหตุ) · เรียกเมื่อไม่มี attempt กำลังรัน (global lock) → start ที่ไม่มี crash/completion = ถูกตัด = infra (card :144)"""
    check_rec(rec)
    if rec["completion"] is not None: return "DONE", f"completion ของ attempt {rec['completion']['n']}"
    if rec["void"] is not None: return "VOID", rec["void"]["why"]
    seen = set()
    for n in sorted(rec["crashes"]):
        kind, infra = rec["crashes"][n]["kind"], rec["crashes"][n]["infra"]
        if not infra: return "VOID", f"(a) exception {kind} นอกชุด infra ที่ attempt {n}"
        if kind in seen and kind != "KeyboardInterrupt": return "VOID", f"(a) stop rule: {kind} ซ้ำใน phase-1 ที่ attempt {n}"
        seen.add(kind)
    if len(rec["starts"]) >= MAX_STARTS: return "VOID", f"(a) infra ครบ {MAX_STARTS} attempt"
    return "OPEN", f"phase-1 เริ่มแล้ว {len(rec['starts'])} ครั้ง"


def charged(rec): return len(rec["starts"]) > 0


def root_exc(e):
    """ชนิดของ exception = ราก __context__ ของสาย (card :144)"""
    seen = set()
    while e.__context__ is not None and id(e) not in seen:
        seen.add(id(e)); e = e.__context__
    return e


def main_drive(open_store, check, run, compute, emit):
    """ลำดับทั้งหมดของ mode_main → rc · run = {"run_id", "run_dir", "rules"} · emit(str) รับเฉพาะข้อความที่ไม่มีค่าจาก real
    open_store() = โหลด + คำนวณตัวตน (phase-0) → store · check() = gate ที่เหลือของ phase-0 (receipt · FROZEN_CERT · probe) รันเฉพาะเมื่อจะคำนวณจริง
    compute() = phase-1 → ผลที่ serialize ได้ · ไม่มีการสร้างรายงานที่นี่ · เรียกซ้ำหลัง DONE/VOID = ยืนยัน rc เดิม ไม่คำนวณ ไม่เขียน start"""
    try:
        store = open_store(); state, why = main_state(store.read())
        if state == "OPEN": check()
    except BaseException as e:
        _say(emit, f"[main] phase-0 ไม่ผ่าน: {type(root_exc(e)).__name__}"); return RC_PHASE0
    if state == "OPEN":
        n = None
        try:
            n = len(store.read()["starts"]) + 1
            store.start(n, run)
            store.complete(n, compute(), run)
        except BaseException as e:
            return _after_exc(store, n, root_exc(e), emit)
        state = "DONE"
    if state == "VOID":
        _keep_void(store, why); _say(emit, f"[main] VOID {why}"); return RC_VOID
    try: emit(COMPLETION_LINE); return RC_OK
    except BaseException: return RC_RERUN                                   # ผลยืน · รันซ้ำ = พิมพ์บรรทัดใหม่จาก record


def _keep_void(store, why):
    try:
        rec = store.read()
        if rec["void"] is None and rec["completion"] is None and rec["starts"]: store.void(why)
    except BaseException: pass                                              # main_state คำนวณ VOID เดิมได้จาก start/crash


def _after_exc(store, n, e, emit):
    """exception ระหว่าง start → completion · ตัดสินจาก record บนดิสก์ ไม่ใช่จากตำแหน่งใน code (การเขียนอาจสำเร็จแล้วค่อย raise)
    exception นอกชุด infra = (a) เสมอ แม้บันทึกไม่ได้ → rc 72 (record ไม่ตรง → judge ไม่ให้ PASS) · infra ที่บันทึกไม่ได้ = start ไม่มี crash = infra (card :144)"""
    if n is None: _say(emit, f"[main] phase-0 ไม่ผ่าน: {type(e).__name__}"); return RC_PHASE0
    infra = isinstance(e, INFRA_EXC); lost = RC_RERUN if infra else RC_VOID; a_why = f"(a) exception {type(e).__name__} นอกชุด infra ที่ attempt {n}"
    _say(emit, f"{INFRA_LINE if infra else A_LINE} {type(e).__name__} phase-1 attempt {n}")   # ก่อนแตะ store: ชนิดต้องอยู่ใน LOG แม้ record อ่าน/เขียนไม่ได้ (card :144)
    try:
        rec = store.read()
        if rec["completion"] is not None: _say(emit, "[main] completion มีแล้ว"); return RC_RERUN
        if n not in rec["starts"]: _say(emit, f"[main] phase-0 ไม่ผ่าน: {type(e).__name__}"); return RC_PHASE0
        try: store.crash(n, type(e).__name__, infra)
        except BaseException: pass
        state, why = main_state(store.read())
        if not infra and state != "VOID": why = a_why
        if state == "VOID" or not infra: _keep_void(store, why)
        _say(emit, f"[main] phase-1 {type(e).__name__} → {'VOID' if state == 'VOID' or not infra else state} {why}")
        return RC_VOID if state == "VOID" else lost
    except BaseException:
        if not infra: _keep_void(store, a_why)
        return lost


def _say(emit, msg):
    try: emit(msg)
    except BaseException: pass


# ---------------------------------------------------------------- run dir (attempt ของ MAIN) · may_spawn และ judge ใช้คู่นี้เท่านั้น
def main_class(rc, completion_line):
    """child-exit ของ MAIN → class · ≥ 128 = จบด้วย signal/native crash (card :144 = infra)"""
    if rc == RC_OK: return "OK" if completion_line else "INVALID"
    return {RC_PHASE0: "PHASE0", RC_RERUN: "INFRA", RC_VOID: "TERMINAL"}.get(rc, "CUT" if rc >= 128 else "INVALID")


def main_retryable(cls, cause):
    """attempt นี้ตามด้วย attempt ใหม่ใน run dir เดิมได้ · deadline = ค่าเดิมจะตัดซ้ำและกินโควตา infra → ต้อง run dir ใหม่ · INVALID = run dir ใช้ต่อไม่ได้"""
    return cls in ("PHASE0", "INFRA", "ABORT") or (cls == "CUT" and cause not in DEADLINE_CAUSES)


def main_can_spawn(hist):
    """may_spawn ของ MAIN · hist = [(cls, cause)] ของ MAIN ใน run dir ตาม seq"""
    return all(main_retryable(c, k) for c, k in hist)


def main_child(rc, lines):
    """class ของ child เองโดยไม่ดู viol/supervisor · rc None = ไม่มี rc (supervisor ตาย) · บรรทัด A_LINE = (a) แม้ไม่เห็น rc"""
    if rc == RC_VOID or any(l.startswith(A_LINE) for l in lines): return "TERMINAL"
    return None if rc is None else main_class(rc, any(l.startswith(COMPLETION_LINE) for l in lines))


def main_issues(rec, origins, rules):
    """ผลที่คำนวณจบแล้ว → (เหตุที่เป็นโมฆะ, เหตุที่ต้องเปิดเผย) · กำหนดก่อนแตะ real: ห้ามเลือกหลังเห็นผล (card :144)
    origins = {n: (class ของ attempt ที่เขียน start n ใน run dir ของมันเอง, B-part ของ run dir นั้นผ่าน judge, main_child)} · หา run dir/LOG ไม่ได้ = ไม่อยู่ใน origins
    rules = sha ของไฟล์นี้ใน run dir ที่ถูกตัดสิน (ไม่ใช่ใน repo ปัจจุบัน → judge ซ้ำบน archive ได้ผลเดิม)"""
    n = rec["completion"]["n"]; cls, b_ok, _ = origins.get(n, ("ไม่พบ", False, "ไม่พบ")); void, disc = [], []
    for k in sorted(set(rec["starts"]) - set(rec["crashes"]) - {n}):        # start ก่อนหน้าที่ไม่มี crash record
        ch = origins[k][2] if k in origins else "ไม่พบ"
        if ch == "TERMINAL": void.append(f"attempt {k} จบแบบ (a) แต่ record ไม่ได้บันทึก")
        elif ch not in ("INFRA", "CUT", "ABORT", None): disc.append(f"attempt {k} แตะ real แล้วจบโดยไม่มี crash record · child = {ch}")   # นอกนั้น = infra ตาม card
    if len({s["rules"] for s in rec["starts"].values()} | {rules}) > 1: disc.append("กติกาสถานะถูกแก้ระหว่างตัวตนนี้")
    if cls not in ("OK", "INFRA", "CUT", "ABORT"): disc.append(f"attempt {n} ที่คำนวณผล = {cls}")   # INFRA/CUT/ABORT ที่มี completion = คำนวณจบแล้วแต่ไม่ได้พิมพ์บรรทัด/ถูกตัด
    if not b_ok: disc.append(f"run dir ที่คำนวณผล (attempt {n}) B-part ไม่ผ่านหรือไม่พบ")
    return void, disc


def main_accept(hist, rec, origins, rules):
    """judge ของ MAIN → "PASS" | "VOID" (โมฆะ · ไม่มี claim) | "DISCLOSE" (จบแล้วแต่ที่มามีปัญหา → วินตัดสินก่อนเปิดผล · ห้ามคำนวณใหม่) | "INVALID"
    ตัวก่อนหน้าใช้ main_can_spawn เดียวกัน · ตัวท้ายต้องตรงกับ record"""
    if not hist or not main_can_spawn(hist[:-1]): return "INVALID"
    v = {("OK", "DONE"): "PASS", ("TERMINAL", "VOID"): "VOID"}.get((hist[-1][0], main_state(rec)[0]), "INVALID")
    if v != "PASS": return v
    void, disc = main_issues(rec, origins, rules)
    return "VOID" if void else "DISCLOSE" if disc else "PASS"


# ---------------------------------------------------------------- store บนดิสก์
class FileStore:
    """record ของตัวตนเดียว · write(path, obj) = host19_state.write_json_atomic · ident = dict ของตัวตน (closure_sha · SPEC_SHA · data_hash · tag)"""
    def __init__(self, d, ident, write, load):
        self.d, self.ident, self._w, self._l = d, ident, write, load
        os.makedirs(d, exist_ok=True)

    def _load(self, p):
        o = self._l(p)
        if o.get("ident") != self.ident: raise RecordError(f"{os.path.basename(p)}: ตัวตนไม่ตรง")
        return o

    def _numbered(self, name):
        out = {}
        for p in glob.glob(os.path.join(self.d, f"{name}.*.json")):
            m = re.fullmatch(name + r"\.(\d+)\.json", os.path.basename(p))
            if not m: raise RecordError(f"ชื่อ record แปลก {os.path.basename(p)}")
            out[int(m.group(1))] = self._load(p)
        return out

    def _one(self, name):
        p = os.path.join(self.d, name)
        return self._load(p) if os.path.exists(p) else None

    def read(self):
        return {"starts": self._numbered("start"), "crashes": self._numbered("crash"), "completion": self._one("completion.json"), "void": self._one("void.json")}

    def _new(self, name, obj):
        p = os.path.join(self.d, name)
        if os.path.exists(p): raise RecordError(f"{name} มีอยู่แล้ว")
        self._w(p, dict(obj, ident=self.ident))

    def start(self, n, run): self._new(f"start.{n}.json", dict(run, n=n))
    def crash(self, n, kind, infra): self._new(f"crash.{n}.json", {"n": n, "kind": kind, "infra": infra})
    def void(self, why): self._new("void.json", {"why": why})
    def complete(self, n, result, run): self._new("completion.json", dict(run, n=n, result=result))
