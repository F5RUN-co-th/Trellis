#!/usr/bin/env python3
"""register_find.py — ค้นสมุดงานวิจัยก่อนเริ่มงาน และตรวจว่าสมุดครบ
usage: register_find.py คำค้น [คำค้น ...]   แถวที่มีคำใดคำหนึ่ง เรียงตามจำนวนคำที่ตรง (สมุดทุกเล่ม + LEDGER)
       register_find.py --questions [web]   คำถามทุกแถวของเล่ม 1 หรือเล่ม 2 · อ่านก่อนเริ่มงานวิจัย เพราะการค้นคำพลาดได้เมื่อใช้คำต่างจากสมุด
       register_find.py --check            ทุก CLAIM ใน LEDGER ต้องมีในสมุด · CLAIM ที่อ้างต้องมีจริง · จำนวนช่องและคำตอบต้องถูก · exit 1 = ไม่ผ่าน
       register_find.py --selftest
ไม่พบคำ ≠ ไม่เคยทำ: ลองคำอื่น ทั้งไทยและอังกฤษ"""
import collections, math, re, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
BOOK, WEB, LEDGER = "Research/RESEARCH_REGISTER.md", "Research/RESEARCH_REGISTER_web.md", "Plan/TRELLIS-010_LEDGER.md"
NCOL = {BOOK: 6, WEB: 7}
ANS = ("ไม่พบ", "พบแต่ยังไม่ยืนยัน", "ติดลบ", "ยังไม่ทดสอบ", "ใช้ได้", "ไม่แน่ใจ")
READ = ("อ่านบางส่วน", "บทคัดย่อ", "ยังไม่ได้อ่าน", "เปิดไม่ได้", "คำนวณเอง")

def rows(p):
    return rows_of(p.read_text(encoding="utf-8"))
def rows_of(text):
    out = []; L = text.splitlines(); rule = lambda x: re.fullmatch(r"\|[\s\-:|]+\|", x)
    for i, x in enumerate(L, 1):   # หัวตาราง = บรรทัดที่อยู่เหนือเส้นคั่น (ไม่ดูจากคำขึ้นต้น)
        if x.startswith("|") and not rule(x) and not (i < len(L) and rule(L[i])): out.append((i, [y.strip() for y in re.split(r"(?<!\\)\|", x)[1:-1]]))
    return out

def claims(p):
    return claims_of(p.read_text(encoding="utf-8"))
def claims_of(text):
    out, cur = [], None
    for i, x in enumerate(text.splitlines(), 1):
        m = re.match(r"### (CLAIM-\d{4})", x)
        if m: cur = [i, m[1], ""]; out.append(cur)
        elif x.startswith(("#", "---")): cur = None
        elif cur: cur[2] += x + " "
    return out

def find(root, words):
    hit = []
    def add(where, text, show):
        n = sum(w.lower() in text.lower() for w in words)
        if n: hit.append((-n, len(hit), where, show))
    for f in NCOL:
        for i, c in rows(root / f): add(f"{f}:{i}", " ".join(c), " | ".join(c))
    for i, k, t in claims(root / LEDGER): add(f"{LEDGER}:{i}", k + " " + t, k + " " + t.strip()[:400])
    return sorted(hit)

