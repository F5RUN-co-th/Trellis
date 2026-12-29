#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ga1_open — ใบ GA-1: เปิดผลของทุกข้อค้างกับทองจริงปี 2012–2020 ในครั้งเดียว (สูตร = Research/need_accuracy/r29/defs.py)
usage: ga1_open.py freeze <ข้อมูล 5 ช่อง> <freeze.json>            จด sha ของข้อมูล ตาราง และรุ่นไลบรารี · ไม่คำนวณผล
       ga1_open.py fake <ข้อมูล 5 ช่อง> <โฟลเดอร์ผล> <seed> <แรงที่ฝัง> [quick]    ซ้อมทั้งสายด้วยราคาจำลอง ทุกไฟล์ติดป้าย "ราคาจำลอง"
       ga1_open.py power <ข้อมูล 5 ช่อง> <ไฟล์.md>                ก่อนเปิดผล: กำไรเล็กสุดที่จับได้ของทุกแถวบนทองจริง · ไม่พิมพ์กำไรหรือทิศ
       ga1_open.py test <ข้อมูล 5 ช่อง> <โฟลเดอร์ผล>              เปิดทองจริง · เรียกผ่าน review_gate.py run เท่านั้น
ข้อมูล 5 ช่อง = <M1> <data> <fx.npz> <ag.npz> <cot_gold.csv>
test หยุดก่อนอ่านราคาเมื่อข้อมูล ตาราง หรือไลบรารีไม่ตรง freeze.json · คิดที่ราคาทองสามค่า (ฐาน, −25%, +25%) · เขียนผลทุกช่องลงไฟล์ก่อนพิมพ์
คำตอบใช้ราคาฐาน · คำตอบที่เปลี่ยนเมื่อราคาทองเปลี่ยน 25% ได้ป้าย "ขึ้นกับราคาทอง" และใช้สิทธิ์ขั้นยืนยันไม่ได้"""
import csv, glob, hashlib, json, os, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R29 = os.path.join(ROOT, "Research", "need_accuracy", "r29"); sys.path[:0] = [R29, os.path.dirname(R29), os.path.join(ROOT, "Scripts")]
import defs, core, learn, maths, market, real, run29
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
    return dict(data=dict(sorted(D.items())), tables={os.path.basename(p): hashlib.sha256(open(p, "rb").read().replace(b"\r\n", b"\n")).hexdigest() for p in sorted(T)}, libs=dict(python=sys.version.split()[0], numpy=numpy.__version__, scipy=scipy.__version__, lightgbm=lightgbm.__version__, talib=talib.__version__), cells=sum(map(defs.cells, defs.A + defs.B)), price=BASE)


def dollars(x): return "" if x is None or x != x else f"{x:+.2f}"


def one(args, out, fake=None, quick=False):
    """คิดทั้งสายที่ราคาทองค่าเดียว แล้วเขียนไฟล์ · ไม่พิมพ์ผล"""
    field = "ทองจริง" if fake is None else f"ราคาจำลอง seed {fake[0]} แรง {fake[1]}"; log = open(os.path.join(out, "log.txt"), "x", encoding="utf-8"); say = lambda x: (log.write(f"[{field}] {x}\n"), log.flush())
    w = real.world(*args, fake=fake); C, rows, S, (G, N, _, _), good = run29.whole(w, () if quick else tuple(learn.RUN), say)
    with open(os.path.join(out, "table.csv"), "x", encoding="utf-8-sig", newline="") as f:
        h = csv.writer(f); h.writerow(("ที่มา", *COLS, "late1", "late2", "goal"))
        for r in rows: h.writerow((field, *(r.get(k) for k in COLS), *((r["late"] or [None, None])[:2]), json.dumps(r.get("goal"), ensure_ascii=False) if r.get("goal") else ""))
    with open(os.path.join(out, "trades.csv"), "x", encoding="utf-8-sig", newline="") as f:
        h = csv.writer(f); h.writerow(("ที่มา", "ระบบ", "นาทีเข้า", "นาทีออก", "ฝั่ง", "ก่อนต้นทุน", "สุทธิ 0.39", "สุทธิ 0.28", "ช่อง"))
        for k, (_, tr, _m) in S.items(): h.writerows((field, k, int(w.t[y[0]]), int(w.t[y[1]]), *y[2:6], C[y[6]]["name"]) for y in tr)
    keep = {k: {a: b for a, b in s[0].items() if a not in ("text",)} for k, s in S.items()}
    json.dump(dict(field=field, price=market.PRICE, cells=len(C), rows=len(rows), systems=keep), open(os.path.join(out, "systems.json"), "x", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))
    with open(os.path.join(out, "goal.txt"), "x", encoding="utf-8") as f: f.write("\n\n".join([f"[{field}] ระบบ {k}\n{s[0].get('text', '')}" for k, s in S.items()] + [f"[{field}] {r['name']} {r['way']}\n{r['goal_text']}" for r in good if r.get("goal_text")]))
    with open(os.path.join(out, "maths.txt"), "x", encoding="utf-8") as f:                                  # แถวคณิตศาสตร์ที่ไม่ใช่ "สูตรนี้มีกำไรไหม" · เขียนทีละข้อ
        for p, lines, z in maths.study(w, C, rows, G, N, S["B"][1], [x for x in maths.PARTS if not quick or x not in ("force", "slope", "scale")]): f.write("\n".join([f"[{field}] {x}" for x in lines]) + "\n\n"); f.flush(); say(f"คำตอบ {p} · {z:.0f} วินาที")
    log.close()


def report(out, say=print):
    """ตารางคำตอบต่อแถวสมุด รวมสามราคา · อ่านจากไฟล์ที่เขียนแล้วเท่านั้น"""
    T = {n: list(csv.DictReader(open(os.path.join(out, n, "table.csv"), encoding="utf-8-sig"))) for n, _ in PRICES if os.path.exists(os.path.join(out, n, "table.csv"))}; base = T["ฐาน"]; S = {n: json.load(open(os.path.join(out, n, "systems.json"), encoding="utf-8")) for n in T}; key = lambda r: (r["name"], r["way"]); other = [{key(r): r["real"] for r in T[n]} for n in T if n != "ฐาน"]; by = {}
    for r in base: r["flip"] = any(o[key(r)] != r["real"] for o in other); by.setdefault(int(r["row"]), []).append(r)
    L = [f"ที่มาของทุกเลข: {base[0]['ที่มา']} · ราคาทองที่ใช้คิดเงิน ${BASE:,.2f} · จำนวนราคาที่คิด {len(T)}", "| แถวสมุด | บรรทัดผล | มีกำไรจริง | มีกำไรแต่ใช้ยืนยันไม่ได้ | ไม่มีกำไรทิศนั้น | บอกไม่ได้ | ขึ้นกับราคาทอง | สุทธิต่อไม้ดีสุด ($0.39) | ขอบล่าง | ขอบบน ($0.28) | กำไรเล็กสุดที่จับได้ 80% |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in sorted(by):
        q = by[n]; c = lambda s: sum(r["real"].startswith(s) for r in q); f = lambda r, k: float(r[k]) if r[k] not in ("", "nan") else float("nan"); ok = [r for r in q if r["days"] and int(r["days"]) >= 30]; b = max(ok, key=lambda r: f(r, "net")) if ok else None
        L.append(f"| {n} | {len(q)} | {c('มีกำไรจริง')} | {c('มีกำไร แต่')} | {c('ไม่มีกำไร')} | {c('บอกไม่ได้') + c('รายงาน')} | {sum(r['flip'] for r in q)} | " + (" | ".join(dollars(f(b, k)) for k in ("net", "lo39", "hi28", "find")) if b else "ไม้น้อยกว่า 30 วัน | | |") + " |")
    for k in S["ฐาน"]["systems"]: a = [S[n]["systems"][k].get("real") for n in S]; x = S["ฐาน"]["systems"][k]; L.append(f"- ระบบ {k}: {a[0]} · {x.get('use')} · {x.get('goal')} · ไม้ {x.get('n')} · สุทธิ {dollars(x.get('net'))}" + (" · **ขึ้นกับราคาทอง**" if len(set(a)) > 1 else ""))
    L += ["", "| แถวที่ตอบได้บางส่วน | ส่วนที่ใบนี้ตอบ | อ่านคำตอบที่ | ยังเหลือ |", "|---|---|---|---|"] + [f"| {r} | {x} | {', '.join(map(str, v))} | {y} |" for r, (x, v, y) in sorted(defs.PART.items())]
    L += ["", "## คำตอบของแถวคณิตศาสตร์ (ราคาฐาน)", ""] + open(os.path.join(out, "ฐาน", "maths.txt"), encoding="utf-8").read().split("\n")
    open(os.path.join(out, "report.md"), "x", encoding="utf-8").write("\n".join(L) + "\n"); [say(x) for x in L]


def power(args, out):
    import numpy as np
    w = real.world(*args); by = {}; [by.setdefault(r["row"], []).append(r) for r in run29.power(w, run29.cells(w, tuple(learn.RUN)))]
    L = ["ที่มาของทุกเลข: จำนวนไม้และความแกว่งของทองจริงปี 2012–2020 เฉลี่ยสองฝั่ง · ไม่มีกำไรหรือทิศ · หน่วยดอลลาร์ต่อไม้ 0.01 lot", "กำไรเล็กสุดที่จับได้ = กำไรสุทธิจริงที่ใบนี้จะเห็นว่ามีกำไรใน 80% ของครั้ง · เล็กกว่านี้มีโอกาสสูงที่จะได้คำตอบ \"บอกไม่ได้\" · ห้ามใช้ตารางนี้ตัดแถวออก", "", "| แถวสมุด | ช่อง | ไม้ต่อปี (ค่ากลาง) | จับได้เล็กสุดของช่องที่ดีสุด | ค่ากลางของช่อง | กำไรที่ทุน $100 ต้องมีเพื่อรอด (ค่ากลาง) | ช่องที่ไม้น้อยกว่า 30 วัน |", "|---|---|---|---|---|---|---|"]
    for k in sorted(by):
        q = by[k]; ok = [r for r in q if r["days"] >= 30 and np.isfinite(r["find"])]; m = lambda n: float(np.median([r[n] for r in ok])); L.append(f"| {k} | {len(q)} | " + (f"{m('n') / 9:.0f} | {min(r['find'] for r in ok):.2f} | {m('find'):.2f} | {m('line'):.2f}" if ok else " | | | ") + f" | {len(q) - len(ok)} |")
    open(out, "x", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L)); return 0


def run(args, out, extra=()):
    os.makedirs(out)                                                                                         # มีอยู่แล้ว = หยุด ไม่ทับผลเดิม
    for n, k in PRICES:
        d = os.path.join(out, n); os.mkdir(d); s = time.time(); r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "_one", *args, d, *extra], env=dict(os.environ, R29_PRICE=repr(BASE * k), PYTHONUTF8="1")); print(f"ราคา {n} exit {r.returncode} · {time.time() - s:.0f} วินาที", flush=True)
        if r.returncode: return r.returncode
    report(out); return 0


def main(a):
    if a[:1] == ["freeze"] and len(a) == 7: json.dump(state(a[1:6]), open(a[6], "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1); print("จดแล้ว", a[6]); return 0
    if a[:1] == ["power"] and len(a) == 7: run29.limit_memory(); return power(a[1:6], a[6])
    if a[:1] == ["fake"] and len(a) in (9, 10): return run(a[1:6], a[6], a[7:])
    if a[:1] == ["_one"]: run29.limit_memory(); x = a[7:]; one(a[1:6], a[6], (int(x[0]), float(x[1])) if x else None, "quick" in x); return 0
    if a[:1] == ["test"] and len(a) == 7:
        want, got = json.load(open(os.path.join(ROOT, FREEZE), encoding="utf-8")), state(a[1:6]); bad = [f"{k}: {x}" for k in want for x in (sorted(set(want[k].items()) ^ set(got[k].items())) if isinstance(want[k], dict) else [(want[k], got[k])] if want[k] != got[k] else [])]
        if bad or set(want) != set(got) or market.PRICE != BASE: print("STOP ไม่ตรง freeze.json", bad[:10]); return 1
        return run(a[1:6], a[6])
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
