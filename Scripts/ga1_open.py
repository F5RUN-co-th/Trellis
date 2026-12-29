#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ga1_open — ใบ GA-1: เปิดผลของทุกข้อค้างกับทองจริงปี 2012–2020 ในครั้งเดียว (สูตร = Research/need_accuracy/r29/defs.py)
usage: ga1_open.py freeze <ข้อมูล 5 ช่อง> <freeze.json>            จด sha ของข้อมูล ตาราง และรุ่นไลบรารี · ไม่คำนวณผล
       ga1_open.py fake <ข้อมูล 5 ช่อง> <โฟลเดอร์ผล> <seed> <แรงที่ฝัง> [quick]    ซ้อมทั้งสายด้วยราคาจำลอง ทุกไฟล์ติดป้าย "ราคาจำลอง"
       ga1_open.py power <ข้อมูล 5 ช่อง> <ไฟล์.md>                ก่อนเปิดผล: กำไรเล็กสุดที่จับได้ของทุกแถวบนทองจริง · ไม่พิมพ์กำไรหรือทิศ
       ga1_open.py redo <ข้อมูล 5 ช่อง> <โฟลเดอร์ผลเดิม> <โฟลเดอร์ใหม่> <ฐาน|ต่ำ25|สูง25> <ข้อ,ข้อ> [seed แรง]    ทำซ้ำเฉพาะข้อที่ล้ม · หยุดถ้าโค้ด ข้อมูล ตาราง หรือไม้ไม่ตรงครั้งเดิม
       ga1_open.py thin <ข้อมูล 5 ช่อง โดย M1 = แท่งบาง> <โฟลเดอร์ผล> <โฟลเดอร์ใหม่> [seed แรง]    หลังเปิดผล: เดินกติกาเดิมบนแท่งบางหนึ่งรอบ
       ga1_open.py chance <โฟลเดอร์ผล> <ไฟล์.md> <โฟลเดอร์แท่งบาง 5 รอบ>    โอกาสผ่านขั้นยืนยันสองค่า ให้วินใช้เลือก · --selftest
       ga1_open.py test <ข้อมูล 5 ช่อง> <โฟลเดอร์ผล>              เปิดทองจริง · เรียกผ่าน review_gate.py run เท่านั้น