TAG = "แตะปี 2021+"
FIELD = ("[วัดจากทองจริง]", "[ไม่ใช่คำถามกำไรของทอง]")      # คำปิดต้องบอกสนาม · เครื่องตรวจได้แค่ว่ามีป้าย ความจริงของป้ายผู้ตรวจต้องอ่าน
RETIRED = re.compile(r"จึงไม่เปิดใบ|เปิดไม่ได้เว้นวิน|ห้ามเปิดครั้ง|ห้ามเปิดเหตุ|(?<!เดิม)ครบ 2 จาก 2|เป็นเหตุไม่เปิดใบได้|ติดโควตา|do-not-rerun|ครบสองครั้งแล้ว|ซึ่งครบแล้ว|ไม่มีเหตุพอเปิดใบ")      # กติกาที่วินยกเลิก 28 ธ.ค. 2026
def check(root): return check_text(*((root / f).read_text(encoding="utf-8") for f in (BOOK, WEB, LEDGER)))
def check_text(book, web, ledger):
    err, seen = [], set()
    for f, n, text in ((BOOK, NCOL[BOOK], book), (WEB, NCOL[WEB], web)):
        r = rows_of(text)
        if not r: err.append(f"{f}: ไม่มีแถว")
        for i, c in r:
            if len(c) != n or not all(c): err.append(f"{f}:{i} ช่องไม่ครบ ({len(c)}/{n})"); continue
            k, ok = (c[1], ANS) if f == BOOK else (c[5], READ)
            if not k.startswith(ok): err.append(f"{f}:{i} คำตอบไม่อยู่ในรายการ: {k[:40]}")
            if f == BOOK:
                seen |= set(re.findall(r"CLAIM-\d{4}", " ".join(c)))
                if re.search(r"\b20(2[1-9]|[3-9]\d)\b|2021\+", c[2]) and TAG not in " ".join(c): err.append(f"{f}:{i} ใช้ข้อมูลปี 2021+ แต่ไม่มีป้าย '{TAG}'")
                if k.startswith(("ไม่พบ", "ติดลบ")) and not any(x in k for x in FIELD): err.append(f"{f}:{i} ปิดด้วย {k[:12]} แต่ไม่บอกสนาม {' หรือ '.join(FIELD)}")
                if m := RETIRED.search(" ".join(c)): err.append(f"{f}:{i} ใช้กติกาที่วินยกเลิกแล้ว: {m[0]}")
    L = web.splitlines()
    for i, x in enumerate(L):      # คำค้นของรอบ [M6] ขึ้นไปต้องจดข้อความเต็มครบตามจำนวนที่เขียน ห้ามย่อ
        m = re.match(r"- \[M(\d+)\] (.*)", x)
        if not m or int(m[1]) < 6 or m[2].startswith("ไม่พบ") or "ไม่มีข้อความเต็มในสมุด" in x: continue
        n = next((j for j, y in enumerate(L[i + 1:]) if not y.startswith("  - ")), len(L) - i - 1); q = [y[4:].strip() for y in L[i + 1:i + 1 + n]]; k = re.search(r"ครบ (\d+) คำ:$", x.strip())
        if not k or n != int(k[1]): err.append(f"{WEB}:{i + 1} เขียนว่า {k[1] if k else 'ไม่ระบุกี่'} คำ แต่จดไว้ {n} คำ (รูปแบบ: ครบ N คำ: แล้วบรรทัดละคำ)")
        elif not all(q) or len(set(q)) != n or any("…" in y or "..." in y for y in q): err.append(f"{WEB}:{i + 1} มีคำค้นว่าง ซ้ำ หรือย่อด้วยจุดไข่ปลา")
    real = {k for _, k, _ in claims_of(ledger)}
    return err + [f"{k} ไม่มีในสมุด" for k in sorted(real - seen)] + [f"{k} อ้างในสมุดแต่ไม่มีใน LEDGER" for k in sorted(seen - real)]

