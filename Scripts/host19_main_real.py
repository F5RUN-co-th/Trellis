# -*- coding: utf-8 -*-
"""host19_main_real — กติกาของ main ผ่าน code จริงของ runner: classify_attempt · may_spawn · judge ของ host19_state บน LOG/record จริงบนดิสก์ (fixture · ไม่มีข้อมูล real)
usage  PY -I -B host19_main_real.py [--mutation [i/n]]   exit 0 PASS / 1 FAIL / 2 tool error
คู่กับ host19_main_enum (ไล่สถานะครบโดยใช้ป้ายสมมติ): ไฟล์นี้ตรวจว่าป้ายที่ runner ให้จริงตรงกับที่ enum สมมติ และ judge จริงตรงกับ oracle ของ card :144
R1 ป้ายต่อเหตุการณ์ = ตาราง literal   R2 ลำดับ ≤ 3 ใน run dir เดียว (ต่อเฉพาะที่ may_spawn จริงอนุญาต): verdict = oracle · จบไม่ได้ = ทำต่อได้
R3 ข้าม run dir: ทุกลำดับ ≤ 2 แล้วเปิด run dir ใหม่รัน ok   R4 ที่มา/record/B-part เสีย   R5 may_spawn ข้ามชนิด · deadline · การเขียน"""
import os, sys, io, json, shutil, tempfile, time, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import host19_state as S, host19_accept as A, host19_main_enum as EN
MS = S.main_rules(); os.fsync = lambda fd: None                             # ความทนไฟดับอยู่นอกขอบเขต test · fsync จริงช้า
SPEC, CL = "ab" * 32, "cd" * 32; TAGS = [f"w{i}" for i in range(50)]
IDENT = {"closure_sha": CL, "SPEC_SHA": SPEC, "data_hash": "d", "tag": S.MAIN_TAG}
# ชื่อ: (exception ของ compute, จำนวน write ที่ลงดิสก์ก่อนถูกตัด | None, ค่าของ end line, ป้ายที่ต้องได้, เหตุที่เข้า ghost เมื่อมี start)
SIG = dict(rc=143, cause="signal")
K = {"ok": (None, None, {}, "OK"), "OSError": ("OSError", None, {}, "INFRA"), "KeyboardInterrupt": ("KeyboardInterrupt", None, {}, "INFRA"), "ValueError": ("ValueError", None, {}, "TERMINAL"),
     "phase0": ("phase0", None, {}, "PHASE0"), "sig0": (None, 0, SIG, "CUT"), "sig1": (None, 1, SIG, "CUT"), "wall1": (None, 1, dict(rc=137, cause="deadline-wall"), "CUT"),
     "stall1": (None, 1, dict(rc=137, cause="deadline-stall"), "CUT"), "oom1": (None, 1, dict(rc=137, oom=(0, 1)), "INFRA"), "segv1": (None, 1, dict(rc=139), "CUT"), "leaf0": (None, 0, dict(rc=77, cause="leaf-missing"), "CUT"),
     "reboot1": (None, 1, dict(end=False), "CUT"), "died1": (None, 1, dict(end=False), "INVALID"), "a_cut": ("ValueError", 1, SIG, "CUT"), "a_segv": ("ValueError", 1, dict(rc=139), "CUT"),
     "done_cut": (None, 2, SIG, "CUT"), "abort1": (None, 1, dict(rc=143, cause="abort"), "ABORT"), "viol_ok": (None, None, dict(viol=("leftover",)), "INVALID"), "noline_ok": (None, None, {}, "INVALID"), "escape_ok": (None, None, {}, "INVALID")}
CLEAN = ("OK", "INFRA", "CUT", "ABORT")


class CutStore:
    """FileStore จริงที่หยุดเขียนหลัง k ครั้ง (process หาย)"""
    def __init__(s, st, k): s.st, s.k, s.n = st, k, 0
    def read(s): return s.st.read()
    def _w(s, f, *a):
        if s.k is None or s.n < s.k: f(*a)
        s.n += 1
    def start(s, *a): s._w(s.st.start, *a)
    def crash(s, *a): s._w(s.st.crash, *a)
    def void(s, *a): s._w(s.st.void, *a)
    def complete(s, *a): s._w(s.st.complete, *a)


