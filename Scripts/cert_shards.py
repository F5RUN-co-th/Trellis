# -*- coding: utf-8 -*-
"""cert_shards — comparators ของ certify v2 (c1restr · blk7) รันขนานบน .19 แบบ erfx ci/run-integration-shards.sh (freeze-commit plan §1 · วินสั่ง 2026-12-22)
ชุดละ 1 ROOT = BASE/shard_NN (lock · seq · run dir · สำเนา repo ของตัวเอง) · R-A + pilot รันครั้งเดียวที่ shard_00 แล้วคัดลอกทั้ง run dir (= build ครั้งเดียว) ·
แบ่งเป็น series เต็ม (variant, world, cell) ไม่ตัดกลาง k → กติกา continuity/overlap/may_spawn/key_ok เดิมใช้ต่อ · จำนวน draw และ seed (ต่อ tag) คงเดิม
shard_00 = seed อย่างเดียว · worker = 01.. · หนึ่งชุดถือ variant เดียว (variant หนึ่ง FAIL-loud ไม่หยุดอีก variant) · การแบ่งบันทึกที่ shards_out/plan.json ตอน fan
usage: cert_shards.py plan <W> | seed | fan <W> | start | resume <NN> [--retry <key>] | replace <NN> [--win] | status | check <variant> | --selftest   (work = ภายใน)
gate 76 (เครื่องแน่น · ไม่มี attempt) = กลับไปรอ · อื่นทั้งหมด = หยุด ไม่ retry เอง (D-6) · ไม่พิมพ์ p/obs · ไม่ส่ง signal · exit 0 ผ่าน / 1 ไม่ผ่าน / 2 tool
fan/replace ล้มกลางทาง → shard_NN ที่สร้างไว้ค้าง (mkdir ครั้งถัดไปล้ม) → ย้าย shard_NN ที่ไม่อยู่ใน plan.json ออกด้วยมือแล้วสั่งใหม่"""
import hashlib, io, json, os, shutil, subprocess, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cert_plan as CP
BASE = "/home/dev-ai/trellis-test"; RUN = "run_a3"; PY = f"{BASE}/python/bin/python3.11"; OUT = f"{BASE}/shards_out"
CHUNK = 5                                                                   # draws ต่อ chunk · ~195 s/draw ที่ 8 งานพร้อมกัน (probe_c2/bench2.out) → หลีกได้ภายใน ~16 นาที
VARIANTS = ("c1restr", "blk7"); DRAWS = {"h0cal": 200, "h0val": 200, "stable": 200, "flip": 50}   # = S.post_n (ตรวจใน listed())
REF = f"{BASE}/run_d54e50e/run/venue.0399a437-4c74-4e9d-b576-69c9339df428.json"; REF_SHA = "2528fca7f5a4fee425c4c1156f10706791fc57293d5505d8cab8b98332e414e3"   # env ของ Rec-4b


def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def rd(i): return f"{BASE}/shard_{i:02d}/{RUN}"
def say(*a): print(time.strftime("%F %T", time.gmtime()), *a, flush=True)


def listed():
    """series ทั้งหมดที่ต้องรัน = "tests listed" ของ erfx · [(variant, world, cell, draws)]"""
    return [(v, w, c, DRAWS[w]) for v in VARIANTS for w, c in CP.COMP_SERIES]


