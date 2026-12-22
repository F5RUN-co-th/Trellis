# -*- coding: utf-8 -*-
"""host19_main_enum — ไล่ทุกลำดับเหตุการณ์ของ main บน code จริงของ host19_main_state แล้วตรวจ invariant
usage  PY -I -B host19_main_enum.py [--mutation [i/n]]   exit 0 PASS / 1 พบการละเมิด / 2 tool error (รวมเกิน BUDGET_S)
เหตุการณ์ 1 ครั้ง = การเรียก runner 1 ครั้ง = (เหตุใน child) × (จุดที่ถูกตัด) × (ป้ายที่ runner ให้) · run dir ใหม่ B-part ผ่าน/ไม่ผ่าน
ขอบเขต: ป้ายของ runner เป็นสมมติฐานของไฟล์นี้ (classify_attempt/may_spawn/judge จริง = ตรวจหลังต่อสาย ขั้น A-4)
I1 ไม่ค้าง: ทุกสถานะไปถึงการ accept ได้เมื่อเครื่องปกติ        I2 may_spawn(hist) ⟺ มี attempt ถัดไปที่ judge รับ
I3 start ≤ 4 · หลัง DONE/VOID ไม่คำนวณและไม่ต้องผ่าน check · ไม่คำนวณก่อน start/check · record ไม่ย้อนกลับ
I4 record = oracle ของ card :144 จากเหตุการณ์ที่ฉีด (ไม่ใช่จาก record) · ต่างได้เฉพาะเมื่อ (a) บันทึกไม่ได้และ main_child ของ attempt นั้น = TERMINAL (I6 บังคับ VOID)
I5 completion/void ไม่ถูกเขียนทับ                               I6 PASS/DISCLOSE ⇒ จบจริงและไม่เคยมี (a) · VOID ⇒ โมฆะจริง
I7 run dir ที่มี INVALID/deadline: spawn ต่อและ accept ต่อไม่ได้   I8 judge รับเฉพาะคู่ (OK,DONE) (TERMINAL,VOID)
I9 rc ตอนจบเองตรงกับ record และกับ exception ที่เกิด              I10 (a) มีชนิดใน LOG เสมอ · rc 72 ที่ไม่มีการเขียน/อ่านล้ม = void ลงดิสก์แล้ว · VOID ที่บันทึกแล้วคงอยู่แม้กติกาถูกผ่อน
I11 PASS ⇒ ผลมาจาก attempt ที่สะอาด ใน run dir ที่ B-part ผ่าน และกติกาไม่เปลี่ยน
FS  FileStore จริงให้ record เท่ากับ MemStore · JSON ขาด/ตัวตนผิด/ชื่อแปลก/record ขัดกัน → rc 70 ไม่คำนวณ"""
import sys, os, io, time, json, shutil, tempfile, importlib.util, itertools, collections
HERE = os.path.dirname(os.path.abspath(__file__))
BUDGET_S = 240                                                              # script ออกเอง (ไม่พึ่ง timeout ภายนอก ซึ่งส่ง signal)


def load(src=None):
    p = os.path.join(HERE, "host19_main_state.py")
    m = importlib.util.module_from_spec(importlib.util.spec_from_file_location("hms", p)); m.__file__ = p
    exec(compile(src if src is not None else io.open(p, encoding="utf-8").read(), p, "exec"), m.__dict__)
    return m


class RG12Collapse(Exception): pass
class _ArrayMemoryError(MemoryError): pass                                  # numpy raise subclass
class Found(Exception): pass


def raiser(kind):
    if kind == "Wrapped":                                                   # ราก ValueError ห่อด้วย OSError = (a)
        try: raise ValueError("x")
        except ValueError: raise OSError("y")
    if kind == "WrappedInfra":                                              # ราก MemoryError ห่อด้วย RuntimeError = infra
        try: raise MemoryError()
        except MemoryError: raise RuntimeError("y")
    raise {"MemoryError": MemoryError, "OSError": OSError, "KeyboardInterrupt": KeyboardInterrupt, "ValueError": ValueError,
           "RG12Collapse": RG12Collapse, "SystemExit": SystemExit, "_ArrayMemoryError": _ArrayMemoryError}[kind]()


