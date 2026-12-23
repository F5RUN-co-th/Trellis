# -*- coding: utf-8 -*-
"""review_gate — ตรวจบันทึกการ review ก่อนเปิดผล (test) ของ card ฝั่งหา · บันทึกไม่ครบหรือไม่ตรงกับ code บนดิสก์ = ไม่เรียก test
usage: review_gate.py check <บันทึก.json> [script]     ตรวจอย่างเดียว · exit 0/1
       review_gate.py run <บันทึก.json> <script> test <args…>     ตรวจ แล้วเรียก script เมื่อผ่านเท่านั้น
       review_gate.py sha <ไฟล์…> | template | --selftest
บันทึก = Plan/reviews/<card>.json · เฉพาะรอบล่าสุดที่ตัดสิน · ตรวจว่ามีข้อมูลและตรงกับไฟล์ ไม่ได้ตรวจว่าคิดถูก (กันลืม ไม่กันเจตนาหลบ)"""
import hashlib, io, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); AG = tuple("abcdefg"); RESULT = ("Verified", "Contradicted", "Partially", "Inferred", "ไม่ได้ตรวจ"); DECIDE = ("รับ", "รับแบบปรับ", "ไม่รับ", "ดีกว่าแผนเดิม")
TEMPLATE = {"card": "", "card_file": "Plan/….md", "rounds": [{"round": 1, "engineer": "", "utc": "", "verdict": "PASS | PASS-with-changes | FAIL", "stable_plan": "", "win_override": "", "open": [], "files": {"Scripts/….py": "sha256"},
            "findings": [{"id": "", "result": " | ".join(RESULT), "evidence": ""}], "proposals": [dict({"id": "", "decision": " | ".join(DECIDE)}, **{k: "" for k in AG})], "numbers": [{"value": "", "checked": "claude | engineer", "how": ""}]}]}


def sha(p, card=False):
    """LF · card: ไม่นับบรรทัด FREEZE ซึ่งเพิ่มหลัง PASS"""
    b = open(p, "rb").read().replace(b"\r\n", b"\n")
    return hashlib.sha256(re.sub(rb"(?m)^[A-Z0-9]*-?FREEZE sha256 [0-9a-f]{64}\n?", b"", b) if card else b).hexdigest()


def full(x): return isinstance(x, str) and bool(x.strip())
def rounds(rec): return rec.get("rounds") or []


def schema(rec):
    """→ รายการข้อผิดของบันทึกเอง (ไม่ดูไฟล์)"""
    bad = [f"ไม่มี {k}" for k in ("card", "card_file") if not full(rec.get(k))]; R = rounds(rec)
    if not R: return bad + ["ไม่มีรอบ review"]
    if [r.get("round") for r in R] != list(range(1, len(R) + 1)): bad.append("เลขรอบไม่เรียงจาก 1")
    r = R[-1]; bad += [f"รอบล่าสุดไม่มี {k}" for k in ("engineer", "utc") if not full(r.get(k))]; v = r.get("verdict")
    if v not in ("PASS", "PASS-with-changes", "FAIL"): bad.append(f"verdict ผิดรูป: {v!r}")
    elif v != "PASS" and not full(r.get("win_override")) and not (v == "PASS-with-changes" and full(r.get("stable_plan"))): bad.append(f"verdict ล่าสุด = {v} และไม่มีเหตุแผนนิ่งหรือคำสั่งวิน")
    if r.get("open") != []: bad.append(f"ยังมีข้อค้าง {r.get('open')!r}")
    if not r.get("files"): bad.append("ไม่มีรายการไฟล์ที่ Engineer ตรวจ")
    for k in ("findings", "proposals", "numbers"):
        if not isinstance(r.get(k), list): bad.append(f"ไม่มีรายการ {k} (ไม่มีข้อให้ใส่ [])"); continue
        ids = [x.get("id") for x in r[k]] if k != "numbers" else []
        if len(set(ids)) != len(ids) or not all(map(full, ids)): bad.append(f"{k}: id ว่างหรือซ้ำ")
        for x in r[k]:
            n = x.get("id") or x.get("value")
            if k == "findings" and not (x.get("result") in RESULT and full(x.get("evidence"))): bad.append(f"finding {n}: ไม่มีผลตรวจหรือหลักฐาน")
            if k == "proposals" and not (x.get("decision") in DECIDE and all(full(x.get(c)) for c in AG)): bad.append(f"ข้อเสนอ {n}: a–g หรือคำตัดสินไม่ครบ")
            if k == "numbers" and not (full(x.get("value")) and x.get("checked") in ("claude", "engineer") and full(x.get("how"))): bad.append(f"ตัวเลข {n}: ไม่มีสถานะหรือวิธี")
    return bad


