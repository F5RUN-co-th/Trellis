# -*- coding: utf-8 -*-
"""cert_plan — ตัวเลือก chunk ถัดไป + ตรวจความครบของ certify v2 ขั้น A-1 (PRIMARY c1full) และ comparators (c1restr · blk7 · freeze-commit plan §1 C1) บน .19 (spec host19_supervisor §14 A1-1′..A1-3′)
รันบน .19: `nice -n 19 python/bin/python3.11 -I -B cert_plan.py <next|check> <run_dir> [--variant c1full|c1restr|blk7] [--retry <key>]` (วางนอก run dir · ไม่ระบุ variant = c1full) ·
           ทุกคำสั่งดูทีละ variant (PLANS) · key ที่ไม่ผ่านของ variant ใดก็ตามยังหยุดทั้ง RUNDIR (judge ตัดสินทั้ง RUNDIR)
           `--selftest` / `--mutation` รันใน staging /tmp/trlrev.* ที่มี host19_state.py · host19_accept.py · ad4_card.py ข้างไฟล์นี้
กติกาทั้งหมดมาจาก host19_state ของ <run_dir>/repo/Scripts (โหลดตาม path · classify_attempt · may_spawn · key_ok · resolved · alive · post_n) ·
ไฟล์นี้อยู่นอก HOST_FILES (host19_preflight.py:31) → ไม่กระทบ host_sha · ซ้ำกับ runner/state (ประกาศ §14 A1-3′): preamble classify
host19_run.py:340-342 · เงื่อนไข stale host19_run.py:320 · re-root path ของบรรทัด [cert_v2] host19_state.py:288-289

next  → stdout `KEY <key>` + `ARGS <cli args ของ cert_v2>` · exit 0 = รัน key นี้ · 3 = A-1 ครบ (done) · 10 = มี run กำลังรัน (รอ) ·
        11 = run ค้างไม่ resolved + supervisor ตาย (kill-orphan ก่อน แล้วเรียก next ใหม่) · 12 = key ล่าสุดเป็น RETRYABLE 1 ครั้ง (บันทึก Progress Log →
        รันซ้ำด้วย --retry <key นั้น>) · 13 = หยุดรายงานวิน (RG12Collapse ใน key ที่ไม่ผ่าน · RUNDIR POST_FAIL · deadline-wall · n_rule < 1 · may_spawn ปฏิเสธ · ช่วง k ผิดรูป ·
        key ค้างนอก A-1 · ไฟล์ chunk ที่ไม่มี attempt OK ยืนยัน) · 2 = tool-error
check → ทุก series ของ A-1 มี key ที่ key_ok ครอบ [0, post_n) ต่อเนื่อง · ไม่มี key ที่ไม่ผ่าน · Σpost_n = 1,150 (card §0 N6) · ไม่มี series นอก A-1 ·
        ไม่มีไฟล์ chunk ที่ไม่มี attempt OK ยืนยัน · exit 0 PASS / 1 violation / 2 tool-error · จำนวนแถวจริงต่อ chunk = archive_check ที่ A1-5 (G-2)
"""
import os, sys, re, io, math, json, tempfile, shutil, traceback, glob, importlib.util                 # glob = mutant M21 เท่านั้น

sys.dont_write_bytecode = True                                              # exec_module ไม่เขียน __pycache__ ลง run_<x>/ แม้เรียกโดยไม่มี -B
HERE = os.path.dirname(os.path.abspath(__file__))
VARIANT = "c1full"                                                          # PRIMARY (card §0 N1a) · A-1 staging (card :88)
SERIES = [("h0cal", None), ("h0val", None), ("stable", None)] + [("flip", c) for c in range(7)] + [("h0stress", None)]   # ลำดับ A1-1′
COMP_SERIES = [x for x in SERIES if x[0] != "h0stress"]                     # comparators ไม่มี h0stress (h0stress ของ variant ≠ c1full = contingency N5(2) · host19_state.py post_env/check_key)
A1_TOTAL = 1150                                                             # card :88 "h0cal 200 + h0val 200 + probe 200 + H1 350 + stress 200 = 1,150"
COMP_TOTAL = 950                                                            # card :88 comparators 1,900 draws / 2 variant = 200·3 + 50·7
PLANS = {"c1full": (SERIES, A1_TOTAL), "c1restr": (COMP_SERIES, COMP_TOTAL), "blk7": (COMP_SERIES, COMP_TOTAL)}
MARGIN, N_MAX = 1.33, 25                                                    # A1-2′: margin ที่ Claude เลือก · chunk ปกติ 25 draws
RE_SPD = re.compile(r" · (\d+(?:\.\d+)?) s/draw\s*$")                      # ท้ายบรรทัด [cert_v2] (ad4_card.py:578)
EX = {"KEY": 0, "DONE": 3, "WAIT": 10, "KILL_ORPHAN": 11, "RETRY": 12, "WIN": 13, "TOOL": 2}
_LOADED = {}


def load_state(rd):
    """host19_state ของ RUNDIR โหลดตาม path (ไม่ผ่าน sys.modules → ไม่ได้สำเนาอื่นที่ import ไว้ก่อน) · 1 module ต่อ rd ต่อ process"""
    want = os.path.realpath(os.path.join(rd, "repo", "Scripts", "host19_state.py"))
    if want not in _LOADED:
        spec = importlib.util.spec_from_file_location("host19_state_rd", want)
        S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
        _LOADED[want] = S
    return _LOADED[want]


def key_of(w, c, k0, k1, variant=VARIANT): return f"{variant}/{w}/{'-' if c is None else c}/{k0}/{k1}"


def cli_args(key):
    v, w, c, k0, k1 = key.split("/")
    return [v, w] + ([] if c == "-" else [c]) + [k0, k1]


def n_rule(s, S):
    """A1-2′: n สูงสุดที่ MARGIN·s·n ≤ BASE + PER·n (G-1 host19_state.py:47) · cap ที่ N_MAX · < 1 = ไม่มี n ที่ผ่าน"""
    d = MARGIN * s - S.POST_WALL_PER_DRAW
    return N_MAX if d <= 0 else min(N_MAX, math.floor(S.POST_WALL_BASE / d))


def s_draw(a, S):
    """s/draw จากบรรทัด [cert_v2] ของ attempt (chunk_attested ยืนยันแล้วว่ามี 1 บรรทัด) → float · ไม่พบ → ToolError"""
    for l in a["lines"]:
        if S.RE_CHUNK.match(l):
            m = RE_SPD.search(l)
            if m: return float(m.group(1))
    raise S.ToolError(f"{os.path.basename(a['path'])}: ไม่มี s/draw ในบรรทัด [cert_v2]")


def stale(rd, S):
    """เงื่อนไขชุดเดียวกับ stale_check (host19_run.py:316-321) → None | "WAIT" | "KILL_ORPHAN" """
    p = S.run_path(rd, "current")
    if not os.path.exists(p): return None
    cur = S.read_json(p); rid = cur.get("run_id")
    if not rid or S.resolved(rd, rid): return None
    return "WAIT" if S.alive(cur["sup_pid"], cur["sup_starttime"], cur["boot_id"]) else "KILL_ORPHAN"


def attempts(rd, S):
    """preamble เดียวกับ runner gates() (host19_run.py:340-342)"""
    gs, os_ = S.read_gates(rd), S.read_orphans(rd)
    atts = S.read_attempts(rd)
    for a in atts: a["cls"] = S.classify_attempt(a, rd, gs, os_)[0]
    return atts


