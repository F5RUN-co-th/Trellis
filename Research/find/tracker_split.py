# -*- coding: utf-8 -*-
"""tracker_split — แบ่ง Plan/TRELLIS-010_continuous_tracker.md เป็นไฟล์หลัก + Plan/TRELLIS-010_tracker/ โดยย้ายข้อความเดิมทุก byte
usage: tracker_split.py build <base> <main_head.md> | check <base> | refs <base> [branch …] | selftest <base>   (รันที่ราก repo · base = commit ก่อนย้าย) · check และ selftest ใช้ได้เฉพาะที่ commit ที่ย้าย (`7ea2545`) เพราะบันทึกถูกเขียนต่อหลังจากนั้น
main_head.md = ข้อความใหม่ของไฟล์หลัก (งานที่กำลังทำ · ข้อค้าง) วางระหว่างหัวไฟล์เดิมกับ §ข"""
import re, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
MAIN, DIR = Path("Plan/TRELLIS-010_continuous_tracker.md"), Path("Plan/TRELLIS-010_tracker")
r = lambda a, z: [f"ฒ1.{i}" for i in range(a, z + 1)]
PLAN = [("pre2011", "DE-2, MS-2, DC-2, EV-2 บนทองก่อนปี 2011 (1)", "ฏ7 ฏ12 ฏ13 ฏ14".split()), ("pre2011_2", "ใบก่อนปี 2011 (2) · ฒ1.42 มีแถวของ 0013/0010 ด้วย", r(38, 39) + r(41, 51)), ("pre2011_3", "ใบก่อนปี 2011 (3)", r(56, 67)),
        ("AD4", "AD-4 ทุกขั้น", "ก ค ง จ ฉ ฉ2".split()), ("AL1", "AL-1", ["ฒ", "ฒ2"]), ("DE1", "DE-1", ["ฌ"]), ("XA1", "XA-1", ["ฏ8"]), ("SV1", "SV-1", ["ฏ9"]), ("RR1", "RR-1", ["ฏ10"]), ("MS1", "MS-1", ["ฏ11"]), ("JT1", "JT-1", ["ฏ15"]), ("GT1", "GT-1", ["ฏ16"]),
        ("LG1", "LG-1", ["ฏ18"]), ("FL1", "FL-1", ["ฏ19"]), ("TM1", "TM-1", ["ฏ21"]), ("SD1", "SD-1", ["ฏ22"]), ("FD1", "FD-1", ["ฏ23"]), ("BD1", "BD-1", ["ฏ24", "ฑ5"]), ("FL2", "FL-2 (1)", ["ฒ1"] + r(1, 11)), ("FL2_2", "FL-2 (2) · ฒ1.18 และ ฒ1.19 มีเรื่องอื่นด้วย", r(12, 19)),
        ("small_cards", "CE-1, SO-1, NL-1, NL-2, TD-1, FX-1, MX-1, CT-1, CA-1, MG-1, EV-1, EV-2, TK-1", "ช ญ ฎ ฏ0 ฏ2 ฏ3 ฏ4 ฏ5 ฏ6 ฏ ฑ ฑ2 ฏ20".split()), ("short_stop_ask", "ราคาที่ใช้ตรวจ stop ฝั่ง SHORT (1)", r(20, 30)), ("short_stop_ask_2", "ราคาที่ใช้ตรวจ stop ฝั่ง SHORT (2)", r(31, 37) + ["ฒ1.40"] + r(52, 55)),
        ("audit_1", "การตรวจทั้งหมดที่วินสั่ง ครั้งที่ 1", ["ฑ3"]), ("audit_2", "การตรวจทั้งหมดที่วินสั่ง ครั้งที่ 2", ["ฑ4"]), ("lessons", "ข้อผิดของ Claude (§ซ อ่านก่อนจบทุกรอบ) และ script คิวที่วางก่อนตรวจ", ["ซ", "ฏ17"]), ("runs", "เวลาคาดเสร็จของงานที่รัน และลำดับงานเก่า", ["ฐ", "ข2"]), ("log_1", "เรื่องที่ไม่ผูกกับใบใด", ["ฒ1.68"])]