ROOT_OF = {"Wrapped": "ValueError", "WrappedInfra": "MemoryError"}
CARD_INFRA = {"MemoryError", "KeyboardInterrupt", "OSError", "_ArrayMemoryError"}   # เขียนซ้ำโดยตั้งใจ: oracle แยกจาก code ที่ตรวจ
EXC = ["MemoryError", "OSError", "KeyboardInterrupt", "_ArrayMemoryError", "ValueError", "RG12Collapse", "SystemExit", "Wrapped", "WrappedInfra"]
# inner = (exception ของ compute | None, จุดล้มอื่น)
INNER = [(None, None)] + [(None, x) for x in ("open", "check", "emit", ("read", 1), ("read", 2))] + [(k, None) for k in EXC] \
    + [(None, ("write", ws, when)) for ws in (("start",), ("complete",), ("void",)) for when in ("before", "after")] \
    + [(k, ("write", ws, when)) for k in ("OSError", "ValueError") for ws in (("crash",), ("void",), ("crash", "void")) for when in ("before", "after")] \
    + [(k, ("read", i)) for k in ("OSError", "ValueError") for i in (3, 4, 5)]
CUTS = [None, 0, 1, 2, 3]                                                   # None = จบเอง · k = process หายหลังเขียน record สำเร็จ k ครั้ง
CUT_LABEL = [("CUT", "signal"), ("CUT", "deadline-wall"), ("CUT", "deadline-stall"), ("CUT", "leaf-missing"), ("CUT", "child-exit"), ("CUT", "reboot"),
             ("ABORT", "abort"), ("INFRA", "child-exit"), ("INVALID", "supervisor-died")]
TOKS = sorted(set(CUT_LABEL) | {(c, "child-exit") for c in ("OK", "TERMINAL", "PHASE0", "INFRA", "INVALID", "CUT")})
RUN = {"run_id": "r", "run_dir": "d", "rules": "R"}


class MemStore:
    """store ใน memory · ตัด = หลังเขียนครบ k ครั้งไม่มีผลบนดิสก์อีก · fail before/after replace ตามจุดที่ฉีด"""
    def __init__(s, disk, fault, cut): s.disk, s.fault, s.cut, s.writes, s.reads = disk, fault, cut, 0, 0

    def read(s):
        s.reads += 1
        if s.fault == ("read", s.reads): raise OSError("read")
        return {"starts": dict(s.disk["starts"]), "crashes": dict(s.disk["crashes"]), "completion": s.disk["completion"], "void": s.disk["void"]}

    def _w(s, what, fn):
        when = s.fault[2] if isinstance(s.fault, tuple) and s.fault[0] == "write" and what in s.fault[1] else None
        if when == "before": raise OSError("disk")
        if s.cut is None or s.writes < s.cut: fn()
        s.writes += 1
        if when == "after": raise OSError("fsync")

    def _once(s, k, v):
        if s.disk[k] is not None: raise SystemError("I5 เขียนทับ")
        s.disk[k] = v

    def start(s, n, run): s._w("start", lambda: s.disk["starts"].__setitem__(n, dict(run, n=n)))
    def crash(s, n, k, i): s._w("crash", lambda: s.disk["crashes"].__setitem__(n, {"kind": k, "infra": i}))
    def void(s, why): s._w("void", lambda: s._once("void", {"why": why}))
    def complete(s, n, res, run): s._w("complete", lambda: s._once("completion", dict(run, n=n, result=res)))


def thaw(r): return {"starts": {n: dict(RUN, n=n) for n in range(1, r[0] + 1)}, "crashes": {n: {"kind": k, "infra": i} for n, k, i in r[1]},
                     "completion": None if r[2] is None else dict(RUN, n=r[2], result="x"), "void": {"why": "w"} if r[3] else None}
