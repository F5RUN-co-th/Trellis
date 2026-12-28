# -*- coding: utf-8 -*-
"""review_gate — ตรวจบันทึกการ review ก่อนเปิดผล (test) ของ card ฝั่งหา · บันทึกไม่ครบหรือไม่ตรงกับ code บนดิสก์ = ไม่เรียก test
usage: review_gate.py check <บันทึก.json> <script>     ตรวจอย่างเดียว · exit 0/1
       review_gate.py run <บันทึก.json> <script> test <args…>     ตรวจ แล้วเรียก script เมื่อผ่านเท่านั้น · ครั้งเดียวต่อไฟล์ card ทั้งเครื่อง (ONCE/<ชื่อไฟล์ card>.log) · exit 9 = เคยเริ่มแล้ว ไม่รันซ้ำแม้ครั้งก่อนล้ม
       review_gate.py sha <ไฟล์…> | template | --selftest
บันทึก = Plan/reviews/<card>.json · verdict ข้อค้าง และไฟล์ = รอบล่าสุด · finding ข้อเสนอ a–g และตัวเลข = ทุกรอบ · ตรวจว่ามีข้อมูลและตรงกับไฟล์ ไม่ได้ตรวจว่าคิดถูก (กันลืม ไม่กันเจตนาหลบ)
files = sha ที่ Engineer พิมพ์ในรายงาน ห้ามแก้ · changed = ไฟล์ที่แก้หลัง verdict {ไฟล์: {sha, why}}: card ได้เมื่อมีเหตุแผนนิ่ง · Scripts/ ต้องมีรอบใหม่หรือ win_override
ปลดล็อก exit 9: ได้เฉพาะเมื่อไม่มีผลใดๆ ทั้งใน .out, ไฟล์ผลที่ระบุใน argument, โฟลเดอร์ผลของ script (เช่น pre2011_results รวมไฟล์ .part) และไฟล์อื่นทุกไฟล์ที่ script เขียนตอน test (ไล่จาก code เช่น gt1_cells.npz ข้างไฟล์ข้อมูล) คือหยุดก่อนคำนวณ และ Engineer ยืนยันแล้วจากทุกที่ · ทำโดยเปลี่ยนชื่อ .log และ .out เก็บไว้ ห้ามลบ และจดใน tracker · มีผลออกมาแม้บางส่วน = วินตัดสิน
ทำซ้ำผลเก่า (reproduce) = เรียก script ของใบตรงๆ ไม่ผ่าน run
strict = เกณฑ์ที่เข้มกว่า schema ใช้ก่อน test และกับ CLAIM ใหม่ (ledger_check) · บันทึกเก่าไม่ถูกแก้ย้อนหลัง
ไม่ครอบ: คำตอบ a–g ที่สั้นหรือไม่จริง · เรียก test ตรง · เลขที่เข้า LEDGER หลังเปิดผล · ข้อมูล .npz (บรรทัด FREEZE ผูกไว้แล้ว)"""
import ast, datetime, hashlib, io, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); AG = tuple("abcdefg"); RESULT = ("Verified", "Contradicted", "Partially", "Inferred", "ไม่ได้ตรวจ"); DECIDE = ("รับ", "รับแบบปรับ", "ไม่รับ", "ดีกว่าแผนเดิม")
ONCE = "/home/dev-ai/trellis-test/test_once"
TEMPLATE = {"card": "", "script": "Scripts/….py", "card_file": "Plan/….md", "gates_reviewed": "เลขรอบที่ Engineer ตรวจผลด่าน | ไม่มีด่าน: เหตุ", "rounds": [{"round": 1, "engineer": "", "utc": "", "verdict": "PASS | PASS-with-changes | FAIL", "stable_plan": "", "win_override": "", "open": [], "files": {"Scripts/….py": "sha256"}, "changed": {},
            "findings": [{"id": "", "result": " | ".join(RESULT), "evidence": ""}], "proposals": [dict({"id": "", "decision": " | ".join(DECIDE)}, **{k: "" for k in AG})], "numbers": [{"value": "", "checked": "claude | engineer", "how": ""}]}]}


def sha(p, card=False):
    """LF · card: ไม่นับบรรทัด FREEZE ซึ่งเพิ่มหลัง PASS"""
    b = open(p, "rb").read().replace(b"\r\n", b"\n")
    return hashlib.sha256(re.sub(rb"(?m)\n*^[A-Z0-9]*-?FREEZE sha256 [0-9a-f]{64}$", b"", b).rstrip(b"\n") if card else b).hexdigest()