class World:
    def __init__(s):
        s.top = tempfile.mkdtemp(prefix="trlrev.real.", dir="/tmp"); s.tpl = os.path.join(s.top, "tpl"); A._fixture(s.tpl, TAGS, SPEC, CL)
        s.rec = os.path.join(s.top, "rec"); s.n = 0; s.reset()
    def reset(s):
        for d in os.listdir(s.top):
            if d != "tpl": shutil.rmtree(os.path.join(s.top, d))
        s.ghost, s.org, s.vis = [], [], []                                 # ghost = เกิดอะไรจริง · vis = เท่าที่ record บนดิสก์บอกได้ (a_cut: จริง = (a) · record = start ไม่มี crash = infra)
    def run_dir(s, name):
        rd = os.path.join(s.top, name)
        if not os.path.isdir(rd):
            shutil.copytree(s.tpl, rd); json.dump({"files": {S.MAIN_STATE_FILE: MS.rules_sha()}}, io.open(os.path.join(rd, "manifest.json"), "w"))
        return rd
    def atts(s, rd):
        xs = S.read_attempts(rd)
        for a in xs: a["cls"] = S.classify_attempt(a, rd)[0]
        return xs
    def expect(s, kind, before):
        """ป้ายที่ card :144 ให้ (ไม่อ่านจาก code ที่ test) · child ที่จบเองขึ้นกับ record ก่อน/หลัง: มีผลแล้ว = ยืนยันผล · โมฆะ/stop rule = TERMINAL"""
        exc, k, kw, label = K[kind]
        if label == "INVALID" or set(kw) & {"rc", "cause", "end"}: return label
        return "OK" if before == "DONE" else "TERMINAL" if "VOID" in (before, EN.oracle(tuple(s.vis))) else label
    def may(s, rd, mode="main", key=None): return S.may_spawn(mode, key, s.atts(rd))[0]
    def step(s, rd, kind):
        exc, k, kw, _ = K[kind]; before = EN.oracle(tuple(s.vis)); s.n += 1; rid = f"m{s.n}"; lines = []; store = CutStore(MS.FileStore(s.rec, IDENT, S.write_json_atomic, S.read_json), k); had = len(store.read()["starts"])
        def check():
            if exc == "phase0": raise RuntimeError("gate")
        def compute():
            if exc and exc != "phase0": EN.raiser(exc)
            return {"p": 0.5}
        def emit(m):
            if k is None or store.n <= k: lines.append(m)                   # บรรทัดที่พิมพ์ก่อนการเขียนครั้งที่ถูกตัด = อยู่ใน LOG (รวมจุดหลัง A_LINE ก่อน crash record)
        rc = MS.main_drive(lambda: store, check, {"run_id": rid, "run_dir": "/x/" + os.path.basename(rd), "rules": MS.rules_sha()}, compute, emit)
        if kind == "noline_ok": lines = [l for l in lines if not l.startswith(MS.COMPLETION_LINE)]
        kw = dict(kw); body = lines + ([f"{S.ABORT_LINE}x ts=x ns=1"] if kind == "abort1" else []); seq = 20 + s.n; kw.setdefault("rc", rc)
        A._log(rd, f"main.{s.n}.log", "main", seq, body, run_id=rid, **kw); run = os.path.join(rd, "run")
        if kind == "abort1": io.open(os.path.join(run, f"abort.{rid}.5.taken"), "w").write("{}")
        if kind == "reboot1": S.write_json_atomic(os.path.join(run, f"orphan.{rid}.1.rec"), {"id": rid, "targets": [], "boot_id": "b9"})
        if kind == "escape_ok": S.write_json_atomic(os.path.join(run, f"orphan.{rid}.1.rec"), {"id": rid, "targets": [[1, 1]], "boot_id": "b0"})
        r = MS.FileStore(s.rec, IDENT, None, S.read_json).read()
        if len(r["starts"]) > had:
            s.ghost.append("done" if r["completion"] else exc if exc and (k is None or any(l.startswith(MS.A_LINE) for l in lines)) else "cut")
            s.vis.append(s.ghost[-1] if s.ghost[-1] == "done" or k is None else "cut")
            s.org.append(s.expect(kind, before))
        return s.expect(kind, before)
    def judge(s, rd):
        try: return S.judge(rd, "2026-10-21 00:00:00", TAGS, SPEC, CL, record_dir=s.rec)
        except Exception as e: return f"RAISE {type(e).__name__}", [str(e)]   # code ที่ test พัง = ผลไม่ตรง (exit 1) · exit 2 = test พังเอง
    def want(s):
        o = EN.oracle(tuple(s.ghost))
        return "VOID" if o == "VOID" else None if o == "OPEN" else "PASS" if s.org[-1] in CLEAN else "DISCLOSE"


