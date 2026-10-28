# -*- coding: utf-8 -*-
"""host19_watch — ตีความ status check อ่านอย่างเดียวของ certify v2 ขั้น A-1 บน .19 (spec host19_supervisor §14 A1-9) · ไม่แตะ .19 เอง
รันบน local: `{ timeout 60 ssh … '<literal ของ A1-9>' 2>&1; echo "ssh_rc=$?"; } | python -I -B -X utf8 Scripts/host19_watch.py - <state.json>`
           คำสั่ง ssh อยู่ในคำสั่ง Bash (hook guard_19 เห็นทุกรอบ) · stdin = output ของ ssh + บรรทัด `ssh_rc=N` · เขียน `a1_raw.txt` ข้าง state
stdout: `OK …` 1 บรรทัด (exit 0) หรือ `ALERT …` + เหตุทีละบรรทัด (exit 1 → รายงานวิน · รอคำสั่ง · A1-3′ driver: ไม่ retry อัตโนมัติ (D-6))
เกณฑ์ (A1-9): STOP/`A-1 end` · เช็คไม่ครบ (ssh_rc ≠ 0 · ขาด now/end-of-check/A-1 start/a1mtime/next_rc · current parse ไม่ได้) ·
  `next` 11 หรือ ∉ {0,10,3} (cert_plan.py:9-12) · `next` ∈ {0,3} (ไม่มี supervisor · driver ต้องเป็นผู้เขียน) ∧ ไม่มี `A-1 end` ∧ a1.out นิ่ง > 600 s ·
  chunk ที่กำลังรัน > เพดาน chunk (1.5 × n × s/draw) · ETA เลื่อน > max(10% ของเวลาเหลือ, เพดาน chunk ของ chunk ที่เริ่มล่าสุด) เทียบรอบก่อนและฐาน ·
  บรรทัด `[cert_v2]` ตัดซ้ำตาม key · เช็คไม่ครบ → ไม่คำนวณ chunk/ETA และไม่ update state (ค่าจากข้อมูลไม่ครบห้ามเข้า state)
WARN ของ driver (c_d54e50e.sh:29 · driver ตัดสินเริ่มต่อแล้ว) = แสดงในบรรทัด ไม่ ALERT · ETA ฐาน = ค่าแรกของ state ไฟล์นั้น (session ใหม่ = ฐานใหม่) ·
  alert เทียบฐาน → ฐานใหม่ = ค่าของรอบนั้น (alert ครั้งเดียวต่อการเลื่อน 1 ช่วง)
residual (ประกาศ): relaunch driver (`> a1.out`) → draws/ETA ใช้ไม่ได้จนกว่าจะแก้ watch ให้อ่านเฉพาะหลัง `A-1 start` ตัวล่าสุด + done เดิม (relaunch = หลัง STOP + คำสั่งวินเสมอ) ·
  driver ตายขณะ supervisor ยังรัน → รู้ช้าสุด 1 chunk (ไม่อ่าน process · CLAUDE.md:149) · เพดาน chunk ใช้ s/draw ของ chunk ก่อนโดยไม่แยก world ·
  ใช้ `ssh_rc=` บรรทัดสุดท้าย (ไม่มี case ที่มีหลายบรรทัด · คำสั่ง A1-9 พิมพ์ครั้งเดียว) · `next` 10 แต่ a1.out ไม่มี chunk ที่กำลังรัน = ไม่ alert (ไม่มี action รองรับ) ·
  chunk ที่กำลังรัน = start ล่าสุดอยู่หลัง `[cert_v2]` ล่าสุดตามลำดับบรรทัด (driver c_d54e50e.sh:40 พิมพ์ก่อน spawn · :45 หลังจบ) ·
  `cert_plan next` ที่ watch เรียกอาจตรงกับจังหวะที่ LOG ใหม่ยังไม่มี start line → ToolError (exit 2) → ALERT ที่ไม่จริง (เตือนเกิน · ปลอดภัย · Inferred)
`python -I -B -X utf8 Scripts/host19_watch.py --selftest` = case ต่อเกณฑ์ + negative control (เทียบ alert ทั้งชุด · case ssh_rc=255 ครอบเกณฑ์ "เช็คไม่ครบ" ทั้งชุด · main() ผ่าน subprocess) · exit 0 ผ่าน / 1 ไม่ผ่าน
`--mutation` = ทุก mutant ใน MUTANTS ต้องถูก --selftest จับ (FAIL · CRASHED/Traceback ไม่นับ) + control ผ่าน (หลักเดียวกับ cert_plan.py --mutation) · exit 0 / 1 รอดหรือ crash / 2 tool
เกณฑ์แช่แข็ง (A1-9): เพิ่มเกณฑ์ใหม่ได้เมื่อมีความล้มเหลวที่เกิดจริงเท่านั้น"""
import sys, os, re, json, datetime as dt, importlib.util, tempfile, shutil, subprocess