def full(x): return isinstance(x, str) and bool(x.strip())
def said(x): return full(x) and not re.fullmatch(r"[\W_]*(n\W*a|none|null)?[\W_]*", x.strip(), re.I)       # "–" "-" "n/a" เปล่า = ไม่ได้ตอบ · "n/a เพราะ…" = ตอบ
def rounds(rec): return rec.get("rounds") or []


def strict(rec):
    """→ ข้อที่ schema ปล่อยผ่าน: ช่องข้อความที่ไม่มีคำตอบ ("–", n/a เปล่า) ทุกช่องที่ด่านใช้ตัดสิน · เวลาและผู้ตรวจทุกรอบ · รอบที่ตรวจผลด่าน · รูปชื่อ card (เดียวกับ ledger_check m)"""
    R = rounds(rec); g = rec.get("gates_reviewed")
    bad = [f"รอบ {r.get('round')}: ไม่มี {k}" for r in R for k in ("engineer", "utc") if not said(r.get(k))]
    bad += [f"รอบ {r.get('round')}: ข้อเสนอ {p.get('id')}: ช่อง {k} ไม่มีคำตอบ ({p.get(k)!r})" for r in R for p in r.get("proposals") or [] for k in AG if not said(p.get(k))]
    bad += [f"รอบ {r.get('round')}: {k} ไม่มีเหตุ ({r[k]!r})" for r in R for k in ("win_override", "stable_plan") if r.get(k) not in (None, "") and not said(r[k])]
    bad += [f"รอบ {r.get('round')}: {w} ของ {x.get('id') or x.get('value')} ไม่มีคำตอบ ({x.get(w)!r})" for r in R for k, w in (("findings", "evidence"), ("numbers", "how")) for x in r.get(k) or [] if not said(x.get(w))]
    bad += [f"รอบ {r.get('round')}: changed {f}: ไม่มีเหตุ" for r in R for f, c in (r.get("changed") or {}).items() if not (isinstance(c, dict) and said(c.get("why")))]
    if not re.fullmatch(r"[A-Z0-9]+-\d+", str(rec.get("card"))): bad.append(f"ชื่อ card {rec.get('card')!r} ไม่ใช่รูป XX-เลข")
    if not (type(g) is int and 1 <= g <= len(R)) and not (full(g) and g.startswith("ไม่มีด่าน:") and said(g.split(":", 1)[1])): bad.append(f"gates_reviewed = {g!r} ไม่ใช่เลขรอบที่มีจริง หรือ 'ไม่มีด่าน: เหตุ'")
    z = R[-1] if R else {}
    if full(z.get("stable_plan")) and not full(z.get("win_override")): bad += [f"รอบล่าสุด: finding {x.get('id')} material = {x.get('material')!r} ไม่ใช่ N จึงใช้ stable_plan ไม่ได้" for x in z.get("findings") or [] if x.get("material") != "N"]
    return bad