STOP = set("the and for with from this that are was not you our can has have any all its into use used using how what when does which paper study research data result results test tests file files read only must project plan claude engineer trellis pdf https http www com org html price prices gold xauusd".split())
# คำที่หมายถึงเรื่องเดียวกัน (หนึ่งบรรทัด = หนึ่งเรื่อง) · เติมเมื่อพบว่าค้นแล้วพลาด
SYN = [x.split("|") for x in """nfp|nonfarm|non-farm|payroll|payrolls|จ้างงาน|jobs report|employment report
cpi|inflation|เงินเฟ้อ
fomc|fed meeting|fed announcement|rate decision|ประชุมเฟด
macro news|news release|economic announcement|macroeconomic announcement|macro announcement|announcement effect|ข่าวเศรษฐกิจ|ข่าวใหญ่
cot|cftc|commitment of traders|commitments of traders|speculative position|net position|positioning|นักเก็งกำไร|ถือครองของกองทุน
real yield|real yields|real rate|real rates|real interest|tips yield|ดอกเบี้ยที่แท้จริง|ดอกเบี้ยจริง
bond yield|bond yields|treasury yield|treasuries|10-year|พันธบัตร
round number|psychological level|psychological price|psychological barrier|price barrier|เลขกลม
dxy|dollar index|us dollar|dollar trend|ดอลลาร์
usdjpy|yen|เยน
eurusd|euro|ยูโร
silver|xagusd|โลหะเงิน
lead lag|lead-lag|leads gold|lead gold|นำทอง|cross-asset lead
turn of month|turn-of-month|turn of the month|month end|month-end|สิ้นเดือน|เปลี่ยนเดือน
day of week|day-of-week|weekday|seasonality|seasonal|ฤดูกาล|วันไหนของสัปดาห์|วันจันทร์ถึงศุกร์
time of day|time-of-day|hour of day|hourly pattern|session drift|overnight drift|overnight return|overnight versus|overnight vs|night session|กลางคืน|intraday seasonality|ช่วงเวลาไหนของวัน
london fix|lbma|pm fix|gold fixing|gold fix|benchmark auction
comex settlement|settlement window|settlement price
opening range|asian range|london breakout|range breakout|ทะลุกรอบ
donchian|prior day high|previous day high|yesterday high|pdh|เมื่อวาน
false breakout|failed breakout|fakeout|stop hunt|liquidity sweep|turtle soup|ทะลุหลอก
mean reversion|mean-reversion|mean reverting|ย้อนกลับหาค่าเฉลี่ย|เด้งกลับหาค่าเฉลี่ย
intraday momentum|last half hour|last half-hour|โมเมนตัมระหว่างวัน|momentum ระหว่างวัน
time series momentum|time-series momentum|trend following|trend-following|cta|แนวโน้มรายวัน
big day|large move|large price move|extreme move|abnormal return|price shock|วันแรง|วิ่งแรงผิดปกติ
spike|momentum burst|volatility burst|แท่งกระชาก|กระชากแรง
directional change|intrinsic time|กลับทิศครบระยะ|กลับตัวชัด
regime|changepoint|change point|structural break|markov switching|เปลี่ยนนิสัย
machine learning|ai|ใช้ ai|deep learning|neural|lstm|xgboost|lightgbm|gradient boosting|random forest|โมเดลทำนาย
tick volume|trading volume|relative volume|volume confirm|volume confirms|ปริมาณซื้อขาย|จำนวน tick
order flow|order imbalance|orderflow|tick imbalance|tick rule
volatility forecast|volatility clustering|garch|realized volatility|vol targeting|ความผันผวน
weekend gap|monday gap|sunday open|opening gap|ช่องว่าง
martingale|grid trading|grid scalp|averaging down|double down|ถัวไม้|ทบไม้
risk of ruin|ruin|account blow|blown account|ล้างพอร์ต|ล้างบัญชี|จะรอดไหม
kelly|position sizing|compounding|เพิ่ม lot|ปรับ lot
pyramiding|scale in|add to winner|adding to winner|เติมไม้
trailing stop|let winners run|let profits run|ปล่อยกำไรวิ่ง
partial close|scale out|breakeven|break-even|ปิดกำไรบางส่วน
pullback|retracement|retest|รอย่อ|ย่อก่อนเข้า|ตอนย่อ
limit order|passive order|คำสั่ง limit
spread|slippage|transaction cost|transaction costs|ต้นทุนต่อไม้|สเปรด
etf flow|gld|etf holdings|กองทุนทอง
central bank|ธนาคารกลาง
retail trader|day trader|day traders|day trading|รายย่อย|เทรดรายวัน
prop firm|funded account|copy trading|signal provider""".split("\n")]
SYN = [(f"§{x[0]}", re.compile("|".join((rf"(?<![a-z0-9]){re.escape(w)}(?![a-z0-9])" if w.isascii() else re.escape(w)) for w in x))) for x in SYN]
def tokens(s):
    """อังกฤษ = คำ · ไทยไม่เว้นวรรค = ช่วงละ 6 ตัวอักษร"""
    s = re.sub(r"https?://\S+|[\w.\-/\\:]+\.(?:md|py|txt|out|json|mq5|csv|sh)\b(?::\d+)?|[A-Za-z]:[/\\]\S+", " ", s.lower())
    t = {w for w in re.findall(r"[a-z][a-z0-9\-]{2,}", s) if w not in STOP}
    for run in re.findall(r"[\u0E00-\u0E7F]+", s): t |= {run[i:i + 6] for i in range(len(run) - 5)}
    return t | {k for k, p in SYN if p.search(s)}