_spec = importlib.util.spec_from_file_location("cert_plan", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cert_plan.py"))
_cp = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_cp)   # โหลดตาม path (`-I` ไม่มี dir ของ script ใน sys.path · หลักเดียวกับ cert_plan.load_state)
A1_TOTAL = _cp.A1_TOTAL                                                     # card :88 · ไม่ซ้ำค่าคงที่

STALL_S, CHUNK_X, ETA_X = 600, 1.5, 0.10


def utc(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)


def first(rx, L, f=lambda m: m):
    for l in L:
        m = re.match(rx, l)
        if m: return f(m)
    return None


def judge(L, prev):
    """→ (alerts, head, state ใหม่ | None)"""
    alerts = []
    rc = [int(m.group(1)) for m in (re.match(r"^ssh_rc=(\d+)$", l) for l in L) if m]
    if not rc: alerts.append("ไม่มีบรรทัด ssh_rc (เช็คไม่ครบ)")
    elif rc[-1] != 0: alerts.append(f"ssh/timeout exit={rc[-1]}")
    for need, rx in (("now", r"^now "), ("end-of-check", r"^end-of-check$"), ("=== A-1 start", r"^=== A-1 start "),
                     ("a1mtime", r"^a1mtime \d+$"), ("next_rc", r"^next_rc=\d+$")):
        if not any(re.match(rx, l) for l in L): alerts.append(f"ไม่มีบรรทัด {need} (เช็คไม่ครบ)")
    cur = None
    for l in L:
        if l.startswith("{"):
            try: cur = json.loads(l)
            except ValueError: pass
    if cur is None: alerts.append("current parse ไม่ได้")
    complete = not alerts                                                   # alert ถึงตรงนี้ = เช็คไม่ครบเท่านั้น → ค่าที่ derive (chunk · ETA · state) ห้ามใช้/ห้ามเก็บ
    alerts += [f"driver: {l}" for l in L if re.match(r"^=== (STOP|A-1 end)", l)]
    warns = [l for l in L if l.startswith("=== WARN")]

    now = first(r"^now (\S+ \S+) UTC", L, lambda m: utc(m.group(1)))       # นาฬิกาของ .19 (เทียบกับ mtime ของ .19)
    mt = first(r"^a1mtime (\d+)$", L, lambda m: int(m.group(1)))
    nrc = first(r"^next_rc=(\d+)$", L, lambda m: int(m.group(1)))
    if nrc == 11: alerts.append("next_rc=11: run ไม่ resolved + supervisor ตาย (kill-orphan ต้องรอคำสั่งวิน)")
    elif nrc is not None and nrc not in (0, 10, 3): alerts.append(f"next_rc={nrc} (cert_plan.py:9-12)")
    elif nrc in (0, 3) and not any(l.startswith("=== A-1 end") for l in L) and now and mt is not None and now.timestamp() - mt > STALL_S:
        alerts.append(f"next_rc={nrc} (ไม่มี supervisor) และ a1.out ไม่ถูกเขียนมา {int(now.timestamp() - mt)} s (> {STALL_S}) → driver อาจตาย/ค้าง")

    done, s_last, seen = 0, None, set()
    for l in L:                                                             # รูปบรรทัด ad4_card.py:578 · k1 exclusive (draws k0..k1-1)
        c = re.match(r"^\[cert_v2\] (\S+) cell=(\S+) draws (\d+)\.\.(\d+) .* ([\d.]+) s/draw", l)
        if c and c.group(1, 2, 3) not in seen:                              # ตัดซ้ำตาม key (บรรทัดเดียวกันมาได้จากหลายส่วนของคำสั่ง เช่น `tail -n 1`)
            seen.add(c.group(1, 2, 3)); done += int(c[4]) - int(c[3]) + 1; s_last = float(c[5])
    st = first(r"^=== A-1 start (\S+ \S+) UTC", L, lambda m: utc(m.group(1)))
    starts = [l for l in L if l.startswith("=== cert_v2 ")]
    chunk, t_ref, lim = "", now, 0.0                                        # t_ref = เวลาที่ draws ที่นับแล้วจบ (ไม่ปนเวลาของ chunk ที่ยังรัน)
    if complete and starts and now and s_last:
        t = starts[-1].split(); k0, k1 = int(t[-4]), int(t[-3]); t_start = utc(t[-2] + " " + t[-1])
        lim = CHUNK_X * (k1 - k0) * s_last                                  # เพดาน chunk ของ chunk ที่เริ่มล่าสุด (ใช้ทั้งเกณฑ์ chunk และเพดาน ETA)
        fin = [i for i, l in enumerate(L) if l.startswith("[cert_v2] ")]
        if not fin or max(i for i, l in enumerate(L) if l.startswith("=== cert_v2 ")) > fin[-1]:   # ตามลำดับ: start ล่าสุดอยู่หลัง [cert_v2] ล่าสุด = กำลังรัน (driver :40 ก่อน spawn · :45 หลังจบ)
            t_ref, age = t_start, (now - t_start).total_seconds()
            chunk = f" · chunk {' '.join(t[2:-2])} {int(age // 60)} นาที (เพดาน {int(lim // 60)})"
            if age > lim: alerts.append(f"chunk รัน {int(age)} s > เพดาน chunk {CHUNK_X}×n×s/draw = {int(lim)} s")

    eta = rem_s = state = None
    if complete and st and now and done:
        rem_s = (A1_TOTAL - done) * (t_ref - st).total_seconds() / done; eta = t_ref + dt.timedelta(seconds=rem_s)
        rebase = False
        for tag, ref in (("รอบก่อน", prev), ("ฐาน", prev.get("base") or {})):
            if ref.get("eta") and ref.get("rem_s"):
                shift = (eta - dt.datetime.fromisoformat(ref["eta"])).total_seconds()
                tol = max(ETA_X * ref["rem_s"], lim)                        # เพดานต่ำสุด = เพดาน chunk (ช่วงท้าย run · ดรอป: เลื่อนจริงช่วงท้ายรู้ช้าสุด 1 เพดาน chunk)
                if shift > tol:
                    alerts.append(f"ETA เลื่อน {int(shift // 60)} นาที > max({ETA_X:.0%} ของเวลาที่เหลือ ณ {tag}, เพดาน chunk) = {int(tol // 60)} นาที")
                    rebase |= tag == "ฐาน"
        pt = {"eta": eta.isoformat(), "rem_s": rem_s, "at": now.isoformat()}
        old = prev.get("base") or ({k: prev.get(k) for k in pt} if prev.get("eta") else pt)
        state = dict(pt, base=pt if rebase else old)                        # ฐานตั้งครั้งเดียว · alert เทียบฐานแล้ว → ฐานใหม่ = ค่านี้ (alert ครั้งเดียวต่อการเลื่อน 1 ช่วง)
    head = (f"{now:%Y-%m-%d %H:%M} UTC · draws {done}/{A1_TOTAL} · ETA {eta:%Y-%m-%d %H:%M} UTC" if eta else
            "progress ไม่คำนวณ (เช็คไม่ครบ · state ไม่ update)" if not complete else "progress คำนวณไม่ได้")
    head += f" · state={cur.get('state') if cur else '?'} seq={cur.get('seq') if cur else '?'} · next_rc={nrc}" + chunk
    head += "".join(f" · [{w}]" for w in warns)
    return alerts, head, state