def series_view(atts, S):
    """→ (hist {key: [a…]} ของ cert_v2 ทั้ง RUNDIR, ok {(v,w,c): [(k0,k1,a_ok)] เรียง k0}, bad [(key, cls)])"""
    hist = {}
    for a in atts:
        if a["mode"] == "cert_v2": hist.setdefault(a["args"], []).append(a)
    ok, bad = {}, []
    for k, xs in hist.items():
        cls = [x["cls"] for x in xs]
        v, w, c, k0, k1 = S.parse_key(k)
        if S.key_ok(cls): ok.setdefault((v, w, c), []).append((k0, k1, xs[-1]))
        else: bad.append((k, cls))
    for v in ok.values(): v.sort(key=lambda t: t[0])
    return hist, ok, bad


def exc_types(xs, S):
    """ชนิด exception ของ Traceback ตัวสุดท้ายของทุก attempt (S.last_exc host19_state.py:270-277) · ไม่มี Traceback → "-" · หาชนิดไม่ได้ → "?" ·
    ไม่แสดงข้อความของ exception (§14)"""
    return [S.last_exc(x["lines"])[0] or "-" for x in xs]


def typed(keys, hist, S):
    """[(key, cls)] → [(key, cls, ชนิดของทุก attempt)] · รูปเดียวของทุกข้อความที่รายงาน key ที่ไม่ผ่าน key_ok (next · check)"""
    return [(k, cls, exc_types(hist[k], S)) for k, cls in keys]


def rg12_split(bad, hist, S):
    """key ที่ไม่ผ่าน key_ok ที่มี attempt ใดเป็น RG12Collapse → (fail_loud, odd) แยกตาม RG12_NORAISE_WORLDS ของ card ใน rd (AST · ad4_card.py:49,346-347) ·
    world ∉ NORAISE = FAIL-loud (§14 (ข) ห้ามรันใหม่) · ∈ NORAISE = card ไม่ raise ใน world นี้ = ผิดปกติ"""
    rg = [t for t in typed(bad, hist, S) if "RG12Collapse" in t[2]]
    if not rg: return [], []
    nr = S.card_consts(["RG12_NORAISE_WORLDS"], S.card_ast())["RG12_NORAISE_WORLDS"]
    return [t for t in rg if S.parse_key(t[0])[1] not in nr], [t for t in rg if S.parse_key(t[0])[1] in nr]


def unattested(rd, atts, S):
    """ชื่อลงท้าย .csv ในทุก subdir ของ ad4_cert_out_v2/ ที่ไม่มี attempt post-B ที่ OK ยืนยันด้วยบรรทัด [cert_v2] (re-root แบบ chunk_attested) → [rel path]
    ไม่สร้างชื่อ chunk เอง (หลักเดียวกับ host19_accept.py:110) · ไฟล์แบบนี้ = ถูกตัดหลัง os.replace (ad4_card.py:577-578) หรือไฟล์แปลกปลอม ·
    spawn key ชื่อเดียวกันชน assert ad4_card.py:555 · read_chunks (ad4_card.py:585-590) อ่านทุกชื่อ .csv ใน dir ของ variant (listdir รวม dotfile) →
    ที่นี่ไล่ทุก subdir (มากกว่า read_chunks · ส่วนเกิน = fail-closed) · root มีไฟล์ด้วย (regress_receipt.json) → ข้าม entry ที่ไม่ใช่ dir · *.csv.tmp ไม่นับ (§14)"""
    root = os.path.join(rd, "repo", "Scripts", "ad4_cert_out_v2")
    if not os.path.isdir(root): return []                                   # เหมือน ad4_card.py:584
    seen = set()
    for a in atts:
        if a["mode"] not in S.POST_MODES or a["cls"] != "OK": continue
        for l in a["lines"]:
            m = S.RE_CHUNK.match(l)
            if m and S.CERT_SUFFIX in m.group(6):
                seen.add(os.path.realpath(os.path.join(root, *m.group(6).split(S.CERT_SUFFIX, 1)[1].split("/"))))
    out = []
    for d in os.listdir(root):
        if not os.path.isdir(os.path.join(root, d)): continue
        for fn in os.listdir(os.path.join(root, d)):
            if fn.endswith(".csv") and os.path.realpath(os.path.join(root, d, fn)) not in seen: out.append(f"{d}/{fn}")
    return sorted(out)


def covered_end(spans):
    """ช่วงที่ key_ok ต้องต่อกันจาก 0 → k สิ้นสุด · มีช่องว่าง → None"""
    end = 0
    for k0, k1, _ in spans:
        if k0 != end: return None
        end = k1
    return end


def plan_next(rd, retry=None, variant=VARIANT):
    """→ (สถานะ ∈ EX, ข้อความ, key|None) · ลำดับ: stale → RG12Collapse ใน key ที่ไม่ผ่าน → key ที่ตาย/ค้าง → key ถัดไป → ไฟล์ chunk ไม่มีผู้ยืนยัน → may_spawn → RETRY/KEY"""
    S = load_state(rd); series = PLANS[variant][0]
    st = stale(rd, S)
    if st == "WAIT": return "WAIT", "มี run กำลังรัน (current ไม่ resolved · supervisor alive) · รอ", None
    if st == "KILL_ORPHAN": return "KILL_ORPHAN", "run ค้างไม่ resolved · supervisor ตาย → host19_run.py <rd> kill-orphan ก่อน แล้วเรียก next ใหม่", None
    atts = attempts(rd, S)
    hist, ok, bad = series_view(atts, S)
    pend = [(k, cls) for k, cls in bad if len(cls) == 1 and cls[0] in S.RETRYABLE]
    dead = [(k, cls) for k, cls in bad if (k, cls) not in pend]
    fl, odd = rg12_split(bad, hist, S)                                      # ก่อน dead/pend: ครอบทุก key ที่ไม่ผ่าน (key ตาย · ค้าง · ค้างหลายตัว)
    if fl or odd:
        return "WIN", ("RG12Collapse ใน key ที่ไม่ผ่าน key_ok · "
                       + (f"FAIL-loud {fl} → (ข) ห้ามรันใหม่ทั้ง retry และ run dir ใหม่ (§14) · " if fl else "")
                       + (f"world ∈ RG12_NORAISE_WORLDS {odd} = ผิดปกติ (card ไม่ raise ใน world นี้) → วินตัดสิน · " if odd else "")
                       + f"key ที่ไม่ผ่านทั้งหมด {typed(bad, hist, S)} → รายงานวิน"), None
    if dead: return "WIN", f"RUNDIR POST_FAIL (judge ทั้ง RUNDIR · host19_state.py:494-506): {typed(dead, hist, S)} → รายงานวิน", None
    pending = None
    if pend:
        k, cls = pend[0]
        e = hist[k][-1]["end"]; cause = e["cause"] if e else "no-end-line"
        if len(pend) > 1: return "WIN", f"key ที่รอรันซ้ำมากกว่า 1 ตัว {typed(pend, hist, S)} → รายงานวิน", None
        v, w, c, _, _ = S.parse_key(k)
        if v != variant or (w, c) not in series: return "WIN", f"{k}: {cls[0]} {exc_types(hist[k], S)} อยู่นอกแผนของ {variant} → รายงานวิน", None
        if cause == "deadline-wall": return "WIN", f"{k}: {cls[0]} {exc_types(hist[k], S)} cause=deadline-wall · รันซ้ำ = cap เดิม (post_deadline) → รายงานวิน", None
        key = pending = k
    else:
        if retry is not None: return "WIN", f"--retry {retry} แต่ไม่มี key ที่รอรันซ้ำ", None
        ends = {}
        for w, c in series:
            e = covered_end(ok.get((variant, w, c), []))
            if e is None: return "WIN", f"{variant}/{w}/{c}: ช่วง k ที่ OK ไม่ต่อเนื่องหรือทับกัน (ต้องต่อกันจาก 0)", None
            ends[(w, c)] = e
        key = next((key_of(w, c, 0, 1, variant) for w, c in series if ends[(w, c)] == 0), None)        # phase 1
        if key is None:                                                                         # phase 2
            for w, c in series:
                n_w, end = S.post_n(w), ends[(w, c)]
                if end > n_w: return "WIN", f"{w}/{c}: ครอบถึง {end} > N {n_w}", None
                if end == n_w: continue
                s = s_draw(ok[(variant, w, c)][-1][2], S); n = n_rule(s, S)
                if n < 1: return "WIN", f"{w}/{c}: s/draw {s} → n_rule {n} < 1 (G-1 cap · runner FROZEN) → รายงานวิน", None
                key = key_of(w, c, end, end + min(n, n_w - end), variant); break
        if key is None: return "DONE", f"{variant} ครบทุก series", None
    stray = unattested(rd, atts, S)
    if stray:                                                               # record ไม่เปลี่ยน (คืนก่อน may_spawn) · ไม่อ้างว่าไฟล์เป็นของ key ไหน · code ไม่เลือกทางให้
        state = (f"key ค้าง {typed(pend, hist, S)} ยังไม่ใช้สิทธิ์ retry" if pending is not None else "ไม่มี key ค้าง")
        opts = "(ก) ลบไฟล์แล้ว retry" if pending is not None else "(ก) ลบไฟล์"
        return "WIN", (f"ไฟล์ chunk ที่ไม่มี attempt OK ยืนยัน {stray} · {state} · spawn ชื่อเดียวกันจะชน assert ad4_card.py:555 → INVALID → "
                       f"RUNDIR POST_FAIL · ทางเลือกของวิน: {opts} (ข) run dir ใหม่ → รายงานวิน"), None
    good, why = S.may_spawn("cert_v2", key, atts)
    if not good: return "WIN", f"may_spawn ปฏิเสธ {key}: {why}" + (f" · key ค้าง {typed(pend, hist, S)}" if pending is not None else ""), None
    if pending is not None and retry != pending:
        return "RETRY", f"{pending}: {pend[0][1][0]} {exc_types(hist[pending], S)} cause={cause} → บันทึก Progress Log ก่อน แล้ว next <run_dir> --variant {variant} --retry {pending}", pending
    return "KEY", "", key


