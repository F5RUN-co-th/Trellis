"""rehearsal_check.py: the seven conditions of r29_false_find_plan.md 8.2.1, read from the files of the rehearsal. The seven conditions are used once, before freeze; the word data is used by open_day.sh before the opening.
usage, from the top of the clone that ran the rehearsal:
  python <this file> <rehearsal folder> <log folder of the last queue> <log folder of the first run> <clone that will be frozen>
      the rehearsal at three prices, made with the code before the unit fix (plan 8.26): all seven conditions
  python <this file> base <rehearsal folder> <log folder> <same log folder> <clone that will be frozen> <folder of the rehearsal at three prices>
      the rehearsal of the base price with the code that will be frozen: conditions 1 2 3 4 6 7 at that price, and instead of 5 every line of table.csv that reads no currency or silver is the same text as before
Both must pass.
  python <this file> data <start.json of the rehearsal> <freeze.json>      after freeze, before the opening: exit 0 only when every data file is the same one
  python <this file> --selftest
One line per condition with its numbers. A file that cannot be read = that condition is not met. Exit 0 only when all are met."""
import csv, glob, json, os, re, subprocess, sys
PRICES, SIX, STEPS = ("ฐาน", "ต่ำ25", "สูง25"), ("S", "B", "A", "S0", "B0", "A0"), ("ต่ำ25", "สูง25", "ฐาน", "thin"); WAS, WANT, BARS = "357dcdc4838c1f30", "a21f17b8a6bbffd1", "5b055960"      # fingerprint of the gate · first letters of the sha of the model bars of probe_s5 (same as MODEL in open_day.sh)
KNOWN = {"Research/need_accuracy/r29/false_find.py": "3b3589c8688655df1e66ece16d72c3776bbcde0b6891d13a80566da0ade981ee", "Research/need_accuracy/r29/real.py": "1c4f5bf9e706d57a34f01b3c8cb8ccb29576b1d441758b47fed73c37f1fd72e3"}      # the only accepted differences between the three-price rehearsal and the code to be frozen, in these exact versions (plan 8.26)
OTHERS = {74, 78, 81, 82, 83, 90, 189, 202, 297, 250, 314, 241, 309}      # rows of table.csv that read EURUSD, USDJPY or silver, and row 255 causal · fixed before the new table was made (MA-286): every other line must not change · rows 70, 72, 84 read them too but use only the sign of a change, which a second log cannot turn (unit_rows.py: no signal changed)
reads = lambda r: int(r["row"]) in OTHERS or int(r["row"]) == 255 and " causal " in r["name"]


def ends(text):
    """{step: [exit codes]} of steps.log or exit.log"""
    out = {}; [out.setdefault(m[1], []).append(int(m[2])) for m in re.finditer(r"^(\S+) exit (-?\d+) ", text, re.M)]; return out