def run():
    out = []; w = World(); t0 = time.monotonic(); cnt = 0
    def ok(name, c, info=""):
        out.append((name, bool(c), info))
    try:
        lab = {}
        for k in K:                                                         # R1
            w.reset(); rd = w.run_dir("run_a"); w.step(rd, k); lab[k] = w.atts(rd)[-1]["cls"]
        ok("R1 ป้ายจริง = ตาราง", all(lab[k] == K[k][3] for k in K), {k: v for k, v in lab.items() if v != K[k][3]})
        real = {(lab[k], K[k][2].get("cause", "child-exit")) for k in K}
        miss = {t for t in real if t[0] != "INVALID" and t not in EN.TOKS and t != ("CUT", "child-exit")}
        ok("R1 ป้ายจริงอยู่ในชุดที่ enum ไล่", not miss, miss)
        bad1, bad2, bad3 = [], [], []; todo = [()]
        while todo:                                                         # R2 + R3
            seq = todo.pop()
            for k in K:
                w.reset(); rd = w.run_dir("run_a"); allowed = True
                for x in seq + (k,):
                    allowed = allowed and w.may(rd); last = w.step(rd, x); real_l = w.atts(rd)[-1]["cls"]
                    if real_l != last: bad1.append((seq + (k,), x, real_l, last))
                cnt += 1; v, notes = w.judge(rd); want = w.want(); more = w.may(rd)
                exp = want if allowed and (last, want) in (("OK", "PASS"), ("TERMINAL", "VOID"), ("OK", "VOID")) else "INVALID"
                if v != exp: bad2.append((seq + (k,), v, exp))
                if v == "INVALID" and not more and last not in ("INVALID",) and k not in ("wall1", "stall1"): bad2.append((seq + (k,), "ค้าง"))
                if len(seq) <= 1:
                    rb = w.run_dir("run_b")
                    if not w.may(rb): bad3.append((seq + (k,), "run dir ใหม่ spawn ไม่ได้"))
                    w.step(rb, "ok"); v, notes = w.judge(rb); want = w.want()
                    if v != want: bad3.append((seq + (k,), v, want))
                if more and len(seq) < 2: todo.append(seq + (k,))
        ok("R2 ป้ายจริงทุกตำแหน่ง = ป้ายที่ card ให้", not bad1, bad1[:4]); ok("R2 judge = oracle", not bad2, bad2[:4]); ok("R3 ข้าม run dir = oracle", not bad3, bad3[:4])
        def scene(kinds, damage, want, name, why=""):                               # R4: kinds ใน run_a แล้ว ok ใน run_b (ถ้า kinds ว่าง = ok ใน run_b อย่างเดียว)
            w.reset(); ra = w.run_dir("run_a"); [w.step(ra, k) for k in kinds]; rb = w.run_dir("run_b"); w.step(rb, "ok"); damage(ra, rb)
            v, notes = w.judge(rb); ok(f"R4 {name} → {want}", v == want and any(why in x for x in notes), (v, notes[-2:]))
        nop = lambda a, b: None
        scene((), nop, "PASS", "ปกติ"); scene(("sig1",), lambda a, b: shutil.rmtree(a), "DISCLOSE", "run dir ของ start ก่อนหน้าหาย")
        scene(("OSError",), lambda a, b: shutil.rmtree(a), "PASS", "run dir หายแต่มี crash record")
        scene((), lambda a, b: shutil.rmtree(w.rec), "INVALID", "ไม่มี record"); scene((), lambda a, b: io.open(os.path.join(w.rec, "completion.json"), "w").write('{"n":'), "INVALID", "record ขาด")
        scene(("sig1",), lambda a, b: os.remove(os.path.join(w.rec, "start.1.json")), "INVALID", "start หาย")
        scene((), lambda a, b: json.dump({"files": {S.MAIN_STATE_FILE: "z"}}, io.open(os.path.join(b, "manifest.json"), "w")), "DISCLOSE", "กติกาของ run dir ≠ record")
        scene(("done_cut",), nop, "PASS", "คำนวณจบใน run_a ที่ B ผ่าน"); scene(("done_cut",), lambda a, b: os.remove(os.path.join(a, "run", "rg14.1.log")), "DISCLOSE", "คำนวณจบใน run_a ที่ B ไม่ผ่าน")
        scene((), lambda a, b: os.remove(os.path.join(b, "run", "rg14.1.log")), "INVALID", "main ไม่มี rg14")
        scene((), lambda a, b: A._post(b, "pilot.1.log", 10 ** 7, S.PILOT_KEY), "INVALID", "main + pilot", "มีทั้ง main และ pilot"); scene((), lambda a, b: A._log(b, "preflight.2.log", "preflight", 10 ** 7, ["[preflight] PASS"]), "INVALID", "B หลัง main", "ก่อน attempt สุดท้ายของ B")
        def rename(kinds, want, name):                                      # archive เปลี่ยนชื่อ run dir → ผลเดิม
            w.reset(); ra = w.run_dir("run_a"); [w.step(ra, k) for k in kinds]; rb = os.path.join(w.top, "host19_a"); os.rename(ra, rb); v, notes = w.judge(rb); ok(f"R4 {name} → {want}", v == want, (v, notes[-2:]))
        rename(("ok",), "PASS", "เปลี่ยนชื่อ run dir"); rename(("sig1", "ok"), "PASS", "เปลี่ยนชื่อ run dir · 2 attempt"); rename(("ValueError",), "VOID", "เปลี่ยนชื่อ run dir ที่โมฆะ")
        def otherident(a, b):
            p = os.path.join(w.rec, "start.1.json"); o = S.read_json(p); o["ident"]["data_hash"] = "e"; json.dump(o, io.open(p, "w"))
        scene((), otherident, "INVALID", "ident ปนกัน")
        w.reset(); rd = w.run_dir("run_a"); ok("R5 main หลัง rg14 PASS", w.may(rd)); A._post(rd, "pilot.1.log", 15, S.PILOT_KEY)
        ok("R5 main หลัง pilot ✗", not w.may(rd)); ok("R5 cert หลัง pilot (เดิม)", w.may(rd, "cert_v2", "c1full/h0cal/-/0/10"))
        w.reset(); rd = w.run_dir("run_a"); w.step(rd, "sig1")
        ok("R5 B/POST หลัง main ✗", not any((w.may(rd, "preflight"), w.may(rd, "rg14"), w.may(rd, "pilot", S.PILOT_KEY))))
        w.reset(); rd = w.run_dir("run_a"); os.remove(os.path.join(rd, "run", "rg14.1.log")); ok("R5 main ก่อน rg14 ✗", not w.may(rd))
        try: S.mode_kind("bogus"); ok("R5 mode ไม่รู้จัก → ToolError", False)
        except S.ToolError: ok("R5 mode ไม่รู้จัก → ToolError", True)
        ok("R5 main_deadline = (1800, 42000)", S.main_deadline() == (1800, 42000), S.main_deadline())   # 3600 + (4 + 6000/100)·600
        ok("R5 dir ของตัวตนขึ้นกับ closure และ SPEC", len({S.main_record_dir(a, b, "/r") for a in "xy" for b in "xy"}) == 4)
        import host19_run as R
        ok("R5 CMDS = MODE_KIND · DEADLINE = B", set(R.CMDS) == set(S.MODE_KIND) and set(R.DEADLINE) == {m for m, k in S.MODE_KIND.items() if k == "B"})
        ok("R5 argv ของ main", R.CMDS["main"]("/x", None) == ["Scripts/ad4_card.py", "main"])
        p = os.path.join(w.top, "j.json"); real_w = os.write
        def rj():
            try: return S.read_json(p)
            except Exception as e: return type(e).__name__
        try:
            os.write = lambda fd, b: real_w(fd, bytes(b)[:3]); S.write_json_atomic(p, {"a": "ก" * 50}); ok("R5 เขียนทีละส่วนได้ครบ", rj() == {"a": "ก" * 50})
            os.write = lambda fd, b: 0
            try: S.write_json_atomic(p, {"a": 2}); ok("R5 เขียนไม่ได้ → OSError ไฟล์เดิมอยู่", False)
            except OSError: ok("R5 เขียนไม่ได้ → OSError ไฟล์เดิมอยู่", rj() == {"a": "ก" * 50})
        finally: os.write = real_w
    finally: shutil.rmtree(w.top, ignore_errors=True)
    print(f"[real] ลำดับ {cnt} · {time.monotonic() - t0:.1f}s")
    return out


