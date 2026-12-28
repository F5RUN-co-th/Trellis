"""ตรวจตารางนิยาม: ทุกแถวค้างมีที่อยู่เดียว · ช่องครบ · ไม้ตามนาฬิกาเปิดปิดในเวลาตลาดเปิดทุกวัน 2012–2020 · usage: check_defs.py [--freeze]"""
import collections, datetime as D, os, re, sys
from zoneinfo import ZoneInfo as Z
import defs as F
HERE = os.path.dirname(os.path.abspath(__file__)); bad = []
L = open(os.path.join(HERE, "..", "..", "RESEARCH_REGISTER.md"), encoding="utf-8").read().split("\n"); cut = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
todo = {i for i, l in enumerate(L, 1) if i > 12 and l.startswith("|") and len(cut(l)) > 1 and re.match("ยังไม่ทดสอบ|ไม่แน่ใจ", cut(l)[1])}
where = collections.defaultdict(set)
for d in F.A: [where[r].add("ก") for r in d["rows"]]
for d in F.B: [where[r].add("ข") for r in d["rows"]]
for k, v in F.OUT.items(): [where[r].add(k) for r in v]; bad += [f"ซ้ำใน {k}"] if len(v) != len(set(v)) else []
found = {i for i, l in enumerate(L, 1) if i > 12 and l.startswith("|") and len(cut(l)) > 1 and cut(l)[1].startswith("พบแต่ยังไม่ยืนยัน")}
bad += [f"แถว {r} ไม่มีที่อยู่" for r in sorted(todo - set(where))] + [f"แถว {r} ไม่ใช่ข้อค้างในสมุด" for r in sorted(set(where) - todo - found)] + [f"แถว {r} มีสองที่อยู่ {v}" for r, v in sorted(where.items()) if len(v) > 1]
tested = {r for d in F.A + F.B for r in d["rows"]}; must = {43, 139, 152, 240, 266, 313, 316} | set(F.OUT["แถวอื่นรับคำตอบ"])        # แถวที่ต้องบอกว่าตอบส่วนไหนและเหลืออะไร
bad += [f"แถว {r} ไม่บอกว่าตอบส่วนไหน แถวใดรับ และเหลืออะไร" for r in sorted(must - set(F.PART))] + [f"แถว {r} ส่วนที่ตอบหรือที่เหลือว่าง" for r, (x, _, y) in F.PART.items() if not (x.strip() and y.strip())] + [f"แถว {r} ผู้รับ {k} ไม่ได้ทดสอบในใบนี้" for r, (_, v, _) in F.PART.items() for k in v or ["ไม่มี"] if k != "ระบบรวม" and k not in tested] + [f"แถว {r} ใน PART ไม่มีที่อยู่" for r in F.PART if r not in where]
for d in F.A:
    n = f"แถว {d['rows']} {d['sig'][:30]}"
    if d["side"] not in ("buy", "sell", "follow", "fade", "learn") or not (d["sig"] and d["var"] and d["enter"] and d["leave"]): bad.append(n + " ช่องไม่ครบ")
    if len({str(x) for x in d["var"]}) != len(d["var"]): bad.append(n + " แบบย่อยซ้ำ")
    for e in d["enter"]:
        if e[0] not in ("at", "bar", "event"): bad.append(n + " เข้าไม่รู้จัก")
    for x in d["leave"]:
        if x[0] not in ("hold", "clock", "rule"): bad.append(n + " ออกไม่รู้จัก")
ny, sv = Z(F.NY), Z(F.SV)
def shut(x):                                                                                                   # ตลาดปิด: ศุกร์ 17:00 → อาทิตย์ 18:00 และพักวันละชั่วโมง 17:00–18:00 นิวยอร์ก
    n = x.astimezone(ny); w, h = n.weekday(), n.hour; return w == 5 or (w == 4 and h >= 17) or (w == 6 and h < 18) or h == 17