def freeze(d): return (len(d["starts"]), tuple((n, c["kind"], c["infra"]) for n, c in sorted(d["crashes"].items())),
                       None if d["completion"] is None else d["completion"]["n"], d["void"] is not None)


def oracle(ghost):
    """card :144 จากเหตุการณ์จริงของ phase-1 ตามลำดับ: 'done' | ชนิดราก | 'cut' (หายโดยไม่มี crash record = infra)"""
    seen = set()
    for i, g in enumerate(ghost, 1):
        if g == "done": return "DONE"
        if g != "cut" and g not in CARD_INFRA: return "VOID"
        if g not in ("cut", "KeyboardInterrupt"):
            if g in seen: return "VOID"
            seen.add(g)
        if i == 4: return "VOID"
    return "OPEN"


def canon(ghost):
    """ยุบประวัติที่ oracle แยกไม่ออก (ทุกคำต่อท้าย): DONE/VOID ดูดกลืน · OPEN ขึ้นกับจำนวน + ชุดชนิดที่เคยเกิด (KeyboardInterrupt ≡ cut) · ตรวจกับ oracle ใน canon_ok"""
    o = oracle(ghost)
    return {"DONE": ("done",), "VOID": ("ValueError",)}.get(o) or tuple(sorted("cut" if g == "KeyboardInterrupt" else g for g in ghost))


def canon_ok():
    K = sorted(CARD_INFRA) + ["cut", "done", "ValueError"]; H = [h for L in range(4) for h in itertools.product(K, repeat=L)]
    return all(oracle(h + t) == oracle(canon(h) + t) for h in H for t in [()] + [(a,) for a in K] + [(a, b) for a in K for b in K])


def invoke(M, recf, inner, cut):
    """→ (record ใหม่, เหตุการณ์ phase-1 หรือ None, class หรือ None ถ้าถูกตัด, [การละเมิด])"""
    exc, fault = inner; disk = thaw(recf); before = M.main_state(thaw(recf))[0]; st = MemStore(disk, fault, cut); bad, lines, trace = [], [], []
    def open_store():
        if fault == "open": raise MemoryError()
        return st
    def check():
        trace.append("check")
        if before != "OPEN": bad.append(f"I3 check หลัง {before}")
        if fault == "check": raise ValueError("probe")
    def compute():
        if before != "OPEN": bad.append(f"I3 คำนวณหลัง {before}")
        if "check" not in trace: bad.append("I3 คำนวณก่อน check")
        if cut != 0 and len(disk["starts"]) != recf[0] + 1: bad.append("I3 คำนวณก่อน start")
        if exc: raiser(exc)
        return "x"
    def emit(m):
        if fault == "emit": raise BrokenPipeError()
        lines.append(m)
    try: rc = M.main_drive(open_store, check, RUN, compute, emit)
    except SystemError as x: bad.append(str(x)); rc = None
    child = None if cut is not None else (M.main_child(rc, lines), M.main_child(None, lines)); new = freeze(disk); g = None; kind = ROOT_OF.get(exc, exc) or "OSError"
    if new[0] > recf[0]:
        if new[2] is not None: g = "done"
        elif (cut is None or new[3]) and kind not in CARD_INFRA: g = kind   # จับ exception ได้แล้ว = (a) แม้บันทึกไม่ได้ · ถูกตัดหลัง void ลงดิสก์ = (a) เช่นกัน
        else: g = kind if len(new[1]) > len(recf[1]) else "cut"             # infra ที่ไม่มี crash record = infra ไม่ทราบชนิด (card)
    if new[0] < recf[0] or not set(recf[1]) <= set(new[1]) or (recf[2] is not None and new[2] != recf[2]) or (recf[3] and not new[3]): bad.append("I3 record ย้อนกลับ")
    cls = None
    if cut is None:
        cls = M.main_class(rc, any(l.startswith(M.COMPLETION_LINE) for l in lines)); after = M.main_state(thaw(new))[0]
        rf = isinstance(fault, tuple) and fault[0] == "read"
        if rc == 72 and not isinstance(fault, tuple) and not new[3]: bad.append("I10 rc 72 แต่ไม่มี void")
        if g not in (None, "done", "cut") and g not in CARD_INFRA and not any(l.startswith(M.A_LINE) and kind in l for l in lines): bad.append("I10 (a) ไม่มีชนิดใน LOG")
        if rc not in (0, 70, 71, 72) or (rc == 0 and after != "DONE") or (rc == 70 and new != recf) or (rc == 71 and after == "VOID" and not rf) \
                or (rc == 72 and after != "VOID" and not (g and g != "done" and g not in CARD_INFRA)) \
                or (g not in (None, "done", "cut") and g not in CARD_INFRA and rc != 72): bad.append(f"I9 rc={rc} record={after} inner={inner}")
    return new, g, (cls, child), bad


