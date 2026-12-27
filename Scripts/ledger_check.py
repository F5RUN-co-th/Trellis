#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ledger_check.py — TRELLIS-010 Research-Traceability validator + index emitter
(spec: Plan/TRELLIS-010_LEDGER.md CLAIM-0011 · existence+consistency เท่านั้น · ไม่ตัดสิน semantics · fail-loud)

สองโหมด (แยก invocation กัน self-grading · doctrine "Verify ≠ self-grading"):
  --emit-index      สแกน disk → พิมพ์ SCRIPT INDEX skeleton (ASSET=import-scan · EXPERIMENT=__main__)
                    · คนเติม disposition+Claim-ID ลง skeleton แล้ว paste เข้า LEDGER
  (default)         validate LEDGER.md เทียบ disk **สด** (re-derive ตอน commit) → regression guard
  --self-test       รัน self-test (fixtures + golden · จำนวน = ดู output ไม่ hardcode) (pin scan-logic อิสระจาก emit)

checks: (a) cover (b) reproduce-resolves (c) required-fields (d) frontier/carried ref
        (e) script→claim + claim-internal Claim-ID ref (f) __main__→EXPERIMENT (g) imported→ASSET
        (h) non-live claim cited ใน frontier ต้องมี annotation (→/DEAD/=live · กัน bare superseded-cite)
        (i) superseded cite arrow-target ต้องตรง status-target (SSOT=status · กัน denorm-without-sync)
        (j) status ต้องขึ้นต้นด้วย disposition token + superseded ต้องมี →target (enforce P4 · กัน silent false-negative)
        (k) ASSET(imported N) ใน SCRIPT INDEX ต้อง == จำนวน importer จริงบน disk · bare `ASSET` (ไม่มีเลข) = row เขียนมือ → FAIL (กัน index stale เงียบ — AD-4 F4 รอบ 15:
            stale 10/24 แถวขณะ validate PASS · fix = regenerate `--emit-index` ไม่ใช่แก้เลขมือ · เพิ่ม 2026-09-08 วินมอบเป็น technical)
        (m) CLAIM ตั้งแต่ REVIEW_FROM: `observed:` ขึ้นต้นด้วย "Card <ชื่อ>" และ Plan/reviews/<ชื่อ>.json ผ่าน review_gate.schema · ตั้งแต่ STRICT_FROM ผ่าน review_gate.strict ด้วย
            และเป็นของ script ใน `reproduce:` (กันรวมผลเข้า main โดยไม่มีบันทึกการตรวจ · ไม่ตรวจว่าเนื้อหาบันทึกถูก · เพิ่ม 2026-12-24)
            CLAIM ที่ไม่มี card (backfill · เครื่องมือ) = เพิ่มข้อยกเว้นพร้อมเหตุผลใน code ห้ามสร้างบันทึกย้อนหลังเพื่อให้ผ่าน
        (n) เฉพาะ branch ที่รวมผล (MERGE_BRANCHES) หรือ `--merge`: CLAIM เดียวกันต้องไม่มีคำว่ารอผู้ตรวจ และ `evidence-level:`
            อ้างไฟล์ Research/find/<ชื่อ card>_*recompute.py ที่มีจริง (กันรวมร่างที่ยังไม่ผ่านการตรวจหลังเปิดผล · จับการลืม ไม่จับหลักฐานเท็จ)
        (o) ไฟล์ติดตามงาน: ไฟล์หลักไม่เกิน 150 บรรทัด ไฟล์บันทึกไม่เกิน 300 บรรทัด ทุกไฟล์ไม่เกิน 80,000 bytes (นับแบบ LF · กันไฟล์บวมจนตรวจไม่ได้)
