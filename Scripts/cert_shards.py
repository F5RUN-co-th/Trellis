# -*- coding: utf-8 -*-
"""cert_shards — comparators ของ certify v2 (c1restr · blk7) รันขนานบน .19 แบบ erfx ci/run-integration-shards.sh (freeze-commit plan §1 · วินสั่ง 2026-12-22)
ชุดละ 1 ROOT = BASE/shard_NN (lock · seq · run dir · สำเนา repo ของตัวเอง) · R-A + pilot รันครั้งเดียวที่ shard_00 แล้วคัดลอกทั้ง run dir (= build ครั้งเดียว) ·
แบ่งเป็น series เต็ม (variant, world, cell) ไม่ตัดกลาง k → กติกา continuity/overlap/may_spawn/key_ok เดิมใช้ต่อ · จำนวน draw และ seed (ต่อ tag) คงเดิม
usage: cert_shards.py plan <W> | seed | fan <W> | work <NN> <W> | start <W> | status <W> | check <W> | --selftest
ไม่ retry อัตโนมัติ (D-6) · worker หยุดเมื่อ next/runner/label ไม่ผ่าน · ไม่พิมพ์ p/obs · ไม่ส่ง signal · exit 0 ผ่าน / 1 ไม่ผ่าน / 2 tool"""
import hashlib, io, json, os, shutil, subprocess, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cert_plan as CP
BASE = "/home/dev-ai/trellis-test"; RUN = "run_a3"; PY = f"{BASE}/python/bin/python3.11"; OUT = f"{BASE}/shards_out"
VARIANTS = ("c1restr", "blk7"); DRAWS = {"h0cal": 200, "h0val": 200, "stable": 200, "flip": 50}   # = S.post_n (ตรวจใน listed())
REF = f"{BASE}/run_d54e50e/run/venue.0399a437-4c74-4e9d-b576-69c9339df428.json"; REF_SHA = "2528fca7f5a4fee425c4c1156f10706791fc57293d5505d8cab8b98332e414e3"   # env ของ Rec-4b


def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def rd(i): return f"{BASE}/shard_{i:02d}/{RUN}"
def say(*a): print(time.strftime("%F %T", time.gmtime()), *a, flush=True)


def listed():
    """series ทั้งหมดที่ต้องรัน = "tests listed" ของ erfx · [(variant, world, cell, draws)]"""
    return [(v, w, c, DRAWS[w]) for v in VARIANTS for w, c in CP.COMP_SERIES]


def assign(W):
    """greedy LPT แบบ erfx integration-shards.py · deterministic (เรียง draws มาก→น้อย · ลำดับ listed) → [[(v, w, c)]] ต่อชุด"""
    bins, load = [[] for _ in range(W)], [0] * W
    for v, w, c, d in sorted(listed(), key=lambda t: -t[3]):
        i = load.index(min(load)); bins[i].append((v, w, c)); load[i] += d
    return bins, load


def restrict(series):
    """PLANS ของ cert_plan เหลือเฉพาะ series ของชุดนี้ (ผลรวมตาม DRAWS) · variant ที่ชุดนี้ไม่มี = ไม่อยู่ใน PLANS → ถ้ามีผลโผล่ = "series นอกแผน" """
    CP.PLANS = {v: ([(w, c) for v2, w, c in series if v2 == v], sum(DRAWS[w] for v2, w, c in series if v2 == v)) for v in VARIANTS if any(s[0] == v for s in series)}


def runner(i, *args):
    return subprocess.run([PY, "-I", "-B", f"{rd(i)}/repo/Scripts/host19_run.py", rd(i), *args], stdin=subprocess.DEVNULL, capture_output=True, text=True)


def env_diff(i):
    """fingerprint ของชุด i เทียบ env ของ Rec-4b · ต่างได้เฉพาะ host_sha (runner แก้ ROOT) → [key ที่ต่างนอกนั้น] · ไม่มี attempt = ToolError"""
    S = CP.load_state(rd(i))
    if sha(REF) != REF_SHA: raise S.ToolError("venue อ้างอิง sha ไม่ตรง")
    atts = S.read_attempts(rd(i))
    if not atts: raise S.ToolError(f"shard {i}: ยังไม่มี attempt")
    return [k for k in S.fp_diff(S.read_json(REF), atts) if k != "host_sha"]


def step(i, args):
    r = runner(i, *args); say(f"shard {i:02d} {' '.join(args)} rc={r.returncode}", " | ".join(l for l in r.stdout.splitlines() if l.startswith(("[run] end", "[run] label", "[run] GATE", "[run] gate"))))
    return r.returncode == 0 and any(l.startswith("[run] label verdict=OK ") or l.startswith("[run] label verdict=PASS ") for l in r.stdout.splitlines())