def plan_check(rd, variant=VARIANT):
    """→ (ok, [ข้อความ])"""
    S = load_state(rd); series, want_n = PLANS[variant]
    total_n = sum(S.post_n(w) for w, _ in series)
    if total_n != want_n: raise S.ToolError(f"ผลรวม post_n ของ {variant} = {total_n} ≠ {want_n} (card :88)")
    if stale(rd, S): return False, ["run/current ไม่ resolved"]
    atts = attempts(rd, S)
    hist, ok, bad = series_view(atts, S)
    msgs = [f"key ไม่ผ่าน key_ok: {k} {cls} {types}" for k, cls, types in typed(bad, hist, S)]
    rows = 0
    for w, c in series:
        e, n_w = covered_end(ok.get((variant, w, c), [])), S.post_n(w)
        if e is None: msgs.append(f"{variant}/{w}/{c}: ช่วง k ที่ OK ไม่ต่อเนื่องหรือทับกัน (ต้องต่อกันจาก 0 ถึง N {n_w})")
        elif e != n_w: msgs.append(f"{variant}/{w}/{c}: ครอบ {e} ต้องเท่า N {n_w}")
        else: rows += e
    extra = sorted((t for t in ok if (t[0] == variant and t[1:] not in series) or t[0] not in PLANS), key=str)   # series ของ variant อื่นใน PLANS = ตรวจด้วย --variant นั้น
    if extra: msgs.append(f"series นอกแผน: {extra}")
    stray = unattested(rd, atts, S)
    if stray: msgs.append(f"ไฟล์ chunk ที่ไม่มี attempt OK ยืนยัน: {stray}")
    return not msgs, msgs or [f"{variant} ครบ {rows} draws (ช่วง k) · {len(series)} series"]


def parse_opts(cmd, args):
    """→ (opts, เหตุที่ไม่รับ|None) · token ที่ไม่รู้จัก/ซ้ำ/ไม่มีค่า = ไม่รับ: ห้ามตกไปใช้ค่า default (c1full) เงียบๆ"""
    allowed = {"next": ("--variant", "--retry"), "check": ("--variant",)}[cmd]; opts = {}
    for i in range(0, len(args), 2):
        name, val = args[i], (args[i + 1] if i + 1 < len(args) else "")
        if name not in allowed: return {}, f"{cmd} ไม่รับ argument {name!r}"
        if name in opts: return {}, f"{name} ซ้ำ"
        if not val or val.startswith("--"): return {}, f"{name} ต้องมีค่า"
        opts[name] = val
    if opts.get("--variant", VARIANT) not in PLANS: return {}, f"--variant ต้องเป็น {'|'.join(PLANS)}"
    return opts, None