def one(x): return bool(x["ends"]) and set(x["ends"]) == set(STEPS) and all(v == [0] for v in x["ends"].values()) and x["missing"] == [] and "ยังไม่ครบ" not in x["report"], f"ผลจบของแต่ละขั้น {x['ends']} · ที่ขาด {x['missing']}"
def two(x): n = x["trades"]; return all(k in n[p] and n[p][k] is not None for p in PRICES for k in SIX) and n["ฐาน"]["B"] > 100 and all(n["ฐาน"][k] > 0 for k in SIX), f"จำนวนไม้ {n}"
def three(x): k = [k for k in SIX if all((x["days"][p].get(k) or 0) >= 30 for p in PRICES) and re.search(rf"^- ระบบ {k}: ", x["report"], re.M)]; return bool(k), f"ระบบที่มีไม้อย่างน้อย 30 วันครบสามราคาและมีบรรทัดในรายงาน: {k}"
def four(x): return x["proven"] > 0 and any(c.startswith("สูตรเดี่ยว") for c in x["choices"]), f"สูตรเดี่ยวที่มีกำไรจริง {x['proven']} · อยู่ในรายการเลือก {len(x['choices'])}: {x['choices'][:4]}"
def five(x): return x["rounds"] == [1] and str(x["thin"]["target"]).startswith(BARS), f"รอบแท่งบางที่จบ {x['rounds']} · แท่งต้นแบบ {str(x['thin']['target'])[:16]} (ต้องขึ้นต้น {BARS})"
def six(x): top = max(x["peak"]); return 0 < top <= (x["limit"] - 2) * 1024, f"หน่วยความจำสูงสุดต่อโปรแกรม {top:,} MB จากเพดาน {x['limit'] * 1024:,} (ต้องไม่เกิน {(x['limit'] - 2) * 1024:,}) · RAM ว่างต่ำสุด {min(x['free']):,} MB · รอราคา {x['waited']:,} ครั้ง · เวลา {x['times']}"
def seven(x): return x["code"] == [WAS, WANT] and x["taken"] and x["changed"] == [], f"สิ่งที่ต่างระหว่างโค้ดที่ซ้อมกับที่จะตรึง {x['changed']} · ลายนิ้วมือของโค้ดที่ซ้อมและที่จะตรึง {x['code']} · judge รับรุ่นนี้ {x['taken']}"
RULES = (one, two, three, four, five, six, seven)


def one_(x): lost = [z for z in x["missing"] if z[0] == "ฐาน"]; return x["ends"].get("ฐาน") == [0] and lost == [], f"ผลจบของราคาฐาน {x['ends'].get('ฐาน')} · ที่ขาดของราคาฐาน {lost}"
def two_(x): n = x["trades"]["ฐาน"]; return n["B"] > 100 and all(n[k] > 0 for k in SIX), f"จำนวนไม้ที่ราคาฐาน {n}"
def three_(x): k = [k for k in SIX if (x["days"]["ฐาน"].get(k) or 0) >= 30 and re.search(rf"^- ระบบ {k}: ", x["report"], re.M)]; return bool(k), f"ระบบที่มีไม้อย่างน้อย 30 วันที่ราคาฐานและมีบรรทัดในรายงาน: {k}"
def four_(x): return x["proven"] > 0, f"สูตรเดี่ยวที่มีกำไรจริง {x['proven']}"
def same_(x):
    a, b = ({(r["name"], r["way"]): r for r in L} for L in (x["before"], x["lines"])); odd = sorted({*a} ^ {*b}); k = [q for q in a if q in b and not reads(a[q])]; bad = [q for q in k if a[q] != b[q]]; far = [q for q in a if q in b and reads(a[q])]; new = [q for q in far if a[q] != b[q]]
    return not odd and len(a) == len(x["before"]) and len(b) == len(x["lines"]) and len(k) > 10000 and not bad and bool(new), f"บรรทัดที่ไม่ใช้ค่าเงินหรือเงิน {len(k):,} ต่างจากเดิม {len(bad)} {bad[:5]} · บรรทัดที่ใช้ {len(far)} เปลี่ยน {len(new)} · ชื่อที่มีฝั่งเดียว {len(odd)}"
def seven_(x): return x["code"] == [WANT, WANT] and x["taken"] and x["changed"] == [], f"สิ่งที่ต่างระหว่างโค้ดที่ซ้อมกับที่จะตรึง {x['changed']} · ลายนิ้วมือ {x['code']} · judge รับรุ่นนี้ {x['taken']}"
BASE_RULES = (one_, two_, three_, four_, same_, six, seven_)


def differ(was, now): return sorted(f"{k}: {n}" for k in now for n in ({n for n in {*was[k], *now[k]} if was[k].get(n) != now[k].get(n) and not (k == "code" and n in KNOWN and now[k].get(n) == KNOWN[n])} if isinstance(now[k], dict) else {"value"} if was[k] != now[k] else ()))


def same_data(start, freeze):
    was, now = start["state"]["data"], freeze["data"]
    if not was or not now: return ["no list of data files"]
    return sorted(k for k in {*was, *now} if was.get(k) != now.get(k))