def seed():
    for m in ("preflight", "regress", "rg14", "pilot"):
        if not step(0, [m]): say(f"STOP seed {m}"); return 1
        if m == "preflight":
            d = env_diff(0); say("env เทียบ Rec-4b", d or "เท่ากัน (ยกเว้น host_sha)")
            if d: say("STOP env ต่างจาก Rec-4b → ต้องรัน 3 draw ใหม่ก่อน"); return 1
    say("seed end"); return 0


def tree(p):
    return {os.path.relpath(os.path.join(d, f), p): sha(os.path.join(d, f)) for d, _, fs in os.walk(p) for f in fs}


def fan(W):
    S = CP.load_state(rd(0)); atts = CP.attempts(rd(0), S)
    if [(a["mode"], a["cls"]) for a in atts] != [("preflight", "OK"), ("regress", "OK"), ("rg14", "PASS"), ("pilot", "OK")] or CP.stale(rd(0), S): say("STOP shard_00 ไม่ใช่ R-A + pilot ที่ผ่านครบ"); return 1
    t0 = tree(rd(0))
    for i in range(1, W):
        d = f"{BASE}/shard_{i:02d}"; os.mkdir(d); shutil.copytree(rd(0), rd(i), symlinks=True); shutil.copyfile(f"{BASE}/shard_00/seq", f"{d}/seq")
        if tree(rd(i)) != t0: say(f"STOP shard {i:02d}: สำเนาไม่ตรง"); return 1
    say(f"fan {W} ชุด · ไฟล์ต่อชุด {len(t0)}"); return 0


def wait_room(S, W):
    """รอทรัพยากรก่อนเรียก runner (runner gate 76 ที่ MemAvail < 8192 · load1 ≥ 14) = หลีกให้ erfx ก่อน · ไม่เริ่ม chunk ใหม่ขณะเครื่องแน่น"""
    n = 0
    while True:
        avail, load1 = S.mem_load()
        if avail >= 10240 and load1 < 13: return n
        n += 1; time.sleep(60)


def work(i, W):
    series = assign(W)[0][i]; restrict(series); S = CP.load_state(rd(i))
    if env_diff(i): say(f"STOP shard {i:02d} env"); return 1
    for v in [v for v in VARIANTS if v in CP.PLANS]:
        while True:
            st, msg, key = CP.plan_next(rd(i), variant=v)
            if st == "DONE": break
            if st != "KEY": say(f"STOP shard {i:02d} {v} {st} {msg}"); return 1
            w = wait_room(S, W)
            if w: say(f"shard {i:02d} รอเครื่องว่าง {w} นาที")
            if not step(i, ["cert_v2"] + CP.cli_args(key)): say(f"STOP shard {i:02d} {key}"); return 1
        ok, msgs = CP.plan_check(rd(i), v); say(f"shard {i:02d} check {v} {'PASS' if ok else 'FAIL'} {msgs}")
        if not ok: return 1
    say(f"shard {i:02d} end"); return 0


def start(W):
    os.makedirs(OUT, exist_ok=True)
    if any(os.path.exists(f"{OUT}/work_{i:02d}.out") for i in range(W)): say("STOP มี work_*.out แล้ว (ไม่เริ่มซ้ำเอง)"); return 1
    for i in range(W):
        with open(f"{OUT}/work_{i:02d}.out", "x") as f:
            subprocess.Popen(["/usr/bin/nice", "-n", "19", sys.executable, "-u", "-I", "-B", os.path.abspath(__file__), "work", str(i), str(W)], stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, start_new_session=True, cwd=BASE)
        time.sleep(3)
    say(f"start {W} ชุด"); return 0


def progress(i, W, S=None):
    S = S or CP.load_state(rd(i)); hist, ok, bad = CP.series_view(CP.attempts(rd(i), S), S)
    return sum(k1 - k0 for sp in ok.values() for k0, k1, _ in sp), bad


def status(W):
    bins, load = assign(W); tot = 0
    for i in range(W):
        n, bad = progress(i, W); tot += n; p = f"{OUT}/work_{i:02d}.out"
        last = ([l for l in open(p, encoding="utf-8").read().splitlines() if l.strip()] or ["-"])[-1] if os.path.exists(p) else "ยังไม่เริ่ม"
        print(f"shard {i:02d} {n}/{load[i]} bad={bad} · {last[:170]}")
    print(f"รวม {tot}/{sum(load)}"); return 0