# ============================ selftest (staging /tmp/trlrev.* · fixture ใน tmp · LOG/chunk ผ่าน builder ของ host19_accept) ============================
def selftest():
    sys.path.insert(0, HERE)
    import host19_state as H                                                # สำเนาข้างไฟล์นี้ = ใช้สร้าง fixture เท่านั้น · การตัดสินใช้ load_state(root)
    import host19_accept as A
    out, idbad = [], []                                                     # out = (id, label, good) · id = ชื่อที่ MUTATIONS อ้าง (เทียบตรงตัว)
    def ok(cid, label, fn):
        if "[" in cid or "]" in cid or any(cid == o[0] for o in out): idbad.append(cid); return    # id ห้ามมี [ ] (parse ของ mutation) · ห้ามซ้ำ
        try: good, info = fn()
        except Exception as e: good, info = False, f"{type(e).__name__}: {e}"
        out.append((cid, label + ("" if good else f" · ได้ {info}"), bool(good)))
    for s, n in ((197.0, 25), (451.1, 25), (451.2, 25), (559.3, 25), (559.5, 24), (1000.0, 4), (3157.8, 1), (3157.9, 0), (4200.0, 0)):
        ok(f"n_rule({s})", f"n_rule({s})={n}", lambda s=s, n=n: (n_rule(s, H) == n, n_rule(s, H)))

    def mk(card=None):
        root = tempfile.mkdtemp(prefix="trlrev.cp.", dir="/tmp")
        os.makedirs(os.path.join(root, "run")); os.makedirs(os.path.join(root, "repo", "Scripts"))
        for f in ("host19_state.py", "ad4_card.py"): shutil.copy(os.path.join(HERE, f), os.path.join(root, "repo", "Scripts", f))
        if card:
            p = os.path.join(root, "repo", "Scripts", "ad4_card.py"); src = io.open(p, encoding="utf-8").read()
            assert src.count(card[0]) == 1, f"fixture card: {card[0]!r} ต้องพบ 1 ที่"
            io.open(p, "w", encoding="utf-8", newline="\n").write(src.replace(card[0], card[1]))
        A._log(root, "preflight.1.log", "preflight", 1, ["[preflight] PASS"]); A._log(root, "regress.1.log", "regress", 2, ["[regress] RG1-RG13 · RG15 PASS · RG14 SKIPPED"])   # ลำดับ B ครบแบบของจริง (may_spawn ตรวจทั้งลำดับ)
        A._log(root, "rg14.1.log", "rg14", 3, ["[RG14] PASS (ไม่ raise)"])
        A._post(root, "pilot.1.log", 4, H.PILOT_KEY)
        co = os.path.join(root, "repo", "Scripts", "ad4_cert_out_v2"); os.makedirs(os.path.join(co, "rg14"), exist_ok=True)   # root จริงมีไฟล์ + rg14/ (ls .19 10-26)
        for p in (os.path.join(co, "regress_receipt.json"), os.path.join(co, "rg14", "checkpoint_v6.json")): io.open(p, "w", encoding="utf-8").write("{}")
        return root, [5]

    def rm(root):
        _LOADED.pop(os.path.realpath(os.path.join(root, "repo", "Scripts", "host19_state.py")), None); shutil.rmtree(root)

    def put(root, seq, key, kind="ok", s=197.0, **kw):
        """kind ok = บรรทัด [cert_v2] พร้อม s/draw ที่กำหนด + ไฟล์ chunk · อื่น = A._post kind เดิม · → run_id (= u<seq> ของ A._log)"""
        n = seq[0]; seq[0] += 1; name = f"cert_v2.{n}.log"
        if kind != "ok": A._post(root, name, n, key, kind=kind, **kw); return f"u{n}"
        v, w, c, k0, k1 = H.parse_key(key)
        fname = f"{w}_{k0}_{k1}.csv" if c is None else f"{w}_c{c}_{k0}_{k1}.csv"            # ชื่อของ fixture เท่านั้น (cert_plan ไม่สร้างชื่อ)
        stray(root, f"{v}/{fname}")
        return A._log(root, name, "cert_v2", n, [f"[cert_v2] {v}/{w} cell={c} draws {k0}..{k1 - 1} → {A.CHUNK_ROOT_19}{v}/{fname} · {s} s/draw"], args=key)

    def tb(root, seq, key, exc, **kw):
        """attempt ที่มี Traceback ของ exc (A._log ตรง · builder ของ _post ไม่มี body) · kw = rc/cause ของ end line"""
        n = seq[0]; seq[0] += 1
        return A._log(root, f"cert_v2.{n}.log", "cert_v2", n, ["Traceback (most recent call last):", f"{exc}: x"], args=key, **kw)

    def stray(root, rel):
        d = os.path.join(root, "repo", "Scripts", "ad4_cert_out_v2", *rel.split("/")[:-1]); os.makedirs(d, exist_ok=True)
        io.open(os.path.join(d, rel.split("/")[-1]), "w", encoding="utf-8", newline="\n").write("# x\n# schema: k\n")

    def want_series(variant):                                               # รายการคาดหวังของ test เอง (card :88 · N5(2)) · ไม่อ่าน PLANS/SERIES เพื่อไม่ให้ข้อมูลทดสอบผิดตาม code
        base = [("h0cal", None), ("h0val", None), ("stable", None), ("flip", 0), ("flip", 1), ("flip", 2), ("flip", 3), ("flip", 4), ("flip", 5), ("flip", 6)]
        return base + ([("h0stress", None)] if variant == "c1full" else [])

    def phase1(root, seq, s=197.0, s_of=None, variant=VARIANT):
        for w, c in want_series(variant): put(root, seq, key_of(w, c, 0, 1, variant), s=(s_of or {}).get((w, c), s))

    def done(r, q, variant=VARIANT):
        phase1(r, q, variant=variant)
        for w, c in want_series(variant): put(r, q, key_of(w, c, 1, H.post_n(w), variant))

    def case(name, build, want, want_key=None, retry=None, sub=None, absent=None, card=None, variant=VARIANT):
        def fn():                                                           # sub = ต้องมีทุกข้อความ · absent = ต้องไม่มี (str/tuple) · card = แก้ card ของ rd (mk)
            root, seq = mk(card)
            try:
                build(root, seq)
                st, msg, key = plan_next(root, retry, variant)
                tup = lambda x: (x,) if isinstance(x, str) else x
                return (st == want and (want_key is None or key == want_key) and (sub is None or all(x in msg for x in tup(sub)))
                        and (absent is None or not any(x in msg for x in tup(absent)))), f"{st} {key} {msg}"
            finally: rm(root)
        ok(f"next {name}", f"next {name} → {want}{'' if want_key is None else ' ' + want_key}", fn)

    case("empty", lambda r, q: None, "KEY", "c1full/h0cal/-/0/1")
    case("phase1-h0val", lambda r, q: put(r, q, "c1full/h0cal/-/0/1"), "KEY", "c1full/h0val/-/0/1")
    case("phase1-flip", lambda r, q: [put(r, q, key_of(w, c, 0, 1)) for w, c in SERIES[:3]], "KEY", "c1full/flip/0/0/1")
    case("phase2-first", phase1, "KEY", "c1full/h0cal/-/1/26")
    case("phase2-s1000", lambda r, q: phase1(r, q, s=1000.0), "KEY", "c1full/h0cal/-/1/5")
    case("phase2-s3157.8", lambda r, q: phase1(r, q, s=3157.8), "KEY", "c1full/h0cal/-/1/2")
    case("phase2-s3200", lambda r, q: phase1(r, q, s=3200.0), "WIN", sub="n_rule 0 < 1")
    case("s-latest-within", lambda r, q: (phase1(r, q), put(r, q, "c1full/h0cal/-/1/26", s=1000.0)), "KEY", "c1full/h0cal/-/26/30")
    def own_series(r, q):
        phase1(r, q, s_of={("h0val", None): 1000.0}); put(r, q, "c1full/h0cal/-/1/200")
    case("s-own-series", own_series, "KEY", "c1full/h0val/-/1/5")
    def tail_flip(r, q):
        phase1(r, q)
        for w, c in SERIES:
            if w != "flip" or c != 0: put(r, q, key_of(w, c, 1, H.post_n(w)))
        put(r, q, "c1full/flip/0/1/26")
    case("last-chunk N-k0", tail_flip, "KEY", "c1full/flip/0/26/50")
    case("next-series", lambda r, q: (phase1(r, q), put(r, q, "c1full/h0cal/-/1/200")), "KEY", "c1full/h0val/-/1/26")
    case("done", done, "DONE")
    cut = lambda r, q: (phase1(r, q), put(r, q, "c1full/h0cal/-/1/26", kind="cut_signal"))
    case("cut-retry", cut, "RETRY", "c1full/h0cal/-/1/26", sub="cause=signal")
    case("cut-retry-ok", cut, "KEY", "c1full/h0cal/-/1/26", retry="c1full/h0cal/-/1/26")
    case("cut-retry-wrongkey", cut, "RETRY", retry="c1full/h0cal/-/1/25")
    case("abort-retry", lambda r, q: (phase1(r, q), put(r, q, "c1full/h0cal/-/1/26", kind="abort")), "RETRY", "c1full/h0cal/-/1/26", sub="cause=abort")
    case("retry-without-pending", phase1, "WIN", retry="c1full/h0cal/-/1/26", sub="ไม่มี key ที่รอรันซ้ำ")
    case("deadline-wall", lambda r, q: (phase1(r, q), put(r, q, "c1full/h0cal/-/1/26", kind="cut_wall")), "WIN", sub="deadline-wall")
    case("two-pending", lambda r, q: (cut(r, q), put(r, q, "c1full/h0val/-/1/26", kind="cut_signal")), "WIN", sub="มากกว่า 1")
    case("pending-outside-A1", lambda r, q: (phase1(r, q), put(r, q, "c1restr/h0cal/-/0/1", kind="cut_signal")), "WIN", sub="นอกแผนของ c1full")
    case("cut-chunk-exists", lambda r, q: (cut(r, q), stray(r, "c1full/h0cal_1_26.csv")), "WIN",
         sub=("c1full/h0cal_1_26.csv", "key ค้าง [('c1full/h0cal/-/1/26', ['CUT'], ['-'])] ยังไม่ใช้สิทธิ์ retry", "(ก) ลบไฟล์แล้ว retry (ข)"))
    case("assert-cut-chunk-exists", lambda r, q: (phase1(r, q), tb(r, q, "c1full/h0cal/-/1/26", "AssertionError", rc=143, cause="signal"),
                                                  stray(r, "c1full/h0cal_1_26.csv")), "WIN", sub=("h0cal_1_26.csv", "'AssertionError'", "(ก) ลบไฟล์แล้ว retry"))
    case("cut-chunk-exists-retry", lambda r, q: (cut(r, q), stray(r, "c1full/h0cal_1_26.csv")), "WIN", retry="c1full/h0cal/-/1/26", sub="h0cal_1_26.csv")
    case("cut-chunk-exists-flip", lambda r, q: (phase1(r, q), [put(r, q, key_of(w, c, 1, H.post_n(w))) for w, c in SERIES[:3]],
                                                 put(r, q, "c1full/flip/0/1/26", kind="cut_signal"), stray(r, "c1full/flip_c0_1_26.csv")),
         "WIN", sub="flip_c0_1_26.csv")
    case("stray-no-attempt", lambda r, q: stray(r, "c1full/h0val_0_1.csv"), "WIN", sub=("c1full/h0val_0_1.csv", "ไม่มี key ค้าง", "(ก) ลบไฟล์ (ข)"))
    case("stray-dotfile", lambda r, q: (phase1(r, q), stray(r, "c1full/.x.csv")), "WIN", sub="c1full/.x.csv")              # read_chunks อ่าน dotfile (listdir)
    case("stray-rg14", lambda r, q: (phase1(r, q), stray(r, "rg14/x.csv")), "WIN", sub="rg14/x.csv")                      # นอก dir ของ variant = fail-closed
    def retry_blocked(r, q):
        cut(r, q); A._log(r, f"preflight.{q[0]}.log", "preflight", q[0], []); q[0] += 1
    case("retry-blocked-by-may_spawn", retry_blocked, "WIN", sub=("may_spawn ปฏิเสธ", "key ค้าง [('c1full/h0cal/-/1/26', ['CUT'], ['-'])]"))
    case("dead-outside-A1", lambda r, q: (phase1(r, q), put(r, q, "c1restr/h0cal/-/0/1", kind="rc1")), "WIN", sub="POST_FAIL")   # key ตายจากนอก A-1 · ไม่อยู่บน frontier
    case("invalid", lambda r, q: (phase1(r, q), put(r, q, "c1full/h0cal/-/1/26", kind="rc1")), "WIN", sub="POST_FAIL")
    case("cut-cut", lambda r, q: (cut(r, q), put(r, q, "c1full/h0cal/-/1/26", kind="cut_signal")), "WIN", sub="POST_FAIL")
    case("infra-ok", lambda r, q: (phase1(r, q), put(r, q, "c1full/h0cal/-/1/26", kind="infra"), put(r, q, "c1full/h0cal/-/1/26")),
         "KEY", "c1full/h0cal/-/26/51")
    case("gap", lambda r, q: (put(r, q, "c1full/h0cal/-/0/1"), put(r, q, "c1full/h0cal/-/2/3")), "WIN", sub="ไม่ต่อเนื่อง")
    FL = "(ข) ห้ามรันใหม่"                                                  # marker ของข้อความ FAIL-loud (§14 (ข))
    st1 = "c1full/stable/-/1/26"
    case("dead-rg12", lambda r, q: (phase1(r, q), tb(r, q, st1, "RG12Collapse", rc=1)), "WIN", sub=(FL, "'RG12Collapse'"), absent="ผิดปกติ")
    case("dead-assert", lambda r, q: (phase1(r, q), tb(r, q, st1, "AssertionError", rc=1)), "WIN", sub=("POST_FAIL", "'AssertionError'"))
    case("dead-rg12-then-ok", lambda r, q: (phase1(r, q), tb(r, q, st1, "RG12Collapse", rc=1), put(r, q, st1)), "WIN", sub=FL)
    case("pending-rg12-cut", lambda r, q: (phase1(r, q), tb(r, q, st1, "RG12Collapse", rc=143, cause="signal")), "WIN", sub=FL)   # CUT (i) host19_state.py:403
    case("pending-assert-cut", lambda r, q: (phase1(r, q), tb(r, q, "c1full/h0cal/-/1/26", "AssertionError", rc=143, cause="signal")),
         "RETRY", "c1full/h0cal/-/1/26", sub=("cause=signal", "'AssertionError'"))
    case("dead-assert+pending-rg12", lambda r, q: (phase1(r, q), tb(r, q, "c1full/h0cal/-/1/26", "AssertionError", rc=1),
                                                   tb(r, q, st1, "RG12Collapse", rc=143, cause="signal")), "WIN", sub=FL)
    case("two-pending-rg12", lambda r, q: (cut(r, q), tb(r, q, st1, "RG12Collapse", rc=143, cause="signal")), "WIN", sub=FL)
    case("rg12-noraise-world", lambda r, q: (phase1(r, q), tb(r, q, "c1full/h0cal/-/1/26", "RG12Collapse", rc=1)), "WIN", sub="ผิดปกติ", absent=FL)
    case("rg12-noraise-from-rd-card", lambda r, q: (phase1(r, q), tb(r, q, "c1full/h0cal/-/1/26", "RG12Collapse", rc=1)), "WIN",
         sub=FL, absent="ผิดปกติ", card=('RG12_NORAISE_WORLDS = ("h0cal", ', "RG12_NORAISE_WORLDS = ("))   # NORAISE มาจาก card ของ rd (ไม่ใช่ข้างไฟล์ · ไม่ hard-code)
    def died(r, q, alive, key="c1full/h0cal/-/1/26", pre=phase1):
        pre(r, q); rid = put(r, q, key, kind="died")
        st = H.read_stat(os.getpid())["starttime"]
        H.write_json_atomic(H.run_path(r, "current"), {"run_id": rid, "state": "running", "sup_pid": os.getpid(),
                            "sup_starttime": st if alive else st + 1, "boot_id": H.boot_id()})
    case("current-alive", lambda r, q: died(r, q, True), "WAIT")
    case("current-dead", lambda r, q: died(r, q, False), "KILL_ORPHAN")
    def died_resolved(r, q):
        died(r, q, False)
        H.write_json_atomic(H.run_path(r, "orphan.x.0.rec"), {"id": json.load(open(H.run_path(r, "current")))["run_id"], "targets": [], "boot_id": "b-other"})
    case("died-after-kill-orphan-reboot", died_resolved, "RETRY", "c1full/h0cal/-/1/26", sub="cause=no-end-line")
    def nopilot(r, q):                                                      # ไม่มี pilot ทั้ง LOG และ chunk (chunk เหลือ = ไฟล์ไม่มีผู้ยืนยัน · case stray)
        os.remove(H.run_path(r, "pilot.1.log")); os.remove(os.path.join(r, "repo", "Scripts", "ad4_cert_out_v2", "c1full", "h0pilot_0_30.csv"))
    case("may_spawn-nopilot", nopilot, "WIN", sub="may_spawn ปฏิเสธ")
    case("pilot-log-gone-chunk-stays", lambda r, q: os.remove(H.run_path(r, "pilot.1.log")), "WIN", sub="h0pilot_0_30.csv")

    def ccase(name, build, want, sub=None, card=None, variant=VARIANT):
        def fn():
            root, seq = mk(card)
            try:
                build(root, seq)
                if want == "TOOL":
                    try: plan_check(root, variant)
                    except load_state(root).ToolError as e: return sub in str(e), f"ToolError {e}"
                    return False, "ไม่ raise"
                good_, msgs = plan_check(root, variant)
                return good_ == want and (sub is None or any(sub in m for m in msgs)), f"{good_} {msgs}"
            finally: rm(root)
        ok(f"check {name}", f"check {name} → {want}", fn)
    ccase("done", done, True)
    def missing_tail(r, q):
        phase1(r, q)
        for w, c in SERIES: put(r, q, key_of(w, c, 1, H.post_n(w) - (1 if w == "stable" else 0)))
    ccase("missing tail", missing_tail, False, sub="stable")
    ccase("bad key", lambda r, q: (done(r, q), put(r, q, "c1full/h0cal/-/200/201", kind="rc1")), False, sub="key_ok")
    ccase("phase1 only", phase1, False, sub="ครอบ 1")
    def gap(r, q):
        phase1(r, q)
        for w, c in SERIES: put(r, q, key_of(w, c, 2 if w == "h0cal" else 1, H.post_n(w)))
    ccase("gap", gap, False, sub="h0cal/None: ช่วง k ที่ OK ไม่ต่อเนื่องหรือทับกัน")
    ccase("sum-not-1150", done, "TOOL", sub="1154 ≠ 1150", card=("CERT_N = 200\n", "CERT_N = 201\n"))   # card ของ rd เท่านั้น (H อ่าน card ข้างตัว = 200)
    ccase("outside-A1", lambda r, q: (done(r, q), put(r, q, "bogus/h0cal/-/0/1")), False, sub="นอกแผน")
    def cur_nolog(r, q):                                                    # ครบทุก series + current ชี้ run_id ที่ไม่มี LOG · supervisor ตาย (ไม่มี key ไม่ผ่านปน)
        done(r, q); st = H.read_stat(os.getpid())["starttime"]
        H.write_json_atomic(H.run_path(r, "current"), {"run_id": "u999", "state": "running", "sup_pid": os.getpid(),
                            "sup_starttime": st + 1, "boot_id": H.boot_id()})
    ccase("current-unresolved", cur_nolog, False, sub="current")
    ccase("dead-rg12", lambda r, q: (done(r, q), tb(r, q, "c1full/stable/-/200/201", "RG12Collapse", rc=1)), False, sub="'RG12Collapse'")
    ccase("dead-assert", lambda r, q: (done(r, q), tb(r, q, "c1full/stable/-/200/201", "AssertionError", rc=1)), False, sub="'AssertionError'")
    ccase("stray-chunk", lambda r, q: (done(r, q), stray(r, "c1full/h0val_200_201.csv")), False, sub="h0val_200_201.csv")
    ccase("stray-dotfile", lambda r, q: (done(r, q), stray(r, "c1full/.y.csv")), False, sub="c1full/.y.csv")

    # comparators (freeze-commit plan §1 C1 · F2 · K6)
    both = lambda r, q: (done(r, q), done(r, q, "c1restr"))
    case("comp-empty", done, "KEY", "c1restr/h0cal/-/0/1", variant="c1restr")
    case("comp-phase1-flip", lambda r, q: (done(r, q), [put(r, q, key_of(w, c, 0, 1, "c1restr")) for w, c in COMP_SERIES[:3]]), "KEY", "c1restr/flip/0/0/1", variant="c1restr")
    case("comp-phase2", lambda r, q: (done(r, q), phase1(r, q, variant="c1restr")), "KEY", "c1restr/h0cal/-/1/26", variant="c1restr")
    case("comp-s-own-variant", lambda r, q: (done(r, q), phase1(r, q, s=1000.0, variant="blk7")), "KEY", "blk7/h0cal/-/1/5", variant="blk7")
    case("comp-done-no-stress", both, "DONE", variant="c1restr", sub="c1restr ครบ")
    case("comp-c1full-still-done", both, "DONE", sub="c1full ครบ")
    case("comp-second-variant", both, "KEY", "blk7/h0cal/-/0/1", variant="blk7")
    comp_cut = lambda r, q: (done(r, q), phase1(r, q, variant="c1restr"), put(r, q, "c1restr/h0cal/-/1/26", kind="cut_signal"))
    case("comp-retry", comp_cut, "RETRY", "c1restr/h0cal/-/1/26", variant="c1restr")
    case("comp-pending-other-variant", comp_cut, "WIN", variant="blk7", sub="นอกแผนของ blk7")
    ccase("comp-done", both, True, variant="c1restr", sub="ครบ 950 draws (ช่วง k) · 10 series")
    ccase("comp-c1full-with-comparators", both, True, sub="ครบ 1150 draws (ช่วง k) · 11 series")
    ccase("comp-missing", done, False, variant="blk7", sub="blk7/h0cal/None: ครอบ 0")
    ccase("comp-extra-stress", lambda r, q: (both(r, q), put(r, q, "c1restr/h0stress/-/0/1")), False, variant="c1restr", sub="นอกแผน")
    ccase("comp-bad-key-other-variant", lambda r, q: (both(r, q), put(r, q, "blk7/h0cal/-/0/1", kind="rc1")), False, sub="key_ok")
    ccase("comp-sum-not-950", both, "TOOL", sub="953 ≠ 950", card=("CERT_N = 200\n", "CERT_N = 201\n"), variant="c1restr")
    three = lambda r, q: (both(r, q), done(r, q, "blk7"))
    case("comp-blk7-done", three, "DONE", variant="blk7", sub="blk7 ครบ")
    ccase("comp-blk7-check", three, True, variant="blk7", sub="ครบ 950 draws (ช่วง k) · 10 series")
    case("comp-retry-msg", comp_cut, "RETRY", variant="c1restr", sub="--variant c1restr --retry c1restr/h0cal/-/1/26")
    def strict_args():
        root, seq = mk()
        try:
            bads = [["--variant=blk7"], ["--varient", "blk7"], ["blk7"], ["--variant", "blk7", "x"], ["--variant", "blk7", "--variant", "c1full"], ["--variant", "--retry"], ["--retry", "--variant", "blk7"]]
            got = [main(["cert_plan.py", c, root] + b) for c in ("next", "check") for b in bads] + [main(["cert_plan.py", "check", root, "--retry", "c1full/h0cal/-/0/1"])]
            return got == [EX["TOOL"]] * len(got), got
        finally: rm(root)
    ok("main argument แปลกปลอม", "main argument สะกดผิด/ซ้ำ/เกิน → TOOL ทุกแบบ (ไม่ตกไปใช้ c1full)", strict_args)
    def variant_arg():
        root, seq = mk()
        try:
            got = [main(["cert_plan.py", "next", root, "--variant"]), main(["cert_plan.py", "next", root, "--variant", "bogus"]),
                   main(["cert_plan.py", "next", root, "--variant", "blk7"]), main(["cert_plan.py", "check", root, "--variant", "blk7"])]
            return got == [EX["TOOL"], EX["TOOL"], EX["KEY"], 1], got
        finally: rm(root)
    ok("main --variant", "main --variant ไม่มีค่า/ไม่รู้จัก → TOOL · blk7 → KEY · check → 1", variant_arg)

    def rd_module():
        root, _ = mk()
        try:
            S = load_state(root)
            return os.path.realpath(S.__file__) == os.path.realpath(os.path.join(root, "repo", "Scripts", "host19_state.py")) and S is not H, S.__file__
        finally: rm(root)
    ok("load_state ใช้ host19_state ของ rd", "load_state ใช้ host19_state ของ rd", rd_module)
    def retry_noarg():
        root, _ = mk()
        try: rc = main(["cert_plan.py", "next", root, "--retry"]); return rc == EX["TOOL"], rc
        finally: rm(root)
    ok("main --retry ไม่มีค่า", "main --retry ไม่มีค่า → TOOL", retry_noarg)

    for cid, label, good in out: print(f"  {'OK ' if good else 'FAIL'} [{cid}] {label}")
    if idbad: print(f"[cert_plan] selftest TOOL id ของกรณีมี [ ] หรือซ้ำ: {idbad}"); return EX["TOOL"]
    bad = [c for c, _, g in out if not g]
    print(f"[cert_plan] selftest {len(out) - len(bad)}/{len(out)} {'OK' if not bad else 'FAIL'}")
    return 0 if not bad else 1