def verdicts(x, rules=RULES):
    out = []
    for i, f in enumerate(rules, 1):
        try: good, said = f(x)
        except (SystemExit, Exception) as e: good, said = False, f"อ่านไม่ได้: {e!r}"
        out.append((bool(good), f"ข้อ {i} {'ผ่าน' if good else 'ไม่ผ่าน'} · {said}"))
    return out


class Files(dict):
    """reads each part when it is asked for; a part that cannot be read fails only the conditions that need it"""
    def __init__(s, out, log, first, clone, before=None): s.a, s.old = (out, log, first, clone), before; sys.path.insert(0, os.path.join(os.getcwd(), "Scripts")); import ga1_open as G; s.G = G
    def __missing__(s, k): s[k] = v = getattr(s, "get_" + k)(); return v
    text = staticmethod(lambda *p: open(os.path.join(*p), encoding="utf-8").read())
    def get_ends(s): p = os.path.join(s.a[1], "exit.log"); return ends(s.text(p if os.path.exists(p) or not s.old else os.path.join(s.a[1], "base.log")))      # base.log is written when the base price ends, before the other two prices
    def get_missing(s): return [list(z) for z in s.G.missing(s.a[0])]
    def get_report(s): import io, tempfile; L = []; s.G.report(s.a[0], L.append, False, os.path.join(tempfile.mkdtemp(), "r.md")); return "\n".join(map(str, L))
    def get_systems(s): return {p: json.loads(s.text(s.G.home(s.a[0], p), "systems.json"))["systems"] for p in PRICES if s.G.home(s.a[0], p)}
    def get_trades(s): return {p: {k: z.get("n") for k, z in x.items() if k in SIX} for p, x in s["systems"].items()}
    def get_days(s): return {p: {k: z.get("days") for k, z in x.items()} for p, x in s["systems"].items()}
    def get_lines(s): return s.G.table_of(s.G.home(s.a[0], "ฐาน"))
    def get_before(s): return s.G.table_of(s.G.home(s.old, "ฐาน"))
    def get_proven(s): return sum(r["real"] == "มีกำไรจริง" for r in s["lines"])
    def get_waited(s): return sum(int(r["waited"] or 0) for r in s["lines"])
    def get_choices(s): return [c[0] for c in s.G.candidates(s.a[0])]
    def get_rounds(s): return sorted(s.G.rounds(s.a[0]))
    def get_thin(s): return json.loads(s.text(s.G.rounds(s.a[0])[1], "thin.json"))
    def get_limit(s): return s.G.GB
    def get_memory(s): return s.text(s.a[1], "mem.log"), s.text(s.a[2], "mem.log")
    def get_peak(s): v = [[int(x) for x in re.findall(r"VmPeak:(\d+)", t)] for t in s["memory"]]; assert all(v), "mem.log ไม่มีเลข"; return sum(v, [])
    def get_free(s): v = [int(x) for t in s["memory"] for x in re.findall(r"available (\d+)", t)]; assert v, "mem.log ไม่มี RAM ว่าง"; return v
    def get_times(s): return " ".join(f"{k} {v}" for k, v in s["ends"].items()) + " · วินาทีอยู่ใน log ของคิว"
    def get_marks(s):
        ask = "import sys; sys.path.insert(0, 'Research/need_accuracy/r29'); import false_find as X; print(X.code(), X.code() in [getattr(X, k, None) for k in ('OLD', 'NEW', 'LAST', 'ROW33', 'UNIT')])"
        return [subprocess.run([sys.executable, "-B", "-c", ask], cwd=d, capture_output=True, text=True, check=True).stdout.split() for d in (os.getcwd(), s.a[3])]
    def get_changed(s):
        """what the opening depends on and is not the same in the clone to be frozen · started() stops when this clone is not the one that ran the rehearsal"""
        was = s.G.started(s.a[0])["state"]; ask = "import json, sys; sys.path.insert(0, 'Scripts'); import ga1_open as G; print('@' + json.dumps(G.ours()))"
        now = json.loads(subprocess.run([sys.executable, "-B", "-c", ask], cwd=s.a[3], capture_output=True, text=True, check=True).stdout.split("@", 1)[1]); return differ(was, now)
    def get_code(s): return [m[0] for m in s["marks"]]
    def get_taken(s): return s["marks"][1][1] == "True"                              # the judge that will be used is the one of the clone to be frozen