def verify_union(per_shard):
    """per_shard = [{(v, w, c): draws ที่ผ่าน}] · ต้องเท่ากับ listed ทุก series ครั้งเดียว (= "tests run == listed" ของ erfx) → [ข้อความผิด]"""
    want = {(v, w, c): d for v, w, c, d in listed()}; msgs, seen = [], {}
    for i, got in enumerate(per_shard):
        for k, n in got.items():
            if k in seen: msgs.append(f"{k} ซ้ำในชุด {seen[k]} และ {i}")
            seen[k] = i
            if want.get(k) != n: msgs.append(f"{k} ได้ {n} ต้อง {want.get(k)}")
    return msgs + [f"{k} ขาด" for k in want if k not in seen]


def check(W):
    bins, _ = assign(W); per, fps, closures, msgs, rows = [], [], set(), [], []
    for i in range(W):
        S = CP.load_state(rd(i)); restrict(bins[i]); atts = CP.attempts(rd(i), S); _, ok, _ = CP.series_view(atts, S)
        for v in CP.PLANS:
            good, m = CP.plan_check(rd(i), v)
            if not good: msgs.append(f"shard {i:02d} {v}: {m}")
        per.append({k: CP.covered_end(sp) for k, sp in ok.items()}); fps.append(json.dumps(S.fp(atts[0]), sort_keys=True)); msgs += [f"shard {i:02d} env {d}" for d in env_diff(i)]
        for v in VARIANTS:
            d = f"{rd(i)}/repo/Scripts/ad4_cert_out_v2/{v}"
            for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
                p = f"{d}/{f}"; h = json.loads(io.open(p, encoding="utf-8").readline()[2:]); closures.add((h["closure_sha"], h["SPEC_SHA"], h["card_sha_runtime"])); rows.append((sha(p), f"shard_{i:02d}", v, f))
    msgs += verify_union(per)
    if len(set(fps)) != 1: msgs.append(f"fingerprint ต่างกันระหว่างชุด {len(set(fps))} แบบ")
    if len(closures) != 1: msgs.append(f"closure/SPEC ต่างกัน {closures}")
    if len({(v, f) for _, _, v, f in rows}) != len(rows): msgs.append("ชื่อ chunk ซ้ำข้ามชุด")
    say(f"check {'PASS' if not msgs else 'FAIL'} · draws {sum(sum(p.values()) for p in per)}/{sum(d for *_, d in listed())} · chunk {len(rows)}", msgs)
    if not msgs:
        with open(f"{OUT}/report_inputs.txt", "x") as f: f.write("".join(" ".join(r) + "\n" for r in rows))
    return 1 if msgs else 0


def selftest():
    bad = []; ok = lambda n, c: bad.append(n) if not c else None
    L = listed(); full = {(v, w, c): d for v, w, c, d in L}
    ok("listed 1900", sum(full.values()) == 1900 and len(L) == 20 and all(sum(d for v, _, _, d in L if v == x) == CP.COMP_TOTAL for x in VARIANTS))
    for W in range(1, 17):
        b, load = assign(W); ok(f"union W={W}", sorted(map(str, sum(b, []))) == sorted(map(str, full))); ok(f"load W={W}", sum(load) == 1900 and (W > 20 or min(load) > 0)); ok(f"det W={W}", assign(W) == (b, load))
    per = [{k: full[k] for k in s} for s in assign(8)[0]]; ok("union ok", verify_union(per) == [])
    k0 = next(iter(per[0]))
    a = [dict(x) for x in per]; a[0].pop(k0); ok("ขาด", verify_union(a) != [])
    a = [dict(x) for x in per]; a[1][k0] = full[k0]; ok("ซ้ำ", verify_union(a) != [])
    a = [dict(x) for x in per]; a[0][k0] -= 1; ok("ไม่ครบ", verify_union(a) != [])
    a = [dict(x) for x in per]; a[0][("c1full", "h0cal", None)] = 200; ok("นอกแผน", verify_union(a) != [])
    restrict(assign(8)[0][0]); ok("restrict", sum(n for _, n in CP.PLANS.values()) == assign(8)[1][0])
    print(f"[cert_shards] selftest {'OK' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if a[1:] == ["--selftest"]: return selftest()
    c, n = a[1] if len(a) > 1 else "", [int(x) for x in a[2:]]
    if c == "plan": b, l = assign(n[0]); [print(i, l[i], b[i]) for i in range(n[0])]; return 0
    f = {"seed": seed, "fan": fan, "work": work, "start": start, "status": status, "check": check}.get(c)
    if f is None: print(__doc__); return 2
    return f(*n)


if __name__ == "__main__": sys.exit(main(sys.argv))