MUT = [  # (ชื่อ, ไฟล์, เดิม (1 ที่), ใหม่)
    ("S1 CUT ไม่ครอบ main", "host19_state.py", 'ext = post or a["mode"] == "main"', "ext = post"),
    ("S2 b_cut นับ main เป็น B", "host19_state.py", 'if mode_kind(a["mode"]) in ("B", "T")), default=None)', 'if mode_kind(a["mode"]) != "POST"), default=None)'),
    ("S3 main หลัง pilot ได้", "host19_state.py", 'if kind == "MAIN" and post:', "if False:"),
    ("S4 POST หลัง main ได้", "host19_state.py", 'if kind == "POST" and mains:', "if False:"),
    ("S5 B หลัง main ได้", "host19_state.py", "n = len(post) + len(mains)", "n = len(post)"),
    ("S6 main ไม่ดูประวัติ", "host19_state.py", "if main_rules().main_can_spawn(mains) else", "if True else"),
    ("S7 judge รับ main + pilot", "host19_state.py", 'if any(a["mode"] != "main" for a in post): return', "if False: return"),
    ("S8 ไม่ตรวจ B-part ของที่มา", "host19_state.py", "b_ok = rd == run_dir or", "b_ok = True or"),
    ("S9 rules จาก module ปัจจุบัน", "host19_state.py", 'rules = read_json(os.path.join(run_dir, "manifest.json"))["files"][MAIN_STATE_FILE]', "rules = MS.rules_sha()"),
    ("S10 ไม่จับ RecordError", "host19_state.py", "except (MS.RecordError, ValueError,", "except (ZeroDivisionError,"),
    ("S12 child rc แม้ถูกตัด", "host19_state.py", 'if a["end"] and a["end"]["cause"] == "child-exit" else None, a["lines"]', 'if a["end"] else None, []'),
    ("S13 mode ไม่รู้จัก = B", "host19_state.py", 'if mode not in MODE_KIND: raise ToolError(f"mode ไม่รู้จัก: {mode}")', 'if mode not in MODE_KIND: return "B"'),
    ("S14 เขียนครั้งเดียว", "host19_state.py", "            buf = buf[k:]\n", "            break\n"),
    ("S15 OK ไม่ต้องมีบรรทัด completion", "host19_state.py", 'main_class(e["rc"], main_line(a))', 'main_class(e["rc"], True)'),
    ("S18 หาที่มาด้วยชื่อ directory", "host19_state.py", 'rd = run_dir if any(a["run_id"] == st.get("run_id") and a["mode"] == "main" for a in atts) else', 'rd = run_dir if os.path.basename(str(st.get("run_dir"))) == os.path.basename(run_dir) else'),
    ("S16 deadline ไม่รวม escalation", "host19_state.py", '(c["B_PERM"] + c["B_ESC"])', 'c["B_PERM"]'),
    ("S17 b_only ถูกละเลย", "host19_state.py", "if not post or b_only:", "if not post:"),
]