def explore(M, verbose=True, stop=False):
    errs = collections.Counter(); first = {}; t0 = time.monotonic(); memo = {}
    def bad(msg, ctx=""):
        k = msg.split(" ")[0]; errs[k] += 1; first.setdefault(k, f"{msg} @ {ctx}")
        if stop: raise Found(k)
    # judge/may_spawn บนทุก hist ≤ 3 × record × ที่มา · hist ย่อเหลือ attempt ท้าย (ตัวก่อนหน้าต้องรันซ้ำได้ทั้งหมด)
    recs = {"OPEN": thaw((1, (), None, False)), "DONE": thaw((1, (), 1, False)), "VOID": thaw((1, ((1, "ValueError", False),), None, True))}
    CLEAN = {1: ("OK", True, "OK")}; dead = lambda t: t[0] == "INVALID" or (t[0] == "CUT" and t[1].startswith("deadline"))
    for m in filestore(M): bad(m)
    if not canon_ok(): raise RuntimeError("canon ไม่ตรงกับ oracle")
    hists = [list(h) for L in range(4) for h in itertools.product(TOKS, repeat=L)]
    for h in hists:
        cs = M.main_can_spawn(h); acc = {k: M.main_accept(h, r, CLEAN, "R") for k, r in recs.items()}
        if h and M.main_can_spawn(h[:-1]) and (cs, acc) != (M.main_can_spawn(h[-1:]), {k: M.main_accept(h[-1:], r, CLEAN, "R") for k, r in recs.items()}): bad("Q ย่อ hist ผิด", h)
        if cs != any(M.main_accept(h + [t], r, CLEAN, "R") != "INVALID" for t in TOKS for r in recs.values()): bad("I2 may_spawn ≠ judge", h)
        if any(map(dead, h)) and (cs or set(acc.values()) != {"INVALID"}): bad("I7 ใช้ run dir ที่มี INVALID/deadline ต่อ", h)
        for k, v in acc.items():
            if v != "INVALID" and (h[-1][0], k, v) not in (("OK", "DONE", "PASS"), ("TERMINAL", "VOID", "VOID")): bad(f"I8 judge={v} record={k}", h)
    clean = lambda o: o[1] and o[0] in ("OK", "INFRA", "CUT", "ABORT")
    for cls in [t[0] for t in TOKS] + [None]:                               # ที่มาของผล · กติกาเปลี่ยน
        for b in (True, False):
            for rules in ("R", "R2"):
                o = {} if cls is None else {1: (cls, b, cls)}
                v = M.main_accept([("OK", "child-exit")], recs["DONE"], o, rules)
                if (v == "PASS") != (rules == "R" and cls is not None and clean((cls, b))) or v == "INVALID": bad(f"I11 {v} origin={cls} b={b} rules={rules}")
    if M.main_accept([("TERMINAL", "x")], recs["VOID"], {}, "R2") != "VOID": bad("I11 VOID ที่บันทึกแล้วต้องคง VOID")
    for ch, want in [("TERMINAL", "VOID"), (None, "PASS"), ("CUT", "PASS"), ("INFRA", "PASS"), ("ABORT", "PASS"), ("INVALID", "DISCLOSE"), ("ไม่พบ", "DISCLOSE")]:   # start ก่อนหน้าไม่มี crash record
        for prev in ("INVALID", "TERMINAL"):
            o = {2: ("OK", True, "OK")}
            if ch != "ไม่พบ": o[1] = (prev, True, ch)
            v = M.main_accept([("OK", "child-exit")], thaw((2, (), 2, False)), o, "R")
            if v != want: bad(f"I11 start ก่อนหน้า child={ch} → {v} ต้อง {want}")
    got = [M.main_class(139, False), M.main_class(134, False), M.main_class(137, True), M.main_class(0, False), M.main_class(1, False), M.main_class(0, True)]
    if got != ["CUT", "CUT", "CUT", "INVALID", "INVALID", "OK"]: bad(f"I9 main_class {got}")
    # state = (record, ghost, attempt ท้ายของ run dir หรือ None, B-part ของ run dir, ที่มาราย start: c สะอาด · d ไม่สะอาด · T จบ TERMINAL)
    init = ((0, (), None, False), (), None, True, ""); seen = {init}; todo = collections.deque([init]); healthy = {}; final = set(); n_ev = 0; verd = collections.Counter()
    relaxed = load(io.open(os.path.join(HERE, "host19_main_state.py"), encoding="utf-8").read().replace("MAX_STARTS = 4 ", "MAX_STARTS = 99 ").replace("if not infra: return", "if False: return"))
    ORG = {"c": ("CUT", True, "CUT"), "b": ("CUT", False, "CUT"), "d": ("INVALID", True, None), "T": ("INVALID", True, "TERMINAL")}
    sig = {}; rep = {t: sig.setdefault((M.main_can_spawn([t]), tuple(M.main_accept([t], r, CLEAN, "R") for r in recs.values())), t) for t in TOKS}   # ป้ายที่ can_spawn/accept แยกไม่ออก = ตัวแทนเดียว
    while todo:
        if time.monotonic() - t0 > BUDGET_S: raise RuntimeError(f"เกิน {BUDGET_S}s ที่ state {len(seen)}")
        s = todo.popleft(); recf, ghost, last, b, org = s; hist = [last] if last else []
        if recf not in memo:
            outs = {}
            for inner in INNER:
                for cut in CUTS:
                    n_ev += 1; new, g, (cls, child), vio = invoke(M, recf, inner, cut)
                    for m in vio: bad(m, (recf, inner, cut))
                    for lab, ch in ([((cls, "child-exit"), child[0]), (("INVALID", "child-exit"), child[0]), (("INVALID", "supervisor-died"), child[1])] if cut is None else [(x, None) for x in CUT_LABEL]):
                        e = (new, g, lab, ch == "TERMINAL"); outs[e] = outs.get(e, False) or (inner == (None, None) and cut is None and lab[0] == cls)
            if recf[3] and relaxed.main_state(thaw(recf))[0] != "VOID": bad("I10 VOID ถูกเปิดกลับ", recf)
            memo[recf] = outs
        rs, orc = M.main_state(thaw(recf))[0], oracle(ghost)
        if recf[0] > 4: bad("I3 start เกิน 4", s)
        if rs != orc and not any(c == "T" and i not in {x[0] for x in recf[1]} for i, c in enumerate(org, 1)): bad(f"I4 record={rs} card={orc}", s)
        v = M.main_accept(hist, thaw(recf), {i: ORG[c] for i, c in enumerate(org, 1)}, "R") if b else "INVALID"
        if v != "INVALID":
            final.add(s); verd[v] += 1
            if v == "PASS" and (orc != "DONE" or org[recf[2] - 1] != "c"): bad(f"I6 PASS card={orc} org={org}", s)
            if v == "DISCLOSE" and orc != "DONE": bad(f"I6 DISCLOSE card={orc} org={org}", s)
            if v == "VOID" and orc != "VOID": bad(f"I6 VOID card={orc}", s)
        nxt = {}
        if last: nxt[(recf, ghost, None, True, org)] = True; nxt[(recf, ghost, None, False, org)] = False
        if M.main_can_spawn(hist):
            for (new, g, lab, term), ok in memo[recf].items():
                o2 = org if g is None else org + ("T" if term else "d" if lab[0] == "INVALID" else "c" if b else "b")
                t = (new, ghost if g is None else canon(ghost + (g,)), rep[lab], b, o2); nxt[t] = nxt.get(t, False) or (ok and b)
        if not b and last is None: nxt[(recf, ghost, None, True, org)] = True
        healthy[s] = {t for t, ok in nxt.items() if ok}
        for t in nxt:
            if t not in seen: seen.add(t); todo.append(t)
    back = collections.defaultdict(list)                                    # I1: ถึง accept ด้วยเหตุการณ์ปกติเท่านั้น
    for s, ts in healthy.items():
        for t in ts: back[t].append(s)
    reach = set(final); q = collections.deque(final)
    while q:
        for s in back[q.popleft()]:
            if s not in reach: reach.add(s); q.append(s)
    for s in seen - reach: bad("I1 ค้าง", s)
    if verbose:
        print(f"[enum] state {len(seen)} · record {len(memo)} · การเรียก main_drive {n_ev} · hist {len(hists)} · accept {dict(verd)} · {time.monotonic() - t0:.1f}s")
        for k in ("Q", "I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8", "I9", "I10", "I11", "FS"): print(f"  {k}: {'OK' if not errs[k] else 'ละเมิด %d · %s' % (errs[k], first[k])}")
    return errs