def assign(W):
    """W คู่ · ครึ่งละ variant · greedy LPT แบบ erfx integration-shards.py ภายใน variant · deterministic → {ชุด (1..W): [(v, w, c)]}"""
    if W < 2 or W % 2: raise ValueError("W ต้องเป็นเลขคู่ ≥ 2")
    out = {}
    for j, v in enumerate(VARIANTS):
        ids = list(range(1 + j * (W // 2), 1 + (j + 1) * (W // 2))); load = {i: 0 for i in ids}; out.update({i: [] for i in ids})
        for _, w, c, d in sorted((t for t in listed() if t[0] == v), key=lambda t: -t[3]):
            i = min(ids, key=lambda x: (load[x], x)); out[i].append((v, w, c)); load[i] += d
    return out


def draws(series): return sum(DRAWS[w] for _, w, _ in series)


def plan_load():
    """{ชุด: [(v, w, c)]} จาก plan.json ที่ fan/replace เขียน (ไม่คำนวณจาก W ซ้ำ)"""
    return {int(i): [tuple(x) for x in xs] for i, xs in json.load(io.open(f"{OUT}/plan.json", encoding="utf-8"))["shards"].items()}


def plan_save(sh, retired):
    p = f"{OUT}/plan.json"
    with io.open(p + ".tmp", "w", encoding="utf-8") as f: json.dump({"shards": sh, "retired": retired}, f)
    os.replace(p + ".tmp", p)


def restrict(series):
    """PLANS ของ cert_plan = เฉพาะ series ของชุดนี้ → series อื่นที่โผล่ = "series นอกแผน" · chunk ≤ CHUNK draws (หลีกให้ erfx ได้ทุก chunk)"""
    v = series[0][0]; assert all(x[0] == v for x in series)
    CP.PLANS = {v: ([(w, c) for _, w, c in series], draws(series))}; CP.N_MAX = CHUNK; return v


def runner(i, *args):
    return subprocess.run([PY, "-I", "-B", f"{rd(i)}/repo/Scripts/host19_run.py", rd(i), *args], stdin=subprocess.DEVNULL, capture_output=True, text=True)


def env_diff(i):
    """fingerprint ของชุด i เทียบ env ของ Rec-4b · ต่างได้เฉพาะ host_sha (runner แก้ ROOT) → [key ที่ต่างนอกนั้น] · ไม่มี attempt = ToolError"""
    S = CP.load_state(rd(i))
    if sha(REF) != REF_SHA: raise S.ToolError("venue อ้างอิง sha ไม่ตรง")
    atts = S.read_attempts(rd(i))
    if not atts: raise S.ToolError(f"shard {i}: ยังไม่มี attempt")
    return [k for k in S.fp_diff(S.read_json(REF), atts) if k != "host_sha"]


def outcome(rc, lines):
    """ผลของการเรียก runner 1 ครั้ง → OK | WAIT | STOP (ที่เดียว) · WAIT = gate resources (76) ก่อน venue/LOG = ไม่มี attempt ไม่มีการคำนวณ → เรียก key เดิมใหม่ไม่ใช่การรันซ้ำของ D-6"""
    if rc == 0 and any(l.startswith(("[run] label verdict=OK ", "[run] label verdict=PASS ")) for l in lines): return "OK"
    if rc == 76 and any(l.startswith("[run] gate rc=76 cause=resources ") for l in lines) and not any(l.startswith("[run] end") for l in lines): return "WAIT"
    return "STOP"


def step(i, args):
    r = runner(i, *args); L = r.stdout.splitlines(); o = outcome(r.returncode, L)
    say(f"shard {i:02d} {' '.join(args)} rc={r.returncode} {o}", " | ".join(l for l in L if l.startswith(("[run] end", "[run] label", "[run] gate"))) + (r.stderr[-300:] if o == "STOP" else "")); return o


def seed():
    for m in ("preflight", "regress", "rg14", "pilot"):
        while (o := step(0, [m])) == "WAIT": time.sleep(60)                  # gate 76: ไม่มี attempt → เรียก mode เดิมใหม่ได้
        if o != "OK": say(f"STOP seed {m}"); return 1
        if m == "preflight":
            d = env_diff(0); say("env เทียบ Rec-4b", d or "เท่ากัน (ยกเว้น host_sha)")
            if d: say("STOP env ต่างจาก Rec-4b → ต้องรัน 3 draw ใหม่ก่อน"); return 1
    say("seed end"); return 0


def tree(p):
    return {os.path.relpath(os.path.join(d, f), p): sha(os.path.join(d, f)) for d, _, fs in os.walk(p) for f in fs}


def seed_ok():
    S = CP.load_state(rd(0)); atts = CP.attempts(rd(0), S)
    return [(a["mode"], a["cls"]) for a in atts] == [("preflight", "OK"), ("regress", "OK"), ("rg14", "PASS"), ("pilot", "OK")] and not CP.stale(rd(0), S)


def clone(i):
    """สำเนา seed ทั้ง run dir → ชุด i · tree sha เท่า · พร้อม seq"""
    d = f"{BASE}/shard_{i:02d}"; os.mkdir(d); shutil.copytree(rd(0), rd(i), symlinks=True); shutil.copyfile(f"{BASE}/shard_00/seq", f"{d}/seq")
    return tree(rd(i)) == tree(rd(0))


def fan(W):
    if os.path.exists(f"{OUT}/plan.json"): say("STOP fan แล้ว (plan.json)"); return 1
    if not seed_ok(): say("STOP shard_00 ไม่ใช่ R-A + pilot ที่ผ่านครบ"); return 1
    os.makedirs(OUT, exist_ok=True); sh = assign(W)
    for i in sh:
        if not clone(i): say(f"STOP shard {i:02d}: สำเนาไม่ตรง"); return 1
    plan_save(sh, {}); say(f"fan {W} ชุด"); return 0


def replaceable(bad, stray, win=False):
    """แผน §1 (ก) เป็นรายการอนุญาต → (ได้ไหม, เหตุ) · bad = [(key, [cls], [ชนิด exception], [cause])] ของทุก key ที่ไม่ผ่าน · ที่เดียวของกติกานี้
    ได้เองเฉพาะ: มี key ที่ไม่ผ่าน ∧ ทุกตัวเป็น INFRA/CUT ครบ 2 ครั้ง (ใช้สิทธิ์ retry แล้ว) ∧ exception มีแค่ MemoryError ∧ ไม่มี deadline ∧ ไม่มีไฟล์ค้าง
    RG12Collapse = ห้ามทุกกรณี · นอกนั้น (INVALID · ABORT · deadline · exception อื่น) = รายงานวิน แล้วใช้ --win เมื่อวินอนุมัติ"""
    if any("RG12Collapse" in e for _, _, e, _ in bad): return False, "RG12Collapse → variant FAIL-loud · ห้ามรันใหม่"
    if win: return True, "วินอนุมัติ"
    if not bad: return False, "ไม่มี key ที่ไม่ผ่าน"
    if stray: return False, f"ไฟล์ chunk ไม่มีผู้ยืนยัน {stray} → รายงานวิน"
    for k, cls, exc, cause in bad:
        if len(cls) != 2 or not set(cls) <= {"INFRA", "CUT"}: return False, f"{k} {cls} ไม่ใช่ infra ที่ใช้สิทธิ์ retry แล้ว → รายงานวิน"
        if not set(exc) <= {"-", "MemoryError"}: return False, f"{k} exception {exc} → รายงานวิน"
        if any(c.startswith("deadline") for c in cause): return False, f"{k} {cause} → รายงานวิน"
    return True, "infra"


def replace(old, win=False):
    """ชุดที่ไปต่อไม่ได้ → ชุดเลขใหม่จาก seed เดิม · series ทั้งหมดของชุดนั้นเริ่ม k=0 · ชุดเก่าเก็บเป็นบันทึก ไม่เข้า report · env ของเครื่องเปลี่ยน (gate 77) ใช้ไม่ได้ = ทำ seed ใหม่"""
    sh = plan_load(); raw = json.load(io.open(f"{OUT}/plan.json", encoding="utf-8"))["retired"]
    if old not in sh or not seed_ok(): say("STOP ไม่มีชุดนี้ในแผน หรือ seed ไม่ผ่าน"); return 1
    S = CP.load_state(rd(old))
    if CP.stale(rd(old), S): say("STOP ชุดเก่ายังมี run ไม่ resolved"); return 1
    atts = CP.attempts(rd(old), S); hist, _, bad = CP.series_view(atts, S)
    yes, why = replaceable([(k, cls, CP.exc_types(hist[k], S), [a["end"]["cause"] if a["end"] else "no-end-line" for a in hist[k]]) for k, cls in bad], CP.unattested(rd(old), atts, S), win)
    if not yes: say(f"STOP replace {old:02d}: {why}"); return 1
    new = max([*sh, *map(int, raw), *raw.values()]) + 1
    if not clone(new): say("STOP สำเนาไม่ตรง"); return 1
    sh[new] = sh.pop(old); raw[str(old)] = new; plan_save(sh, raw); say(f"ชุด {old:02d} → {new:02d} ({why}) · สั่ง resume {new} เพื่อเริ่ม"); return 0


def room(avail, load1, W): return avail >= 10240 and load1 < W + 4          # คุม load รวมของเครื่องไว้ราว W+4 ก่อนเริ่ม chunk ใหม่ (นับรวมงานของเราเอง) (runner เองปฏิเสธที่ MemAvail < 8192 ∨ load1 ≥ 14)


def wait_room(S, W):
    n = 0
    while not room(*S.mem_load(), W): n += 1; time.sleep(60)
    return n


def work(i, retry=None):
    sh = plan_load(); v = restrict(sh[i]); S = CP.load_state(rd(i)); W = len(sh)
    if env_diff(i): say(f"STOP shard {i:02d} env"); return 1
    while True:
        st, msg, key = CP.plan_next(rd(i), retry, v)
        if st == "DONE": break
        if st != "KEY": say(f"STOP shard {i:02d} {v} {st} {msg}"); return 1
        n = wait_room(S, W)
        if n: say(f"shard {i:02d} รอเครื่องว่าง {n} นาที")
        o = step(i, ["cert_v2"] + CP.cli_args(key))
        if o == "WAIT": time.sleep(60); continue
        if o != "OK": say(f"STOP shard {i:02d} {key}"); return 1
        retry = None
    ok, msgs = CP.plan_check(rd(i), v); say(f"shard {i:02d} check {'PASS' if ok else 'FAIL'} {msgs}")
    if ok: say(f"shard {i:02d} end")
    return 0 if ok else 1


def launch(i, extra=()):
    n = 1
    while os.path.exists(f"{OUT}/work_{i:02d}.{n}.out"): n += 1
    with open(f"{OUT}/work_{i:02d}.{n}.out", "x") as f:
        subprocess.Popen(["/usr/bin/nice", "-n", "19", sys.executable, "-u", "-I", "-B", os.path.abspath(__file__), "work", str(i), *extra], stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, start_new_session=True, cwd=BASE)


def start():
    sh = plan_load()
    if any(f.startswith("work_") for f in os.listdir(OUT)): say("STOP เริ่มไปแล้ว · ใช้ resume รายชุด"); return 1
    for i in sh: launch(i); time.sleep(3)
    say(f"start {len(sh)} ชุด"); return 0


def resume(i, *extra):
    """คนสั่งเท่านั้น (หลังบันทึก Progress Log) · worker ซ้ำในชุดเดียว → plan_next WAIT หรือ runner gate 75 → หยุดเอง"""
    if i not in plan_load() or (extra and (len(extra) != 2 or extra[0] != "--retry")): say("STOP argument"); return 2
    launch(i, extra); say(f"resume {i:02d} {extra}"); return 0


def status():
    sh = plan_load(); tot = 0; sp = []
    for i, series in sorted(sh.items()):
        restrict(series); S = CP.load_state(rd(i)); atts = CP.attempts(rd(i), S); _, ok, bad = CP.series_view(atts, S)
        n = sum(k1 - k0 for x in ok.values() for k0, k1, _ in x); tot += n; s = [CP.s_draw(a, S) for x in ok.values() for _, _, a in x]; m = sum(s) / len(s) if s else 0; sp += s
        fs = sorted((f for f in os.listdir(OUT) if f.startswith(f"work_{i:02d}.")), key=lambda f: int(f.split(".")[1]))
        last = ([l for l in io.open(f"{OUT}/{fs[-1]}", encoding="utf-8").read().splitlines() if l.strip()] or ["-"])[-1] if fs else "ยังไม่เริ่ม"
        print(f"shard {i:02d} {series[0][0]} {n}/{draws(series)} · {m:.0f} s/draw · เหลือ {m * (draws(series) - n) / 3600:.1f} ชม. · bad={bad} · {last[:150]}")
    print(f"รวม {tot}/{sum(map(draws, sh.values()))}"); return 0


def verify_union(per_shard, variant):
    """per_shard = [{(v, w, c): draws ที่ผ่าน}] · ต้องเท่ากับ listed ของ variant ทุก series ครั้งเดียว (= "tests run == listed" ของ erfx) → [ข้อความผิด]"""
    want = {(v, w, c): d for v, w, c, d in listed() if v == variant}; msgs, seen = [], {}
    for i, got in enumerate(per_shard):
        for k, n in got.items():
            if k in seen: msgs.append(f"{k} ซ้ำในชุด {seen[k]} และ {i}")
            seen[k] = i
            if want.get(k) != n: msgs.append(f"{k} ได้ {n} ต้อง {want.get(k)}")
    return msgs + [f"{k} ขาด" for k in want if k not in seen]


def check(variant):
    """variant เดียว: plan_check + accept + env ของทุกชุดที่ถือ · union = listed · fp/closure เดียว → report_inputs_<variant>.txt (sha · ชุด · ไฟล์)"""
    per, fps, closures, msgs, rows = [], set(), set(), [], []
    for i, series in sorted(plan_load().items()):
        if series[0][0] != variant: continue
        S = CP.load_state(rd(i)); restrict(series); atts = CP.attempts(rd(i), S); _, ok, _ = CP.series_view(atts, S)
        good, m = CP.plan_check(rd(i), variant)
        if not good: msgs.append(f"shard {i:02d}: {m}")
        with open(f"{OUT}/accept_{i:02d}.out", "w") as f: rc = subprocess.run([PY, "-I", "-B", f"{rd(i)}/repo/Scripts/host19_accept.py", rd(i)], stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
        if rc: msgs.append(f"shard {i:02d}: accept rc={rc}")
        per.append({k: CP.covered_end(sp) or 0 for k, sp in ok.items()}); fps.add(json.dumps(S.fp(atts[0]), sort_keys=True)); msgs += [f"shard {i:02d} env {d}" for d in env_diff(i)]
        d = f"{rd(i)}/repo/Scripts/ad4_cert_out_v2/{variant}"
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            h = json.loads(io.open(f"{d}/{f}", encoding="utf-8").readline()[2:]); closures.add((h["closure_sha"], h["SPEC_SHA"], h["card_sha_runtime"])); rows.append((sha(f"{d}/{f}"), f"shard_{i:02d}", variant, f))
    msgs += verify_union(per, variant)
    if len(fps) != 1: msgs.append(f"fingerprint {len(fps)} แบบ")
    if len(closures) != 1: msgs.append(f"closure/SPEC {closures}")
    if len({f for *_, f in rows}) != len(rows): msgs.append("ชื่อ chunk ซ้ำข้ามชุด")
    say(f"check {variant} {'PASS' if not msgs else 'FAIL'} · draws {sum(sum(p.values()) for p in per)}/{CP.COMP_TOTAL} · chunk {len(rows)}", msgs)
    if not msgs:
        p, t = f"{OUT}/report_inputs_{variant}.txt", "".join(" ".join(r) + "\n" for r in rows)
        if not os.path.exists(p): io.open(p, "x", encoding="utf-8").write(t)
        elif io.open(p, encoding="utf-8").read() != t: say(f"FAIL {p} มีแล้วและไม่ตรง"); return 1
    return 1 if msgs else 0


def selftest():
    bad = []; n = [0]
    def ok(name, c):
        n[0] += 1
        if not c: bad.append(name)
    L = listed(); full = {(v, w, c): d for v, w, c, d in L}
    ok("listed", sum(full.values()) == 1900 and len(L) == 20 and all(sum(d for v, _, _, d in L if v == x) == CP.COMP_TOTAL for x in VARIANTS))
    for W in range(2, 17, 2):
        sh = assign(W); ok(f"ครบ W={W}", sorted(map(str, sum(sh.values(), []))) == sorted(map(str, full)) and sorted(sh) == list(range(1, W + 1)))
        ok(f"variant เดียว W={W}", all(len({x[0] for x in s}) == 1 for s in sh.values()) and assign(W) == sh)
    ok("makespan", [max(map(draws, assign(W).values())) for W in (4, 6, 8, 10)] == [500, 350, 250, 200])
    for W in (0, 1, 3):
        try: assign(W); ok(f"W={W} ต้องไม่รับ", False)
        except ValueError: ok("W ผิด", True)
    for x in VARIANTS:
        per = [{k: full[k] for k in s} for s in assign(8).values() if s[0][0] == x]; k0 = next(iter(per[0])); cp = lambda: [dict(y) for y in per]
        ok("union", verify_union(per, x) == [])
        a = cp(); a[0].pop(k0); ok("ขาด", verify_union(a, x) != [])
        a = cp(); a[1][k0] = full[k0]; ok("ซ้ำ", verify_union(a, x) != [])
        a = cp(); a[0][k0] -= 1; ok("ไม่ครบ", verify_union(a, x) != [])
        a = cp(); a[0][("c1full", "h0cal", None)] = 200; ok("นอกแผน", verify_union(a, x) != [])
    # outcome: ทุก rc × ทุกชุดบรรทัด · OK/WAIT ได้เฉพาะรูปเดียว
    g = {"ok": "[run] label verdict=OK x", "pass": "[run] label verdict=PASS x", "inv": "[run] label verdict=INVALID x", "infra": "[run] label verdict=INFRA x", "end": "[run] end rc=0 x",
         "g76": "[run] gate rc=76 cause=resources reason=x", "g77": "[run] gate rc=77 cause=state reason=x", "g75": "[run] gate rc=75 cause=lock-busy reason=x"}
    for rc in (0, 1, 2, 11, 12, 75, 76, 77, 137, -9):
        for m in range(1 << len(g)):
            on = {k for j, k in enumerate(g) if m >> j & 1}; want = "OK" if rc == 0 and on & {"ok", "pass"} else "WAIT" if rc == 76 and "g76" in on and "end" not in on else "STOP"
            if outcome(rc, [g[k] for k in on]) != want: ok(f"outcome {rc} {on}", False)
    ok("outcome", True); ok("room", room(20000, 11.9, 8) and not room(20000, 12, 8) and not room(10000, 1, 8))
    # replaceable: ทุกคู่ cls × exception × cause × stray × win · ได้เองเฉพาะรูปเดียว
    C, X, U = ("INFRA", "CUT", "ABORT", "INVALID"), ("-", "MemoryError", "AssertionError", "RG12Collapse", "?"), ("child-exit", "signal", "deadline-wall", "deadline-stall", "no-end-line")
    for cls in [[a] for a in C] + [[a, b] for a in C for b in C]:
        for x1 in X:
            for u in U:
                for st in ([], ["f"]):
                    for w_ in (False, True):
                        want = x1 != "RG12Collapse" and (w_ or (len(cls) == 2 and set(cls) <= {"INFRA", "CUT"} and x1 in ("-", "MemoryError") and not u.startswith("deadline") and not st))
                        for bad_ in ([("k", cls, [x1] * len(cls), [u] * len(cls))], [("k0", ["INFRA", "INFRA"], ["-", "-"], ["signal"] * 2), ("k", cls, [x1] * len(cls), [u] * len(cls))]):
                            if replaceable(bad_, st, w_)[0] != want: ok(f"replaceable {cls} {x1} {u} {st} {w_}", False)
    ok("replaceable", True); ok("replaceable ชุดปกติ", not replaceable([], [])[0])
    # seed: WAIT → เรียก mode เดิมต่อ · อื่น → หยุด · ลำดับ mode คงที่
    global step, env_diff, say; keep = step, env_diff, say, time.sleep
    try:
        say = lambda *a: None; env_diff = lambda i: []; time.sleep = lambda t: None
        for m_ in ("preflight", "regress", "rg14", "pilot"):
            for seq, rc, extra in ((["WAIT", "WAIT", "OK"], 0, 2), (["STOP"], 1, 0), (["WAIT", "STOP"], 1, 1)):
                calls, q = [], list(seq)
                def step(i, args, q=q, calls=calls, m_=m_): calls.append(args[0]); return q.pop(0) if args[0] == m_ else "OK"
                got = seed(); full_ = ["preflight", "regress", "rg14", "pilot"]; j = full_.index(m_)
                ok(f"seed {m_} {seq}", got == rc and calls == full_[:j] + [m_] * (extra + 1) + (full_[j + 1:] if rc == 0 else []))
    finally: step, env_diff, say, time.sleep = keep
    N0 = CP.N_MAX; v = restrict(assign(8)[1]); ok("restrict", list(CP.PLANS) == [v] and CP.PLANS[v][1] == draws(assign(8)[1]) and CP.N_MAX == CHUNK < N0)
    print(f"[cert_shards] selftest {n[0] - len(bad)}/{n[0]} {'OK' if not bad else 'FAIL ' + str(bad[:5])}"); return 1 if bad else 0


def main(a):
    if a[1:] == ["--selftest"]: return selftest()
    c, x = a[1] if len(a) > 1 else "", a[2:]
    if c == "plan": [print(i, draws(s), s) for i, s in assign(int(x[0])).items()]; return 0
    if c == "fan": return fan(int(x[0]))
    if c == "replace" and x[1:] in ([], ["--win"]): return replace(int(x[0]), bool(x[1:]))
    if c == "work": return work(int(x[0]), x[2] if x[1:2] == ["--retry"] else None)
    if c == "resume": return resume(int(x[0]), *x[1:])
    if c == "check" and x and x[0] in VARIANTS: return check(x[0])
    if c in ("seed", "start", "status") and not x: return {"seed": seed, "start": start, "status": status}[c]()
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