"""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LEDGER = ROOT.parent / "Plan" / "TRELLIS-010_LEDGER.md"
MAIN_RE = re.compile(r"if\s+__name__\s*==\s*['\"]__main__['\"]")
CLAIMID_RE = re.compile(r"CLAIM-\d{4}")
# จับทั้ง 2 spelling ของ status-target · re.I ให้ consistent กับ gate ที่เช็คบน lowered (MINOR-3)
SUP_TGT = re.compile(r"superseded(?:→|-by-)CLAIM-(\d{4})", re.I)
# disposition-token vocabulary — `status:` ต้องขึ้นต้นด้วย token ใดตัวหนึ่ง (บังคับโดย check j)
# token ใหม่ในอนาคต = เพิ่ม tuple ที่นี่ (fail-loud by design) · NONLIVE = subset ที่ (h) ใช้
NONLIVE = ("superseded", "dead", "falsified", "inconclusive")
STATUS_TOKENS = ("live", "terminal") + NONLIVE
MERGE_BRANCHES = ("a4-commit-a", "main")   # (n) branch ที่ผลเข้า main · เปลี่ยน branch รวม = แก้ที่นี่
WAITING = re.compile(r"รอ\s*(?:Engineer|SE|Claude)")
STRICT_FROM = 45   # CLAIM แรกหลังพบว่าด่านรับช่อง a–g ที่เป็น "–" · MS-1 (25 ช่อง) และ RR-1 (12 ช่อง) ผ่านไปแล้ว ไม่แก้บันทึกย้อนหลัง
REVIEW_FROM = 35   # CLAIM แรกที่ใช้บันทึก Plan/reviews ทุกใบหลังจากนี้ (0033 มีบันทึกก่อนกติกา · 0034 = AD-4 ใช้ด่านของตัวเอง)
# CLAIM ที่ไม่มี card จึงไม่มีบันทึก Plan/reviews (ข้อ m) → ไฟล์คำนวณซ้ำที่ evidence-level ต้องอ้างแทนชื่อตาม card (ข้อ n ยังตรวจครบ)
# 50 = r14 ขั้น A: วัดค่าเงิน ไม่ใช่ทอง ไม่คิดงบ · กติกา ด่าน และผลตรวจอยู่ใน r14_plan.md และ audit_all_5/6 (ฑ6.183–6.192) · ห้ามสร้างบันทึกย้อนหลัง
NO_CARD = {50: "Research/need_accuracy/r14_recheck.py"}
TOKEN_RE = re.compile(r"^(" + "|".join(STATUS_TOKENS) + r")\b")


def leading_token(st):
    """จุด parse เดียวของ disposition token (single parser — กัน predicate-drift ระหว่าง check h/i/j)"""
    m = TOKEN_RE.match(st.strip().lower())
    return m.group(1) if m else None
REQUIRED = ["observed", "supported", "not-yet-supported", "evidence-level",
            "dependencies", "invalidated-by", "kind", "status", "fairness",
            "correction-lineage", "scope-of-death", "reproduce"]


def scan(scripts_dir):
    """ground-truth จาก disk: (imported_by, has_main) ต่อ module · ast = robust (จับ import a,b / func-level)"""
    files = sorted(p.stem for p in scripts_dir.glob("*.py"))
    fset = set(files)
    imported_by = {f: set() for f in files}
    has_main = set()
    for p in scripts_dir.glob("*.py"):
        mod, src = p.stem, p.read_text(encoding="utf-8", errors="replace")
        if MAIN_RE.search(src):
            has_main.add(mod)
        try:
            tree = ast.parse(src)
        except SyntaxError as e:
            fail(f"parse {mod}: {e}")
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    b = a.name.split(".")[0]
                    if b in fset and b != mod:
                        imported_by[b].add(mod)
            elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                b = n.module.split(".")[0]
                if b in fset and b != mod:
                    imported_by[b].add(mod)
    return files, imported_by, has_main


def emit_index(scripts_dir):
    """skeleton machine-generated · role มาจาก disk-signal ไม่ใช่ hand-list (DEFECT-10)"""
    files, imported_by, has_main = scan(scripts_dir)
    out = ["## SCRIPT INDEX", "> generated by `ledger_check.py --emit-index` · role=disk-signal · เติม <DISP> เอง",
           "> DISP ∈ live→CLAIM-NNNN | superseded→CLAIM-NNNN | legacy→ARCHIVE | reproduce-only(why) | self-test(why)", ""]
    for f in files:
        tags = []
        if imported_by[f]:
            tags.append(f"ASSET(imported {len(imported_by[f])})")
        if f in has_main:
            tags.append("EXPERIMENT=<DISP>")
        out.append(f"- `{f}` :: " + " :: ".join(tags))
    return "\n".join(out)


def parse_ledger(text):
    """แยก SCRIPT-INDEX rows · CLAIM blocks · frontier/carried refs — parse-only ไม่ตัดสิน"""
    index = {}   # name -> {"asset":bool, "exp":disp-or-None, "claim":CLAIM-or-None}
    for m in re.finditer(r"^-\s+`([A-Za-z_]\w*)`\s*::\s*(.+)$", text, re.M):
        name, tail = m.group(1), m.group(2)
        disp = None
        em = re.search(r"EXPERIMENT=([^\s:]+(?:\([^)]*\))?)", tail)
        if em:
            disp = em.group(1)
        cm = CLAIMID_RE.search(tail)
        mi = re.search(r"ASSET\(imported (\d+)\)", tail)   # (k) เลข importer ที่ index ประกาศ (None = row ASSET ไม่มีเลข)
        index[name] = {"asset": "ASSET" in tail, "exp": disp,
                       "claim": cm.group(0) if cm else None,
                       "imported_n": int(mi.group(1)) if mi else None}
    claims = {}  # CLAIM-NNNN -> {field: value}
    for cm in re.finditer(r"^###\s+(CLAIM-\d{4})\s*$(.*?)(?=^###\s+CLAIM-\d{4}|\Z)", text, re.M | re.S):
        cid, body = cm.group(1), cm.group(2)
        fields = {}
        for fm in re.finditer(r"^-\s+\*\*([a-z\-]+):\*\*\s*(.*)$", body, re.M):
            fields[fm.group(1)] = fm.group(2).strip()
        claims[cid] = fields
    # frontier + carried = Claim-IDs อ้างในสอง section (ก่อน ## SCRIPT INDEX)
    head = text.split("## SCRIPT INDEX")[0]
    fc_refs = set(CLAIMID_RE.findall(head))
    return index, claims, fc_refs


ERRORS = []


def fail(msg):
    ERRORS.append(msg)


def validate(scripts_dir, ledger_path, final=False):
    if not ledger_path.exists():
        fail(f"LEDGER not found: {ledger_path}")
        return
    files, imported_by, has_main = scan(scripts_dir)
    text = ledger_path.read_text(encoding="utf-8", errors="replace")
    index, claims, fc_refs = parse_ledger(text)
    diskset, idxset = set(files), set(index)
    # (a) cover — ทุกไฟล์ disk ปรากฏใน index ≥1 role
    for f in diskset - idxset:
        fail(f"(a) cover: `{f}` บน disk แต่ไม่มีใน SCRIPT INDEX")
    for f in idxset - diskset:
        fail(f"(a) cover: `{f}` ใน INDEX แต่ไม่มีบน disk (stale)")
    for f in idxset & diskset:
        if not index[f]["asset"] and not index[f]["exp"]:
            fail(f"(a) cover: `{f}` ไม่มี role ใด (ต้อง ASSET หรือ EXPERIMENT)")
    # (f) __main__ → ต้องมี EXPERIMENT disposition
    for f in has_main & idxset:
        if not index[f]["exp"]:
            fail(f"(f) `{f}` มี __main__ แต่ไม่มี EXPERIMENT disposition (ซ่อน experiment)")
    # (g) imported → ต้องมี ASSET role
    for f in idxset:
        if imported_by.get(f) and not index[f]["asset"]:
            fail(f"(g) `{f}` ถูก import ({len(imported_by[f])}) แต่ไม่มี ASSET role (live dep เสี่ยง archive)")
    # (k) ASSET(imported N) ต้องตรง disk — index stale เงียบ = false sense of coverage (AD-4 F4 รอบ 15 · 10/24 stale ขณะ PASS)
    for f in idxset & diskset:
        n_doc = index[f].get("imported_n")
        n_disk = len(imported_by.get(f, ()))
        if n_doc is not None and n_doc != n_disk:
            fail(f"(k) `{f}` ASSET(imported {n_doc}) แต่ disk = {n_disk} — regenerate `--emit-index` (ห้ามแก้เลขมือ)")
        elif n_doc is None and index[f]["asset"]:
            # emit-index ไม่เคยผลิต bare `ASSET` (ผลิต ASSET(imported N) เฉพาะเมื่อมี importer) → row แบบนี้ = เขียนมือ = bypass (k) (E8/F8 รอบ 20-21)
            fail(f"(k) `{f}` ASSET ไม่มี (imported N) — row เขียนมือ · regenerate `--emit-index`")
    # (c) required fields non-empty
    for cid, fields in claims.items():
        for r in REQUIRED:
            if not fields.get(r):
                fail(f"(c) {cid} field `{r}` หาย/ว่าง")
    # (j) [status-token invariant] `status:` ต้องขึ้นต้นด้วย disposition token — enforce P4
    #     กัน false-negative เงียบของ (h)/(i): status ผิดรูปแบบ = claim ถูกมองเป็น live โดยไม่มีเสียง
    for cid, fields in claims.items():
        stt = fields.get("status", "")          # .get — claim ที่ status หาย (c) รายงานอยู่แล้ว (CRITICAL-1)
        tok = leading_token(stt)
        if tok is None:
            fail(f"(j) {cid} status ไม่ขึ้นต้นด้วย disposition token {'/'.join(STATUS_TOKENS)}: `{stt}`")
        elif tok == "superseded" and not SUP_TGT.search(stt):
            fail(f"(j) {cid} superseded แต่ไม่มี →CLAIM-target ใน status: `{stt}`")
    # (b) reproduce resolve → script path จริง
    for cid, fields in claims.items():
        for tok in re.findall(r"Scripts/([A-Za-z_]\w*)\.py", fields.get("reproduce", "")):
            if not (scripts_dir / f"{tok}.py").exists():
                fail(f"(b) {cid} reproduce ชี้ Scripts/{tok}.py ที่ไม่มีจริง")
        for tok in re.findall(r"(?<![\w/])(Research/[\w./-]+?\.py)(?!\w)", fields.get("reproduce", "")):   # script ของใบหรือตัวคำนวณซ้ำที่อยู่นอก Scripts/
            if not (ledger_path.parent.parent / tok).is_file():
                fail(f"(b) {cid} reproduce ชี้ {tok} ที่ไม่มีจริง")
    # (e) script-index EXPERIMENT→CLAIM + claim-internal Claim-ID → resolve
    for f, meta in index.items():
        if meta["claim"] and meta["claim"] not in claims:
            fail(f"(e) `{f}` EXPERIMENT→{meta['claim']} แต่ claim block ไม่มี")
    for cid, fields in claims.items():
        for ref in CLAIMID_RE.findall(fields.get("status", "") + " " + fields.get("dependencies", "")):
            if ref not in claims:
                fail(f"(e) {cid} อ้าง {ref} (status/dependencies) แต่ไม่มี block นั้น (dangling)")
    # (d) frontier/carried Claim-ID → resolve
    for ref in fc_refs:
        if ref not in claims:
            fail(f"(d) FRONTIER/CARRIED อ้าง {ref} แต่ claim block ไม่มี")
    # (h) [cite-convention] frontier/carried cite ของ claim ที่ status ≠ live ต้องมี annotation
    #     (→superseded / DEAD / =live fact-level escape) — กัน bare superseded-cite หลอก owner (mechanize convention · ไม่พึ่ง prose)
    head = text.split("## SCRIPT INDEX")[0]
    for br in re.findall(r"\[CLAIM-\d{4}[^\]]*\]", head):
        for cid in CLAIMID_RE.findall(br):
            st = claims.get(cid, {}).get("status", "")
            # (P4 → enforced by check j) leading disposition token · parse ผ่าน leading_token จุดเดียว
            # substring เดิม false-flag "terminal (…superseded-by-…)" / single parser prevents predicate drift
            if leading_token(st) in NONLIVE:
                if not ("→" in br or "dead" in br.lower() or "=live" in br.lower()):
                    fail(f"(h) {cid} (status non-live) cite bare ใน frontier/carried `{br}` — ต้อง annotate (→N/DEAD/=live)")
    # (i) [arrow-target consistency · TRUE invariant] superseded cite ที่มี →target ต้องตรง status-target (SSOT = status field)
    #     (F3) check (h)/(i) scan เฉพาะ bracketed `[CLAIM-…]` · unbracketed slip = rare (convention = bracketed)
    for br in re.findall(r"\[CLAIM-\d{4}[^\]]*\]", head):
        if "=live" in br or "·mag" in br:            # fact-level escape = human-review → skip ทั้ง bracket ก่อน per-cid
            continue
        for cid in CLAIMID_RE.findall(br):
            st_raw = claims.get(cid, {}).get("status", "")
            if leading_token(st_raw) != "superseded":   # superseded-ONLY (กัน [CLAIM-0008 DEAD] false-positive) · parser เดียวกับ (h)/(j)
                continue
            stgt = SUP_TGT.search(st_raw)             # parse target จาก status field (SSOT)
            cm = re.search(r"→(\d{4})", br)           # cite arrow-target
            if not cm:
                fail(f"(i) {cid} superseded แต่ cite ไม่มี arrow-target: `{br}`")
            elif stgt and cm.group(1) != stgt.group(1):
                fail(f"(i) {cid} cite →{cm.group(1)} แต่ status →{stgt.group(1)} — แก้เป็น →{stgt.group(1)}")
    # (m) CLAIM ต้องมีบันทึก review ที่ครบ — ใช้ตัวตรวจเดียวกับที่คุมก่อนเปิดผล (review_gate.schema) ห้ามเขียนเกณฑ์ซ้ำที่นี่
    for cid, fields in claims.items():
        if int(cid[6:]) >= REVIEW_FROM:
            for e in () if int(cid[6:]) in NO_CARD else review_errors(fields, ledger_path.parent / "reviews", int(cid[6:]) >= STRICT_FROM):
                fail(f"(m) {cid} {e}")
            for e in pending_errors(fields, ledger_path.parent.parent, NO_CARD.get(int(cid[6:]))) if final else ():
                fail(f"(n) {cid} {e}")

    # (o) เพดานขนาดไฟล์ติดตามงาน
    for e in size_errors(ledger_path.parent):
        fail(f"(o) {e}")


def size_errors(plan):
    """ไฟล์ติดตามงานที่เกินเพดาน — เกิน = ขึ้นไฟล์ใหม่ ไม่ใช่ย่อหรือลบบันทึกเดิม"""
    main, folder = plan / "TRELLIS-010_continuous_tracker.md", plan / "TRELLIS-010_tracker"
    bad = []
    for p in [main] * main.is_file() + sorted(folder.glob("*.md")):
        x = p.read_bytes().replace(b"\r\n", b"\n")
        n, cap = x.count(b"\n"), 150 if p == main else 300
        if n > cap or len(x) > 80000:
            bad.append(f"{p.name}: {n} บรรทัด {len(x)} bytes เกิน {cap} บรรทัด หรือ 80000 bytes")
    return bad


def pending_errors(fields, root, redo=None):
    """→ รายการสิ่งที่ยังขาดหลังเปิดผล ก่อนรวม main"""
    level, bad = fields.get("evidence-level", ""), []
    if WAITING.search(level + " " + fields.get("fairness", "")):
        bad.append("ยังรอผู้ตรวจ — ห้ามรวมก่อน execution review จบ")
    if redo:                                                      # CLAIM ใน NO_CARD
        return bad if redo in level and (root / redo).is_file() else bad + [f"evidence-level ไม่อ้างไฟล์ {redo} ที่มีจริง"]
    card = re.match(r"Card ([A-Z0-9]+)-(\d+)\b", fields.get("observed", ""))
    own = "".join(card.groups()).lower() if card else ""          # LG-1 → lg1 · ไม่มีชื่อ card = ข้อ (m) แจ้งแล้ว
    if not any((root / p).is_file() for p in re.findall(rf"Research/find/{own}_(?:\w+_)?recompute\.py", level)):
        bad.append(f"evidence-level ไม่อ้างไฟล์ Research/find/{own}_*recompute.py ที่มีจริง")
    return bad


def on_merge_branch(root):
    """อยู่ branch ที่รวมผลไหม · ถาม git ไม่ได้ หรือ detached (git ตอบ "HEAD") = ใช่ (เข้มไว้ก่อน)"""
    try:
        r = subprocess.run(["git", "-C", str(root), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True)
    except OSError:
        return True
    return r.returncode != 0 or r.stdout.strip() in MERGE_BRANCHES + ("HEAD",)


def review_errors(fields, folder, strict=False):
    """→ รายการข้อผิดของบันทึก review ของ CLAIM หนึ่งตัว"""
    import review_gate
    card = re.match(r"Card ([A-Z0-9]+-\d+)\b", fields.get("observed", ""))
    if not card:
        return ["observed ไม่ขึ้นต้นด้วย Card <ชื่อ> จึงหาบันทึก review ไม่ได้"]
    p = folder / f"{card.group(1)}.json"
    if not p.exists():
        return [f"ไม่มีบันทึก review Plan/reviews/{p.name}"]
    try:
        rec = json.loads(p.read_text(encoding="utf-8"))
        bad = [f"{p.name}: {b}" for b in review_gate.schema(rec) + (review_gate.strict(rec) if strict else [])]
        script = str(rec.get("script"))          # path เต็มจาก repo · script ของใบอยู่นอก Scripts/ ได้ แต่ reproduce ต้องอ้าง path เดียวกัน
        bad += [f"{p.name}: {rec.get(k)} ไม่อยู่ใน files ของรอบล่าสุด" for k in ("script", "card_file")
                if rec.get(k) not in rec["rounds"][-1]["files"]]
    except Exception as e:                       # บันทึกผิดรูปจนอ่านไม่ได้ = ไม่ผ่าน ไม่ใช่ traceback
        return [f"{p.name}: อ่านบันทึกไม่ได้ ({type(e).__name__}: {e})"]
    if rec.get("card") != card.group(1):
        bad.append(f"{p.name}: บันทึกเป็นของ card {rec.get('card')!r}")
    if not re.search(rf"(?<![\w/]){re.escape(script)}(?!\w)", fields.get("reproduce", "")):
        bad.append(f"{p.name}: script {script!r} ไม่อยู่ใน reproduce ของ CLAIM")
    return bad


# ─────────────────────────── self-test (fixtures + golden) ───────────────────────────
def _write(d, name, body):
    (d / f"{name}.py").write_text(body, encoding="utf-8")


def self_test():
    import tempfile
    passed = []

    def run_case(desc, build_fn, expect_substr, expect_present=True, final=False):
        # expect_present=False = negative-assert (error ต้อง "ไม่" fire) — regression guard ของ F1
        nonlocal_errors = ERRORS[:]
        ERRORS.clear()
        with tempfile.TemporaryDirectory() as td:
            sd = Path(td) / "Scripts"
            sd.mkdir()
            plan = Path(td) / "Plan"
            plan.mkdir()
            led = plan / "TRELLIS-010_LEDGER.md"
            build_fn(sd, led)
            validate(sd, led, final)
            found = any(expect_substr in e for e in ERRORS)
            hit = found if expect_present else not found
            passed.append((desc, hit, list(ERRORS)))
        ERRORS.clear()
        ERRORS.extend(nonlocal_errors)

    good_claim = ("### CLAIM-0001\n" + "\n".join(
        f"- **{f}:** x" for f in REQUIRED)
        .replace("status:** x", "status:** terminal")   # template "valid claim" ต้องสะอาดใต้ (j) — กัน latent mask (MAJOR-1)
        .replace("reproduce:** x", "reproduce:** python Scripts/a.py") + "\n")

    # (i) field หาย → (c) FAIL
    def fx_i(sd, led):
        _write(sd, "a", "def f():\n    pass\n")
        led.write_text("## SCRIPT INDEX\n- `a` :: ASSET\n## CLAIMS\n### CLAIM-0001\n- **observed:** x\n", encoding="utf-8")
    run_case("(i) missing-field→(c)", fx_i, "(c) CLAIM-0001")

    # (ii) frontier อ้าง Claim ไม่มี → (d) FAIL
    def fx_ii(sd, led):
        _write(sd, "a", "def f():\n    pass\n")
        led.write_text("## FRONTIER\nsee CLAIM-0099\n## SCRIPT INDEX\n- `a` :: ASSET\n", encoding="utf-8")
    run_case("(ii) dangling-frontier→(d)", fx_ii, "(d) FRONTIER")

    # (iii) script ไม่มี role → (a) FAIL
    def fx_iii(sd, led):
        _write(sd, "a", "x = 1\n")
        led.write_text("## SCRIPT INDEX\n- `a` :: \n", encoding="utf-8")
    run_case("(iii) no-role→(a)", fx_iii, "(a) cover: `a` ไม่มี role")

    # (iv) __main__ แต่ไม่มี EXPERIMENT → (f) FAIL
    def fx_iv(sd, led):
        _write(sd, "a", "if __name__ == '__main__':\n    print(1)\n")
        led.write_text("## SCRIPT INDEX\n- `a` :: ASSET\n", encoding="utf-8")
    run_case("(iv) main-no-disp→(f)", fx_iv, "(f) `a`")

    # (v) imported แต่ไม่มี ASSET → (g) FAIL
    def fx_v(sd, led):
        _write(sd, "a", "def f():\n    pass\n")
        _write(sd, "b", "import a\nif __name__ == '__main__':\n    a.f()\n")
        led.write_text("## SCRIPT INDEX\n- `a` :: EXPERIMENT=legacy→ARCHIVE\n- `b` :: EXPERIMENT=live→CLAIM-0001\n## CLAIMS\n" + good_claim, encoding="utf-8")
    run_case("(v) imported-no-asset→(g)", fx_v, "(g) `a`")

    # (v-k) ASSET(imported 1) แต่ disk มี importer 2 → (k) FAIL · และเลขตรง → (k) ต้องไม่ fire (negative)
    def fx_vk(sd, led):
        _write(sd, "a", "def f():\n    pass\n")
        _write(sd, "b", "import a\nif __name__ == '__main__':\n    a.f()\n")
        _write(sd, "c", "from a import f\nif __name__ == '__main__':\n    f()\n")
        led.write_text("## SCRIPT INDEX\n- `a` :: ASSET(imported 1)\n- `b` :: EXPERIMENT=live→CLAIM-0001\n- `c` :: EXPERIMENT=live→CLAIM-0001\n## CLAIMS\n" + good_claim, encoding="utf-8")
    run_case("(v-k) imported-N-stale→(k)", fx_vk, "(k) `a` ASSET(imported 1) แต่ disk = 2")

    def fx_vk2(sd, led):
        fx_vk(sd, led)
        led.write_text(led.read_text(encoding="utf-8").replace("ASSET(imported 1)", "ASSET(imported 2)"), encoding="utf-8")
    run_case("(v-k2) imported-N-match→no (k)", fx_vk2, "(k) `a`", expect_present=False)

    def fx_vk3(sd, led):
        fx_vk(sd, led)
        led.write_text(led.read_text(encoding="utf-8").replace("ASSET(imported 1)", "ASSET"), encoding="utf-8")
    run_case("(v-k3) bare-ASSET→(k)", fx_vk3, "(k) `a` ASSET ไม่มี (imported N)")

    # (vi) frontier cite superseded claim แบบ bare → (h) FAIL
    def fx_vi(sd, led):
        _write(sd, "a", "def f():\n    pass\n")
        sup = ("### CLAIM-0001\n" + "\n".join(f"- **{f}:** x" for f in REQUIRED)
               .replace("status:** x", "status:** superseded→CLAIM-0001")   # target ครบ กัน (j2) ปน · self-ref กัน (e)
               .replace("reproduce:** x", "reproduce:** python Scripts/a.py") + "\n")
        led.write_text("## FRONTIER\nดู [CLAIM-0001]\n## SCRIPT INDEX\n- `a` :: ASSET\n## CLAIMS\n" + sup, encoding="utf-8")
    run_case("(vi) bare-superseded-cite→(h)", fx_vi, "(h) CLAIM-0001")

    # (vii) frontier cite arrow-target ไม่ตรง status-target → (i) mismatch FAIL
    def fx_vii(sd, led):
        _write(sd, "a", "def f():\n    pass\n")
        sup = ("### CLAIM-0001\n" + "\n".join(f"- **{f}:** x" for f in REQUIRED)
               .replace("status:** x", "status:** superseded→CLAIM-0001")   # self-ref กัน (e) dangling
               .replace("reproduce:** x", "reproduce:** python Scripts/a.py") + "\n")
        led.write_text("## FRONTIER\nดู [CLAIM-0001→9999]\n## SCRIPT INDEX\n- `a` :: ASSET\n## CLAIMS\n" + sup, encoding="utf-8")
    run_case("(vii) arrow-target-mismatch→(i)", fx_vii, "(i) CLAIM-0001 cite →9999")

    # (viii) frontier cite superseded แบบ arrow ว่าง → (i) empty-arrow FAIL
    def fx_viii(sd, led):
        _write(sd, "a", "def f():\n    pass\n")
        sup = ("### CLAIM-0001\n" + "\n".join(f"- **{f}:** x" for f in REQUIRED)
               .replace("status:** x", "status:** superseded→CLAIM-0001")   # target ครบ กัน (j2) ปน · cite ว่างยัง fire (i)
               .replace("reproduce:** x", "reproduce:** python Scripts/a.py") + "\n")
        led.write_text("## FRONTIER\nดู [CLAIM-0001→]\n## SCRIPT INDEX\n- `a` :: ASSET\n## CLAIMS\n" + sup, encoding="utf-8")
    run_case("(viii) empty-arrow→(i)", fx_viii, "(i) CLAIM-0001 superseded แต่ cite ไม่มี arrow-target")

    # (ix) [F1 regression guard · negative-assert] terminal ที่ "มีคำ superseded ข้างใน" cite bare → (h) ต้องไม่ fire
    #      (ใต้ substring เก่าจะ fire = จับ revert startswith→substring ได้)
    def fx_ix(sd, led):
        _write(sd, "a", "def f():\n    pass\n")
        term = ("### CLAIM-0001\n" + "\n".join(f"- **{f}:** x" for f in REQUIRED)
                .replace("status:** x", "status:** terminal (v2 superseded-by-CLAIM-0001)")   # self-ref กัน (e) dangling
                .replace("reproduce:** x", "reproduce:** python Scripts/a.py") + "\n")
        led.write_text("## FRONTIER\nดู [CLAIM-0001]\n## SCRIPT INDEX\n- `a` :: ASSET\n## CLAIMS\n" + term, encoding="utf-8")
    run_case("(ix) terminal-w-superseded-substr NOT→(h)", fx_ix, "(h) CLAIM-0001", expect_present=False)

    # (x) [(j1)] status ไม่ lead ด้วย disposition token → (j) FAIL (เคส false-negative เงียบที่ P4 เตือน)
    def fx_x(sd, led):
        _write(sd, "a", "def f():\n    pass\n")
        bad = ("### CLAIM-0001\n" + "\n".join(f"- **{f}:** x" for f in REQUIRED)
               .replace("status:** x", "status:** re-measured, superseded→CLAIM-0001")   # self-ref กัน (e)
               .replace("reproduce:** x", "reproduce:** python Scripts/a.py") + "\n")
        led.write_text("## SCRIPT INDEX\n- `a` :: ASSET\n## CLAIMS\n" + bad, encoding="utf-8")
    run_case("(x) non-leading-token→(j1)", fx_x, "(j) CLAIM-0001 status ไม่ขึ้นต้นด้วย disposition token")

    # (xi) [(j2)] superseded ไร้ →target ใน status + ไม่ถูก cite ใน frontier ((i) จับไม่ได้) → (j) FAIL
    def fx_xi(sd, led):
        _write(sd, "a", "def f():\n    pass\n")
        sup = ("### CLAIM-0001\n" + "\n".join(f"- **{f}:** x" for f in REQUIRED)
               .replace("status:** x", "status:** superseded")
               .replace("reproduce:** x", "reproduce:** python Scripts/a.py") + "\n")
        led.write_text("## SCRIPT INDEX\n- `a` :: ASSET\n## CLAIMS\n" + sup, encoding="utf-8")
    run_case("(xi) superseded-no-target→(j2)", fx_xi, "(j) CLAIM-0001 superseded แต่ไม่มี →CLAIM-target")

    # golden-fixture: synthetic tree hand-audit — scan-logic ต้องตรง ground-truth (pin อิสระจาก emit)
    #   exotic syntax: no-space __main__ · multiline from-import · dynamic __import__(stdlib) · import a,b
    with tempfile.TemporaryDirectory() as td:
        sd = Path(td) / "Scripts"
        sd.mkdir()
        _write(sd, "lib1", "def a():\n    pass\n")                                    # ASSET-only (no main, imported)
        _write(sd, "lib2", "def b():\n    pass\n")                                    # ASSET-only (imported via multi/multiline)
        _write(sd, "expA", "import lib1, os\nif __name__=='__main__':\n    lib1.a()\n")  # DUAL: no-space main + import a,b
        _write(sd, "expB", "from lib2 import (\n    b,\n)\nx=__import__('pathlib')\nif __name__ == '__main__':\n    b()\n")  # DUAL: multiline-from + dynamic stdlib
        _write(sd, "solo", "if __name__ == '__main__':\n    print('x')\n")            # EXP-only (main, no importer)
        files, imported_by, has_main = scan(sd)
        gold_asset = {f for f in files if imported_by[f]}
        gold_main = has_main
        ok = (gold_asset == {"lib1", "lib2"} and gold_main == {"expA", "expB", "solo"}
              and imported_by["lib1"] == {"expA"} and imported_by["lib2"] == {"expB"})
        passed.append(("golden scan-logic (exotic syntax)", ok, [f"asset={sorted(gold_asset)} main={sorted(gold_main)}"]))

    # (m) บันทึก review — ฐาน = บันทึกที่ครบหนึ่งใบ แล้วทำเสียทีละอย่าง
    rec = {"card": "ZZ-1", "card_file": "Plan/z.md", "script": "Scripts/a.py", "rounds": [{
        "round": 1, "engineer": "e", "utc": "t", "verdict": "PASS", "open": [], "files": {"Scripts/a.py": "0", "Plan/z.md": "0"},
        "findings": [], "proposals": [], "numbers": []}]}

    def fx_m(cid="CLAIM-0035", body=json.dumps(rec), observed="Card ZZ-1 — x", script="a", level="x", made=False):
        def build(sd, led):
            _write(sd, "a", "def f():\n    pass\n")
            (led.parent / "reviews").mkdir()
            if made:
                (sd.parent / "Research" / "find").mkdir(parents=True)
                (sd.parent / "Research" / "find" / "zz1_recompute.py").write_text("", encoding="utf-8")
                for f in NO_CARD.values():
                    (sd.parent / f).parent.mkdir(parents=True, exist_ok=True)
                    (sd.parent / f).write_text("", encoding="utf-8")
            if body is not None:
                (led.parent / "reviews" / "ZZ-1.json").write_text(body, encoding="utf-8")
            led.write_text("## SCRIPT INDEX\n- `a` :: UNCONSUMED\n## CLAIMS\n" + good_claim.replace("CLAIM-0001", cid).replace(
                "**observed:** x", f"**observed:** {observed}").replace("**evidence-level:** x", f"**evidence-level:** {level}").replace("Scripts/a.py", f"Scripts/{script}.py"), encoding="utf-8")
        return build
    last = lambda **k: json.dumps({**rec, "rounds": [{**rec["rounds"][0], **k}]})
    run_case("(m) บันทึกครบ → ไม่ fire", fx_m(), "(m)", expect_present=False)
    run_case("(m) CLAIM ก่อนกติกา ไม่มีบันทึก → ไม่ fire", fx_m("CLAIM-0034", None), "(m)", expect_present=False)
    run_case("(m) ใบเก่า ไม่มีช่องใหม่ → ไม่ fire", fx_m("CLAIM-0044"), "(m)", expect_present=False)
    run_case("(m) ใบใหม่ ไม่มีช่องใหม่", fx_m("CLAIM-0045"), "gates_reviewed")
    run_case("(m) ใบใหม่ ครบ → ไม่ fire", fx_m("CLAIM-0045", json.dumps({**rec, "gates_reviewed": 1})), "(m)", expect_present=False)
    run_case("(m) ไม่มีบันทึก", fx_m(body=None), "ไม่มีบันทึก review")
    run_case("(m) observed ไม่บอกชื่อ card", fx_m(observed="x"), "observed ไม่ขึ้นต้น")
    run_case("(m) verdict FAIL", fx_m(body=last(verdict="FAIL")), "verdict ล่าสุด = FAIL")
    run_case("(m) ยังมีข้อค้าง", fx_m(body=last(open=["R1"])), "ยังมีข้อค้าง")
    run_case("(m) JSON เสีย", fx_m(body="{"), "อ่านบันทึกไม่ได้")
    run_case("(m) rounds ผิดชนิด", fx_m(body=json.dumps({**rec, "rounds": [1]})), "อ่านบันทึกไม่ได้")
    run_case("(m) บันทึกของ card อื่น", fx_m(body=json.dumps({**rec, "card": "YY-1"})), "บันทึกเป็นของ card")
    run_case("(m) บันทึกของ script อื่น", fx_m(body=json.dumps({**rec, "script": "Scripts/b.py"})), "ไม่อยู่ใน reproduce")
    away = json.dumps({**rec, "script": "Research/x/a.py", "rounds": [{**rec["rounds"][0], "files": {"Research/x/a.py": "0", "Plan/z.md": "0"}}]})

    def fx_out(path, made=True, body=away):
        def build(sd, led):
            fx_m(body=body)(sd, led)
            led.write_text(led.read_text(encoding="utf-8").replace("Scripts/a.py", path), encoding="utf-8")
            if made:
                (sd.parent / "Research" / "x").mkdir(parents=True)
                (sd.parent / "Research" / "x" / "a.py").write_text("", encoding="utf-8")
        return build
    run_case("(m) script นอก Scripts/ อ้าง path ตรง มีไฟล์ → ไม่ fire", fx_out("Research/x/a.py"), "CLAIM-0035", expect_present=False)
    run_case("(b) script นอก Scripts/ ไม่มีไฟล์", fx_out("Research/x/a.py", made=False), "(b) CLAIM-0035 reproduce ชี้ Research/x/a.py")
    run_case("(m) script นอก Scripts/ แต่ reproduce อ้าง Scripts/ ชื่อเดียวกัน", fx_m(body=away), "ไม่อยู่ใน reproduce")
    run_case("(m) reproduce อ้างโฟลเดอร์อื่นที่ลงท้ายเหมือนกัน", fx_out("old/Research/x/a.py"), "ไม่อยู่ใน reproduce")
    run_case("(m) files ไม่มี card", fx_m(body=last(files={"Scripts/a.py": "0"})), "Plan/z.md ไม่อยู่ใน files")
    run_case("(m) files ไม่มี script", fx_m(body=last(files={"Plan/z.md": "0"})), "Scripts/a.py ไม่อยู่ใน files")
    # (n) ก่อนรวม main
    done, wait = "L1 (คำนวณซ้ำ · `Research/find/zz1_recompute.py`)", "L1 (รอ Engineer คำนวณซ้ำ · `Research/find/zz1_recompute.py`)"
    run_case("(n) ตรวจแล้ว → ไม่ fire", fx_m(level=done, made=True), "(n)", expect_present=False, final=True)
    run_case("(n) ยังรอผู้ตรวจ", fx_m(level=wait, made=True), "ยังรอผู้ตรวจ", final=True)
    run_case("(n) ร่างบน branch ของใบ → ไม่ fire", fx_m(level=wait), "(n)", expect_present=False)
    run_case("(n) อ้างไฟล์ที่ไม่มี", fx_m(level=done), "ที่มีจริง", final=True)
    run_case("(n) ไม่อ้างไฟล์", fx_m(level="L1", made=True), "ที่มีจริง", final=True)
    run_case("(n) อ้างไฟล์ของใบอื่น", fx_m(observed="Card YY-1 — x", level=done, made=True), "yy1_*recompute.py ที่มีจริง", final=True)
    # NO_CARD — ยกเว้นเฉพาะเลขที่ระบุ และยังต้องอ้างไฟล์คำนวณซ้ำที่มีจริง
    bare, redo = dict(cid="CLAIM-0050", body=None, observed="x"), f"L1 (`{NO_CARD[50]}`)"
    run_case("(m) CLAIM ใน NO_CARD → ไม่ fire", fx_m(**bare), "(m)", expect_present=False)
    run_case("(m) CLAIM ถัดไปไม่ได้รับยกเว้น", fx_m(**{**bare, "cid": "CLAIM-0051"}), "observed ไม่ขึ้นต้น")
    run_case("(n) NO_CARD อ้างไฟล์ที่มี → ไม่ fire", fx_m(**bare, level=redo, made=True), "(n)", expect_present=False, final=True)
    run_case("(n) NO_CARD ไม่อ้างไฟล์", fx_m(**bare, level="L1", made=True), "ที่มีจริง", final=True)
    run_case("(n) NO_CARD อ้างไฟล์ที่ไม่มี", fx_m(**bare, level=redo), "ที่มีจริง", final=True)
    run_case("(n) NO_CARD ยังรอผู้ตรวจ", fx_m(**bare, level=redo + " รอ Engineer", made=True), "ยังรอผู้ตรวจ", final=True)
    run_case("(n) CLAIM ก่อนกติกา → ไม่ fire", fx_m("CLAIM-0034", None, level=wait), "(n)", expect_present=False, final=True)

    with tempfile.TemporaryDirectory() as td:
        git = lambda *a: subprocess.run(["git", "-C", td, "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True)
        got = [on_merge_branch(Path(td))]                                   # ยังไม่มี repo
        git("init", "-b", "main"); git("commit", "--allow-empty", "-m", "a"); got.append(on_merge_branch(Path(td)))
        git("checkout", "-b", "card"); got.append(on_merge_branch(Path(td)))
        git("checkout", "--detach"); got.append(on_merge_branch(Path(td)))
        passed.append(("(n) branch: ไม่มี repo · main · ของใบ · detached", got == [True, True, False, True], [str(got)]))

    # (o) ขอบเพดานพอดี = ผ่าน · เกินหนึ่ง = ไม่ผ่าน · CRLF นับเท่า LF · ต่อเข้า validate จริง
    with tempfile.TemporaryDirectory() as td:
        plan = Path(td); d = plan / "TRELLIS-010_tracker"; d.mkdir(); got = [size_errors(plan)]
        for name, body in (("a.md", b"x\n" * 300), ("a.md", b"x\n" * 301), ("a.md", b"x" * 80000), ("a.md", b"x" * 80001), ("a.md", b"x\r\n" * 300)):
            (d / name).write_bytes(body); got.append(size_errors(plan))
        m = plan / "TRELLIS-010_continuous_tracker.md"
        for k in (150, 151):
            m.write_bytes(b"x\n" * k); got.append(size_errors(plan))
        passed.append(("(o) เพดานไฟล์ติดตามงาน: ขอบพอดีผ่าน เกินหนึ่งไม่ผ่าน", [len(g) for g in got] == [0, 0, 1, 0, 1, 0, 0, 1], [str(got)]))

    def big_tracker(sd, led):
        led.write_text("", encoding="utf-8"); (led.parent / "TRELLIS-010_continuous_tracker.md").write_bytes(b"x\n" * 151)
    run_case("(o) validate เรียกตรวจเพดานจริง", big_tracker, "(o) TRELLIS-010_continuous_tracker.md")

    print("=== ledger_check self-test ===")
    allok = True
    for desc, hit, errs in passed:
        mark = "PASS" if hit else "FAIL"
        if not hit:
            allok = False
        print(f"  [{mark}] {desc}" + ("" if hit else f"  <-- {errs}"))
    # count = derived จาก runtime (SSOT) — ห้าม hardcode "N fixture" ใน prose ที่ไหน (F2)
    n_gold = sum(1 for d, _, _ in passed if d.startswith("golden"))
    print(f"self-test: {len(passed) - n_gold} fixtures + {n_gold} golden")
    print("ALL PASS" if allok else "SELF-TEST FAILED")
    return 0 if allok else 1


def main(argv):
    if "--self-test" in argv:
        return self_test()
    if "--emit-index" in argv:
        print(emit_index(ROOT))
        return 0
    final = "--merge" in argv or on_merge_branch(ROOT.parent)
    validate(ROOT, LEDGER, final)
    if ERRORS:
        print(f"LEDGER CHECK FAIL ({len(ERRORS)}):", file=sys.stderr)
        for e in ERRORS:
            print("  - " + e, file=sys.stderr)
        return 1
    print("LEDGER CHECK PASS" + (" (รวมด่านก่อนรวม main)" if final else ""))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