def near(text, books, k=4, least=.12):
    """แถวที่คำถามใกล้ข้อความนี้ที่สุด · books = [(ชื่อไฟล์, แถว)] · คำที่พบน้อยมีน้ำหนักมาก · ต้องตรงสองคำ หรือหนึ่งเรื่องใน SYN"""
    rs = [(f, i, c, tokens(c[0])) for f, r in books for i, c in r]; df = collections.Counter(w for x in rs for w in x[3])
    idf = {w: math.log(1 + len(rs) / n) for w, n in df.items()}; q = tokens(text); Q = sum(idf.get(w, 0) for w in q); out = []
    for f, i, c, t in rs:
        h = q & t
        if len(h) >= 2 or any(w[0] == "§" and w != "§spread" for w in h):
            T = sum(idf[w] for w in t); a = sum(idf[w] for w in h) / math.sqrt(T * min(Q, 3 * T))
            if a >= least: out.append((a, f, i, c))
    return sorted(out, key=lambda x: (-x[0], x[1], x[2]))[:k]
def questions(root, f):
    return "\n".join(f"{i} {re.split(r'[ ][(]', c[0])[0]}" for i, c in rows(root / f))
def brief(f, i, c):
    """คำถาม คำตอบ และข้อจำกัดมาก่อน ตัดเฉพาะส่วนกลาง"""
    a, z = ([c[0], c[1], "ห้ามสรุปเกิน: " + c[4], "เปิดใหม่ได้เมื่อ: " + c[5]], c[2] + " | " + c[3]) if f == BOOK else ([c[0], "ใช้กับเป้า: " + c[6], "อ่านถึง: " + c[5], c[1][:200]], c[2])
    return f"{f}:{i} " + " | ".join(a) + " | " + z[:300]