# ============================ mutation (code review F1 · ทุก mutant ต้องทำให้กรณีที่ประกาศ FAIL · M0 = ไม่แก้ต้องผ่าน) ============================
MUTATIONS = [                                                               # (ชื่อ, ข้อความเดิมใน cert_plan.py (ต้องพบ 1 ที่), ข้อความใหม่, [กรณีที่ต้อง FAIL])
    ("M01 s ของ chunk แรก", "s = s_draw(ok[(variant, w, c)][-1][2], S)", "s = s_draw(ok[(variant, w, c)][0][2], S)", ["next s-latest-within"]),
    ("M02 s ของ series แรก", "s = s_draw(ok[(variant, w, c)][-1][2], S)", "s = s_draw(ok[(variant,) + series[0]][-1][2], S)", ["next s-own-series"]),
    ("M03 ไม่มี MARGIN", "d = MARGIN * s - S.POST_WALL_PER_DRAW", "d = s - S.POST_WALL_PER_DRAW", ["n_rule(1000.0)"]),
    ("M04 ไม่ cap N − k0", "end + min(n, n_w - end)", "end + n", ["next last-chunk N-k0"]),
    ("M05 phase 1 ไม่ก่อน", "if ends[(w, c)] == 0), None)", "if False), None)", ["next empty", "next phase1-h0val"]),
    ("M06 ช่วง k ไม่ตรวจช่องว่าง", "if k0 != end: return None", "if k0 < end: return None", ["next gap", "check gap"]),
    ("M07 deadline-wall เสนอ retry", 'if cause == "deadline-wall":', "if False:", ["next deadline-wall"]),
    ("M08 key ค้างหลายตัวไม่หยุด", "if len(pend) > 1:", "if False:", ["next two-pending"]),
    ("M09 key ค้างนอก A-1 ไม่หยุด", "if v != variant or (w, c) not in series:", "if False:", ["next pending-outside-A1"]),
    ("M10 ไม่ตรวจไฟล์ chunk ไม่มีผู้ยืนยัน (next)", "    if stray:                    ", "    if False:                    ", ["next cut-chunk-exists", "next stray-no-attempt"]),
    ("M11 re-root path ผิด", "split(S.CERT_SUFFIX, 1)[1]", "split(S.CERT_SUFFIX, 1)[0]", ["next empty", "check done"]),
    ("M12 RETRY ก่อน may_spawn", "    good, why = S.may_spawn(\"cert_v2\", key, atts)\n    if not good:",
     "    good, why = (True, \"\") if pending is not None and retry != pending else S.may_spawn(\"cert_v2\", key, atts)\n    if not good:",
     ["next retry-blocked-by-may_spawn"]),
    ("M13 load_state จากข้างไฟล์", 'spec_from_file_location("host19_state_rd", want)', 'spec_from_file_location("host19_state_rd", os.path.join(HERE, "host19_state.py"))',
     ["load_state ใช้ host19_state ของ rd"]),
    ("M14 check ไม่ตรวจ Σ", "if total_n != want_n:", "if False:", ["check sum-not-1150", "check comp-sum-not-950"]),
    ("M15 check ไม่ตรวจ series นอก A-1", "if extra: msgs", "if False: msgs", ["check outside-A1", "check comp-extra-stress"]),
    ("M27 extra ครอบทุก variant (แบบเดิม)", "if (t[0] == variant and t[1:] not in series) or t[0] not in PLANS)", "if t[0] != variant or t[1:] not in series)", ["check comp-c1full-with-comparators"]),
    ("M28 extra ไม่ดู variant ไม่รู้จัก", " or t[0] not in PLANS)", ")", ["check outside-A1"]),
    ("M29 comparators มี h0stress", 'COMP_SERIES = [x for x in SERIES if x[0] != "h0stress"]', "COMP_SERIES = list(SERIES)", ["next comp-done-no-stress", "check comp-done"]),
    ("M32 ข้าม argument ที่ไม่รู้จัก", "        if name not in allowed: return {}", "        if False: return {}", ["main argument แปลกปลอม"]),
    ("M33 blk7 มี h0stress", '"blk7": (COMP_SERIES, COMP_TOTAL)}', '"blk7": (SERIES, A1_TOTAL)}', ["next comp-blk7-done", "check comp-blk7-check"]),
    ("M30 key ไม่ใช้ variant", "return f\"{variant}/{w}/{'-'", "return f\"{VARIANT}/{w}/{'-'", ["next comp-empty", "next comp-phase2"]),
    ("M31 s/draw ข้าม variant", "s = s_draw(ok[(variant, w, c)][-1][2], S)", "s = s_draw(ok.get((VARIANT, w, c), ok[(variant, w, c)])[-1][2], S)", ["next comp-s-own-variant"]),
    ("M16 check ไม่ตรวจ current", 'if stale(rd, S): return False, ["run/current', 'if False: return False, ["run/current', ["check current-unresolved"]),
    ("M17 check ไม่ตรวจไฟล์ไม่มีผู้ยืนยัน", "if stray: msgs", "if False: msgs", ["check stray-chunk"]),
    ("M18 key ตายไม่หยุด", "    if dead: return", "    if False: return", ["next dead-outside-A1"]),
    ("M19 run กำลังรันไม่รอ", 'if st == "WAIT":', "if False:", ["next current-alive"]),
    ("M20 run ค้างไม่ kill-orphan", 'if st == "KILL_ORPHAN":', "if False:", ["next current-dead"]),
    ("M21 ไล่ไฟล์ด้วย glob (ข้าม dotfile)", "for fn in os.listdir(os.path.join(root, d)):",
     'for fn in [os.path.basename(p) for p in glob.glob(os.path.join(root, d, "*.csv"))]:', ["next stray-dotfile", "check stray-dotfile"]),
    ("M22 ไม่แสดงชนิด exception", 'return [S.last_exc(x["lines"])[0] or "-" for x in xs]', "return []",
     ["next dead-rg12", "next dead-assert", "next dead-rg12-then-ok", "next pending-rg12-cut", "next pending-assert-cut",
      "next dead-assert+pending-rg12", "next two-pending-rg12", "next rg12-noraise-world", "check dead-rg12", "check dead-assert",
      "next cut-chunk-exists", "next assert-cut-chunk-exists", "next retry-blocked-by-may_spawn"]),
    ("M23 ชนิดเฉพาะ attempt ท้าย", 'or "-" for x in xs]', 'or "-" for x in xs[-1:]]', ["next dead-rg12-then-ok"]),
    ("M24 ไม่เช็ค RG12 ก่อน dead/pend", "    if fl or odd:", "    if False:",
     ["next dead-rg12", "next pending-rg12-cut", "next dead-assert+pending-rg12", "next two-pending-rg12", "next rg12-noraise-world"]),
    ("M25 กลับเงื่อนไข NORAISE", "S.parse_key(t[0])[1] not in nr]", "S.parse_key(t[0])[1] in nr]", ["next dead-rg12", "next rg12-noraise-world"]),
    ("M26 NORAISE จาก card ข้างไฟล์", 'S.card_ast())["RG12_NORAISE_WORLDS"]', 'S.card_ast(os.path.join(HERE, "ad4_card.py")))["RG12_NORAISE_WORLDS"]',
     ["next rg12-noraise-from-rd-card"]),
]
RE_SUMMARY = re.compile(r"^\[cert_plan\] selftest (\d+)/(\d+) (OK|FAIL)$")
RE_CASE = re.compile(r"^  (OK |FAIL) \[([^\[\]]+)\] ")                    # บรรทัดกรณีของ selftest · id ห้ามมี [ ] (ok() บังคับ)


