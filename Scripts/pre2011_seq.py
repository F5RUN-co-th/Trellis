#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pre2011_seq — ลำดับเปิดผลของข้อมูลทองก่อนปี 2011 (5% ก้อนเดียว): ใบถัดไปเปิดได้เมื่อทุกใบก่อนหน้าผ่าน และทุกใบ freeze ก่อนผลแรก
ใบท้าย (MS-2) ข้ามใบกลางที่ถอนด้วยด่านความไวได้ · ใบอื่นข้ามไม่ได้ (ลำดับที่ลงทะเบียนใน card DE-2 และ EV-2)
`test` ของทุกใบเรียก run() ที่เดียว · decide() เป็นฟังก์ชันล้วน ตัวไล่เหตุการณ์ใน selftest เรียกฟังก์ชันเดียวกัน
card ของแต่ละใบมีพอดีหนึ่งบรรทัด: `<ชื่อ>-FREEZE sha256 <hex>` หรือ `<ชื่อ>-STOP power <ค่า> base <hex> sha256 <hex>` (ด่านความไวพิมพ์เอง) หรือ `<ชื่อ>-STOP <เหตุผลอื่น>`
ผลคำนวณครบในหน่วยความจำก่อน แล้ววางไฟล์ครั้งเดียวแบบไม่ทับใน RESULTS (ที่เดียวทั้งเครื่อง ไม่ขึ้นกับ clone หรือโฟลเดอร์ npz) จึงไม่มีไฟล์ครึ่งเดียว
base = hash ของ code ร่วม (de2_run) กับ M1 · ทุกใบที่เปิดผลหรือถูกถอนต้องใช้ base เดียวกัน
ไม่กัน: การลบหรือปลอมไฟล์ผลหรือบรรทัดถอนโดยเจตนา · usage: pre2011_seq.py --selftest [full] | show · full = 3 ใบทุกเหตุการณ์พร้อมกัน (หลายล้านสถานะ)"""
import contextlib, hashlib, io, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); RESULTS = "/home/dev-ai/trellis-test/pre2011_results"
ORDER = (("DE2", "TRELLIS-010_card_DE2_run.md"), ("DC2", "TRELLIS-010_card_DC2_run.md"), ("EV2N", "TRELLIS-010_card_EV2_run.md"), ("MS2", "TRELLIS-010_card_MS2_vol_momentum.md")); NAMES = [n for n, _c in ORDER]


NEED = .8


def weak(L):
    """บรรทัดถอนด้วยด่านความไวที่ค่าต่ำกว่า NEED → base ของมัน · อย่างอื่น = None"""
    m = re.fullmatch(r"\w+-STOP power (0\.\d{3}) base ([0-9a-f]{64}) sha256 [0-9a-f]{64}", L[0]) if len(L) == 1 else None; return m[2] if m and float(m[1]) < NEED else None


def stop_line(name, power, base, freeze):
    """บรรทัดถอนที่ตัวรันพิมพ์เมื่อความไวไม่ถึง · ปัดค่าลง"""
    assert 0 <= power < NEED; return f"{name}-STOP power {int(power * 1000 + 1e-9) / 1000:.3f} base {base} {freeze[freeze.index('sha256 '):]}"


def got(r, k): return r.get(k) if isinstance(r, dict) else None
def snap(S, k): return (got(S[0]["res"], "later") or {}).get(k, ())
def jumped(k, S): return [j for j in range(1, k) if k == len(S) - 1 and S[j]["res"] is None and weak(snap(S, j)) is not None]         # ใบกลางที่ใบท้ายข้ามได้ ตามบรรทัดตอนเปิดผลแรก


# S = สถานะต่อใบตามลำดับ: lines (บรรทัดใน card) · now, base (freeze line และ base ที่คำนวณตอนนี้ เฉพาะใบที่จะรัน) · res (None · "เสีย" · dict ok/freeze/base/later)
RULES = [
    ("ใบนี้เปิดผลแล้ว", lambda k, S: S[k]["res"] is not None),
    ("card ต้องมีบรรทัด FREEZE พอดีหนึ่งบรรทัดที่ตรงกับ code และ npz ชุดนี้", lambda k, S: S[k]["lines"] != (S[k]["now"],)),
    ("ใบหลังยังไม่มีบรรทัด FREEZE หรือ STOP พอดีหนึ่งบรรทัด", lambda k, S: k == 0 and any(len(x["lines"]) != 1 for x in S[1:])),
    ("บรรทัด STOP power ของใบหลังมีค่าไม่ต่ำกว่าเกณฑ์ หรือมาจาก M1 หรือ code ร่วมคนละชุด", lambda k, S: k == 0 and any("-STOP power" in y and weak((y,)) != S[0]["base"] for x in S[1:] for y in x["lines"])),
    ("ใบก่อนหน้าไม่ผ่านหรือไม่มีผลที่สมบูรณ์ครบทุกใบ", lambda k, S: any(got(S[j]["res"], "ok") is not True for j in range(k) if j not in jumped(k, S))),
    ("M1 หรือ code ร่วมคนละชุดกับใบก่อนหน้า", lambda k, S: any(got(S[j]["res"], "base") != S[k]["base"] for j in range(k) if j not in jumped(k, S))),
    ("บรรทัด FREEZE ของใบนี้ไม่ได้อยู่ใน card ตอนเปิดผลแรก", lambda k, S: k > 0 and snap(S, k) != (S[k]["now"],)),
]


def decide(k, S):
    """→ "" = เปิดผลใบ k ได้ · มิฉะนั้น = เหตุผลแรกที่ห้าม"""
    return next((why for why, bad in RULES if bad(k, S)), "")


def lines(name, text): return tuple(re.findall(rf"(?m)^{name}-(?:FREEZE sha256 [0-9a-f]{{64}}|STOP \S.*)$", text.replace("\r\n", "\n")))
def sha(b): return hashlib.sha256(b).hexdigest()


def pack(name, text, ok, now, base, later):
    b = text.rstrip("\n") + f"\nVERDICT {name} {'PASS' if ok else 'FAIL'}\nBASE {base}\nOWN {now}\n" + "".join(f"LATER {NAMES[k]} {x}\n" for k, L in later.items() for x in L); return b + f"END sha256 {sha(b.encode())}\n"


def unpack(name, t):
    i = t.rfind("END sha256 "); b = t[:i]; tail = b.split(f"\nVERDICT {name} ")
    if i < 0 or t[i:] != f"END sha256 {sha(b.encode())}\n" or len(tail) != 2: return "เสีย"
    R = tail[1].split("\n"); later = {k: tuple(x[len(f"LATER {n} "):] for x in R if x.startswith(f"LATER {n} ")) for k, n in enumerate(NAMES)}; return dict(ok=R[0] == "PASS", base=R[1][5:], freeze=R[2][4:], later=later)


def state(name=None, now=None, base=None, plan=None, folder=None):
    out = []; plan, folder = plan or os.path.join(HERE, "..", "Plan"), folder or RESULTS
    for n, c in ORDER:
        p, q = os.path.join(plan, c), os.path.join(folder, f"{n}.txt"); out.append(dict(lines=lines(n, open(p, encoding="utf-8").read()) if os.path.exists(p) else (), now=now if n == name else None, base=base if n == name else None, res=unpack(n, open(q, encoding="utf-8", newline="").read()) if os.path.exists(q) else None))
    return out


def run(name, now, base, fn, plan=None, folder=None):
    """เปิดผลหนึ่งใบ · fn พิมพ์รายงานและคืน True เมื่อเกณฑ์หลักผ่าน · พังระหว่างคำนวณ = ไม่มีไฟล์ ไม่มีผลหลุด → exit 2 = ห้าม, 0 = เปิดแล้ว"""
    folder = folder or RESULTS; k = NAMES.index(name)
    if not os.path.isdir(folder): print(f"STOP ไม่มีโฟลเดอร์ผล {folder}"); return 2
    S = state(name, now, base, plan, folder); why = decide(k, S)
    if why: print(f"STOP {name}: {why}"); return 2
    b = io.StringIO()
    with contextlib.redirect_stdout(b): ok = bool(fn())
    t = pack(name, b.getvalue(), ok, now, base, {j: S[j]["lines"] for j in range(k + 1, len(S))}); q = os.path.join(folder, f"{name}.txt"); part = f"{q}.{os.getpid()}.part"
    with open(part, "x", encoding="utf-8", newline="") as f: f.write(t); f.flush(); os.fsync(f.fileno())
    try: os.link(part, q)
    except FileExistsError: print(f"STOP {name}: มีไฟล์ผลอยู่แล้ว"); return 2
    finally: os.remove(part)
    print(t); return 0


ALL = len(RULES)


def walk(n=3, V=(1, 2), two=True):
    """ไล่ทุกสถานะที่ไปถึงได้ของ n ใบ · เหตุการณ์: วาง/เพิ่ม FREEZE, STOP ด้วยด่านความไว (ค่าต่ำกว่าเกณฑ์ และ 0.9) และ STOP อื่น, base (code ร่วมหรือข้อมูล) เปลี่ยนแล้วกลับ, เปิดผล (ผ่าน/ไม่ผ่าน), ไฟล์ผลเสีย
    ตรวจทุกครั้งที่ decide() อนุญาต เทียบกับบันทึกความจริงที่แยกจากไฟล์ผล → (จำนวนสถานะ, ข้อที่ผิด, สถานะปลายทางที่ต้องไปถึงได้)"""
    start = (((),) * n, V[0], (None,) * n, (), None); seen, todo, bad, reach = {start}, [start], set(), set(); tok = lambda k, v: f"{k}-FREEZE {v}"; cut = lambda k: f"{k}-STOP x"; low = lambda k, v, p=.5: f"{k}-STOP power {p:.3f} base {str(v) * 64} sha256 " + "0" * 64
    while todo:
        L, v, R, opened, shot = todo.pop(); nxt = []; put = lambda k, x: (L[:k] + (x,) + L[k + 1:], v, R, opened, shot)
        for k in range(n):
            for x in (tok(k, v), cut(k), low(k, v), low(k, 1, .9)):
                nxt.append(put(k, (x,)))
                if two and len(L[k]) == 1 and x not in L[k]: nxt.append(put(k, tuple(sorted(L[k] + (x,)))))
            if isinstance(R[k], tuple): nxt.append((L, v, R[:k] + ("เสีย",) + R[k + 1:], opened, shot))
            S = [dict(lines=L[j], now=tok(j, v) if j == k else None, base=str(v) * 64 if j == k else None, res=dict(ok=R[j][0], base=str(R[j][1]) * 64, later=dict(enumerate(shot))) if isinstance(R[j], tuple) else R[j]) for j in range(n)]
            if decide(k, S): continue
            past = {j: (ok, s) for j, ok, s in opened}; free = {j for j in range(1, k) if k == n - 1 and shot and 0 in past and shot[j] == (low(j, past[0][1]),)}
            if k in past: bad.add("เปิดผลซ้ำ")
            if L[k] != (tok(k, v),): bad.add("เปิดด้วยบรรทัดที่ไม่ตรงหรือมีหลายบรรทัด")
            if any(not past.get(j, (False,))[0] for j in range(k) if j not in free): bad.add("เปิดทั้งที่ใบก่อนหน้าไม่ผ่านครบ")
            if any(past[j][1] != v for j in range(k) if j in past): bad.add("เปิดบนข้อมูลหรือ code ร่วมคนละชุด")
            if k and (shot is None or shot[k] != (tok(k, v),)): bad.add("เปิดด้วยบรรทัดที่ไม่มีอยู่ตอนผลแรก")
            if k == 0 and any(len(x) != 1 for x in L[1:]): bad.add("เปิดผลแรกทั้งที่ใบหลังยังไม่พร้อม")
            if k == n - 1: reach.add("ใบท้ายหลังทุกใบผ่าน" if not free else "ใบท้ายข้ามใบที่ถอน" + (" แม้มีใบกลางที่ผ่าน" if len(past) > 1 else ""))
            for ok in (True, False): nxt.append((L, v, R[:k] + ((ok, v),) + R[k + 1:], tuple(sorted(set(opened) | {(k, ok, v)}))[:n + 1], L if shot is None else shot))
        nxt += [(L, x, R, opened, shot) for x in V if x != v]
        for x in nxt:
            if x not in seen: seen.add(x); todo.append(x)
        if bad and len(RULES) < ALL: break
    return len(seen), bad, reach


def selftest(full=False):
    import tempfile
    bad = []
    def ok(n, c): bad.extend([] if c else [n]); print("  OK " if c else "  BAD", n, flush=True)
    FULL, FOUR = dict(two=False), dict(n=4, V=(1,), two=False)
    for lab, a, m in ((("3 ใบ ทุกเหตุการณ์", dict(), 2),) if full else ()) + (("3 ใบ base เปลี่ยน", FULL, 2), ("3 ใบ มีบรรทัดซ้อน", dict(V=(1,)), 2), ("4 ใบ ไม่มีบรรทัดซ้อนและbase เดียว", FOUR, 3)): n, b, r = walk(**a); ok(f"ไล่ {n} สถานะ ({lab}): ผิดกติกา {sorted(b)} · ไปถึง {sorted(r)}", not b and len(r) == m)
    keep = globals()["jumped"]
    for lab, f in (("ใบกลางข้ามได้ด้วย", lambda k, S: [j for j in range(1, k) if S[j]["res"] is None and weak(snap(S, j)) is not None]), ("ข้ามใบที่ STOP ด้วยเหตุอื่น", lambda k, S: [j for j in range(1, k) if k == len(S) - 1 and "-STOP" in "".join(snap(S, j))]), ("ข้ามใบแรกได้", lambda k, S: [0] + keep(k, S)), ("ดูบรรทัดปัจจุบันแทนตอนผลแรก", lambda k, S: [j for j in range(1, k) if k == len(S) - 1 and weak(S[j]["lines"]) is not None])):
        globals()["jumped"] = f
        try: b = walk(**FOUR)[1]
        finally: globals()["jumped"] = keep
        ok(f"แก้กติกาข้ามใบเป็น \"{lab}\" แล้วจับได้: {sorted(b)[:1]}", bool(b))
    for i in range(len(RULES)):
        x = RULES.pop(i)
        try: b = walk(**FULL)[1]
        finally: RULES.insert(i, x)
        ok(f"ถอดกติกา \"{x[0]}\" แล้วจับได้: {sorted(b)[:1]}", bool(b))
    z = stop_line("DC2", .7996, "b" * 64, "DC2-FREEZE sha256 " + "c" * 64); ok("บรรทัดถอน: ปัดลง อ่านกลับได้ base เดิม · 0.95 หรือไม่มี base = ใช้ไม่ได้", "power 0.799 " in z and lines("DC2", z) == (z,) and weak((z,)) == "b" * 64 and weak((z.replace("0.799", "0.950"),)) is None and weak((z.replace("base " + "b" * 64 + " ", ""),)) is None)
    h = lambda c: "sha256 " + c * 64; card = {"DE2": f"x\nDE2-FREEZE {h('a')}\n", "DC2": f"x\r\nDC2-FREEZE {h('b')}\r\n", "EV2N": "EV2-FREEZE " + h("c") + "\nEV2N-STOP ความไวไม่ถึง\n", "MS2": "ยังไม่พร้อม MS2-FREEZE " + h("c") + "\nMS2-FREEZE " + h("d") + "\n"}
    with tempfile.TemporaryDirectory() as q:
        for n, c in ORDER: open(os.path.join(q, c), "w", encoding="utf-8", newline="").write(card[n])
        hush = io.StringIO()
        def go(n, c, fn, base="s"):
            with contextlib.redirect_stdout(hush): return run(n, f"{n}-FREEZE {h(c)}", base, fn, q, q)
        def boom(): print("ผลหลุด"); raise ValueError
        ok("ใบสองก่อนใบแรก = หยุด", go("DC2", "b", lambda: True) == 2)
        try: go("DE2", "a", boom); e = False
        except ValueError: e = True
        ok("พังระหว่างคำนวณ = ไม่มีไฟล์ค้าง ไม่มีผลหลุด", e and "ผลหลุด" not in hush.getvalue() and not [f for f in os.listdir(q) if ".txt" in f])
        ok("ใบแรกเปิดได้เมื่อใบหลัง STOP · รันซ้ำ = หยุด", go("DE2", "a", lambda: print("r") or True) == 0 and go("DE2", "a", lambda: True) == 2); R = state(plan=q, folder=q)[0]["res"]; ok("ไฟล์ผลอ่านกลับได้ครบ", R["ok"] is True and R["base"] == "s" and R["freeze"].endswith("a" * 64) and R["later"][1] == (f"DC2-FREEZE {h('b')}",) and R["later"][2] == ("EV2N-STOP ความไวไม่ถึง",))
        ok("base คนละชุด หรือ freeze ไม่ตรง = หยุด", go("DC2", "b", lambda: True, "z") == 2 and go("DC2", "e", lambda: True) == 2); f = os.path.join(q, "DE2.txt"); t = open(f, encoding="utf-8", newline="").read(); res = []
        for y in (t.replace("PASS", "FAIL"), t[:-9], t + "x", ""): open(f, "w", encoding="utf-8", newline="").write(y); res.append(go("DC2", "b", lambda: True))
        open(f, "w", encoding="utf-8", newline="").write(t); ok("ไฟล์ผลถูกแก้ ขาดท้าย มีของเกิน หรือว่าง = หยุด", res == [2] * 4); ok("ใบสองไม่ผ่าน = บันทึก FAIL · ใบท้ายหยุด", go("DC2", "b", lambda: print("p ไม่ผ่าน ที่ 0.05") or False) == 0 and state(plan=q, folder=q)[1]["res"]["ok"] is False and go("MS2", "d", lambda: True) == 2)
    print(f"[pre2011_seq] selftest {'ALL PASS' if not bad else 'FAIL ' + str(bad)}"); return 1 if bad else 0


def main(a):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    if a[1:] in (["--selftest"], ["--selftest", "full"]): return selftest(len(a) > 2)
    if a[1:] == ["show"]: [print(n, x["lines"] or "ยังไม่มีบรรทัด", "· ยังไม่เปิดผล" if x["res"] is None else "· เปิดผลแล้ว") for n, x in zip(NAMES, state())]; return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv))