def selftest():
    """case ต่อเกณฑ์ (fixture สังเคราะห์ · ไม่มี host · ไม่แตะ .19) · alert ที่ได้ต้องตรงกับที่คาดทั้งชุด (จำนวน + ข้อความ) → exit 0 / 1"""
    t0 = int(utc("2026-10-27 04:10:00").timestamp())
    base = ["now 2026-10-27 04:30:00 UTC", '{"state": "running", "seq": 5}', "=== A-1 start 2026-10-27 02:41:05 UTC · sha256 x",
            "=== cert_v2 c1full h0cal 0 1 2026-10-27 02:41:06", "[cert_v2] c1full/h0cal cell=None draws 0..0 → /x/a.csv · 200.0 s/draw",
            "=== cert_v2 c1full h0cal 1 26 2026-10-27 02:45:00", "[cert_v2] c1full/h0cal cell=None draws 1..25 → /x/b.csv · 200.0 s/draw",
            "=== cert_v2 c1full h0cal 26 51 2026-10-27 04:10:00", f"a1mtime {t0}", "next_rc=10", "end-of-check", "ssh_rc=0"]
    sub = lambda old, new, L=base: [new if l == old else l for l in L]
    drop = lambda pre, L=base: [l for l in L if not l.startswith(pre)]
    idle = drop("=== cert_v2 c1full h0cal 26")                              # ไม่มี chunk ที่กำลังรัน (รอยต่อ/หลัง chunk สุดท้าย)
    late = lambda L: sub(base[0], "now 2026-10-27 05:00:00 UTC", L)         # a1.out นิ่ง 50 นาที (> STALL_S)
    eta0 = dt.datetime.fromisoformat(judge(base, {})[2]["eta"])
    near = lambda m: {"eta": (eta0 - dt.timedelta(minutes=m)).isoformat(), "rem_s": 1800.0}   # รอบก่อน: ETA เร็วกว่า m นาที · เหลือ 30 นาที
    cases = [  # (ชื่อ, บรรทัด, prev, ข้อความของ alert ที่คาดทั้งชุด · [] = ไม่ alert[, ข้อความที่ต้องมีใน head · "!x" = ต้องไม่มี x])
        ("ok · ETA จากต้น chunk (done 26 · 02:41:05→04:10:00 = 5,335 s · 1,124×5,335/26 s → 2026-10-29 20:13:56)", base, {}, [],
         "draws 26/1150", "ETA 2026-10-29 20:13 UTC"),
        ("tail ซ้ำบรรทัด [cert_v2] ที่รอยต่อ (นับครั้งเดียว · ไม่มี chunk รัน)", idle + [base[6]], {}, [], "draws 26/1150 · ETA"),
        ("tail = start ของ chunk ที่กำลังรัน (ซ้ำ · ยังเห็นว่ารัน)", base + [base[7]], {}, [], "draws 26/1150", "chunk c1full h0cal 26 51"),
        ("WARN แสดง ไม่ alert", base + ["=== WARN: libc6 x"], {}, []),
        ("ssh_rc=255", ["ssh: timed out", "ssh_rc=255"], {}, ["ssh/timeout exit=255", "บรรทัด now", "บรรทัด end-of-check", "บรรทัด === A-1 start",
                                                              "บรรทัด a1mtime", "บรรทัด next_rc", "current parse"]),
        ("ไม่มี ssh_rc", base[:-1], {}, ["บรรทัด ssh_rc"]),
        ("ไม่มี end-of-check", drop("end-of-check"), {}, ["บรรทัด end-of-check"]),
        ("ไม่มี a1mtime", drop("a1mtime"), {}, ["บรรทัด a1mtime"]),
        ("ไม่มี next_rc", drop("next_rc"), {}, ["บรรทัด next_rc"]),
        ("ไม่มี A-1 start", drop("=== A-1 start"), {}, ["บรรทัด === A-1 start"]),
        ("current parse ไม่ได้", sub(base[1], "{bad"), {}, ["current parse"]),
        ("STOP", base + ["=== STOP: cert_v2 rc=76"], {}, ["driver: === STOP"]),
        ("next_rc=11", sub("next_rc=10", "next_rc=11"), {}, ["next_rc=11"]),
        ("next_rc=12", sub("next_rc=10", "next_rc=12"), {}, ["next_rc=12"]),
        ("next_rc=13", sub("next_rc=10", "next_rc=13"), {}, ["next_rc=13"]),
        ("next_rc=2", sub("next_rc=10", "next_rc=2"), {}, ["next_rc=2"]),
        ("next_rc=0 ∧ a1.out นิ่ง", late(sub("next_rc=10", "next_rc=0", idle)), {}, ["next_rc=0 (ไม่มี supervisor)"]),
        ("next_rc=3 ∧ ไม่มี A-1 end ∧ นิ่ง (driver ตายหลัง chunk สุดท้าย)", late(sub("next_rc=10", "next_rc=3", idle)), {}, ["next_rc=3 (ไม่มี supervisor)"]),
        ("next_rc=3 ∧ A-1 end", late(sub("next_rc=10", "next_rc=3", idle)) + ["=== A-1 end 2026-10-27 04:20:00 UTC · driver exit=0"], {}, ["driver: === A-1 end"]),
        ("next_rc=10 ∧ a1.out นิ่ง (กลาง chunk = ปกติ)", late(base), {}, []),
        ("chunk เกินเพดาน", sub(base[0], "now 2026-10-27 06:30:00 UTC"), {}, ["chunk รัน"]),
        ("chunk เกินเพดานที่ขอบ (7,700 s > 7,500 s)", sub(base[0], "now 2026-10-27 06:18:20 UTC"), {}, ["chunk รัน"]),
        ("start ค้างไม่มี [cert_v2] ก่อนหน้า + ไม่มี chunk รัน (ตัดสินตามลำดับ ไม่ใช่นับ)",
         ["=== cert_v2 c1full h0cal 0 1 2026-10-27 02:40:00"] + idle, {}, [], "draws 26/1150 · ETA", "!· chunk "),
        ("เพดาน chunk ใช้ s/draw ล่าสุด (300 → 11,250 s > 8,400 s)", sub(base[6], base[6].replace("200.0", "300.0"), sub(base[0], "now 2026-10-27 06:30:00 UTC")), {}, []),
        ("ETA เลื่อน 10 นาทีช่วงท้าย (> 10% ของ 30 นาที · < เพดาน chunk)", base, near(10), []),
        ("ETA เลื่อน 200 นาทีช่วงท้าย (> เพดาน chunk) เทียบรอบก่อน", base, near(200), ["ณ รอบก่อน"]),
        ("ETA เลื่อนเทียบฐาน (รอบก่อนตรง)", base, {"eta": eta0.isoformat(), "rem_s": 1e9, "base": near(200)}, ["ณ ฐาน"]),
        ("ETA เร็วขึ้น 200 นาที (ไม่ alert)", base, near(-200), []),
        ("ETA เลื่อน 150 นาที ช่วงต้น (เพดาน = 10% ของ 1e5 s = 166 นาที > เพดาน chunk 125)", base,
         {"eta": (eta0 - dt.timedelta(minutes=150)).isoformat(), "rem_s": 1e5}, []),
        ("ETA เลื่อน 200 นาที ช่วงต้น (> 10% ของ 1e5 s = 166 นาที · เทอม 10% ตัดสิน)", base,
         {"eta": (eta0 - dt.timedelta(minutes=200)).isoformat(), "rem_s": 1e5}, ["= 166 นาที"]),
        ("เช็คถูกตัดกลาง a1.out (ssh_rc=124) → ไม่คำนวณ chunk/ETA", base[:5] + ["ssh_rc=124"], {},
         ["ssh/timeout exit=124", "บรรทัด end-of-check", "บรรทัด a1mtime", "บรรทัด next_rc"], "ไม่คำนวณ (เช็คไม่ครบ", "!· chunk "),
        ("เช็คถูกตัดขณะ chunk กำลังรันเกินเพดาน → ไม่คำนวณ chunk", sub(base[0], "now 2026-10-27 06:30:00 UTC", base[:8]) + ["ssh_rc=124"], {},
         ["ssh/timeout exit=124", "บรรทัด end-of-check", "บรรทัด a1mtime", "บรรทัด next_rc"], "!· chunk "),
        ("ขอบ: a1.out นิ่ง 600 s พอดี (ไม่เกิน)", sub(base[0], "now 2026-10-27 04:20:00 UTC", sub("next_rc=10", "next_rc=0", idle)), {}, []),
        ("ขอบ: chunk รัน 7,500 s พอดี (= เพดาน · ไม่เกิน)", sub(base[0], "now 2026-10-27 06:15:00 UTC"), {}, []),
        ("บรรทัด start ของ flip มี cell (parse จากท้าย · n=25 · 7,200 s < 7,500 s)",
         sub(base[7], "=== cert_v2 c1full flip 3 26 51 2026-10-27 04:10:00", sub(base[0], "now 2026-10-27 06:10:00 UTC")), {}, [], "chunk c1full flip 3 26 51"),
        ("ขอบ: ETA เลื่อน = เพดาน chunk 125 นาทีพอดี (ไม่เกิน)", base, near(125), []),
    ]
    ok = 0
    for name, L, prev, want, *head in cases:
        a, h, _ = judge(L, prev)
        good = len(a) == len(want) and all(any(w in x for x in a) for w in want) and all((x[1:] not in h) if x.startswith("!") else (x in h) for x in head)
        ok += good; print(f"[host19_watch] {'OK  ' if good else 'FAIL'} {name} · alerts={a}{' · ' + h if head else ''}")
    s1 = judge(base, {})[2]                                                  # ฐานตั้งรอบแรก · รอบถัดไป (ค่าต่างกัน) ไม่เขียนทับ
    s2 = judge(sub(base[0], "now 2026-10-27 04:40:00 UTC"), s1)[2]; s3 = judge(base, s2)[2]
    good = s2["at"] != s1["at"] and s1["base"] == s2["base"] == s3["base"] == {k: s1[k] for k in ("eta", "rem_s", "at")}
    ok += good; print(f"[host19_watch] {'OK  ' if good else 'FAIL'} ฐาน ETA คงข้ามรอบ")
    a1, _, r1 = judge(base, {"eta": eta0.isoformat(), "rem_s": 1e9, "base": near(200)}); a2 = judge(base, r1)[0]   # alert ฐานแล้วตั้งฐานใหม่
    good = len(a1) == 1 and r1["base"]["eta"] == r1["eta"] and a2 == []
    ok += good; print(f"[host19_watch] {'OK  ' if good else 'FAIL'} alert เทียบฐาน → ฐานใหม่ · รอบถัดไปไม่ซ้ำ · alerts={a2}")
    b0 = {"eta": eta0.isoformat(), "rem_s": 1e9, "at": "x"}                 # alert เฉพาะรอบก่อน → ฐานไม่เปลี่ยน
    a3, _, r3 = judge(base, dict(near(200), base=b0))
    good = len(a3) == 1 and "ณ รอบก่อน" in a3[0] and r3["base"] == b0
    ok += good; print(f"[host19_watch] {'OK  ' if good else 'FAIL'} alert เฉพาะรอบก่อน → ฐานคงเดิม · alerts={a3}")
    good = judge(base[:5] + ["ssh_rc=124"], {"eta": eta0.isoformat(), "rem_s": 1e9, "base": near(200)})[2] is None   # เช็คไม่ครบ → state ไม่ update
    ok += good; print(f"[host19_watch] {'OK  ' if good else 'FAIL'} เช็คไม่ครบ → state = None (ฐานไม่ถูกเขียนทับ)")
    with tempfile.TemporaryDirectory(prefix="trl_watch_") as d:            # main(): stdin → exit code · state · raw byte-exact
        stp, inp = os.path.join(d, "st.json"), ("\n".join(base) + "\n").encode("utf-8")
        run = lambda b: subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", os.path.abspath(__file__), "-", stp], input=b, capture_output=True)
        r0 = run(inp); st0 = os.path.exists(stp); raw0 = open(os.path.join(d, "a1_raw.txt"), "rb").read() == inp
        r1 = run(inp + "=== STOP: x\n".encode("utf-8"))
        good = r0.returncode == 0 and st0 and raw0 and r0.stdout.startswith(b"OK ") and r1.returncode == 1 and r1.stdout.startswith(b"ALERT ")
    ok += good; print(f"[host19_watch] {'OK  ' if good else 'FAIL'} main(): OK → exit 0 + state + raw byte-exact · ALERT → exit 1")
    n = len(cases) + 5
    print(f"[host19_watch] selftest {ok}/{n} {'OK' if ok == n else 'FAIL'}")
    return 0 if ok == n else 1