def filestore(M):
    """FileStore จริง + write_json_atomic จริงของ host19_state ข้างไฟล์ (สำเนาใน probe) เทียบ MemStore"""
    sys.path.insert(0, HERE)
    import host19_state as S
    fsync, os.fsync = os.fsync, lambda fd: None                             # ความทนไฟดับของ fsync อยู่นอกขอบเขต test นี้ · fsync จริงทำให้ช้า ~90 s
    out = []; ident = {"closure_sha": "c", "tag": "t"}; top = tempfile.mkdtemp(prefix="trlrev.hms.", dir="/tmp")
    def drive(store, exc, calls):
        def comp():
            calls.append(1)
            if exc: raiser(exc)
            return {"p": 0.5}
        return M.main_drive(lambda: store, lambda: None, RUN, comp, lambda m: None)
    try:
        for i, seq in enumerate(x for L in (1, 2, 3, 4, 5) for x in itertools.product((None, "OSError", "KeyboardInterrupt", "ValueError"), repeat=L) if L < 4 or set(x) <= {"KeyboardInterrupt", None}):
            f = M.FileStore(os.path.join(top, str(i)), ident, S.write_json_atomic, S.read_json); m = MemStore(thaw((0, (), None, False)), None, None)
            for e in seq:
                a, b = drive(f, e, []), drive(m, e, [])
                if a != b or freeze(f.read()) != freeze(m.read()): out.append(f"FS ต่างจาก MemStore {seq}"); break
        def broken(name, setup, idn=ident):
            d = os.path.join(top, name); f = M.FileStore(d, ident, S.write_json_atomic, S.read_json); drive(f, "OSError", []); setup(d); calls = []
            rc = drive(M.FileStore(d, idn, S.write_json_atomic, S.read_json), None, calls)
            if rc != 70 or calls: out.append(f"FS {name}: rc={rc} คำนวณ {len(calls)}")
        put = lambda d, n, o: io.open(os.path.join(d, n), "w", encoding="utf-8").write(o if isinstance(o, str) else json.dumps(dict(o, ident=ident)))
        broken("truncated", lambda d: put(d, "start.1.json", '{"n": 1, "ru')); broken("ident", lambda d: None, {"closure_sha": "z", "tag": "t"})
        broken("name", lambda d: put(d, "start.x.json", {"n": 1})); broken("gap", lambda d: put(d, "start.3.json", {"n": 3}))
        broken("orphan-crash", lambda d: put(d, "crash.2.json", {"n": 2, "kind": "OSError", "infra": True}))
        broken("both", lambda d: (put(d, "start.2.json", dict(RUN, n=2)), put(d, "completion.json", dict(RUN, n=2, result=1)), put(d, "void.json", {"why": "w"})))
        broken("done-with-crash", lambda d: put(d, "completion.json", dict(RUN, n=1, result=1)))
    finally: os.fsync = fsync; shutil.rmtree(top)
    return out