def mutation(shard=(0, 1)):
    """staging /tmp/trlrev.cpm.* (สำเนา 4 ไฟล์ · ไม่แตะต้นฉบับ) · ไฟล์ที่ mutate ต้อง compile ได้ · จับได้ = selftest exit 1 + บรรทัดสรุป FAIL +
    id ของกรณีที่ประกาศอยู่ในบรรทัด FAIL (เทียบ id ตรงตัว) · อย่างอื่น (exit อื่น · ไม่มีบรรทัดสรุป · compile ไม่ผ่าน · ข้อความเดิมไม่พบ 1 ที่) = TOOL ·
    M0 รันก่อน: M0 ไม่ผ่าน หรือ id ใน must ไม่อยู่ในกรณีที่ M0 พิมพ์ → TOOL (exit 2) ไม่รัน mutant
    shard (i, n) = mutant ลำดับ i::n (รันขนานหลาย process · ทุก shard รัน M0) · ไม่ตั้ง timeout ของ child (timeout = ส่ง signal · CLAUDE.md §สนามรัน)"""
    import subprocess
    bad = 0
    for name, old, new, must in [("M0 ไม่แก้", None, None, [])] + MUTATIONS[shard[0]::shard[1]]:
        d = tempfile.mkdtemp(prefix="trlrev.cpm.", dir="/tmp")
        try:
            for f in ("cert_plan.py", "host19_state.py", "host19_accept.py", "ad4_card.py"): shutil.copy(os.path.join(HERE, f), os.path.join(d, f))
            p = os.path.join(d, "cert_plan.py")
            if old is not None:
                src = io.open(p, encoding="utf-8").read()
                cut = src.index("\nMUTATIONS = [")                         # mutate เฉพาะ code ก่อนรายการนี้ (รายการมีข้อความเดิมอยู่ในตัว)
                head = src[:cut]
                if head.count(old) != 1: print(f"  TOOL {name}: ข้อความเดิมพบ {head.count(old)} ที่ (ต้อง 1)"); bad += 1; continue
                src = head.replace(old, new) + src[cut:]
                try: compile(src, p, "exec")
                except SyntaxError as e: print(f"  TOOL {name}: compile ไม่ผ่าน ({e.msg} บรรทัด {e.lineno})"); bad += 1; continue
                io.open(p, "w", encoding="utf-8", newline="\n").write(src)
            r = subprocess.run([sys.executable, "-I", "-B", p, "--selftest"], capture_output=True, text=True)
            lines = r.stdout.splitlines(); m = RE_SUMMARY.match(lines[-1]) if lines else None
            cases = [RE_CASE.match(l) for l in lines]; cases = [c for c in cases if c]
            fails = {c.group(2) for c in cases if c.group(1) == "FAIL"}
            if m is None: verdict = "TOOL"
            elif old is None: verdict = "OK " if r.returncode == 0 and m.group(3) == "OK" else "BAD"
            elif r.returncode == 1 and m.group(3) == "FAIL": verdict = "OK " if all(c in fails for c in must) else "BAD"
            else: verdict = "TOOL"
            print(f"  {verdict} {name:40s} selftest rc={r.returncode} · {lines[-1] if lines else '-'}" +
                  ("" if verdict == "OK " or old is None else f" · ต้อง FAIL: {must} · FAIL จริง {sorted(fails)}"))
            if old is None:
                ids = {c.group(2) for c in cases}; miss = sorted({c for _, _, _, ms in MUTATIONS for c in ms} - ids)
                if verdict != "OK " or miss or len(cases) != int(m.group(2)):
                    print(f"[mutation] TOOL M0 {verdict.strip()} · id ใน must ที่ไม่มีใน selftest {miss} · บรรทัดกรณี {len(cases)} · ไม่รัน mutant"); return EX["TOOL"]
            bad += verdict != "OK "
        finally:
            shutil.rmtree(d, ignore_errors=True)
    n = len(MUTATIONS[shard[0]::shard[1]]) + 1
    print(f"[mutation] {shard[0]}/{shard[1]}: {n - bad}/{n} OK")
    return 0 if bad == 0 else 1