def selftest():
    n = {p: {k: 200 for k in SIX} for p in PRICES}; good = dict(ends=ends("".join(f"{k} exit 0 9s\n" for k in STEPS)), missing=[], report="- ระบบ S: x", trades=n, days={p: {k: 99 for k in SIX} for p in PRICES}, proven=3, choices=["ระบบ S", "สูตรเดี่ยว q ตาม"], rounds=[1], thin=dict(target=BARS + "ab"), peak=[13750, 400], limit=20, free=[5000], waited=7, times="", code=[WAS, WANT], taken=True, changed=[]); bad = []
    swap = lambda p, k, v: {**n, p: {**n[p], k: v}}; few = {p: {k: 29 if p == "สูง25" else 99 for k in SIX} for p in PRICES}
    def ok(name, x, want):
        got = [i for i, (g, _) in enumerate(verdicts(x), 1) if not g]
        if got != want: bad.append((name, got, want))
    ok("ครบ", good, [])
    for name, want, k, v in (("ขั้นหนึ่งไม่จบ", [1], "ends", ends("".join(f"{k} exit {int(k == 'thin')} 9s\n" for k in STEPS))), ("ขั้นหาย", [1], "ends", {"ฐาน": [0]}), ("ไม่มี log", [1], "ends", {}), ("ผลขาด", [1], "missing", [["ฐาน", "exit"]]), ("รายงานบอกไม่ครบ", [1], "report", "**ยังไม่ครบ** ขาด\n- ระบบ S: x"), ("B 100 ไม้", [2], "trades", swap("ฐาน", "B", 100)), ("A0 ศูนย์ไม้", [2], "trades", swap("ฐาน", "A0", 0)), ("ไม่พิมพ์ B ที่ราคาอื่น", [2], "trades", {**n, "ต่ำ25": {"S": 1}}),
                          ("29 วันที่ราคาเดียว", [3], "days", few), ("ไม่มีบรรทัดระบบ", [3], "report", ""), ("ไม่มีสูตรกำไรจริง", [4], "proven", 0), ("เลือกได้แต่ระบบ", [4], "choices", ["ระบบ S"]), ("ไม่มีรอบแท่งบาง", [5], "rounds", []), ("เกินเพดานลบสอง", [6], "peak", [18433]), ("ไม่มีเลขหน่วยความจำ", [6], "peak", []), ("แท่งต้นแบบผิดไฟล์", [5], "thin", dict(target="ff055960")), ("ไฟล์นอกลายนิ้วมือต่าง", [7], "changed", ["code: Scripts/ga1_open.py"]), ("โค้ดที่จะตรึงต่าง", [7], "code", [WAS, "x"]), ("ซ้อมด้วยโค้ดอื่น", [7], "code", [WANT, WANT]), ("judge ไม่รับ", [7], "taken", False)): ok(name, {**good, k: v}, want)
    ok("พอดีเพดาน", {**good, "peak": [18432]}, []); ok("ไฟล์อ่านไม่ได้", {k: v for k, v in good.items() if k != "trades"}, [2])
    if differ(dict(code=dict(a=1, b=2), price=1, data={}), dict(code=dict(a=1, b=3, c=1), price=2)) != ["code: b", "code: c", "price: value"]: bad.append("differ")
    line = lambda i, row, name, v: dict(row=str(row), name=f"{row} · {name} {i}", way="ตาม", net=str(v)); T = [line(i, 73, "x", i) for i in range(10001)] + [line(0, 78, "EURUSD", 1), line(1, 255, "causal ·", 1), line(2, 255, "HMM ·", 1)]; change = lambda *k, v="9": [dict(r, net=v + "z") if i in k else r for i, r in enumerate(T)]
    base = dict(good, ends={"ฐาน": [0]}, missing=[["ต่ำ25", "ตารางหลัก"]], report="**ยังไม่ครบ**\n- ระบบ S: x", trades={"ฐาน": n["ฐาน"]}, days={"ฐาน": good["days"]["ฐาน"]}, before=T, lines=change(10001, 10002), code=[WANT, WANT], choices=None)
    for name, want, k, v in (("ครบ", [], "peak", [9]), ("ราคาอื่นล้มไม่นับ", [], "ends", {"ฐาน": [0], "ต่ำ25": [1]}), ("ฐานไม่จบ", [1], "ends", {"ฐาน": [1]}), ("ไม่มีฐาน", [1], "ends", {"ต่ำ25": [0]}), ("ข้อย่อยของฐานขาด", [1], "missing", [["ฐาน", "exit"]]), ("ตารางหลักของฐานขาด", [1], "missing", [["ฐาน", "ตารางหลัก"]]), ("B 100 ไม้", [2], "trades", {"ฐาน": {**n["ฐาน"], "B": 100}}), ("29 วัน", [3], "days", {"ฐาน": {k: 29 for k in SIX}}), ("ไม่มีกำไรจริง", [4], "proven", 0),
                             ("สูตรอื่นเปลี่ยน", [5], "lines", change(5, 10001)), ("HMM เปลี่ยน", [5], "lines", change(10001, 10003)), ("บรรทัดหาย", [5], "lines", change(10001)[1:]), ("บรรทัดเกิน", [5], "lines", change(10001) + [line(9, 73, "y", 1)]), ("บรรทัดซ้ำ", [5], "lines", change(10001) + [T[0]]), ("ไม่มีอะไรเปลี่ยนเลย", [5], "lines", T), ("เกินเพดาน", [6], "peak", [18433]), ("เลขเก่า", [7], "code", [WAS, WANT]), ("โค้ดที่จะตรึงต่าง", [7], "code", [WANT, "x"]), ("judge ไม่รับ", [7], "taken", False)):
        got = [i for i, (g, _) in enumerate(verdicts({**base, k: v}, BASE_RULES), 1) if not g]
        if got != want: bad.append(("base " + name, got, want))
    f = next(iter(KNOWN))
    if differ(dict(code={f: "old"}), dict(code={f: KNOWN[f]})) or not differ(dict(code={f: "old"}), dict(code={f: "other"})): bad.append("known difference")
    D = dict(a="1", b="2"); got = [same_data(dict(state=dict(data=D)), dict(data=x)) for x in (dict(D), dict(a="1", b="3"), dict(a="1"), dict(D, c="4"), {})]
    if got != [[], ["b"], ["b"], ["c"], ["no list of data files"]]: bad.append(("data files", got))
    class Stops(dict):
        def __missing__(s, k): raise SystemExit("STOP")
    ok("โปรแกรมหลักสั่งหยุด", Stops({k: v for k, v in good.items() if k != "choices"}), [4]); print("SELFTEST", "FAIL" if bad else "PASS", *bad); return bool(bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: sys.exit(selftest())
    if len(sys.argv) == 4 and sys.argv[1] == "data":
        bad = same_data(*(json.load(open(p, encoding="utf-8")) for p in sys.argv[2:])); print("DATA", f"DIFFERENT {bad}" if bad else "SAME"); sys.exit(bool(bad))
    base = sys.argv[1:2] == ["base"]; a = list(map(os.path.abspath, sys.argv[1 + base:]))
    if len(a) != 4 + base: print(__doc__); sys.exit(2)
    V = verdicts(Files(*a), BASE_RULES if base else RULES); print("\n".join(t for _, t in V)); print("REHEARSAL", "base price" if base else "three prices", "PASS 7/7" if all(g for g, _ in V) else f"NOT PASSED {sum(g for g, _ in V)}/7"); sys.exit(not all(g for g, _ in V))
