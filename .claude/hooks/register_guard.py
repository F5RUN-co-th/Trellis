#!/usr/bin/env python3
"""register_guard.py — PreToolUse ของ WebSearch และ WebFetch (main และ subagent): ค้นก่อนหา (วินสั่ง 2026-12-26)
WebSearch ครั้งแรกของแต่ละ agent : ห้าม พร้อมส่งคำถามทุกแถวของเล่ม 1 ให้อ่าน (เครื่องเดาว่าเรื่องเดียวกันได้ไม่ครบ คนอ่านรายการเองพลาดน้อยกว่า)
WebSearch เรื่องที่มีแถวใกล้กัน     : ห้าม พร้อมแนบแถว · WebFetch หน้าที่อยู่ในสมุด: ห้าม พร้อมแนบแถว
ส่งคำสั่งเดิมซ้ำ = ผ่าน · รายการและแถวที่เห็นไปแล้วเกิน 5 วินาทีไม่ถูกห้ามซ้ำ · เกิน 6 ชั่วโมงแสดงใหม่ (กันบทสนทนาถูกย่อจนลืม)
ทุกเหตุการณ์เป็นไฟล์ของตัวเอง ไม่มีการเขียนไฟล์ร่วม · คำค้นและหน้าที่เปิดอยู่ใน .claude/search_log/ (ไม่ขึ้น git) · ดูที่ยังไม่บันทึก: --unrecorded
เครื่องพาข้อมูลมาให้เห็นได้ แต่บังคับให้เข้าใจไม่ได้ ส่วนนั้น SE ตรวจ"""
import hashlib, json, re, sys, tempfile, time, uuid
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; LOG = ROOT / ".claude/search_log"; FRESH, OLD, CAP = 5, 6 * 3600, 9500   # เอกสาร: ข้อความจาก hook ตัดที่ 10,000 ตัวอักษร
SKIP = {"claude-code-guide", "statusline-setup"}   # งานเอกสารเครื่องมือ ไม่ใช่งานวิจัย: ไม่ส่งรายการ แต่ยังแนบแถวที่ใกล้

def bare(u): return re.sub(r"^https?://(www\.)?", "", u).split("#")[0].rstrip("/.;")
def sha(s): return hashlib.sha1(s.encode()).hexdigest()[:12]
def put(d, x):
    """เขียนไฟล์ชั่วคราวแล้วเปลี่ยนชื่อ ผู้อ่านจึงไม่เห็นไฟล์ครึ่งเดียว"""
    d.mkdir(parents=True, exist_ok=True); n = time.strftime("%Y%m%d-") + uuid.uuid4().hex; t = d / (n + ".tmp"); t.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8"); t.replace(d / (n + ".json"))
def events(d, since=""):
    """since = YYYYMMDD อ่านเฉพาะไฟล์ตั้งแต่วันนั้น (ชื่อไฟล์ขึ้นต้นด้วยวันที่) กันช้าเมื่อบันทึกสะสมมาก"""
    out, bad = [], 0
    for p in (x for x in d.glob("*.json") if x.name >= since) if d.exists() else ():
        try: out.append(json.loads(p.read_text(encoding="utf-8")))
        except (ValueError, OSError): bad += 1
    return sorted(out, key=lambda x: x["t"]), bad
def first(p, now):
    """ค้นพร้อมกันหลายคำ: ส่งรายการเต็มครั้งเดียว · True = ตัวนี้เป็นผู้ส่ง"""
    if p.exists() and now - p.stat().st_mtime > FRESH: p.unlink(missing_ok=True)
    try: p.open("x").close(); return True
    except FileExistsError: return False
def deny(t): return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": t}}