MUT = [  # (ชื่อ, เดิม (ต้องมี 1 ที่), ใหม่) · X0 = ตัวควบคุม ไม่มีข้อผิด ต้องไม่ถูกจับ
    ("X0 ตัวควบคุม", "MAX_STARTS = 4 ", "MAX_STARTS = 4 "),
    ("X1 เพดาน 5", "MAX_STARTS = 4 ", "MAX_STARTS = 5 "),
    ("X2 ไม่มีเพดาน", 'if len(rec["starts"]) >= MAX_STARTS:', "if False:"),
    ("X3 stop rule นับ KeyboardInterrupt", 'kind in seen and kind != "KeyboardInterrupt"', "kind in seen"),
    ("X4 ไม่มี stop rule", 'if kind in seen and kind != "KeyboardInterrupt":', "if False:"),
    ("X5 ไม่มีกฎนอก infra", "if not infra: return", "if False: return"),
    ("X6 ใช้ exception ตัวนอก", "    while e.__context__ is not None and id(e) not in seen:", "    while False:"),
    ("X7 INVALID รันซ้ำได้", 'cls in ("PHASE0", "INFRA", "ABORT")', 'cls in ("PHASE0", "INFRA", "ABORT", "INVALID")'),
    ("X8 judge เข้มกว่า may_spawn", "if not hist or not main_can_spawn(hist[:-1])", 'if not hist or not all(c in ("INFRA", "CUT") for c, _ in hist[:-1])'),
    ("X9 judge ไม่เทียบ record", '.get((hist[-1][0], main_state(rec)[0]), "INVALID")', '.get((hist[-1][0], {"OK": "DONE", "TERMINAL": "VOID"}.get(hist[-1][0])), "INVALID")'),
    ("X10 DONE แล้วคืน 70 (แผนแก้ 4)", '    if state == "OPEN":\n        n = None', '    if state == "DONE": return RC_PHASE0\n    if state == "OPEN":\n        n = None'),
    ("X11 completion แล้ว exception = crash", 'if rec["completion"] is not None: _say(emit, "[main] completion มีแล้ว"); return RC_RERUN', "pass"),
    ("X12 VOID ที่เป็น infra คืน 71", 'return RC_VOID if state == "VOID" else lost', "return lost"),
    ("X13 compute ก่อน start", "            store.start(n, run)\n            store.complete(n, compute(), run)", "            r = compute(); store.start(n, run)\n            store.complete(n, r, run)"),
    ("X14 VOID แล้วรันต่อ", '    if state == "OPEN":\n        n = None', '    if state != "DONE":\n        n = None'),
    ("X15 may_spawn ไม่ดู class", "return all(main_retryable(c, k) for c, k in hist)", "return True"),
    ("X16 ถอน OSError จาก infra", "INFRA_EXC = (MemoryError, KeyboardInterrupt, OSError)", "INFRA_EXC = (MemoryError, KeyboardInterrupt)"),
    ("X17 ถอน exception กว้าง", "        except BaseException as e:\n            return _after_exc", "        except Exception as e:\n            return _after_exc"),
    ("X18 (a) ที่บันทึกไม่ได้ = infra", "lost = RC_RERUN if infra else RC_VOID", "lost = RC_RERUN"),
    ("X19 infra เทียบ type ตรง", "infra = isinstance(e, INFRA_EXC)", "infra = type(e) in INFRA_EXC"),
    ("X20 ไม่เก็บ void", 'if rec["void"] is None and rec["completion"] is None and rec["starts"]: store.void(why)', "pass"),
    ("X34 ไม่พิมพ์ชนิดก่อนแตะ store", '_say(emit, f"{INFRA_LINE if infra else A_LINE}', '_say(None, f"{INFRA_LINE if infra else A_LINE}'),
    ("X35 main_child ไม่ดูบรรทัด (a)", "if rc == RC_VOID or any(l.startswith(A_LINE) for l in lines)", "if rc == RC_VOID"),
    ("X36 native crash = INVALID", '"CUT" if rc >= 128 else "INVALID"', '"INVALID"'),
    ("X37 (a) ที่หาย = DISCLOSE", 'return "VOID" if void else "DISCLOSE" if disc', 'return "DISCLOSE" if void or disc'),
    ("X38 ไม่มี child rc = เปิดเผย", '("INFRA", "CUT", "ABORT", None)', '("INFRA", "CUT", "ABORT")'),
    ("X21 main_state ไม่อ่าน void", 'if rec["void"] is not None: return "VOID", rec["void"]["why"]', "pass"),
    ("X22 ไม่ตรวจที่มาของผล", 'if cls not in ("OK", "INFRA", "CUT", "ABORT"):', "if False:"),
    ("X23 ไม่ตรวจ B-part ของที่มา", "    if not b_ok:", "    if False:"),
    ("X24 ไม่ตรวจ (a) ที่หาย", 'if ch == "TERMINAL": void.append', 'if ch == "TERMINAL": str'),
    ("X33 หา start ก่อนหน้าไม่พบ = ผ่าน", 'if k in origins else "ไม่พบ"', "if k in origins else None"),
    ("X25 ไม่ตรวจกติกาเปลี่ยน", "| {rules}) > 1:", "| {rules}) > 99:"),
    ("X26 check รันหลัง DONE ด้วย", '        if state == "OPEN": check()', "        check()"),
    ("X27 ไม่รัน check", '        if state == "OPEN": check()', "        pass"),
    ("X28 ไม่ตรวจ start ต่อเนื่อง", "    if sorted(s) != list(range(1, len(s) + 1)):", "    if False:"),
    ("X29 ไม่ตรวจ crash ไม่มี start", "    if not set(c) <= set(s):", "    if False:"),
    ("X30 ไม่ตรวจตัวตน", 'if o.get("ident") != self.ident:', "if False:"),
    ("X31 ไม่ตรวจ completion+void", 'if done is not None and rec["void"] is not None:', "if False:"),
    ("X32 ไม่ตรวจ completion+crash", 'if done is not None and (done["n"] != len(s) or done["n"] in c):', "if False:"),
]