def schema(rec):
    """→ รายการข้อผิดของบันทึกเอง (ไม่ดูไฟล์)"""
    bad = [f"ไม่มี {k}" for k in ("card", "card_file", "script") if not full(rec.get(k))]; R = rounds(rec)
    if not R: return bad + ["ไม่มีรอบ review"]
    if [r.get("round") for r in R] != list(range(1, len(R) + 1)): bad.append("เลขรอบไม่เรียงจาก 1")
    r = R[-1]; bad += [f"รอบล่าสุดไม่มี {k}" for k in ("engineer", "utc") if not full(r.get(k))]; v = r.get("verdict")
    if v not in ("PASS", "PASS-with-changes", "FAIL"): bad.append(f"verdict ผิดรูป: {v!r}")
    elif v != "PASS" and not full(r.get("win_override")) and not (v == "PASS-with-changes" and full(r.get("stable_plan"))): bad.append(f"verdict ล่าสุด = {v} และไม่มีเหตุแผนนิ่งหรือคำสั่งวิน")
    if r.get("open") != []: bad.append(f"ยังมีข้อค้าง {r.get('open')!r}")
    if not r.get("files"): bad.append("ไม่มีรายการไฟล์ที่ Engineer ตรวจ")
    for f, c in (r.get("changed") or {}).items():
        if not (isinstance(c, dict) and full(c.get("sha")) and full(c.get("why"))): bad.append(f"changed {f}: ไม่มี sha หรือเหตุผล")
        if f not in (r.get("files") or {}): bad.append(f"changed {f}: Engineer ไม่ได้ตรวจไฟล์นี้")
        if not full(r.get("win_override")) and not (f == rec.get("card_file") and full(r.get("stable_plan"))): bad.append(f"{f} แก้หลัง verdict ต้องมีรอบใหม่")
    for r in R:
        w = f"รอบ {r.get('round')}: "
        if r.get("verdict") != "PASS" and not r.get("findings"): bad.append(w + "ไม่ใช่ PASS แต่ไม่มี finding")
        if r.get("verdict") != "PASS" and not r.get("proposals"): bad.append(w + "ไม่ใช่ PASS แต่ไม่มีข้อเสนอที่ประเมิน a–g")
        for k in ("findings", "proposals", "numbers"):
            if not isinstance(r.get(k), list): bad.append(w + f"ไม่มีรายการ {k} (ไม่มีข้อให้ใส่ [])"); continue
            ids = [x.get("id") for x in r[k]] if k != "numbers" else []
            if len(set(ids)) != len(ids) or not all(map(full, ids)): bad.append(w + f"{k}: id ว่างหรือซ้ำ")
            for x in r[k]:
                n = x.get("id") or x.get("value")
                if k == "findings" and not (x.get("result") in RESULT and full(x.get("evidence"))): bad.append(w + f"finding {n}: ไม่มีผลตรวจหรือหลักฐาน")
                if k == "proposals" and not (x.get("decision") in DECIDE and all(full(x.get(c)) for c in AG)): bad.append(w + f"ข้อเสนอ {n}: a–g หรือคำตัดสินไม่ครบ")
                if k == "numbers" and not (full(x.get("value")) and x.get("checked") in ("claude", "engineer") and full(x.get("how"))): bad.append(w + f"ตัวเลข {n}: ไม่มีสถานะหรือวิธี")
    return bad


def needed(root, script):
    """→ (ไฟล์ใน Scripts/ ที่ script โหลดจริงตอน import, ชื่อ card ที่ script ใช้ได้: CARD ของตัวเองถ้ามี ไม่มีจึงเป็น CARD ของทุกไฟล์ที่โหลด)"""
    c = "import os,sys; root=os.path.realpath(sys.argv[1]); d=os.path.join(root,'Scripts'); sys.path.insert(0,d); __import__(sys.argv[2]); import json; rel=lambda m: os.path.relpath(os.path.realpath(m.__file__),root).replace(os.sep,'/'); M=[m for m in list(sys.modules.values()) if getattr(m,'__file__',None) and m.__file__.endswith('.py') and os.path.realpath(m.__file__).startswith(root+os.sep) and not any(x in rel(m) for x in ('site-packages','python/'))]; own=getattr(sys.modules[sys.argv[2]],'CARD',None); print('@@'+json.dumps([sorted({rel(m) for m in M}|set(getattr(sys.modules[sys.argv[2]],'NEEDS',()))),sorted({os.path.basename(str(c)) for c in ([own] if own else [getattr(m,'CARD',None) for m in M]) if c})]))"
    r = subprocess.run([sys.executable, "-B", "-c", c, root, os.path.splitext(os.path.basename(script))[0]], capture_output=True, text=True, encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONUTF8="1"))
    if r.returncode or "@@" not in r.stdout: raise RuntimeError("โหลด script ไม่ได้: " + r.stderr[-200:])
    return json.loads(r.stdout.split("@@")[-1])


def lazy(root, use):
    """→ use + ไฟล์ใน Scripts/ ที่ไฟล์เหล่านั้น import แบบเขียนชื่อตรง รวมที่อยู่ในฟังก์ชันซึ่ง needed() มองไม่เห็น · ไม่ครอบ importlib และ __import__"""
    seen, todo = set(), list(use); near = {"Scripts"} | {os.path.dirname(f) for f in use}                      # โฟลเดอร์ของไฟล์ที่โหลดจริง
    while todo:
        f = todo.pop()
        if f in seen: continue
        seen.add(f)
        if not f.endswith(".py"): continue
        for n in ast.walk(ast.parse(io.open(os.path.join(root, f), encoding="utf-8").read())):
            names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module else []
            todo += [g for g in (f"{b}/{x.split('.')[0]}.py" for x in names for b in sorted(near)) if os.path.isfile(os.path.join(root, g))]
    return sorted(seen)