def needed(root, script):
    """ไฟล์ใน Scripts/ ที่ script โหลดจริงตอน import"""
    c = "import os,sys; d=os.path.join(sys.argv[1],'Scripts'); sys.path.insert(0,d); __import__(sys.argv[2]); print('\\n'.join('Scripts/'+os.path.basename(m.__file__) for m in list(sys.modules.values()) if getattr(m,'__file__',None) and os.path.dirname(os.path.abspath(m.__file__))==os.path.abspath(d)))"
    r = subprocess.run([sys.executable, "-B", "-c", c, root, os.path.splitext(os.path.basename(script))[0]], capture_output=True, text=True, encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONUTF8="1"))
    if r.returncode or not r.stdout.strip(): raise RuntimeError("โหลด script ไม่ได้: " + r.stderr[-200:])
    return sorted({x for x in r.stdout.split("\n") if x.startswith("Scripts/")})


def check(path, script=None, root=ROOT):
    rec = json.load(io.open(path, encoding="utf-8")); bad = schema(rec)
    if not rounds(rec): return bad
    F = rounds(rec)[-1].get("files") or {}; card = rec.get("card_file")
    if card not in F: bad.append("รายการไฟล์ไม่มี card")
    for f, h in F.items():
        p = os.path.join(root, f)
        if not os.path.isfile(p): bad.append(f"ไม่มีไฟล์ {f}")
        elif sha(p, f == card) != h: bad.append(f"{f} เปลี่ยนหลัง verdict")
    if script: bad += [f"{f} ถูกใช้โดย test แต่ไม่อยู่ในรายการที่ตรวจ" for f in needed(root, script) if f not in F]
    g = subprocess.run(["git", "-C", root, "status", "--porcelain", "--", os.path.abspath(path)] + list(F), capture_output=True, text=True)
    if g.returncode or g.stdout.strip(): bad.append("บันทึกหรือไฟล์ที่ตรวจยังไม่ commit")
    return bad