def main():
    if "--mutation" not in sys.argv:
        e = explore(load()); n = sum(e.values()); print(f"[enum] {'PASS' if n == 0 else 'FAIL'}"); return 0 if n == 0 else 1
    src = io.open(os.path.join(HERE, "host19_main_state.py"), encoding="utf-8").read(); miss = 0
    arg = sys.argv[sys.argv.index("--mutation") + 1:]; i, n = map(int, arg[0].split("/")) if arg else (0, 1); todo = MUT[i::n]
    for name, a, b in todo:
        if src.count(a) != 1: print(f"  TOOL {name}: พบ {src.count(a)} ที่"); miss += 1; continue
        t = time.monotonic()
        try: explore(load(src.replace(a, b)), verbose=False, stop=True); got = "-"
        except Found as x: got = str(x)
        except (Exception, KeyboardInterrupt, SystemExit) as x: got = f"raise {type(x).__name__}: {str(x)[:60]}"
        wrong = (got == "-") != (a == b); miss += wrong; print(f"  {'BAD' if wrong else 'OK '} {name:40s} จับด้วย {got} · {time.monotonic() - t:.1f}s")
    print(f"[mutation] {i}/{n}: {len(todo) - miss}/{len(todo)} OK"); return 0 if miss == 0 else 1


if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    try: rc = main()
    except Exception:
        import traceback; traceback.print_exc(); rc = 2
    sys.exit(rc)