MUTANTS = [  # (ชื่อ, ข้อความเดิมใน code, ข้อความ mutant) · ทุกตัวต้องถูก --selftest จับ · anchor นับนอกบล็อกนี้ต้องเจอ 1 ครั้ง
    ("ตัดเทียบฐาน", '("ฐาน", prev.get("base") or {})', '("ฐาน", {})'),
    ("ตัด next ∉{0,10,3}", "nrc not in (0, 10, 3)", "False and nrc"),
    ("next 12 ไม่ alert", "nrc not in (0, 10, 3)", "nrc not in (0, 10, 3, 12)"),
    ("ตัด current parse", "if cur is None: alerts.append", "if False: alerts.append"),
    ("ตัดเช็ค end-of-check", '("end-of-check", r"^end-of-check$"), ', ""),
    ("ตัดเช็ค a1mtime", '("a1mtime", r"^a1mtime \\d+$"), ', ""),
    ("ssh_rc ไม่เช็ค", "elif rc[-1] != 0:", "elif False:"),
    ("ฐานไม่คง", 'old = prev.get("base") or', "old ="),
    ("ไม่ตั้งฐานใหม่", "base=pt if rebase else old", "base=old"),
    ("rebase ทุก alert", 'rebase |= tag == "ฐาน"', "rebase |= True"),
    ("stale เฉพาะ next=0", "nrc in (0, 3)", "nrc == 0"),
    ("ไม่ตัดซ้ำ", "not in seen", "not in set()"),
    ("t_ref=now", "t_ref, age = t_start, (now - t_start).total_seconds()", "t_ref, age = now, (now - t_start).total_seconds()"),
    ("s_last ค่าแรก", "s_last = float(c[5])", "s_last = s_last or float(c[5])"),
    ("เพดาน chunk n+1", "lim = CHUNK_X * (k1 - k0) * s_last", "lim = CHUNK_X * (k1 - k0 + 1) * s_last"),
    ("นับแทนลำดับ", 'if not fin or max(i for i, l in enumerate(L) if l.startswith("=== cert_v2 ")) > fin[-1]:', "if len(starts) > len(seen):"),
    ("เพดาน ETA = 10% ล้วน", 'max(ETA_X * ref["rem_s"], lim)', 'ETA_X * ref["rem_s"]'),
    ("เพดาน ETA = chunk ล้วน", 'tol = max(ETA_X * ref["rem_s"], lim)', "tol = lim"),
    ("ETA_X 0.5", "STALL_S, CHUNK_X, ETA_X = 600, 1.5, 0.10", "STALL_S, CHUNK_X, ETA_X = 600, 1.5, 0.50"),
    ("abs(shift)", 'shift = (eta - dt.datetime.fromisoformat(ref["eta"])).total_seconds()', 'shift = abs((eta - dt.datetime.fromisoformat(ref["eta"])).total_seconds())'),
    ("เช็คไม่ครบยังคำนวณ", "complete = not alerts", "complete = True"),
    ("main exit 0 เสมอ", "    return 1 if alerts else 0", "    return 0"),
    ("main ไม่เขียน state", "    if state:\n", "    if False:\n"),
    ("chunk ไม่ gate complete", "if complete and starts and now and s_last:", "if starts and now and s_last:"),
    ("stale >=", "now.timestamp() - mt > STALL_S", "now.timestamp() - mt >= STALL_S"),
    ("chunk age >=", "if age > lim:", "if age >= lim:"),
    ("ETA shift >=", "if shift > tol:", "if shift >= tol:"),
    ("parse start จากหน้า", "k0, k1 = int(t[-4]), int(t[-3])", "k0, k1 = int(t[4]), int(t[5])"),
]  # end MUTANTS