def selftest():
    import copy, tempfile
    n = []
    def ok(t, c): n.append(bool(c)); print("  OK " if c else "  BAD", t)
    with tempfile.TemporaryDirectory(prefix="trlrev.") as d:
        w = lambda f, s: (os.makedirs(os.path.dirname(os.path.join(d, f)), exist_ok=True), io.open(os.path.join(d, f), "w", encoding="utf-8", newline="").write(s))
        git = lambda *a: subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, check=True)
        w("Scripts/zz_dep.py", "A = 1\n"); w("Scripts/zz_t.py", "import sys, zz_dep\nif __name__ == '__main__': open(sys.argv[2], 'w').write('ran'); sys.exit(0)\n"); w("Plan/c.md", "card\n"); git("init", "-q"); F = ["Scripts/zz_dep.py", "Scripts/zz_t.py", "Plan/c.md"]
        good = {"card": "ZZ", "card_file": "Plan/c.md", "rounds": [{"round": 1, "engineer": "e", "utc": "t", "verdict": "PASS", "open": [], "files": {f: sha(os.path.join(d, f), f == "Plan/c.md") for f in F}, "findings": [{"id": "F1", "result": "Verified", "evidence": "x"}], "proposals": [dict({"id": "P1", "decision": "รับ"}, **{k: "x" for k in AG})], "numbers": [{"value": "1", "checked": "claude", "how": "x"}]}]}
        p = os.path.join(d, "Plan/reviews/ZZ.json")
        def put(rec): w("Plan/reviews/ZZ.json", json.dumps(rec, ensure_ascii=False)); git("add", "-A"); git("commit", "-q", "--allow-empty", "-m", "x")
        put(good); ok("บันทึกครบ = ผ่าน", check(p, "zz_t.py", d) == [])
        def m(t, fn): r = copy.deepcopy(good); fn(r, r["rounds"][-1]); put(r); ok("ตก: " + t, check(p, "zz_t.py", d))
        m("FAIL", lambda r, x: x.update(verdict="FAIL")); m("PASS-with-changes ไม่มีเหตุ", lambda r, x: x.update(verdict="PASS-with-changes")); m("FAIL อ้างแผนนิ่ง", lambda r, x: x.update(verdict="FAIL", stable_plan="x")); m("มีข้อค้าง", lambda r, x: x.update(open=["F1"])); m("ไม่มีช่องข้อค้าง", lambda r, x: x.pop("open"))
        for k in AG: m(f"ข้อเสนอขาด {k}", lambda r, x, k=k: x["proposals"][0].update({k: " "}))
        m("ข้อเสนอไม่มีคำตัดสิน", lambda r, x: x["proposals"][0].pop("decision")); m("finding ไม่มีหลักฐาน", lambda r, x: x["findings"][0].update(evidence="")); m("finding id ซ้ำ", lambda r, x: x["findings"].append(x["findings"][0])); m("เลขไม่มีสถานะ", lambda r, x: x["numbers"][0].pop("checked")); m("ไม่มีรายการ findings", lambda r, x: x.pop("findings"))
        m("ไม่มีรอบ", lambda r, x: r.update(rounds=[])); m("เลขรอบข้าม", lambda r, x: x.update(round=2)); m("รอบล่าสุด FAIL แม้รอบก่อน PASS", lambda r, x: r["rounds"].append(dict(x, round=2, verdict="FAIL"))); m("ไฟล์ที่ test ใช้ไม่อยู่ในรายการ", lambda r, x: x["files"].pop("Scripts/zz_dep.py")); m("ไม่มี card ในรายการ", lambda r, x: x["files"].pop("Plan/c.md"))
        s = copy.deepcopy(good); s["rounds"][0].update(verdict="PASS-with-changes", stable_plan="ถ้อยคำอย่างเดียว"); put(s); ok("แผนนิ่งที่มีเหตุ = ผ่าน", check(p, "zz_t.py", d) == [])
        put(good); w("Plan/c.md", "card\nZZ-FREEZE sha256 " + "a" * 64 + "\n"); git("commit", "-qam", "f"); ok("เพิ่มบรรทัด FREEZE ใน card = ยังผ่าน", check(p, "zz_t.py", d) == [])
        w("Plan/c.md", "card แก้\n"); git("commit", "-qam", "f"); ok("ตก: card เปลี่ยน", check(p, "zz_t.py", d)); w("Plan/c.md", "card\n"); w("Scripts/zz_dep.py", "A = 2\n"); git("commit", "-qam", "f"); ok("ตก: code เปลี่ยนหลัง verdict", check(p, "zz_t.py", d))
        out = os.path.join(d, "out"); ok("run: ไม่ผ่าน = ไม่เรียก test", main(["run", p, "zz_t.py", "test", out], d) == 1 and not os.path.exists(out))
        w("Scripts/zz_dep.py", "A = 1\n"); git("commit", "-qam", "f"); ok("run: ผ่าน = เรียก test", main(["run", p, "zz_t.py", "test", out], d) == 0 and os.path.exists(out)); w("Plan/reviews/ZZ.json", json.dumps(good)); ok("ตก: บันทึกยังไม่ commit", check(p, "zz_t.py", d))
    print(f"[review_gate] selftest {'ALL PASS' if all(n) else 'FAIL'} ({sum(n)}/{len(n)})"); return 0 if all(n) else 1


def main(a, root=ROOT):
    if a == ["--selftest"]: return selftest()
    if a == ["template"]: print(json.dumps(TEMPLATE, ensure_ascii=False, indent=1)); return 0
    if a[:1] == ["sha"] and len(a) > 1:
        for f in a[1:]: print(json.dumps(f.replace("\\", "/")) + ": " + json.dumps(sha(os.path.join(root, f), "/TRELLIS-010_card_" in f.replace("\\", "/"))) + ",")
        return 0
    if (a[:1] == ["check"] and len(a) in (2, 3)) or (a[:1] == ["run"] and len(a) > 3 and a[3] == "test"):
        bad = check(a[1], a[2] if len(a) > 2 else None, root); [print("  ✗", b) for b in bad]; print(f"[review_gate] {'STOP' if bad else 'PASS'} {os.path.basename(a[1])}", flush=True)
        if bad or a[0] == "check": return 1 if bad else 0
        return subprocess.run([sys.executable, "-B", os.path.join(root, "Scripts", os.path.basename(a[2]))] + a[3:]).returncode
    print(__doc__); return 2


if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); sys.exit(main(sys.argv[1:]))