trades = cross = 0
for d in F.A:
    for e in d["enter"]:
        if e[0] != "at": continue
        for x in d["leave"]:
            if x[0] == "rule": bad.append(f"แถว {d['rows']} เข้าเวลาแต่ออกตามกติกา"); continue
            day, worst = D.date(2012, 1, 2), None
            while day < D.date(2020, 12, 31):
                if day.weekday() in e[3]:
                    h, m = map(int, e[2].split(":")); h -= d["sig"].startswith("MCX") and day > D.date(2018, 12, 30); s = D.datetime(day.year, day.month, day.day, h, m, tzinfo=Z(e[1])).astimezone(D.timezone.utc)
                    if x[0] == "hold": z = s + D.timedelta(minutes=x[1])
                    else:
                        q = s.astimezone(Z(x[1])); hh, mm = map(int, x[2].split(":")); c = D.datetime(q.year, q.month, q.day, hh, mm, tzinfo=Z(x[1])); c = c if c.astimezone(D.timezone.utc) > s else D.datetime.combine(q.date() + D.timedelta(1), D.time(hh, mm), Z(x[1])); z = c.astimezone(D.timezone.utc)
                    trades += 1; mid = any(shut(s + D.timedelta(minutes=k)) for k in range(0, int((z - s).total_seconds() / 60), 5)) or shut(z - D.timedelta(minutes=1)); same = s.astimezone(sv).date() == (z - D.timedelta(minutes=1)).astimezone(sv).date()
                    if mid and d["tag"] != "ข้ามพัก": worst = worst or f"{day} เข้า {s:%H:%M} ออก {z:%H:%M} UTC"
                    cross += mid or not same
                day += D.timedelta(1)
            if worst: bad.append(f"แถว {d['rows']} {d['sig'][:24]} ถือคร่อมช่วงตลาดปิด: {worst}")
late = [f"แถว {d['rows']} {e[2]}" for d in F.A for e in d["enter"] for x in d["leave"] if e[0] == "at" and e[1] == F.NY and x[0] == "hold" and int(e[2][:2]) < 17 and int(e[2][:2]) * 60 + int(e[2][3:]) + x[1] > 1010]; bad += [x + " ออกหลัง 16:50 นิวยอร์ก" for x in late]
by = collections.Counter(); [by.update({"/".join(map(str, d["rows"])): F.cells(d)}) for d in F.A + F.B]
na, nb = sum(map(F.cells, F.A)), sum(F.cells(d) for d in F.B if d["money"]); dia = sum(F.cells(d) for d in F.B if not d["money"])
print(f"แถวค้างในสมุด {len(todo)} · ทดสอบกับทอง {len({r for d in F.A + F.B for r in d['rows']})} · ไม่ทดสอบครั้งนี้ {sum(map(len, F.OUT.values()))}"); print("  " + " · ".join(f"{k} {len(v)}" for k, v in F.OUT.items()))
print(f"ช่อง: กติกาตายตัว {na} (ในนั้นแถว 235 และ 236 = {by['235'] + by['236/266']}) · วิธีเรียน {nb} · รายงานแรงอย่างเดียว {dia}"); print("  " + " · ".join(f"{k}={v}" for k, v in by.items()))
print(f"ไม้ตามนาฬิกาที่ไล่ทุกวัน {trades:,} · ข้ามพักหรือข้ามวัน server {cross:,}")
wait = [f"{d['rows']}: {d['todo']}" for d in F.A + F.B if d["todo"]]; print(f"ต้องตรวจก่อนตรึง {len(wait)}: " + " · ".join(wait))
need = {x for d in F.A + F.B for x in d["data"]} - set(F.CHECKED); print(f"ข้อมูลที่ยังไม่มีผลตรวจ {len(need)}: " + " ".join(sorted(need)))
if "--freeze" in sys.argv and (wait or need): bad.append("ยังมีข้อต้องตรวจ")
print("ไม่ผ่าน:\n  " + "\n  ".join(bad) if bad else "ผ่าน"); sys.exit(bool(bad))