def check(path, script, root=ROOT):
    rec = json.load(io.open(path, encoding="utf-8")); bad = schema(rec)
    if not rounds(rec): return bad
    bad += strict(rec)
    F = dict(rounds(rec)[-1].get("files") or {}); card = rec.get("card_file"); F.update({f: c.get("sha") if isinstance(c, dict) else None for f, c in (rounds(rec)[-1].get("changed") or {}).items()})
    use, cards = needed(root, script); use = lazy(root, use)
    if os.path.basename(str(rec.get("script"))) != os.path.basename(script): bad.append(f"บันทึกนี้เป็นของ {rec.get('script')} ไม่ใช่ {script}")
    if card not in F: bad.append("รายการไฟล์ไม่มี card")
    for f, h in F.items():
        p = os.path.join(root, f)
        if not os.path.isfile(p): bad.append(f"ไม่มีไฟล์ {f}")
        elif sha(p, f == card) != h: bad.append(f"{f} เปลี่ยนหลัง verdict")
    bad += [f"{f} ถูกใช้โดย test แต่ไม่อยู่ในรายการที่ตรวจ" for f in use if f not in F]
    if os.path.basename(str(card)) not in cards: bad.append(f"card ในบันทึก ({card}) ไม่ใช่ card ของ script ({cards})")
    g = subprocess.run(["git", "-C", root, "status", "--porcelain", "--", os.path.abspath(path)] + list(F), capture_output=True, text=True)
    u = subprocess.run(["git", "-C", root, "ls-files", "--error-unmatch", "--", os.path.abspath(path)] + list(F), capture_output=True, text=True)
    if g.returncode or g.stdout.strip() or u.returncode: bad.append("บันทึกหรือไฟล์ที่ตรวจยังไม่ commit")
    return bad


def note(path):
    """พิมพ์สิ่งที่คนอ่านควรเห็นก่อนใช้งบ"""
    R = rounds(json.load(io.open(path, encoding="utf-8")))
    for r in R:
        un = [x.get("id") for x in r.get("findings") or [] if x.get("result") == "ไม่ได้ตรวจ"]; en = [x.get("value") for x in r.get("numbers") or [] if x.get("checked") == "engineer"]
        print(f"  รอบ {r.get('round')} {r.get('verdict')} · finding {len(r.get('findings') or [])} · ข้อเสนอ {len(r.get('proposals') or [])} · ไม่ได้ตรวจ {un} · เลขของ Engineer ที่ Claude ไม่ได้ตรวจ {en} · แก้หลัง verdict {list(r.get('changed') or {})}")


def once(rec, cmd, folder):
    """เริ่ม test ได้ครั้งเดียวต่อไฟล์ card (ไม่ใช่ชื่อที่พิมพ์ในบันทึก) · log สร้างแบบไม่ทับก่อนเริ่ม จึงไม่รันซ้ำแม้ครั้งก่อนล้มกลางทาง · output ของ test อยู่ใน .out"""
    card = os.path.splitext(os.path.basename(str(rec.get("card_file")).replace("\\", "/")))[0].lower(); p = os.path.join(folder, card + ".log"); now = lambda: datetime.datetime.now(datetime.timezone.utc).strftime("%FT%TZ")
    if not card or not os.path.isdir(folder): print(f"[review_gate] STOP ไม่มีชื่อไฟล์ card หรือไม่มีโฟลเดอร์ {folder}"); return 1
    try: log = open(p, "x", encoding="utf-8")
    except FileExistsError: print(f"[review_gate] STOP {card} เคยเริ่ม test แล้ว: {p}"); return 9
    with log, open(os.path.join(folder, card + ".out"), "x", encoding="utf-8") as out:
        log.write(f"start {now()}\ncmd {json.dumps(cmd, ensure_ascii=False)}\n"); log.flush(); rc = subprocess.run(cmd, stdout=out, stderr=subprocess.STDOUT).returncode; log.write(f"exit={rc} {now()}\n")
    print(f"[review_gate] {card} exit={rc} · {p}"); return rc