def selftest():
    bad = []
    with tempfile.TemporaryDirectory() as d:
        r = Path(d); (r / "Plan").mkdir(); (r / "Research").mkdir()
        good = {LEDGER: "### CLAIM-0001\n- ทองหลังข่าว\n### CLAIM-0002\n- เงิน\n---\n", BOOK: "| คำถาม | a | b | c | d | e |\n|---|---|---|---|---|---|\n| ข่าว (news) | ไม่พบ [วัดจากทองจริง] | x | CLAIM-0001 · CLAIM-0002 | y | z |\n",
                WEB: "| คำถาม | a | b | c | d | e | f |\n|---|---|---|---|---|---|---|\n| news | s | x | y | z | บทคัดย่อ | w |\n"}
        def run(f=None, a="", b=""):
            for k, v in good.items(): (r / k).write_text(v.replace(a, b) if k == f else v, encoding="utf-8")
            return check(r)
        for name, got, want in (("สมุดถูก", run(), 0), ("CLAIM หาย", run(BOOK, " · CLAIM-0002", ""), 1), ("CLAIM ไม่มีจริง", run(BOOK, "0002", "0002 CLAIM-0009"), 1),
                                ("ช่องว่าง", run(BOOK, "| y |", "| |"), 3), ("คำตอบผิด", run(BOOK, "ไม่พบ", "ตายแล้ว"), 1), ("ไม่บอกสนาม", run(BOOK, " [วัดจากทองจริง]", ""), 1), ("กติกาที่ยกเลิก", run(BOOK, "| y |", "| เหตุครบ 2 จาก 2 |"), 1), ("สถานะอ่านผิด", run(WEB, "บทคัดย่อ", "เต็ม"), 1), ("ไม่มีแถว", run(WEB, "| news", "news"), 1), ("แถวขึ้นต้นว่าคำถามไม่หาย", run(BOOK, "| ข่าว (news) | ไม่พบ [วัดจากทองจริง] |", "| คำถามข่าว (news) | ตายแล้ว |"), 1), ("ปี 2021+ ไม่มีป้าย", run(BOOK, "| x |", "| 2011–2026 |"), 1)):
            if len(got) != want: bad.append((name, got))
        for name, tail, want in (("คำค้นครบ", "- [M6] x · ครบ 2 คำ:\n  - a\n  - b\n", 0), ("คำค้นขาด", "- [M6] x · ครบ 3 คำ:\n  - a\n  - b\n", 1), ("คำค้นย่อ", "- [M9] x 21 คำ: a · b\n", 1), ("ไม่เขียนจำนวน", "- [M9] x\n  - a\n", 1), ("คำค้นมีจุดไข่ปลา", "- [M9] x · ครบ 1 คำ:\n  - a …\n", 1), ("คำค้นซ้ำ", "- [M9] x · ครบ 2 คำ:\n  - a\n  - a\n", 1), ("เลขอื่นก่อนจำนวน", "- [M9] ตอบ 2 คำถาม · ครบ 1 คำ:\n  - a\n", 0), ("แถวไม่พบ", "- [M9] ไม่พบ: a\n", 0), ("รอบเก่าไม่บังคับ", "- [M5] x (17 คำ)\n", 0)):
            got = check_text(good[BOOK], good[WEB] + "\n" + tail, good[LEDGER])
            if len(got) != want: bad.append((name, got))
        run(); h = find(r, ["NEWS", "ข่าว"])
        if [x[2].split(":")[0] for x in h] != [BOOK, WEB, LEDGER] or find(r, ["ไม่มีคำนี้"]): bad.append(("ค้น", h))
    print("selftest", "PASS" if not bad else f"FAIL {bad}"); return 1 if bad else 0

def main(v):
    sys.stdout.reconfigure(encoding="utf-8")
    if v == ["--selftest"]: return selftest()
    if v[:1] == ["--questions"] and v[1:] in ([], ["web"]):
        f = WEB if v[1:] else BOOK; print(f"{f} (เลขบรรทัด คำถาม)\n" + questions(ROOT, f)); return 0
    if v == ["--check"]:
        e = check(ROOT); print("\n".join(e)); print("REGISTER CHECK", f"FAIL {len(e)}" if e else "PASS"); return 1 if e else 0
    if not v or v[0].startswith("-"): raise SystemExit(__doc__)
    h = find(ROOT, v)
    for n, _, w, s in h[:25]: print(f"[{-n}/{len(v)}] {w}\n    {s}")
    print(f"พบ {len(h)} แถว (แสดง {min(25, len(h))}) · คำค้น: {' · '.join(v)}" + ("" if h else "\nไม่พบคำนี้ ไม่ได้แปลว่าสมุดไม่มี: อ่าน --questions และ --questions web ก่อนสรุป")); return 0
if __name__ == "__main__": raise SystemExit(main(sys.argv[1:]))