ข้อมูล 5 ช่อง = <M1> <data> <fx.npz> <ag.npz> <cot_gold.csv>
test หยุดก่อนอ่านราคาเมื่อข้อมูล ตาราง หรือไลบรารีไม่ตรง freeze.json · คิดที่ราคาทองสามค่า (ฐาน, −25%, +25%) · เขียนผลทุกช่องลงไฟล์ก่อนพิมพ์
คำตอบใช้ราคาฐาน · คำตอบที่เปลี่ยนเมื่อราคาทองเปลี่ยน 25% ได้ป้าย "ขึ้นกับราคาทอง" และใช้สิทธิ์ขั้นยืนยันไม่ได้"""
import csv, glob, hashlib, json, os, re, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R29 = os.path.join(ROOT, "Research", "need_accuracy", "r29"); sys.path[:0] = [R29, os.path.dirname(R29), os.path.join(ROOT, "Scripts")]
import defs, core, learn, maths, market, real, run29
import goal_measure as G5, step5_sim as S5
CARD = "Plan/TRELLIS-010_card_GA1_all_open_rows.md"
FREEZE = "Research/need_accuracy/r29/freeze.json"
NEEDS = (FREEZE, "Research/need_accuracy/r29_plan.md", "Research/need_accuracy/r29_rules.md", "Research/need_accuracy/r29/slip.csv", "Research/need_accuracy/r29/in1_names.txt", "Research/need_accuracy/db1_cost.csv")                                                                                           # ไฟล์ที่ไม่ใช่ .py ซึ่ง review_gate ต้องเห็นในรายการที่ตรวจ
PRICES = (("ฐาน", 1.), ("ต่ำ25", .75), ("สูง25", 1.25)); BASE = 4132.477
COLS = ("id", "row", "name", "way", "pool", "signals", "none", "n", "days", "years", "week", "gross", "net", "low", "se", "sd", "crit", "lo39", "hi28", "find", "half", "line", "stops", "nostop", "waited", "waited_max", "chance", "vol", "same", "report", "real", "alone")


def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def state(args):
    """→ sha ของข้อมูลทุกไฟล์ที่ใช้ ตารางใน repo และรุ่นไลบรารี"""
    m1, data, fx, ag, cot = args; import lightgbm, numpy, scipy, talib; D = {f"M1/{y}": digest(os.path.join(m1, f"XAUUSD_M1_{y}.csv")) for y in range(2011, 2021)}; D.update(fx=digest(fx), ag=digest(ag), cot=digest(cot))
    for d, _, fs in os.walk(data): D.update({"data/" + os.path.relpath(os.path.join(d, f), data).replace("\\", "/"): digest(os.path.join(d, f)) for f in fs})
    T = [*glob.glob(os.path.join(R29, "*.csv")), os.path.join(R29, "in1_names.txt"), os.path.join(R29, "..", "db1_cost.csv")]
    K = [os.path.abspath(__file__), *glob.glob(os.path.join(R29, "*.py")), *(os.path.join(ROOT, "Scripts", x) for x in ("goal_measure.py", "in1_system.py", "step5_sim.py"))]; plain = lambda p: hashlib.sha256(open(p, "rb").read().replace(b"\r\n", b"\n")).hexdigest()
    return dict(data=dict(sorted(D.items())), code={os.path.basename(p): plain(p) for p in sorted(K)}, tables={os.path.basename(p): hashlib.sha256(open(p, "rb").read().replace(b"\r\n", b"\n")).hexdigest() for p in sorted(T)}, libs=dict(python=sys.version.split()[0], numpy=numpy.__version__, scipy=scipy.__version__, lightgbm=lightgbm.__version__, talib=talib.__version__), cells=sum(map(defs.cells, defs.A + defs.B)), price=BASE)


def dollars(x): return "" if x is None or x != x else f"{x:+.2f}"


def parts_of(quick): return [x for x in maths.PARTS if not quick or x not in ("force", "slope", "scale")]


def answers(w, C, rows, G, N, S, field, path, say, parts):
    """คำตอบทีละข้อ · ข้อที่ล้มจดเหตุแล้วทำข้อถัดไป · ท้ายข้อที่จบมีบรรทัด "== จบ <ข้อ>" ให้โปรแกรมแม่เทียบรายชื่อ → รายชื่อข้อที่ล้ม"""
    import resource, traceback; bad = []
    with open(path, "x", encoding="utf-8") as f:
        for p in parts:
            try:
                for _, lines, z in maths.study(w, C, rows, G, N, S["B"][1], [p], system=S["B"][0].get("real", "")): f.write("\n".join([f"[{field}] {x}" for x in lines]) + f"\n== จบ {p}\n\n"); say(f"คำตอบ {p} · {z:.0f} วินาที · หน่วยความจำสูงสุด {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20:.1f} GB")
            except Exception as e: bad.append(p); f.write(f"[{field}] == ล้ม {p}: {type(e).__name__}: {e}\n\n"); say(f"ล้ม {p}\n{traceback.format_exc()}")
            f.flush()
    return bad


def one(args, out, fake=None, quick=False, redo=None):
    """คิดทั้งสายที่ราคาทองค่าเดียว แล้วเขียนไฟล์ · ไม่พิมพ์ผล"""
    field = "ทองจริง" if fake is None else f"ราคาจำลอง seed {fake[0]} แรง {fake[1]}"; log = open(os.path.join(out, "log.txt"), "x", encoding="utf-8"); say = lambda x: (log.write(f"[{field}] {x}\n"), log.flush())
    w = real.world(*args, fake=fake); C, rows, S, (G, N, _, _), good = run29.whole(w, () if quick else tuple(learn.RUN), say, os.path.join(out, "keep"))
    with open(os.path.join(out, "table.csv"), "x", encoding="utf-8-sig", newline="") as f:
        h = csv.writer(f); h.writerow(("ที่มา", *COLS, "late1", "late2", "goal"))
        for r in rows: h.writerow((field, *(r.get(k) for k in COLS), *((r["late"] or [None, None])[:2]), json.dumps(r.get("goal"), ensure_ascii=False) if r.get("goal") else ""))
    with open(os.path.join(out, "trades.csv"), "x", encoding="utf-8-sig", newline="") as f:
        h = csv.writer(f); h.writerow(("ที่มา", "ระบบ", "นาทีเข้า", "นาทีออก", "ฝั่ง", "ก่อนต้นทุน", "สุทธิ 0.39", "สุทธิ 0.28", "ช่อง"))
        for k, (_, tr, _m) in S.items(): h.writerows((field, k, int(w.t[y[0]]), int(w.t[y[1]]), *y[2:6], C[y[6]]["name"]) for y in tr)
    if redo:                                                                                                 # รันซ้ำเฉพาะข้อที่ล้ม: ตารางและไม้ต้องตรงกับการเปิดครั้งเดิมทุกตัว จึงนับเป็นครั้งเดียวกัน
        far = [f for f in ("table.csv", "trades.csv") if digest(os.path.join(out, f)) != digest(os.path.join(redo[0], f))]
        if far: say(f"STOP ไม่ตรงการเปิดครั้งเดิม {far}"); log.close(); return ["ไม่ตรงการเปิดครั้งเดิม"]
    keep = {k: {a: b for a, b in s[0].items() if a not in ("text",)} for k, s in S.items()}
    json.dump(dict(field=field, price=market.PRICE, cells=len(C), rows=len(rows), systems=keep), open(os.path.join(out, "systems.json"), "x", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))
    with open(os.path.join(out, "goal.txt"), "x", encoding="utf-8") as f: f.write("\n\n".join([f"[{field}] ระบบ {k}\n{s[0].get('text', '')}" for k, s in S.items()] + [f"[{field}] {r['name']} {r['way']}\n{r['goal_text']}" for r in good if r.get("goal_text")]))
    bad = answers(w, C, rows, G, N, S, field, os.path.join(out, "maths.txt"), say, redo[1] if redo else parts_of(quick)); log.close(); return bad


def missing(out, quick=False):
    """→ [(ราคา, สิ่งที่ขาด)] เทียบกับรายชื่อที่ต้องมี · โปรแกรมที่ถูกระบบปิดเขียนเหตุเองไม่ได้ จึงตรวจจากไฟล์"""
    bad = []
    for n, _ in PRICES:
        p = os.path.join(out, n, "maths.txt"); done = set(re.findall(r"^== จบ (\S+)$", open(p, encoding="utf-8").read(), re.M)) if os.path.exists(p) else set(); bad += [(n, "ตารางหลัก")] * (not os.path.exists(os.path.join(out, n, "systems.json"))) + [(n, x) for x in parts_of(quick) if x not in done]
    return bad


def said(real, goal):
    """คำตอบสามข้อรวมกัน (มีกำไรจริงไหม · อยู่รอด กำไร จับโอกาส) · ไม่ได้ตรวจ = คำตอบอีกแบบหนึ่ง"""
    return real, json.dumps(goal, sort_keys=True, ensure_ascii=False) if goal else "ไม่ได้ตรวจอยู่รอดและโอกาส"


def report(out, say=print, quick=False):
    """ตารางคำตอบต่อแถวสมุด รวมสามราคา · อ่านจากไฟล์ที่เขียนแล้วเท่านั้น"""
    T = {n: list(csv.DictReader(open(os.path.join(out, n, "table.csv"), encoding="utf-8-sig"))) for n, _ in PRICES if os.path.exists(os.path.join(out, n, "systems.json"))}; lost = missing(out, quick)
    if "ฐาน" not in T: say(f"ยังไม่ครบ: ไม่มีผลที่ราคาฐาน · ขาด {lost}"); return lost
    base = T["ฐาน"]; S = {n: json.load(open(os.path.join(out, n, "systems.json"), encoding="utf-8")) for n in T}; key = lambda r: (r["name"], r["way"]); ans = lambda r: said(r["real"], json.loads(r["goal"]) if r["goal"] else None); other = [{key(r): ans(r) for r in T[n]} for n in T if n != "ฐาน"]; by = {}
    for r in base: r["flip"] = len(T) < len(PRICES) or any(o[key(r)] != ans(r) for o in other); by.setdefault(int(r["row"]), []).append(r)
    L = ([f"**ยังไม่ครบ** ขาด: {', '.join(f'{x} (ราคา{n})' for n, x in lost)}", ""] if lost else []) + [f"ที่มาของทุกเลข: {base[0]['ที่มา']} · ราคาทองที่ใช้คิดเงิน ${BASE:,.2f} · จำนวนราคาที่คิด {len(T)}", "| แถวสมุด | บรรทัดผล | มีกำไรจริง | มีกำไรแต่ใช้ยืนยันไม่ได้ | ไม่มีกำไรทิศนั้น | บอกไม่ได้ | ขึ้นกับราคาทอง | สุทธิต่อไม้ดีสุด ($0.39) | ขอบล่าง | ขอบบน ($0.28) | กำไรเล็กสุดที่จับได้ 80% |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in sorted(by):
        q = by[n]; c = lambda s: sum(r["real"].startswith(s) for r in q); f = lambda r, k: float(r[k]) if r[k] not in ("", "nan") else float("nan"); ok = [r for r in q if r["days"] and int(r["days"]) >= 30]; b = max(ok, key=lambda r: f(r, "net")) if ok else None
        L.append(f"| {n} | {len(q)} | {c('มีกำไรจริง')} | {c('มีกำไร แต่')} | {c('ไม่มีกำไร')} | {c('บอกไม่ได้') + c('รายงาน')} | {sum(r['flip'] for r in q)} | " + (" | ".join(dollars(f(b, k)) for k in ("net", "lo39", "hi28", "find")) if b else "ไม้น้อยกว่า 30 วัน | | |") + " |")
    for k in S["ฐาน"]["systems"]: a = [said(S[n]["systems"][k].get("real"), S[n]["systems"][k].get("goal")) for n in S]; x = S["ฐาน"]["systems"][k]; L.append(f"- ระบบ {k}: {x.get('real')} · {x.get('use')} · {x.get('goal')} · ไม้ {x.get('n')} · สุทธิ {dollars(x.get('net'))}" + (" · **ขึ้นกับราคาทอง**" if len(set(a)) > 1 or len(S) < len(PRICES) else ""))
    L += ["", "| แถวที่ตอบได้บางส่วน | ส่วนที่ใบนี้ตอบ | อ่านคำตอบที่ | ยังเหลือ |", "|---|---|---|---|"] + [f"| {r} | {x} | {', '.join(map(str, v))} | {y} |" for r, (x, v, y) in sorted(defs.PART.items())]
    L += ["", "## คำตอบของแถวคณิตศาสตร์ (ราคาฐาน)", ""] + (open(os.path.join(out, "ฐาน", "maths.txt"), encoding="utf-8").read().split("\n") if os.path.exists(os.path.join(out, "ฐาน", "maths.txt")) else ["ไม่มีไฟล์คำตอบ"])
    open(os.path.join(out, "report.md"), "x", encoding="utf-8").write("\n".join(L) + "\n"); [say(x) for x in L]; return lost


def candidates(out):
    """ตัวที่ส่งให้วินได้ตาม goal_system.md §1 ข้อ 1: มีกำไรจริง ผ่านครบสามข้อ และคำตอบไม่เปลี่ยนเมื่อราคาทองเปลี่ยน 25% · เรียงตามลำดับที่ตรึง → [(ชื่อ, ชื่อไฟล์, หักต่อไม้ถึงขอบล่าง, ปีแรก, (ชื่อช่อง, ทิศ) หรือ None)]"""
    T = {n: {(r["name"], r["way"]): r for r in csv.DictReader(open(os.path.join(out, n, "table.csv"), encoding="utf-8-sig"))} for n, _ in PRICES}; S = {n: json.load(open(os.path.join(out, n, "systems.json"), encoding="utf-8"))["systems"] for n in T}; good = lambda real, goal: real == "มีกำไรจริง" and goal and set(goal.values()) == {G5.YES}; L = []
    for k in run29.SYSTEMS:
        if all(good(S[n][k].get("real"), S[n][k].get("goal")) for n in S): x = S["ฐาน"][k]; L.append((f"ระบบ {k}", f"{k}_39", x["net"] - x["lo39"], 2015, None))
    for q, r in sorted(T["ฐาน"].items(), key=lambda y: -int(y[1]["n"] or 0) / max(int(y[1]["years"] or 1), 1)):
        if all(q in T[n] and T[n][q]["goal"] and good(T[n][q]["real"], json.loads(T[n][q]["goal"])) for n in T): L.append((f"สูตรเดี่ยว {q[0]} {q[1]}", f"{r['id']}_{q[1]}_39", float(r["net"]) - float(r["lo39"]), 2021 - int(r["years"]), q))
    return L


def thin(args, out, new, fake=None):
    """ชุดแท่งบางหนึ่งรอบ: กติกาเดิมทั้งสายบนแท่งที่ thin_bars.py ตัดแล้ว · เก็บเฉพาะไม้และโอกาสของตัวที่ส่งให้วินได้"""
    want = candidates(out); os.makedirs(os.path.join(new, "keep")); log = open(os.path.join(new, "log.txt"), "x", encoding="utf-8")
    if want: run29.whole(real.world(*args, fake=fake), tuple(learn.RUN), lambda x: (log.write(x + "\n"), log.flush()), os.path.join(new, "keep"), [y[4] for y in want if y[4]])
    log.close(); return 0


def odds(x, pool, reps):
    """→ {ขนาดก้อน: ส่วนของชุดสุ่มที่ (ผ่าน, ไม่ผ่าน, บอกไม่ได้)} · สุ่มด้วย step5_sim._one ตัวเดียวกับที่ตรึง"""
    import numpy as np
    r = {}
    for b in G5.BLK: v = [G5.overall(q) for q in pool.map(S5._one, [(x, b, s, False) for s in range(reps)], chunksize=5)]; r[b] = np.array([v.count(G5.YES), v.count(G5.NO), reps - v.count(G5.YES) - v.count(G5.NO)]) / reps
    return r


def pick(full, thins):
    """ชุดที่โอกาสผ่านต่ำที่สุดในทุกขนาดก้อน ระหว่างแท่งเต็มกับแท่งบาง (เฉลี่ยทุกรอบ) → (ผ่าน, ไม่ผ่าน, บอกไม่ได้, ชุดไหน) · ทั้งสามช่องมาจากชุดเดียวกัน"""
    Z = [(v, f"แท่งเต็ม ก้อน {b} สัปดาห์") for b, v in full.items()] + ([(sum(t[b] for t in thins) / len(thins), f"แท่งบาง ก้อน {b} สัปดาห์") for b in full] if thins else []); v, n = min(Z, key=lambda z: z[0][0]); return (*map(float, v), n)


def chances(out, file, thins, reps=None):
    """ตารางให้วินเลือก (goal_system.md §1 ข้อ 2–3) · ไม่ตัดใครออก"""
    from concurrent.futures import ProcessPoolExecutor
    reps = reps or S5.REPS; full = len(thins) == S5.ROUNDS and reps == S5.REPS; info = json.load(open(os.path.join(out, "ฐาน", "systems.json"), encoding="utf-8")); L = [f"ที่มาของทุกเลข: {info['field']} · ลองทั้งหมด {info['rows']} สูตร และ {len(run29.SYSTEMS)} ระบบรวม · โอกาสผ่านไม่ใช้ตัดสิทธิ์ · ค่าตั้งต้นคือตัวแรก" + ("" if full else f" · **ห้ามใช้ขอเปิดขั้นยืนยัน: ชุดแท่งบาง {len(thins)} จาก {S5.ROUNDS} รอบ สุ่ม {reps} จาก {S5.REPS} ชุด**"), "ยังไม่เผื่อตลาดที่เปลี่ยนนิสัย จำนวนไม้ที่ต่างไป และช่วงข้อมูลขาดในปี 2003–2010", "", "| ลำดับ | ระบบ | คิดแบบ | หักต่อไม้ | ผ่าน | ไม่ผ่าน | บอกไม่ได้ | จากชุด |", "|---|---|---|---|---|---|---|---|"]; want = candidates(out)
    with ProcessPoolExecutor(3) as pool:
        for i, (name, f, least, first, cell) in enumerate(want, 1):
            a, b = S5.datetime(first, 1, 1), S5.datetime(2021, 1, 1); get = lambda d: S5.load(os.path.join(d, f, "trades.csv"), os.path.join(d, f, "opps.csv"), a, b, BASE); sets = [get(os.path.join(out, "ฐาน", "keep")), *(get(os.path.join(t, "keep")) for t in thins)]; d = max(S5.haircut(sets[0][0], a, b)[0], least)
            for how, c in (("หักถึงขอบล่างที่นับการเลือกจากหลายสูตรแล้ว", d), ("เท่าที่วัดได้ มักสูงเกินจริง", 0.)): r = [odds(S5.arrays(S5.cut(tr, c), op, a, b), pool, reps) for tr, op in sets]; y, n, u, w = pick(r[0], r[1:]); L.append(f"| {i} | {name}{' · ยังไม่ได้ตรวจกำไรของไม้ที่ข้าม' if cell else ''} | {how} | ${c:.2f} | {y:.0%} | {n:.0%} | {u:.0%} | {w} |")
    L += [] if want else ["", "ไม่มีระบบหรือสูตรใดผ่านขั้นทดสอบครบทุกข้อ = ไม่เปิดขั้นยืนยัน"]; open(file, "x", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L)); return 0


def selftest():
    """ส่วนที่เลือกและนับของโอกาสผ่านขั้น 5 · ต้องตรงกับ step5_sim.chance เมื่อนับเฉพาะผ่าน"""
    import numpy as np
    from concurrent.futures import ProcessPoolExecutor
    bad = []; ok = lambda n, c: (print("ok  " if c else "FAIL", n, flush=True), bad.extend([] if c else [n]))
    with ProcessPoolExecutor(3) as pool:
        for p in (.50, .60, .70): tr, op, a, b = S5.fake(p, 1, 4., 3); x = S5.arrays(tr, op, a, b); r = odds(x, pool, 15); c = S5.chance(x, 15, pool); ok(f"ไม้สมมติชนะ {p:.0%}: ผ่านตรงกับ step5_sim ทุกขนาดก้อน และสามช่องรวมเป็น 100% {[tuple(v.round(2)) for v in r.values()]}", all(abs(r[k][0] - c[k][0]) < 1e-12 and abs(r[k].sum() - 1) < 1e-12 for k in r))
    v = lambda *z: np.array(z); full, t1, t2 = {1: v(.9, 0, .1), 4: v(.8, .1, .1)}, {1: v(.7, .2, .1), 4: v(.9, 0, .1)}, {1: v(.3, .1, .6), 4: v(.9, 0, .1)}
    ok("เลือกชุดต่ำสุดหลังเฉลี่ยรอบแท่งบาง และใช้สามช่องของชุดนั้น", np.allclose(pick(full, [t1, t2])[:3], (.5, .15, .35)) and "บาง ก้อน 1" in pick(full, [t1, t2])[3]); ok("ไม่มีแท่งบาง = ใช้แท่งเต็มที่ต่ำสุด", np.allclose(pick(full, [])[:3], (.8, .1, .1)))
    print("SELFTEST", "FAIL" if bad else "PASS"); return 1 if bad else 0


def power(args, out):
    import numpy as np
    w = real.world(*args); by = {}; C = run29.cells(w, tuple(learn.RUN)); [by.setdefault(r["row"], []).append(r) for r in run29.power(w, C)]
    L = ["ที่มาของทุกเลข: จำนวนไม้และความแกว่งของทองจริงปี 2012–2020 เฉลี่ยสองฝั่ง · ไม่มีกำไรหรือทิศ · หน่วยดอลลาร์ต่อไม้ 0.01 lot", "กำไรเล็กสุดที่จับได้ = กำไรสุทธิจริงที่ใบนี้จะเห็นว่ามีกำไรใน 80% ของครั้ง · เล็กกว่านี้มีโอกาสสูงที่จะได้คำตอบ \"บอกไม่ได้\" · ห้ามใช้ตารางนี้ตัดแถวออก", "", "| แถวสมุด | ช่อง | ไม้ต่อปี (ค่ากลาง) | จับได้เล็กสุดของช่องที่ดีสุด | ค่ากลางของช่อง | กำไรที่ทุน $100 ต้องมีเพื่อรอด (ค่ากลาง) | ช่องที่ไม้น้อยกว่า 30 วัน |", "|---|---|---|---|---|---|---|"]
    for k in sorted(by):
        q = by[k]; ok = [r for r in q if r["days"] >= 30 and np.isfinite(r["find"])]; m = lambda n: float(np.median([r[n] for r in ok])); L.append(f"| {k} | {len(q)} | " + (f"{m('n') / 9:.0f} | {min(r['find'] for r in ok):.2f} | {m('find'):.2f} | {m('line'):.2f}" if ok else " | | | ") + f" | {len(q) - len(ok)} |")
    maths.FIND.clear(); [None for _ in maths.study(w, C, None, None, None, (), ("slope", "exit", "scale"))]; L += ["", "## คำถามเปรียบเทียบ (321 283 295 301 333): ขนาดเล็กสุดที่จับได้ 80% · ไม่พิมพ์ผลหรือทิศ", "", "| คำถาม | ขนาดเล็กสุด |", "|---|---|"] + [f"| {n} | {v:.3f} |" for n, v in maths.FIND]
    open(out, "x", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L)); return 0


def run(args, out, extra=()):
    os.makedirs(out)                                                                                         # มีอยู่แล้ว = หยุด ไม่ทับผลเดิม
    for n, k in PRICES:
        d = os.path.join(out, n); os.mkdir(d); s = time.time(); r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "_one", *args, d, *extra], env=dict(os.environ, R29_PRICE=repr(BASE * k), PYTHONUTF8="1")); print(f"ราคา {n} exit {r.returncode} · {time.time() - s:.0f} วินาที", flush=True)
    return 3 if report(out, quick="quick" in extra) else 0                                                   # 3 = มีข้อที่ยังไม่ได้คำตอบ · ราคาอื่นและข้ออื่นทำต่อแล้ว


def main(a):
    if a[:1] == ["freeze"] and len(a) == 7: json.dump(state(a[1:6]), open(a[6], "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1); print("จดแล้ว", a[6]); return 0
    if a[:1] == ["power"] and len(a) == 7: run29.limit_memory(); return power(a[1:6], a[6])
    if a[:1] == ["fake"] and len(a) in (9, 10): return run(a[1:6], a[6], a[7:])
    if a[:1] == ["_one"]: run29.limit_memory(); x = a[7:]; return 3 if one(a[1:6], a[6], (int(x[0]), float(x[1])) if x else None, "quick" in x) else 0
    if a[:1] == ["redo"] and len(a) in (10, 12):
        want = json.load(open(os.path.join(ROOT, FREEZE), encoding="utf-8")) if len(a) == 10 else None; bad = set(a[9].split(",")) - set(maths.PARTS)
        if bad or (want is not None and want != state(a[1:6])): print("STOP ไม่รู้จักข้อ หรือไม่ตรง freeze.json", bad); return 1
        os.makedirs(a[7]); return subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "_redo", *a[1:6], a[7], os.path.join(a[6], a[8]), a[9], *a[10:]], env=dict(os.environ, R29_PRICE=repr(BASE * dict(PRICES)[a[8]]), PYTHONUTF8="1")).returncode
    if a == ["--selftest"]: return selftest()
    if a[:1] == ["thin"] and len(a) in (8, 10): run29.limit_memory(); return thin(a[1:6], a[6], a[7], (int(a[8]), float(a[9])) if len(a) == 10 else None)
    if a[:1] == ["chance"] and len(a) >= 3: return chances(a[1], a[2], a[3:], int(os.environ.get("GA1_REPS", 0)))
    if a[:1] == ["_redo"]: run29.limit_memory(); x = a[9:]; return 3 if one(a[1:6], a[6], (int(x[0]), float(x[1])) if x else None, redo=(a[7], a[8].split(","))) else 0
    if a[:1] == ["test"] and len(a) == 7:
        want, got = json.load(open(os.path.join(ROOT, FREEZE), encoding="utf-8")), state(a[1:6]); bad = [f"{k}: {x}" for k in want for x in (sorted(set(want[k].items()) ^ set(got[k].items())) if isinstance(want[k], dict) else [(want[k], got[k])] if want[k] != got[k] else [])]
        if bad or set(want) != set(got) or market.PRICE != BASE: print("STOP ไม่ตรง freeze.json", bad[:10]); return 1
        return run(a[1:6], a[6])
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