def main(argv):
    if len(argv) >= 2 and argv[1] == "--selftest": return selftest()
    if len(argv) >= 2 and argv[1] == "--mutation": return mutation(tuple(map(int, argv[2].split("/"))) if len(argv) > 2 else (0, 1))
    if len(argv) < 3 or argv[1] not in ("next", "check"): print(__doc__); return EX["TOOL"]
    try:
        rd = os.path.realpath(argv[2]); opts, why = parse_opts(argv[1], argv[3:])
        if why: print(f"[cert_plan] TOOL {why}"); return EX["TOOL"]
        retry, variant = opts.get("--retry"), opts.get("--variant", VARIANT)
        if argv[1] == "next":
            st, msg, key = plan_next(rd, retry, variant)
            if key and st == "KEY": print(f"KEY {key}"); print("ARGS " + " ".join(cli_args(key)))
            elif key: print(f"KEY {key}")
            print(f"[cert_plan] next {st}{' · ' + msg if msg else ''}")
            return EX[st]
        good, msgs = plan_check(rd, variant)
        for m in msgs: print(f"[cert_plan] check {m}")
        print(f"[cert_plan] check {'PASS' if good else 'VIOLATION'}")
        return 0 if good else 1
    except Exception as e:                                                  # ToolError · ValueError · OSError ของ record
        print(f"[cert_plan] TOOL {type(e).__name__}: {e}"); traceback.print_exc(); return EX["TOOL"]


if __name__ == "__main__":
    sys.exit(main(sys.argv))