LAB = r"[ก-ฮ]\d*(?:\.\d+)*"; show = lambda b, p: subprocess.run(["git", "show", f"{b}:{p}"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n")


def label(l):
    m = re.match(rf"#{{2,3}} ({LAB})[. ]", l); return m[1] if m and (l.startswith("## ") or m[1].startswith("ฒ1.")) else None


def units(s):
    U = [["HEAD", ""]]
    for l in s.splitlines(True):
        k = label(l)
        if k: U.append([k, ""])
        U[-1][1] += l
    assert len({k for k, _ in U}) == len(U), "ป้ายซ้ำ"; return dict(U)


def short(v):
    o = []
    for k in v:
        n = int(k[3:]) if k.startswith("ฒ1.") else None
        if o and n and o[-1][1] == n - 1: o[-1][1] = n
        else: o.append([k, n])
    return ", ".join(k if n is None or k == f"ฒ1.{n}" else f"{k}–ฒ1.{n}" for k, n in o)


head = lambda f, d: f"# {d}\n> ไฟล์บันทึกของโหมดต่อเนื่อง · สถานะและสารบัญ = `{MAIN.as_posix()}`\n\n"


def index(base):
    return f"## สารบัญ\n- เลขหัวข้อเดิมใช้ต่อ · การอ้างด้วยเลขบรรทัดก่อนแบ่งไฟล์ (เช่น `DE-2.json` 758–806 · `MS-2.json` 1318–1322) ให้เปิด `git show {base}:{MAIN.as_posix()}`\n- บันทึกใหม่ลงไฟล์ของใบนั้น · ไฟล์หลักแก้เฉพาะสถานะ ข้อค้าง §ข และสารบัญ · เพดานไฟล์หลัก 150 บรรทัด ไฟล์บันทึก 300 บรรทัด ทุกไฟล์ 80,000 bytes (`ledger_check` ข้อ o)\n\n| ไฟล์ใน `{DIR.name}/` | เรื่อง | หัวข้อ |\n|---|---|---|\n" + "".join(f"| `{f}.md` | {d} | {short(v)} |\n" for f, d, v in PLAN)


def make(base, new):
    U = units(show(base, MAIN.as_posix())); want = ["HEAD", "ข"] + [k for _, _, v in PLAN for k in v]; assert sorted(want) == sorted(U), ("หัวข้อไม่ครบหรือเกิน", set(want) ^ set(U))
    F = {MAIN.as_posix(): U["HEAD"] + new + U["ข"] + index(base)}
    for f, d, v in PLAN: F[f"{DIR.as_posix()}/{f}.md"] = head(f, d) + "".join(U[k] for k in v)
    return F


def errors(base, F, new):
    """ก: ประกอบกลับได้ต้นทางทุก byte · ข: ทุกหัวข้ออยู่ถูกไฟล์พอดีหนึ่งครั้ง · คืนรายการที่ผิด"""
    src = show(base, MAIN.as_posix()); order = list(units(src)); got, bad = {}, []; exp = {f"{DIR.as_posix()}/{f}.md": (head(f, d), v) for f, d, v in PLAN}
    if set(F) != set(exp) | {MAIN.as_posix()}: bad.append(f"ชุดไฟล์ไม่ตรงผัง {set(F) ^ (set(exp) | {MAIN.as_posix()})}")
    m = F[MAIN.as_posix()]; parts = [m.count(new), m.count(index(base))]
    if parts != [1, 1]: return bad + [f"ข้อความที่เพิ่มในไฟล์หลักไม่ตรง {parts}"]
    exp[MAIN.as_posix()] = ("", ["HEAD", "ข"]); F = dict(F); F[MAIN.as_posix()] = m.replace(new, "", 1).replace(index(base), "", 1)
    for p, (h, v) in exp.items():
        t = F.get(p, "")
        if not t.startswith(h): bad.append(f"{p}: บรรทัดหัวไม่ตรง"); continue
        try: u = units(t[len(h):])
        except AssertionError as e: bad.append(f"{p}: {e}"); continue
        if not u["HEAD"]: del u["HEAD"]
        if list(u) != v: bad.append(f"{p}: หัวข้อ {list(u)} ไม่ตรงผัง {v}")
        for k, x in u.items():
            if k in got: bad.append(f"{k} ซ้ำ")
            got[k] = x
    if "".join(got.get(k, "") for k in order) != src: bad.append("ประกอบกลับไม่ตรงต้นทาง")
    return bad


def disk(): return {p.as_posix(): p.read_bytes().decode("utf-8").replace("\r\n", "\n") for p in [MAIN, *sorted(DIR.glob("*"))]}
def added(F):
    m = F[MAIN.as_posix()]; a = m.index("## กำลังทำ"); return m[a:m.index("\n## ข. ", a) + 1]


def main(a):
    if a[0] == "build":
        assert show(a[1], MAIN.as_posix()) == MAIN.read_bytes().decode("utf-8").replace("\r\n", "\n"), "ไฟล์ใน working tree ไม่ตรง base"; DIR.mkdir(exist_ok=False)
        for p, t in make(a[1], Path(a[2]).read_text(encoding="utf-8")).items(): Path(p).write_text(t, encoding="utf-8", newline="\n")
    F = disk() if a[0] != "refs" else {}
    if a[0] in ("build", "check"):
        b = errors(a[1], F, added(F))
        for p, t in F.items(): print(f"{p:52} {t.count(chr(10)):4} บรรทัด {len(t.encode()):6} bytes")
        print("ข้อความที่เพิ่ม (นอกจากบรรทัดหัวของไฟล์บันทึก):\n" + added(F) + index(a[1])); print("\n".join(b) or "PASS: ประกอบกลับตรงทุก byte · ทุกหัวข้ออยู่ไฟล์ตามผังหนึ่งครั้ง"); return int(bool(b))
    if a[0] == "refs":
        src = show(a[1], MAIN.as_posix()); have = {m[1] for l in src.split("\n") for m in [re.match(rf"#{{2,4}} ({LAB})[. ]", l)] if m}; n = bad = 0
        for br in a[2:] or ["HEAD"]:
            for l in subprocess.run(["git", "grep", "-n", "-I", "-i", "tracker", br, "--", f":!{MAIN.as_posix()}", f":!{DIR.as_posix()}", ":!Research/find/tracker_split.py"], capture_output=True).stdout.decode("utf-8", "replace").split("\n"):
                for m in re.finditer(rf"(?i)tracker(?:\.md`)?((?:[ ,–]|และ|§|{LAB}(?![ก-ฮะ-์]))+)", l):
                    for q in re.findall(rf"{LAB}(?![ก-ฮะ-์\d])", m[1].replace("และ", " ")):
                        n += 1
                        if q not in have: bad += 1; print("ไม่พบ", q, l[:140])
        print(f"การอ้าง {n} จุด · ไม่มีหัวข้อรองรับ {bad}"); return int(bool(bad))
    if a[0] == "selftest":
        new = added(F); g = lambda f: f"{DIR.as_posix()}/{f}.md"; assert not errors(a[1], F, new); ok = True
        def mut(p, fn): G = dict(F); q = G[p].splitlines(True); fn(q); G[p] = "".join(q); return G
        def swap(q): q[9], q[12] = q[12], q[9]
        sep = [i for i, l in enumerate(F[g("JT1")].split("\n")) if l.startswith("|---")][0]; mv = mut(g("JT1"), lambda q: q.pop(sep)); mv[g("GT1")] += F[g("JT1")].splitlines(True)[sep]
        body = lambda f: F[g(f)].split("\n\n", 1); W = dict(F); W[g("XA1")], W[g("SV1")] = body("XA1")[0] + "\n\n" + body("SV1")[1], body("SV1")[0] + "\n\n" + body("XA1")[1]
        dup = dict(F); dup[g("LG1")] += body("FL1")[1]; gone = dict(F); del gone[g("log_1")]
        for n, G in (("ลบหนึ่งบรรทัด", mut(g("JT1"), lambda q: q.pop(9))), ("สลับสองบรรทัด", mut(g("XA1"), swap)), ("ย้ายเส้นคั่นตารางข้ามหัวข้อ", mv), ("วางหัวข้อผิดไฟล์", W), ("ซ้ำหนึ่งหัวข้อ", dup), ("ขาดหนึ่งไฟล์", gone), ("แก้หนึ่งตัวอักษรใน §ข", {**F, MAIN.as_posix(): F[MAIN.as_posix()].replace("blocker", "blocke", 1)})):
            e = errors(a[1], G, new); ok &= bool(e); print("จับได้" if e else "หลุด", "·", n, "·", (e or [""])[0][:110])
        print("selftest", "PASS" if ok else "FAIL"); return int(not ok)


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