def mutation():
    """ทุก mutant ใน MUTANTS ต้องถูก --selftest จับ (สำเนาใน temp + cert_plan.py) · control ต้องผ่าน → exit 0 / 1 รอด / 2 tool"""
    src = open(os.path.abspath(__file__), encoding="utf-8").read()
    i, j = src.index("MUTANTS = ["), src.index("]  # end MUTANTS")
    pre, blk, post = src[:i], src[i:j], src[j:]
    with tempfile.TemporaryDirectory(prefix="trl_watchmut_") as d:
        shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cert_plan.py"), d)
        def run(text):                                                      # → "PASS" | "FAIL" (selftest จับ) | "CRASH" (Traceback · ไม่ใช่ test จับ)
            p = os.path.join(d, "w.py")
            with open(p, "w", encoding="utf-8", newline="") as f: f.write(text)
            r = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", p, "--selftest"], capture_output=True)
            return "PASS" if r.returncode == 0 else "CRASH" if b"Traceback" in r.stderr else "FAIL"
        if run(src) != "PASS": print("[host19_watch] mutation control FAIL"); return 2
        res = []
        for name, a, b in MUTANTS:
            if (pre + post).count(a) != 1: print(f"[host19_watch] mutation anchor ไม่ใช่ 1 ครั้ง: {name}"); return 2
            mut = (pre.replace(a, b, 1) + blk + post) if a in pre else (pre + blk + post.replace(a, b, 1))
            r = run(mut); res.append(r); print(f"[host19_watch] {'KILLED  ' if r == 'FAIL' else 'CRASHED ' if r == 'CRASH' else 'SURVIVED'} {name}")
    print(f"[host19_watch] mutation control PASS · KILLED {res.count('FAIL')} · CRASHED {res.count('CRASH')} · SURVIVED {res.count('PASS')} / {len(MUTANTS)}")
    return 0 if res.count("FAIL") == len(MUTANTS) else 1                    # CRASH = ไม่ใช่หลักฐานว่า test จับ → ไม่ผ่าน


def main(argv):
    if argv[1:] == ["--selftest"]: return selftest()
    if argv[1:] == ["--mutation"]: return mutation()
    if len(argv) != 3 or argv[1] != "-": print(__doc__); return 2
    stp = argv[2]
    raw = sys.stdin.buffer.read()
    with open(os.path.join(os.path.dirname(os.path.abspath(stp)), "a1_raw.txt"), "wb") as f: f.write(raw)   # byte-exact กับ output ของ ssh (ทุก byte · ก่อน decode)
    text = raw.decode("utf-8", "replace")
    try:
        with open(stp, encoding="utf-8") as f: prev = json.load(f)
    except (OSError, ValueError): prev = {}
    alerts, head, state = judge(text.splitlines(), prev)
    if state:
        with open(stp, "w", encoding="utf-8") as f: json.dump(state, f)
    print(("ALERT " + head + "\n  - " + "\n  - ".join(alerts)) if alerts else ("OK " + head))
    return 1 if alerts else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