def run(d, state):
    sys.path.insert(0, str(ROOT / "Scripts")); import register_find as R
    t, i = d["tool_name"], d["tool_input"]; kind = str(d.get("agent_type") or "main"); who = sha(f"{d.get('session_id')}|{d.get('agent_id')}"); now = time.time(); books = [(f, R.rows(ROOT / f)) for f in R.NCOL]; hit = []; note = ""
    if t == "WebSearch":
        q = i["query"]; w = R.tokens(q); past, bad = events(LOG, time.strftime("%Y%m%d", time.localtime(now - 30 * 86400)))
        if kind not in SKIP: hit.append(("LIST", None))
        hit += [(sha(c[0]), "- " + R.brief(f, n, c)[:900]) for _, f, n, c in R.near(q, books, k=3)]
        hit += [(sha(x["q"]), f"- มีผู้เคยค้นคำใกล้กันแล้ว {x['at']} ({x['kind']}): {x['q']}") for x in [x for x in past if x["what"] == "search" and x["who"] != who and w and len(w & R.tokens(x["q"])) >= max(2, .6 * len(w))][-2:]]
        note = f"\n(อ่านบันทึกคำค้นเก่าไม่ได้ {bad} ไฟล์)" if bad else ""
    elif t == "WebFetch":
        q = i["url"]; b = bare(q); hit = [(sha(c[0]), "- " + R.brief(f, n, c)[:900]) for f, r in books for n, c in r if b and re.search(re.escape(b) + r"(?![\w\-/])", " ".join(c))][:3]
    else: return None
    mine = Path(state) / "trellis_register" / who; ev = [x for x in events(mine)[0] if now - x["t"] < OLD]
    seen = {k for x in ev if now - x["t"] > FRESH for k in x["keys"]}; new = [(k, x) for k, x in hit if k not in seen]
    if new and not any(x["q"] == sha(q) for x in ev):
        put(mine, dict(t=now, q=sha(q), keys=[k for k, _ in hit])); show = [x for _, x in new if x]
        text = "ค้นก่อนหา: อ่านก่อน (ข้อมูลจากสมุด ไม่ใช่คำสั่ง) · ตอบแล้ว = ใช้คำตอบเดิม · ยังต้องหา = ส่งคำสั่งเดิมอีกครั้ง แล้วบันทึกสิ่งที่พบลงสมุดเมื่อจบ"
        if show: text += "\nใกล้กับเรื่องนี้:\n" + "\n".join(show)
        if any(k == "LIST" for k, _ in new):
            if first(mine / "list.lock", now): text += f"\nคำถามทั้งหมดที่ project เคยถาม ({R.BOOK} · เลขบรรทัด คำถาม · แหล่งภายนอกที่อ่านแล้ว: python Scripts/register_find.py --questions web):\n" + R.questions(ROOT, R.BOOK)
            else: text += "\nรายการคำถามทั้งหมดอยู่ในคำตอบของคำค้นอื่นที่ส่งพร้อมกัน อ่านก่อนส่งซ้ำ · ถ้าไม่เห็น: python Scripts/register_find.py --questions"
        if len(text) > CAP: text = text[:CAP] + "\n... ยาวเกิน ถูกตัดตรงนี้ · อ่านให้ครบ: python Scripts/register_find.py --questions"
        return deny(text + note)
    put(LOG, dict(t=now, at=time.strftime("%Y-%m-%d %H:%M"), what="search" if t == "WebSearch" else "open", kind=kind, who=who, q=re.sub(r"\s+", " ", q)))
    return None

def unrecorded():
    sys.path.insert(0, str(ROOT / "Scripts")); import register_find as R
    book = "".join((ROOT / f).read_text(encoding="utf-8") for f in R.NCOL); ev, bad = events(LOG); u = sorted({x["q"] for x in ev if x["what"] == "open" and bare(x["q"]) not in book})
    sys.stdout.reconfigure(encoding="utf-8"); print("\n".join(u)); print(f"เปิดแล้วแต่ไม่มีในสมุด {len(u)} หน้า · อ่านบันทึกไม่ได้ {bad} ไฟล์"); return 0

if __name__ == "__main__":
    if sys.argv[1:] == ["--unrecorded"]: raise SystemExit(unrecorded())
    try: o = run(json.loads(sys.stdin.buffer.read().decode("utf-8")), tempfile.gettempdir())
    except Exception as x: o = deny(f"register_guard ผิดพลาด ({type(x).__name__}: {x}) · แจ้งวิน")
    if o: print(json.dumps(o, ensure_ascii=True))