def selftest():
    import copy, tempfile
    n = []
    def ok(t, c): n.append(bool(c)); print("  OK " if c else "  BAD", t)
    with tempfile.TemporaryDirectory(prefix="trlrev.") as d:
        w = lambda f, s: (os.makedirs(os.path.dirname(os.path.join(d, f)), exist_ok=True), io.open(os.path.join(d, f), "w", encoding="utf-8", newline="").write(s))
        git = lambda *a: subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", *a], capture_output=True, check=True)
        w("Scripts/zz_dep.py", "A = 1\n"); w("Scripts/zz_t.py", "import sys, zz_dep, zz_old\nCARD = 'x/Plan/c.md'\nif __name__ == '__main__': open(sys.argv[2], 'w').write('ran'); sys.exit(0)\n"); w("Plan/c.md", "card\n"); w("Plan/other.md", "card\n"); w("Scripts/zz_old.py", "CARD = 'Plan/other.md'\n"); w("Scripts/zz_v.py", "import zz_old, zz_dep\nzz_old.CARD = 'Plan/c.md'\n"); git("init", "-q"); F = ["Scripts/zz_dep.py", "Scripts/zz_old.py", "Scripts/zz_t.py", "Plan/c.md"]
        good = {"card": "ZZ-1", "script": "Scripts/zz_t.py", "card_file": "Plan/c.md", "gates_reviewed": 1, "rounds": [{"round": 1, "engineer": "e", "utc": "t", "verdict": "PASS", "open": [], "files": {f: sha(os.path.join(d, f), f == "Plan/c.md") for f in F}, "findings": [{"id": "F1", "material": "N", "result": "Verified", "evidence": "x"}], "proposals": [dict({"id": "P1", "decision": "รับ"}, **{k: "x" for k in AG})], "numbers": [{"value": "1", "checked": "claude", "how": "x"}]}]}
        p = os.path.join(d, "Plan/reviews/ZZ.json")
        def put(rec): w("Plan/reviews/ZZ.json", json.dumps(rec, ensure_ascii=False)); git("add", "-A"); git("commit", "-q", "--allow-empty", "-m", "x")
        put(good); ok("บันทึกครบ = ผ่าน", check(p, "zz_t.py", d) == [])
        why = lambda b: len(b) == 1 and "ไม่ใช่ card ของ script" in b[0]
        def other(r): f = r["rounds"][0]["files"]; f.pop("Plan/c.md"); f["Plan/other.md"] = sha(os.path.join(d, "Plan/other.md"), True)
        def m(t, fn): r = copy.deepcopy(good); fn(r, r["rounds"][-1]); put(r); ok("ตก: " + t, check(p, "zz_t.py", d))
        m("FAIL", lambda r, x: x.update(verdict="FAIL")); m("PASS-with-changes ไม่มีเหตุ", lambda r, x: x.update(verdict="PASS-with-changes")); m("FAIL อ้างแผนนิ่ง", lambda r, x: x.update(verdict="FAIL", stable_plan="x")); m("มีข้อค้าง", lambda r, x: x.update(open=["F1"])); m("ไม่มีช่องข้อค้าง", lambda r, x: x.pop("open"))
        for k in AG: m(f"ข้อเสนอขาด {k}", lambda r, x, k=k: x["proposals"][0].update({k: " "}))
        for x0 in ("–", "-", "—", "...", "n/a", "N/A", "na", " – ", "n / a", "None"): m(f"ช่อง a–g = {x0!r}", lambda r, x, x0=x0: x["proposals"][0].update(d=x0))
        m("รอบก่อนมีช่อง –", lambda r, x: r.update(rounds=[dict(x, proposals=[dict(x["proposals"][0], c="–")]), dict(x, round=2)])); m("รอบก่อนไม่มี utc", lambda r, x: r.update(rounds=[dict(x, utc=""), dict(x, round=2)]))
        for g0 in (None, 0, 2, True, "1", "ไม่มีด่าน", "ไม่มีด่าน: ", "ไม่มีด่าน: –"): m(f"gates_reviewed = {g0!r}", lambda r, x, g0=g0: r.update(gates_reviewed=g0))
        for t0, fn in (("n/a พร้อมเหตุ", lambda r: r["rounds"][0]["proposals"][0].update(f="n/a เพราะเอกสารอย่างเดียว")), ("ไม่มี", lambda r: r["rounds"][0]["proposals"][0].update(f="ไม่มี")), ("ไม่มีด่านพร้อมเหตุ", lambda r: r.update(gates_reviewed="ไม่มีด่าน: อ่านอย่างเดียว"))): s = copy.deepcopy(good); fn(s); put(s); ok("ผ่าน: " + t0, check(p, "zz_t.py", d) == [])
        for x0 in ("–", "n/a"):
            m(f"FAIL + win_override {x0}", lambda r, x, x0=x0: x.update(verdict="FAIL", win_override=x0)); m(f"แผนนิ่ง {x0}", lambda r, x, x0=x0: x.update(verdict="PASS-with-changes", stable_plan=x0)); m(f"evidence {x0}", lambda r, x, x0=x0: x["findings"][0].update(evidence=x0)); m(f"how {x0}", lambda r, x, x0=x0: x["numbers"][0].update(how=x0)); m(f"changed.why {x0}", lambda r, x, x0=x0: x.update(win_override="วินสั่ง", changed={"Plan/c.md": {"sha": x["files"]["Plan/c.md"], "why": x0}}))
        for n0 in ("../x", "zz-1", "ZZ", "EV2N"): m(f"ชื่อ card {n0}", lambda r, x, n0=n0: r.update(card=n0))
        m("ข้อเสนอไม่มีคำตัดสิน", lambda r, x: x["proposals"][0].pop("decision")); m("finding ไม่มีหลักฐาน", lambda r, x: x["findings"][0].update(evidence="")); m("finding id ซ้ำ", lambda r, x: x["findings"].append(x["findings"][0])); m("เลขไม่มีสถานะ", lambda r, x: x["numbers"][0].pop("checked")); m("ไม่มีรายการ findings", lambda r, x: x.pop("findings"))
        m("ไม่มีรอบ", lambda r, x: r.update(rounds=[])); m("เลขรอบข้าม", lambda r, x: x.update(round=2)); m("บันทึกของ script อื่น", lambda r, x: r.update(script="Scripts/zz_dep.py")); m("รอบก่อน FAIL ว่างเปล่า", lambda r, x: r.update(rounds=[dict(x, verdict="FAIL", findings=[], proposals=[]), dict(x, round=2)])); m("รอบก่อนขาด a–g", lambda r, x: r.update(rounds=[dict(x, verdict="FAIL", proposals=[{"id": "P", "decision": "รับ"}]), dict(x, round=2)])); m("รอบก่อน FAIL ไม่มีข้อเสนอ", lambda r, x: r.update(rounds=[dict(x, verdict="FAIL", proposals=[]), dict(x, round=2)])); m("รอบล่าสุดแผนนิ่งไม่มีข้อเสนอ", lambda r, x: x.update(verdict="PASS-with-changes", stable_plan="x", proposals=[])); c = copy.deepcopy(good); c["card_file"] = "Plan/other.md"; other(c); put(c); ok("ตกเพราะ card อย่างเดียว: card ของไฟล์ที่ถูก import", why(check(p, "zz_t.py", d))); m("changed ไม่ใช่ dict", lambda r, x: x.update(changed={"Plan/c.md": "x"}))
        v = copy.deepcopy(good); v.update(script="Scripts/zz_v.py"); v["rounds"][0]["files"].update({f: sha(os.path.join(d, f)) for f in ("Scripts/zz_v.py", "Scripts/zz_old.py")}); put(v); ok("script ไม่มี CARD ของตัวเองแต่เขียนทับของไฟล์ที่โหลด = ผ่าน", check(p, "zz_v.py", d) == []); v["card_file"] = "Plan/other.md"; other(v); put(v); ok("ตกเพราะ card อย่างเดียว: card เดิมของไฟล์ที่ถูกเขียนทับ", why(check(p, "zz_v.py", d)))
        m("แผนนิ่งแต่ไม่มี finding", lambda r, x: x.update(verdict="PASS-with-changes", stable_plan="x", findings=[])); m("รอบล่าสุด FAIL แม้รอบก่อน PASS", lambda r, x: r["rounds"].append(dict(x, round=2, verdict="FAIL"))); m("ไฟล์ที่ test ใช้ไม่อยู่ในรายการ", lambda r, x: x["files"].pop("Scripts/zz_dep.py")); m("ไม่มี card ในรายการ", lambda r, x: x["files"].pop("Plan/c.md"))
        s = copy.deepcopy(good); s["rounds"] = [dict(s["rounds"][0], verdict="FAIL"), dict(s["rounds"][0], round=2)]; put(s); ok("FAIL ที่บันทึกครบ แล้ว PASS = ผ่าน", check(p, "zz_t.py", d) == [])
        s = copy.deepcopy(good); s["rounds"][0].update(verdict="PASS-with-changes", stable_plan="ถ้อยคำอย่างเดียว"); put(s); ok("แผนนิ่งที่มีเหตุ = ผ่าน", check(p, "zz_t.py", d) == [])
        for m0 in ("Y", "", None): s["rounds"][0]["findings"][0]["material"] = m0; put(s); b = check(p, "zz_t.py", d); ok(f"ตกเพราะแผนนิ่งกับ material {m0!r} อย่างเดียว", len(b) == 1 and "stable_plan ไม่ได้" in b[0])
        s["rounds"][0]["win_override"] = "วินสั่ง"; put(s); ok("แผนนิ่งกับ material ไม่ใช่ N + คำสั่งวิน = ผ่าน", check(p, "zz_t.py", d) == [])
        w("Scripts/zz_in.py", "B = 1\n"); w("Scripts/zz_dep.py", "A = 1\ndef f():\n    from zz_in import B\n    return B\n"); s = copy.deepcopy(good); s["rounds"][0]["files"]["Scripts/zz_dep.py"] = sha(os.path.join(d, "Scripts/zz_dep.py")); put(s); b = check(p, "zz_t.py", d); ok("ตกเพราะไฟล์ที่ import ในฟังก์ชันอย่างเดียว", len(b) == 1 and "Scripts/zz_in.py ถูกใช้โดย test" in b[0])
        w("Other/zz_far.py", "def f():\n    import zz_far2\n"); w("Other/zz_far2.py", "C = 1\n"); w("Other/zz.json", "{}"); w("Scripts/zz_out.py", "import os, sys\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Other'))\nimport zz_far\nCARD, NEEDS = 'x/Plan/c.md', ('Other/zz.json',)\n"); q = copy.deepcopy(good); q["script"] = "Scripts/zz_out.py"; q["rounds"][0]["files"] = {f: sha(os.path.join(d, f), f == "Plan/c.md") for f in ("Scripts/zz_out.py", "Plan/c.md")}; put(q); b = check(p, "zz_out.py", d); ok("ตกเพราะไฟล์นอก Scripts ที่โหลดจริง ที่ import ในฟังก์ชัน และที่ประกาศใน NEEDS", len(b) == 3 and all(any(f in x for x in b) for f in ("Other/zz_far.py", "Other/zz_far2.py", "Other/zz.json")))
        q["rounds"][0]["files"].update({f: sha(os.path.join(d, f)) for f in ("Other/zz_far.py", "Other/zz_far2.py", "Other/zz.json")}); put(q); ok("ใส่ไฟล์นอก Scripts ครบ = ผ่าน", check(p, "zz_out.py", d) == [])
        s["rounds"][0]["files"]["Scripts/zz_in.py"] = sha(os.path.join(d, "Scripts/zz_in.py")); put(s); ok("ใส่ไฟล์ที่ import ในฟังก์ชันแล้ว = ผ่าน", check(p, "zz_t.py", d) == []); w("Scripts/zz_dep.py", "A = 1\n"); put(good)
        put(good); z = "ZZ-FREEZE sha256 " + "a" * 64
        for n1, c, y in (("เพิ่ม FREEZE", f"card\n{z}\n", 1), ("เพิ่มบรรทัดว่าง + FREEZE", f"card\n\n{z}\n", 1), ("CRLF", f"card\r\n\r\n{z}\r\n", 1), ("FREEZE แล้วมีข้อความต่อท้าย", f"card\n\n{z}\nx\n", 0), ("ข้อความในบรรทัด FREEZE", f"card\n{z} x\n", 0)):
            w("Plan/c.md", c); git("commit", "-qam", "f"); ok(("ผ่าน: " if y else "ตก: ") + n1, (check(p, "zz_t.py", d) == []) == bool(y))
        w("Plan/c.md", "card แก้\n"); git("commit", "-qam", "f"); ok("ตก: card เปลี่ยน", check(p, "zz_t.py", d)); w("Plan/c.md", "card\n"); w("Scripts/zz_dep.py", "A = 2\n"); git("commit", "-qam", "f"); ok("ตก: code เปลี่ยนหลัง verdict", check(p, "zz_t.py", d))
        c2 = lambda f, **k: (lambda s: (s["rounds"][0].update(changed={f: {"sha": sha(os.path.join(d, f), f == "Plan/c.md"), "why": "x"}}, **k), put(s)))(copy.deepcopy(good)); D1 = "Scripts/zz_dep.py"
        c2(D1); ok("ตก: code ใน changed แต่ไม่มีรอบใหม่", check(p, "zz_t.py", d)); c2(D1, verdict="PASS-with-changes", stable_plan="x"); ok("ตก: code ใน changed อ้างแผนนิ่ง", check(p, "zz_t.py", d)); c2(D1, win_override="วินสั่ง"); ok("code ใน changed + คำสั่งวิน = ผ่าน", check(p, "zz_t.py", d) == []); w(D1, "A = 1\n"); w("Plan/c.md", "card ถ้อยคำ\n")
        c2("Plan/c.md"); ok("ตก: card ใน changed ไม่มีเหตุแผนนิ่ง", check(p, "zz_t.py", d)); c2("Plan/c.md", verdict="PASS-with-changes", stable_plan="ถ้อยคำ"); ok("card ใน changed + แผนนิ่ง = ผ่าน", check(p, "zz_t.py", d) == []); w("Plan/c.md", "card\n"); w(D1, "A = 2\n"); put(good)
        out = os.path.join(d, "out"); ok("run: ไม่ผ่าน = ไม่เรียก test", main(["run", p, "zz_t.py", "test", out], d, d) == 1 and not os.path.exists(out) and not os.path.exists(os.path.join(d, "c.log")))
        w("Scripts/zz_dep.py", "A = 1\n"); git("commit", "-qam", "f"); ok("run: ไม่มีโฟลเดอร์ log = ไม่เรียก", main(["run", p, "zz_t.py", "test", out], d, d + "/none") == 1 and not os.path.exists(out)); ok("run: ผ่าน = เรียก test", main(["run", p, "zz_t.py", "test", out], d, d) == 0 and os.path.exists(out) and "exit=0" in open(os.path.join(d, "c.log"), encoding="utf-8").read()); os.remove(out); ok("run ครั้งที่สอง = exit 9 ไม่เรียก", main(["run", p, "zz_t.py", "test", out], d, d) == 9 and not os.path.exists(out)); f2 = os.path.join(d, "f2"); os.mkdir(f2); bad_t = [sys.executable, "-c", "import sys; print(1); sys.exit(3)"]; ok("test ล้ม = คืนรหัสเดิม แล้วครั้งต่อไปไม่รัน", once(good, bad_t, f2) == 3 and once(good, bad_t, f2) == 9); ok("เปลี่ยนชื่อ card ในบันทึก แต่ไฟล์ card เดิม = ไม่รัน", once(dict(good, card="ZZ-2"), bad_t, f2) == 9); ok("ไฟล์ card อื่น = รันได้", once(dict(good, card_file="Plan/d.md"), bad_t, f2) == 3); w("Plan/reviews/ZZ.json", json.dumps(good)); ok("ตก: บันทึกยังไม่ commit", check(p, "zz_t.py", d)); q = os.path.join(d, "Plan/reviews/IG.json"); w(".git/info/exclude", "IG.json\n"); git("checkout", "-q", "--", "."); w("Plan/reviews/IG.json", json.dumps(good)); ok("ตก: บันทึกถูก git ignore", check(q, "zz_t.py", d))
    print(f"[review_gate] selftest {'ALL PASS' if all(n) else 'FAIL'} ({sum(n)}/{len(n)})"); return 0 if all(n) else 1


def main(a, root=ROOT, folder=ONCE):
    if a == ["--selftest"]: return selftest()
    if a == ["template"]: print(json.dumps(TEMPLATE, ensure_ascii=False, indent=1)); return 0
    if a[:1] == ["sha"] and len(a) > 1:
        for f in a[1:]: print(json.dumps(f.replace("\\", "/")) + ": " + json.dumps(sha(os.path.join(root, f), "/TRELLIS-010_card_" in f.replace("\\", "/"))) + ",")
        return 0
    if (a[:1] == ["check"] and len(a) == 3) or (a[:1] == ["run"] and len(a) > 3 and a[3] == "test"):
        bad = check(a[1], a[2], root); [print("  ✗", b) for b in bad]; note(a[1]); print(f"[review_gate] {'STOP' if bad else 'PASS'} {os.path.basename(a[1])}", flush=True)
        if bad or a[0] == "check": return 1 if bad else 0
        return once(json.load(io.open(a[1], encoding="utf-8")), [sys.executable, "-B", os.path.join(root, "Scripts", os.path.basename(a[2]))] + a[3:], folder)
    print(__doc__); return 2


if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); sys.exit(main(sys.argv[1:]))