def main():
    if "--mutation" not in sys.argv:
        out = run(); bad = [x for x in out if not x[1]]
        for n, c, i in out: print(f"  {'OK ' if c else 'BAD'} {n}" + ("" if c else f" · {i}"))
        print(f"[real] {len(out) - len(bad)}/{len(out)} {'PASS' if not bad else 'FAIL'}"); return 0 if not bad else 1
    import subprocess
    arg = sys.argv[sys.argv.index("--mutation") + 1:]; i, n = map(int, arg[0].split("/")) if arg else (0, 1); todo = [("S0 ไม่แก้", None, None, None)] + MUT[i::n]; miss = 0   # ตัวควบคุมทุก shard
    for name, f, a, b in todo:
        d = tempfile.mkdtemp(prefix="trlrev.rmut.", dir="/tmp")
        try:
            for x in ("host19_state.py", "host19_main_state.py", "host19_accept.py", "host19_run.py", "host19_main_enum.py", "host19_main_real.py", "ad4_card.py"): shutil.copy(os.path.join(HERE, x), d)
            if f:
                p = os.path.join(d, f); s = io.open(p, encoding="utf-8").read()
                if s.count(a) != 1: print(f"  TOOL {name}: พบ {s.count(a)} ที่"); miss += 1; continue
                io.open(p, "w", encoding="utf-8", newline="\n").write(s.replace(a, b))
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(d, "host19_main_real.py")], capture_output=True, text=True, encoding="utf-8")
            if f is None and r.returncode: print(r.stdout[-1500:], r.stderr[-1500:]); print("[real mutation] TOOL: ตัวควบคุมไม่ผ่าน → ผล mutation ไม่มีความหมาย"); return 2
            good = r.returncode == (0 if f is None else 1); miss += not good   # 2 = test พังเอง ไม่นับว่าจับได้
            why = next((l.strip() for l in r.stdout.splitlines() if l.startswith("  BAD")), (r.stderr.strip().splitlines() or ["-"])[-1])
            print(f"  {'OK ' if good else 'BAD'} {name:34s} rc={r.returncode} · {why[:110]}")
        finally: shutil.rmtree(d, ignore_errors=True)
    print(f"[real mutation] {i}/{n}: {len(todo) - miss}/{len(todo)} OK"); return 0 if not miss else 1


if __name__ == "__main__":
    try: rc = main()
    except Exception:
        import traceback; traceback.print_exc(); rc = 2
    sys.exit(rc)
